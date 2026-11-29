# Security Policy

## Reporting a vulnerability

Report vulnerabilities privately through GitHub's
[private vulnerability reporting](https://docs.github.com/en/code-security/security-advisories/guidance-on-reporting-and-writing-information-about-vulnerabilities/privately-reporting-a-security-vulnerability):
open the repository's **Security** tab and choose **Report a vulnerability**.

Do not open a public issue, discussion, or comment for a suspected vulnerability.

Include the affected file or component, steps to reproduce, and the impact you expect. Reports are
handled on a best-effort basis by a single maintainer; there is no bug bounty.

## Scope

- Code, configuration, and workflows in this repository.
- Insecure defaults that adopters would copy, such as bundle permissions, cluster policy settings, or
  CI token scopes.

Vulnerabilities in dependencies (PySpark, Delta Lake, Databricks CLI, `databricks-bundles`) belong to
their upstream projects. Report them there; an issue here is welcome only when this template pins a
vulnerable version.

## Supported versions

Only the latest commit on `main` is supported.
