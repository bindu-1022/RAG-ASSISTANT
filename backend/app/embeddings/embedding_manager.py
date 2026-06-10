from langchain_openai import OpenAIEmbeddings
from llama_index.embeddings.openai import OpenAIEmbedding
from backend.app.config import settings
from backend.app.utils.logger import get_logger

logger = get_logger(__name__)

def get_langchain_embeddings() -> OpenAIEmbeddings:
    """
    Returns an instance of LangChain OpenAIEmbeddings.
    """
    if not settings.OPENAI_API_KEY or settings.OPENAI_API_KEY == "your-openai-api-key-here":
        logger.warning("OPENAI_API_KEY is not set. Embedding operations may fail.")
        
    return OpenAIEmbeddings(
        model=settings.OPENAI_EMBEDDING_MODEL,
        api_key=settings.OPENAI_API_KEY
    )

def get_llamaindex_embeddings() -> OpenAIEmbedding:
    """
    Returns an instance of LlamaIndex OpenAIEmbedding.
    """
    if not settings.OPENAI_API_KEY or settings.OPENAI_API_KEY == "your-openai-api-key-here":
        logger.warning("OPENAI_API_KEY is not set. Embedding operations may fail.")
        
    return OpenAIEmbedding(
        model=settings.OPENAI_EMBEDDING_MODEL,
        api_key=settings.OPENAI_API_KEY
    )
