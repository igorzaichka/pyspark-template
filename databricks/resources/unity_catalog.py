"""Unity Catalog schemas and volumes derived from pipeline configurations.

Python because the object list is computed from ``examples/*.json``: adding a pipeline config
adds its schemas, landing volume and grants without editing bundle YAML. Opt-in through
``var.manage_unity_catalog``; catalogs stay with ``sql/bootstrap.sql`` (metastore-admin scope).
"""

from databricks.bundles.core import Bundle, Resources, VariableOr
from databricks.bundles.schemas import Lifecycle, Privilege, PrivilegeAssignment, Schema
from databricks.bundles.volumes import Lifecycle as VolumeLifecycle
from databricks.bundles.volumes import Privilege as VolumePrivilege
from databricks.bundles.volumes import PrivilegeAssignment as VolumeGrant
from databricks.bundles.volumes import Volume, VolumeType

from resources._common import (
    ENGINEERING_GROUP,
    RUN_AS,
    UNPREFIXED_TARGETS,
    PipelineObjects,
    flag,
    read_pipeline_objects,
    resource_key,
)

_PREFIX_WARNING = "Unity Catalog schemas are renamed by name_prefix presets and development mode"
_PREFIX_DETAIL = (
    "Pipeline configs use fixed three-part names, so prefixed schemas would not match them. "
    "Enable manage_unity_catalog only on unprefixed targets such as 'release'."
)


def _schema(catalog: str, name: str, *, writable: bool) -> Schema:
    runtime = [Privilege.USE_SCHEMA, Privilege.SELECT, Privilege.MODIFY, Privilege.CREATE_TABLE]
    if writable:
        runtime += [Privilege.READ_VOLUME, Privilege.WRITE_VOLUME]
    runtime_privileges: list[VariableOr[Privilege]] = list(runtime)
    return Schema(
        catalog_name=catalog,
        name=name,
        comment="Managed by the medallion_template bundle from pipeline configuration.",
        grants=[
            PrivilegeAssignment(principal=RUN_AS, privileges=runtime_privileges),
            PrivilegeAssignment(principal=ENGINEERING_GROUP, privileges=[Privilege.USE_SCHEMA, Privilege.SELECT]),
        ],
        # Data outlives deployments: `bundle destroy` must not drop populated schemas.
        lifecycle=Lifecycle(prevent_destroy=True),
    )


def build(objects: PipelineObjects) -> Resources:
    """Return one schema per referenced ``catalog.schema`` and one managed volume per landing volume."""
    resources = Resources()
    volume_schemas = {name.rsplit(".", 1)[0] for name in objects.volumes}
    for full_name in sorted(objects.schemas):
        catalog, name = full_name.split(".")
        resources.add_schema(resource_key(full_name), _schema(catalog, name, writable=full_name in volume_schemas))
    for full_name in sorted(objects.volumes):
        catalog, schema, name = full_name.split(".")
        schema_key = resource_key(f"{catalog}.{schema}")
        resources.add_volume(
            resource_key(full_name),
            Volume(
                catalog_name=catalog,
                # Reference the schema resource so the volume is created after it.
                schema_name=f"${{resources.schemas.{schema_key}.name}}",
                name=name,
                volume_type=VolumeType.MANAGED,
                comment="Landing files for medallion raw ingestion.",
                grants=[VolumeGrant(principal=ENGINEERING_GROUP, privileges=[VolumePrivilege.READ_VOLUME])],
                lifecycle=VolumeLifecycle(prevent_destroy=True),
            ),
        )
    return resources


def load(bundle: Bundle) -> Resources:
    """Return derived Unity Catalog resources when ``var.manage_unity_catalog`` is true."""
    if not flag(bundle, "manage_unity_catalog"):
        return Resources()
    resources = build(read_pipeline_objects())
    if bundle.target not in UNPREFIXED_TARGETS:
        resources.add_diagnostic_warning(_PREFIX_WARNING, detail=_PREFIX_DETAIL)
    return resources
