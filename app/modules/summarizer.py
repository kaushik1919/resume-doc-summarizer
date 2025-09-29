"""
Text Summarization Module

This module provides domain-specific text summarization using Hugging Face transformers.
It includes general summarization and specialized resume summarization capabilities.
"""

import logging
from typing import Dict, List, Any, Optional
import torch
from transformers import (
    AutoTokenizer, 
    AutoModelForSeq2SeqLM,
    pipeline,
    T5ForConditionalGeneration,
    T5Tokenizer
)
import re

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class ResumeSummarizer:
    """
    A specialized text summarizer for resumes and professional documents
    using pre-trained Hugging Face models.
    """
    
    def __init__(self, model_name: str = "facebook/bart-large-cnn", device: str = "auto"):
        """
        Initialize the summarizer with a pre-trained model.
        
        Args:
            model_name (str): Hugging Face model name
            device (str): Device to run the model on ('auto', 'cpu', 'cuda')
        """
        self.model_name = model_name
        
        # Determine device
        if device == "auto":
            self.device = "cuda" if torch.cuda.is_available() else "cpu"
        else:
            self.device = device
        
        logger.info(f"Using device: {self.device}")
        
        # Initialize model and tokenizer
        self.tokenizer = None
        self.model = None
        self.summarization_pipeline = None
        
        # Model-specific configurations
        self.model_configs = {
            "facebook/bart-large-cnn": {
                "max_length": 1024,
                "min_length": 50,
                "do_sample": False,
                "early_stopping": True,
                "length_penalty": 2.0,
                "no_repeat_ngram_size": 3
            },
            "t5-base": {
                "max_length": 512,
                "min_length": 30,
                "do_sample": True,
                "temperature": 0.7,
                "top_k": 50,
                "top_p": 0.95
            },
            "google/pegasus-xsum": {
                "max_length": 256,
                "min_length": 32,
                "do_sample": False,
                "early_stopping": True,
                "length_penalty": 1.0
            }
        }
        
        self._load_model()
    
    def _load_model(self):
        """Load the model and tokenizer."""
        try:
            logger.info(f"Loading model: {self.model_name}")
            
            # Use pipeline for easier inference
            self.summarization_pipeline = pipeline(
                "summarization",
                model=self.model_name,
                device=0 if self.device == "cuda" else -1,
                torch_dtype=torch.float16 if self.device == "cuda" else torch.float32
            )
            
            logger.info("Model loaded successfully")
            
        except Exception as e:
            logger.error(f"Failed to load model: {str(e)}")
            # Fallback to a smaller model
            logger.info("Falling back to distilbart-cnn-12-6")
            self.model_name = "sshleifer/distilbart-cnn-12-6"
            self.summarization_pipeline = pipeline(
                "summarization",
                model=self.model_name,
                device=0 if self.device == "cuda" else -1
            )
    
    def chunk_text(self, text: str, max_chunk_length: int = 1000) -> List[str]:
        """
        Split text into manageable chunks for processing.
        
        Args:
            text (str): Input text to chunk
            max_chunk_length (int): Maximum length of each chunk
            
        Returns:
            List[str]: List of text chunks
        """
        # Split by sentences first
        sentences = re.split(r'[.!?]+', text)
        
        chunks = []
        current_chunk = ""
        
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue
            
            # Check if adding this sentence exceeds the limit
            if len(current_chunk) + len(sentence) + 1 > max_chunk_length:
                if current_chunk:
                    chunks.append(current_chunk.strip())
                current_chunk = sentence
            else:
                current_chunk += " " + sentence if current_chunk else sentence
        
        # Add the last chunk
        if current_chunk:
            chunks.append(current_chunk.strip())
        
        return chunks
    
    def summarize_text(self, text: str, max_length: int = None, min_length: int = None) -> Dict[str, Any]:
        """
        Generate a summary of the input text.
        
        Args:
            text (str): Text to summarize
            max_length (int): Maximum length of summary
            min_length (int): Minimum length of summary
            
        Returns:
            Dict[str, Any]: Summary results
        """
        try:
            if not text.strip():
                return {
                    "success": False,
                    "error": "Input text is empty",
                    "summary": "",
                    "original_length": 0,
                    "summary_length": 0
                }
            
            # Get model configuration
            config = self.model_configs.get(self.model_name, self.model_configs["facebook/bart-large-cnn"])
            
            # Use provided parameters or defaults
            max_len = max_length or config["max_length"]
            min_len = min_length or config["min_length"]
            
            # Adjust for input length
            input_length = len(text.split())
            if input_length < min_len:
                min_len = min(min_len, input_length // 2)
            
            if input_length < 50:  # Very short text
                return {
                    "success": True,
                    "summary": text,
                    "original_length": input_length,
                    "summary_length": input_length,
                    "compression_ratio": 1.0
                }
            
            # Handle long texts by chunking
            if len(text) > 1000:
                chunks = self.chunk_text(text, 1000)
                summaries = []
                
                for chunk in chunks:
                    try:
                        chunk_summary = self.summarization_pipeline(
                            chunk,
                            max_length=min(max_len, len(chunk.split()) // 2),
                            min_length=min(min_len, len(chunk.split()) // 4),
                            do_sample=config.get("do_sample", False),
                            temperature=config.get("temperature", 1.0),
                            top_k=config.get("top_k", 50),
                            top_p=config.get("top_p", 1.0),
                            length_penalty=config.get("length_penalty", 1.0),
                            no_repeat_ngram_size=config.get("no_repeat_ngram_size", 3)
                        )
                        summaries.append(chunk_summary[0]['summary_text'])
                    except Exception as e:
                        logger.warning(f"Failed to summarize chunk: {str(e)}")
                        continue
                
                # Combine chunk summaries
                combined_summary = " ".join(summaries)
                
                # If combined summary is still too long, summarize it again
                if len(combined_summary.split()) > max_len:
                    final_summary = self.summarization_pipeline(
                        combined_summary,
                        max_length=max_len,
                        min_length=min_len,
                        **{k: v for k, v in config.items() if k not in ['max_length', 'min_length']}
                    )
                    summary = final_summary[0]['summary_text']
                else:
                    summary = combined_summary
            else:
                # Direct summarization for shorter texts
                result = self.summarization_pipeline(
                    text,
                    max_length=max_len,
                    min_length=min_len,
                    **{k: v for k, v in config.items() if k not in ['max_length', 'min_length']}
                )
                summary = result[0]['summary_text']
            
            # Calculate metrics
            original_length = len(text.split())
            summary_length = len(summary.split())
            compression_ratio = summary_length / original_length if original_length > 0 else 0
            
            return {
                "success": True,
                "summary": summary,
                "original_length": original_length,
                "summary_length": summary_length,
                "compression_ratio": compression_ratio,
                "model_used": self.model_name
            }
            
        except Exception as e:
            logger.error(f"Summarization failed: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "summary": "",
                "original_length": len(text.split()) if text else 0,
                "summary_length": 0,
                "compression_ratio": 0
            }
    
    def summarize_resume_sections(self, sections: Dict[str, str]) -> Dict[str, Any]:
        """
        Summarize different sections of a resume with section-specific handling.
        
        Args:
            sections (Dict[str, str]): Dictionary of resume sections
            
        Returns:
            Dict[str, Any]: Summarized sections
        """
        try:
            summarized_sections = {}
            
            # Section-specific summarization parameters
            section_configs = {
                'summary': {'max_length': 100, 'min_length': 30},
                'experience': {'max_length': 200, 'min_length': 50},
                'education': {'max_length': 80, 'min_length': 20},
                'skills': {'max_length': 60, 'min_length': 15},
                'contact': {'max_length': 40, 'min_length': 10},
                'other': {'max_length': 100, 'min_length': 25}
            }
            
            for section_name, section_text in sections.items():
                if not section_text.strip():
                    summarized_sections[section_name] = {
                        "summary": "",
                        "original_length": 0,
                        "summary_length": 0
                    }
                    continue
                
                config = section_configs.get(section_name, {'max_length': 100, 'min_length': 30})
                
                # Special handling for skills section (keep as-is if it's already concise)
                if section_name == 'skills' and len(section_text.split()) < 30:
                    summarized_sections[section_name] = {
                        "summary": section_text,
                        "original_length": len(section_text.split()),
                        "summary_length": len(section_text.split())
                    }
                    continue
                
                # Special handling for contact info (minimal summarization)
                if section_name == 'contact':
                    # Extract key contact details without summarization
                    summarized_sections[section_name] = {
                        "summary": section_text,
                        "original_length": len(section_text.split()),
                        "summary_length": len(section_text.split())
                    }
                    continue
                
                result = self.summarize_text(
                    section_text,
                    max_length=config['max_length'],
                    min_length=config['min_length']
                )
                
                summarized_sections[section_name] = {
                    "summary": result["summary"] if result["success"] else section_text,
                    "original_length": result["original_length"],
                    "summary_length": result["summary_length"],
                    "success": result["success"]
                }
            
            return {
                "success": True,
                "sections": summarized_sections,
                "total_original_length": sum(s["original_length"] for s in summarized_sections.values()),
                "total_summary_length": sum(s["summary_length"] for s in summarized_sections.values())
            }
            
        except Exception as e:
            logger.error(f"Resume section summarization failed: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "sections": {}
            }
    
    def generate_resume_summary(self, classified_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate a comprehensive resume summary from classified data.
        
        Args:
            classified_data (Dict[str, Any]): Output from ResumeTextClassifier
            
        Returns:
            Dict[str, Any]: Comprehensive resume summary
        """
        try:
            if not classified_data.get('success', False):
                return {
                    "success": False,
                    "error": "Invalid input data",
                    "comprehensive_summary": "",
                    "section_summaries": {}
                }
            
            sections = classified_data.get('sections', {})
            skills = classified_data.get('skills', {})
            work_experience = classified_data.get('work_experience', [])
            contact_info = classified_data.get('contact_info', {})
            
            # Summarize individual sections
            section_summaries = self.summarize_resume_sections(sections)
            
            # Create a comprehensive summary
            comprehensive_parts = []
            
            # Add professional summary
            if sections.get('summary'):
                summary_result = self.summarize_text(sections['summary'], max_length=80, min_length=20)
                if summary_result['success']:
                    comprehensive_parts.append(summary_result['summary'])
            
            # Add skills summary
            if skills:
                skills_text = []
                for category, skill_list in skills.items():
                    if skill_list:
                        skills_text.append(f"{category.replace('_', ' ').title()}: {', '.join(skill_list[:5])}")
                comprehensive_parts.append("Key skills include " + "; ".join(skills_text))
            
            # Add experience summary
            if work_experience:
                exp_count = len(work_experience)
                comprehensive_parts.append(f"Has {exp_count} work experience entries")
            
            comprehensive_summary = ". ".join(comprehensive_parts) + "." if comprehensive_parts else "No summary available."
            
            return {
                "success": True,
                "comprehensive_summary": comprehensive_summary,
                "section_summaries": section_summaries.get('sections', {}),
                "metrics": {
                    "total_original_words": section_summaries.get('total_original_length', 0),
                    "total_summary_words": section_summaries.get('total_summary_length', 0),
                    "sections_processed": len(section_summaries.get('sections', {})),
                    "skills_categories": len(skills),
                    "work_experiences": len(work_experience)
                }
            }
            
        except Exception as e:
            logger.error(f"Resume summary generation failed: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "comprehensive_summary": "",
                "section_summaries": {}
            }


def main():
    """Test function for the summarizer."""
    # Initialize summarizer
    summarizer = ResumeSummarizer()
    
    # Sample text for testing
    sample_text = """
    John Doe is an experienced software engineer with over 5 years of experience in full-stack development.
    He has extensive experience working with Python, JavaScript, React, and Django frameworks.
    Throughout his career, he has led multiple projects, implemented scalable solutions, and mentored junior developers.
    John holds a Bachelor's degree in Computer Science from XYZ University with a GPA of 3.8.
    He is proficient in cloud technologies including AWS, Docker, and Kubernetes.
    His technical skills include database management with PostgreSQL and MongoDB, API development, and DevOps practices.
    John has successfully delivered projects that improved system performance by 40% and reduced operational costs.
    """
    
    # Test summarization
    result = summarizer.summarize_text(sample_text, max_length=100, min_length=30)
    
    if result['success']:
        print("Summarization successful!")
        print(f"Original length: {result['original_length']} words")
        print(f"Summary length: {result['summary_length']} words")
        print(f"Compression ratio: {result['compression_ratio']:.2f}")
        print(f"Summary: {result['summary']}")
    else:
        print(f"Summarization failed: {result['error']}")


if __name__ == "__main__":
    main()
