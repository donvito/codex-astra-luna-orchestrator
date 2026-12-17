import os
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LUNA = "gpt-6-luna"
ASTRA = "gpt-6.3-astra"
# The public menu is a compatibility contract, independent of generator input.
PROFILES = {
    "pro": ("gpt-6-astra", "medium", "max", "gpt-6-astra", "low", 4),
    "plus": (LUNA, "max", "medium", "gpt-6-astra", "low", 4),
    "pro-max-2-subagents": ("gpt-6-astra", "medium", "max", "gpt-6-astra", "low", 2),
    "plus-max-2-subagents": (LUNA, "max", "medium", "gpt-6-astra", "low", 2),
    "GPT6-SolMax-LunaMax": ("gpt-6.1-sol", "max", "max", "gpt-6.1-sol", "max", 4),
    "GPT6-SolMedium-LunaMax": ("gpt-6.1-sol", "medium", "max", "gpt-6.1-sol", "medium", 4),
    "economy": (LUNA, "high", "medium", ASTRA, "medium", 2),
    "balanced": (ASTRA, "medium", "high", ASTRA, "high", 4),
    "performance": (ASTRA, "high", "max", ASTRA, "high", 4),
    "deep-work": (ASTRA, "max", "max", ASTRA, "max", 6),
    "sol": ("gpt-6.2-sol", "medium", "high", ASTRA, "high", 4),
}


class ProfileTests(unittest.TestCase):
    def test_generated_files_match_templates(self):
        subprocess.run([sys.executable, ROOT / "scripts/generate_profiles.py", "--check"], check=True)
        self.assertEqual({d.name for d in (ROOT / "profiles").iterdir() if d.is_dir()}, set(PROFILES))

    def test_roles_and_workflows(self):
        for slug, (model, effort, luna, reviewer, review_effort, limit) in PROFILES.items():
            with self.subTest(profile=slug):
                profile = ROOT / "profiles" / slug
                config = tomllib.loads((profile / "codex/config.toml").read_text())
                self.assertEqual((config["model"], config["model_reasoning_effort"]), (model, effort))
                self.assertEqual(config["sandbox_mode"], "workspace-write")
                self.assertEqual(config["approval_policy"], "on-request")
                self.assertEqual(config["agents"], {
                    "enabled": True,
                    "default_subagent_model": LUNA,
                    "default_subagent_reasoning_effort": luna,
                    "max_concurrent_threads_per_session": limit,
                })
                roles = {f.stem: tomllib.loads(f.read_text()) for f in (profile / "codex/agents").glob("*.toml")}
                self.assertEqual(set(roles), {"worker", "tester", "explorer", "reviewer", "researcher"})
                for name, role in roles.items():
                    expected = (reviewer, review_effort) if name == "reviewer" else (LUNA, luna)
                    self.assertEqual(role["name"], name)
                    self.assertEqual((role["model"], role["model_reasoning_effort"]), expected)
                    self.assertNotIn("sandbox_mode", role)
                    self.assertNotIn("approval_policy", role)
                    if name in {"explorer", "researcher", "reviewer"}:
                        self.assertIn("do not edit", role["developer_instructions"].lower())
                skill = (profile / "agents/skills/astra-orchestrator/SKILL.md").read_text()
                for slug_id, level in [(model, effort), (LUNA, luna), (reviewer, review_effort)]:
                    self.assertIn(f"`{slug_id}` at `{level}`", skill)
                self.assertIn("## Escalation", skill)
                self.assertIn("File count alone never requires delegation", skill)
                self.assertIn(f"up to {limit} concurrent", skill)


INSTALLERS = {}
if os.name != "nt":
    INSTALLERS["shell"] = ["sh", str(ROOT / "setup.sh")]
if shutil.which("pwsh"):
    INSTALLERS["pwsh"] = ["pwsh", "-NoProfile", "-File", str(ROOT / "setup.ps1")]
if os.name == "nt":
    INSTALLERS["powershell"] = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
                                "-File", str(ROOT / "setup.ps1")]


def install(command, target, answers, **env):
    return subprocess.run(
        [*command, "--project"], input=f"{target}\n{answers}", text=True, capture_output=True, timeout=35,
        env={**os.environ, "CODEX_HOME": str(Path(target) / ".test-home"),
             "ASTRA_SKIP_MODEL_CHECK": "1", **env},
    )


