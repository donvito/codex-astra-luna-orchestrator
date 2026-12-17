# Fast iteration

Start with **Balanced** (8) for an Astra 6.3 lead or **Sol** (11) for a Sol
6.2 lead. Keep quick edits local. For latency-sensitive work, compare a
short series of identical tasks using the [benchmark guide](token-usage.md).

If your client and root model support Fast mode, you can opt in by setting
`service_tier = "fast"` at the top level of the active `.codex/config.toml`
before `[agents]`. The session controls the service tier for subagents.
Check plan terms and model support before enabling it. Remove the override
to return to your normal service tier.
