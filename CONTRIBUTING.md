# Contributing

This document explains how to set up a development environment, run the quality gates locally, and submit changes. Teams adopting this template should update this file to match their own branching strategy, review process, and deployment workflow.

---

## Prerequisites

| Tool | Version | Purpose |
|------|---------|---------|
| Python | ≥ 3.11 | Runtime |
| pyenv | any | Python version management |
| Poetry | ≥ 1.8 | Dependency management |
| Java | 21 (Temurin) | PySpark local mode |
| pre-commit | ≥ 3.5 | Local quality gates |

---

## Setup

```bash
# 1. Clone and enter the repo
git clone https://github.com/<org>/<repo>.git
cd <repo>

# 2. Install the correct Python version
pyenv install $(cat .python-version)   # if a .python-version file exists
pyenv local $(cat .python-version)     # optional: pin in shell

# 3. Create the virtual environment inside the project
poetry config virtualenvs.in-project true
poetry install --with dev

# 4. Copy environment config and fill in local values
cp .env.example .env

# 5. Install pre-commit hooks (runs on every commit)
poetry run pre-commit install
```

---

## Local Quality Gates

Use `make` to run the same checks that run in CI:

```bash
make format     # Ruff auto-fix + format
make lint       # Ruff lint + mypy type-check
make test       # pytest with coverage
make security   # bandit + pip-audit
make all        # format → lint → test (mirrors CI)
```

All gates must pass before opening a PR. The pre-commit hooks enforce `format` and `lint` automatically on every `git commit`.

---

## Development Workflow

1. **Branch** off `main`. Use the naming convention: `feat/<short-description>`, `fix/<short-description>`, or `chore/<short-description>`.
2. **Commit** small, focused changes. Each commit should pass `make lint`.
3. **Test** new behaviour. Every added function should have a corresponding test in `tests/`.
4. **Open a PR** against `main`. Fill in the [PR template](.github/pull_request_template.md).
5. **CI** runs automatically: Ruff, mypy, SQLFluff, pip-audit, and pytest. All must be green before merging.
6. **Merge** via squash-and-merge to keep the main branch history clean.

---

## Code Conventions

Follow the rules in [`.github/copilot-instructions.md`](.github/copilot-instructions.md). Key points:

- **Imports**: absolute only; sorted by Ruff (`I` rules).
- **Style**: Ruff enforces PEP 8 + extra rules (`E`, `W`, `F`, `B`, `I`, `C90`, `D`, `SIM`). Run `make format` before committing.
- **Types**: all public functions require type annotations. `mypy --strict` must pass.
- **Docstrings**: numpy-style for all public functions and modules.
- **Spark**: use the DataFrame / Column API. No RDDs, no `collect()`, no UDFs unless unavoidable.
- **Configuration**: environment-specific values go in `.env` (local) or Databricks cluster env vars (production). Never hardcode secrets.
- **Line length**: 120 characters.

---

## Adding an Architecture Decision Record

Significant design choices should be documented in `docs/adr/`. See [docs/adr/README.md](docs/adr/README.md) for the format and existing decisions.

---

## Dependency Management

- Add runtime dependencies: `poetry add <package>`
- Add dev-only dependencies: `poetry add --group dev <package>`
- Check for vulnerabilities: `make security` (uses pip-audit)
- Check licences before adding any third-party package.

---

## Questions

Open a GitHub issue or start a discussion in the repository.
