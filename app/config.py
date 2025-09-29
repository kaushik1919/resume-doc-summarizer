"""
Configuration Module

Centralized configuration management for the Resume Summarizer application.
"""

import os
from typing import Dict, Any


class Config:
    """Base configuration class."""
    
    # Flask Settings
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max file size
    
    # File Upload Settings
    UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), '..', 'uploads')
    ALLOWED_EXTENSIONS = {'pdf'}
    MAX_FILENAME_LENGTH = 255
    
    # Model Settings
    DEFAULT_SUMMARIZATION_MODEL = "facebook/bart-large-cnn"
    FALLBACK_SUMMARIZATION_MODEL = "sshleifer/distilbart-cnn-12-6"
    
    # Hugging Face Model Configurations
    MODEL_CONFIGS = {
        "facebook/bart-large-cnn": {
            "max_input_length": 1024,
            "max_output_length": 256,
            "min_output_length": 50,
            "do_sample": False,
            "early_stopping": True,
            "length_penalty": 2.0,
            "no_repeat_ngram_size": 3
        },
        "sshleifer/distilbart-cnn-12-6": {
            "max_input_length": 1024,
            "max_output_length": 256,
            "min_output_length": 30,
            "do_sample": False,
            "early_stopping": True,
            "length_penalty": 1.5,
            "no_repeat_ngram_size": 3
        },
        "t5-base": {
            "max_input_length": 512,
            "max_output_length": 256,
            "min_output_length": 30,
            "do_sample": True,
            "temperature": 0.7,
            "top_k": 50,
            "top_p": 0.95
        },
        "google/pegasus-xsum": {
            "max_input_length": 512,
            "max_output_length": 128,
            "min_output_length": 32,
            "do_sample": False,
            "early_stopping": True,
            "length_penalty": 1.0
        }
    }
    
    # Text Processing Settings
    MAX_TEXT_LENGTH = 50000  # Maximum text length to process
    CHUNK_SIZE = 1000  # Default chunk size for long texts
    CHUNK_OVERLAP = 100  # Overlap between chunks
    
    # Classification Settings
    MIN_SECTION_LENGTH = 10  # Minimum words for a section to be meaningful
    SKILL_CONFIDENCE_THRESHOLD = 0.5
    
    # API Settings
    API_RATE_LIMIT = "100 per minute"  # Rate limiting
    API_TIMEOUT = 300  # 5 minutes timeout for processing
    
    # Logging Settings
    LOG_LEVEL = os.environ.get('LOG_LEVEL', 'INFO')
    LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    
    # Database Settings (for future use)
    DATABASE_URL = os.environ.get('DATABASE_URL', 'sqlite:///resume_summarizer.db')
    
    # Cache Settings
    CACHE_TYPE = "simple"
    CACHE_DEFAULT_TIMEOUT = 300
    
    @classmethod
    def get_model_config(cls, model_name: str) -> Dict[str, Any]:
        """
        Get configuration for a specific model.
        
        Args:
            model_name (str): Name of the model
            
        Returns:
            Dict[str, Any]: Model configuration
        """
        return cls.MODEL_CONFIGS.get(
            model_name, 
            cls.MODEL_CONFIGS[cls.DEFAULT_SUMMARIZATION_MODEL]
        )
    
    @classmethod
    def validate_config(cls) -> bool:
        """
        Validate configuration settings.
        
        Returns:
            bool: True if configuration is valid
        """
        try:
            # Check required directories
            os.makedirs(cls.UPLOAD_FOLDER, exist_ok=True)
            
            # Validate model configurations
            for model_name, config in cls.MODEL_CONFIGS.items():
                required_keys = ['max_input_length', 'max_output_length', 'min_output_length']
                if not all(key in config for key in required_keys):
                    return False
            
            return True
        except Exception:
            return False


class DevelopmentConfig(Config):
    """Development configuration."""
    DEBUG = True
    TESTING = False
    
    # Use smaller models for faster development
    DEFAULT_SUMMARIZATION_MODEL = "sshleifer/distilbart-cnn-12-6"
    
    # More verbose logging
    LOG_LEVEL = "DEBUG"
    
    # Smaller limits for testing
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024  # 5MB


class ProductionConfig(Config):
    """Production configuration."""
    DEBUG = False
    TESTING = False
    
    # Use more secure secret key
    SECRET_KEY = os.environ.get('SECRET_KEY')
    
    def __init__(self):
        if not self.SECRET_KEY:
            raise ValueError("SECRET_KEY environment variable must be set in production")
    
    # Production-ready models
    DEFAULT_SUMMARIZATION_MODEL = "facebook/bart-large-cnn"
    
    # Production logging
    LOG_LEVEL = "WARNING"
    
    # Higher limits for production
    MAX_CONTENT_LENGTH = 50 * 1024 * 1024  # 50MB
    API_RATE_LIMIT = "200 per minute"


class TestingConfig(Config):
    """Testing configuration."""
    DEBUG = True
    TESTING = True
    
    # Use in-memory storage for testing
    UPLOAD_FOLDER = "/tmp/test_uploads"
    
    # Fast, lightweight models for testing
    DEFAULT_SUMMARIZATION_MODEL = "sshleifer/distilbart-cnn-12-6"
    
    # Reduced limits for faster tests
    MAX_CONTENT_LENGTH = 1 * 1024 * 1024  # 1MB
    MAX_TEXT_LENGTH = 5000
    API_TIMEOUT = 30


# Configuration mapping
config_mapping = {
    'development': DevelopmentConfig,
    'production': ProductionConfig,
    'testing': TestingConfig,
    'default': DevelopmentConfig
}


def get_config(config_name: str = None) -> Config:
    """
    Get configuration based on environment.
    
    Args:
        config_name (str): Configuration name
        
    Returns:
        Config: Configuration class
    """
    if config_name is None:
        config_name = os.environ.get('FLASK_ENV', 'default')
    
    return config_mapping.get(config_name, DevelopmentConfig)


# Environment-specific settings
ENVIRONMENT = os.environ.get('FLASK_ENV', 'development')
APP_CONFIG = get_config(ENVIRONMENT)
