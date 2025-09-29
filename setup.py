#!/usr/bin/env python3
"""
Setup and Installation Script for Resume Summarizer

This script helps set up the Resume Summarizer application by:
1. Creating necessary directories
2. Installing Python dependencies
3. Downloading required NLTK data
4. Validating the installation
"""

import os
import sys
import subprocess
import venv
from pathlib import Path


def run_command(command, description=""):
    """Run a shell command and handle errors."""
    print(f"{'=' * 60}")
    if description:
        print(f"Step: {description}")
    print(f"Running: {command}")
    print(f"{'=' * 60}")
    
    try:
        result = subprocess.run(
            command, 
            shell=True, 
            check=True, 
            capture_output=False,
            text=True
        )
        print(f"✅ Success: {description}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed: {description}")
        print(f"Error: {e}")
        return False


def check_python_version():
    """Check if Python version is compatible."""
    print("Checking Python version...")
    version = sys.version_info
    
    if version.major < 3 or (version.major == 3 and version.minor < 8):
        print(f"❌ Python {version.major}.{version.minor} is not supported.")
        print("Please install Python 3.8 or higher.")
        return False
    
    print(f"✅ Python {version.major}.{version.minor}.{version.micro} is compatible.")
    return True


def create_virtual_environment(venv_path="venv"):
    """Create a Python virtual environment."""
    if os.path.exists(venv_path):
        print(f"Virtual environment '{venv_path}' already exists.")
        return True
    
    print(f"Creating virtual environment at '{venv_path}'...")
    try:
        venv.create(venv_path, with_pip=True)
        print(f"✅ Virtual environment created successfully.")
        return True
    except Exception as e:
        print(f"❌ Failed to create virtual environment: {e}")
        return False


def install_dependencies(venv_path="venv"):
    """Install Python dependencies."""
    requirements_file = "requirements.txt"
    
    if not os.path.exists(requirements_file):
        print(f"❌ {requirements_file} not found!")
        return False
    
    # Determine pip path based on OS
    if sys.platform == "win32":
        pip_path = os.path.join(venv_path, "Scripts", "pip")
        python_path = os.path.join(venv_path, "Scripts", "python")
    else:
        pip_path = os.path.join(venv_path, "bin", "pip")
        python_path = os.path.join(venv_path, "bin", "python")
    
    # Install dependencies
    commands = [
        f'"{pip_path}" install --upgrade pip',
        f'"{pip_path}" install -r {requirements_file}'
    ]
    
    for cmd in commands:
        if not run_command(cmd, f"Installing dependencies"):
            return False
    
    return True


def download_nltk_data(venv_path="venv"):
    """Download required NLTK data."""
    if sys.platform == "win32":
        python_path = os.path.join(venv_path, "Scripts", "python")
    else:
        python_path = os.path.join(venv_path, "bin", "python")
    
    nltk_downloads = [
        "punkt",
        "stopwords",
        "averaged_perceptron_tagger",
        "wordnet"
    ]
    
    for dataset in nltk_downloads:
        cmd = f'"{python_path}" -c "import nltk; nltk.download(\'{dataset}\')"'
        if not run_command(cmd, f"Downloading NLTK dataset: {dataset}"):
            print(f"⚠️ Warning: Failed to download {dataset}, but continuing...")
    
    return True


def create_directories():
    """Create necessary directories."""
    directories = [
        "uploads",
        "models",
        "logs"
    ]
    
    for directory in directories:
        try:
            Path(directory).mkdir(exist_ok=True)
            print(f"✅ Created directory: {directory}")
        except Exception as e:
            print(f"❌ Failed to create directory {directory}: {e}")
            return False
    
    return True


