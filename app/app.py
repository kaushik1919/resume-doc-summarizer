"""
Flask REST API for Resume and Document Summarizer

This module provides REST endpoints for uploading, processing, and summarizing
resume and document files using the modular components.
"""

import os
import logging
from datetime import datetime
from typing import Dict, Any, Optional
from werkzeug.utils import secure_filename
from werkzeug.datastructures import FileStorage
import tempfile

from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS

# Import our custom modules
try:
    from modules.pdf_parser import PDFParser
    from modules.text_classifier import ResumeTextClassifier  
    from modules.summarizer import ResumeSummarizer
    from model_manager import get_model_manager, ModelRegistry
    from config import get_config
    from utils import create_api_response, format_processing_time
    from validators import FileValidator, TextValidator, handle_processing_error
except ImportError as e:
    # Fallback for direct execution
    import sys
    sys.path.append(os.path.dirname(__file__))
    try:
        from modules.pdf_parser import PDFParser
        from modules.text_classifier import ResumeTextClassifier
        from modules.summarizer import ResumeSummarizer
        from model_manager import get_model_manager, ModelRegistry
        from config import get_config
        from utils import create_api_response, format_processing_time
        from validators import FileValidator, TextValidator, handle_processing_error
    except ImportError as import_error:
        logger.error(f"Failed to import required modules: {import_error}")
        # Initialize with None to handle gracefully
        PDFParser = None
        ResumeTextClassifier = None
        ResumeSummarizer = None

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize configuration
try:
    app_config = get_config()
    logger.info(f"Loaded configuration for environment: {os.getenv('FLASK_ENV', 'development')}")
except Exception as e:
    logger.warning(f"Failed to load configuration: {e}")
    app_config = None

# Initialize Flask app
app = Flask(__name__)
CORS(app)  # Enable CORS for all routes

# Configuration
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
app.config['UPLOAD_FOLDER'] = os.path.join(os.path.dirname(__file__), '..', 'uploads')
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')

# Ensure upload folder exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Initialize processing modules with proper error handling
processing_modules = {
    'pdf_parser': None,
    'text_classifier': None, 
    'summarizer': None,
    'model_manager': None
}

def initialize_modules():
    """Initialize all processing modules with proper error handling."""
    global processing_modules
    
    try:
        if PDFParser:
            processing_modules['pdf_parser'] = PDFParser()
            logger.info("✓ PDF Parser initialized")
        else:
            logger.error("✗ PDF Parser class not available")
            
        if ResumeTextClassifier:
            processing_modules['text_classifier'] = ResumeTextClassifier()
            logger.info("✓ Text Classifier initialized")
        else:
            logger.error("✗ Text Classifier class not available")
            
        if ResumeSummarizer:
            processing_modules['summarizer'] = ResumeSummarizer()
            logger.info("✓ Summarizer initialized")
        else:
            logger.error("✗ Summarizer class not available")
            
        # Initialize model manager
        try:
            processing_modules['model_manager'] = get_model_manager()
            logger.info("✓ Model Manager initialized")
        except Exception as e:
            logger.error(f"✗ Model Manager initialization failed: {e}")
            
        initialized_count = sum(1 for module in processing_modules.values() if module is not None)
        logger.info(f"Initialized {initialized_count}/4 processing modules")
        
    except Exception as e:
        logger.error(f"Critical error during module initialization: {str(e)}")

# Initialize modules
initialize_modules()

# Convenience accessors
pdf_parser = processing_modules.get('pdf_parser')
text_classifier = processing_modules.get('text_classifier')
summarizer = processing_modules.get('summarizer')
model_manager = processing_modules.get('model_manager')

# Allowed file extensions
ALLOWED_EXTENSIONS = {'pdf'}


