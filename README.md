# PySpark Project Template

This repository defines code quality standards, development workflow, and initial set-up guidline.
The guidelines ensure consistent, maintainable, and stable code while enforcing review and deployment controls.

## Setup development environment
TBD

## Code Style and Quality

**Python Code Style:**
- [Black](https://github.com/psf/black) - Code formatter, [pyproject.toml](/pyproject.toml) - configuration file
- [Flake8](https://github.com/PyCQA/flake8) - Code linter, [.flake8](/.flake8) configuration file

**SQL Code Style:**
- [SQLFluff](https://github.com/sqlfluff/sqlfluff) - SQL linter and formatter, [.sqlfluff](/.sqlfluff) - configuration file

Code quality checks are also enforced through GitHub Actions on pull requests.

### Set-up Quality Tools

Install initial libraries for code quality tools:

```bash
# Create and activate virtual environment
python -m venv .venv
source .venv/bin/activate  # For Unix/MacOS
# OR .venv\Scripts\activate  # For Windows

# Install dependencies
pip install -r code_quality.txt

# Activate pre-commit hooks (required for automatic checks)
pre-commit install
```

#### Using Pre-commit

Pre-commit hooks will automatically run on staged files when you commit. If any checks fail, the commit will be aborted and issues will be displayed for fixing.

Run Pre-commit on staged files to check and fix issues before committing:

```bash
# Stage your changes
git add python_file.py sql_file.sql
# or all files via git add -A

# Run pre-commit on staged files
pre-commit run
```
