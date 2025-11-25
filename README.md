# PySpark Project Template

Professional PySpark template with a modern Python toolchain, comprehensive quality checks, and clear local development workflow aligned with Apache Spark and Databricks best practices.

## Features

- **Local PySpark Development**: Full support for local Spark sessions without Databricks
- **Code Quality**: Black, Flake8, isort, mypy, SQLFluff with pre-commit hooks
- **Type Safety**: Strict mypy configuration for all Python code
- **Testing**: Pytest with Spark fixture for unit testing
- **CI/CD**: GitHub Actions for automated quality checks and tests
- **Documentation**: Apache Spark & Databricks best practices included

## Prerequisites

- **Java 21+**: Required for PySpark/Py4J gateway
- **Python 3.11+**: Minimum required version
- **Git**: For version control

## Local Development Setup

1. **Install Java**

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

2. **Install Python 3.11+**

   Download and install Python 3.11 or newer from the [official website](https://www.python.org/downloads/).
   Verify the installation:
   ```bash
   python --version
   ```

3. **Clone the repository**
   ```bash
   git clone <repo_url>
   cd pyspark-template
   ```

4. **Install Poetry (if not installed)**
   ```bash
   pip install poetry
   ```

5. **Install dependencies**
   ```bash
   poetry install --with dev
   # poetry install --with local-databricks if required
   ```

6. **Activate virtual environment**
   ```bash
   poetry shell
   ```

---

## Project Structure

```
src/                    # Core application code
  main.py              # Application entry point
  __init__.py          # Package initialization

tests/                 # Test suite
  conftest.py          # Pytest configuration and fixtures
  test_*.py            # Test modules

docs/                  # Reference documentation
  apache-spark-best-practices.md
  databricks-best-practices.md
  pyspark-style-guide.md

databricks/            # Databricks job definitions
  jobs/                # Production jobs
  dev_local_jobs/      # Development jobs

.github/workflows/     # GitHub Actions CI/CD
```

---

## Code Quality and Style

### Python Code Tools

| Tool | Purpose | Config |
|------|---------|--------|
| [Black](https://github.com/psf/black) | Automatic code formatting | [pyproject.toml](/pyproject.toml) |
| [Flake8](https://github.com/PyCQA/flake8) | Style and lint checking | [.flake8](/.flake8) |
| [isort](https://github.com/PyCQA/isort) | Import sorting | [pyproject.toml](/pyproject.toml) |
| [mypy](https://github.com/python/mypy) | Static type checking | [mypy.ini](/mypy.ini) |

### SQL Code Tools

| Tool | Purpose | Config |
|------|---------|--------|
| [SQLFluff](https://github.com/sqlfluff/sqlfluff) | SQL linter/formatter | [.sqlfluff](/.sqlfluff) |

### Pre-commit Hooks

Pre-commit hooks automatically lint, format, and check code before each commit. This ensures code quality standards are maintained.

**Set Up Pre-commit Hooks:**

```bash
pre-commit install
poetry run pre-commit run --all-files  # Run all hooks on all files
```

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

## Development Workflow

### Before Committing

1. **Run quality checks:**
   ```bash
   poetry run pre-commit run --all-files
   ```

2. **Run tests:**
   ```bash
   poetry run pytest -v
   ```

3. **Fix any issues** and re-run checks

### Creating a Pull Request

1. Ensure all checks pass locally
2. Push to feature branch
3. Create PR with description and linked issue
4. GitHub Actions will automatically validate code quality and run tests
5. Address any PR feedback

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
poetry run black src tests
poetry run isort src tests
poetry run pre-commit run --all-files
```

---

## Additional Resources

- [Apache Spark Documentation](https://spark.apache.org/docs/latest/)
- [PySpark API Documentation](https://spark.apache.org/docs/latest/api/python/)
- [Databricks Best Practices](https://docs.databricks.com/)
- [See docs/ folder for project-specific guides](./docs/)

---
