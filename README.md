# PySpark Project Template

This repository provides a professional PySpark template with a modern Python toolchain, consistent quality rules, and clear local development workflow.

## Local Development Setup

1. **Install Java**

   PySpark requires Java to be installed. Install the default JDK:
   ```bash
   sudo apt-get update
   sudo apt-get install -y default-jdk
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
   poetry env activate
   ```
---

## Code Quality and Style

**Python Code Tools**
- [Black](https://github.com/psf/black): automatic code formatting. [pyproject.toml](/pyproject.toml) - configuration file
- [Flake8](https://github.com/PyCQA/flake8): style and lint checking. [.flake8](/.flake8) - configuration file
- [isort](https://github.com/PyCQA/isort): import sorting. [pyproject.toml](/pyproject.toml) - configuration file
- [mypy](https://github.com/python/mypy): type checking. [mypy.ini](/mypy.ini) - configuration file

**SQL Code Tools**
- [SQLFluff](https://github.com/sqlfluff/sqlfluff): SQL linter and formatter. [.sqlfluff](/.sqlfluff) - configuration file


**Pre-commit Hooks**
- Ensure linting, formatting, and secret detection before each commit.

### Set Up Quality Tools

```bash
poetry pre-commit install
poetry run pre-commit run --all-files
```

---
## Running tests

To run the test suite with coverage reports, use:

```bash
poetry run pytest --cov-config pyproject.toml --cov=src --cov-report=xml --cov-report=html --junitxml=junit/test-results.xml .
```

This will generate coverage reports in both XML and HTML formats and output test results in JUnit XML format.

## Commit Process

1. Run all checks:
   ```bash
   poetry run pre-commit run --all-files
   poetry run pytest
   ```
2. Create PR with description and issue link.

---
