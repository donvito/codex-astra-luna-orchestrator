# Balanced and Pro

Choose **Balanced** (8) for a GPT-6.3 Astra lead at medium effort and reviewer
at high effort. Explorer, researcher, worker and tester use GPT-6 Luna at
high effort. Up to four subagents can run concurrently.

Choose **Pro** (1) to retain the earlier GPT-6 Astra lead at medium effort,
Luna at max and Astra reviewer at low. Choice 3 caps the same combination at two.

## Install and customize

Use [setup](../README.md#quick-start) for your account. For one project, run
`./setup.sh --project` or copy the chosen profile's `codex/`
and `agents/` to the target's `.codex/` and `.agents/`. Append the source
`AGENTS.md` instructions if missing. Restart Codex in the target.

The [Balanced configuration](../profiles/balanced/codex/config.toml) sets
the root and generic agent defaults. The [role files](../profiles/balanced/codex/agents/)
pin named agents. To change one role, edit its file and keep the installed
skill's model guidance in sync. Only the parent sets session permissions.

## Check a run

On a complex task, look for the profile and planned model choices before
the first delegation. One possible early update is “Using $astra-orchestrator
with Balanced. I plan to use Luna High for exploration and Luna Medium for
implementation because the repository limits workers to Medium.”

Try a task with two independent questions, such as mapping the existing
export API and checking how the UI stores active filters. Ask for parallel
explorers and a combined report with file references. Use `/subagents` in the
CLI to inspect their work. A launch notice confirms an agent was started.
Check the corresponding child thread and logged settings for evidence of
model use. In a long session, distinguish what happened before and after a
status question. A later correction cannot verify earlier skill use.

For changes, check the integrated diff and original acceptance tests. See [measurement](token-usage.md) for comparing runs.
