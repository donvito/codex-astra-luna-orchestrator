# Claude Orchestrator + PASS UI Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a Claude Code profile to `codex-orchestrator` with 12 subagents and three skills (`sol-orchestrator`, `pass-ui-design`, `pass-ui-review`), install it into `~/.claude`, and sync the improved PASS skills into `~/.codex/skills`.

**Architecture:** Repo is the single source under `profiles/claude/`. A standalone PowerShell installer copies agents/skills with backups and supports an isolated target root. Python `unittest` validates frontmatter, model matrix, tool sets, cross-references and required PASS content without live model calls.

**Tech Stack:** Markdown agent/skill files, PowerShell 7, Python 3.11+ stdlib (`unittest`, `re`, `pathlib`), Claude Code subagents and skill loading.

## Global Constraints

- Do **not** run `git add`, `git commit`, `git push`, `git stash`, `git reset`, `git restore` or destructive checkout. The user explicitly forbids commits.
- Do **not** modify `setup.ps1`, `setup.sh`, `profiles/{pro,plus,pro-max-2-subagents,plus-max-2-subagents}` or the Codex profile behavior.
- Do **not** edit `C:/dev/pass/business` or any target project.
- Claude agent frontmatter keys: `name`, `description`, `model`, `tools`. Models are exactly `opus`, `sonnet`, `haiku`.
- Read-only roles are enforced by tool sets plus instruction; `Bash` is allowed only for read commands (`git diff`, `rg`, `cat`), never writes.
- PASS skills are written in pt-BR. Orchestrator agents and `sol-orchestrator` are written in English.
- Every reference link inside a skill must resolve to an existing file in the same skill directory.
- No placeholders (`TBD`, `TODO`, "later"): every task ships its final content.
- Exact paths below are relative to `C:\dev\personal\codex-orchestrator` unless absolute.

---

## File Structure

```text
profiles/claude/
  agents/explorer.md
  agents/researcher.md
  agents/implementer.md
  agents/worker.md
  agents/tester.md
  agents/debugger.md
  agents/reviewer.md
  agents/architect.md
  agents/frontend-designer.md
  agents/visual-qa.md
  agents/security-reviewer.md
  agents/utility-worker.md
  skills/sol-orchestrator/SKILL.md
  skills/pass-ui-design/SKILL.md
  skills/pass-ui-design/references/business.md
  skills/pass-ui-design/references/catalogo.md
  skills/pass-ui-design/references/catalogo-pass-ui.md
  skills/pass-ui-design/references/prototype.md
  skills/pass-ui-review/SKILL.md
  skills/pass-ui-review/references/verification.md
  skills/pass-ui-review/references/pass-conformance.md
tests/test_claude_profile.py
setup-claude.ps1
```

Responsibilities:

- `agents/*.md`: one role each, with fixed model/tool contract and bounded instructions.
- `sol-orchestrator/SKILL.md`: routing, delegation, gates, retry and completion policy for the root.
- `pass-ui-design`: PASS catalog-first design pipeline + external references + prototype gate.
- `pass-ui-review`: rendered-evidence QA + PASS conformance + prototype parity.
- `setup-claude.ps1`: idempotent copy with backups, isolated `-TargetRoot`, Codex sync.

---

### Task 1: Validation harness

**Files:**
- Create: `tests/test_claude_profile.py`

**Interfaces:**
- Produces: `frontmatter(text) -> dict[str, str]`, the `AGENTS` matrix, and assertions every later task must satisfy.

- [ ] **Step 1: Write the test file**

