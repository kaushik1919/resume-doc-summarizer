# Makefile for Resume Summarizer Project
# Provides convenient commands for development, testing, and deployment

.PHONY: help install install-dev test test-coverage lint format clean run docker build deploy docs

# Default target
help:
	@echo "Resume Summarizer - Available Commands"
	@echo "======================================"
	@echo ""
	@echo "Setup and Installation:"
	@echo "  install        Install production dependencies"
	@echo "  install-dev    Install development dependencies"
	@echo "  setup          Run complete project setup"
	@echo ""
	@echo "Development:"
	@echo "  run            Start development server"
	@echo "  test           Run test suite"
	@echo "  test-coverage  Run tests with coverage report"
	@echo "  lint           Run code linting"
	@echo "  format         Format code with black and isort"
	@echo "  clean          Clean temporary files and caches"
	@echo ""
	@echo "Quality Assurance:"
	@echo "  check          Run all quality checks"
	@echo "  security       Run security checks"
	@echo "  type-check     Run type checking with mypy"
	@echo ""
	@echo "Documentation:"
	@echo "  docs           Generate documentation"
	@echo "  docs-serve     Serve documentation locally"
	@echo ""
	@echo "Deployment:"
	@echo "  docker         Build Docker image"
	@echo "  build          Build distribution packages"
	@echo "  deploy         Deploy to production (requires setup)"

# Installation targets
install:
	@echo "Installing production dependencies..."
	pip install -r requirements.txt

install-dev: install
	@echo "Installing development dependencies..."
	pip install -r requirements-dev.txt
	pre-commit install

setup:
	@echo "Running complete project setup..."
	python setup.py

# Development targets
run:
	@echo "Starting development server..."
	cd app && python app.py

test:
	@echo "Running test suite..."
	python tests/test_suite.py

test-coverage:
	@echo "Running tests with coverage..."
	pytest --cov=app --cov-report=html --cov-report=term tests/

lint:
	@echo "Running code linting..."
	flake8 app/ tests/
	bandit -r app/ -f json -o security-report.json || true

format:
	@echo "Formatting code..."
	black app/ tests/
	isort app/ tests/

type-check:
	@echo "Running type checks..."
	mypy app/ --ignore-missing-imports

security:
	@echo "Running security checks..."
	safety check
	bandit -r app/

check: lint type-check security
	@echo "All quality checks completed!"

# Cleanup targets
clean:
	@echo "Cleaning temporary files..."
	find . -type f -name "*.pyc" -delete
	find . -type d -name "__pycache__" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} +
	find . -type d -name ".pytest_cache" -exec rm -rf {} +
	find . -type d -name ".mypy_cache" -exec rm -rf {} +
	rm -rf build/ dist/ htmlcov/ .coverage
	rm -f security-report.json

# Documentation targets
docs:
	@echo "Generating documentation..."
	@if [ ! -d "docs" ]; then \
		echo "Creating docs directory..."; \
		mkdir -p docs; \
		sphinx-quickstart docs --quiet --project="Resume Summarizer" --author="Contributors" --release="1.0.0" --language="en" --suffix=".rst" --master="index" --makefile --batchfile; \
	fi
	cd docs && make html

docs-serve: docs
	@echo "Serving documentation at http://localhost:8000"
	cd docs/_build/html && python -m http.server 8000

# Docker targets
docker:
	@echo "Building Docker image..."
	docker build -t resume-summarizer:latest .

docker-run: docker
	@echo "Running Docker container..."
	docker run -p 5000:5000 -v $(PWD)/uploads:/app/uploads resume-summarizer:latest

# Build and deployment targets
build: clean
	@echo "Building distribution packages..."
	python setup.py sdist bdist_wheel

deploy-check:
	@echo "Checking deployment requirements..."
	@command -v docker >/dev/null 2>&1 || { echo "Docker is required for deployment"; exit 1; }
	@[ -f ".env" ] || { echo "Environment file .env is required"; exit 1; }

deploy: deploy-check build docker
	@echo "Deploying to production..."
	@echo "Note: This is a template. Customize for your deployment method."
	# Add your deployment commands here
	# docker-compose up -d
	# kubectl apply -f k8s/
	# ansible-playbook deploy.yml

# Development workflow targets
dev-setup: install-dev
	@echo "Setting up development environment..."
	pre-commit install
	@echo "Creating .env file from template..."
	@if [ ! -f ".env" ]; then cp .env.example .env; fi
	@echo "Development setup complete!"

quick-test:
	@echo "Running quick tests..."
	python -m pytest tests/ -x -v --tb=short

full-check: format lint type-check test-coverage security
	@echo "Full quality check completed!"

# Model management targets
download-models:
	@echo "Downloading default models..."
	cd app && python -c "from model_manager import initialize_models; initialize_models()"

model-info:
	@echo "Displaying model information..."
	cd app && python -c "from model_manager import ModelRegistry; print('Available models:'); [print(f'- {m}') for m in ModelRegistry.list_models()]"

# Utility targets
requirements-update:
	@echo "Updating requirements files..."
	pip-compile requirements.in
	pip-compile requirements-dev.in

init-project:
	@echo "Initializing new project structure..."
	@mkdir -p app/modules app/api tests docs uploads models logs
	@touch app/__init__.py app/modules/__init__.py tests/__init__.py
	@echo "Project structure initialized!"

# Performance testing
perf-test:
	@echo "Running performance tests..."
	cd app && python -m cProfile -o profile_output.prof app.py &
	sleep 5
	curl -X POST -F "file=@../tests/sample_resume.pdf" http://localhost:5000/upload
	pkill -f "python -m cProfile"
	@echo "Performance profile saved to app/profile_output.prof"

# Database operations (for future use)
db-init:
	@echo "Database operations not implemented yet"

db-migrate:
	@echo "Database operations not implemented yet"

# Monitoring and health checks
health-check:
	@echo "Checking application health..."
	@curl -s http://localhost:5000/health | jq . || echo "Application not running or jq not installed"

logs:
	@echo "Showing recent application logs..."
	@tail -f logs/app.log 2>/dev/null || echo "No log file found. Start the application first."

# Version management
version:
	@echo "Current version: $(shell grep version setup.py | cut -d'"' -f2)"

tag-release:
	@echo "Tagging release..."
	@read -p "Enter version (e.g., v1.0.0): " version; \
	git tag -a $$version -m "Release $$version"; \
	git push origin $$version

# Environment info
env-info:
	@echo "Environment Information:"
	@echo "======================="
	@echo "Python version: $(shell python --version)"
	@echo "Pip version: $(shell pip --version)"
	@echo "Virtual environment: $(shell echo $$VIRTUAL_ENV)"
	@echo "Current directory: $(shell pwd)"
	@echo "Git branch: $(shell git branch --show-current 2>/dev/null || echo 'Not a git repository')"
