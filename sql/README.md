# sql

Spark SQL files, linted by SQLFluff (Databricks dialect; config in `pyproject.toml`). The pipeline
runner never executes these files implicitly.

- `bootstrap.sql`: creates the example catalogs, schemas, and Volume. Adapt names and managed
  locations, then run it deliberately as a metastore/catalog administrator before the first job run.
  Alternative on `release`: `manage_unity_catalog=true` lets the bundle own the schemas and volumes
  (see [databricks/README.md](../databricks/README.md#resources)).
- `example.sql`: query showing the project SQL style.

```bash
poetry run sqlfluff lint sql
poetry run sqlfluff fix sql
```
