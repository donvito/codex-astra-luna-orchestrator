# Complex repository work

Select **Performance** (9) for Astra 6.3 at high effort, Luna 6 at max and
up to four subagents. **Deep Work** (10) raises the Astra lead and reviewer
to max and allows up to six concurrent subagents. These are profile defaults. Set `--scale s1` to keep either profile
within four subagents. Select [Build Optimized](build-optimized.md) for expensive
validation or `--workflow deep-investigation` for a multi-round diagnosis.

For a cross-service regression, start with an observable failing case.
Assign separate explorers to independent paths, decide on one fix, and
give each worker explicit file ownership. Reproduce the original case after
integration. Ask a separate reviewer to inspect high-impact changes.

## Work under limits

Treat model choice, effort and access to a build runner as separate decisions.
For example, suppose Balanced runs under a Medium worker cap and only one
runner may build and test. If the session supports the requested settings,
the assignments look like this.

| Assignment | Model and effort | Dispatch |
|---|---|---|
| Read-only exploration outside the worker cap | Luna 6 High | Named explorer |
| Implementation | Luna 6 Medium | Fresh generic worker with the same file ownership and restrictions |
| Review of the integrated change outside the worker cap | Astra 6.3 High | Named reviewer |

Only the authorized runner executes the restricted commands. Anyone else
can propose checks and inspect the resulting evidence. If the cap covers
all subagents, apply it to explorers and reviewers too. If generic agents
cannot preserve the role's limits, report the issue and use an authorized
alternative.

## Incomplete diagnoses

When three investigations finish without explaining a failure, keep the
evidence they gathered. Identify a missing observation, such as the first
point where actual output differs from expected output. Investigate that
gap locally or give one agent a narrower question.

If more reasoning could help, try Luna once at a higher permitted effort.
Skip that retry when the previous attempt was already at the cap. A
diagnosis of the same problem by the review model still respects that cap.
A separate review of the integrated diff follows review-specific rules.
Resolve missing fixtures, dependencies and permissions directly.

## Reporting status

If a user asks whether Luna workers are running, use the existing task IDs,
assignments and observed settings. For example, when only the effort is
known, a precise answer is “No workers are running. Three read-only
investigators finished at Medium. Their model is unverified, and the
cause is still unresolved.” Keep the plan unchanged unless the user
requests a change. Record any actual escalation for [comparison](token-usage.md).
