from fastapi import APIRouter
from backend.app.api.endpoints import auth, document, rag, history

api_router = APIRouter()

api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(document.router, prefix="/documents", tags=["Documents"])
api_router.include_router(rag.router, prefix="/chat", tags=["RAG Chat"])
api_router.include_router(history.router, prefix="/chat", tags=["Chat History"])
