import os
from typing import List, Dict, Any
from pypdf import PdfReader
import docx
from backend.app.utils.logger import get_logger

logger = get_logger(__name__)

def parse_pdf(file_path: str) -> List[Dict[str, Any]]:
    """
    Parses a PDF file and extracts text page-by-page.
    """
    pages = []
    try:
        reader = PdfReader(file_path)
        for idx, page in enumerate(reader.pages):
            text = page.extract_text() or ""
            pages.append({
                "text": text.strip(),
                "page_number": idx + 1
            })
        logger.info(f"Successfully parsed PDF: {file_path} ({len(pages)} pages)")
    except Exception as e:
        logger.error(f"Error parsing PDF {file_path}: {e}")
        raise ValueError(f"Failed to parse PDF document: {e}")
    return pages

def parse_docx(file_path: str) -> List[Dict[str, Any]]:
    """
    Parses a DOCX file and extracts text.
    """
    try:
        doc = docx.Document(file_path)
        paragraphs = [para.text for para in doc.paragraphs if para.text.strip()]
        full_text = "\n".join(paragraphs)
        logger.info(f"Successfully parsed DOCX: {file_path}")
        return [{"text": full_text, "page_number": 1}]
    except Exception as e:
        logger.error(f"Error parsing DOCX {file_path}: {e}")
        raise ValueError(f"Failed to parse DOCX document: {e}")

def parse_text_file(file_path: str) -> List[Dict[str, Any]]:
    """
    Parses plain text and markdown files.
    """
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            text = f.read()
        logger.info(f"Successfully parsed text/md: {file_path}")
        return [{"text": text.strip(), "page_number": 1}]
    except Exception as e:
        logger.error(f"Error parsing text/md file {file_path}: {e}")
        raise ValueError(f"Failed to parse text document: {e}")

def parse_document(file_path: str) -> List[Dict[str, Any]]:
    """
    Dispatching function to parse files based on file extension.
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File not found at: {file_path}")
        
    _, ext = os.path.splitext(file_path.lower())
    
    if ext == ".pdf":
        return parse_pdf(file_path)
    elif ext == ".docx":
        return parse_docx(file_path)
    elif ext in [".txt", ".md", ".markdown"]:
        return parse_text_file(file_path)
    else:
        logger.warning(f"Unsupported file format: {ext} for path {file_path}")
        raise ValueError(f"Unsupported file extension: {ext}")
