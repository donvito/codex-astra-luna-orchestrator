---
name: astra-luna-setup
description: Set up the Astra/Sol/Luna Codex orchestrator in an existing target repository with project-local scope and conflict checks. Use when someone asks to install or prepare this orchestrator; do not use for ordinary coding tasks.
---

# Astra/Sol/Luna setup

Use the official repository as the source of the selected profile:
`https://github.com/donvito/codex-astra-luna-orchestrator`.

## Scope and safety

- The target must be an existing repository and must be different from the
  setup source repository.
- Keep the installation project-local. Never merge the profile into the
  user's global `~/.codex`, global agents, or global `AGENTS.md`.
- Inspect the target's `.codex/`, `.agents/`, `AGENTS.md`, hooks, symlinks, and
  working-tree status before running the installer.
- Show the selected profile and every existing path that could be changed.
  Preserve incompatible files and unrelated work; do not bypass the setup
  script's confirmation prompts.
- Do not copy credentials or provider configuration into the target.

## Procedure

1. Determine the target path and any profile the user requested. Use a local
   checkout of the official source, or clone it into a temporary directory.
   Inspect and pin the source revision before running anything from it.
2. Read that revision's README profile table and `profiles/` configurations.
   Support all listed profiles, including `GPT6-SolMax-LunaMax` and
   `GPT6-SolMedium-LunaMax`; do not restrict selection to `pro` and `plus`.
   Honor an explicit profile choice. Otherwise clarify the user's plan and
   model access as needed, and suggest a two-subagent profile for a first pilot
   when appropriate. Do not silently choose a high-cost profile.
3. Start with a read-only preview of the selected profile, its models and
   concurrency, and the target paths it would add, replace, or append to.
   The installers are interactive and have no dry-run flag; do this comparison
   without running them. Include existing and ignored setup files in the
   inspection. Show any proposed `AGENTS.md` append and preserve unrelated
   configuration; skip a component if replacing it would discard settings the
   user has not authorized changing.
4. Run `setup.sh` on macOS/Linux or `setup.ps1` on Windows from the inspected
   source checkout, supplying the target repository and selected profile.
   Let the installer handle its existing-file checks and confirmation prompts.
5. Validate the resulting TOML, role model IDs and paths against the selected
   source profile, skill frontmatter, and `git diff --check`. Inspect newly
   added and ignored files as well as the tracked diff. Report skipped
   components. State that the target must be trusted in Codex and a new Codex
   task started there is still required to prove runtime loading.
6. Keep the generated setup files in the target repository and suggest a small
   commit. Push only when the user explicitly asks.

## Contribution mode

If the user asks for an upstream contribution, inspect the repository's current
README, tests, and contribution rules first. Prefer a small skill/documentation
addition that wraps the existing installer. Test the skill metadata and any
changed scripts, create a local branch, and report a paste-ready PR title and
body. Do not push or open a pull request without explicit authorization.
