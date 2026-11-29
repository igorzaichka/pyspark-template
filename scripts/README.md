# scripts

Developer utilities, run from the repository root.

- `audit_dependencies.py`: runs pip-audit on every package version in `poetry.lock`, including optional
  groups and platform-specific variants, without installing them. Exits nonzero on findings or scanner
  errors. Formats: `columns` (default), `json`, `cyclonedx-json`, `markdown`.

```bash
make audit
poetry run python scripts/audit_dependencies.py --format json --output logs/dependency-audit.json
poetry run python scripts/audit_dependencies.py --format cyclonedx-json --output logs/python-sbom.json
```

Additional versions of one package produce separate `*.variants-N` reports. See
[docs/dependencies.md](../docs/dependencies.md#repeatable-security-and-license-checks).
