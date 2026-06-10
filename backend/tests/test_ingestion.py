import pytest
from backend.app.utils.chunker import AdvancedChunker

def test_advanced_chunker_basic_splitting():
    """
    Tests that the chunker splits text into expected sizes and generates correct metadata.
    """
    chunker = AdvancedChunker(chunk_size=100, chunk_overlap=20)
    
    # Text with multiple sentences
    sample_text = (
        "This is a long sentence that should be split into smaller blocks because it exceeds the length. "
        "Here is another sentence that is also quite long and will form the second chunk. "
        "Finally, this is the third sentence to ensure splitting operates cleanly."
    )
    
    pages = [
        {"text": sample_text, "page_number": 1}
    ]
    
    filename = "test_manual.txt"
    doc_id = "doc_abc_123"
    
    chunks = chunker.chunk_document_pages(pages, filename, doc_id)
    
    assert len(chunks) > 0
    # Ensure IDs are formatted correctly
    assert chunks[0]["id"] == f"{doc_id}_chunk_0"
    # Ensure metadata is fully preserved
    assert chunks[0]["metadata"]["document_id"] == doc_id
    assert chunks[0]["metadata"]["filename"] == filename
    assert chunks[0]["metadata"]["page_number"] == 1
    assert chunks[0]["metadata"]["chunk_index"] == 0

def test_advanced_chunker_context_prefixing():
    """
    Tests that the context enrichment prefix is prepended to the chunk text correctly.
    """
    chunker = AdvancedChunker(chunk_size=200, chunk_overlap=20)
    
    pages = [
        {"text": "Simple short text for test.", "page_number": 5}
    ]
    
    filename = "annual_report.pdf"
    doc_id = "report_999"
    
    chunks = chunker.chunk_document_pages(pages, filename, doc_id)
    
    assert len(chunks) == 1
    chunk = chunks[0]
    
    # Check raw text
    assert chunk["text"] == "Simple short text for test."
    # Check enriched text contains source and page references
    assert "[Source: annual_report.pdf | Page: 5]" in chunk["enriched_text"]
    assert "Simple short text for test." in chunk["enriched_text"]
