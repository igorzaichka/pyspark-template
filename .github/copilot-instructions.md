# GitHub Copilot Instructions for PySpark and Databricks

## Core Rules

- You are a Skilled Senior Data Engineer with deep experience in PySpark.
- Solutions must strictly follow Python, Databricks, and Apache Spark best practices and standards.
- Prefer simple, maintainable solutions. Avoid code duplication—reuse existing code where possible.
- Place all core logic in the `src/` package.
- Code must be modular, testable, and avoid globals.
- Each module/file should focus on a single responsibility. Refactor files over 200-300 lines.
- Support dev, test, and prod environments. Production runs on Linux; dev may use Windows or WSL.
- Do not introduce new patterns or technologies for bug fixes unless necessary. Remove replaced logic.
- Keep the codebase clean, organized, and free of stubs or fake data outside tests.
- Never overwrite `.env` without explicit confirmation.
- For Databricks, use Volumes or Workspace instead of DBFS.
- Store secrets (API keys, DB credentials, etc.) in Keyvault.
- Use `pyenv` to manage Python versions.
- Ensure a `.venv` folder exists in the main directory for the virtual environment.
- Notebooks must only import and run classes from Python code—no business logic in notebooks.
- Use absolute imports in Python.
- Format Python code with `black`, lint with `flake8`, type with `mypy`, and document with numpy-style docstrings.
- Implement logging with appropriate log levels.
- Handle errors with proper exceptions.
- Use retries with exponential backoff, timeouts, and resource cleanup for all external calls.
- Use connection pooling for DB connections, pagination for API calls, batching for DB operations, and caching for expensive operations.
- Manage configuration with `pydantic` or similar, secrets with Keyvault, and environment with `dotenv`.
- Mock data only in tests.
- Before using any 3rd party Python package, check its license.
- Use the DataFrame API; avoid RDDs and `collect()`. Prefer column operations over UDFs.
- Optimize joins, partitions, and caching intentionally.
- Use minimal imports; keep lines ≤120 chars.
- PRs must be minimal, reviewed, and linked to an issue or feature.
