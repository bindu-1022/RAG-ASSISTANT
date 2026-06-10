from pydantic import BaseModel, EmailStr, Field, ConfigDict
from typing import List, Optional, Dict, Any
from datetime import datetime

# --- User Schemas ---
class UserBase(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr

class UserCreate(UserBase):
    password: str = Field(..., min_length=6)

class UserResponse(UserBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    is_active: bool
    created_at: datetime

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: Optional[str] = None
    user_id: Optional[int] = None

class LoginRequest(BaseModel):
    username: str
    password: str


# --- Document Schemas ---
class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    filename: str
    file_type: str
    file_size: int
    status: str
    error_message: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    user_id: int


# --- Chat & RAG Schemas ---
class SourceCitation(BaseModel):
    filename: str
    page: Optional[int] = None
    text_snippet: str
    score: Optional[float] = None

class ChatMessageCreate(BaseModel):
    role: str  # user or assistant
    content: str
    sources: Optional[List[SourceCitation]] = None

class ChatMessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    session_id: str
    role: str
    content: str
    sources: Optional[List[Dict[str, Any]]] = None
    created_at: datetime

class ChatSessionCreate(BaseModel):
    title: str

class ChatSessionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    created_at: datetime
    updated_at: datetime
    user_id: int

class AskRequest(BaseModel):
    session_id: Optional[str] = None
    question: str
    stream: bool = False
    top_k: int = 4

class AskResponse(BaseModel):
    answer: str
    sources: List[SourceCitation]
    session_id: str
    history: List[ChatMessageResponse] = []
