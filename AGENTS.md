# Repository Guidelines

## Project Structure & Module Organization

Keep application logic in `src/`: `config/` handles Pydantic settings, `spark/` creates sessions, and `readers/`, `transformations/`, and `writers/` implement pipeline stages. `src/main.py` is the entry point. Tests live in `tests/`; SQL lives in `sql/`. `databricks/` contains Asset Bundle configuration, jobs, and notebooks; notebooks should only call code from `src/`. Reference guides, architecture decisions, and images belong in `docs/`, `docs/adr/`, and `docs/images/`.

## Build, Test, and Development Commands

Use Python 3.11–3.13 and Java 21. Run commands from the repository root.

- `poetry install --with dev`: install application and development dependencies.
- `poetry run python -m src.main`: start the local application entry point.
- `poetry build`: build distribution artifacts.
- `make format`: apply Ruff fixes and formatting.
- `make lint`: run Ruff and mypy on `src/` and `tests/`.
- `make test`: run pytest with coverage; equivalent to `poetry run pytest`.
- `make security`: run Bandit and the advisory dependency audit.
- `make all`: run formatting, linting, and tests.
- `poetry run pre-commit run --all-files`: run repository hooks, including SQLFluff and Markdown checks.

## Coding Style & Naming Conventions

Use four-space indentation, 120-character lines, absolute imports, and Ruff formatting/import sorting. Name modules, functions, and variables `snake_case`; classes use `PascalCase`. Annotate functions and use NumPy-style public docstrings. Follow `.github/copilot-instructions.md` for detailed engineering rules. Prefer built-in DataFrame/Column expressions, enforce explicit read schemas, and avoid RDDs and `collect()`. SQLFluff uses the Databricks dialect, uppercase keywords, and lowercase identifiers.

## Testing Guidelines

Use pytest and pytest-cov; maintain at least 85% coverage with branch measurement enabled. Name files `tests/test_*.py` and functions `test_<behavior>`. Reuse the session-scoped `spark` fixture in `tests/conftest.py`. Add behavior tests for new functions and regression tests for bugs. Run focused tests with `poetry run pytest tests/test_transformations.py`, then the full suite before submitting.

## Commit & Pull Request Guidelines

Recent commits use `feat: <description>`; follow this concise, type-prefixed pattern. Branch from `main` using `feat/`, `fix/`, or `chore/`. Keep commits focused. Follow the root `pull_request_template.md`: describe changes, link the task (`Closes #123`), update tests, and mention reviewers. Require passing quality checks and review before squash-merging.

## Security & Configuration

Use Pydantic settings and local `.env` files for nonsecret configuration. Never overwrite `.env` without confirmation. Store secrets in Azure Key Vault; never commit credentials or place secrets in code or `.env`.
