#!/usr/bin/env bash
# setup_template.sh — Replace all placeholder values after cloning the template.
#
# Usage:
#   bash scripts/setup_template.sh
#
# The script performs in-place replacements across configuration files.
# Run it once immediately after cloning, before your first commit.

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

echo ""
echo "╔══════════════════════════════════════════════╗"
echo "║      PySpark Template — Initial Setup        ║"
echo "╚══════════════════════════════════════════════╝"
echo ""
echo "This script replaces placeholder values in config files."
echo "Press ENTER to accept the default shown in [brackets]."
echo ""

# ── Helper ────────────────────────────────────────────────────────────────────
ask() {
    local prompt="$1"
    local default="$2"
    local var_name="$3"
    read -r -p "$prompt [$default]: " value
    eval "$var_name=\"${value:-$default}\""
}

replace_in_file() {
    local file="$1"
    local old="$2"
    local new="$3"
    if [[ -f "$file" ]]; then
        sed -i "s|${old}|${new}|g" "$file"
    fi
}

# ── Gather inputs ─────────────────────────────────────────────────────────────
echo "── Project ──────────────────────────────────────────────────────────────"
ask "Bundle name (e.g. my-etl-project)" "my-etl-project" BUNDLE_NAME
ask "Author name"                        "Your Name"       AUTHOR_NAME
ask "Author email"                       "you@example.com" AUTHOR_EMAIL

echo ""
echo "── Databricks (dev workspace) ───────────────────────────────────────────"
ask "Dev workspace ID (e.g. adb-123456.7)" "your-dev-workspace-id" DEV_WORKSPACE_ID
ask "Dev service principal name (Object ID)" "00000000-0000-0000-0000-000000000000" DEV_SP_ID

echo ""
echo "── Databricks (CI/CD deployment) ────────────────────────────────────────"
ask "Key Vault name (pattern per env/region)" "kv-<region>-<env>" KEYVAULT_NAME
ask "Databricks workspace name (pattern)"      "dbw-<region>-<env>" DBW_NAME
ask "Resource group name (pattern)"            "rg-<region>-<env>" RG_NAME
ask "Engineering group name"                   "grp-data-engineering" ENG_GROUP

echo ""
echo "── Notifications ────────────────────────────────────────────────────────"
ask "Failure notification email" "data-engineering@example.com" NOTIFY_EMAIL

echo ""
echo "Applying replacements …"

# ── pyproject.toml ────────────────────────────────────────────────────────────
replace_in_file "pyproject.toml" \
    "Your Name <you@example.com>" \
    "${AUTHOR_NAME} <${AUTHOR_EMAIL}>"

# ── databricks/databricks.yml ─────────────────────────────────────────────────
replace_in_file "databricks/databricks.yml" \
    "<YOUR_BUNDLE_NAME>" "$BUNDLE_NAME"
replace_in_file "databricks/databricks.yml" \
    "<YOUR_DEV_SERVICE_PRINCIPAL_ID>" "$DEV_SP_ID"
replace_in_file "databricks/databricks.yml" \
    "your-dev-workspace-id" "$DEV_WORKSPACE_ID"
replace_in_file "databricks/databricks.yml" \
    "DATABRICKS_ENV_GROUP_PLACEHOLDER" "$ENG_GROUP"

# ── CI/CD deploy workflow ─────────────────────────────────────────────────────
WORKFLOW=".github/workflows/databricks-bundle-deploy.automation.man.yml"
replace_in_file "$WORKFLOW" \
    "<NAME OF YOUR KEYVAULT PER ENV REGION>" "$KEYVAULT_NAME"
replace_in_file "$WORKFLOW" \
    "<NAME OF YOUR DATABRICKS WORKSPACE PER ENV REGION>" "$DBW_NAME"
replace_in_file "$WORKFLOW" \
    "<NAME OF YOUR RESOURCE GROUP PER ENV REGION>" "$RG_NAME"
replace_in_file "$WORKFLOW" \
    "<YOUR DATABRICKS ENGINEERING GROUP PER ENV REGION>" "$ENG_GROUP"

# ── Job example ───────────────────────────────────────────────────────────────
replace_in_file "databricks/jobs/EXAMPLE.py" \
    "test@mail.com" "$NOTIFY_EMAIL"

echo ""
echo "✓ Done. Review the changes with: git diff"
echo ""
echo "Next steps:"
echo "  1. cp .env.example .env  # fill in local dev values"
echo "  2. poetry install --with dev"
echo "  3. pre-commit install"
echo "  4. make all"
echo ""
