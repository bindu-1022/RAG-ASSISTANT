import json
import os
from typing import List, Dict, Any, AsyncGenerator, Tuple
from sqlalchemy.orm import Session
from rank_bm25 import BM25Okapi
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage

from backend.app.config import settings
from backend.app.models.database import Document, ChatMessage
from backend.app.vectorstore.vector_manager import VectorManager
from backend.app.prompts.rag_prompts import RAG_SYSTEM_PROMPT, USER_PROMPT_TEMPLATE
from backend.app.utils.logger import get_logger

logger = get_logger(__name__)

# Lazy loader for Flashrank to prevent startup bottleneck
class FlashrankSingleton:
    _ranker = None

    @classmethod
    def get_ranker(cls):
        if cls._ranker is None:
            from flashrank import Ranker
            cache_dir = os.path.join(
                os.path.dirname(os.path.abspath(settings.CHROMA_PERSIST_DIR)), 
                "flashrank_cache"
            )
            os.makedirs(cache_dir, exist_ok=True)
            logger.info(f"Loading Flashrank model 'ms-marco-MiniLM-L-12-v2' into {cache_dir}...")
            cls._ranker = Ranker(model_name="ms-marco-MiniLM-L-12-v2", cache_dir=cache_dir)
            logger.info("Flashrank Ranker initialized successfully.")
        return cls._ranker