def allowed_file(filename: str) -> bool:
    """Check if file extension is allowed."""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def save_uploaded_file(file: FileStorage) -> Optional[str]:
    """
    Save uploaded file and return the file path.
    
    Args:
        file (FileStorage): Uploaded file object
        
    Returns:
        Optional[str]: File path if successful, None otherwise
    """
    if not file or not file.filename:
        return None
    
    if not allowed_file(file.filename):
        return None
    
    # Generate secure filename with timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = secure_filename(file.filename)
    name, ext = os.path.splitext(filename)
    secure_name = f"{timestamp}_{name}{ext}"
    
    filepath = os.path.join(app.config['UPLOAD_FOLDER'], secure_name)
    
    try:
        file.save(filepath)
        return filepath
    except Exception as e:
        logger.error(f"Failed to save file: {str(e)}")
        return None


@app.route('/', methods=['GET'])
def index():
    """Root endpoint with API information."""
    return jsonify({
        'message': 'Resume and Document Summarizer API',
        'version': '1.0.0',
        'endpoints': {
            'POST /upload': 'Upload and process a PDF file',
            'POST /summarize': 'Summarize provided text',
            'GET /health': 'API health check',
            'GET /': 'This endpoint'
        },
        'supported_formats': list(ALLOWED_EXTENSIONS),
        'max_file_size': '16MB'
    })


