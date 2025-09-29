# Resume and Document Summarizer

A powerful AI-powered application that extracts, classifies, and summarizes text from resume PDFs using open-source Large Language Models (LLMs) from Hugging Face.

## Features

- **PDF Text Extraction**: Robust PDF parsing using both PyPDF2 and pdfplumber with automatic fallback
- **Intelligent Classification**: Categorizes resume text into sections (skills, experience, education, contact info)
- **AI-Powered Summarization**: Uses Hugging Face Transformers for domain-specific text summarization
- **REST API**: Complete Flask-based API with comprehensive endpoints
- **Modular Architecture**: Clean, maintainable code structure with separated concerns
- **Error Handling**: Robust error handling and validation throughout the pipeline
- **Configurable**: Environment-based configuration for different deployment scenarios

## Architecture

```
resume-summ/
├── app/
│   ├── modules/
│   │   ├── __init__.py
│   │   ├── pdf_parser.py       # PDF text extraction
│   │   ├── text_classifier.py  # Text classification and analysis
│   │   └── summarizer.py       # AI summarization pipeline
│   ├── app.py                  # Flask REST API
│   ├── config.py              # Configuration management
│   ├── utils.py               # Utility functions
│   └── validators.py          # Input validation and error handling
├── uploads/                   # Temporary file storage
├── models/                    # Downloaded model cache
├── requirements.txt           # Python dependencies
└── README.md                 # This file
```

## Quick Start

### 1. Installation

```bash
# Clone the repository
git clone <repository-url>
cd resume-summ

# Create virtual environment
python -m venv venv
# On Windows
venv\Scripts\activate
# On macOS/Linux
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Initialize models and download required data
python initialize_models.py

# Download required NLTK data
python -c "import nltk; nltk.download('punkt'); nltk.download('stopwords')"
```

### 2. Configuration

Set environment variables (optional):

```bash
# Windows PowerShell
$env:FLASK_ENV="development"
$env:SECRET_KEY="your-secret-key"
$env:DEBUG="True"

# Linux/macOS
export FLASK_ENV=development
export SECRET_KEY=your-secret-key
export DEBUG=True
```

### 3. Run the Application

```bash
# Start the Flask server
cd app
python app.py
```

The API will be available at `http://localhost:5000`

## API Documentation

### Base URL
```
http://localhost:5000
```

### Endpoints

#### 1. Health Check
```http
GET /health
```

**Response:**
```json
{
    "status": "healthy",
    "timestamp": "2024-01-01T10:00:00",
    "modules": {
        "pdf_parser": true,
        "text_classifier": true,
        "summarizer": true
    }
}
```

#### 2. Upload and Process Resume
```http
POST /upload
Content-Type: multipart/form-data
```

**Parameters:**
- `file` (required): PDF file to process
- `include_summary` (optional): Include AI summarization (default: true)

**Response:**
```json
{
    "success": true,
    "filename": "john_doe_resume.pdf",
    "file_info": {
        "page_count": 2,
        "file_size": 524288,
        "extraction_method": "pdfplumber"
    },
    "extracted_text": "Full extracted text...",
    "classification": {
        "contact_info": {
            "email": "john.doe@example.com",
            "phone": "(555) 123-4567",
            "linkedin": "linkedin.com/in/johndoe"
        },
        "sections": {
            "summary": "Professional summary text...",
            "experience": "Work experience details...",
            "education": "Education background...",
            "skills": "Technical skills list...",
            "contact": "Contact information..."
        },
        "skills": {
            "programming_languages": ["python", "javascript", "java"],
            "frameworks": ["react", "django", "flask"],
            "databases": ["postgresql", "mongodb"],
            "cloud_platforms": ["aws", "docker"]
        },
        "work_experience": [
            {
                "title": "Senior Software Engineer",
                "duration": "2020 - Present",
                "description": "Job description..."
            }
        ],
        "metrics": {
            "total_words": 1250,
            "total_sentences": 87,
            "skills_count": 15,
            "experience_count": 3
        }
    },
    "summary": {
        "comprehensive_summary": "AI-generated comprehensive summary...",
        "section_summaries": {
            "summary": {
                "summary": "Condensed professional summary...",
                "original_length": 45,
                "summary_length": 25
            },
            "experience": {
                "summary": "Key experience highlights...",
                "original_length": 380,
                "summary_length": 85
            }
        },
        "summary_metrics": {
            "total_original_words": 1250,
            "total_summary_words": 285,
            "sections_processed": 5,
            "skills_categories": 4,
            "work_experiences": 3
        }
    }
}
```

#### 3. Text Summarization Only
```http
POST /summarize
Content-Type: application/json
```

**Request Body:**
```json
{
    "text": "Long text to summarize...",
    "max_length": 100,
    "min_length": 30,
    "model": "facebook/bart-large-cnn"
}
```

**Response:**
```json
{
    "success": true,
    "summary": "Summarized text...",
    "original_length": 450,
    "summary_length": 75,
    "compression_ratio": 0.17,
    "model_used": "facebook/bart-large-cnn"
}
```

#### 4. Text Classification Only
```http
POST /classify
Content-Type: application/json
```

**Request Body:**
```json
{
    "text": "Resume text to classify..."
}
```

**Response:**
```json
{
    "success": true,
    "contact_info": {...},
    "sections": {...},
    "skills": {...},
    "work_experience": [...],
    "metrics": {...}
}
```

## Supported Models

The application supports various Hugging Face models:

