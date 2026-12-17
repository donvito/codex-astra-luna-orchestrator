# Astra Orchestrator v3 for Codex

Choose a **profile** for model and reasoning defaults, a **scale** for concurrent
subagents and a **workflow** for investigation and validation. The root coordinates
work, gives independent investigators fresh context where supported, integrates
changes and verifies the result.

For a repository with a four-subagent limit and costly builds, choose
**Deep Work · S1 Standard · Build Optimized**. Run setup from this checkout
and replace `../my-app` with the target repository.

```sh
./setup.sh --project ../my-app --profile deep-work --scale s1 --workflow build-optimized
```

For an existing project installation add `--update`. For PowerShell use
`./setup.ps1` with the same flags. Start a new Codex session after setup.
The installer changes configuration and instructions. Codex runs the agents,
builds and tests in the target project.

## Quick start

Clone the installer and enter its directory.

```sh
git clone https://github.com/donvito/codex-astra-luna-orchestrator.git
cd codex-astra-luna-orchestrator
```

Run setup from the repository directory. Both entry points use **Python
3.11 or newer** and its standard library to read and validate TOML.

| Action | macOS and Linux | Windows PowerShell |
|---|---|---|
| Install globally for your account | `./setup.sh` | `.\setup.ps1` |
| Install globally, explicitly | `./setup.sh --global` | `.\setup.ps1 --global` |
| Install in a project | `./setup.sh --project` | `.\setup.ps1 --project` |
| Show global status | `./setup.sh --status` | `.\setup.ps1 --status` |
| Update the global install | `./setup.sh --update` | `.\setup.ps1 --update` |
| Uninstall globally | `./setup.sh --uninstall` | `.\setup.ps1 --uninstall` |

**Global is the default for every command.** You do not need administrator
access. For a single repository, include `--project` each time. Supply the
path immediately after the flag or leave it out to be prompted.

```sh
./setup.sh --project ../my-app
./setup.sh --project ../my-app --status
./setup.sh --project ../my-app --update
./setup.sh --project ../my-app --uninstall
```

1. Press Enter for Balanced, enter a profile name or number, or enter `?` for a guided choice.
2. Choose a scale and workflow. Enter keeps the profile cap and Adaptive on a fresh installation.
3. Review the target paths and confirm the components. Existing configuration
   and skill files require an extra confirmation before changes.
4. Start a new Codex session. For project settings, use a repository you
   trust and have reviewed.

Invoke the skill in the Codex prompt.

```text
$astra-orchestrator
Add CSV export to the invoices page. Preserve the active filters and cover
empty results, quoting and permission checks with tests.
```

Codex can also select the skill for complex work through the installed
`AGENTS.md`. Ask for solo work or explicit delegation to override the default routing.

## Choose scale and workflow

| Scale | Concurrent subagents | Mapping | Diagnosis | Writers | Pre-build checks | Review |
|---|---:|---:|---:|---:|---:|---:|
| `s1` Standard | 4 | 4 | 4 | 4 | 4 | 2 |
| `s2` Expanded | 8 | 6 | 6 | 4 | 6 | 3 |
| `s3` Massive | 12 | 8 | 8 | 4 | 8 | 4 |

These are ceilings. Broad exploration and impact analysis can use all available slots.
One writer owns each file. A runner occupies capacity when it is a subagent.
The root follows lower user, project or client limits, accounting for the root
where included in the client's count. Setup cannot increase a client's capacity.

