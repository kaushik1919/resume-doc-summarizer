"""
Error Handling and Validation Module

Custom exceptions and validation functions for the Resume Summarizer application.
"""

import os
import re
import logging
from typing import Any, Dict, List, Optional, Union
from werkzeug.datastructures import FileStorage


# Configure logging
logger = logging.getLogger(__name__)


class ResumeProcessingError(Exception):
    """Base exception for resume processing errors."""
    
    def __init__(self, message: str, error_code: str = "PROCESSING_ERROR"):
        self.message = message
        self.error_code = error_code
        super().__init__(self.message)


class FileValidationError(ResumeProcessingError):
    """Exception raised for file validation errors."""
    
    def __init__(self, message: str, filename: str = ""):
        self.filename = filename
        super().__init__(message, "FILE_VALIDATION_ERROR")


class TextExtractionError(ResumeProcessingError):
    """Exception raised for text extraction errors."""
    
    def __init__(self, message: str, filepath: str = ""):
        self.filepath = filepath
        super().__init__(message, "TEXT_EXTRACTION_ERROR")


class ClassificationError(ResumeProcessingError):
    """Exception raised for text classification errors."""
    
    def __init__(self, message: str):
        super().__init__(message, "CLASSIFICATION_ERROR")


class SummarizationError(ResumeProcessingError):
    """Exception raised for summarization errors."""
    
    def __init__(self, message: str, model_name: str = ""):
        self.model_name = model_name
        super().__init__(message, "SUMMARIZATION_ERROR")


class APIValidationError(ResumeProcessingError):
    """Exception raised for API validation errors."""
    
    def __init__(self, message: str, field: str = ""):
        self.field = field
        super().__init__(message, "API_VALIDATION_ERROR")


class FileValidator:
    """Validator for uploaded files."""
    
    ALLOWED_EXTENSIONS = {'pdf'}
    MAX_FILE_SIZE = 16 * 1024 * 1024  # 16MB
    MIN_FILE_SIZE = 100  # 100 bytes
    
    @classmethod
    def validate_file(cls, file: FileStorage) -> Dict[str, Any]:
        """
        Validate uploaded file.
        
        Args:
            file (FileStorage): Uploaded file object
            
        Returns:
            Dict[str, Any]: Validation result
            
        Raises:
            FileValidationError: If validation fails
        """
        try:
            # Check if file exists
            if not file:
                raise FileValidationError("No file provided")
            
            # Check filename
            if not file.filename or file.filename == '':
                raise FileValidationError("No filename provided")
            
            filename = file.filename.lower()
            
            # Check file extension
            if '.' not in filename:
                raise FileValidationError("File has no extension", file.filename)
            
            extension = filename.rsplit('.', 1)[1]
            if extension not in cls.ALLOWED_EXTENSIONS:
                raise FileValidationError(
                    f"File type '{extension}' not allowed. Supported formats: {', '.join(cls.ALLOWED_EXTENSIONS)}",
                    file.filename
                )
            
            # Check file size
            file.seek(0, 2)  # Seek to end
            file_size = file.tell()
            file.seek(0)  # Reset to beginning
            
            if file_size < cls.MIN_FILE_SIZE:
                raise FileValidationError(
                    f"File too small ({file_size} bytes). Minimum size: {cls.MIN_FILE_SIZE} bytes",
                    file.filename
                )
            
            if file_size > cls.MAX_FILE_SIZE:
                raise FileValidationError(
                    f"File too large ({file_size} bytes). Maximum size: {cls.MAX_FILE_SIZE} bytes",
                    file.filename
                )
            
            # Basic content validation for PDF
            if extension == 'pdf':
                file_header = file.read(8)
                file.seek(0)  # Reset
                
                if not file_header.startswith(b'%PDF'):
                    raise FileValidationError("Invalid PDF file format", file.filename)
            
            return {
                "valid": True,
                "filename": file.filename,
                "size": file_size,
                "extension": extension
            }
            
        except FileValidationError:
            raise
        except Exception as e:
            logger.error(f"Unexpected error during file validation: {str(e)}")
            raise FileValidationError(f"File validation failed: {str(e)}", getattr(file, 'filename', ''))


