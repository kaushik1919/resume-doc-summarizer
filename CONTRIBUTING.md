# Contributing to Resume Summarizer

Thank you for your interest in contributing to the Resume Summarizer project! This document provides guidelines and information for contributors.

## Table of Contents

- [Getting Started](#getting-started)
- [Development Setup](#development-setup)
- [Project Structure](#project-structure)
- [Coding Standards](#coding-standards)
- [Testing](#testing)
- [Submitting Changes](#submitting-changes)
- [Code Review Process](#code-review-process)
- [Documentation](#documentation)
- [Community Guidelines](#community-guidelines)

## Getting Started

### Prerequisites

- Python 3.8 or higher
- Git
- Basic knowledge of Flask, machine learning concepts, and REST APIs
- Familiarity with Hugging Face Transformers (helpful but not required)

### Types of Contributions

We welcome various types of contributions:

- **Bug fixes**: Fix issues and improve stability
- **Feature additions**: Add new functionality or improve existing features
- **Documentation**: Improve docs, add examples, write tutorials
- **Performance improvements**: Optimize code, reduce memory usage, improve speed
- **Testing**: Add tests, improve test coverage
- **Code quality**: Refactor code, improve maintainability
- **Model support**: Add support for new Hugging Face models

## Development Setup

### 1. Fork and Clone

```bash
# Fork the repository on GitHub, then clone your fork
git clone https://github.com/YOUR-USERNAME/resume-summarizer.git
cd resume-summarizer

# Add upstream remote
git remote add upstream https://github.com/ORIGINAL-OWNER/resume-summarizer.git
```

### 2. Set Up Development Environment

```bash
# Run the setup script
python setup.py

# Or manually:
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
pip install -r requirements-dev.txt  # Development dependencies
```

### 3. Install Pre-commit Hooks

```bash
pre-commit install
```

This ensures code formatting and quality checks run automatically.

### 4. Verify Setup

```bash
# Run tests to ensure everything works
python tests/test_suite.py

# Start the development server
cd app
python app.py
```

## Project Structure

Understanding the project structure helps you navigate and contribute effectively:

```
resume-summ/
├── app/                    # Main application code
│   ├── modules/           # Core processing modules
│   │   ├── pdf_parser.py     # PDF text extraction
│   │   ├── text_classifier.py # Resume content classification
│   │   └── summarizer.py     # AI summarization
│   ├── model_manager.py   # Model downloading and management
│   ├── app.py            # Flask application and API routes
│   ├── config.py         # Configuration management
│   ├── utils.py          # Utility functions
│   └── validators.py     # Input validation and error handling
├── tests/                 # Test suite
├── docs/                 # Documentation (if added)
├── uploads/              # Temporary file storage
├── models/               # Cached ML models
├── requirements.txt      # Python dependencies
├── setup.py             # Setup and installation script
└── README.md            # Project documentation
```

### Key Components

- **Modules**: Core functionality in separate, testable modules
- **API Layer**: RESTful endpoints with proper error handling
- **Model Management**: Automated downloading and caching of ML models
- **Configuration**: Environment-based settings for different deployments
- **Validation**: Comprehensive input validation and security measures

## Coding Standards

### Python Style Guide

We follow PEP 8 with some project-specific conventions:

```python
# Use type hints for all function signatures
def process_text(text: str, max_length: int = 100) -> Dict[str, Any]:
    """
    Process input text with proper documentation.
    
    Args:
        text (str): Input text to process
        max_length (int): Maximum length for processing
        
    Returns:
        Dict[str, Any]: Processing results
        
    Raises:
        ValidationError: If input text is invalid
    """
    pass

# Use descriptive variable names
resume_sections = classify_resume_text(extracted_text)
summarization_result = generate_summary(resume_sections)

# Handle errors gracefully
try:
    result = risky_operation()
except SpecificException as e:
    logger.error(f"Operation failed: {e}")
    return create_error_response("Operation failed", str(e))
```

### Code Organization

- **Single Responsibility**: Each module/class should have one clear purpose
- **Error Handling**: Always handle exceptions gracefully with proper logging
- **Documentation**: Include docstrings for all public methods and classes
- **Type Safety**: Use type hints throughout the codebase
- **Security**: Validate all inputs and sanitize outputs

### Naming Conventions

- **Files**: `snake_case.py`
- **Classes**: `PascalCase`
- **Functions/Variables**: `snake_case`
- **Constants**: `UPPER_SNAKE_CASE`
- **Private methods**: `_leading_underscore`

### Import Organization

```python
# Standard library imports
import os
import logging
from typing import Dict, List, Optional

# Third-party imports
import torch
from flask import Flask, request, jsonify
from transformers import pipeline

# Local application imports
from modules.pdf_parser import PDFParser
from utils import create_api_response
```

## Testing

### Running Tests

```bash
# Run all tests
python tests/test_suite.py

# Run specific test class
python -m pytest tests/test_suite.py::TestPDFParser

# Run with coverage
pytest --cov=app tests/

# Run with verbose output
python tests/test_suite.py -v
```

### Writing Tests

- Write tests for all new functionality
- Include both positive and negative test cases
- Use mocking for external dependencies (API calls, file operations)
- Test error conditions and edge cases

```python
class TestNewFeature(unittest.TestCase):
    """Test cases for new feature."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.test_data = create_test_data()
    
    def test_feature_success_case(self):
        """Test successful operation."""
        result = new_feature(self.test_data)
        self.assertTrue(result['success'])
        self.assertIn('expected_key', result)
    
    def test_feature_error_handling(self):
        """Test error handling."""
        with self.assertRaises(ExpectedError):
            new_feature(invalid_data)
    
    @patch('module.external_dependency')
    def test_feature_with_mocking(self, mock_dependency):
        """Test with external dependency mocked."""
        mock_dependency.return_value = mock_response
        result = new_feature(self.test_data)
        self.assertTrue(result['success'])
```

### Test Coverage

- Aim for >80% code coverage
- Focus on critical paths and error handling
- Test both unit functionality and integration points

## Submitting Changes

### Workflow

1. **Create a Branch**
   ```bash
   git checkout -b feature/descriptive-name
   # or
   git checkout -b fix/issue-description
   ```

2. **Make Changes**
   - Write code following our standards
   - Add tests for new functionality
   - Update documentation if needed

3. **Commit Changes**
   ```bash
   # Stage your changes
   git add .
   
   # Commit with descriptive message
   git commit -m "Add support for new PDF extraction method
   
   - Implement alternative extraction using pdfminer
   - Add fallback mechanism for corrupted PDFs
   - Include tests for new functionality
   - Update documentation with usage examples"
   ```

4. **Push and Create PR**
   ```bash
   git push origin feature/descriptive-name
   ```
   
   Then create a Pull Request on GitHub with:
   - Clear description of changes
   - Link to related issues
   - Test results
   - Screenshots (if UI changes)

### Commit Message Guidelines

Use the conventional commits format:

```
type(scope): short description

Longer explanation of the change, including:
- What was changed and why
- Any breaking changes
- Link to issues: Fixes #123

Types:
- feat: new feature
- fix: bug fix
- docs: documentation changes
- style: formatting changes
- refactor: code refactoring
- test: adding tests
- chore: maintenance tasks
```

Examples:
```
feat(api): add batch processing endpoint

Add /batch-upload endpoint for processing multiple files
- Supports up to 10 files per request
- Returns combined results with individual status
- Includes rate limiting and error handling

Fixes #45

fix(pdf): handle corrupted PDF files gracefully

- Add try-catch around PDF reader initialization
- Return meaningful error messages for corrupted files
- Add tests for error conditions

docs(readme): update installation instructions

- Add troubleshooting section
- Include Windows-specific setup steps
- Fix broken links to examples
```

## Code Review Process

### For Contributors

- Ensure all tests pass before submitting
- Self-review your code for clarity and standards compliance
- Respond promptly to reviewer feedback
- Keep PRs focused and reasonably sized (<500 lines when possible)

### Review Criteria

Reviewers will check for:

- **Functionality**: Does the code work as intended?
- **Code Quality**: Is it readable, maintainable, and well-structured?
- **Testing**: Are there adequate tests with good coverage?
- **Documentation**: Is the code properly documented?
- **Performance**: Are there any performance concerns?
- **Security**: Are inputs validated and outputs sanitized?
- **Backwards Compatibility**: Do changes break existing functionality?

### Addressing Feedback

```bash
# Make requested changes
git add .
git commit -m "Address review feedback: improve error handling"

# Push updated branch
git push origin feature/descriptive-name
```

The PR will automatically update with your changes.

## Documentation

### Code Documentation

- **Docstrings**: Required for all public classes, methods, and functions
- **Type Hints**: Use throughout for better IDE support and clarity
- **Comments**: Explain complex logic, not obvious code

```python
def complex_algorithm(data: List[Dict[str, Any]], threshold: float = 0.5) -> ProcessingResult:
    """
    Process data using a complex algorithm with configurable threshold.
    
    This function implements a multi-step algorithm that:
    1. Filters data based on quality metrics
    2. Applies machine learning transformations
    3. Generates confidence scores
    
    Args:
        data (List[Dict[str, Any]]): Input data records to process.
            Each record should contain 'text' and 'metadata' keys.
        threshold (float, optional): Confidence threshold for filtering.
            Must be between 0.0 and 1.0. Defaults to 0.5.
    
    Returns:
        ProcessingResult: Contains processed data, statistics, and metadata.
            - processed_items: List of successfully processed records
            - failed_items: List of records that failed processing
            - statistics: Dict with processing metrics
    
    Raises:
        ValueError: If threshold is not in valid range [0.0, 1.0]
        ProcessingError: If data format is invalid
    
    Example:
        >>> data = [{'text': 'sample', 'metadata': {'source': 'test'}}]
        >>> result = complex_algorithm(data, threshold=0.7)
        >>> print(f"Processed {len(result.processed_items)} items")
        
    Note:
        This function requires significant memory for large datasets.
        Consider processing in batches for datasets > 10k records.
    """
```

### API Documentation

Update API documentation when adding or changing endpoints:

```python
@app.route('/new-endpoint', methods=['POST'])
def new_endpoint():
    """
    New endpoint for specific functionality.
    
    Request Format:
        POST /new-endpoint
        Content-Type: application/json
        
        {
            "parameter1": "string value",
            "parameter2": 123,
            "optional_param": true
        }
    
    Response Format:
        HTTP 200 OK
        Content-Type: application/json
        
        {
            "success": true,
            "data": {
                "result": "processed data"
            },
            "metadata": {
                "processing_time": "1.23s",
                "version": "1.0.0"
            }
        }
    
    Error Responses:
        400 Bad Request: Invalid input parameters
        500 Internal Server Error: Processing failure
    """
```

## Model Integration

### Adding New Models

To add support for new Hugging Face models:

1. **Update Model Registry**
   ```python
   # In model_manager.py
   MODELS = {
       "new-model-name": {
           "description": "Description of the model",
           "size_gb": 1.2,
           "max_input_tokens": 512,
           "max_output_tokens": 128,
           "min_output_tokens": 20,
           "task": "summarization",
           "quality": "high",
           "speed": "medium"
       }
   }
   ```

2. **Add Configuration**
   ```python
   # In config.py
   MODEL_CONFIGS = {
       "new-model-name": {
           "max_input_length": 512,
           "max_output_length": 128,
           "min_output_length": 20,
           "do_sample": False,
           "temperature": 1.0
       }
   }
   ```

3. **Test Integration**
   ```python
   def test_new_model_loading(self):
       """Test loading of new model."""
       manager = ModelManager()
       model = manager.load_model("new-model-name")
       self.assertIsNotNone(model)
   ```

4. **Update Documentation**
   - Add model to README.md
   - Include usage examples
   - Document any special requirements

## Performance Considerations

### Memory Management

```python
# Good: Clean up resources
try:
    model = load_large_model()
    result = model.process(data)
finally:
    if 'model' in locals():
        del model
    torch.cuda.empty_cache()  # If using GPU

# Good: Process in chunks for large datasets
def process_large_dataset(items: List[Any]) -> List[Any]:
    chunk_size = 100
    results = []
    
    for i in range(0, len(items), chunk_size):
        chunk = items[i:i + chunk_size]
        chunk_results = process_chunk(chunk)
        results.extend(chunk_results)
        
        # Clean up between chunks
        gc.collect()
    
    return results
```

### Optimization Guidelines

- **Lazy Loading**: Load models and resources only when needed
- **Caching**: Cache expensive computations and model outputs
- **Batching**: Process multiple items together when possible
- **Memory Monitoring**: Monitor memory usage in long-running processes

## Security Considerations

### Input Validation

```python
# Always validate inputs
def secure_text_processing(text: str) -> Dict[str, Any]:
    # Validate input
    if not isinstance(text, str):
        raise ValueError("Input must be a string")
    
    if len(text) > MAX_TEXT_LENGTH:
        raise ValueError(f"Text too long: {len(text)} > {MAX_TEXT_LENGTH}")
    
    # Sanitize input
    cleaned_text = sanitize_text(text)
    
    # Process safely
    return process_text(cleaned_text)
```

### File Handling

```python
# Secure file processing
def secure_file_upload(file_path: str) -> bool:
    # Validate file path
    if not is_safe_path(file_path):
        raise SecurityError("Unsafe file path")
    
    # Check file size
    if get_file_size(file_path) > MAX_FILE_SIZE:
        raise ValueError("File too large")
    
    # Validate file content
    if not is_valid_pdf(file_path):
        raise ValueError("Invalid PDF file")
    
    return True
```

## Community Guidelines

### Code of Conduct

- Be respectful and inclusive
- Provide constructive feedback
- Help newcomers learn and contribute
- Focus on what's best for the community

### Getting Help

- **GitHub Issues**: Report bugs or request features
- **Discussions**: Ask questions or discuss ideas
- **Documentation**: Check existing docs before asking
- **Stack Overflow**: Tag questions with `resume-summarizer`

### Recognition

Contributors are recognized in:
- CONTRIBUTORS.md file
- Release notes for significant contributions
- GitHub contributor statistics

## Release Process

### Versioning

We use Semantic Versioning (SemVer):
- **Major** (1.0.0): Breaking changes
- **Minor** (1.1.0): New features, backwards compatible
- **Patch** (1.1.1): Bug fixes, backwards compatible

### Release Checklist

- [ ] All tests pass
- [ ] Documentation updated
- [ ] CHANGELOG.md updated
- [ ] Version numbers updated
- [ ] Security review completed
- [ ] Performance benchmarks run

## Questions?

Don't hesitate to ask questions:

1. Check existing documentation and issues first
2. Create a GitHub issue for bugs or feature requests
3. Start a discussion for questions or ideas
4. Reach out to maintainers for guidance

Thank you for contributing to Resume Summarizer! 🚀
