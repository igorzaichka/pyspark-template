# examples

Nonsecret pipeline specifications; no sample business data.

- `customer_pipeline.json`: customer example. CSV source in a Unity Catalog Volume with an explicit
  schema and watermark column; raw, bronze, silver, gold, and checkpoint tables (three-part names);
  business keys, ordering columns, and bronze/gold modes.

The schema is the `PipelineConfig` / `SourceConfig` model in
[src/pipelines/models.py](../src/pipelines/models.py). Setup and local alternatives are in the
[medallion guide](../docs/medallion-guide.md#set-up-and-run).

```bash
poetry run python -m src.main --config examples/customer_pipeline.json
```

On Databricks, the `medallion_example` job passes this file to the notebook `config_path` widget.
With `manage_unity_catalog=true`, the bundle derives schemas and volumes from `examples/*.json`.
Keep credentials out of these files.
