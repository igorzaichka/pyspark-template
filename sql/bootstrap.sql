-- Run deliberately as a metastore/catalog administrator before the example job.
-- Adapt catalog names and managed locations to your environment.
CREATE CATALOG IF NOT EXISTS raw;
CREATE CATALOG IF NOT EXISTS bronze;
CREATE CATALOG IF NOT EXISTS silver;
CREATE CATALOG IF NOT EXISTS gold;

CREATE SCHEMA IF NOT EXISTS raw.landing;
CREATE SCHEMA IF NOT EXISTS raw.crm;
CREATE SCHEMA IF NOT EXISTS raw.pipeline_control;
CREATE SCHEMA IF NOT EXISTS bronze.crm;
CREATE SCHEMA IF NOT EXISTS silver.company;
CREATE SCHEMA IF NOT EXISTS gold.customer_product;

CREATE VOLUME IF NOT EXISTS raw.landing.customer_files;

CREATE TABLE IF NOT EXISTS raw.pipeline_control.checkpoints (
    pipeline_id STRING NOT NULL,
    stage STRING NOT NULL,
    watermark TIMESTAMP NOT NULL,
    run_id STRING NOT NULL
)
USING DELTA;

-- Raw tables bootstrap with appendOnly=true, column mapping, and liquid
-- clustering on _ingested_at; bronze/silver/gold bootstrap on write.
-- Grant USE CATALOG, USE SCHEMA, SELECT, MODIFY, CREATE TABLE, READ VOLUME,
-- and WRITE VOLUME only where each team's identity needs them.
