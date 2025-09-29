#!/usr/bin/env python3
"""
Model Initialization Script

Downloads and caches Hugging Face models for the Resume Summarizer.
This script ensures all required models are available before the application starts.
"""

import os
import sys
import logging
from pathlib import Path
from typing import List, Dict, Any
import argparse

# Add app directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'app'))

try:
    from model_manager import ModelRegistry, ModelDownloader, get_model_manager
    from utils import format_file_size
except ImportError as e:
    print(f"Error importing modules: {e}")
    print("Make sure you're running this from the project root directory")
    sys.exit(1)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class ModelInitializer:
    """Handles initialization and setup of Hugging Face models."""
    
    def __init__(self, cache_dir: str = "models"):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(exist_ok=True)
        self.downloader = ModelDownloader(str(self.cache_dir))
        
        # Default models to download (lightweight but effective)
        self.default_models = [
            "sshleifer/distilbart-cnn-12-6",  # Fast, small summarization model
            "facebook/bart-large-cnn",         # High-quality summarization model
        ]
        
        # Optional models (can be downloaded later)
        self.optional_models = [
            "google/pegasus-xsum",
            "t5-base",
            "microsoft/DialoGPT-medium"
        ]
    
    def check_requirements(self) -> bool:
        """Check if all required packages are installed."""
        logger.info("Checking requirements...")
        
        required_packages = [
            'torch', 'transformers', 'huggingface_hub', 
            'numpy', 'accelerate', 'safetensors'
        ]
        
        missing_packages = []
        for package in required_packages:
            try:
                __import__(package.replace('-', '_'))
                logger.info(f"✓ {package}")
            except ImportError:
                missing_packages.append(package)
                logger.error(f"✗ {package} - MISSING")
        
        if missing_packages:
            logger.error(f"Missing packages: {', '.join(missing_packages)}")
            logger.error("Run: pip install -r requirements.txt")
            return False
        
        logger.info("All required packages are installed!")
        return True
    
    def get_disk_space_info(self) -> Dict[str, Any]:
        """Get disk space information."""
        try:
            import shutil
            total, used, free = shutil.disk_usage(self.cache_dir)
            return {
                'total_gb': total / (1024**3),
                'used_gb': used / (1024**3), 
                'free_gb': free / (1024**3)
            }
        except Exception as e:
            logger.warning(f"Could not get disk space info: {e}")
            return {}
    
    def estimate_download_size(self, models: List[str]) -> float:
        """Estimate total download size in GB."""
        total_size = 0
        for model_name in models:
            info = ModelRegistry.get_model_info(model_name)
            if info:
                total_size += info.get('size_gb', 0.5)  # Default estimate
            else:
                total_size += 0.5  # Default estimate for unknown models
        return total_size
    
    def download_models(self, models: List[str], force: bool = False) -> Dict[str, bool]:
        """Download specified models."""
        results = {}
        
        # Check disk space
        disk_info = self.get_disk_space_info()
        if disk_info:
            required_space = self.estimate_download_size(models)
            if disk_info['free_gb'] < required_space * 1.2:  # 20% buffer
                logger.warning(f"Low disk space! Required: {required_space:.1f}GB, Available: {disk_info['free_gb']:.1f}GB")
        
        logger.info(f"Starting download of {len(models)} models...")
        logger.info("=" * 60)
        
        for i, model_name in enumerate(models, 1):
            logger.info(f"[{i}/{len(models)}] Processing {model_name}...")
            
            # Get model info
            info = ModelRegistry.get_model_info(model_name)
            if info:
                logger.info(f"  Description: {info['description']}")
                logger.info(f"  Size: ~{info['size_gb']:.1f} GB")
                logger.info(f"  Task: {info['task']}")
            
            # Check if already cached
            if self.downloader.is_model_cached(model_name) and not force:
                logger.info(f"  ✓ Already cached, skipping download")
                results[model_name] = True
                continue
            
            # Download model
            try:
                success = self.downloader.download_model(model_name, force_download=force)
                if success:
                    logger.info(f"  ✓ Successfully downloaded {model_name}")
                else:
                    logger.error(f"  ✗ Failed to download {model_name}")
                results[model_name] = success
            except KeyboardInterrupt:
                logger.info(f"\n  ⚠ Download interrupted by user")
                results[model_name] = False
                break
            except Exception as e:
                logger.error(f"  ✗ Error downloading {model_name}: {e}")
                results[model_name] = False
            
            logger.info("-" * 40)
        
        return results
    
    def test_models(self, models: List[str]) -> Dict[str, bool]:
        """Test that downloaded models can be loaded and used."""
        logger.info("Testing model loading...")
        results = {}
        
        manager = get_model_manager(str(self.cache_dir))
        
        for model_name in models:
            logger.info(f"Testing {model_name}...")
            try:
                # Load model
                pipeline = manager.load_model(model_name)
                if pipeline is None:
                    logger.error(f"  ✗ Failed to load {model_name}")
                    results[model_name] = False
                    continue
                
                # Test inference
                test_text = "This is a test sentence for model validation."
                result = pipeline(test_text, max_length=50, min_length=10, do_sample=False)
                
                if result and len(result) > 0:
                    logger.info(f"  ✓ {model_name} working correctly")
                    results[model_name] = True
                else:
                    logger.error(f"  ✗ {model_name} inference failed")
                    results[model_name] = False
                
                # Unload to free memory
                manager.unload_model(model_name)
                
            except Exception as e:
                logger.error(f"  ✗ Error testing {model_name}: {e}")
                results[model_name] = False
        
        return results
    
    def cleanup_old_models(self):
        """Clean up old or corrupted model files."""
        logger.info("Cleaning up old model files...")
        self.downloader.cleanup_old_models(keep_latest=3)
    
    def print_summary(self, download_results: Dict[str, bool], test_results: Dict[str, bool] = None):
        """Print initialization summary."""
        logger.info("=" * 60)
        logger.info("MODEL INITIALIZATION SUMMARY")
        logger.info("=" * 60)
        
        successful_downloads = sum(download_results.values())
        total_models = len(download_results)
        
        logger.info(f"Download Results: {successful_downloads}/{total_models} successful")
        
        for model_name, success in download_results.items():
            status = "✓" if success else "✗"
            logger.info(f"  {status} {model_name}")
        
        if test_results:
            successful_tests = sum(test_results.values())
            logger.info(f"\nTest Results: {successful_tests}/{len(test_results)} successful")
            
            for model_name, success in test_results.items():
                status = "✓" if success else "✗"
                logger.info(f"  {status} {model_name}")
        
        # Disk usage
        disk_info = self.get_disk_space_info()
        if disk_info:
            logger.info(f"\nDisk Usage:")
            logger.info(f"  Free space: {disk_info['free_gb']:.1f} GB")
            logger.info(f"  Total space: {disk_info['total_gb']:.1f} GB")
        
        logger.info(f"\nModels cached in: {self.cache_dir.absolute()}")