def validate_installation(venv_path="venv"):
    """Validate the installation by importing key modules."""
    if sys.platform == "win32":
        python_path = os.path.join(venv_path, "Scripts", "python")
    else:
        python_path = os.path.join(venv_path, "bin", "python")
    
    test_imports = [
        "flask",
        "torch",
        "transformers",
        "PyPDF2",
        "pdfplumber",
        "nltk",
        "sklearn"
    ]
    
    print("\nValidating installation...")
    print("=" * 60)
    
    failed_imports = []
    
    for module in test_imports:
        cmd = f'"{python_path}" -c "import {module}; print(f\'{module}: OK\')"'
        try:
            result = subprocess.run(cmd, shell=True, check=True, capture_output=True, text=True)
            print(f"✅ {module}: OK")
        except subprocess.CalledProcessError:
            print(f"❌ {module}: FAILED")
            failed_imports.append(module)
    
    if failed_imports:
        print(f"\n❌ Installation validation failed. Missing modules: {', '.join(failed_imports)}")
        return False
    
    print("\n✅ All modules imported successfully!")
    return True


def test_application(venv_path="venv"):
    """Test basic application functionality."""
    if sys.platform == "win32":
        python_path = os.path.join(venv_path, "Scripts", "python")
    else:
        python_path = os.path.join(venv_path, "bin", "python")
    
    print("\nTesting application modules...")
    print("=" * 60)
    
    test_files = [
        "app/modules/pdf_parser.py",
        "app/modules/text_classifier.py",
        "app/modules/summarizer.py"
    ]
    
    for test_file in test_files:
        if not os.path.exists(test_file):
            print(f"⚠️ Test file not found: {test_file}")
            continue
        
        cmd = f'"{python_path}" {test_file}'
        module_name = os.path.basename(test_file).replace('.py', '')
        
        try:
            result = subprocess.run(cmd, shell=True, check=True, capture_output=True, text=True)
            print(f"✅ {module_name}: Test passed")
        except subprocess.CalledProcessError as e:
            print(f"⚠️ {module_name}: Test failed (this may be expected if no test data)")


def print_next_steps():
    """Print next steps for the user."""
    print("\n" + "=" * 80)
    print("🎉 INSTALLATION COMPLETE!")
    print("=" * 80)
    
    if sys.platform == "win32":
        activate_cmd = "venv\\Scripts\\activate"
        python_cmd = "python"
    else:
        activate_cmd = "source venv/bin/activate"
        python_cmd = "python"
    
    print("\nNext steps:")
    print("1. Activate the virtual environment:")
    print(f"   {activate_cmd}")
    print("\n2. Navigate to the app directory:")
    print("   cd app")
    print("\n3. Start the Flask application:")
    print(f"   {python_cmd} app.py")
    print("\n4. Open your browser and go to:")
    print("   http://localhost:5000")
    print("\n5. Test the API health endpoint:")
    print("   curl http://localhost:5000/health")
    
    print("\nFor more usage examples, see:")
    print("   - README.md")
    print("   - API_EXAMPLES.md")
    
    print("\nTroubleshooting:")
    print("   - Check logs in the 'logs/' directory")
    print("   - Ensure all dependencies are installed")
    print("   - Verify Python version (3.8+)")


def main():
    """Main setup function."""
    print("Resume Summarizer - Setup Script")
    print("=" * 80)
    
    # Step 1: Check Python version
    if not check_python_version():
        sys.exit(1)
    
    # Step 2: Create directories
    if not create_directories():
        print("❌ Failed to create directories")
        sys.exit(1)
    
    # Step 3: Create virtual environment
    venv_path = "venv"
    if not create_virtual_environment(venv_path):
        print("❌ Failed to create virtual environment")
        sys.exit(1)
    
    # Step 4: Install dependencies
    if not install_dependencies(venv_path):
        print("❌ Failed to install dependencies")
        sys.exit(1)
    
    # Step 5: Download NLTK data
    if not download_nltk_data(venv_path):
        print("⚠️ Some NLTK downloads failed, but continuing...")
    
    # Step 6: Validate installation
    if not validate_installation(venv_path):
        print("❌ Installation validation failed")
        sys.exit(1)
    
    # Step 7: Test application modules
    test_application(venv_path)
    
    # Step 8: Print next steps
    print_next_steps()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n❌ Setup interrupted by user.")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n❌ Setup failed with unexpected error: {e}")
        sys.exit(1)