```python
"""Validate the Claude Code profile contract; no live model calls (Python 3.11+)."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
PROFILE = ROOT / "profiles" / "claude"

AGENTS = {
    "explorer": ("sonnet", {"Read", "Grep", "Glob", "Bash"}),
    "researcher": ("sonnet", {"Read", "Grep", "Glob", "Bash", "WebFetch", "WebSearch"}),
    "implementer": ("opus", {"Read", "Write", "Edit", "Bash", "Grep", "Glob"}),
    "worker": ("opus", {"Read", "Write", "Edit", "Bash", "Grep", "Glob"}),
    "tester": ("sonnet", {"Read", "Write", "Edit", "Bash", "Grep", "Glob"}),
    "debugger": ("opus", {"Read", "Write", "Edit", "Bash", "Grep", "Glob"}),
    "reviewer": ("opus", {"Read", "Grep", "Glob", "Bash"}),
    "architect": ("opus", {"Read", "Grep", "Glob", "Bash"}),
    "frontend-designer": ("opus", {"Read", "Write", "Edit", "Bash", "Grep", "Glob", "Skill"}),
    "visual-qa": ("sonnet", {"Read", "Grep", "Glob", "Bash", "Skill"}),
    "security-reviewer": ("opus", {"Read", "Grep", "Glob", "Bash"}),
    "utility-worker": ("haiku", {"Read", "Write", "Edit", "Bash"}),
}

SKILL_REFS = {
    "sol-orchestrator": [],
    "pass-ui-design": ["business.md", "catalogo.md", "catalogo-pass-ui.md", "prototype.md"],
    "pass-ui-review": ["verification.md", "pass-conformance.md"],
}

FRONTMATTER = re.compile(r"^---\n(.*?)\n---\n", re.S)


def frontmatter(text):
    match = FRONTMATTER.match(text)
    if not match:
        raise AssertionError("missing YAML frontmatter")
    data = {}
    for line in match.group(1).splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            data[key.strip()] = value.strip()
    return data


class ClaudeProfileTests(unittest.TestCase):
    def test_agents_contract(self):
        files = sorted((PROFILE / "agents").glob("*.md"))
        self.assertEqual({path.stem for path in files}, set(AGENTS))
        for stem, (model, required_tools) in AGENTS.items():
            with self.subTest(agent=stem):
                text = (PROFILE / "agents" / f"{stem}.md").read_text(encoding="utf-8")
                meta = frontmatter(text)
                self.assertEqual(meta.get("name"), stem)
                self.assertEqual(meta.get("model"), model)
                listed = {tool.strip() for tool in meta.get("tools", "").split(",") if tool.strip()}
                self.assertTrue(required_tools <= listed, f"missing tools: {required_tools - listed}")
                self.assertGreater(len(meta.get("description", "")), 40)
                lowered = text.lower()
                for forbidden in ("gpt-", "sandbox_mode", "model_reasoning_effort"):
                    self.assertNotIn(forbidden, lowered)

    def test_skills_and_references(self):
        for name, refs in SKILL_REFS.items():
            with self.subTest(skill=name):
                skill = PROFILE / "skills" / name / "SKILL.md"
                self.assertTrue(skill.is_file(), skill)
                text = skill.read_text(encoding="utf-8")
                meta = frontmatter(text)
                self.assertEqual(meta.get("name"), name)
                self.assertGreater(len(meta.get("description", "")), 40)
                for ref in refs:
                    expected = PROFILE / "skills" / name / "references" / ref
                    self.assertTrue(expected.is_file(), expected)
                    self.assertIn(ref, text, f"{name} does not link {ref}")

    def test_pass_content(self):
        design = (PROFILE / "skills" / "pass-ui-design" / "SKILL.md").read_text(encoding="utf-8")
        for token in ("ui.pass.business", "frontend-design", "21st", "impeccable", "artifact-design", "prototype"):
            self.assertIn(token, design.lower() if token.islower() else design)
        review = (PROFILE / "skills" / "pass-ui-review" / "SKILL.md").read_text(encoding="utf-8")
        for token in ("pass-conformance.md", "verification.md", "ui.pass.business"):
            self.assertIn(token, review)

    def test_sol_routing(self):
        text = (PROFILE / "skills" / "sol-orchestrator" / "SKILL.md").read_text(encoding="utf-8")
        for token in ("pass-ui-design", "visual-qa", "frontend-designer", "reviewer"):
            self.assertIn(token, text)
        self.assertNotIn("gpt-", text.lower())
        self.assertNotIn("max_concurrent_threads_per_session", text)

    def test_installer(self):
        script = (ROOT / "setup-claude.ps1")
        self.assertTrue(script.is_file())
        text = script.read_text(encoding="utf-8")
        for token in ("-TargetRoot", "profiles/claude", ".claude", ".codex", "Copy-WithBackup"):
            self.assertIn(token, text)


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run it and confirm it fails**

Run: `python -m unittest discover -s tests -p "test_claude_profile.py" -v`
Expected: FAIL (`profiles/claude` does not exist / `setup-claude.ps1` missing).

---

### Task 2: Read-only agents

**Files:**
- Create: `profiles/claude/agents/explorer.md`
- Create: `profiles/claude/agents/researcher.md`
- Create: `profiles/claude/agents/reviewer.md`
- Create: `profiles/claude/agents/architect.md`
- Create: `profiles/claude/agents/security-reviewer.md`

**Interfaces:**
- Consumes: source instructions in `profiles/pro/codex/agents/{explorer,researcher,reviewer,architect,security-reviewer}.toml`.
- Produces: subagent types `explorer`, `researcher`, `reviewer`, `architect`, `security-reviewer`.

- [ ] **Step 1: Create each file with this exact frontmatter contract**

`explorer.md`:

```markdown
---
name: explorer
description: Read-only repository explorer. Locate files, symbols, execution paths, dependencies, configuration and tests before implementation. Never edits files.
model: sonnet
tools: Read, Grep, Glob, Bash
---
```

`researcher.md`:

```markdown
---
name: researcher
description: Read-only technical research subagent for version-specific APIs, framework behavior, external documentation and dependency facts. Prefers primary sources and reports uncertainty.
model: sonnet
tools: Read, Grep, Glob, Bash, WebFetch, WebSearch
---
```

`reviewer.md`:

```markdown
---
name: reviewer
description: Independent read-only code reviewer. Finds correctness, security, regression, concurrency, data-integrity and missing-test risks in the actual diff. Never edits files.
model: opus
tools: Read, Grep, Glob, Bash
---
```

`architect.md`:

```markdown
---
name: architect
description: Read-only architecture specialist for high-impact contracts, shared abstractions, migrations and cross-service decisions. Compares the smallest viable alternatives and never authorizes breaking changes.
model: opus
tools: Read, Grep, Glob, Bash
---
```

`security-reviewer.md`:

```markdown
---
name: security-reviewer
description: Independent read-only security reviewer for authentication, authorization, tenant isolation, secrets, injection, payments and trust boundaries. Reports severity and remediation without editing.
model: opus
tools: Read, Grep, Glob, Bash
---
```

- [ ] **Step 2: Write each body by converting its Codex TOML**

Read the matching `developer_instructions` in `profiles/pro/codex/agents/<name>.toml` and convert it to Markdown with these exact replacements:

- Replace `Do not spawn subagents. Report decisions and blockers to the parent orchestrator.` with `Never spawn subagents. Report evidence, decisions and blockers to the root orchestrator.`
- Delete every `sandbox` or model/effort sentence.
- Add to every read-only role: `Bash may run only read commands (git diff, git log, rg, grep, cat, ls). Never use Bash to write, delete, move or install anything.`
- `reviewer.md` additionally: `Review the actual integrated diff. Run in a separate context from the implementer; do not treat this as a correctness guarantee.`
- `architect.md` additionally: `The root owns the decision; you return a recommendation, tradeoffs, affected contracts, incremental steps and verification criteria.`
- `security-reviewer.md` additionally: `Do not access unrelated secrets or expand scope.`

- [ ] **Step 3: Validate the five files**

Run: `python -m unittest discover -s tests -p "test_claude_profile.py" -k test_agents_contract -v`
Expected: still FAIL only because the other seven agents are missing; the five present must parse without frontmatter errors.

---

### Task 3: Implementation and utility agents

**Files:**
- Create: `profiles/claude/agents/implementer.md`
- Create: `profiles/claude/agents/worker.md`
- Create: `profiles/claude/agents/tester.md`
- Create: `profiles/claude/agents/debugger.md`
- Create: `profiles/claude/agents/utility-worker.md`

**Interfaces:**
- Consumes: `profiles/pro/codex/agents/{implementer,worker,tester,debugger,utility-worker}.toml`.
- Produces: subagent types `implementer`, `worker`, `tester`, `debugger`, `utility-worker`.

- [ ] **Step 1: Create the files with these frontmatters**

```markdown
---
name: implementer
description: Implementation subagent for bounded coding tasks. Stays inside the assigned scope, follows repository patterns, avoids unrelated refactors and reports exact validation evidence.
model: opus
tools: Read, Write, Edit, Bash, Grep, Glob
---
```

```markdown
---
name: worker
description: Compatibility alias for implementer. Handles bounded coding tasks with the same scope discipline and validation requirements as implementer.
model: opus
tools: Read, Write, Edit, Bash, Grep, Glob
---
```

```markdown
---
name: tester
description: Verification subagent. Reproduces failures, runs the smallest useful test command and reports exact output. Changes test files only when explicitly assigned.
model: sonnet
tools: Read, Write, Edit, Bash, Grep, Glob
---
```

```markdown
---
name: debugger
description: Root-cause specialist for cross-component bugs, concurrency, state, performance or a bounded fix that remains blocked. Reproduces before proposing a cause and edits only when assigned.
model: opus
tools: Read, Write, Edit, Bash, Grep, Glob
---
```

```markdown
---
name: utility-worker
description: Mechanical edits only. Performs explicitly bounded deterministic transformations, formatting and repetitive edits; stops at any behavior, security or design decision.
model: haiku
tools: Read, Write, Edit, Bash
---
```

- [ ] **Step 2: Write the bodies**

Convert each TOML's `developer_instructions` to Markdown, with:

- Replace the spawn sentence with `Never spawn subagents. Report changes, commands and risks to the root orchestrator.`
- Remove sandbox/model/effort lines.
- Keep the original "Return" sections (what changed, files, validation, risks).
- `implementer.md`/`worker.md` add: `When a correction is requested, use the supplied failure evidence and state the attempt number. Do not retry without new evidence.`
- `tester.md` add: `Never rewrite production code to make a test pass.`
- `debugger.md` add: `Missing access, authentication, permissions or model availability are operational blockers, not reasons to switch models.`
- `utility-worker.md` add: `Stop and report if the edit would change behavior, architecture, security or design.`

- [ ] **Step 3: Validate**

Run: `python -m unittest discover -s tests -p "test_claude_profile.py" -k test_agents_contract -v`
Expected: FAIL only for `frontend-designer` and `visual-qa`.

---

### Task 4: Frontend designer and visual QA agents

**Files:**
- Create: `profiles/claude/agents/frontend-designer.md`
- Create: `profiles/claude/agents/visual-qa.md`

**Interfaces:**
- Consumes: `pass-ui-design` and `pass-ui-review` skills (created in Tasks 5–8).
- Produces: the frontend gate used by `sol-orchestrator`.

- [ ] **Step 1: Create `frontend-designer.md`**

```markdown
---
name: frontend-designer
description: Designs and implements bounded frontend changes. Loads pass-ui-design for PASS work, preserves the design system, and verifies rendered states at desktop, tablet and mobile widths.
model: opus
tools: Read, Write, Edit, Bash, Grep, Glob, Skill
---
```

Body must state, in this order:

1. `Never spawn subagents. Report files, rationale, checks and risks to the root orchestrator.`
2. `For PassConnect Business work, invoke the pass-ui-design skill before designing or editing. It is the required pipeline: catalog-first, references, prototype, implementation.`
3. `If a prototype is required, produce it with the Artifact workflow and artifact-design guidance, present it, and do not implement until the root reports user approval.`
4. `Preserve the existing business design system. Do not invent components that exist in ui.pass.business.`
5. `Cover loading, empty, error, success and narrow-width states; check keyboard access, focus, contrast and reduced motion.`
6. `Edit only assigned files. Run the relevant build or dev server when available; disclose missing browser access as a blocker.`

- [ ] **Step 2: Create `visual-qa.md`**

```markdown
---
name: visual-qa
description: Independent visual QA on actual rendered interfaces. Loads pass-ui-review, inspects desktop, tablet and mobile renders, and reports evidence without editing source files.
model: sonnet
tools: Read, Grep, Glob, Bash, Skill
---
```

Body must state:

1. `Never spawn subagents. Report viewport, evidence, severity, reproduction and recommended fixes to the root orchestrator.`
2. `Invoke the pass-ui-review skill for every PASS interface review.`
3. `Inspect the real application or supplied screenshots at desktop, tablet and mobile widths. A passing build is not visual verification.`
4. `Check overflow, alignment, typography, contrast, focus, keyboard use, relevant states and PASS component conformance.`
5. `If rendering is unavailable, report the gate blocked; never fabricate results.`

- [ ] **Step 3: Validate all agents**

Run: `python -m unittest discover -s tests -p "test_claude_profile.py" -k test_agents_contract -v`
Expected: PASS for all 12 agents.

---

### Task 5: sol-orchestrator skill

**Files:**
- Create: `profiles/claude/skills/sol-orchestrator/SKILL.md`

**Interfaces:**
- Consumes: agent types from Tasks 2–4.
- Produces: the policy the root follows; no code interfaces.

- [ ] **Step 1: Create the file with this frontmatter**

```markdown
---
name: sol-orchestrator
description: Use when Claude Code work spans multiple files or components, needs independent exploration, implementation, testing, research or review, material frontend design/redesign or visual verification, or the user explicitly asks for delegation or subagents. Do not use for trivial localized edits or simple questions.
---
```

- [ ] **Step 2: Write the body with these exact sections**

1. `# Sol Orchestrator (Claude Code)` and a paragraph: root owns direction, decomposition, integration and final verification; delegate bounded work, not ownership.
2. `## Role matrix` table with the 12 agents, models and read-only status exactly as `AGENTS` in the test.
3. `## Delegation gate and contract` — small localized tasks stay root-only; delegate when independent work adds evidence; every assignment includes objective, scope, minimal context, constraints, deliverable and acceptance criteria; writers get exact files.
4. `## Concurrency and ownership` — 1 child for one bounded task, 2–3 only for independent workstreams; never concurrent writers on overlapping files; root excludes itself; no hard cap exists in Claude Code, so this is instruction, not enforcement.
5. `## Frontend gate` — `frontend-designer` (opus) is mandatory for new UI, redesign, layout, visual identity or material visual change; it must invoke `pass-ui-design`; `visual-qa` (sonnet) must inspect real renders via `pass-ui-review`; material UI also needs a separate technical review on the stable diff; missing browser evidence is a blocked gate, not a pass.
6. `## Retry and escalation` — one corrective retry with failing command and evidence; then `debugger` or `architect`; operational blockers (auth, permissions, unavailable models) are reported, not escalated; no Astra exists; exceptional cases go to `architect` or the user.
7. `## Default workflow and completion gate` — gather enough context, implement bounded changes, review the real diff, run checks/tests/builds/renders, confirm no child is still running, report changed files, commands/results, skipped checks and risks.
8. `## Honesty rules` — require real spawns and IDs; never simulate delegation or self-review; never claim a model ran without evidence; read-only is enforced by tools and instruction; do not promise effort or concurrency control.

