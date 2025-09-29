"""
Model Manager Module

Handles downloading, caching, and initialization of machine learning models
from Hugging Face Hub with proper error handling and fallback mechanisms.
"""

import os
import logging
import json
from pathlib import Path
from typing import Dict, Any, Optional, List, Tuple
import torch
from transformers import (
    AutoTokenizer,
    AutoModelForSeq2SeqLM, 
    pipeline,
    Pipeline
)
from huggingface_hub import hf_hub_download, HfApi
import requests

logger = logging.getLogger(__name__)


class ModelRegistry:
    """Registry of available models with their configurations."""
    
    MODELS = {
        "facebook/bart-large-cnn": {
            "description": "High-quality CNN/DailyMail fine-tuned BART model for summarization",
            "size_gb": 1.6,
            "max_input_tokens": 1024,
            "max_output_tokens": 256,
            "min_output_tokens": 50,
            "task": "summarization",
            "quality": "high",
            "speed": "medium"
        },
        "sshleifer/distilbart-cnn-12-6": {
            "description": "Distilled BART model - smaller and faster",
            "size_gb": 0.6,
            "max_input_tokens": 1024, 
            "max_output_tokens": 256,
            "min_output_tokens": 30,
            "task": "summarization",
            "quality": "medium",
            "speed": "fast"
        },
        "google/pegasus-xsum": {
            "description": "PEGASUS model fine-tuned on XSum dataset",
            "size_gb": 2.1,
            "max_input_tokens": 512,
            "max_output_tokens": 128,
            "min_output_tokens": 32,
            "task": "summarization", 
            "quality": "high",
            "speed": "medium"
        },
        "t5-base": {
            "description": "T5 base model for text-to-text generation",
            "size_gb": 0.9,
            "max_input_tokens": 512,
            "max_output_tokens": 256,
            "min_output_tokens": 30,
            "task": "text2text-generation",
            "quality": "medium",
            "speed": "medium"
        },
        "microsoft/DialoGPT-medium": {
            "description": "Conversational response generation model",
            "size_gb": 1.2,
            "max_input_tokens": 1024,
            "max_output_tokens": 256, 
            "min_output_tokens": 10,
            "task": "text-generation",
            "quality": "medium",
            "speed": "fast"
        }
    }
    
    @classmethod
    def get_model_info(cls, model_name: str) -> Optional[Dict[str, Any]]:
        """Get information about a specific model."""
        return cls.MODELS.get(model_name)
    
    @classmethod
    def list_models(cls, task: Optional[str] = None) -> List[str]:
        """List available models, optionally filtered by task."""
        if task:
            return [name for name, info in cls.MODELS.items() 
                   if info.get("task") == task]
        return list(cls.MODELS.keys())
    
    @classmethod
    def recommend_model(cls, quality: str = "medium", speed: str = "medium") -> str:
        """Recommend a model based on quality and speed preferences."""
        candidates = []
        for name, info in cls.MODELS.items():
            if info.get("quality") == quality and info.get("speed") == speed:
                candidates.append(name)
        
        if candidates:
            return candidates[0]
        
        # Fallback to distilbart as it's reliable and fast
        return "sshleifer/distilbart-cnn-12-6"


