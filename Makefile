# Makefile for Django 5 + DRF project
# Provides common development commands

.PHONY: install migrate run test lint format dc-up dc-down dc-logs dc-build dc-shell dc-test dc-prod-up dc-prod-down seed help

# Default target
help:
	@echo "Available commands:"
	@echo "  install     - Install dependencies"
	@echo "  migrate     - Run database migrations"
	@echo "  run         - Start development server"
	@echo "  test        - Run tests"
	@echo "  lint        - Run linting checks"
	@echo "  format      - Format code with black and isort"
	@echo "  dc-up       - Start Docker services (development)"
	@echo "  dc-down     - Stop Docker services"
	@echo "  dc-build    - Build Docker images"
	@echo "  dc-logs     - Show Docker logs"
	@echo "  dc-shell    - Open shell in web container"
	@echo "  dc-test     - Run tests in Docker container"
	@echo "  dc-test-setup - Test Docker setup and configuration"
	@echo "  dc-prod-up  - Start production Docker services"
	@echo "  dc-prod-down- Stop production Docker services"
	@echo "  seed        - Seed events for demo user"

# Install dependencies
install:
	pip install -r requirements.txt

# Run database migrations
migrate:
	python manage.py migrate

# Start development server
run:
	python manage.py runserver

# Run tests
test:
	python manage.py test

# Run linting checks
lint:
	python -m black --check .
	python -m isort --check-only .

# Format code
format:
	python -m black .
	python -m isort .

# Docker commands
dc-up:
	docker-compose up -d

dc-down:
	docker-compose down

dc-build:
	docker-compose build

dc-logs:
	docker-compose logs -f

dc-shell:
	docker-compose exec web bash

dc-test:
	docker-compose exec web python manage.py test

dc-test-setup:
	./scripts/test-docker.sh

dc-prod-up:
	docker-compose -f docker-compose.prod.yml up -d

dc-prod-down:
	docker-compose -f docker-compose.prod.yml down

# Seed events for demo user
seed:
	python manage.py seed_events --email demo@example.com
