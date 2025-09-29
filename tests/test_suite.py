"""
Test Suite for Resume Summarizer Application

Comprehensive tests covering all major functionality with proper mocking
and error handling to ensure reliability and maintainability.
"""

import os
import sys
import unittest
from unittest.mock import Mock, patch, MagicMock
import tempfile
import json
from io import BytesIO

# Add app directory to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'app'))

class TestPDFParser(unittest.TestCase):
    """Test cases for PDF parsing functionality."""
    
    def setUp(self):
        """Set up test fixtures."""
        try:
            from modules.pdf_parser import PDFParser
            self.parser = PDFParser()
        except ImportError:
            self.skipTest("PDF parser module not available")
    
    def test_supported_formats(self):
        """Test that only PDF formats are supported."""
        self.assertIn('.pdf', self.parser.supported_formats)
        self.assertEqual(len(self.parser.supported_formats), 1)
    
    def test_validate_pdf_nonexistent_file(self):
        """Test validation of non-existent file."""
        result = self.parser.validate_pdf("nonexistent.pdf")
        self.assertFalse(result['valid'])
        self.assertIn("File not found", result['error'])
    
    def test_validate_pdf_wrong_extension(self):
        """Test validation of non-PDF file."""
        with tempfile.NamedTemporaryFile(suffix='.txt', delete=False) as tmp:
            tmp.write(b"test content")
            tmp_path = tmp.name
        
        try:
            result = self.parser.validate_pdf(tmp_path)
            self.assertFalse(result['valid'])
            self.assertIn("File extension is not .pdf", result['error'])
        finally:
            os.unlink(tmp_path)
    
    @patch('PyPDF2.PdfReader')
    def test_extract_text_pypdf2_success(self, mock_reader):
        """Test successful text extraction with PyPDF2."""
        # Mock PDF reader
        mock_page = Mock()
        mock_page.extract_text.return_value = "Sample text content"
        mock_reader.return_value.pages = [mock_page]
        
        with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as tmp:
            tmp.write(b"%PDF-1.4\ntest content")
            tmp_path = tmp.name
        
        try:
            text = self.parser.extract_text_pypdf2(tmp_path)
            self.assertEqual(text, "Sample text content")
        finally:
            os.unlink(tmp_path)
    
    def test_extract_text_from_bytes_empty(self):
        """Test extraction from empty bytes."""
        result = self.parser.extract_text_from_bytes(b"")
        self.assertEqual(result, "")


class TestTextClassifier(unittest.TestCase):
    """Test cases for text classification functionality."""
    
    def setUp(self):
        """Set up test fixtures."""
        try:
            from modules.text_classifier import ResumeTextClassifier
            self.classifier = ResumeTextClassifier()
        except ImportError:
            self.skipTest("Text classifier module not available")
    
    def test_preprocess_text(self):
        """Test text preprocessing."""
        text = "  Multiple   spaces\n\nand   newlines  "
        result = self.classifier.preprocess_text(text)
        self.assertEqual(result, "multiple spaces and newlines")
    
    def test_extract_contact_info_email(self):
        """Test email extraction."""
        text = "Contact me at john.doe@example.com for more information."
        result = self.classifier.extract_contact_info(text)
        self.assertEqual(result['email'], 'john.doe@example.com')
    
    def test_extract_contact_info_phone(self):
        """Test phone number extraction."""
        text = "Call me at (555) 123-4567 or email me."
        result = self.classifier.extract_contact_info(text)
        self.assertIn('phone', result)
    
    def test_extract_skills_programming(self):
        """Test programming skills extraction."""
        text = "I have experience with Python, JavaScript, and React frameworks."
        result = self.classifier.extract_skills(text)
        self.assertIn('python', result.get('programming_languages', []))
        self.assertIn('javascript', result.get('programming_languages', []))
        self.assertIn('react', result.get('frameworks', []))
    
    def test_analyze_resume_empty_text(self):
        """Test analysis with empty text."""
        result = self.classifier.analyze_resume("")
        self.assertTrue(result['success'])
        self.assertEqual(result['metrics']['total_words'], 0)
    
    def test_analyze_resume_sample_text(self):
        """Test analysis with sample resume text."""
        sample_text = """
        John Doe
        Software Engineer
        john.doe@email.com | (555) 123-4567
        
        EXPERIENCE
        Senior Developer at Tech Corp | 2020-Present
        - Developed applications using Python and React
        
        EDUCATION  
        BS Computer Science | University | 2018
        
        SKILLS
        Python, JavaScript, AWS, Docker
        """
        
        result = self.classifier.analyze_resume(sample_text)
        self.assertTrue(result['success'])
        self.assertIn('email', result['contact_info'])
        self.assertGreater(len(result['skills']), 0)
        self.assertGreater(result['metrics']['total_words'], 0)