- [ ] **Step 3: Validate**

Run: `python -m unittest discover -s tests -p "test_claude_profile.py" -k test_sol_routing -v`
Expected: PASS.

---

### Task 6: pass-ui-design skill and core references

**Files:**
- Create: `profiles/claude/skills/pass-ui-design/SKILL.md`
- Create: `profiles/claude/skills/pass-ui-design/references/business.md`
- Create: `profiles/claude/skills/pass-ui-design/references/catalogo.md`

**Interfaces:**
- Consumes: `ui.pass.business`, `C:/dev/pass/business`, external references.
- Produces: the design pipeline invoked by `frontend-designer`.

- [ ] **Step 1: Create `SKILL.md` frontmatter**

```markdown
---
name: pass-ui-design
description: Pesquisa referências e desenha ou implementa interfaces da PassConnect Business. Use para telas novas, redesign, composição, componentes ou microinterações. Exige o catálogo ui.pass.business como fonte de componentes, referências externas para composição/movimento, frontend-design para direção, 21st para busca, impeccable para polimento e protótipo Artifact antes de mudanças materiais.
---
```

- [ ] **Step 2: Write the body sections**

1. `# Desenhar interfaces para a Business` — opening: use external references to decide, keep the Mesa de reservas identity, compose with PASS elements.
2. `## Pipeline` with numbered steps:
   1. **Tarefa e evidência** — who, decision, proving data, main action; read `AGENTS.md`, `DESIGN.md`, `PRODUCT.md`, `globals.css`, `src/components/ui/` and the analogous route in `C:/dev/pass/business`; read [business.md](references/business.md).
   2. **Catálogo primeiro** — open `https://ui.pass.business/`, map every need to a real component (List/DataList, Table, Pagination, Toolbar, Header, Sidebar, Modal variants, Switcher), record variant/props; read [catalogo-pass-ui.md](references/catalogo-pass-ui.md). Missing component = documented gap + nearest PASS primitive, never an invented API.
   3. **Direção e referências** — invoke the `frontend-design` skill for aesthetic direction; research by problem in [catalogo.md](references/catalogo.md); use `21st` for component/inspiration search; external code only after checking source, license, dependencies and files a registry would alter; adapt to PASS tokens.
   4. **Protótipo** — for material/new work, build an interactive Artifact with `artifact-design` using PASS language + chosen references; read [prototype.md](references/prototype.md); present route/screen, states, interaction and provenance; do not implement before approval. Fallback: local HTML prototype + screenshot.
   5. **Implementar** — PASS components first, existing primitives/tokens; provide loading, empty, recoverable error, pending and confirmation states; narrow width, keyboard, focus, reduced motion, light/dark/alternative palette, Pass Editor i18n.
   6. **Handoff** — call `pass-ui-review` with decisions and evidence.
