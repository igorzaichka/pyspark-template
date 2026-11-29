"""Python-defined bundle resources; static resources live in ``resources/*.yml``.

Referenced in ``databricks.yml``. Every resource here is shared infrastructure, so the
``dev_local`` target (personal deployments without workspace-admin rights) loads none.
See docs/adr/0003-bundle-resources-yaml-vs-python.md for the YAML vs Python rule.
"""

from databricks.bundles.core import Bundle, Resources

from resources import apps, cluster_policies, secret_scopes, unity_catalog
from resources._common import LOCAL_TARGET


def load_resources(bundle: Bundle) -> Resources:
    """Load Python-defined resources; called by Databricks CLI during deployment."""
    resources = Resources()
    if bundle.target == LOCAL_TARGET:
        return resources
    for module in (cluster_policies, unity_catalog, secret_scopes, apps):
        resources.add_resources(module.load(bundle))
    return resources
