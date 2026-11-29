.PHONY: format lint typecheck test test-docker security audit all help

help:  ## Show this help message
	@grep -E '^[a-zA-Z_-]+:.*##' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*##"}; {printf "  \033[36m%-12s\033[0m %s\n", $$1, $$2}'

format:  ## Format code with ruff (lint auto-fix + formatter)
	poetry run ruff check src tests scripts --fix
	poetry run ruff format src tests scripts

lint:  ## Lint with ruff and type-check with mypy
	poetry run ruff check src tests scripts
	poetry run mypy src tests scripts databricks/resources databricks/jobs

typecheck:  ## Run mypy type checks only
	poetry run mypy src tests scripts databricks/resources databricks/jobs

test:  ## Run test suite with coverage
	poetry run pytest

test-docker:  ## Build and run the test suite in a Linux Docker container
	docker build --pull --file Dockerfile.test --tag pyspark-template-tests .
	docker run --rm pyspark-template-tests

audit:  ## Audit all locked dependencies, including optional and platform-specific groups
	poetry run python scripts/audit_dependencies.py

security: audit  ## Run the full lockfile audit and Bandit security scan
	poetry run bandit -r src -c pyproject.toml

all: format lint test  ## Run format → lint → tests (default CI gate)
