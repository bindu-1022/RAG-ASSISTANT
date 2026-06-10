import time
from contextlib import asynccontextmanager
from fastapi import FastAPI, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import text

from backend.app.config import settings
from backend.app.models.database import init_db, get_db
from backend.app.api.router import api_router
from backend.app.utils.logger import get_logger

logger = get_logger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Handles application startup and shutdown events."""
    logger.info("Initializing relational database...")
    init_db()
    logger.info("Relational database initialized successfully.")
    yield  # Application runs here
    logger.info("Application shutting down.")

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="A production-ready Enterprise RAG system featuring Hybrid Search, Reciprocal Rank Fusion, and Flashrank reranking.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

# CORS Configuration
# React app defaults to localhost:5173 or localhost:3000
origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # For local sandbox/testing, allowing wildcard, change to origins in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# DB initialization is handled via lifespan context manager above

# Time middleware to track API speeds in logs
@app.middleware("http")
async def add_process_time_header(request, call_next):
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    response.headers["X-Process-Time"] = str(process_time)
    logger.info(f"API {request.method} {request.url.path} handled in {process_time:.4f}s")
    return response

# Central API Router Mount
app.include_router(api_router, prefix="/api")

@app.get("/api/health", tags=["Health"])
def health_check(db: Session = Depends(get_db)):
    """
    Health check endpoint to verify database connectivity.
    """
    try:
        # Simple query validation (SQLAlchemy 2.0 requires text() for raw SQL)
        db.execute(text("SELECT 1"))
        db_status = "healthy"
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
        db_status = "unhealthy"

    return {
        "status": "online",
        "database": db_status,
        "timestamp": time.time()
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.app.main:app", host="0.0.0.0", port=8000, reload=True)
