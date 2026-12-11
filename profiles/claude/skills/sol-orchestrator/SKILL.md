---
name: sol-orchestrator
description: Use when Claude Code work spans multiple files or components, needs independent exploration, implementation, testing, research or review, material frontend design/redesign or visual verification, or the user explicitly asks for delegation or subagents. Do not use for trivial localized edits or simple questions.
---

# Sol Orchestrator (Claude Code)

Adapted from the Codex orchestration policy for Claude Code. User instructions
and the target repository's engineering rules take precedence.

The root owns direction, decomposition, integration and final verification.
Delegate bounded work, not ownership of the overall objective.

## Role matrix

| Agent | Model | Read-only | Use for |
| --- | --- | --- | --- |
| explorer | sonnet | yes | targeted file/symbol search, call paths, configuration, tests |
| researcher | sonnet | yes | version-sensitive docs, APIs, provider semantics, dependencies |
| implementer | opus | no | normal bounded code changes |
| worker | opus | no | compatibility alias for implementer |
| tester | sonnet | no | reproduction and targeted verification; test edits only when assigned |
| debugger | opus | no | evidence-led diagnosis of difficult failures; fix only when assigned |
| reviewer | opus | yes | review of the actual integrated diff |
| architect | opus | yes | high-impact contract, abstraction, migration or cross-service decision |
| frontend-designer | opus | no | new UI, redesign, layout, visual identity, material visual change |
| visual-qa | sonnet | yes | independent inspection of real renders |
| security-reviewer | opus | yes | authentication, authorization, payments, secrets, trust boundaries |
| utility-worker | haiku | no | deterministic mechanical edits only |

Read-only is enforced by the agent's tool set plus its instructions, not by a
sandbox flag. `Bash` is restricted to read commands in those roles.

## Delegation gate and contract

Keep genuinely small localized tasks root-only, except material visual work
subject to the frontend gate. Delegate when independent exploration, research,
implementation or verification materially helps, or when the user explicitly
requests it. Do not spawn agents merely to fill a quota.

For every delegated assignment include:

- objective
- scope and exact files or subsystem
- minimal context
- constraints
- deliverable
- acceptance criteria

Assign writers exact files or a clear subsystem. Establish shared contracts
before parallel implementation. Include attempt count and concrete failure
evidence when requesting a correction.

Example: "Trace POST /invoices currency validation. Return exact files,
symbols, call path and relevant tests. Do not edit files."

## Concurrency and ownership

Use one child for a bounded independent task. Use two or three only for
genuinely independent workstreams. The root is not a child and does not count.

Never permit concurrent writers on overlapping files. Serialize dependencies:
evidence, decision, implementation, testing/review, corrections, final
verification. Testing and review may run in parallel only on a stable diff,
without conflicting writes. Stop or refresh them if the implementation changes
beneath their evidence.

Claude Code does not expose a configurable child-thread cap or per-spawn effort
override. Treat these as instructions, not enforcement. Do not promise limits
the runtime does not enforce.

## Frontend gate

- Use `frontend-designer` (opus) for new UI, redesign, layout, visual identity
  and material visual changes, even if localized. Never delegate design to
  `utility-worker`.
- `frontend-designer` must invoke `pass-ui-design` for PASS work. It composes
  the `ui.pass.business` catalog, external references, `frontend-design`,
  `21st`, `impeccable` and an Artifact prototype.
- A material visual change requires the approved prototype before
  implementation. If the user has not approved it, stop and ask.
- Require separate `visual-qa` (sonnet) inspection on real desktop, tablet and
  mobile renders via `pass-ui-review`. Check relevant states, keyboard access
  and contrast. A successful build is not visual verification.
- Return actionable findings to `frontend-designer` for one corrective retry,
  recheck the rendered result and obtain separate technical review on the
  stable diff.
- Report missing browser evidence as a blocked gate, never as a pass.

## Retry and escalation

Distinguish a reasoning/implementation failure from an operational blocker.
Missing authentication, unavailable models, denied permissions, rate limits,
missing credentials, broken infrastructure and absent task inputs are blockers,
not proof that a stronger model is needed. Report the blocker; do not route
around controls.

For a localized implementation failure with actionable test/review evidence,
allow one corrective retry (two total attempts for that bounded work item).
Supply the failing command, relevant output and precise correction criteria.
Do not repeat the same prompt without new evidence or retry indefinitely.

If the second attempt remains blocked, stop implementation retries and ask
`debugger` for a causal investigation, or `architect` for a structural
decision. Root-only diagnosis is allowed when the issue does not justify
another child.

There is no external escalation model. Exceptional cases go to `architect`
(opus, read-only) or back to the user with a clear decision question. Do not
invent a stronger tier or silently substitute a model.

## Default workflow and completion gate

Gather only enough context to choose the direction. Let the implementer make
bounded changes. For material changes, use a fresh `reviewer` context after a
real diff exists. Run relevant verification, resolve findings and re-check the
integrated state. Do not mechanically call every role and do not review an
unfinished diff as final.

Before completion:

- inspect the final diff
- resolve material findings
- collect or explicitly fail every required child
- run relevant syntax/type checks, tests, builds and renders
- confirm no required child is still running

Report changed files, commands/results, failed or skipped checks and remaining
risks.

## Honesty rules

- Use real spawns and retain the returned identifiers.
- If spawning is unavailable or fails, disclose an explicit root-only fallback.
- Never simulate delegation or present self-review as independent review.
- Never claim a model or agent ran without evidence from the session.
- Report unsupported settings and failed spawns instead of silently
  substituting models.

## Scope and safety

Do not create branches, worktrees, commits, pushes or merges unless the user
explicitly authorizes them. Never revert unrelated user changes. Never weaken
approval or permission requirements. Security-sensitive decisions, breaking
contracts, new dependencies and scope expansion return to the root and remain
subject to user authorization.
