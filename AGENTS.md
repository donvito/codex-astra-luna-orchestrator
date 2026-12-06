<!-- codex-orchestrator:begin -->
# Codex project instructions

For complex coding tasks, use the `sol-orchestrator` skill when its trigger conditions match.

The root uses GPT-6.2 Sol / high. Terra handles explorer / medium, researcher / high, tester / high and visual-qa / high. Sol handles implementer, worker, debugger and reviewer / high; architect, frontend-designer and security-reviewer / xhigh. Luna / medium is reserved for utility-worker mechanical edits. Astra / high remains exceptional read-only escalation. Worker remains an implementation alias.
Material UI work requires frontend-designer, independent visual-qa on actual renders and separate technical review. Report missing browser evidence as a blocker.

Keep trivial tasks root-only. Use independent workstreams within the configured
child-thread limit (four or two); never assign overlapping writes. Only the root
dispatches agents. Review material changes in a separate Sol context.
For a localized implementation failure, use actionable feedback for at most one corrective
retry, then investigate with the relevant Sol role. Operational/access failures
are blockers, not reasons to escalate. Use at most one justified Astra consultation
per bounded work item after relevant Sol analysis, or at the user's explicit request.
Routing and retry rules are agent instructions, not a programmatic cost limiter.

Use the configured model/effort for each role; report unsupported settings and failed
spawns instead of silently substituting models or pretending delegation occurred.
Respect the target repository's engineering rules, approvals and scope.
Do not commit or push unless explicitly authorized by the user.
User instructions always take precedence over this orchestration policy.
<!-- codex-orchestrator:end -->