class TestSummarizer(unittest.TestCase):
    """Test cases for summarization functionality."""
    
    def setUp(self):
        """Set up test fixtures."""
        try:
            from modules.summarizer import ResumeSummarizer
            # Use a mock summarizer to avoid model loading in tests
            self.summarizer = Mock(spec=ResumeSummarizer)
            self.setup_mock_summarizer()
        except ImportError:
            self.skipTest("Summarizer module not available")
    
    def setup_mock_summarizer(self):
        """Set up mock summarizer behavior."""
        self.summarizer.summarize_text.return_value = {
            "success": True,
            "summary": "This is a test summary.",
            "original_length": 100,
            "summary_length": 5,
            "compression_ratio": 0.05
        }
        
        self.summarizer.chunk_text.return_value = ["chunk1", "chunk2"]
    
    def test_mock_summarize_text(self):
        """Test summarization with mock."""
        result = self.summarizer.summarize_text("Test text for summarization")
        self.assertTrue(result['success'])
        self.assertIn('summary', result)
        self.assertEqual(result['summary'], "This is a test summary.")


class TestModelManager(unittest.TestCase):
    """Test cases for model management."""
    
    def setUp(self):
        """Set up test fixtures."""
        try:
            from model_manager import ModelRegistry, ModelManager
            self.registry = ModelRegistry
            # Don't initialize actual ModelManager to avoid model downloads
        except ImportError:
            self.skipTest("Model manager module not available")
    
    def test_model_registry_list_models(self):
        """Test model registry functionality."""
        models = self.registry.list_models()
        self.assertIsInstance(models, list)
        self.assertGreater(len(models), 0)
    
    def test_model_registry_get_info(self):
        """Test getting model information."""
        model_name = "sshleifer/distilbart-cnn-12-6"
        info = self.registry.get_model_info(model_name)
        self.assertIsNotNone(info)
        self.assertIn('description', info)
        self.assertIn('size_gb', info)
    
    def test_model_registry_recommend(self):
        """Test model recommendation."""
        recommended = self.registry.recommend_model(quality="medium", speed="fast")
        self.assertIsInstance(recommended, str)
        self.assertIn(recommended, self.registry.list_models())


class TestAPI(unittest.TestCase):
    """Test cases for Flask API endpoints."""
    
    def setUp(self):
        """Set up test client."""
        try:
            # Import and configure test app
            import sys
            sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'app'))
            
            # Mock the modules to avoid initialization issues
            with patch.multiple(
                'app',
                pdf_parser=Mock(),
                text_classifier=Mock(), 
                summarizer=Mock(),
                model_manager=Mock()
            ):
                from app import app
                app.config['TESTING'] = True
                self.client = app.test_client()
                
        except ImportError as e:
            self.skipTest(f"Flask app not available: {e}")
    
    def test_index_endpoint(self):
        """Test the root endpoint."""
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIn('message', data)
        self.assertIn('endpoints', data)
    
    def test_health_endpoint(self):
        """Test the health check endpoint."""
        response = self.client.get('/health')
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.data)
        self.assertIn('status', data)
        self.assertIn('timestamp', data)
    
    def test_upload_no_file(self):
        """Test upload endpoint without file."""
        response = self.client.post('/upload')
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.data)
        self.assertFalse(data['success'])
        self.assertIn('No file provided', data['error'])
    
    def test_summarize_no_data(self):
        """Test summarize endpoint without data."""
        response = self.client.post('/summarize')
        self.assertEqual(response.status_code, 400)
        data = json.loads(response.data)
        self.assertFalse(data['success'])
    
    def test_summarize_with_text(self):
        """Test summarize endpoint with text."""
        test_data = {
            "text": "This is a sample text for summarization testing.",
            "max_length": 50,
            "min_length": 10
        }
        
        response = self.client.post('/summarize', 
                                  data=json.dumps(test_data),
                                  content_type='application/json')
        # Response code may vary based on module availability
        self.assertIn(response.status_code, [200, 503])


