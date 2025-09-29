"""
PDF Parser Module

This module provides functionality to extract text from PDF files using
both PyPDF2 and pdfplumber libraries with fallback mechanisms.
"""

import os
import logging
from typing import Optional, Dict, Any
import PyPDF2
import pdfplumber
from io import BytesIO

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class PDFParser:
    """
    A robust PDF parser that uses multiple extraction methods
    to ensure maximum text extraction success.
    """
    
    def __init__(self):
        self.supported_formats = ['.pdf']
    
    def extract_text_pypdf2(self, file_path: str) -> str:
        """
        Extract text from PDF using PyPDF2.
        
        Args:
            file_path (str): Path to the PDF file
            
        Returns:
            str: Extracted text content
        """
        try:
            text = ""
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                
                for page_num in range(len(pdf_reader.pages)):
                    page = pdf_reader.pages[page_num]
                    text += page.extract_text() + "\n"
                    
            return text.strip()
        
        except Exception as e:
            logger.error(f"PyPDF2 extraction failed: {str(e)}")
            return ""
    
    def extract_text_pdfplumber(self, file_path: str) -> str:
        """
        Extract text from PDF using pdfplumber (better for complex layouts).
        
        Args:
            file_path (str): Path to the PDF file
            
        Returns:
            str: Extracted text content
        """
        try:
            text = ""
            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
                        
            return text.strip()
        
        except Exception as e:
            logger.error(f"pdfplumber extraction failed: {str(e)}")
            return ""
    
    def extract_text_from_bytes(self, file_bytes: bytes) -> str:
        """
        Extract text from PDF bytes (for uploaded files).
        
        Args:
            file_bytes (bytes): PDF file as bytes
            
        Returns:
            str: Extracted text content
        """
        try:
            # Try pdfplumber first (usually better results)
            text = ""
            with pdfplumber.open(BytesIO(file_bytes)) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
            
            if text.strip():
                return text.strip()
            
            # Fallback to PyPDF2
            pdf_reader = PyPDF2.PdfReader(BytesIO(file_bytes))
            for page_num in range(len(pdf_reader.pages)):
                page = pdf_reader.pages[page_num]
                text += page.extract_text() + "\n"
                
            return text.strip()
        
        except Exception as e:
            logger.error(f"Byte extraction failed: {str(e)}")
            return ""
    
    def extract_text(self, file_path: str, method: str = "auto") -> Dict[str, Any]:
        """
        Extract text from PDF with multiple methods and metadata.
        
        Args:
            file_path (str): Path to the PDF file
            method (str): Extraction method ("auto", "pypdf2", "pdfplumber")
            
        Returns:
            Dict[str, Any]: Dictionary containing extracted text and metadata
        """
        if not os.path.exists(file_path):
            return {
                "success": False,
                "error": "File not found",
                "text": "",
                "method_used": None,
                "page_count": 0
            }
        
        if not file_path.lower().endswith('.pdf'):
            return {
                "success": False,
                "error": "File is not a PDF",
                "text": "",
                "method_used": None,
                "page_count": 0
            }
        
        text = ""
        method_used = None
        page_count = 0
        
        try:
            # Get page count
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                page_count = len(pdf_reader.pages)
        except:
            pass
        
        if method == "auto":
            # Try pdfplumber first (better for complex layouts)
            text = self.extract_text_pdfplumber(file_path)
            method_used = "pdfplumber"
            
            # If pdfplumber fails or returns empty, try PyPDF2
            if not text.strip():
                text = self.extract_text_pypdf2(file_path)
                method_used = "pypdf2"
                
        elif method == "pdfplumber":
            text = self.extract_text_pdfplumber(file_path)
            method_used = "pdfplumber"
            
        elif method == "pypdf2":
            text = self.extract_text_pypdf2(file_path)
            method_used = "pypdf2"
        
        success = bool(text.strip())
        
        return {
            "success": success,
            "error": None if success else "No text could be extracted",
            "text": text,
            "method_used": method_used,
            "page_count": page_count,
            "file_size": os.path.getsize(file_path) if os.path.exists(file_path) else 0
        }
    
    def validate_pdf(self, file_path: str) -> Dict[str, Any]:
        """
        Validate if the file is a proper PDF.
        
        Args:
            file_path (str): Path to the file
            
        Returns:
            Dict[str, Any]: Validation results
        """
        if not os.path.exists(file_path):
            return {"valid": False, "error": "File not found"}
        
        if not file_path.lower().endswith('.pdf'):
            return {"valid": False, "error": "File extension is not .pdf"}
        
        try:
            with open(file_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                page_count = len(pdf_reader.pages)
                
            return {
                "valid": True,
                "error": None,
                "page_count": page_count,
                "file_size": os.path.getsize(file_path)
            }
            
        except Exception as e:
            return {"valid": False, "error": f"Invalid PDF file: {str(e)}"}


def main():
    """Test function for the PDF parser."""
    parser = PDFParser()
    
    # Example usage
    test_file = "test_resume.pdf"
    if os.path.exists(test_file):
        result = parser.extract_text(test_file)
        print(f"Extraction successful: {result['success']}")
        print(f"Method used: {result['method_used']}")
        print(f"Page count: {result['page_count']}")
        print(f"Text preview: {result['text'][:200]}...")
    else:
        print("No test PDF file found.")


if __name__ == "__main__":
    main()
