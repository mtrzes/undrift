# ADR-0007: A release has one version in four places, and only `plugins/undrift/` ships

- Status: Accepted
- Enforced by: test_repository `test_the_manifests_the_engine_and_the_changelog_name_one_version` (all four places);
  review for the tag, which no test or workflow job reads

## Context
Users install the plugin from this repository's two marketplaces, one for Claude Code and one for Codex, and the
installed copy holds only `plugins/undrift/`. A round's findings must not change between rounds unless the user
updates the plugin (R31), so a report has to say which engine wrote it. The engine has no server and no dependency.

## Decision
- One version stands in four places: `.claude-plugin/plugin.json` and `.codex-plugin/plugin.json` under
  `plugins/undrift/`, the `VERSION` constant in `undrift.py`, and the newest release heading of `CHANGELOG.md`.
  `check`, `selftest` and `where` print it as their first line (R29).
- Between releases, each user-visible change adds a line under `## Unreleased` in the changelog.
- Only `plugins/undrift/` ships: two manifests over one skill and one engine. Both marketplace files,
  `.claude-plugin/marketplace.json` and `.agents/plugins/marketplace.json` at the repository root, name that folder
  as the plugin's source.
- Tests, `examples/`, `evals/`, `dev/` and `docs/` stay at the repository root, so an install holds the manifests, the
  skill with its references, the engine, and the plugin's `README.md` and `HOW-IT-WORKS.md`, and nothing else.
- The plugin has no MCP server (D1) and no lock file: the entry script declares no dependencies.
- A user's register and round folders live in the user's project, never in this repository or in the plugin (R4,
  R10). The synthetic ones in `examples/` and `evals/` are the exception.

## Consequences
A version change lands in all four places in one commit, or the test fails. The release tag is `v` and the version,
checked by hand when it is pushed. A document that ships cannot link to a file outside the plugin by a relative path:
the plugin's documents link to each other, and reach `REQUIREMENTS.md` by its GitHub address on `main`, which is not
pinned to a release. An agent without plugin support reads `SKILL.md` and runs the engine from a checkout (R32).

## Reconsider if
A tag is pushed that does not name the version (add a workflow job that compares them), the documents on `main` drift
from a released plugin (pin the plugin's outside links to the release tag), or a second distribution channel such as
PyPI needs its own version (D16).