class TextValidator:
    """Validator for text content."""
    
    MIN_TEXT_LENGTH = 10
    MAX_TEXT_LENGTH = 100000
    
    @classmethod
    def validate_text_input(cls, text: str, field_name: str = "text") -> str:
        """
        Validate text input.
        
        Args:
            text (str): Text to validate
            field_name (str): Name of the field for error messages
            
        Returns:
            str: Cleaned and validated text
            
        Raises:
            APIValidationError: If validation fails
        """
        if not text:
            raise APIValidationError(f"'{field_name}' is required", field_name)
        
        if not isinstance(text, str):
            raise APIValidationError(f"'{field_name}' must be a string", field_name)
        
        # Clean text
        cleaned_text = text.strip()
        
        if len(cleaned_text) < cls.MIN_TEXT_LENGTH:
            raise APIValidationError(
                f"'{field_name}' too short. Minimum length: {cls.MIN_TEXT_LENGTH} characters",
                field_name
            )
        
        if len(cleaned_text) > cls.MAX_TEXT_LENGTH:
            raise APIValidationError(
                f"'{field_name}' too long. Maximum length: {cls.MAX_TEXT_LENGTH} characters",
                field_name
            )
        
        return cleaned_text
    
    @classmethod
    def validate_json_payload(cls, data: Dict[str, Any], required_fields: List[str]) -> Dict[str, Any]:
        """
        Validate JSON payload.
        
        Args:
            data (Dict[str, Any]): JSON data to validate
            required_fields (List[str]): List of required fields
            
        Returns:
            Dict[str, Any]: Validated data
            
        Raises:
            APIValidationError: If validation fails
        """
        if not data:
            raise APIValidationError("Request body is required")
        
        if not isinstance(data, dict):
            raise APIValidationError("Request body must be a JSON object")
        
        # Check required fields
        missing_fields = [field for field in required_fields if field not in data]
        if missing_fields:
            raise APIValidationError(f"Missing required fields: {', '.join(missing_fields)}")
        
        return data


class ParameterValidator:
    """Validator for API parameters."""
    
    @classmethod
    def validate_summarization_params(cls, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Validate summarization parameters.
        
        Args:
            data (Dict[str, Any]): Parameters to validate
            
        Returns:
            Dict[str, Any]: Validated parameters
            
        Raises:
            APIValidationError: If validation fails
        """
        validated = {}
        
        # Validate max_length
        if 'max_length' in data:
            max_length = data['max_length']
            if not isinstance(max_length, int) or max_length < 10 or max_length > 1024:
                raise APIValidationError("'max_length' must be an integer between 10 and 1024", "max_length")
            validated['max_length'] = max_length
        
        # Validate min_length
        if 'min_length' in data:
            min_length = data['min_length']
            if not isinstance(min_length, int) or min_length < 5 or min_length > 512:
                raise APIValidationError("'min_length' must be an integer between 5 and 512", "min_length")
            validated['min_length'] = min_length
        
        # Validate model name
        if 'model' in data:
            model_name = data['model']
            if not isinstance(model_name, str) or not model_name.strip():
                raise APIValidationError("'model' must be a non-empty string", "model")
            validated['model'] = model_name.strip()
        
        # Ensure min_length <= max_length
        if 'min_length' in validated and 'max_length' in validated:
            if validated['min_length'] >= validated['max_length']:
                raise APIValidationError("'min_length' must be less than 'max_length'")
        
        return validated


def handle_processing_error(error: Exception) -> Dict[str, Any]:
    """
    Handle processing errors and return standardized error response.
    
    Args:
        error (Exception): The error that occurred
        
    Returns:
        Dict[str, Any]: Error response dictionary
    """
    if isinstance(error, ResumeProcessingError):
        return {
            "success": False,
            "error": error.message,
            "error_code": error.error_code,
            "error_type": type(error).__name__
        }
    else:
        logger.error(f"Unexpected error: {str(error)}", exc_info=True)
        return {
            "success": False,
            "error": "An unexpected error occurred",
            "error_code": "INTERNAL_ERROR",
            "error_type": "InternalError"
        }


def validate_file_path(filepath: str) -> bool:
    """
    Validate file path for security.
    
    Args:
        filepath (str): File path to validate
        
    Returns:
        bool: True if path is safe
    """
    try:
        # Check if file exists
        if not os.path.exists(filepath):
            return False
        
        # Check if it's actually a file
        if not os.path.isfile(filepath):
            return False
        
        # Check for path traversal attacks
        real_path = os.path.realpath(filepath)
        if not real_path.startswith(os.path.realpath(os.getcwd())):
            return False
        
        return True
        
    except Exception as e:
        logger.warning(f"File path validation error: {str(e)}")
        return False


def sanitize_error_message(message: str) -> str:
    """
    Sanitize error message to prevent information leakage.
    
    Args:
        message (str): Original error message
        
    Returns:
        str: Sanitized error message
    """
    # Remove file paths
    message = re.sub(r'[/\\][\w\-_./\\]+', '[REDACTED_PATH]', message)
    
    # Remove IP addresses
    message = re.sub(r'\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b', '[REDACTED_IP]', message)
    
    # Remove potential secrets (sequences of 20+ alphanumeric characters)
    message = re.sub(r'\b[a-zA-Z0-9]{20,}\b', '[REDACTED_TOKEN]', message)
    
    return message
