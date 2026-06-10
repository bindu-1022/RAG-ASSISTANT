import os
from sqlalchemy.orm import Session
from typing import List, Optional
from backend.app.models.database import Document
from backend.app.utils.parser import parse_document
from backend.app.utils.chunker import AdvancedChunker
from backend.app.vectorstore.vector_manager import VectorManager
from backend.app.utils.logger import get_logger

logger = get_logger(__name__)

class DocumentService:
    def __init__(self, db: Session):
        self.db = db
        self.vector_manager = VectorManager()
        self.chunker = AdvancedChunker()

    def create_document(
        self, 
        filename: str, 
        file_type: str, 
        file_size: int, 
        user_id: int
    ) -> Document:
        """
        Creates a document record in the database with status 'uploaded'.
        """
        db_doc = Document(
            filename=filename,
            file_type=file_type,
            file_size=file_size,
            status="uploaded",
            user_id=user_id
        )
        self.db.add(db_doc)
        self.db.commit()
        self.db.refresh(db_doc)
        logger.info(f"Created document record: {db_doc.id} for user: {user_id}")
        return db_doc

    def get_document(self, doc_id: str) -> Optional[Document]:
        """
        Retrieves a document by ID.
        """
        return self.db.query(Document).filter(Document.id == doc_id).first()

    def list_user_documents(self, user_id: int) -> List[Document]:
        """
        Lists all documents uploaded by a specific user.
        """
        return self.db.query(Document).filter(Document.user_id == user_id).order_by(Document.created_at.desc()).all()

    def index_document(self, doc_id: str, file_path: str, filename: str) -> None:
        """
        Processes a file: parses text, generates chunks, embeds, and indexes in Chroma.
        Intended to run asynchronously in a FastAPI background task.
        """
        db_doc = self.get_document(doc_id)
        if not db_doc:
            logger.error(f"Document with ID {doc_id} not found in database.")
            return

        try:
            # 1. Update status to 'processing'
            db_doc.status = "processing"
            self.db.commit()
            self.db.refresh(db_doc)
            logger.info(f"Indexing started for doc_id {doc_id}")

            # 2. Parse text page by page
            pages = parse_document(file_path)
            if not pages:
                raise ValueError("Parsed file yielded no text.")

            # 3. Create chunks with metadata
            chunks = self.chunker.chunk_document_pages(
                pages=pages,
                filename=filename,
                document_id=doc_id
            )
            
            # 4. Insert chunks into Chroma DB
            self.vector_manager.add_chunks(chunks)

            # 5. Mark as indexed
            db_doc.status = "indexed"
            db_doc.error_message = None
            self.db.commit()
            logger.info(f"Successfully indexed document {doc_id}")

        except Exception as e:
            logger.error(f"Failed to index document {doc_id}: {e}", exc_info=True)
            db_doc.status = "failed"
            db_doc.error_message = str(e)
            self.db.commit()

    def delete_document(self, doc_id: str, user_id: int) -> bool:
        """
        Deletes a document: purges vector store, removes file from disk, deletes database entry.
        """
        db_doc = self.db.query(Document).filter(
            Document.id == doc_id, 
            Document.user_id == user_id
        ).first()
        
        if not db_doc:
            logger.warning(f"Document {doc_id} not found or user {user_id} unauthorized to delete.")
            return False

        # 1. Delete vector embeddings
        try:
            self.vector_manager.delete_document_chunks(doc_id)
        except Exception as e:
            logger.error(f"Error deleting chunks for doc {doc_id}: {e}")
            # Continue deletion anyway to avoid orphans in DB

        # 2. Delete file from local storage if it exists
        upload_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "uploads")
        file_path = os.path.join(upload_dir, f"{doc_id}_{db_doc.filename}")
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
                logger.info(f"Removed physical file: {file_path}")
            except Exception as e:
                logger.error(f"Error deleting file from disk: {e}")

        # 3. Delete database record
        self.db.delete(db_doc)
        self.db.commit()
        logger.info(f"Successfully deleted document record {doc_id} from DB.")
        return True
