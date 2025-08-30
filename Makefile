.PHONY: help dev test run lint clean install-backend install-frontend install format coverage security-check

help:
	@echo "FactualLM Development Commands"
	@echo "=============================="
	@echo "make dev          - Setup development environment"
	@echo "make test         - Run all tests with coverage"
	@echo "make run          - Start the API server"
	@echo "make lint         - Run code quality checks"
	@echo "make format       - Auto-format code"
	@echo "make clean        - Remove generated files"
	@echo "make coverage     - Generate HTML coverage report"
	@echo "make security-check - Run security vulnerability scan"

# Development setup
dev: install-backend install-frontend
	cd backend && pre-commit install
	@echo "Development environment ready!"
	@echo "Run 'make test' to verify setup"

install-backend:
	cd backend && pip install poetry
	cd backend && poetry install

install-frontend:
	cd frontend && npm install

# Testing
test:
	cd backend && poetry run pytest tests/ -v --cov=app --cov-report=term-missing --cov-report=html --cov-fail-under=70

test-unit:
	cd backend && poetry run pytest tests/unit/ -v

test-integration:
	cd backend && poetry run pytest tests/integration/ -v

test-property:
	cd backend && poetry run pytest tests/property/ -v

coverage:
	cd backend && poetry run pytest --cov=app --cov-report=html
	@echo "Coverage report generated at backend/htmlcov/index.html"

# Running
run:
	cd backend && poetry run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

run-frontend:
	cd frontend && npm run dev

run-all:
	@echo "Starting backend and frontend..."
	@make -j 2 run run-frontend

# Code quality
lint:
	cd backend && poetry run ruff check app/ tests/
	cd backend && poetry run mypy app/ --ignore-missing-imports
	cd backend && poetry run black --check app/ tests/

format:
	cd backend && poetry run black app/ tests/
	cd backend && poetry run isort app/ tests/ --profile black
	cd backend && poetry run ruff check --fix app/ tests/

# Security
security-check:
	cd backend && poetry run pip-audit
	cd backend && poetry run bandit -r app/
	@echo "Checking for secrets..."
	cd backend && poetry run detect-secrets scan

# Database
db-init:
	cd backend && poetry run alembic init alembic

db-migrate:
	cd backend && poetry run alembic revision --autogenerate -m "$(msg)"

db-upgrade:
	cd backend && poetry run alembic upgrade head

db-downgrade:
	cd backend && poetry run alembic downgrade -1

# Cleaning
clean:
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	find . -type f -name "*.coverage" -delete
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".ruff_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "htmlcov" -exec rm -rf {} + 2>/dev/null || true
	rm -rf backend/dist backend/build
	rm -rf frontend/dist frontend/build

# Docker
docker-build:
	docker-compose build

docker-up:
	docker-compose up -d

docker-down:
	docker-compose down

docker-logs:
	docker-compose logs -f

# Documentation
docs-serve:
	cd docs && python -m http.server 8080