3. `## Regra de camadas` — app/operational: PASS component mandatory, exception only with justification and recorded gap; landing/presentation: PASS base + external/21st allowed for hero, emphasis and motion.
4. `## Contrato de saída` — the table/block: task→decision→data→action; PASS component per area; references (link→pattern→where); gaps/exceptions; states; prototype link and approval.
5. `## Quando não implementar` — ideas-only requests return a concrete direction + structure + states + references; small defined changes use the local pattern and proportional research.

- [ ] **Step 3: Create `references/business.md`**

Include:

- `# Adaptar à Business`
- `## Onde conferir` table with: `PRODUCT.md`, `DESIGN.md`, `.21st/design.json` decisions, `src/app/[locale]/globals.css`, `src/providers/ColorThemeProvider.tsx`, `src/providers/color-theme/`, `src/components/ui/`, `src/components/data-table/`, analogous route under `src/app/[locale]/(dashboard)/`, `AGENTS.md` i18n + `src/i18n/request.ts`.
- `## Catálogo canônico` — `https://ui.pass.business/` is the component source; the local checkout `C:/dev/pass/business` is the implementation source; when they differ, treat the local code as current and record the divergence.
- `## Mapa componente → catálogo` — List/DataList, Table, Pagination, Toolbar, Header, Sidebar, Modal and variants, Switcher.
- `## Decisões que fazem diferença` — copy the existing hierarchy/flow/movement/language guidance from the current `~/.codex/skills/pass-ui-design/references/business.md`, preserving the Carbon/ReUI example.

