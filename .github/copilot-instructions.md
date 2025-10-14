# GitHub Copilot Instructions for PySpark

## Core Rules
- Python 3.11+, PEP8, type hints, logging.
- Modular, testable, no globals.
- Use DataFrame API. Avoid RDDs, collect().
- SparkSession only in entry points.
- Prefer transformations. Avoid unnecessary actions.
- Column ops > UDFs.
- Optimize joins, partitions, caching intentionally.
- Code in `src/`, tests in `tests/` (pytest).
- Load `.env` with python-dotenv.
- Docstrings: Sphinx-style with :param and :return.
- Mock Spark for unit tests, small deterministic data.
- Use logging not print. Fail fast on fatal errors.
- snake_case funcs/vars, PascalCase classes.
- Minimal imports, lines ≤120 chars.
- Commits: atomic, descriptive, conventional (`feat:`, `fix:`, `test:`).
- PRs: minimal, reviewed, issue/feature linked.
