import os
from typing import List, Dict, Any, Optional
import chromadb
from backend.app.config import settings
from backend.app.embeddings.embedding_manager import get_langchain_embeddings
from backend.app.utils.logger import get_logger

logger = get_logger(__name__)

class VectorManager:
    def __init__(self):
        self.persist_dir = settings.CHROMA_PERSIST_DIR
        os.makedirs(self.persist_dir, exist_ok=True)
        
        # Initialize Persistent Client
        self.client = chromadb.PersistentClient(path=self.persist_dir)
        self.collection_name = "rag_documents"
        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"} # Default to cosine distance
        )
        self.embeddings = get_langchain_embeddings()

    def add_chunks(self, chunks: List[Dict[str, Any]]) -> None:
        """
        Embeds chunks in batches and adds them to Chroma DB.
        """
        if not chunks:
            return

        ids = [chunk["id"] for chunk in chunks]
        documents = [chunk["text"] for chunk in chunks]
        metadatas = [chunk["metadata"] for chunk in chunks]
        
        # We embed the enriched text which contains document context prefix
        enriched_texts = [chunk["enriched_text"] for chunk in chunks]
        
        logger.info(f"Generating embeddings for {len(chunks)} chunks...")
        embeddings_list = self.embeddings.embed_documents(enriched_texts)
        
        logger.info(f"Inserting chunks into Chroma DB collection '{self.collection_name}'...")
        # Chroma handles batches but let's insert them directly
        self.collection.add(
            ids=ids,
            embeddings=embeddings_list,
            documents=documents,  # Keep the raw text in the document slot
            metadatas=metadatas
        )
        logger.info("Successfully added chunks to vector store.")

    def similarity_search(
        self, 
        query: str, 
        limit: int = 10, 
        document_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Queries Chroma DB for the top-k most semantically similar chunks.
        """
        query_vector = self.embeddings.embed_query(query)
        
        where_filter = {}
        if document_id:
            where_filter = {"document_id": document_id}
            
        results = self.collection.query(
            query_embeddings=[query_vector],
            n_results=limit,
            where=where_filter if where_filter else None
        )
        
        formatted_results = []
        if not results or not results["ids"] or not results["ids"][0]:
            return formatted_results

        # Parse query results
        ids = results["ids"][0]
        distances = results["distances"][0] if results["distances"] else [0.0] * len(ids)
        documents = results["documents"][0]
        metadatas = results["metadatas"][0]
        
        for i in range(len(ids)):
            # convert cosine distance to similarity score
            score = 1.0 - distances[i]
            formatted_results.append({
                "id": ids[i],
                "text": documents[i],
                "metadata": metadatas[i],
                "score": float(score)
            })
            
        return formatted_results

    def delete_document_chunks(self, document_id: str) -> None:
        """
        Deletes all chunks associated with a document_id.
        """
        logger.info(f"Deleting vector chunks for document_id: {document_id}")
        self.collection.delete(where={"document_id": document_id})
        logger.info(f"Vector chunks deleted successfully.")
        
    def get_collection_count(self) -> int:
        """
        Returns number of documents (chunks) in collection.
        """
        return self.collection.count()
