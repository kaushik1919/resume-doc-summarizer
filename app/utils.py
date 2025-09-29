"""
Utility Functions Module

Common utility functions used across the Resume Summarizer application.
"""

import os
import re
import logging
import hashlib
from datetime import datetime
from typing import Dict, List, Any, Optional, Union, Tuple
import json
import unicodedata
from pathlib import Path


# Configure logging
logger = logging.getLogger(__name__)


def setup_logging(level: str = "INFO", log_file: Optional[str] = None) -> None:
    """
    Set up logging configuration.
    
    Args:
        level (str): Logging level
        log_file (Optional[str]): Optional log file path
    """
    log_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    
    # Configure root logger
    logging.basicConfig(
        level=getattr(logging, level.upper()),
        format=log_format,
        handlers=[
            logging.StreamHandler(),
            *([logging.FileHandler(log_file)] if log_file else [])
        ]
    )


def sanitize_filename(filename: str, max_length: int = 255) -> str:
    """
    Sanitize filename for safe storage.
    
    Args:
        filename (str): Original filename
        max_length (int): Maximum filename length
        
    Returns:
        str: Sanitized filename
    """
    # Normalize unicode characters
    filename = unicodedata.normalize('NFKD', filename)
    
    # Remove/replace problematic characters
    filename = re.sub(r'[<>:"/\\|?*]', '_', filename)
    
    # Remove control characters
    filename = ''.join(char for char in filename if ord(char) >= 32)
    
    # Limit length
    if len(filename) > max_length:
        name, ext = os.path.splitext(filename)
        name = name[:max_length - len(ext) - 1]
        filename = f"{name}{ext}"
    
    return filename.strip()


