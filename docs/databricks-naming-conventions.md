# Databricks Naming Conventions

Naming rules limitations from Databricks - <https://docs.databricks.com/en/sql/language-manual/sql-ref-names.html>

Workspace objects:

- **Notebooks**: `nb_[functional_identifier]_[description]`
- **Libraries**: `lib_[functional_identifier]_[library_name]`
- **Widgets**: `wdg_[functional_identifier]_[widget_name]`
- **Jobs**: `job_[functional_identifier]_[job_name]`

Unity catalog/Metastore objects:

- **Metastore**: `[region]_[metastore_name]`
- **Catalogs**: `[functional_identifier]_[catalog_name]`
- **Schemas**: `[functional_prefix]_[schema_name]`
- **Tables**: `[functional_prefix]_[table_name]`
- **Views**: `[functional_prefix]_[view_name]`
- **Clusters**: `cl_[size]_[functional_identifier]`
- **Functions**: `fn_[functional_identifier]_[function_name]`
