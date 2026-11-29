"""Validated, nonsecret configuration for batch medallion pipelines."""

import json
from pathlib import Path
from typing import Any, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from pyspark.sql.types import StructType, TimestampType

from src.transformations.example import normalize_column_name
from src.writers.catalog_writer import qualified_table_name


class SourceConfig(BaseModel):
    """Describe a schema-bound Spark batch source and optional timestamp cursor."""

    model_config = ConfigDict(extra="forbid")

    format: str = Field(min_length=1)
    path: str | None = None
    table: str | None = None
    options: dict[str, str] = Field(default_factory=dict)
    schema_definition: dict[str, Any]
    watermark_column: str | None = None

    def spark_schema(self) -> StructType:
        """Return the explicit Spark schema supplied by the source owner."""
        try:
            return StructType.fromJson(self.schema_definition)
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError("schema_definition must be a Spark StructType JSON schema.") from exc

    @model_validator(mode="after")
    def validate_source(self) -> Self:
        """Reject ambiguous locations, reserved columns, and invalid cursors."""
        schema = self.spark_schema()
        names = schema.fieldNames()
        if not names or len(names) != len(set(names)) or any(name.startswith("_") for name in names):
            raise ValueError("Source schema must have unique fields without reserved '_' prefixes.")
        if self.table:
            qualified_table_name(self.table)
            if self.path or self.format != "delta":
                raise ValueError("Table sources require format='delta' and no path.")
        elif self.format == "jdbc":
            if self.path or not self.options.get("url"):
                raise ValueError("JDBC requires an options.url and no path.")
            if bool(self.options.get("dbtable")) == bool(self.options.get("query")):
                raise ValueError("JDBC requires exactly one of options.dbtable or options.query.")
        elif self.format in {"csv", "json", "parquet", "delta"} and not self.path:
            raise ValueError("File sources require a path.")
        if self.watermark_column and (
            self.watermark_column not in names or not isinstance(schema[self.watermark_column].dataType, TimestampType)
        ):
            raise ValueError("Source watermark_column must identify a timestamp field.")
        return self


class PipelineConfig(BaseModel):
    """Configure one single-writer pipeline; keys and ordering names are normalized."""

    model_config = ConfigDict(extra="forbid")

    pipeline_id: str = Field(pattern=r"^[a-z][a-z0-9_]*$")
    source: SourceConfig
    raw_table: str
    bronze_table: str
    checkpoint_table: str = "raw.pipeline_control.checkpoints"
    keys: list[str] = Field(min_length=1)
    sequence_by: list[str] = Field(default_factory=list)
    bronze_mode: Literal["merge", "overwrite"] = "merge"
    silver_table: str | None = None
    gold_table: str | None = None
    gold_source: Literal["bronze", "silver"] = "silver"

    @field_validator("raw_table", "bronze_table", "checkpoint_table", "silver_table", "gold_table")
    @classmethod
    def validate_table(cls, value: str | None) -> str | None:
        """Require a safe three-part Unity Catalog table name."""
        if value is not None:
            qualified_table_name(value)
        return value

    @model_validator(mode="after")
    def validate_pipeline(self) -> Self:
        """Keep layer outputs distinct and require consistent business ordering."""
        tables = [self.raw_table, self.bronze_table, self.checkpoint_table, self.silver_table, self.gold_table]
        active = [name for name in tables if name]
        if len(active) != len(set(active)):
            raise ValueError("Each layer and checkpoint must use a distinct table.")
        if self.source.table in active:
            raise ValueError("The source cannot also be a pipeline output or checkpoint table.")
        normalized = [normalize_column_name(name) for name in self.source.spark_schema().fieldNames()]
        if len(normalized) != len(set(normalized)) or any(name.startswith("_") for name in normalized):
            raise ValueError("Source fields collide or use reserved '_' prefixes after normalization.")
        for names in (self.keys, self.sequence_by):
            if len(names) != len(set(names)) or any(name not in normalized for name in names):
                raise ValueError("Keys and sequence_by must contain unique normalized source columns.")
        watermark = self.source.watermark_column
        if watermark and self.sequence_by[:1] != [normalize_column_name(watermark)]:
            raise ValueError("sequence_by must start with the normalized source watermark column.")
        if self.gold_table and self.gold_source == "silver" and not self.silver_table:
            raise ValueError("Gold sourced from silver requires silver_table.")
        return self


def load_pipeline_config(path: str | Path) -> PipelineConfig:
    """Load a nonsecret JSON pipeline specification without reading .env files."""
    return PipelineConfig.model_validate(json.loads(Path(path).read_text(encoding="utf-8")))