class InstallerTests(unittest.TestCase):
    def test_global_default_through_each_entry_point(self):
        for installer, command in INSTALLERS.items():
            with self.subTest(installer=installer), tempfile.TemporaryDirectory() as tmp:
                env = {**os.environ, "HOME": tmp, "USERPROFILE": tmp, "ASTRA_SKIP_MODEL_CHECK": "1"}
                env.pop("CODEX_HOME", None)
                for args, answers, expected in [
                    ([], "\n\n\n\n", "profile: balanced"),
                    (["--status"], "", "profile: balanced"),
                    (["--global", "--update", "--profile", "sol", "--yes"], "", "profile: sol"),
                    (["--uninstall"], "n\n", "No changes made"),
                    (["--status"], "", "profile: sol"),
                    (["--uninstall", "--yes"], "", "Uninstall complete"),
                    (["--status"], "", "Not installed"),
                ]:
                    result = subprocess.run([*command, *args], text=True, input=answers,
                                            capture_output=True, timeout=35, env=env)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertIn(expected, result.stdout)
                self.assertFalse((Path(tmp) / ".codex/config.toml").exists())
                self.assertFalse((Path(tmp) / ".agents/skills/astra-orchestrator/SKILL.md").exists())

    def test_menu_numbers_names_default_and_wizard(self):
        choices = [(str(i), slug) for i, slug in enumerate(PROFILES, 1)]
        choices.extend((slug.upper(), slug) for slug in PROFILES)
        choices.extend([("", "balanced"), ("DEEP WORK", "deep-work"), ("?\n", "balanced"),
                        ("?\n1", "economy"), ("?\n6\n2", "balanced"), ("?\n3", "performance"),
                        ("?\n4", "deep-work"), ("?\n5", "sol"), ("invalid\n8", "balanced")])
        for installer, command in INSTALLERS.items():
            for choice, slug in choices:
                with self.subTest(installer=installer, choice=choice), tempfile.TemporaryDirectory(prefix="project ") as tmp:
                    target = Path(tmp)
                    result = install(command, target, f"{choice}\n\n\n\n")
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                    self.assertIn(f"profile: {slug}", result.stdout)
                    source = ROOT / "profiles" / slug
                    for path in source.rglob("*"):
                        if path.is_file():
                            copied = target / ("." + path.relative_to(source).as_posix())
                            self.assertEqual(copied.read_bytes(), path.read_bytes())
                    self.assertEqual((target / "AGENTS.md").read_bytes(), (ROOT / "AGENTS.md").read_bytes())

    @unittest.skipIf(os.name == "nt", "Uses a POSIX stub executable")
    def test_install_warns_without_changing_profile(self):
        for installer, command in INSTALLERS.items():
            with self.subTest(installer=installer), tempfile.TemporaryDirectory() as tmp:
                stub = Path(tmp) / "codex"
                stub.write_text("#!/bin/sh\necho '{\"models\":[]}'\n")
                stub.chmod(0o755)
                result = install(command, tmp, "8\n\n\n\n", ASTRA_SKIP_MODEL_CHECK="0",
                                 PATH=tmp + os.pathsep + os.environ["PATH"])
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("gpt-6.3-astra missing", result.stderr + result.stdout)
                self.assertIn(ASTRA, (Path(tmp) / ".codex/config.toml").read_text())

    def test_upgrade_preserves_user_files_and_requires_confirmation(self):
        for installer, command in INSTALLERS.items():
            with self.subTest(installer=installer), tempfile.TemporaryDirectory() as tmp:
                target = Path(tmp)
                instructions = target / "AGENTS.md"
                instructions.write_text("Local conventions\n")
                original = install(command, target, "1\n\n\n\n")
                self.assertEqual(original.returncode, 0, original.stderr)
                marker = target / ".codex/custom.txt"
                marker.write_text("keep")
                config = target / ".codex/config.toml"
                old = config.read_bytes()
                decline = install(command, target, "8\ny\nn\ny\nn\ny\n")
                self.assertEqual(decline.returncode, 0, decline.stderr)
                self.assertEqual(config.read_bytes(), old)
                upgrade = install(command, target, "8\ny\ny\ny\ny\ny\n")
                self.assertEqual(upgrade.returncode, 0, upgrade.stderr)
                self.assertEqual(config.read_bytes(), (ROOT / "profiles/balanced/codex/config.toml").read_bytes())
                self.assertEqual(marker.read_text(), "keep")
                self.assertTrue(instructions.read_text().startswith("Local conventions"))
                self.assertEqual(instructions.read_text().count("# Codex project instructions"), 1)

    def test_decline_components_and_reject_source(self):
        for installer, command in INSTALLERS.items():
            with self.subTest(installer=installer), tempfile.TemporaryDirectory() as tmp:
                result = install(command, tmp, "8\nn\nn\nn\n")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(list(Path(tmp).iterdir()), [])
                self.assertNotEqual(install(command, ROOT, "8\nn\nn\nn\n").returncode, 0)


if __name__ == "__main__":
    unittest.main()
