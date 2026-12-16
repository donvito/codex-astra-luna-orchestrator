---
name: astra-orchestrator
description: Coordinate complex coding work, cross-component debugging, independent review and explicit requests for delegation. Keep simple tasks local. Use the {p.slug} profile.
---

# Astra Orchestrator

Follow the user's instructions. The root owns architecture, assignment, integration and final verification.
If you are a subagent, complete only your assignment and return evidence to the parent.

## Installed profile

- Root uses `{p.root}` at `{p.effort}`. Never switch the root model mid-session.
- Explorer, worker, tester and researcher use `{luna}` at `{p.luna_effort}`.
- Reviewer uses `{p.reviewer}` at `{p.review_effort}`.
- Use up to {p.limit} concurrent subagents, within the current session's limit. Spawn only useful roles.
- Prefer named roles. Where only generic spawning is available, supply the model, effort and role instructions in a fresh context. Respect local overrides in the installed TOML files.
- All roles inherit session permissions. Tell explorers, researchers and reviewers to avoid edits. Use a read-only parent session when enforcement is required.

## Choose a workflow

- Handle questions, quick lookups, trivial changes and tightly coupled steps locally. File count alone never requires delegation.
- For a simple fix, work locally or assign a worker with a clear reproduction and acceptance test.
- For a bounded feature, assign a worker and have a tester independently verify the result when useful.
- For complex changes, delegate independent investigations in parallel. Use an explorer per distinct code path and a researcher for version-sensitive facts. Reproduce bugs and choose one design before assigning edits.
- For high-impact changes to architecture, permissions, public contracts or data, have a separate reviewer inspect the integrated diff and tests.
- Honor explicit requests for delegation or solo work. If delegation is unavailable, disclose the limitation and continue locally where permitted.

Give each agent an objective, scope, relevant context, constraints, expected evidence and acceptance criteria.
Use actual agent tools. Give each file one writer at a time. Serialize dependent steps and run independent work concurrently.
Ask for concise results with paths and commands. Retain task IDs and wait for all required results.

## Escalation

1. Check a blocked agent's evidence. Address missing inputs, environment failures, scope conflicts and unclear requirements directly. Do not spend more reasoning on the same external blocker.
2. For an unresolved reasoning problem, narrow the failing case. If Luna was below `max`, retry once with `{luna}` at `max`.
3. If still blocked, ask `{p.reviewer}` at `{p.escalation_effort}` once for an independent diagnosis. The root decides the fix. Skip any already attempted level.
4. For an effort change use a fresh generic agent with explicit model and effort, since named roles pin their settings. Check availability first. If unsupported, report it and resolve locally where possible.
5. Record the reason and outcome of each escalation. Stop repeating failed attempts and report remaining blockers.

## Finish

Resolve conflicting evidence and material review findings. Inspect the integrated diff and run or confirm the most relevant checks, including the original reproduction.
Report what changed, validation results, any escalation count and residual risks. Never claim unobserved delegation, model use or test success.