@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint."""
    modules_status = {
        'pdf_parser': pdf_parser is not None,
        'text_classifier': text_classifier is not None,
        'summarizer': summarizer is not None
    }
    
    all_healthy = all(modules_status.values())
    
    return jsonify({
        'status': 'healthy' if all_healthy else 'degraded',
        'timestamp': datetime.now().isoformat(),
        'modules': modules_status
    }), 200 if all_healthy else 503


@app.route('/upload', methods=['POST'])
def upload_file():
    """
    Upload and process a PDF file.
    
    Expected form data:
    - file: PDF file to process
    - include_summary: Optional boolean to include text summarization
    - summarization_model: Optional model name for summarization
    """
    if not all([pdf_parser, text_classifier]):
        return jsonify({
            'error': 'Required modules not available',
            'success': False
        }), 503
    
    # Check if file is present
    if 'file' not in request.files:
        return jsonify({
            'error': 'No file provided',
            'success': False
        }), 400
    
    file = request.files['file']
    
    if file.filename == '':
        return jsonify({
            'error': 'No file selected',
            'success': False
        }), 400
    
    if not allowed_file(file.filename):
        return jsonify({
            'error': f'File type not allowed. Supported formats: {", ".join(ALLOWED_EXTENSIONS)}',
            'success': False
        }), 400
    
    # Get optional parameters
    include_summary = request.form.get('include_summary', 'true').lower() == 'true'
    
    try:
        # Save uploaded file
        filepath = save_uploaded_file(file)
        if not filepath:
            return jsonify({
                'error': 'Failed to save uploaded file',
                'success': False
            }), 500
        
        # Extract text from PDF
        logger.info(f"Processing file: {filepath}")
        extraction_result = pdf_parser.extract_text(filepath)
        
        if not extraction_result['success']:
            # Clean up file
            try:
                os.remove(filepath)
            except:
                pass
            return jsonify({
                'error': f"Text extraction failed: {extraction_result['error']}",
                'success': False
            }), 422
        
        extracted_text = extraction_result['text']
        
        # Classify text
        classification_result = text_classifier.analyze_resume(extracted_text)
        
        if not classification_result['success']:
            # Clean up file
            try:
                os.remove(filepath)
            except:
                pass
            return jsonify({
                'error': f"Text classification failed: {classification_result['error']}",
                'success': False
            }), 422
        
        # Prepare response
        response_data = {
            'success': True,
            'filename': file.filename,
            'file_info': {
                'page_count': extraction_result['page_count'],
                'file_size': extraction_result['file_size'],
                'extraction_method': extraction_result['method_used']
            },
            'extracted_text': extracted_text,
            'classification': {
                'contact_info': classification_result['contact_info'],
                'sections': classification_result['sections'],
                'skills': classification_result['skills'],
                'work_experience': classification_result['work_experience'],
                'metrics': classification_result['metrics']
            }
        }
        
        # Add summarization if requested
        if include_summary and summarizer:
            logger.info("Generating summary...")
            summary_result = summarizer.generate_resume_summary(classification_result)
            
            if summary_result['success']:
                response_data['summary'] = {
                    'comprehensive_summary': summary_result['comprehensive_summary'],
                    'section_summaries': summary_result['section_summaries'],
                    'summary_metrics': summary_result['metrics']
                }
            else:
                response_data['summary'] = {
                    'error': summary_result['error'],
                    'comprehensive_summary': '',
                    'section_summaries': {}
                }
        elif include_summary:
            response_data['summary'] = {
                'error': 'Summarization module not available',
                'comprehensive_summary': '',
                'section_summaries': {}
            }
        
        # Clean up uploaded file
        try:
            os.remove(filepath)
        except Exception as e:
            logger.warning(f"Failed to clean up file {filepath}: {str(e)}")
        
        return jsonify(response_data)
        
    except Exception as e:
        logger.error(f"Upload processing error: {str(e)}")
        
        # Clean up file if it exists
        if 'filepath' in locals():
            try:
                os.remove(filepath)
            except:
                pass
        
        return jsonify({
            'error': f'Internal server error: {str(e)}',
            'success': False
        }), 500


@app.route('/summarize', methods=['POST'])
def summarize_text():
    """
    Summarize provided text.
    
    Expected JSON payload:
    {
        "text": "Text to summarize",
        "max_length": 100,  // optional
        "min_length": 30,   // optional
        "model": "facebook/bart-large-cnn"  // optional
    }
    """
    if not summarizer:
        return jsonify({
            'error': 'Summarization module not available',
            'success': False
        }), 503
    
    try:
        data = request.get_json()
        
        if not data or 'text' not in data:
            return jsonify({
                'error': 'No text provided in JSON payload',
                'success': False
            }), 400
        
        text = data['text']
        max_length = data.get('max_length')
        min_length = data.get('min_length')
        
        if not text.strip():
            return jsonify({
                'error': 'Empty text provided',
                'success': False
            }), 400
        
        # Perform summarization
        result = summarizer.summarize_text(text, max_length, min_length)
        
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"Summarization error: {str(e)}")
        return jsonify({
            'error': f'Internal server error: {str(e)}',
            'success': False
        }), 500


@app.route('/classify', methods=['POST'])
def classify_text():
    """
    Classify text into resume sections.
    
    Expected JSON payload:
    {
        "text": "Resume text to classify"
    }
    """
    if not text_classifier:
        return jsonify({
            'error': 'Text classification module not available',
            'success': False
        }), 503
    
    try:
        data = request.get_json()
        
        if not data or 'text' not in data:
            return jsonify({
                'error': 'No text provided in JSON payload',
                'success': False
            }), 400
        
        text = data['text']
        
        if not text.strip():
            return jsonify({
                'error': 'Empty text provided',
                'success': False
            }), 400
        
        # Perform classification
        result = text_classifier.analyze_resume(text)
        
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"Classification error: {str(e)}")
        return jsonify({
            'error': f'Internal server error: {str(e)}',
            'success': False
        }), 500


@app.errorhandler(413)
def too_large(e):
    """Handle file too large error."""
    return jsonify({
        'error': 'File too large. Maximum size is 16MB.',
        'success': False
    }), 413


@app.errorhandler(404)
def not_found(e):
    """Handle 404 errors."""
    return jsonify({
        'error': 'Endpoint not found',
        'success': False,
        'available_endpoints': [
            'GET /',
            'GET /health',
            'POST /upload',
            'POST /summarize',
            'POST /classify'
        ]
    }), 404


@app.errorhandler(500)
def internal_error(e):
    """Handle internal server errors."""
    return jsonify({
        'error': 'Internal server error',
        'success': False
    }), 500


if __name__ == '__main__':
    # Development server
    port = int(os.environ.get('PORT', 5000))
    debug = os.environ.get('DEBUG', 'True').lower() == 'true'
    
    logger.info(f"Starting Flask server on port {port} (debug={debug})")
    app.run(host='0.0.0.0', port=port, debug=debug)