class ModelDownloader:
    """Handles model downloading and caching."""
    
    def __init__(self, cache_dir: str = "models"):
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(exist_ok=True)
        self.hf_api = HfApi()
    
    def is_model_available_online(self, model_name: str) -> bool:
        """Check if model exists on Hugging Face Hub."""
        try:
            self.hf_api.model_info(model_name)
            return True
        except Exception as e:
            logger.warning(f"Model {model_name} not found online: {e}")
            return False
    
    def is_model_cached(self, model_name: str) -> bool:
        """Check if model is already cached locally."""
        model_path = self.cache_dir / model_name.replace("/", "_")
        return model_path.exists() and any(model_path.iterdir())
    
    def download_model(self, model_name: str, force_download: bool = False) -> bool:
        """Download model to local cache."""
        try:
            if self.is_model_cached(model_name) and not force_download:
                logger.info(f"Model {model_name} already cached")
                return True
            
            if not self.is_model_available_online(model_name):
                logger.error(f"Model {model_name} not available online")
                return False
            
            logger.info(f"Downloading model {model_name}...")
            
            # Download using transformers which handles caching
            tokenizer = AutoTokenizer.from_pretrained(
                model_name,
                cache_dir=str(self.cache_dir)
            )
            
            model = AutoModelForSeq2SeqLM.from_pretrained(
                model_name,
                cache_dir=str(self.cache_dir),
                torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32
            )
            
            logger.info(f"Successfully downloaded {model_name}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to download {model_name}: {e}")
            return False
    
    def get_model_size(self, model_name: str) -> Optional[float]:
        """Get approximate model size in GB."""
        info = ModelRegistry.get_model_info(model_name)
        return info.get("size_gb") if info else None
    
    def cleanup_old_models(self, keep_latest: int = 2) -> None:
        """Clean up old cached models, keeping only the most recent."""
        try:
            model_dirs = [d for d in self.cache_dir.iterdir() if d.is_dir()]
            if len(model_dirs) <= keep_latest:
                return
            
            # Sort by modification time
            model_dirs.sort(key=lambda x: x.stat().st_mtime, reverse=True)
            
            for old_dir in model_dirs[keep_latest:]:
                logger.info(f"Removing old model cache: {old_dir}")
                import shutil
                shutil.rmtree(old_dir, ignore_errors=True)
                
        except Exception as e:
            logger.warning(f"Error during model cleanup: {e}")


