"""Shared helpers for Python-defined bundle resources.

Deployment CI installs only ``databricks-bundles``, so this module uses the standard library
instead of importing ``src`` (which needs Pydantic).
"""

import json
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from databricks.bundles.core import Bundle

LOCAL_TARGET = "dev_local"
RELEASE_TARGET = "release"
UNPREFIXED_TARGETS = frozenset({RELEASE_TARGET})
REPO_ROOT = Path(__file__).resolve().parents[2]
PIPELINE_CONFIG_DIR = REPO_ROOT / "examples"

RUN_AS = "${var.run_as_service_principal}"
ENGINEERING_GROUP = "${var.engineering_group}"

_TABLE_FIELDS = ("raw_table", "bronze_table", "silver_table", "gold_table", "checkpoint_table")
_DEFAULT_CHECKPOINT_TABLE = "raw.pipeline_control.checkpoints"


def flag(bundle: Bundle, name: str) -> bool:
    """Read a boolean bundle variable that may arrive as a string from ``BUNDLE_VAR_*``."""
    value = bundle.variables.get(name, False)
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"true", "1", "yes"}


def text(bundle: Bundle, name: str) -> str:
    """Read a string bundle variable; missing or null values become an empty string."""
    value = bundle.variables.get(name)
    return "" if value is None else str(value).strip()


@dataclass(frozen=True)
class PipelineObjects:
    """Unity Catalog objects referenced by pipeline configurations (three-part names)."""

    tables: frozenset[str]
    checkpoint_tables: frozenset[str]
    volumes: frozenset[str]

    @property
    def schemas(self) -> frozenset[str]:
        """Return ``catalog.schema`` names that own the referenced tables and volumes."""
        return frozenset(name.rsplit(".", 1)[0] for name in self.tables | self.volumes)


def _volume_from_path(path: str) -> str | None:
    """Return ``catalog.schema.volume`` for a ``/Volumes/...`` path, else ``None``."""
    parts = Path(path).as_posix().strip("/").split("/")
    if len(parts) >= 4 and parts[0] == "Volumes":
        return ".".join(parts[1:4])
    return None


def read_pipeline_objects(config_paths: Iterable[Path] | None = None) -> PipelineObjects:
    """Collect target tables, checkpoint tables and landing volumes from pipeline JSON configs.

    Source tables are excluded: they belong to the producing system, not to this bundle.
    """
    paths = sorted(PIPELINE_CONFIG_DIR.glob("*.json")) if config_paths is None else list(config_paths)
    tables: set[str] = set()
    checkpoints: set[str] = set()
    volumes: set[str] = set()
    for path in paths:
        config = json.loads(path.read_text(encoding="utf-8"))
        checkpoints.add(config.get("checkpoint_table") or _DEFAULT_CHECKPOINT_TABLE)
        tables.update(config[field] for field in _TABLE_FIELDS if config.get(field))
        source_path = (config.get("source") or {}).get("path")
        if source_path and (volume := _volume_from_path(source_path)):
            volumes.add(volume)
    tables.update(checkpoints)
    for name in tables | volumes:
        if len(name.split(".")) != 3:
            raise ValueError(f"Expected a three-part Unity Catalog name, got {name!r}")
    return PipelineObjects(frozenset(tables), frozenset(checkpoints), frozenset(volumes))


def resource_key(full_name: str) -> str:
    """Turn ``catalog.schema[.object]`` into a bundle resource key."""
    return full_name.replace(".", "_").replace("-", "_").lower()
