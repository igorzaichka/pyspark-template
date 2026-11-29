# Contributing

**Pull requests are not accepted.** This repository is maintained by one person and is read-only for
outside contributors.

- **Found a bug or have an idea?** [Open an issue](https://github.com/igorzaichka/pyspark-template/issues/new/choose) with steps to reproduce or a short
  proposal.
- **Want to change it?** Fork the repository, or use it as a template, and adapt it freely under the
  [MIT License](LICENSE).
- **Security problem?** Do not open an issue; follow [SECURITY.md](SECURITY.md).

The rest of this document describes the development setup and quality gates, for the maintainer and for
anyone working in a fork. Teams adopting this template should replace this policy with their own
branching strategy, review process, and deployment workflow.

---

## Prerequisites

| Tool | Version | Purpose |
|------|---------|---------|
| Python | 3.11–3.13 | Runtime |
| Poetry | 2.5.1 | Dependency management |
| Java | 21 (Temurin) | PySpark local mode |
| pre-commit | installed by the `dev` group | Local quality gates |

---

## Setup

```bash
# 1. Clone and enter the repo
git clone https://github.com/igorzaichka/pyspark-template.git
cd pyspark-template

# 2. Create the virtual environment inside the project (Python 3.11–3.13)
poetry config virtualenvs.in-project true
poetry install --with dev,local-spark,databricks-bundle

# 3. Copy environment config and fill in local values
cp .env.example .env

# 4. Install pre-commit hooks (runs on every commit)
poetry run pre-commit install
```

---

## Local Quality Gates

Use `make` to run the core checks locally:

```bash
make format     # Ruff auto-fix + format
make lint       # Ruff lint + mypy type-check
make test       # pytest with coverage
make security   # bandit + pip-audit
make all        # format → lint → test
```

`make all` covers only format, lint, and test. CI additionally runs a Ruff format check, SQLFluff, Markdown lint, Bandit, the dependency audit, and a wheel build, so also run `make security` before pushing. The pre-commit hooks enforce `format` and `lint` automatically on every `git commit`.

---

## Development Workflow

1. **Commit** small, focused changes with a type prefix (`feat:`, `fix:`, `chore:`). Each commit should pass `make lint`.
2. **Test** new behaviour. Every added function should have a corresponding test in `tests/`.
3. **CI** runs on every push to `main` (and on pull requests in forks that enable them): Ruff lint and format check, mypy, SQLFluff, Markdown lint, Bandit, the dependency audit, pytest, and a wheel build.
4. The default branch blocks deletion and force-pushes; tags are immutable.

---

## Code Conventions

Follow the rules in [`AGENTS.md`](AGENTS.md). Key points:

- **Imports**: absolute only; sorted by Ruff (`I` rules).
- **Style**: Ruff enforces PEP 8 + extra rules (`E`, `W`, `F`, `B`, `I`, `C90`, `D`, `SIM`). Run `make format` before committing.
- **Types**: all public functions require type annotations. mypy (as configured in `pyproject.toml`) must pass on `src`, `tests`, `scripts`, `databricks/resources`, and `databricks/jobs`.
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

Open a GitHub issue.