`--scale profile` follows the [profile table](#pick-a-profile), preserving
existing 2, 4 or 6 agent defaults. An explicit scale replaces that table's
default, including for legacy profiles with a cap in their name. It stays in
effect across profile switches until you change it.

| Workflow | How it handles the task |
|---|---|
| `fast` | Local fixes and focused checks with minimal coordination |
| `adaptive` | Choose depth and delegation based on scope and risk |
| `deep-investigation` | Map sources, test competing causes and check affected consumers before edits |
| `build-optimized` | Include Deep Investigation, batch compatible fixes, review a stable candidate and coordinate one expensive runner |

The Fast workflow is independent of the client's service tier.
For a full example see [Build Optimized and the investigation board](guides/build-optimized.md).

An interactive terminal prompts for missing selections on installation. With piped
input, the original profile and component prompts are preserved. Use `--configure`
to prompt for scale and workflow with redirected input or during an update.
Pass names on the command line to skip those prompts.

## Updates and removal

`--update` uses this checkout and keeps installed components, profile, scale
and workflow unless overridden. Refresh the checkout first. Receipts from v2
use the profile cap and Adaptive. Updating a managed skill also installs its
local board helper. Setup stops if an unmanaged file already occupies that path.
Use `--status` to see selections and the configured cap.

```sh
./setup.sh --project ../my-app --update --scale s1 --workflow build-optimized
./setup.sh --project ../my-app --update --workflow adaptive
./setup.sh --project ../my-app --update --scale profile
```

Use `--profile` with a name or number to change profiles. For example,
`./setup.sh --update --profile economy` switches the global install to Economy.

If you changed the top-level `model_reasoning_effort` after installation,
updating the same profile keeps your choice. For example, a Balanced
installation with a local effort of `high` stays at `high`. Setup reports the
override during updates and in `--status`. Switching to a different profile
applies its effort. Uninstall preserves your local choice.

If you edited `[agents].max_concurrent_threads_per_session` or its legacy
spelling `max_threads` after installation, an update keeps your positive
integer cap across profile and workflow changes. The installed skill uses
that cap and limits each phase accordingly. `--status` reports the override.
Pressing Enter at the scale prompt keeps it. Selecting a scale explicitly,
even the same one, applies that scale and saves your local cap for uninstall.
Use `--scale profile` to return to the selected profile's default.

If an older installer reports a restore conflict for the thread limit or
root effort, refresh this checkout and retry the update in the same scope.
For example, `./setup.sh --update --scale s1` sets the global cap to four.
Omit `--scale` to keep a local cap. Failed checks occur before setup writes
any managed files.

`--status` lists the profile, backup location and each managed file's state.
A modified file may contain unrelated edits that setup can preserve. An update
can recreate missing managed files. `--uninstall` restores prior settings and
files, removes installer-created files and leaves unrelated files alone.
Restart Codex after changes.

For automation, `--yes` accepts changes including existing file replacements.
A fresh unattended install selects all components and defaults to Balanced, the profile cap and Adaptive.
Use `--help` for the full CLI. PowerShell users can also invoke
`pwsh -NoProfile -File .\setup.ps1 --status`.

## Pick a profile

| Workflow | Suggested profile |
|---|---|
| Routine edits with a two-agent cap | Economy |
| Everyday features and debugging | Balanced |
| Difficult cross-component work | Performance |
| Demanding investigations with several independent workstreams | Deep Work |
| A Sol 6.2 lead with an Astra 6.3 reviewer | Sol |

<!-- profiles:start -->
| Choice | Profile | Root | Luna 6 execution | Reviewer | Default cap |
|---:|---|---|---|---|---:|
| 1 | `pro` | gpt-6-astra medium | max | gpt-6-astra low | 4 |
| 2 | `plus` | gpt-6-luna max | medium | gpt-6-astra low | 4 |
| 3 | `pro-max-2-subagents` | gpt-6-astra medium | max | gpt-6-astra low | 2 |
| 4 | `plus-max-2-subagents` | gpt-6-luna max | medium | gpt-6-astra low | 2 |
| 5 | `GPT6-SolMax-LunaMax` | gpt-6.1-sol max | max | gpt-6.1-sol max | 4 |
| 6 | `GPT6-SolMedium-LunaMax` | gpt-6.1-sol medium | max | gpt-6.1-sol medium | 4 |
| 7 | `economy` | gpt-6-luna high | medium | gpt-6.3-astra medium | 2 |
| 8 | `balanced` **(default)** | gpt-6.3-astra medium | high | gpt-6.3-astra high | 4 |
| 9 | `performance` | gpt-6.3-astra high | max | gpt-6.3-astra high | 4 |
| 10 | `deep-work` | gpt-6.3-astra max | max | gpt-6.3-astra max | 6 |
| 11 | `sol` | gpt-6.2-sol medium | high | gpt-6.3-astra high | 4 |
<!-- profiles:end -->

Choices 1–6 retain their previous names, models, reasoning levels and caps.
**Enter now selects 8 instead of 1.** Scripts that need Pro should pass `1`
or `pro`. Names are case-insensitive. The cap excludes the root. A client or
session limit may reduce available concurrency.

### Model check

When Codex CLI is available, setup checks the selected
models and reasoning levels, including escalation settings, using `codex debug models`. This can refresh
the catalog. It does not start a model run or guarantee account access.
Warnings leave the selection intact and allow offline installation.
Set `ASTRA_SKIP_MODEL_CHECK=1` to skip the check.

Run the same check separately from this repository in the intended Codex
environment. Exit codes are 0 for listed settings, 1 for catalog mismatches
and 2 for an unavailable check or invalid arguments.

```sh
python3 scripts/check_models.py --profile balanced
```

### Preview a constrained assignment

From this checkout, preview one profile role against the CLI catalog.
Supply a cap only when a rule actually applies to that assignment.

```sh
python3 scripts/check_models.py --profile balanced --role worker --cap medium
python3 scripts/check_models.py --profile balanced --role explorer
```

With Luna High and Medium available, the first request selects a generic
Luna Medium worker. The second keeps the named Luna High explorer. The JSON
reports `unavailable` and exits 1 if the catalog offers no compatible pair.
This preview uses the shipped profile and the supplied cap. It does not read
live instructions, inspect local role overrides, launch agents or change settings.

## How work is routed

The [installed skill](profiles/balanced/agents/skills/astra-orchestrator/SKILL.md)
directs Codex to check available models, supported efforts and applicable
limits before the first batch. For complex work, the installed `AGENTS.md`
asks the lead to load the skill before delegating. Its progress update
identifies the planned assignments. The lead keeps task IDs and observed
settings across handoffs and reports discrepancies when discovered.
`--status` checks installation only. To verify a particular run, compare
the early progress update with child thread records. The root's effort is a default for the lead.
A worker-only cap applies to implementation work, while a session-wide cap
applies to all assignments.

- Keep the assigned model and choose the strongest supported effort within
  both the requested level and the cap. If a named role pins a conflicting
  value, request a fresh generic agent with the explicit model and effort
  while preserving its scope and restrictions. [Codex role settings take
  precedence over spawn arguments](https://learn.chatgpt.com/docs/agent-configuration/subagents#custom-agents).
- Report when the client cannot honor the request. The skill supplies
  instructions and the client controls execution. A successful spawn alone
  cannot confirm the model used.
- Start independent assignments in fresh threads when supported. A follow-up
  retains context and is reserved for the same objective. Keep compact evidence,
  open questions and ownership at the root. Retire completed investigators
  and refill slots without waiting for an entire batch to finish.
- Handle straightforward tasks locally. Investigate independent paths in
  parallel and keep one writer per file. If a runner is exclusive, only
  its owner runs the affected commands. Other investigation can continue.
- Check findings against the acceptance criteria even after agents finish.
  [Retries and review](guides/complex-repo-work.md) respect the applicable limits.
- A status question such as “Are Luna workers running?” leaves the workflow
  unchanged. Distinguish active workers from finished investigators, and
  requested settings from [logged model and effort](guides/token-usage.md#rollout-data).

**Permissions are inherited.** Global setup leaves your approval and
sandbox settings alone. Project setup supplies `workspace-write` and
`on-request` only for missing settings. Explorer, researcher and reviewer instructions
prohibit edits. For enforced read-only operation, start the parent in
read-only mode. See [Codex subagent permissions and settings](https://learn.chatgpt.com/docs/agent-configuration/subagents).

## Files and backups

| Component | Global | Project |
|---|---|---|
| Model settings | `~/.codex/config.toml` | `.codex/config.toml` |
| Five named roles | `~/.codex/agents/` | `.codex/agents/` |
| Skill | `~/.agents/skills/astra-orchestrator/SKILL.md` | `.agents/skills/astra-orchestrator/SKILL.md` |
| Optional-use board helper | `~/.agents/skills/astra-orchestrator/scripts/board.py` | `.agents/skills/astra-orchestrator/scripts/board.py` |
| Instructions | `~/.codex/AGENTS.md` | `AGENTS.md` |

When set, `CODEX_HOME` replaces `~/.codex` for global settings, roles,
instructions and all backups. The global skill stays under `~/.agents`.
Keep the same home and project path for future updates and removal. A
project installation can coexist with a global one. Both copies may appear
in the skill selector.

Setup merges model and agent settings, backs up matching role and skill files
before replacement, and appends missing instructions once. It rejects unsafe
links and unsupported TOML layouts before changing managed files. Use ordinary
top-level settings and an explicit `[agents]` table for managed keys.

Each installation has a separate backup record under
`~/.codex/astra-orchestrator/`, keyed by scope and project location. Records
contain original and installed file contents, including any private settings.
Keep them private. The installer removes its record after successful removal.
A failed write triggers rollback. If a process is interrupted and leaves a
`.pending` recovery file, inspect that backup before retrying.

Local effort must be a nonempty string and local concurrency must be a
positive integer. Removing either setting, changing its type, setting both
thread-limit keys, or editing another managed setting, role, skill or
instruction block still triggers a conflict. Save those edits separately
and restore the installed content before retrying. Setup preserves edits
outside managed settings and instruction text.

Earlier manual installations have no backup record. Setup leaves them alone
on `--uninstall`. Installing over an old copy backs up its current contents,
so uninstalling later restores that copy. For a manual project setup, copy
the selected profile's `codex/` and `agents/` directories to `.codex/` and
`.agents/` and merge the instructions into `AGENTS.md` yourself. For the optional board,
copy [templates/board.py](templates/board.py) to the helper path above. The
checked-in profile copies use Adaptive and default caps. Use setup for other combinations.

## Measurement and development

Use [the benchmark guide](guides/token-usage.md) to compare repeated runs
for time, token usage, agent counts, task outcomes, tests and escalations.
Profile names describe intended use. Measure your own workload before drawing
conclusions about speed or cost.

```sh
python3 scripts/token_usage.py --list
python3 scripts/token_usage.py --compare benchmark.json
python3 scripts/token_usage.py --compare benchmark.json --format json
```

The comparison manifest groups session IDs by profile, scale and workflow.
Provide observed completion, test and escalation outcomes, first-pass compilation
success, lost build minutes and fixes per cycle or leave them unknown. The script
reads local session files and does not run tasks or make model calls.

The [registry](profiles/registry.txt) defines menu order, models, efforts
and default caps. [The renderer](scripts/orchestration.py) composes the
[shared templates](templates/) and the selected [workflow](workflows/) in memory.
Setup and generation share that renderer. Only the default combinations are checked in.
Keep numeric IDs stable. Each row has nine pipe-separated fields in this order.

```text
number|slug|root_model|root_effort|luna_effort|review_model|review_effort|concurrency|default
```

Regenerate the ready-to-copy directories and this page's profile table, then
run the checks with Python 3.11+.

```sh
python3 scripts/generate_profiles.py
python3 scripts/generate_profiles.py --check
python3 -m unittest discover -s tests -v
```

CI runs on Linux, macOS and Windows. The suite uses the native shell on
Unix, PowerShell 7 when present, and Windows PowerShell on Windows.

## Guides

- [Balanced and Pro](guides/full-orchestration.md) and [Economy and Plus](guides/plus-plan.md)
- [Fast iteration](guides/fast-iteration.md) and [routine coding](guides/routine-coding.md)
- [Build Optimized and the investigation board](guides/build-optimized.md)
- [Complex changes and escalation](guides/complex-repo-work.md)
- [Token usage and benchmarking](guides/token-usage.md)

Licensed under the [Apache License 2.0](LICENSE).
