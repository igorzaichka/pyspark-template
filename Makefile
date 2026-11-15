.PHONY: format lint typecheck test test-docker security all help

help:  ## Show this help message
	@grep -E '^[a-zA-Z_-]+:.*##' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*##"}; {printf "  \033[36m%-12s\033[0m %s\n", $$1, $$2}'

format:  ## Format code with ruff (lint auto-fix + formatter)
	poetry run ruff check src tests --fix
	poetry run ruff format src tests

lint:  ## Lint with ruff and type-check with mypy
	poetry run ruff check src tests
	poetry run mypy src tests

typecheck:  ## Run mypy type checks only
	poetry run mypy src tests

test:  ## Run test suite with coverage
	poetry run pytest

test-docker:  ## Build and run the test suite in a Linux Docker container
	docker build --file Dockerfile.test --tag pyspark-template-tests .
	docker run --rm pyspark-template-tests

security:  ## Run bandit security scan and pip-audit vulnerability check
	poetry run bandit -r src -c pyproject.toml
	poetry run pip-audit

all: format lint test  ## Run format → lint → tests (default CI gate)
