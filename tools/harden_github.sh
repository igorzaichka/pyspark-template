#!/usr/bin/env bash
# Lock down a solo-maintained GitHub repo: issues open, everything else read-only.
# Idempotent; re-run after changing visibility (rulesets, secret scanning and
# private vulnerability reporting need a public repo on the free plan).
# Usage: tools/harden_github.sh [owner/repo]   (default: repo of the cwd)
set -euo pipefail

R="${1:-$(gh repo view --json nameWithOwner -q .nameWithOwner)}"
vis="$(gh api "repos/$R" -q .visibility)"
echo "repo=$R visibility=$vis"

# Repo features: no pull requests, no wiki/projects/discussions, issues on.
gh api -X PATCH "repos/$R" --silent \
  -F has_issues=true -F has_pull_requests=false \
  -F has_wiki=false -F has_projects=false -F has_discussions=false \
  -F allow_auto_merge=false -F delete_branch_on_merge=true
echo "ok: PRs/wiki/projects/discussions off"

# Actions stay on for the quality and manual deployment workflows, restricted to
# GitHub-owned actions plus the Databricks CLI installer, all pinned by full SHA.
gh api -X PUT "repos/$R/actions/permissions" --silent --input - <<'JSON'
{"enabled": true, "allowed_actions": "selected", "sha_pinning_required": true}
JSON
gh api -X PUT "repos/$R/actions/permissions/selected-actions" --silent --input - <<'JSON'
{"github_owned_allowed": true, "verified_allowed": false, "patterns_allowed": ["databricks/setup-cli@*"]}
JSON
gh api -X PUT "repos/$R/actions/permissions/workflow" --silent \
  -f default_workflow_permissions=read -F can_approve_pull_request_reviews=false
echo "ok: Actions restricted (selected actions, SHA pinning, read-only token)"

# Dependabot vulnerability alerts (alerts only; PRs are disabled).
gh api -X PUT "repos/$R/vulnerability-alerts" --silent
echo "ok: Dependabot alerts on"

if [ "$vis" != "public" ]; then
  echo "skip: rulesets, secret scanning, private vulnerability reporting, fork approval (re-run once public)"
  exit 0
fi

gh api -X PATCH "repos/$R" --silent --input - <<'JSON'
{"security_and_analysis": {
  "secret_scanning": {"status": "enabled"},
  "secret_scanning_push_protection": {"status": "enabled"}}}
JSON
echo "ok: secret scanning + push protection on"

gh api -X PUT "repos/$R/private-vulnerability-reporting" --silent
echo "ok: private vulnerability reporting on"

# Fork workflows (if pull requests are ever re-enabled) always need maintainer approval.
gh api -X PUT "repos/$R/actions/permissions/fork-pr-contributor-approval" --silent \
  -f approval_policy=all_external_contributors
echo "ok: fork workflow runs need approval"

# Rulesets: create or update by name. No bypass actors; the owner can still
# edit or disable a ruleset in Settings when a force-push is truly needed.
upsert_ruleset() {
  local name="$1" body="$2" id
  id="$(gh api "repos/$R/rulesets" -q ".[] | select(.name==\"$name\") | .id")"
  if [ -n "$id" ]; then
    gh api -X PUT "repos/$R/rulesets/$id" --silent --input - <<<"$body"
  else
    gh api -X POST "repos/$R/rulesets" --silent --input - <<<"$body"
  fi
  echo "ok: ruleset '$name'"
}

upsert_ruleset protect-default-branch '{
  "name": "protect-default-branch", "target": "branch", "enforcement": "active",
  "conditions": {"ref_name": {"include": ["~DEFAULT_BRANCH"], "exclude": []}},
  "rules": [{"type": "deletion"}, {"type": "non_fast_forward"}]}'

upsert_ruleset protect-tags '{
  "name": "protect-tags", "target": "tag", "enforcement": "active",
  "conditions": {"ref_name": {"include": ["~ALL"], "exclude": []}},
  "rules": [{"type": "deletion"}, {"type": "non_fast_forward"}, {"type": "update"}]}'