- [ ] **Step 4: Create `references/catalogo.md`**

Copy the existing `~/.codex/skills/pass-ui-design/references/catalogo.md` content and add a new first table row/section:

- `| Direção PASS e componentes internos | [PASS UI](https://ui.pass.business/) | Catálogo interno: List/DataList, Table, Pagination, Toolbar, Header, Sidebar, Modal e variantes, Switcher. Fonte obrigatória de componentes. |`

Keep all existing external links: Dribbble, React Bits, Eldora UI, ReUI, Cult UI/Text Animate, Morphicons, Libraries.dev, Fluid Functionalism, crd-ui, Interior, Beautiful UI, Shoogle/Evil Charts, Mobbin, SaaSFrame, Carbon, GOV.UK, 21st.dev, shadcn Charts, Datawrapper, Emil Kowalski.

- [ ] **Step 5: Validate**

Run: `python -m unittest discover -s tests -p "test_claude_profile.py" -k test_skills_and_references -v`
Expected: PASS for `pass-ui-design` (catalogo-pass-ui.md/prototype.md still pending → overall test may fail until Task 7).

---

### Task 7: PASS catalog index and prototype reference

**Files:**
- Create: `profiles/claude/skills/pass-ui-design/references/catalogo-pass-ui.md`
- Create: `profiles/claude/skills/pass-ui-design/references/prototype.md`

