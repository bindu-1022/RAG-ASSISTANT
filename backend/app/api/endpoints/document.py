import os
import shutil
from typing import List
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, BackgroundTasks, status
from sqlalchemy.orm import Session

from backend.app.api.deps import get_current_user
from backend.app.models.database import get_db, User
from backend.app.models.schemas import DocumentResponse
from backend.app.services.document_service import DocumentService
from backend.app.utils.logger import get_logger

logger = get_logger(__name__)

router = APIRouter()

# Resolve local storage directory inside the workspace: RAG_Project/uploads
UPLOAD_DIR = os.path.abspath(
    os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))), 
        "uploads"
    )
)
os.makedirs(UPLOAD_DIR, exist_ok=True)

# Valid file extensions
SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt", ".md", ".markdown"}

@router.post("/upload", response_model=DocumentResponse, status_code=status.HTTP_202_ACCEPTED)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Uploads a document. Validates file extension, registers in database,
    saves to local disk, and initiates asynchronous indexing in a background task.
    """
    _, ext = os.path.splitext(file.filename.lower())
    if ext not in SUPPORTED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file format. Supported extensions: {', '.join(SUPPORTED_EXTENSIONS)}"
        )

    # 1. Create Document Service instance
    doc_service = DocumentService(db)

    # Read content length (file size)
    # Seek to end to get size, then back to beginning
    file.file.seek(0, os.SEEK_END)
    file_size = file.file.tell()
    file.file.seek(0)

    # Cap size at 15MB for local testing security
    if file_size > 15 * 1024 * 1024:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File size exceeds the 15MB maximum limit."
        )

    # 2. Insert record in SQLite
    db_doc = doc_service.create_document(
        filename=file.filename,
        file_type=ext.replace(".", ""),
        file_size=file_size,
        user_id=current_user.id
    )

    # 3. Save physical file to disk: uploads/{doc_id}_{filename}
    file_path = os.path.join(UPLOAD_DIR, f"{db_doc.id}_{file.filename}")
    try:
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        logger.info(f"Saved file to disk: {file_path}")
    except Exception as e:
        # Rollback SQLite entry if disk write fails
        db.delete(db_doc)
        db.commit()
        logger.error(f"Error saving uploaded file: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Could not save file to disk: {e}"
        )

    # 4. Trigger asynchronous processing via background task
    background_tasks.add_task(
        doc_service.index_document,
        doc_id=db_doc.id,
        file_path=file_path,
        filename=file.filename
    )

    return db_doc


@router.get("", response_model=List[DocumentResponse])
def get_documents(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Lists all documents uploaded by the current authenticated user.
    """
    doc_service = DocumentService(db)
    return doc_service.list_user_documents(current_user.id)


@router.delete("/{doc_id}")
def delete_document(
    doc_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Deletes an uploaded document and removes its vector indexes.
    """
    doc_service = DocumentService(db)
    success = doc_service.delete_document(doc_id, current_user.id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found or unauthorized to delete"
        )
    return {"status": "success", "message": f"Document {doc_id} successfully deleted"}