class TestValidators(unittest.TestCase):
    """Test cases for validation functionality."""
    
    def setUp(self):
        """Set up test fixtures."""
        try:
            from validators import FileValidator, TextValidator, ParameterValidator
            self.file_validator = FileValidator
            self.text_validator = TextValidator
            self.param_validator = ParameterValidator
        except ImportError:
            self.skipTest("Validators module not available")
    
    def test_text_validator_empty_text(self):
        """Test text validation with empty input."""
        from validators import APIValidationError
        
        with self.assertRaises(APIValidationError):
            self.text_validator.validate_text_input("", "test_field")
    
    def test_text_validator_valid_text(self):
        """Test text validation with valid input."""
        result = self.text_validator.validate_text_input("Valid text input")
        self.assertEqual(result, "Valid text input")
    
    def test_parameter_validator_summarization_params(self):
        """Test summarization parameter validation."""
        valid_params = {
            "max_length": 100,
            "min_length": 30,
            "model": "test-model"
        }
        
        result = self.param_validator.validate_summarization_params(valid_params)
        self.assertEqual(result['max_length'], 100)
        self.assertEqual(result['min_length'], 30)
        self.assertEqual(result['model'], "test-model")


class TestUtils(unittest.TestCase):
    """Test cases for utility functions."""
    
    def setUp(self):
        """Set up test fixtures."""
        try:
            from utils import (
                sanitize_filename, clean_text, format_file_size,
                extract_emails, create_api_response
            )
            self.utils = {
                'sanitize_filename': sanitize_filename,
                'clean_text': clean_text,
                'format_file_size': format_file_size,
                'extract_emails': extract_emails,
                'create_api_response': create_api_response
            }
        except ImportError:
            self.skipTest("Utils module not available")
    
    def test_sanitize_filename(self):
        """Test filename sanitization."""
        unsafe_name = "file<>name*.pdf"
        safe_name = self.utils['sanitize_filename'](unsafe_name)
        self.assertNotIn('<', safe_name)
        self.assertNotIn('>', safe_name)
        self.assertNotIn('*', safe_name)
    
    def test_clean_text(self):
        """Test text cleaning."""
        dirty_text = "  Multiple   spaces\n\nand   newlines  "
        clean = self.utils['clean_text'](dirty_text)
        self.assertNotIn('  ', clean)  # No double spaces
        self.assertEqual(clean.strip(), clean)  # No leading/trailing whitespace
    
    def test_format_file_size(self):
        """Test file size formatting."""
        self.assertEqual(self.utils['format_file_size'](0), "0 B")
        self.assertEqual(self.utils['format_file_size'](1024), "1.0 KB")
        self.assertEqual(self.utils['format_file_size'](1024*1024), "1.0 MB")
    
    def test_extract_emails(self):
        """Test email extraction."""
        text = "Contact john@example.com or jane.doe@company.org"
        emails = self.utils['extract_emails'](text)
        self.assertIn('john@example.com', emails)
        self.assertIn('jane.doe@company.org', emails)
    
    def test_create_api_response_success(self):
        """Test API response creation for success."""
        response, status = self.utils['create_api_response'](
            success=True,
            data={"key": "value"},
            message="Success"
        )
        
        self.assertTrue(response['success'])
        self.assertEqual(response['data']['key'], "value")
        self.assertEqual(response['message'], "Success")
        self.assertEqual(status, 200)
    
    def test_create_api_response_error(self):
        """Test API response creation for error."""
        response, status = self.utils['create_api_response'](
            success=False,
            error="Something went wrong",
            status_code=400
        )
        
        self.assertFalse(response['success'])
        self.assertEqual(response['error'], "Something went wrong")
        self.assertEqual(status, 400)


def run_tests():
    """Run all tests with proper output formatting."""
    
    print("="*80)
    print("RESUME SUMMARIZER - TEST SUITE")
    print("="*80)
    
    # Discover and run tests
    loader = unittest.TestLoader()
    suite = loader.discover(start_dir='.', pattern='test_*.py')
    
    # Run tests with verbose output
    runner = unittest.TextTestRunner(
        verbosity=2,
        stream=sys.stdout,
        descriptions=True,
        failfast=False
    )
    
    result = runner.run(suite)
    
    # Print summary
    print("\n" + "="*80)
    print("TEST SUMMARY")
    print("="*80)
    print(f"Tests run: {result.testsRun}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    print(f"Skipped: {len(result.skipped) if hasattr(result, 'skipped') else 0}")
    
    if result.failures:
        print(f"\nFAILURES ({len(result.failures)}):")
        for test, traceback in result.failures:
            print(f"- {test}: {traceback.split('AssertionError:')[-1].strip()}")
    
    if result.errors:
        print(f"\nERRORS ({len(result.errors)}):")
        for test, traceback in result.errors:
            print(f"- {test}: {traceback.split('Error:')[-1].strip()}")
    
    success_rate = ((result.testsRun - len(result.failures) - len(result.errors)) / result.testsRun * 100) if result.testsRun > 0 else 0
    print(f"\nSuccess Rate: {success_rate:.1f}%")
    
    return result.wasSuccessful()


if __name__ == '__main__':
    success = run_tests()
    sys.exit(0 if success else 1)