**Interfaces:**
- Consumes: live catalog captured on 2026-12-11.
- Produces: navigation/copy workflow and the prototype approval gate.

- [ ] **Step 1: Create `catalogo-pass-ui.md`**

Include exactly:

- `# PASS UI — catálogo de componentes`
- Source: `https://ui.pass.business/` — "PASS UI — Design System", internal catalog of reusable components.
- `## Seções` — Introduction, Components, Installation, Theming, Paleta dos modais, Arquitetura dos globais, CLI, Changelog.
- `## Componentes` — List (DataList/DataListRow), Table, Pagination, Toolbar, Header, Sidebar, Modal, Delete Modal, Hold to Confirm, Permission Modal, Search Modal, Sidebar Modal, Account Modal, Switcher.
- `## Como usar` — the catalog is a SPA without observed deep links; navigate by the sidebar or ⌘K, open the component page, use "View Code" and the Usage blocks; installation by CLI is marked "EM BREVE" and `pnpm dlx shadcn@latest add <component>` is shown but not yet available; copy the code and adapt to the local checkout.
- `## Componente real` — confirm the component exists in `C:/dev/pass/business/src/components/ui/` before using it; record the path and any divergence.
- `## Atualidade` — inventory captured on 2026-12-11; re-open the catalog before material decisions.

- [ ] **Step 2: Create `prototype.md`**

Include:

- `# Protótipo e prova visual`
- `## Quando prototipar` — new screen, redesign, material interaction or visual identity; skip for small defined fixes.
- `## Como` — load `artifact-design`; build a self-contained interactive Artifact using PASS tokens and the chosen references; include the real content density, not lorem ipsum; represent desktop and narrow width; include the risky states.
- `## O que apresentar` — screen/route, primary action, states, component mapping, reference provenance, open decisions.
- `## Gate` — the root presents the prototype and waits for explicit user approval before implementation; record the approval date.
- `## Fallback` — when Artifact is unavailable, build a local HTML prototype and capture a screenshot; report the limitation.
- `## Paridade` — `pass-ui-review` compares the implemented screen with the approved prototype and lists regressions.

- [ ] **Step 3: Validate**

Run: `python -m unittest discover -s tests -p "test_claude_profile.py" -k test_skills_and_references -v`
Expected: PASS for `pass-ui-design`.

---

### Task 8: pass-ui-review skill and references

**Files:**
- Create: `profiles/claude/skills/pass-ui-review/SKILL.md`
- Create: `profiles/claude/skills/pass-ui-review/references/verification.md`
- Create: `profiles/claude/skills/pass-ui-review/references/pass-conformance.md`

**Interfaces:**
- Consumes: `pass-ui-design` output, approved prototype, rendered app.
- Produces: severity findings and the verification verdict.

- [ ] **Step 1: Create `SKILL.md` frontmatter**

```markdown
---
name: pass-ui-review
description: Revisa e verifica telas, interações e diffs de frontend da PassConnect Business. Use para auditoria visual, QA de UI, avaliação de screenshots ou validação em navegador. Exige evidência renderizada, conformidade com ui.pass.business, acessibilidade e paridade com o protótipo aprovado.
---
```

- [ ] **Step 2: Write the body**

Sections:

1. `# Revisar a interface da Business` — start from the action the agent must complete and the changed area; name the vertical/entity; read `AGENTS.md`, `DESIGN.md`, `PRODUCT.md`, analogous screen; consult `.21st/design.json` when relevant; confirm docs against the current component/runtime.
2. `## Evidência no nível certo` — screenshot (composition, density, contrast, crops, captured state), code (contracts, components, tokens, keys, semantics), browser (proves the action on the real route; record route, viewport, theme, locale, state; use local/synthetic data for booking/approval/billing).
3. `## Conformidade PASS` — read [pass-conformance.md](references/pass-conformance.md); check catalog component, variant/props, tokens, count/states, i18n.
4. `## Revisão prática` — main action and consequences first (price, availability, policy, approval, confirmation); then hierarchy, alignment, density, crops, Mesa de reservas consistency; compare same route/data/theme/locale/width before/after; post visual evidence.
5. `## Matriz` — use [verification.md](references/verification.md); prioritize narrow width, keyboard and the riskiest async state.
6. `## Paridade com protótipo` — compare against the approved prototype; list regressions and approved deviations.
7. `## Polimento` — use `impeccable` as an audit/polish lens; aesthetic choices are suggestions, not blockers.
8. `## Saída` — findings by impact with route/file, reproduction condition and expected fix; state tests run and what remains; use "validado" only for what was actually seen.

