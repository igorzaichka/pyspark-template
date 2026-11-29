# tools

Repository maintenance scripts. They change GitHub settings, not code.

- `harden_github.sh [owner/repo]`: idempotent lockdown for a solo-maintained public repository.
  Turns off pull requests, wiki, projects, and discussions, and keeps issues on. Restricts Actions
  to GitHub-owned actions plus `databricks/setup-cli`, all pinned by SHA, with a read-only token.
  Turns on Dependabot alerts. On a public repository it also turns on secret scanning with push
  protection, private vulnerability reporting, fork-workflow approval, and rulesets: the default
  branch blocks deletion and force-push; tags block deletion, update, and force-push.

```bash
bash tools/harden_github.sh                      # repository of the current directory
bash tools/harden_github.sh owner/repo           # explicit repository
```

Requires an authenticated [GitHub CLI](https://cli.github.com/) with admin rights on the repository.
Re-run after changing visibility. Forks and adopters can delete this folder.