class RAGService:
    def __init__(self, db: Session):
        self.db = db
        self.vector_manager = VectorManager()
        self.llm = ChatOpenAI(
            model=settings.OPENAI_LLM_MODEL,
            api_key=settings.OPENAI_API_KEY,
            temperature=0.0
        )

    def _generate_multi_queries(self, query: str) -> List[str]:
        """
        [Bonus Feature] Multi-Query Retrieval
        Expands the user query into 3 distinct alternative search queries to improve recall.
        """
        logger.info(f"Generating alternative queries for: '{query}'")
        try:
            expansion_prompt = (
                "You are an AI language model assistant. Your task is to generate 3 alternative versions of the "
                "user's search query to retrieve relevant documents from a vector database. By generating multiple "
                "perspectives on the user query, your goal is to help the user overcome distance limitations of "
                "cosine similarity search.\n"
                "Provide these alternative queries separated by newlines, with no numbering or formatting.\n"
                f"Original query: {query}"
            )
            
            messages = [
                SystemMessage(content="You are a precise search query generator. Output only the raw alternative queries, one per line."),
                HumanMessage(content=expansion_prompt)
            ]
            
            response = self.llm.invoke(messages)
            lines = response.content.strip().split("\n")
            queries = [query]  # Always include original query
            for line in lines:
                cleaned = line.strip()
                if cleaned and cleaned != query:
                    queries.append(cleaned)
                    
            logger.info(f"Expanded queries: {queries}")
            return queries[:4]  # Cap at 4 total queries
        except Exception as e:
            logger.error(f"Error in multi-query generation: {e}. Falling back to original query.")
            return [query]

    def _retrieve_bm25(self, query: str, user_id: int, top_k: int = 10) -> List[Dict[str, Any]]:
        """
        Performs local BM25 keyword search over the user's indexed document corpus.
        """
        # Fetch all indexed document IDs belonging to this user
        indexed_docs = self.db.query(Document).filter(
            Document.user_id == user_id,
            Document.status == "indexed"
        ).all()
        
        if not indexed_docs:
            return []
            
        doc_ids = [d.id for d in indexed_docs]
        
        try:
            # Fetch all chunks from Chroma DB associated with user's documents
            # Wait, Chroma get accepts where dict:
            chunks_data = self.vector_manager.collection.get(
                where={"document_id": {"$in": doc_ids}}
            )
            
            if not chunks_data or not chunks_data["ids"]:
                return []
                
            ids = chunks_data["ids"]
            documents = chunks_data["documents"]
            metadatas = chunks_data["metadatas"]
            
            # Tokenize corpus for BM25
            tokenized_corpus = [doc.lower().split(" ") for doc in documents]
            bm25 = BM25Okapi(tokenized_corpus)
            
            tokenized_query = query.lower().split(" ")
            doc_scores = bm25.get_scores(tokenized_query)
            
            # Pair scores with items
            scored_chunks = []
            for idx, score in enumerate(doc_scores):
                if score > 0:  # Only count keyword hits
                    scored_chunks.append({
                        "id": ids[idx],
                        "text": documents[idx],
                        "metadata": metadatas[idx],
                        "score": float(score)
                    })
            
            # Sort by score descending
            scored_chunks.sort(key=lambda x: x["score"], reverse=True)
            return scored_chunks[:top_k]
            
        except Exception as e:
            logger.error(f"Error executing BM25 keyword search: {e}")
            return []

    def _reciprocal_rank_fusion(
        self, 
        semantic_results: List[Dict[str, Any]], 
        keyword_results: List[Dict[str, Any]], 
        k: int = 60
    ) -> List[Dict[str, Any]]:
        """
        Merges rankings from semantic and keyword search lists using RRF.
        """
        rrf_scores = {}
        chunks_map = {}
        
        # Helper to process a results list
        def process_list(results_list):
            for rank, chunk in enumerate(results_list):
                chunk_id = chunk["id"]
                chunks_map[chunk_id] = chunk
                
                # RRF Formula: 1 / (k + rank + 1)
                score = 1.0 / (k + rank + 1)
                
                if chunk_id in rrf_scores:
                    rrf_scores[chunk_id] += score
                else:
                    rrf_scores[chunk_id] = score

        process_list(semantic_results)
        process_list(keyword_results)
        
        # Sort chunks based on RRF scores
        sorted_ids = sorted(rrf_scores.keys(), key=lambda x: rrf_scores[x], reverse=True)
        
        merged = []
        for cid in sorted_ids:
            chunk = chunks_map[cid]
            # Store the RRF fusion score for transparency
            chunk["rrf_score"] = rrf_scores[cid]
            merged.append(chunk)
            
        return merged

    def _rerank_flashrank(self, query: str, chunks: List[Dict[str, Any]], top_n: int = 4) -> List[Dict[str, Any]]:
        """
        Reranks merged chunks using Flashrank MiniLM model.
        """
        if not chunks:
            return []
            
        try:
            ranker = FlashrankSingleton.get_ranker()
            
            # Format chunks for Flashrank request
            passages = [
                {
                    "id": chunk["id"],
                    "text": chunk["text"],
                    "meta": chunk["metadata"]
                }
                for chunk in chunks
            ]
            
            from flashrank import RerankRequest
            req = RerankRequest(query=query, passages=passages)
            reranked_results = ranker.rerank(req)
            
            # Reconstruct list with reranking scores
            reranked_chunks = []
            for r in reranked_results:
                # Find original chunk info to preserve custom properties
                original = next((c for c in chunks if c["id"] == r["id"]), None)
                if original:
                    original["score"] = float(r["score"])  # Flashrank score
                    reranked_chunks.append(original)
                    
            logger.info(f"Reranked {len(chunks)} chunks down to {len(reranked_chunks[:top_n])}")
            return reranked_chunks[:top_n]
        except Exception as e:
            logger.error(f"Error during Flashrank reranking: {e}. Falling back to default ordering.")
            return chunks[:top_n]

    def retrieve_context(self, query: str, user_id: int, top_k: int = 10, top_n: int = 4) -> List[Dict[str, Any]]:
        """
        Executes Multi-Query, Hybrid Semantic + BM25 Search, RRF Fusion, and Flashrank Reranking.
        """
        expanded_queries = self._generate_multi_queries(query)
        
        semantic_pool = []
        keyword_pool = []
        seen_semantic_ids = set()
        seen_keyword_ids = set()
        
        # 1. Gather candidates for all expanded queries
        for q in expanded_queries:
            # Semantic search candidates
            sem_results = self.vector_manager.similarity_search(query=q, limit=top_k)
            for sr in sem_results:
                # Deduplicate by ID
                if sr["id"] not in seen_semantic_ids:
                    seen_semantic_ids.add(sr["id"])
                    semantic_pool.append(sr)
            
            # Keyword candidates (filter to user)
            key_results = self._retrieve_bm25(query=q, user_id=user_id, top_k=top_k)
            for kr in key_results:
                if kr["id"] not in seen_keyword_ids:
                    seen_keyword_ids.add(kr["id"])
                    keyword_pool.append(kr)

        # 2. Merge semantic and keyword search lists using Reciprocal Rank Fusion
        merged_pool = self._reciprocal_rank_fusion(semantic_pool, keyword_pool)
        
        # 3. Rerank down to top_n using Flashrank
        final_context = self._rerank_flashrank(query, merged_pool, top_n=top_n)
        return final_context

    def _format_chat_history(self, history: List[ChatMessage]) -> str:
        """
        Formats SQL history logs into standard conversational text for prompt context.
        """
        formatted = []
        for msg in history[-8:]:  # Include last 8 messages for context
            role_label = "User" if msg.role == "user" else "Assistant"
            formatted.append(f"{role_label}: {msg.content}")
        return "\n".join(formatted) if formatted else "No prior history."

    def _format_context_chunks(self, chunks: List[Dict[str, Any]]) -> str:
        """
        Combines retrieved context text along with source coordinates to present to LLM.
        """
        formatted = []
        for idx, chunk in enumerate(chunks):
            meta = chunk["metadata"]
            filename = meta.get("filename", "Unknown Document")
            page = meta.get("page_number", 1)
            formatted.append(
                f"--- Chunk {idx + 1} | [Source: {filename} | Page: {page}] ---\n"
                f"{chunk['text']}"
            )
        return "\n\n".join(formatted) if formatted else "No document chunks retrieved."

    def generate_answer(
        self, 
        query: str, 
        context_chunks: List[Dict[str, Any]], 
        history: List[ChatMessage]
    ) -> str:
        """
        Synchronous grounded generation.
        """
        context_str = self._format_context_chunks(context_chunks)
        history_str = self._format_chat_history(history)
        
        sys_prompt = RAG_SYSTEM_PROMPT.format(
            context=context_str,
            chat_history=history_str
        )
        user_prompt = USER_PROMPT_TEMPLATE.format(question=query)
        
        messages = [
            SystemMessage(content=sys_prompt),
            HumanMessage(content=user_prompt)
        ]
        
        response = self.llm.invoke(messages)
        return response.content

    async def generate_answer_stream(
        self, 
        query: str, 
        context_chunks: List[Dict[str, Any]], 
        history: List[ChatMessage]
    ) -> AsyncGenerator[str, None]:
        """
        Asynchronous generation yielding SSE tokens.
        """
        context_str = self._format_context_chunks(context_chunks)
        history_str = self._format_chat_history(history)
        
        sys_prompt = RAG_SYSTEM_PROMPT.format(
            context=context_str,
            chat_history=history_str
        )
        user_prompt = USER_PROMPT_TEMPLATE.format(question=query)
        
        messages = [
            SystemMessage(content=sys_prompt),
            HumanMessage(content=user_prompt)
        ]
        
        # Instantiate a separate streaming LLM client
        streaming_llm = ChatOpenAI(
            model=settings.OPENAI_LLM_MODEL,
            api_key=settings.OPENAI_API_KEY,
            temperature=0.0,
            streaming=True
        )
        
        async for chunk in streaming_llm.astream(messages):
            yield chunk.content