- [ ] **Step 3: Create `references/pass-conformance.md`**

Include a checklist table with rows:

- Componente do catálogo correto (List/Table/Pagination/Toolbar/Header/Sidebar/Modal/Switcher) e variante/props.
- Tokens e tema (claro/escuro/paleta alternativa) do checkout.
- Densidade, hierarquia e alinhamento com a Mesa de reservas.
- Contagem, filtros, ordenação, seleção e posição preservadas.
- Loading, vazio, erro recuperável, pendência e confirmação.
- i18n/Pass Editor: chaves existentes, locale, moeda/data/plural.
- Acessibilidade: foco, teclado, nome acessível, contraste, toque.
- Paridade com o protótipo aprovado.

- [ ] **Step 4: Create `references/verification.md`**

Copy the existing `~/.codex/skills/pass-ui-review/references/verification.md` matrix (Busca/tabela/filtros, busca incremental, checkout/cotação/aprovação, formulários, camadas/controles, tema/tamanho/idioma, movimento/espera) and append a row:

- `| Conformidade PASS | Confirme o componente do catálogo, a variante e os tokens no código; compare com a página do ui.pass.business e com a rota análoga. Registre divergências entre catálogo e checkout. |`

- [ ] **Step 5: Validate all skills**

Run: `python -m unittest discover -s tests -p "test_claude_profile.py" -v`
Expected: PASS for agents, skills, references, PASS content and sol routing (installer still pending → 1 failure).

---

### Task 9: setup-claude.ps1

**Files:**
- Create: `setup-claude.ps1`

**Interfaces:**
- Consumes: `profiles/claude/**`.
- Produces: installed `~/.claude/agents/*.md`, `~/.claude/skills/{sol-orchestrator,pass-ui-design,pass-ui-review}`, and synced `~/.codex/skills/{pass-ui-design,pass-ui-review}`.

- [ ] **Step 1: Write the installer**

```powershell
param(
    [string]$TargetRoot = $env:USERPROFILE,
    [switch]$SkipCodex
)

$ErrorActionPreference = 'Stop'
$RepoRoot = $PSScriptRoot
$ProfileRoot = Join-Path $RepoRoot 'profiles/claude'
$AgentsSource = Join-Path $ProfileRoot 'agents'
$SkillsSource = Join-Path $ProfileRoot 'skills'

if (-not (Test-Path $AgentsSource) -or -not (Test-Path $SkillsSource)) {
    throw "Claude profile not found at $ProfileRoot"
}

$stamp = Get-Date -Format 'yyyyMMddHHmmss'
$copied = 0
$backedUp = 0

function Copy-WithBackup {
    param([string]$Source, [string]$Destination)
    $parent = Split-Path -Parent $Destination
    if (-not (Test-Path $parent)) { New-Item -ItemType Directory -Path $parent -Force | Out-Null }
    if (Test-Path $Destination) {
        Copy-Item $Destination "$Destination.bak-$stamp" -Force
        $script:backedUp++
    }
    Copy-Item $Source $Destination -Force
    $script:copied++
}

$claudeAgents = Join-Path $TargetRoot '.claude/agents'
$claudeSkills = Join-Path $TargetRoot '.claude/skills'
New-Item -ItemType Directory -Path $claudeAgents -Force | Out-Null
New-Item -ItemType Directory -Path $claudeSkills -Force | Out-Null

Get-ChildItem $AgentsSource -Filter '*.md' -File | ForEach-Object {
    Copy-WithBackup $_.FullName (Join-Path $claudeAgents $_.Name)
}

Get-ChildItem $SkillsSource -Directory | ForEach-Object {
    $destination = Join-Path $claudeSkills $_.Name
    if (Test-Path $destination) {
        Move-Item $destination "$destination.bak-$stamp" -Force
        $script:backedUp++
    }
    Copy-Item $_.FullName $destination -Recurse -Force
    $script:copied++
}

if (-not $SkipCodex) {
    $codexSkills = Join-Path $TargetRoot '.codex/skills'
    New-Item -ItemType Directory -Path $codexSkills -Force | Out-Null
    foreach ($name in @('pass-ui-design', 'pass-ui-review')) {
        $source = Join-Path $SkillsSource $name
        $destination = Join-Path $codexSkills $name
        if (Test-Path $destination) {
            Move-Item $destination "$destination.bak-$stamp" -Force
            $script:backedUp++
        }
        Copy-Item $source $destination -Recurse -Force
        $script:copied++
    }
}

Write-Host "Installed $copied item(s) into $TargetRoot (backups: $backedUp)."
Write-Host "Restart Claude Code; for Codex, restart the agent session."
```