class ModelManager:
    """Main model management class that handles loading and inference."""
    
    def __init__(self, cache_dir: str = "models", device: Optional[str] = None):
        self.cache_dir = cache_dir
        self.downloader = ModelDownloader(cache_dir)
        self.loaded_models: Dict[str, Pipeline] = {}
        
        # Determine device
        if device is None:
            self.device = 0 if torch.cuda.is_available() else -1
        else:
            self.device = device
        
        logger.info(f"ModelManager initialized with device: {self.device}")
    
    def load_model(self, model_name: str, force_reload: bool = False) -> Optional[Pipeline]:
        """Load a model for inference."""
        try:
            # Return cached model if available
            if model_name in self.loaded_models and not force_reload:
                return self.loaded_models[model_name]
            
            # Ensure model is downloaded
            if not self.downloader.download_model(model_name):
                logger.error(f"Failed to prepare model {model_name}")
                return None
            
            # Determine task type
            model_info = ModelRegistry.get_model_info(model_name)
            task = model_info.get("task", "summarization") if model_info else "summarization"
            
            logger.info(f"Loading model {model_name} for task: {task}")
            
            # Create pipeline
            try:
                model_pipeline = pipeline(
                    task,
                    model=model_name,
                    device=self.device,
                    model_kwargs={
                        "cache_dir": self.cache_dir,
                        "torch_dtype": torch.float16 if self.device >= 0 else torch.float32
                    }
                )
                
                self.loaded_models[model_name] = model_pipeline
                logger.info(f"Successfully loaded {model_name}")
                return model_pipeline
                
            except Exception as e:
                logger.error(f"Failed to create pipeline for {model_name}: {e}")
                return None
                
        except Exception as e:
            logger.error(f"Error loading model {model_name}: {e}")
            return None
    
    def unload_model(self, model_name: str) -> bool:
        """Unload a model from memory."""
        try:
            if model_name in self.loaded_models:
                del self.loaded_models[model_name]
                if torch.cuda.is_available():
                    torch.cuda.empty_cache()
                logger.info(f"Unloaded model {model_name}")
                return True
            return False
        except Exception as e:
            logger.error(f"Error unloading model {model_name}: {e}")
            return False
    
    def get_loaded_models(self) -> List[str]:
        """Get list of currently loaded models."""
        return list(self.loaded_models.keys())
    
    def get_model_stats(self) -> Dict[str, Any]:
        """Get statistics about model usage."""
        stats = {
            "loaded_models": len(self.loaded_models),
            "available_models": len(ModelRegistry.MODELS),
            "device": "GPU" if self.device >= 0 else "CPU",
            "cache_dir": str(self.cache_dir),
            "models": {}
        }
        
        for model_name in self.loaded_models:
            info = ModelRegistry.get_model_info(model_name)
            stats["models"][model_name] = {
                "loaded": True,
                "size_gb": info.get("size_gb", "unknown") if info else "unknown",
                "task": info.get("task", "unknown") if info else "unknown"
            }
        
        return stats
    
    def optimize_memory(self) -> None:
        """Optimize memory usage by clearing caches."""
        try:
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
                logger.info("Cleared CUDA cache")
            
            # Force garbage collection
            import gc
            gc.collect()
            logger.info("Performed garbage collection")
            
        except Exception as e:
            logger.warning(f"Error during memory optimization: {e}")
    
    def health_check(self) -> Dict[str, Any]:
        """Perform health check on model manager."""
        try:
            health = {
                "status": "healthy",
                "device_available": torch.cuda.is_available() if self.device >= 0 else True,
                "loaded_models": len(self.loaded_models),
                "cache_accessible": os.access(self.cache_dir, os.R_OK | os.W_OK),
                "errors": []
            }
            
            # Test a simple model if none loaded
            if not self.loaded_models:
                test_model = "sshleifer/distilbart-cnn-12-6"
                test_pipeline = self.load_model(test_model)
                if test_pipeline is None:
                    health["errors"].append(f"Failed to load test model: {test_model}")
                    health["status"] = "degraded"
                else:
                    # Test inference
                    try:
                        result = test_pipeline("This is a test sentence for the model.")
                        if not result:
                            health["errors"].append("Model inference test failed")
                            health["status"] = "degraded"
                    except Exception as e:
                        health["errors"].append(f"Model inference error: {str(e)}")
                        health["status"] = "degraded"
            
            return health
            
        except Exception as e:
            return {
                "status": "unhealthy",
                "error": str(e),
                "loaded_models": 0,
                "cache_accessible": False
            }


# Global model manager instance
_model_manager: Optional[ModelManager] = None


def get_model_manager(cache_dir: str = "models", device: Optional[str] = None) -> ModelManager:
    """Get the global model manager instance."""
    global _model_manager
    if _model_manager is None:
        _model_manager = ModelManager(cache_dir, device)
    return _model_manager


def initialize_models(models: List[str] = None, cache_dir: str = "models") -> Dict[str, bool]:
    """Initialize and download specified models."""
    if models is None:
        models = ["sshleifer/distilbart-cnn-12-6", "facebook/bart-large-cnn"]
    
    manager = get_model_manager(cache_dir)
    results = {}
    
    for model_name in models:
        logger.info(f"Initializing {model_name}...")
        success = manager.downloader.download_model(model_name)
        results[model_name] = success
        
        if success:
            logger.info(f"✓ {model_name} ready")
        else:
            logger.error(f"✗ {model_name} failed to initialize")
    
    return results


if __name__ == "__main__":
    # Test the model manager
    logging.basicConfig(level=logging.INFO)
    
    print("Testing Model Manager...")
    manager = get_model_manager()
    
    # Health check
    health = manager.health_check()
    print(f"Health Status: {health['status']}")
    
    # Model stats
    stats = manager.get_model_stats()
    print(f"Model Statistics: {stats}")
    
    # List available models
    models = ModelRegistry.list_models()
    print(f"Available Models: {models}")
    
    # Get recommendation
    recommended = ModelRegistry.recommend_model(quality="medium", speed="fast")
    print(f"Recommended Model: {recommended}")
