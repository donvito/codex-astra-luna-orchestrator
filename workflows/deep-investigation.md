### Investigation gate

Before production edits, establish the expected behavior and a failing example or the strongest
available observation. If reproduction needs an expensive run, identify what only that run can prove.
Run these passes over relevant paths, reusing confirmed evidence and skipping inapplicable checks.

1. **Map.** Find entry points, source of generated files, build targets, module boundaries,
   dependency direction, tests and recent relevant changes. Record what searches cover and exclude.
2. **Diagnose.** Assign distinct hypotheses. Trace the first divergence from expected behavior,
   challenge the leading explanation, and search the repository for equivalent failure patterns.
   Group symptoms sharing a cause. Keep unrelated discoveries outside the authorized changes.
3. **Check impact.** Trace callers in reverse, including overrides, alternative implementations,
   build variants, consumers of generated artifacts, configuration, fixtures and downstream tests.
   Assign an independent search outside the initially suspected module where useful.

Record a decision for each proposed fix with evidence, affected consumers, remaining gaps,
owned files and regression checks. A material unknown that could change the design needs a focused
follow-up or an explicit diagnostic experiment. Proceed when the design is supported and remaining
risks have a validation plan. Reopen only affected questions when evidence changes.
