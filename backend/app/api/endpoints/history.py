from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.app.api.deps import get_current_user
from backend.app.models.database import get_db, User
from backend.app.models.schemas import ChatSessionResponse, ChatSessionCreate, ChatMessageResponse
from backend.app.services.chat_service import ChatService
from backend.app.utils.logger import get_logger

logger = get_logger(__name__)

router = APIRouter()

@router.get("/sessions", response_model=List[ChatSessionResponse])
def get_sessions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Retrieves all past chat sessions for the current user.
    """
    chat_service = ChatService(db)
    return chat_service.list_sessions(current_user.id)


@router.post("/sessions", response_model=ChatSessionResponse, status_code=status.HTTP_201_CREATED)
def create_session(
    session_in: ChatSessionCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Creates a new chat session.
    """
    chat_service = ChatService(db)
    return chat_service.create_session(
        user_id=current_user.id,
        title=session_in.title
    )


@router.get("/sessions/{session_id}/history", response_model=List[ChatMessageResponse])
def get_session_history(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Fetches the full message history for a specific session.
    """
    chat_service = ChatService(db)
    # Validate session ownership
    session = chat_service.get_session(session_id, current_user.id)
    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Chat session not found or access unauthorized"
        )
    return chat_service.get_session_history(session_id)


@router.delete("/sessions/{session_id}")
def delete_session(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Deletes a chat session.
    """
    chat_service = ChatService(db)
    success = chat_service.delete_session(session_id, current_user.id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Session not found or unauthorized to delete"
        )
    return {"status": "success", "message": f"Session {session_id} successfully deleted"}