- [ ] **Step 2: Validate with an isolated target**

Run:

```powershell
$tmp = Join-Path $env:TEMP ("claude-profile-test-" + [guid]::NewGuid())
New-Item -ItemType Directory -Path $tmp | Out-Null
powershell -NoProfile -ExecutionPolicy Bypass -File .\setup-claude.ps1 -TargetRoot $tmp
Test-Path "$tmp\.claude\agents\frontend-designer.md"
Test-Path "$tmp\.claude\skills\pass-ui-design\SKILL.md"
Test-Path "$tmp\.codex\skills\pass-ui-review\SKILL.md"
powershell -NoProfile -ExecutionPolicy Bypass -File .\setup-claude.ps1 -TargetRoot $tmp
Remove-Item $tmp -Recurse -Force
```

Expected: three `True`, second run succeeds (idempotent), exit code 0.

- [ ] **Step 3: Validate the suite**

Run: `python -m unittest discover -s tests -v`
Expected: all tests PASS (existing + new).

---

### Task 10: Install and smoke test

**Files:**
- Modify (installed copies): `~/.claude/agents/*.md`, `~/.claude/skills/*`, `~/.codex/skills/pass-ui-*`

**Interfaces:**
- Consumes: validated profile from Task 9.
- Produces: live Claude Code setup and synced Codex PASS skills.

- [ ] **Step 1: Run the real installer**

Run:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File C:\dev\personal\codex-orchestrator\setup-claude.ps1
```

Expected: report with copied items; backups created for existing `explorer.md`, `reviewer.md`, `sol-orchestrator`, `pass-ui-design`, `pass-ui-review`.

- [ ] **Step 2: Verify installed files and models**

Run:

```powershell
Get-Content "$HOME\.claude\agents\frontend-designer.md" -TotalCount 6
Get-Content "$HOME\.claude\agents\visual-qa.md" -TotalCount 6
Test-Path "$HOME\.claude\skills\pass-ui-design\references\catalogo-pass-ui.md"
Test-Path "$HOME\.codex\skills\pass-ui-review\references\pass-conformance.md"
```

Expected: `model: opus`, `model: sonnet`, two `True`.

- [ ] **Step 3: Smoke delegation**

In a new Claude Code session, ask the root to run a tiny read-only exploration with the `explorer` agent and a review with the `reviewer` agent. Confirm the agent list shows the new types and the model labels. If `opus`/`sonnet` aliases do not resolve on the current provider, record the exact error and install full model IDs instead; do not silently substitute.

- [ ] **Step 4: Report**

Report installed paths, backups, smoke result, unresolved model/provider issues and any divergence between `ui.pass.business` and the local checkout. Do not commit.

---

### Task 11: Repo docs (optional but included)

**Files:**
- Modify: `README.md`
- Modify: `AGENTS.md`

- [ ] **Step 1: Add a Claude section to `README.md`**

After the Codex install section, add:

```markdown
## Claude Code profile

`profiles/claude/` provides the same quality-first routing for Claude Code:
12 subagents (Opus for implementation/review/design/security, Sonnet for
research/exploration/testing/visual QA, Haiku for mechanical edits) plus
`sol-orchestrator`, `pass-ui-design` and `pass-ui-review`.

```powershell
powershell -ExecutionPolicy Bypass -File .\setup-claude.ps1
```

The installer copies agents/skills into `~/.claude` and syncs the PASS skills
into `~/.codex/skills`. Use `-TargetRoot` for an isolated test and `-SkipCodex`
to leave Codex untouched.
```

- [ ] **Step 2: Keep `AGENTS.md` Codex-managed block untouched**

Do not modify the block between `<!-- codex-orchestrator:begin -->` and `<!-- codex-orchestrator:end -->`. If a Claude note is needed, add it only to `README.md`.

- [ ] **Step 3: Validate docs**

Run: `python -m unittest discover -s tests -v`
Expected: PASS.

---

## Self-Review

- Spec coverage: repo layout (Tasks 2–8), model matrix (Task 1 test + Tasks 2–4), sol-orchestrator (Task 5), pass-ui-design (Tasks 6–7), pass-ui-review (Task 8), installer (Task 9), install/smoke (Task 10), rollout docs (Task 11).
- Placeholder scan: no TBD/TODO; every task names exact files, frontmatter and validation commands.
- Consistency: agent names, models and tool sets match `AGENTS` in the test; reference filenames match the skill links; the installer targets the same paths the tests assert.
- Known adaptation: the Codex TOML bodies are the source for prose; the plan requires converting them with explicit deletions/additions, not copying sandbox/model lines.