- **facebook/bart-large-cnn** (default): High-quality general summarization
- **sshleifer/distilbart-cnn-12-6**: Faster, lighter alternative
- **t5-base**: Google's T5 model for text-to-text generation
- **google/pegasus-xsum**: Specialized for abstractive summarization

## Configuration

### Environment Variables

- `FLASK_ENV`: Environment (development/production/testing)
- `SECRET_KEY`: Flask secret key (required in production)
- `DEBUG`: Enable debug mode (True/False)
- `PORT`: Server port (default: 5000)
- `LOG_LEVEL`: Logging level (DEBUG/INFO/WARNING/ERROR)

### Model Configuration

Models are automatically downloaded and cached in the `models/` directory. You can configure model parameters in `app/config.py`:

```python
MODEL_CONFIGS = {
    "facebook/bart-large-cnn": {
        "max_input_length": 1024,
        "max_output_length": 256,
        "min_output_length": 50,
        # ... other parameters
    }
}
```

## File Processing Pipeline

1. **Upload & Validation**: File type, size, and format validation
2. **Text Extraction**: Multi-method PDF parsing (pdfplumber → PyPDF2 fallback)
3. **Classification**: NLP-based section identification and content categorization
4. **Skill Extraction**: Pattern matching and keyword-based skill identification
5. **Experience Analysis**: Work history parsing and structuring
6. **AI Summarization**: Transformer-based text summarization (optional)
7. **Response Formation**: Structured JSON response with all extracted data

## Error Handling

The API provides comprehensive error handling:

```json
{
    "success": false,
    "error": "File too large. Maximum size is 16MB.",
    "error_code": "FILE_VALIDATION_ERROR",
    "error_type": "FileValidationError"
}
```

Common error codes:
- `FILE_VALIDATION_ERROR`: Invalid file format/size
- `TEXT_EXTRACTION_ERROR`: PDF parsing failed
- `CLASSIFICATION_ERROR`: Text analysis failed
- `SUMMARIZATION_ERROR`: AI model error
- `API_VALIDATION_ERROR`: Invalid request parameters

## Development

### Testing

```bash
# Run individual module tests
cd app/modules
python pdf_parser.py
python text_classifier.py
python summarizer.py

# Test API endpoints with curl
curl -X GET http://localhost:5000/health
curl -X POST -F "file=@resume.pdf" http://localhost:5000/upload
```

### Adding New Models

1. Add model configuration to `config.py`
2. Update the `ResumeSummarizer` class in `summarizer.py`
3. Test with various input texts
4. Update documentation

### Extending Classification

To add new resume sections or improve classification:

1. Update keyword lists in `text_classifier.py`
2. Add new patterns for section detection
3. Extend the `classify_sections` method
4. Test with diverse resume formats

## Performance Optimization

### Memory Management
- Models are loaded once at startup
- File uploads are processed in streams
- Temporary files are automatically cleaned up
- Text chunking for large documents

### Speed Improvements
- Use distilled models for faster inference
- Enable GPU acceleration if available
- Implement caching for repeated requests
- Optimize chunk sizes for your hardware

### GPU Support

To enable GPU acceleration:

1. Install CUDA-compatible PyTorch:
```bash
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
```

2. Set device in `summarizer.py`:
```python
summarizer = ResumeSummarizer(device="cuda")
```

## Deployment

### Production Setup

1. **Environment Configuration**:
```bash
export FLASK_ENV=production
export SECRET_KEY=your-secure-secret-key
export LOG_LEVEL=WARNING
```

2. **Use Production WSGI Server**:
```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

3. **Docker Deployment**:
```dockerfile
FROM python:3.9-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY app/ ./app/
EXPOSE 5000

CMD ["gunicorn", "-w", "4", "-b", "0.0.0.0:5000", "app.app:app"]
```

### Security Considerations

- Change default secret key in production
- Implement rate limiting for API endpoints
- Add authentication for sensitive deployments
- Validate and sanitize all user inputs
- Use HTTPS in production
- Regular security updates for dependencies

## Troubleshooting

### Common Issues

1. **Model Loading Errors**:
   - Check internet connection for first-time model downloads
   - Ensure sufficient disk space (models can be 500MB-2GB)
   - Try fallback model if primary model fails

2. **PDF Processing Failures**:
   - Verify PDF is not corrupted or password-protected
   - Try with different PDF parsing method
   - Check file size limits

3. **Memory Issues**:
   - Reduce batch size for large documents
   - Use CPU instead of GPU for memory-constrained environments
   - Implement text chunking for very large documents

4. **API Timeouts**:
   - Increase timeout settings in configuration
   - Process large files asynchronously
   - Optimize model parameters for speed

### Logging

Enable detailed logging for debugging:

```bash
export LOG_LEVEL=DEBUG
```

Logs include:
- File processing steps
- Model loading status
- API request/response details
- Error stack traces

## Contributing

1. Fork the repository
2. Create feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open Pull Request

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- [Hugging Face](https://huggingface.co/) for providing excellent transformer models
- [PyPDF2](https://pypdf2.readthedocs.io/) and [pdfplumber](https://github.com/jsvine/pdfplumber) for PDF processing
- [Flask](https://flask.palletsprojects.com/) for the web framework
- [NLTK](https://www.nltk.org/) for natural language processing utilities

## Support

For questions, issues, or contributions, please:

1. Check existing [GitHub Issues](../../issues)
2. Create a new issue with detailed description
3. Join our community discussions
4. Contact the development team

---

**Note**: This application requires an internet connection for the first run to download AI models. Subsequent runs can work offline.
