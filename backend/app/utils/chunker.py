from typing import List, Dict, Any
from langchain_text_splitters import RecursiveCharacterTextSplitter
from backend.app.utils.logger import get_logger

logger = get_logger(__name__)

class AdvancedChunker:
    def __init__(self, chunk_size: int = 600, chunk_overlap: int = 120):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap,
            length_function=len,
            separators=["\n\n", "\n", " ", ""]
        )

    def chunk_document_pages(
        self, 
        pages: List[Dict[str, Any]], 
        filename: str, 
        document_id: str
    ) -> List[Dict[str, Any]]:
        """
        Chunks parsed pages and attaches metadata.
        Each chunk is formatted with a context prefix to enrich its embedding.
        """
        chunks = []
        chunk_idx = 0

        for page in pages:
            text = page["text"]
            page_num = page["page_number"]
            
            if not text.strip():
                continue
                
            # Split page text into segments
            splits = self.splitter.split_text(text)
            
            for split in splits:
                # Context enrichment (Prefixing)
                # Helps the LLM and Embeddings understand context out-of-context
                context_prefix = f"[Source: {filename} | Page: {page_num}]\n"
                enriched_text = context_prefix + split
                
                chunk_data = {
                    "id": f"{document_id}_chunk_{chunk_idx}",
                    "text": split,                    # Raw text of the chunk
                    "enriched_text": enriched_text,    # Prefix-enriched text for embedding & LLM
                    "metadata": {
                        "document_id": document_id,
                        "filename": filename,
                        "page_number": page_num,
                        "chunk_index": chunk_idx,
                    }
                }
                chunks.append(chunk_data)
                chunk_idx += 1
                
        logger.info(f"Chunked document '{filename}' into {len(chunks)} chunks.")
        return chunks
