from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
from backend.app.models.database import ChatSession, ChatMessage
from backend.app.utils.logger import get_logger

logger = get_logger(__name__)

class ChatService:
    def __init__(self, db: Session):
        self.db = db

    def create_session(self, user_id: int, title: str = "New Conversation") -> ChatSession:
        """
        Creates a new chat session.
        """
        session = ChatSession(
            title=title,
            user_id=user_id
        )
        self.db.add(session)
        self.db.commit()
        self.db.refresh(session)
        logger.info(f"Created chat session: {session.id} for user: {user_id}")
        return session

    def get_session(self, session_id: str, user_id: int) -> Optional[ChatSession]:
        """
        Retrieves a specific chat session if it belongs to the user.
        """
        return self.db.query(ChatSession).filter(
            ChatSession.id == session_id,
            ChatSession.user_id == user_id
        ).first()

    def list_sessions(self, user_id: int) -> List[ChatSession]:
        """
        Lists all chat sessions for a user, sorted by update time.
        """
        return self.db.query(ChatSession).filter(
            ChatSession.user_id == user_id
        ).order_by(ChatSession.updated_at.desc()).all()

    def delete_session(self, session_id: str, user_id: int) -> bool:
        """
        Deletes a chat session and its associated messages.
        """
        session = self.get_session(session_id, user_id)
        if not session:
            logger.warning(f"Session {session_id} not found or user {user_id} unauthorized to delete.")
            return False

        self.db.delete(session)
        self.db.commit()
        logger.info(f"Deleted chat session {session_id} from DB.")
        return True

    def add_message(
        self, 
        session_id: str, 
        role: str, 
        content: str, 
        sources: Optional[List[Dict[str, Any]]] = None
    ) -> ChatMessage:
        """
        Adds a message to an active chat session and updates the session's updated_at timestamp.
        """
        # Ensure session exists
        session = self.db.query(ChatSession).filter(ChatSession.id == session_id).first()
        if not session:
            raise ValueError(f"Chat session {session_id} does not exist.")

        message = ChatMessage(
            session_id=session_id,
            role=role,
            content=content,
            sources=sources
        )
        self.db.add(message)
        
        # Touch session update time
        import datetime
        session.updated_at = datetime.datetime.utcnow()
        
        # Auto-rename title if it's default and this is the first message
        if session.title == "New Conversation" and role == "user":
            # Truncate to first 40 chars
            session.title = content[:40] + ("..." if len(content) > 40 else "")

        self.db.commit()
        self.db.refresh(message)
        return message

    def get_session_history(self, session_id: str) -> List[ChatMessage]:
        """
        Gets all messages in chronological order for a session.
        """
        return self.db.query(ChatMessage).filter(
            ChatMessage.session_id == session_id
        ).order_by(ChatMessage.created_at.asc()).all()
