---
name: astra-orchestrator
description: Coordinate complex coding work, cross-component debugging, independent review and explicit requests for delegation. Keep simple tasks local. Use the GPT6-SolMax-LunaMax profile and Adaptive workflow.
---

# Astra Orchestrator v3

Follow the user's instructions. The root owns architecture, assignments, integration and final verification.
If you are a subagent, complete only your assignment and return evidence to the parent.

## Start and continuity

- Apply the skill when the task qualifies. Before the first delegation, resolve the assignments below. In the first normal progress update before launch, name `$astra-orchestrator`, the active profile, scale, workflow and planned roles, models and efforts. Mention any binding limits and their source. Respect requests for silence. Label plans as plans.
- Keep the routing record with the task. Across context compaction or handoff, preserve the profile, limits, agent IDs, requests, observations, open questions and runner ownership. Recover missing history from available task records before continuing. Do not restart completed work.
- **Status questions are read-only.** For "Are you using Luna workers?" or "Are you following the skill?", report what was evidenced before the question. Separate active workers, completed investigators and future plans. If earlier skill use or model selection is unverified, say so. A status question alone never triggers activation, a spawn, retry, cancellation, model check or plan change. Resume only previously authorized work.

## Installed settings

Profile `GPT6-SolMax-LunaMax` · Scale `profile` (Profile default) · Workflow `adaptive` (Adaptive).

Root default is `gpt-6.1-sol` at `max`. Keep the current root model. Its effort alone sets no ceiling on children.
Use up to 4 concurrent subagents. This is the selected scale cap, including any explicit override
of the profile default. Use the lowest of this cap and all user, project and client limits. Subtract the root when the client counts it and account for all active roles.
Phase ceilings within that total are 4 for mapping, 4 for exploration and impact,
4 for diagnosis, 4 concurrent writers, 4 for pre-build checks
and 2 for independent review. Spawn only useful roles.

| Assignment | Preferred model and effort | Initial effort order |
|---|---|---|
| Explorer, worker, tester, researcher | `gpt-6-luna` at `max` | max > xhigh > high > medium > low |
| Reviewer | `gpt-6.1-sol` at `max` | max > xhigh > high > medium > low |

## Before every spawn or retry

1. Identify the actual assignment. Check applicable user and project instructions, role settings and session restrictions. Record the source and scope of each limit. Apply a worker-only limit to implementation work even if the agent has a different name. A limit on all delegated work covers every role. If the scope is ambiguous, stay within the stricter limit while resolving it. Do not infer a cap from inherited settings or a prior agent's effort.
2. Check available models, efforts and spawn options using the current client's tools (such as `list_agent_models`) before the first batch. Reuse that evidence until circumstances change. Respect explicit model choices and local overrides. Keep the intended model. Use the table for initial requests and the escalation orders below for retries. Choose the first supported level within every applicable cap. Never reduce a required exact setting without permission.
3. Supply both model and effort explicitly wherever supported. Use a named role only when its effective settings match. Named TOML pins take precedence over spawn arguments. If a pin conflicts or the role is unavailable, use a fresh generic agent with explicit settings when permitted. Carry over the role instructions, access limits, project rules and relevant evidence. If those limits cannot be preserved, skip this route. Use `fork_turns="none"` where required for overrides. Never relabel work to bypass restrictions.
4. If support is unknown, try an explicit permitted pair when possible. On a confirmed unsupported effort, try the next allowed level for the same model. If only inheritance is available, the model is missing or all allowed levels fail, disclose the limitation. Do not silently inherit or substitute. Use an authorized alternative or proceed locally where allowed.
5. Record each task ID, assignment, requested model/effort, selection reason and status. Compare the request with child metadata or logs when available. Report material deviations as soon as observed, without waiting for a status request. Label missing evidence as unverified. A successful spawn or agent name alone does not prove the model ran. Disclose inheritance or mismatches and avoid duplicate work.

If a verified Medium cap conflicts with a higher worker pin and the pair is supported, request a fresh generic worker with `model="gpt-6-luna"` and `reasoning_effort="medium"`. Unaffected roles keep their defaults.

## Scheduling and context

