import pytest
from unittest.mock import MagicMock
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.services.rag_service import RAGService

# Create a test client for API integration tests
client = TestClient(app)

def test_api_health_endpoint():
    """
    Tests the health check endpoint.
    """
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "online"
    assert "database" in data
    assert "timestamp" in data

def test_reciprocal_rank_fusion_logic():
    """
    Tests that the RRF algorithm correctly fuses rankings from semantic and lexical searches.
    """
    # Instantiate RAGService with a mocked database session
    mock_db = MagicMock()
    rag_service = RAGService(db=mock_db)
    
    # Define sample search lists (ordered by score/similarity descending)
    semantic_results = [
        {"id": "chunk_A", "text": "Content A", "metadata": {"filename": "doc1.txt"}},
        {"id": "chunk_B", "text": "Content B", "metadata": {"filename": "doc1.txt"}},
        {"id": "chunk_C", "text": "Content C", "metadata": {"filename": "doc1.txt"}},
    ]
    
    keyword_results = [
        {"id": "chunk_C", "text": "Content C", "metadata": {"filename": "doc1.txt"}},
        {"id": "chunk_A", "text": "Content A", "metadata": {"filename": "doc1.txt"}},
        {"id": "chunk_D", "text": "Content D", "metadata": {"filename": "doc1.txt"}},
    ]
    
    # Run Reciprocal Rank Fusion
    # k = 60 is the default parameter
    fused_results = rag_service._reciprocal_rank_fusion(
        semantic_results, 
        keyword_results, 
        k=60
    )
    
    # Assertions:
    # 1. Total unique chunks should be 4 (A, B, C, D)
    assert len(fused_results) == 4
    
    # 2. Let's calculate manual RRF scores:
    # chunk_A ranks: Semantic = 1, Keyword = 2
    # RRF(A) = 1/(60+1) + 1/(60+2) = 1/61 + 1/62 = 0.01639 + 0.01613 = 0.03252
    
    # chunk_C ranks: Semantic = 3, Keyword = 1
    # RRF(C) = 1/(60+3) + 1/(60+1) = 1/63 + 1/61 = 0.01587 + 0.01639 = 0.03226
    
    # chunk_B ranks: Semantic = 2, Keyword = None
    # RRF(B) = 1/(60+2) = 1/62 = 0.01613
    
    # chunk_D ranks: Semantic = None, Keyword = 3
    # RRF(D) = 1/(60+3) = 1/63 = 0.01587
    
    # Ranking order should be: A, C, B, D
    assert fused_results[0]["id"] == "chunk_A"
    assert fused_results[1]["id"] == "chunk_C"
    assert fused_results[2]["id"] == "chunk_B"
    assert fused_results[3]["id"] == "chunk_D"
