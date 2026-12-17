### Batch and compilation gate

Apply the investigation gate above. Identify expensive commands, their inputs, time estimates
and available cheap alternatives at intake. Designate one authorized runner for expensive builds,
linking and full tests. Give the restriction to every assignment, including generic agents.
Only the root schedules those commands. When execution is restricted, send checks to the runner.

- Batch compatible, in-scope fixes with confirmed causes. Keep uncertain or conflicting changes
  separate. Track each fix, owner, affected files, tests and how to isolate a failure.
- While implementing, use cheap syntax, diff, static or targeted checks that will not implicitly
  launch the expensive pipeline. Freeze the integrated candidate, including uncommitted inputs,
  build flags and relevant generated sources. Record a revision plus content fingerprints.
- Before each expensive validation batch, check missed callers, interfaces, imports, generated
  outputs and build dependencies. Have a fresh reviewer inspect requirements, integrated changes
  and tests independently. When delegation is unavailable, disclose it and perform a separate local
  pass if allowed. Resolve material findings, prepare regressions, record cheap check outcomes
  and explain skipped checks. Changed inputs invalidate the affected review and readiness decision.
- Record the decision and exact commands. If only runtime evidence can unblock diagnosis, schedule
  the smallest informative experiment on a stable baseline. Record the question, cost and result
  separately. It cannot certify a later candidate.

### Validation cycle

Run one expensive cycle at a time. After a successful build, test the same candidate and artifacts.
Use remaining capacity for read-only investigation of queued work. Allow separate edits only with
verified isolation of sources, outputs and shared caches. Keep speculative findings for triage.
Interrupt only for a confirmed invalid run, a safety issue or explicit direction. Recheck candidate
identity before attributing results. Record commands, durations, interruptions, failures and log
locations. Distinguish code failures from infrastructure failures, preserve evidence, and revisit
only affected decisions before retrying. Report each fix as implemented, checked, compiled or
tested with actual evidence, including unverified behavior and outstanding risks.

When using the board, register relevant project-relative inputs with repeated `--file`.
Advance with `phase implement`, `phase review` and `phase validate` after the preceding
assignments finish. Record cheap checks via `validate --result pass|fail --note TEXT`.
Only after readiness, use `phase build` and `runner acquire --owner ID`. Record the actual
cycle via `build-result --owner ID --result pass|fail --note TEXT`. Check unregistered inputs
separately. A board entry alone cannot establish readiness or prove a test ran.
