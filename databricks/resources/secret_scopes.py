"""Azure Key Vault-backed secret scope; Python because it exists only when a vault is configured."""

from databricks.bundles.core import Bundle, Resources
from databricks.bundles.secret_scopes import AzureKeyVaultSecretScopeMetadata, ScopeBackendType, SecretScope

from resources._common import RELEASE_TARGET, text

SCOPE_KEY = "medallion_key_vault"


def scope_name(bundle: Bundle) -> str:
    """Scope names are workspace-global and not prefixed by presets, so add the deployment label."""
    if bundle.target == RELEASE_TARGET:
        return "medallion"
    return f"medallion-{text(bundle, 'deployment_name') or bundle.target}"


def load(bundle: Bundle) -> Resources:
    """Return a read-only Key Vault-backed scope when both Key Vault variables are set."""
    resources = Resources()
    resource_id = text(bundle, "key_vault_resource_id")
    dns_name = text(bundle, "key_vault_dns_name")
    if not resource_id and not dns_name:
        return resources
    if not (resource_id and dns_name):
        resources.add_diagnostic_error(
            "Set both key_vault_resource_id and key_vault_dns_name, or neither.",
            path=("resources", "secret_scopes", SCOPE_KEY),
        )
        return resources
    # Bundle-level permissions grant MANAGE/READ to the run-as principal and engineering group.
    resources.add_secret_scope(
        SCOPE_KEY,
        SecretScope(
            name=scope_name(bundle),
            backend_type=ScopeBackendType.AZURE_KEYVAULT,
            keyvault_metadata=AzureKeyVaultSecretScopeMetadata(resource_id=resource_id, dns_name=dns_name),
        ),
    )
    return resources