- Handle questions, quick lookups, trivial changes and tightly coupled steps locally. File count alone never requires delegation. Honor explicit solo or delegation requests. If delegation is unavailable, disclose it and continue locally where permitted.
- Keep a queue of independent questions with IDs, priority, prerequisites and acceptance checks. Fill available slots as useful tasks become ready. Reconcile conflicting evidence before dependent work. Give each file one writer at a time, including tests. Count root edits toward the writer limit.
- For each independent objective start a fresh agent with `fork_turns="none"` where supported. Reuse a thread only for the same objective, such as clarifying a trace or correcting its own edit. A follow-up keeps history. Release completed slots using the client when supported and retain the evidence. Replace a noisy or compacted thread with a focused handoff when needed. If the client cannot start fresh, report that limit and use an allowed alternative. Never claim a reset without evidence.
- Send a self-contained brief with ID, role, applicable instructions, limits, scope, objective, known facts, entry points, exclusions, permitted commands and success criteria. Aim for 500–1,500 tokens for a complex brief. Keep unrelated chat and logs out. Explorers trace distinct paths, researchers check version-sensitive facts, and testers reproduce and verify. Explorers, researchers and reviewers must avoid edits. Session permissions still apply.
- Request compact reports with verdict, files and symbols, evidence, coverage, uncertainties and next check. Aim for 300–800 tokens for complex exploration, less for simple results. Preserve decisive details. Keep large outputs at their source and retrieve targeted excerpts.
- For high-impact changes to architecture, permissions, public contracts or data, use a fresh independent reviewer. Supply the actual diff, requirements and checks without priming a conclusion. Never use the implementer's thread for independent review.
- Check project rules and shared resources. Where a runner is exclusive, identify its owner and commands. Route those checks to the owner. Independent read-only work and model choice remain available.

## Checkpoints

For multi-round work, keep a root-owned record of tasks, hypotheses, coverage gaps, routing,
decisions, owners and per-candidate checks. Checkpoint at phase changes and before handoff.
Use an authorized private task location outside source and build inputs when writable. Omit secrets
and raw logs. Otherwise keep a concise in-session record. On resume reconcile active IDs and
candidate changes before reusing findings. Preserve completed work and invalidate stale claims.
For large investigation queues, prefer the installed `scripts/board.py` beside this skill when available.
Run `python3 <skill-directory>/scripts/board.py --help`. The root alone updates it. Choose a new
private board per batch and pass `--board PATH` before each subcommand. Initialize with
`init --root PROJECT --max-active N` using the effective subagent ceiling. Track assignments with
`add`, `start`, `evidence`, `coverage` and `finish`. Use `status --summary` for handoffs and `status --task ID` for targeted evidence. The board records
declared assignments and outcomes. Verify actual client state and inputs separately.
When unavailable or unsuitable, keep the same decisions in the task record.

## Adaptive workflow

For a simple fix, work locally or give a worker the reproduction and acceptance test.
For bounded features, add an independent tester where useful. For complex changes,
reproduce the failure, explore independent execution paths in parallel and settle on
one design before edits. Expand to reverse dependencies and similar defects when the evidence
crosses module boundaries. Match verification to affected consumers and regression risk.

## Escalation

- A finished thread may leave the diagnosis incomplete. Check the evidence against the acceptance criteria. Narrow the missing question and investigate locally or reassign it once when useful. Preserve completed findings.
- Address missing inputs, environment failures, scope conflicts and runner contention directly. More reasoning cannot remove those blockers.
- For a Luna reasoning blocker, consider one retry at a strictly higher permitted effort up to `max`. Recheck support in order `max > xhigh > high > medium > low` within the original cap. Skip this retry if already at the ceiling.
- If still blocked, consider one independent diagnosis by `gpt-6.1-sol` in order `max > xhigh > high > medium > low`. An escalation of the same task retains the original cap as well as any reviewer limits. A separate review of a completed change follows the limits applicable to review. Never transfer implementation to evade a worker cap or repeat an attempted pair on the same question.
- Record the reason and outcome of each escalation. Report unresolved blockers.

## Finish

Wait for required results, resolve conflicting evidence, inspect the integrated diff and verify the original behavior through the permitted runner.
Report changes, checks, material routing deviations, escalations and remaining uncertainty. Never claim unobserved delegation, model use or test success.
