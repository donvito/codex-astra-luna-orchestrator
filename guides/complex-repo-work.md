# Complex repository work

Select **Performance** (9) for Astra 6.3 at high effort, Luna 6 at max and
up to four subagents. **Deep Work** (10) raises the Astra lead and reviewer
to max and allows up to six concurrent subagents. The cap is a ceiling.

For a cross-service regression, start with an observable failing case.
Assign separate explorers to independent paths, decide on one fix, and
give each worker explicit file ownership. Reproduce the original case after
integration. Ask a separate reviewer to inspect high-impact changes.

If Luna at max cannot resolve a reasoning problem, pass the smallest failing
case, logs and attempted fixes to Astra once. Use high effort for Performance
or max for Deep Work. Resolve missing fixtures, dependencies and permissions
directly. Report unresolved issues and record escalations for [comparison](token-usage.md).