def main():
    """Main function for model initialization."""
    parser = argparse.ArgumentParser(description="Initialize Hugging Face models for Resume Summarizer")
    
    parser.add_argument(
        '--models', '-m',
        nargs='+',
        help='Specific models to download (default: download default models)'
    )
    
    parser.add_argument(
        '--all', '-a',
        action='store_true',
        help='Download all available models'
    )
    
    parser.add_argument(
        '--force', '-f',
        action='store_true',
        help='Force re-download even if models exist'
    )
    
    parser.add_argument(
        '--test-only', '-t',
        action='store_true',
        help='Only test existing models, do not download'
    )
    
    parser.add_argument(
        '--cleanup', '-c',
        action='store_true',
        help='Clean up old model files'
    )
    
    parser.add_argument(
        '--cache-dir',
        default='models',
        help='Directory to cache models (default: models/)'
    )
    
    parser.add_argument(
        '--list', '-l',
        action='store_true',
        help='List available models and exit'
    )
    
    args = parser.parse_args()
    
    # Initialize
    initializer = ModelInitializer(args.cache_dir)
    
    # List models and exit
    if args.list:
        print("Available Models:")
        print("=" * 50)
        for model_name in ModelRegistry.list_models():
            info = ModelRegistry.get_model_info(model_name)
            print(f"\n{model_name}")
            if info:
                print(f"  Description: {info['description']}")
                print(f"  Size: ~{info['size_gb']:.1f} GB")
                print(f"  Task: {info['task']}")
                print(f"  Quality: {info['quality']} | Speed: {info['speed']}")
        return
    
    # Check requirements
    if not initializer.check_requirements():
        sys.exit(1)
    
    # Cleanup if requested
    if args.cleanup:
        initializer.cleanup_old_models()
        return
    
    # Determine which models to process
    if args.models:
        models_to_process = args.models
    elif args.all:
        models_to_process = ModelRegistry.list_models()
    else:
        models_to_process = initializer.default_models
    
    logger.info(f"Processing models: {', '.join(models_to_process)}")
    
    # Validate model names
    available_models = ModelRegistry.list_models()
    invalid_models = [m for m in models_to_process if m not in available_models]
    if invalid_models:
        logger.error(f"Invalid model names: {', '.join(invalid_models)}")
        logger.info(f"Available models: {', '.join(available_models)}")
        sys.exit(1)
    
    download_results = {}
    test_results = {}
    
    try:
        # Download models (unless test-only)
        if not args.test_only:
            download_results = initializer.download_models(models_to_process, args.force)
            
            # Only test successfully downloaded models
            models_to_test = [m for m, success in download_results.items() if success]
        else:
            models_to_test = models_to_process
        
        # Test models
        if models_to_test:
            test_results = initializer.test_models(models_to_test)
        
        # Print summary
        initializer.print_summary(download_results, test_results if models_to_test else None)
        
        # Exit with appropriate code
        if download_results:
            success_rate = sum(download_results.values()) / len(download_results)
            if success_rate < 1.0:
                logger.warning(f"Some models failed to download ({success_rate*100:.0f}% success rate)")
                sys.exit(1)
        
        logger.info("✓ Model initialization completed successfully!")
        
    except KeyboardInterrupt:
        logger.info("\n⚠ Model initialization interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"✗ Model initialization failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