def generate_unique_filename(original_filename: str, upload_dir: str) -> str:
    """
    Generate a unique filename to avoid conflicts.
    
    Args:
        original_filename (str): Original filename
        upload_dir (str): Upload directory path
        
    Returns:
        str: Unique filename
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    name, ext = os.path.splitext(sanitize_filename(original_filename))
    
    unique_filename = f"{timestamp}_{name}{ext}"
    
    # Ensure uniqueness
    counter = 1
    while os.path.exists(os.path.join(upload_dir, unique_filename)):
        unique_filename = f"{timestamp}_{name}_{counter}{ext}"
        counter += 1
    
    return unique_filename


def calculate_file_hash(filepath: str, algorithm: str = "sha256") -> str:
    """
    Calculate hash of a file.
    
    Args:
        filepath (str): Path to file
        algorithm (str): Hash algorithm
        
    Returns:
        str: File hash
    """
    hash_obj = hashlib.new(algorithm)
    
    try:
        with open(filepath, 'rb') as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_obj.update(chunk)
        return hash_obj.hexdigest()
    except Exception as e:
        logger.error(f"Failed to calculate hash for {filepath}: {str(e)}")
        return ""


def format_file_size(size_bytes: int) -> str:
    """
    Format file size in human-readable format.
    
    Args:
        size_bytes (int): Size in bytes
        
    Returns:
        str: Formatted size string
    """
    if size_bytes == 0:
        return "0 B"
    
    size_names = ["B", "KB", "MB", "GB", "TB"]
    i = 0
    
    while size_bytes >= 1024 and i < len(size_names) - 1:
        size_bytes /= 1024.0
        i += 1
    
    return f"{size_bytes:.1f} {size_names[i]}"


def clean_text(text: str) -> str:
    """
    Clean and normalize text content.
    
    Args:
        text (str): Raw text
        
    Returns:
        str: Cleaned text
    """
    if not text:
        return ""
    
    # Normalize unicode
    text = unicodedata.normalize('NFKD', text)
    
    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text)
    
    # Remove control characters except newlines and tabs
    text = ''.join(char for char in text if ord(char) >= 32 or char in '\n\t')
    
    return text.strip()


def split_text_into_chunks(
    text: str, 
    chunk_size: int = 1000, 
    overlap: int = 100,
    split_on_sentences: bool = True
) -> List[str]:
    """
    Split text into overlapping chunks.
    
    Args:
        text (str): Text to split
        chunk_size (int): Maximum chunk size
        overlap (int): Overlap between chunks
        split_on_sentences (bool): Whether to split on sentence boundaries
        
    Returns:
        List[str]: List of text chunks
    """
    if len(text) <= chunk_size:
        return [text]
    
    chunks = []
    
    if split_on_sentences:
        # Split by sentences first
        sentences = re.split(r'[.!?]+', text)
        current_chunk = ""
        
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue
            
            # Check if adding this sentence exceeds chunk size
            if len(current_chunk) + len(sentence) + 1 > chunk_size:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                    
                    # Start new chunk with overlap
                    words = current_chunk.split()
                    if len(words) > overlap:
                        overlap_text = ' '.join(words[-overlap:])
                        current_chunk = overlap_text + " " + sentence
                    else:
                        current_chunk = sentence
                else:
                    current_chunk = sentence
            else:
                current_chunk += " " + sentence if current_chunk else sentence
        
        # Add the last chunk
        if current_chunk:
            chunks.append(current_chunk.strip())
    
    else:
        # Simple word-based chunking
        words = text.split()
        
        for i in range(0, len(words), chunk_size - overlap):
            chunk_words = words[i:i + chunk_size]
            chunks.append(' '.join(chunk_words))
    
    return [chunk for chunk in chunks if chunk.strip()]


def extract_emails(text: str) -> List[str]:
    """
    Extract email addresses from text.
    
    Args:
        text (str): Input text
        
    Returns:
        List[str]: List of email addresses
    """
    email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    return re.findall(email_pattern, text)


def extract_phone_numbers(text: str) -> List[str]:
    """
    Extract phone numbers from text.
    
    Args:
        text (str): Input text
        
    Returns:
        List[str]: List of phone numbers
    """
    phone_patterns = [
        r'\+?1?[-.\s]?\(?[0-9]{3}\)?[-.\s]?[0-9]{3}[-.\s]?[0-9]{4}',
        r'\+?[1-9]{1}[0-9]{0,3}[-.\s]?\(?[0-9]{1,4}\)?[-.\s]?[0-9]{1,4}[-.\s]?[0-9]{1,9}'
    ]
    
    phones = []
    for pattern in phone_patterns:
        phones.extend(re.findall(pattern, text))
    
    return list(set(phones))  # Remove duplicates


def extract_urls(text: str) -> List[str]:
    """
    Extract URLs from text.
    
    Args:
        text (str): Input text
        
    Returns:
        List[str]: List of URLs
    """
    url_pattern = r'https?://[^\s<>"{}|\\^`\[\]]+'
    return re.findall(url_pattern, text)


def validate_json_structure(data: Dict[str, Any], required_fields: List[str]) -> Tuple[bool, Optional[str]]:
    """
    Validate JSON data structure.
    
    Args:
        data (Dict[str, Any]): JSON data to validate
        required_fields (List[str]): List of required field names
        
    Returns:
        Tuple[bool, Optional[str]]: (is_valid, error_message)
    """
    if not isinstance(data, dict):
        return False, "Data must be a JSON object"
    
    missing_fields = [field for field in required_fields if field not in data]
    
    if missing_fields:
        return False, f"Missing required fields: {', '.join(missing_fields)}"
    
    return True, None


def safe_json_loads(json_string: str, default: Any = None) -> Any:
    """
    Safely parse JSON string.
    
    Args:
        json_string (str): JSON string to parse
        default (Any): Default value if parsing fails
        
    Returns:
        Any: Parsed JSON data or default value
    """
    try:
        return json.loads(json_string)
    except (json.JSONDecodeError, TypeError) as e:
        logger.warning(f"Failed to parse JSON: {str(e)}")
        return default


def format_processing_time(start_time: datetime, end_time: datetime = None) -> str:
    """
    Format processing time duration.
    
    Args:
        start_time (datetime): Start time
        end_time (datetime): End time (defaults to now)
        
    Returns:
        str: Formatted duration string
    """
    if end_time is None:
        end_time = datetime.now()
    
    duration = end_time - start_time
    total_seconds = duration.total_seconds()
    
    if total_seconds < 1:
        return f"{total_seconds * 1000:.0f}ms"
    elif total_seconds < 60:
        return f"{total_seconds:.1f}s"
    else:
        minutes = int(total_seconds // 60)
        seconds = total_seconds % 60
        return f"{minutes}m {seconds:.1f}s"


def create_api_response(
    success: bool = True,
    data: Any = None,
    message: str = "",
    error: str = "",
    status_code: int = 200,
    metadata: Dict[str, Any] = None
) -> Tuple[Dict[str, Any], int]:
    """
    Create standardized API response.
    
    Args:
        success (bool): Success status
        data (Any): Response data
        message (str): Success message
        error (str): Error message
        status_code (int): HTTP status code
        metadata (Dict[str, Any]): Additional metadata
        
    Returns:
        Tuple[Dict[str, Any], int]: (response_dict, status_code)
    """
    response = {
        "success": success,
        "timestamp": datetime.now().isoformat(),
    }
    
    if success:
        if data is not None:
            response["data"] = data
        if message:
            response["message"] = message
    else:
        response["error"] = error or "An error occurred"
    
    if metadata:
        response["metadata"] = metadata
    
    return response, status_code


def ensure_directory_exists(directory_path: str) -> bool:
    """
    Ensure directory exists, create if it doesn't.
    
    Args:
        directory_path (str): Directory path
        
    Returns:
        bool: True if directory exists or was created successfully
    """
    try:
        Path(directory_path).mkdir(parents=True, exist_ok=True)
        return True
    except Exception as e:
        logger.error(f"Failed to create directory {directory_path}: {str(e)}")
        return False


def cleanup_old_files(directory: str, max_age_hours: int = 24) -> int:
    """
    Clean up old files from a directory.
    
    Args:
        directory (str): Directory to clean
        max_age_hours (int): Maximum age in hours
        
    Returns:
        int: Number of files deleted
    """
    if not os.path.exists(directory):
        return 0
    
    deleted_count = 0
    cutoff_time = datetime.now().timestamp() - (max_age_hours * 3600)
    
    try:
        for filename in os.listdir(directory):
            filepath = os.path.join(directory, filename)
            
            if os.path.isfile(filepath):
                file_mtime = os.path.getmtime(filepath)
                
                if file_mtime < cutoff_time:
                    try:
                        os.remove(filepath)
                        deleted_count += 1
                        logger.info(f"Deleted old file: {filepath}")
                    except Exception as e:
                        logger.warning(f"Failed to delete {filepath}: {str(e)}")
    
    except Exception as e:
        logger.error(f"Error cleaning directory {directory}: {str(e)}")
    
    return deleted_count
