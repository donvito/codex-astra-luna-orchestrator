# Token Usage and Profile Comparisons

`scripts/token_usage.py` reads local Codex rollout files and reports token use by
thread or compares repeated runs labeled by profile. It is standard-library
Python and read-only.

## Rollout data

Codex stores one rollout JSONL file per thread, usually under
`~/.codex/sessions/YYYY/MM/DD/rollout-*.jsonl`. Root and child rollouts share
the root ID in `session_meta.payload.session_id`, which the script uses to group
a task. The report reads model/effort from `turn_context`, token counts from
`token_usage_record`, and timestamps from rollout records. Older rollouts that
only contain cumulative token counters are supported where possible.

Each JSON thread includes `context_transitions` in observation order.
Consecutive identical settings are collapsed. Missing fields are shown as
unknown, even when a previous record included them. Markdown lists these changes
even for threads without usage samples. Inspect the child thread matching
your task ID. A model matching the parent can also be an explicit choice.
Only the spawn record can show what was requested. A thread name or a
completed task alone cannot establish which model ran.

The script looks under `$CODEX_HOME/sessions` if configured. To override
the location, pass `--sessions-dir /path/to/sessions`. That directory
must include the root and child rollouts for each compared session. `--date`
restricts scanning to one dated directory. Omit it when runs span dates. A full
scan takes longer. The script does not fetch remote data or infer task outcomes.

## Existing reports

```bash
# List root sessions and child counts
python3 scripts/token_usage.py --list --date 2026-09-07

# Report one session; a unique root ID prefix is accepted
python3 scripts/token_usage.py --root 01a079f2 --date 2026-09-07

# Most recent session that spawned subagents
python3 scripts/token_usage.py --latest

# Machine-readable per-thread report
python3 scripts/token_usage.py --root 01a079f2 --format json
```

Auto-review (guardian) threads are excluded from totals by default. Add
`--include-guardian` to include their tokens. They are excluded from the
profile-spawned agent count either way.

## Compare profile runs

Create a JSON manifest with one entry per real root session. Use full root IDs
from the rollout metadata when possible. Unique prefixes work if they resolve
to exactly one session. The `task` label is optional and helps audit which
prompt was run.

```json
{
  "runs": [
    {
      "profile": "economy",
      "task": "invoice-export",
      "session_id": "<economy-root-session-id>",
      "completed": true,
      "tests_passed": true,
      "escalated": false
    },
    {
      "profile": "balanced",
      "scale": "profile",
      "workflow": "fast",
      "task": "invoice-export",
      "session_id": "<balanced-root-session-id>",
      "completed": true,
      "tests_passed": true,
      "escalated": false,
      "first_pass_compilation_success": true,
      "interrupted_build_minutes": 0,
      "fixes_per_completed_validation_cycle": 1,
      "validation_cycles_per_resolved_defect": 2
    },
    {
      "profile": "deep-work",
      "task": "invoice-export",
      "session_id": "<deep-work-root-session-id>",
      "completed": null,
      "tests_passed": null,
      "escalated": null
    }
  ]
}
```

Replace the example IDs with root session IDs from your own rollout files.
Rows are grouped by the combination of `profile`, `scale`, and `workflow`, so
each configuration is reported separately. `scale` is optional and defaults
to `profile`. Allowed values are `profile`, `s1`, `s2`, and `s3`. `workflow` is
optional and defaults to `unspecified`. Allowed values are `fast`, `adaptive`,
`deep-investigation`, and `build-optimized`. Use the same labels and task mix
when comparing repeated runs. Existing manifests without these fields retain
their prior grouping behavior under `profile` / `unspecified`.

Boolean outcome fields are supplied by you. Omitted or `null` means unknown
and is excluded from that metric's rate denominator. Use `completed` for whether the task met
its stated acceptance criteria, `tests_passed` for whether the designated test
checks all passed, and `escalated` for whether a reasoning blocker required
a higher-effort retry or a stronger model. Routine review does not count as escalation. Set test results to `null` when no
tests were run or the result is unknown. The script never guesses these
outcomes from token counts or rollout text.

Build fields are also optional and user-recorded. `first_pass_compilation_success`
is a true/false/null outcome. `interrupted_build_minutes` records time lost to
interrupted builds. `fixes_per_completed_validation_cycle` records fixes per
completed validation cycle. `validation_cycles_per_resolved_defect` records
cycles per resolved defect. Numeric values must be non-negative. Missing and
`null` values remain unknown, with known and unknown counts reported separately.
Record each metric using the same counting rule across all runs. For workflows
without a build or validation cycle, leave the corresponding fields unknown.

```bash
# Markdown comparison
python3 scripts/token_usage.py --compare benchmark.json

# JSON comparison for downstream processing
python3 scripts/token_usage.py --compare benchmark.json --format json

# Optional when the sessions are in a non-default directory
python3 scripts/token_usage.py --compare benchmark.json --sessions-dir /data/codex-sessions
```

The comparison reports measured uncached input, cached input, output, and
reasoning tokens as average per complete run and sum across complete runs. It
also reports average wall time and child-agent count, plus user-supplied
completion, test-pass, escalation, and first-pass compilation rates. Build
numeric metrics include known-run averages and known/unknown counts. If a rollout thread is missing
usage records, the run is marked partial and excluded from token averages and
sums. The JSON identifies the missing thread IDs. Missing all usage records is
reported separately. Timing with incomplete timestamps is unknown. Outcome
rates show known and unknown counts. An outcome with no known values has no
rate.

## Benchmark protocol

For useful comparisons, use the same repository, prompt, and acceptance checks
for every profile. Include a few task types (for example, a localized fix, a
multi-file change, and a cross-component bug), and repeat each profile/task
combination two or three times. Use the `task` field to label each prompt. Compare the same task mix for every combination of profile, scale and workflow,
or make a separate manifest per task.

Use the [profile table](../README.md#pick-a-profile) to choose configurations.
Check the observed context transitions using `--root` and record overrides in your
profile label. The script uses the labels you assign.

## Reading results

Compare cached input, uncached input, output and reasoning separately.
Token counts alone cannot establish price or subscription usage. Wall time is measured from available rollout
timestamps. Completion, test-pass, and escalation rates are only as reliable as
the outcomes entered in the manifest. Compare runs under similar account and
machine conditions. Account-wide rate limits and unrelated concurrent sessions
are not part of this comparison.

A profile's totals include only runs with usage records for every counted
thread. Review `usage_status` and `usage_missing_threads` in JSON before using a
comparison with partial rollout data. `--include-guardian` adds guardian tokens
to usage, while the agent count continues to represent profile subagents only.
