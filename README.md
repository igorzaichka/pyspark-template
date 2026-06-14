# PySpark Project Template

Professional PySpark template with a modern Python toolchain, comprehensive quality checks, and clear local development workflow aligned with Apache Spark and Databricks best practices.

## Features

- **Local PySpark Development**: Full support for local Spark sessions without Databricks
- **Code Quality**: Ruff (lint + format + import sorting), mypy, SQLFluff with pre-commit hooks
- **Type Safety**: Strict mypy configuration for all Python code
- **Testing**: Pytest with Spark fixture for unit testing
- **CI/CD**: GitHub Actions for automated quality checks and tests
- **Documentation**: Apache Spark & Databricks best practices included

## Prerequisites

- **Java 21+**: Required for PySpark/Py4J gateway
- **Python 3.11+**: Minimum required version
- **Git**: For version control

## Local Development Setup

### 1. Install Java

PySpark requires Java to be installed. Install OpenJDK:

```bash
# Linux (Ubuntu/Debian)
sudo apt-get update
sudo apt-get install -y openjdk-21-jdk

# macOS
brew install openjdk@21

# Verify installation
java -version
```

### 2. Install Python 3.11+

Download and install Python 3.11 or newer from the [official website](https://www.python.org/downloads/).
Verify the installation:

```bash
python --version
```

### 3. Clone the repository

```bash
git clone <repo_url>
cd pyspark-template
```

### 4. Install Poetry (if not installed)

```bash
pip install poetry
```

### 5. Install dependencies

```bash
poetry install --with dev
# poetry install --with local-databricks if required
```

### 6. Activate virtual environment

```bash
poetry shell
```

---

## Project Structure

```text
src/                    # Core application code
  main.py              # Application entry point
  __init__.py          # Package initialisation
  config/
    settings.py        # Pydantic Settings — env vars / .env loading
  spark/
    session.py         # SparkSession factory (local + Databricks)
  readers/
    csv_reader.py      # Typed CSV reader with schema enforcement
  transformations/
    example.py         # Example DataFrame transformation functions
  writers/             # Write helpers (Delta, Parquet, etc.)

tests/                 # Test suite
  conftest.py          # Pytest configuration and Spark fixture
  test_*.py            # Test modules

sql/                   # SparkSQL files linted by SQLFluff
docs/                  # Reference documentation
databricks/            # Databricks Asset Bundle (DAB) definitions
  databricks.yml       # Bundle configuration
  jobs/                # Production jobs (Python mutators)
  dev_local_jobs/      # Development-only jobs
  notebooks/           # Example notebooks (thin wrappers over src/)

.github/workflows/     # GitHub Actions CI/CD
scripts/               # Developer utility scripts
```

---

## Code Quality and Style

### Python Code Tools

| Tool | Purpose | Config |
|------|---------|--------|
| [Ruff](https://docs.astral.sh/ruff/) | Linting + formatting + import sorting (replaces black, flake8, isort) | [pyproject.toml](/pyproject.toml) |
| [mypy](https://github.com/python/mypy) | Static type checking | [pyproject.toml](/pyproject.toml) |
| [Bandit](https://github.com/PyCQA/bandit) | Security linting | [pyproject.toml](/pyproject.toml) |
| [pip-audit](https://github.com/pypa/pip-audit) | Dependency vulnerability scanning | — |

### SQL Code Tools

| Tool | Purpose | Config |
|------|---------|--------|
| [SQLFluff](https://github.com/sqlfluff/sqlfluff) | SQL linter/formatter | [pyproject.toml](/pyproject.toml) |

### Markdown Code Tools

| Tool | Purpose | Config |
|------|---------|--------|
| [PyMarkdown](https://github.com/jackdewinter/pymarkdown) | Markdown linter/formatter | [pyproject.toml](/pyproject.toml) |

### Pre-commit Hooks

Pre-commit hooks automatically lint, format, and check code before each commit.

**Set Up Pre-commit Hooks:**

```bash
pre-commit install
poetry run pre-commit run --all-files  # Run all hooks on all files
```

### Environment Variables

Copy `.env.example` to `.env` and fill in values for local development:

```bash
cp .env.example .env
```

See [src/config/settings.py](src/config/settings.py) for all configuration options.
Secrets (API keys, database credentials, service principal IDs) must **not** go in `.env`
— store them in Azure Key Vault and inject them via the CI/CD pipeline or Databricks cluster config.

---

## Running Tests

### Full Test Suite with Coverage

```bash
poetry run pytest
```

This will run all tests with coverage reports generated in:

- `htmlcov/index.html` - HTML coverage report
- `coverage.xml` - XML coverage report (for CI/CD)
- `junit/test-results.xml` - JUnit XML report (for CI/CD)

### Test Setup

The project includes a pytest fixture for local Spark session testing:

- **conftest.py**: Provides a session-scoped `spark` fixture configured for local Spark sessions
- **test_conf.py**: Validates Spark fixture functionality
- **test_csv_reader.py**: Example CSV reading test with schema and options

### Important Notes

- The `spark` fixture uses `SparkConf().setMaster("local[*]")` to ensure local execution
- Databricks environment variables are removed before session creation
- Each test receives a fresh Spark context via dependency injection

---

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for the full development workflow, branching strategy, code conventions, and PR process.

---

## Troubleshooting

### "PySpark requires Java to be installed"

Install Java 21:

```bash
sudo apt-get install -y openjdk-21-jdk
```

### mypy type errors

Ensure all functions have return type annotations:

```python
def my_function(arg: str) -> None:
    """Do something."""
    pass
```

### Pre-commit hook failures

Run auto-fix hooks:

```bash
make format
poetry run pre-commit run --all-files
```

---

## Additional Resources

- [Apache Spark Documentation](https://spark.apache.org/docs/latest/)
- [PySpark API Documentation](https://spark.apache.org/docs/latest/api/python/)
- [Databricks Best Practices](https://docs.databricks.com/)
- [See docs/ folder for project-specific guides](./docs/)

---
