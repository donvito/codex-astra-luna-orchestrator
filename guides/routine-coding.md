# Routine coding

For predictable edits, try **Economy** (7) with a two-agent cap. The root
can handle localized fixes directly. Ask for one worker if a small task has
an independent implementation step, and involve a tester where a separate
reproduction would improve confidence.

For a lower-effort Luna root, change the top-level `model_reasoning_effort`
to `"medium"` in your project's `.codex/config.toml` and update the installed
skill description of the root. Named roles keep their own reasoning levels.
See [Economy and Plus](plus-plan.md) for the unmodified profiles.
