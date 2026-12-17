# Build Optimized

For a project where compilation takes an hour and tests take another, use the
installer from this checkout. Substitute an existing target directory.

```sh
./setup.sh --project ../my-app --profile deep-work --scale s1 --workflow build-optimized
```

Add `--update` to change an existing installation. Restart Codex in the target.
Describe the failures, expensive commands, available cheap checks, expected
behavior and any limits in the prompt. Here is a sample request.

> $astra-orchestrator Investigate duplicate order submissions and stale totals.
> Compilation and integration tests take about an hour each. Use at most four
> concurrent subagents. Batch compatible fixes, check other callers and run
> the full build and tests once the integrated changes are ready.

## How the lead spends the four slots

1. Map entry points, trace the two symptoms and inspect downstream consumers.
   Count any existing agents. Refill slots as questions close. On a client with
   four **total** slots, leave one for the root.
2. Follow up with the existing investigator to clarify its retry trace. Start a
   fresh explorer for an independent search of other callers. Send a short brief
   with constraints, findings, files and open questions. Keep source dumps out
   of the handoff. If a fresh thread is unavailable, report the limitation.
3. Check the shared cause, supported variants and affected tests. Assign
   disjoint edits only after material uncertainties are resolved. Keep
   unsupported hypotheses separate. A diagnostic build can be worthwhile
   when only runtime evidence can distinguish between causes.
4. Review a stable revision with a new reviewer, including generated sources,
   uncommitted changes and build configuration. Run inexpensive checks and
   resolve material findings. Record what is still unknown.
5. Assign one runner to build and then test the same artifacts. Investigate
   new leads read-only in remaining slots. A suspected missed caller goes
   into the queue. A confirmed invalid candidate warrants a decision about
   stopping. Never attribute a passing run to later edits.

## Local investigation board

Setup installs a standard-library Python helper with the skill. The lead can use
it for batches that need a durable handoff. It records assignments, evidence,
ownership and decisions. The lead still dispatches agents, inspects findings,
checks constraints and runs commands through the authorized runner. The helper
cannot observe Codex threads, launch builds or prevent other processes from
editing files. Use a private writable directory outside build inputs and source
control. Boards can contain private project information. Their lifecycle is
independent of installation and removal.

The following example illustrates the records for one batch. Enter actual
evidence and outcomes as work finishes. The project root is the current
directory. Adjust the helper path for a global installation and set the cap
to the number of usable subagent slots.

```sh
helper=.agents/skills/astra-orchestrator/scripts/board.py
records=$(mktemp -d)
astra_board() {
    python3 "$helper" --board "$records/orders.sqlite" "$@"
}

astra_board init --root . --max-active 4
astra_board add I1 --kind investigate --title "Trace duplicate orders"
astra_board start I1 --owner explorer-1
astra_board evidence I1 "Two callbacks reach the same order writer"
astra_board coverage I1 --area callers --status covered --evidence "Checked UI and sync callers"
astra_board finish I1

astra_board phase implement
astra_board add W1 --kind implement --related I1 --title "Guard duplicate writes" \
    --file src/orders.py --file tests/test_orders.py
astra_board start W1 --owner worker-1
# After the edits and regression tests are prepared
astra_board finish W1

astra_board phase review
astra_board add R1 --kind review --related W1 --title "Check affected callers and regression"
astra_board start R1 --owner reviewer-1
astra_board evidence R1 "Reviewed both consumers and the duplicate submission test"
astra_board finish R1
astra_board phase validate
# After running cheap checks against the reviewed candidate
astra_board validate --result pass --note "Focused order tests passed"
astra_board phase build
astra_board runner acquire --owner tester-1
# After the actual build and full suite complete
astra_board build-result --owner tester-1 --result pass --note "Build and full suite passed"
astra_board status
```

Use `status --summary` for open work and the latest result, or `status --task I1`
to recover one finding. Use unique task IDs and thread IDs for owners. The
reserved owner `root` occupies no subagent slot. Phase targets in the skill
remain the lead's responsibility. During compilation, add only independent
investigation tasks without new candidate files. These leads belong to the next
cycle. After a successful run use `phase investigate` to continue them. A failed
or interrupted cycle reopens investigation automatically. Count all active
agents across simultaneous batches.

Use `phase investigate` to reopen a cycle for corrections after work has
stopped. Prior findings stay available, and completed tasks from the earlier
cycle cannot satisfy a later gate. Use `phase review` from validation for a
new review of changed inputs. After an interrupted run, record
`build-result --owner tester-1 --result interrupted --note "..."`.

Repeat `--file` for each relevant project-relative path. Use real files without symlinks. Only registered paths are fingerprinted. Check other inputs, including
dependencies, environment, build flags and unregistered changes separately.
Record material gaps with `coverage` and `--status gap`, then update the same
task and area with supporting evidence as they are resolved. Keep a separate
record for unrelated future batches.

A failing cheap check uses `validate --result fail --note "..."`. Reopen
investigation with `phase investigate`. A failed expensive cycle uses
`build-result --owner tester-1 --result fail --note "..."`. Preserve logs and
rerun affected checks on the corrected candidate. See the
[benchmark guide](token-usage.md) for comparing outcomes across repeated runs.
