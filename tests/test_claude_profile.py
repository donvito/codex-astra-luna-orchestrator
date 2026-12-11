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

FRONTMATTER = re.compile(r"^---\r?\n(.*?)\r?\n---\r?\n", re.S)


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
        script = ROOT / "setup-claude.ps1"
        self.assertTrue(script.is_file())
        text = script.read_text(encoding="utf-8")
        for token in ("-TargetRoot", "profiles/claude", ".claude", ".codex", "Copy-WithBackup"):
            self.assertIn(token, text)


if __name__ == "__main__":
    unittest.main()
