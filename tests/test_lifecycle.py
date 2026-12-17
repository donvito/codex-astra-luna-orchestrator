"""Black-box lifecycle tests for the shared Python installer."""

import json
import os
import subprocess
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
INSTALLER = ROOT / "scripts" / "setup.py"


class InstallerLifecycleTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="astra-lifecycle-")
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.home = self.base / "home"
        self.codex_home = self.base / ".codex"
        self.project = self.base / "project"
        for path in (self.home, self.codex_home, self.project):
            path.mkdir(parents=True)
        self.env = {
            **os.environ,
            "HOME": str(self.home),
            "USERPROFILE": str(self.home),
            "CODEX_HOME": str(self.codex_home),
            "ASTRA_SKIP_MODEL_CHECK": "1",
        }

    def run_setup(self, *args):
        return subprocess.run(
            [sys.executable, str(INSTALLER), *map(str, args)],
            text=True,
            capture_output=True,
            timeout=30,
            env=self.env,
        )

    def install(self, scope="global", profile="balanced"):
        if scope == "global":
            return self.run_setup("--global", "--profile", profile, "--yes")
        return self.run_setup("--project", self.project, "--profile", profile, "--yes")

    def paths(self, scope="global"):
        if scope == "global":
            return (
                self.home / ".agents/skills/astra-orchestrator/SKILL.md",
                self.codex_home / "config.toml",
                self.codex_home / "agents",
                self.codex_home / "AGENTS.md",
            )
        return (
            self.project / ".agents/skills/astra-orchestrator/SKILL.md",
            self.project / ".codex/config.toml",
            self.project / ".codex/agents",
            self.project / "AGENTS.md",
        )

    def assert_installed(self, scope="global"):
        skill, config, agents, instructions = self.paths(scope)
        self.assertTrue(skill.is_file())
        self.assertTrue(config.is_file())
        self.assertTrue(agents.is_dir())
        self.assertTrue(instructions.is_file())
        self.assertTrue(list(agents.glob("*.toml")))

    def test_local_cap_survives_updates_and_keeps_skill_in_sync(self):
        for scope, flags, key in (("global", [], "max_concurrent_threads_per_session"),
                                  ("project", ["--project", self.project], "max_threads")):
            with self.subTest(scope=scope):
                skill, config, _, _ = self.paths(scope)
                if scope == "project":
                    config.parent.mkdir()
                    config.write_text("[agents]\nmax_threads = 3\n")
                self.assertEqual(self.install(scope, "deep-work").returncode, 0)
                edited = config.read_text().replace(f"{key} = 6", f"{key} = 1 # mine")
                edited = edited.replace('model_reasoning_effort = "max"', 'model_reasoning_effort = "high"')
                config.write_text(edited)
                override = f"Local override: agents.{key} = 1"
                self.assertIn(override, self.run_setup(*flags, "--status").stdout)
                for options in ((), ("--workflow", "build-optimized"), ("--profile", "balanced"), ()):
                    result = self.run_setup(*flags, "--update", *options, "--yes")
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertIn("Keeping local concurrency cap 1", result.stdout)
                    self.assertIn(override, self.run_setup(*flags, "--status").stdout)
                    self.assertIn(f"{key} = 1 # mine", config.read_text())
                    policy = skill.read_text()
                    self.assertIn("Use up to 1 concurrent", policy)
                    for phase in ("mapping", "exploration", "diagnosis", "pre-build", "independent review"):
                        self.assertIn(f"1 for {phase}", policy)
                    self.assertIn("1 concurrent writers", policy)
                self.assertEqual(self.run_setup(*flags, "--uninstall", "--yes").returncode, 0)
                self.assertEqual(tomllib.loads(config.read_text()),
                                 {"agents": {key: 1}, "model_reasoning_effort": "high"})

    def test_explicit_scale_overrides_edited_cap_and_saves_it_for_uninstall(self):
        key = "max_concurrent_threads_per_session"
        self.assertEqual(self.install(profile="deep-work").returncode, 0)
        skill, config, _, _ = self.paths()
        config.write_text(config.read_text().replace(f"{key} = 6", f"{key} = 4 # local"))
        for scale, expected in (("s1", 4), ("s2", 8), ("s3", 12), ("profile", 6)):
            result = self.run_setup("--update", "--scale", scale, "--yes")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(tomllib.loads(config.read_text())["agents"][key], expected)
            self.assertIn(f"Use up to {expected} concurrent", skill.read_text())
            self.assertNotIn("Local override: agents.", self.run_setup("--status").stdout)
        self.assertEqual(self.run_setup("--uninstall", "--yes").returncode, 0)
        self.assertEqual(tomllib.loads(config.read_text()), {"agents": {key: 4}})
        self.assertIn("# local", config.read_text())

    def test_reselect_scale_explicitly_or_keep_local_cap_with_enter(self):
        key = "max_concurrent_threads_per_session"
        self.assertEqual(self.run_setup("--scale", "s2", "--yes").returncode, 0)
        skill, config, _, _ = self.paths()
        config.write_text(config.read_text().replace(f"{key} = 8", f"{key} = 5"))
        for answer, expected in (("", 5), ("s2", 8)):
            result = subprocess.run([sys.executable, INSTALLER, "--update", "--configure"],
                                    input=answer + "\n\ny\n", env=self.env, check=False,
                                    text=True, capture_output=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(tomllib.loads(config.read_text())["agents"][key], expected)
            self.assertIn(f"Use up to {expected} concurrent", skill.read_text())
        self.assertEqual(self.run_setup("--uninstall", "--yes").returncode, 0)
        self.assertEqual(tomllib.loads(config.read_text()), {"agents": {key: 5}})

    def test_invalid_caps_and_unrelated_conflicts_leave_installation_untouched(self):
        self.assertEqual(self.install().returncode, 0)
        skill, config, _, _ = self.paths()
        receipt = self.codex_home / "astra-orchestrator/global.json"
        original = config.read_text()
        snapshot = (receipt.read_bytes(), skill.read_bytes())
        key = "max_concurrent_threads_per_session"
        for value in ("", "0", "-1", "true", "1.0", '"4"', "7"):
            with self.subTest(value=value):
                edited = original.replace(f"{key} = 4", f"{key} = {value}" if value else "")
                if value == "7":
                    edited = edited.replace("enabled = true", "enabled = false")
                config.write_text(edited)
                for action in (("--update", "--scale", "s1"), ("--uninstall",)):
                    result = self.run_setup(*action, "--yes")
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("Restore conflict", result.stderr)
                    self.assertEqual(config.read_text(), edited)
                    self.assertEqual((receipt.read_bytes(), skill.read_bytes()), snapshot)

    def test_v3_scale_workflow_update_preserves_model_override_and_reverts(self):
        for scope, flags in (("global", []), ("project", ["--project", self.project])):
            with self.subTest(scope=scope):
                skill, config, agents, _ = self.paths(scope)
                helper = skill.parent / "scripts/board.py"
                config.parent.mkdir(exist_ok=True)
                config.write_text('[agents]\nmax_threads = 3\n')
                result = self.run_setup(*flags, "--profile", "10", "--scale", "S1",
                                        "--workflow", "build-optimized", "--yes")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(tomllib.loads(config.read_text())["agents"]["max_threads"], 4)
                self.assertIn("Build Optimized", skill.read_text())
                self.assertEqual(helper.read_bytes(), (ROOT / "templates/board.py").read_bytes())
                worker = (agents / "worker.toml").read_bytes()
                config.write_text(config.read_text().replace('model_reasoning_effort = "max"',
                                                              'model_reasoning_effort = "high"'))
                for change in [("--scale", "s2"), (), ("--workflow", "fast")]:
                    result = self.run_setup(*flags, "--update", "--yes", *change)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    current = tomllib.loads(config.read_text())
                    self.assertEqual(current["agents"]["max_threads"], 8)
                    self.assertEqual(current["model_reasoning_effort"], "high")
                    self.assertIn("up to 8 concurrent", skill.read_text())
                    self.assertIn("Build Optimized" if "--workflow" not in change else "Fast workflow",
                                  skill.read_text())
                    self.assertEqual(worker, (agents / "worker.toml").read_bytes())
                config.write_text(config.read_text() + "\n# Unrelated note\n")
                status = self.run_setup(*flags, "--status").stdout
                for field in ("Scale: s2", "Workflow: fast", "Configured cap: 8",
                              "Local override: model_reasoning_effort = high"):
                    self.assertIn(field, status)
                self.assertEqual(self.run_setup(*flags, "--update", "--yes", "--profile", "economy").returncode, 0)
                self.assertEqual(tomllib.loads(config.read_text())["agents"]["max_threads"], 8)
                self.assertEqual(self.run_setup(*flags, "--update", "--yes", "--scale", "profile").returncode, 0)
                self.assertEqual(tomllib.loads(config.read_text())["agents"]["max_threads"], 2)
                self.assertEqual(self.run_setup(*flags, "--uninstall", "--yes").returncode, 0)
                self.assertFalse(helper.exists())
                self.assertEqual(tomllib.loads(config.read_text()),
                                 {"agents": {"max_threads": 3}, "model_reasoning_effort": "high"})

    def test_legacy_receipt_upgrade_and_helper_conflicts(self):
        self.assertEqual(self.install(profile="deep-work").returncode, 0)
        skill, config, _, _ = self.paths()
        board = skill.parent / "scripts/board.py"
        receipt = self.codex_home / "astra-orchestrator/global.json"
        legacy = json.loads(receipt.read_bytes())
        for key in ("scale", "workflow"):
            del legacy[key]
        del legacy["files"]["board"]
        receipt.write_text(json.dumps(legacy))
        before = receipt.read_bytes()
        board.write_bytes(b"unmanaged")
        self.assertNotEqual(self.run_setup("--update", "--yes").returncode, 0)
        self.assertEqual(receipt.read_bytes(), before)
        self.assertEqual(board.read_bytes(), b"unmanaged")
        board.unlink()
        result = self.run_setup("--update", "--yes")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(tomllib.loads(config.read_text())["agents"]["max_concurrent_threads_per_session"], 6)
        self.assertEqual(json.loads(receipt.read_bytes())["workflow"], "adaptive")
        original = board.read_bytes()
        board.write_bytes(original + b"\n# custom\n")
        snapshot = (skill.read_bytes(), config.read_bytes(), receipt.read_bytes())
        self.assertNotEqual(self.run_setup("--update", "--scale", "s3", "--yes").returncode, 0)
        self.assertEqual((skill.read_bytes(), config.read_bytes(), receipt.read_bytes()), snapshot)
        board.write_bytes(original)
        self.assertEqual(self.run_setup("--uninstall", "--yes").returncode, 0)
        self.assertFalse(board.exists())

    def test_configure_interactive_with_redirected_input(self):
        result = subprocess.run([sys.executable, INSTALLER, "--configure"], env=self.env, check=False,
                                input="10\nbad\n3\n4\n\n\n\n", text=True, capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        skill, config, _, _ = self.paths()
        self.assertIn("Build Optimized", skill.read_text())
        self.assertEqual(tomllib.loads(config.read_text())["agents"]["max_concurrent_threads_per_session"], 12)

    def test_instructions_only_have_no_effective_scale_or_workflow(self):
        result = subprocess.run([sys.executable, INSTALLER, "--profile", "balanced"], env=self.env, check=False,
                                input="n\nn\ny\n", text=True, capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        receipt = self.codex_home / "astra-orchestrator/global.json"
        before = receipt.read_bytes()
        for option in (("--scale", "s3"), ("--workflow", "fast")):
            self.assertNotEqual(self.run_setup("--update", *option, "--yes").returncode, 0)
        self.assertEqual(before, receipt.read_bytes())
        status = self.run_setup("--status")
        self.assertNotIn("Scale:", status.stdout)
        self.assertNotIn("Workflow:", status.stdout)

    def test_reject_invalid_policy_before_writes(self):
        for options in (("--scale", "s4"), ("--workflow", "missing"), ("--status", "--scale", "s1"),
                        ("--uninstall", "--workflow", "fast"), ("--configure",)):
            result = self.run_setup(*options, "--yes")
            self.assertNotEqual(result.returncode, 0)
        self.assertFalse(any(self.base.rglob("SKILL.md")))

    def test_status_when_absent_and_update_requires_install(self):
        status = self.run_setup("--status")
        self.assertEqual(status.returncode, 0, status.stdout + status.stderr)
        self.assertIn("not installed", (status.stdout + status.stderr).lower())
        update = self.run_setup("--update", "--yes")
        self.assertNotEqual(update.returncode, 0)
        self.assertFalse(any(self.base.rglob("SKILL.md")))

    def test_installed_instructions_cover_first_delegation_and_status_questions(self):
        for scope in ("global", "project"):
            with self.subTest(scope=scope):
                result = self.install(scope)
                self.assertEqual(result.returncode, 0, result.stderr)
                skill, _, _, instructions = self.paths(scope)
                startup = instructions.read_text()
                self.assertIn("before the first delegation", startup)
                self.assertIn("A status question alone does not activate the skill", startup)
                policy = skill.read_text()
                self.assertIn("Before the first delegation", policy)
                self.assertIn("Status questions are read-only", policy)
                self.assertIn("Across context compaction or handoff", policy)
                self.assertIn('model="gpt-6-luna"` and `reasoning_effort="medium"', policy)

    def test_default_global_restores_custom_files_and_settings(self):
        skill, config, agents, instructions = self.paths()
        skill.parent.mkdir(parents=True)
        agents.mkdir()
        originals = {
            config: b'# user settings\r\nmodel = "mine"\r\napproval_policy = "never"\r\n[agents]\r\nmax_threads = 2',
            agents / "worker.toml": b"previous worker",
            skill: b"previous skill",
            instructions: b"Personal instructions",
        }
        for path, data in originals.items():
            path.write_bytes(data)
        result = self.run_setup("--yes")
        self.assertEqual(result.returncode, 0, result.stderr)
        doc = tomllib.loads(config.read_text())
        self.assertEqual(doc["model"], "gpt-6.3-astra")
        self.assertEqual(doc["approval_policy"], "never")
        self.assertNotIn("sandbox_mode", doc)
        self.assertEqual(doc["agents"]["max_threads"], 4)
        self.assertEqual(self.run_setup("--update", "--profile", "economy", "--yes").returncode, 0)
        self.assertEqual(self.run_setup("--uninstall", "--yes").returncode, 0)
        for path, data in originals.items():
            self.assertEqual(path.read_bytes(), data)
        self.assertIn("not installed", self.run_setup("--status").stdout.lower())
        self.assertEqual(self.run_setup("--uninstall", "--yes").returncode, 0)
        self.assertEqual(skill.read_bytes(), originals[skill])

    def test_reject_conflicting_options_and_unmanaged_removal(self):
        for options in (("--project", self.project, "--global"), ("--status", "--uninstall"),
                        ("--uninstall", "--profile", "sol"), ("--profile", "bad-profile")):
            result = self.run_setup(*options, "--yes")
            self.assertNotEqual(result.returncode, 0)
        self.assertFalse(any(self.base.rglob("SKILL.md")))

    def test_case_alias_shares_one_receipt_on_case_insensitive_filesystems(self):
        alias = self.project.with_name(self.project.name.upper())
        if not alias.exists():
            self.skipTest("Case-sensitive filesystem")
        self.assertEqual(self.install("project").returncode, 0)
        result = self.run_setup("--project", alias, "--status")
        self.assertIn("balanced", result.stdout)
        self.assertNotEqual(self.run_setup("--project", self.home.with_name("HOME"), "--yes").returncode, 0)

    @unittest.skipIf(os.name == "nt", "Symlinks may require elevated privileges")
    def test_refuse_managed_directory_symlink_before_install(self):
        external = self.base / "external"
        external.mkdir()
        (self.project / ".agents").symlink_to(external, target_is_directory=True)
        result = self.install("project")
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.project / ".codex").exists())
        self.assertEqual(list(external.iterdir()), [])

    def test_global_and_project_scopes_are_isolated(self):
        result = self.install("global", "balanced")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assert_installed("global")
        global_paths = self.paths("global")
        global_snapshot = {path: path.read_bytes() for path in global_paths if path.is_file()}
        global_agent_snapshot = {path: path.read_bytes() for path in global_paths[2].glob("*")}
        project_paths = self.paths("project")
        self.assertFalse(any(path.exists() for path in project_paths))

        result = self.install("project", "economy")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assert_installed("project")
        global_paths = self.paths("global")
        self.assertTrue(global_paths[0].is_file())
        self.assertTrue(global_paths[1].is_file())
        self.assertTrue(global_paths[2].is_dir())
        self.assertTrue(global_paths[3].is_file())
        self.assertEqual({path: path.read_bytes() for path in global_snapshot}, global_snapshot)
        self.assertEqual({path: path.read_bytes() for path in global_agent_snapshot}, global_agent_snapshot)

    def test_profile_is_retained_by_update_and_changes_only_when_requested(self):
        result = self.install("project", "economy")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        skill, config, _, _ = self.paths("project")
        economy = config.read_bytes()

        result = self.run_setup("--project", self.project, "--update", "--yes")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(config.read_bytes(), economy)
        status = self.run_setup("--project", self.project, "--status")
        self.assertEqual(status.returncode, 0, status.stdout + status.stderr)
        self.assertIn("economy", (status.stdout + status.stderr).lower())

        result = self.run_setup("--project", self.project, "--update", "--profile", "performance", "--yes")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertNotEqual(config.read_bytes(), economy)
        self.assertIn("performance", skill.read_text().lower())

    def test_update_preserves_unrelated_config_and_instruction_edits(self):
        result = self.install("project", "balanced")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        _, config, _, instructions = self.paths("project")
        config.write_text(config.read_text() + '\n[custom]\nkeep = "yes"\n')
        instructions.write_text(instructions.read_text() + "\nLocal note: keep this.\n")
        with_local_note = instructions.read_bytes()
        custom_file = self.project / ".codex/custom.txt"
        custom_file.write_text("user data")

        result = self.run_setup("--project", self.project, "--update", "--yes")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        parsed = tomllib.loads(config.read_text())
        self.assertEqual(parsed["custom"]["keep"], "yes")
        self.assertEqual(instructions.read_bytes(), with_local_note)
        self.assertEqual(custom_file.read_text(), "user data")
        result = self.run_setup("--project", self.project, "--uninstall", "--yes")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(tomllib.loads(config.read_text())["custom"]["keep"], "yes")
        self.assertIn("Local note: keep this.", instructions.read_text())

    def test_local_root_effort_survives_updates_and_uninstall(self):
        for scope, flags in (("global", []), ("project", ["--project", self.project])):
            with self.subTest(scope=scope):
                skill, config, _, _ = self.paths(scope)
                config.parent.mkdir(exist_ok=True)
                config.write_text('model = "mine"\nmodel_reasoning_effort = "low"\n')
                self.assertEqual(self.install(scope).returncode, 0)
                edited = config.read_bytes().replace(
                    b'model_reasoning_effort = "medium"', b'model_reasoning_effort = "high" # local'
                )
                config.write_bytes(edited)
                saved_skill = skill.read_bytes()
                skill.unlink()
                for _ in range(2):
                    update = self.run_setup(*flags, "--update", "--yes")
                    self.assertEqual(update.returncode, 0, update.stderr)
                    self.assertIn("Keeping local model_reasoning_effort", update.stdout)
                    self.assertEqual(config.read_bytes(), edited)
                    self.assertEqual(skill.read_bytes(), saved_skill)
                self.assertIn("Local override: model_reasoning_effort",
                              self.run_setup(*flags, "--status").stdout)
                config.write_bytes(edited + b'\n[custom]\nkeep = true\n')
                result = self.run_setup(*flags, "--uninstall", "--yes")
                self.assertEqual(result.returncode, 0, result.stderr)
                restored = tomllib.loads(config.read_text())
                self.assertEqual(restored, {"model": "mine", "model_reasoning_effort": "high",
                                           "custom": {"keep": True}})
                self.assertIn("# local", config.read_text())

    def test_profile_switch_uses_new_effort_and_saves_local_choice_for_uninstall(self):
        self.assertEqual(self.install().returncode, 0)
        _, config, _, _ = self.paths()
        config.write_text(config.read_text().replace('model_reasoning_effort = "medium"',
                                                     'model_reasoning_effort = "low"'))
        result = self.run_setup("--update", "--profile", "performance", "--yes")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(tomllib.loads(config.read_text())["model_reasoning_effort"], "high")
        self.assertEqual(self.run_setup("--uninstall", "--yes").returncode, 0)
        self.assertEqual(tomllib.loads(config.read_text()), {"model_reasoning_effort": "low"})

    def test_local_effort_does_not_bypass_other_conflicts(self):
        self.assertEqual(self.install().returncode, 0)
        _, config, _, _ = self.paths()
        installed = config.read_bytes()
        receipt = self.codex_home / "astra-orchestrator/global.json"
        backup = receipt.read_bytes()
        for replacement in (b'', b'model_reasoning_effort = 3',
                            b'model_reasoning_effort = "high"'):
            edited = installed.replace(b'model_reasoning_effort = "medium"', replacement)
            if b'"high"' in replacement:
                edited = edited.replace(b'enabled = true', b'enabled = false')
            config.write_bytes(edited)
            result = self.run_setup("--update", "--yes")
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("conflict", result.stderr.lower())
            self.assertEqual(config.read_bytes(), edited)
            self.assertEqual(receipt.read_bytes(), backup)

    def test_uninstall_restores_preexisting_files_after_repeated_updates(self):
        config = self.project / ".codex/config.toml"
        instructions = self.project / "AGENTS.md"
        config.parent.mkdir(parents=True)
        original_config = '[custom]\nkeep = "original"\n'
        original_instructions = "My repository instructions.\n"
        config.write_text(original_config)
        instructions.write_text(original_instructions)

        result = self.install("project", "balanced")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        for profile in ("economy", "performance", "balanced"):
            result = self.run_setup("--project", self.project, "--update", "--profile", profile, "--yes")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        result = self.run_setup("--project", self.project, "--uninstall", "--yes")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(config.read_text(), original_config)
        self.assertEqual(instructions.read_text(), original_instructions)
        self.assertFalse((self.project / ".agents/skills/astra-orchestrator/SKILL.md").exists())

    def test_modified_managed_worker_blocks_update_and_uninstall_then_retry_works(self):
        result = self.install("project", "balanced")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        worker = self.project / ".codex/agents/worker.toml"
        original = worker.read_bytes()
        edited = original + b"\n# local edit\n"
        worker.write_bytes(edited)

        for args in (("--update",), ("--uninstall",)):
            result = self.run_setup("--project", self.project, *args, "--yes")
            self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertEqual(worker.read_bytes(), edited)

        worker.write_bytes(original)
        result = self.run_setup("--project", self.project, "--update", "--yes")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        result = self.run_setup("--project", self.project, "--uninstall", "--yes")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_managed_config_key_edit_blocks_update_and_uninstall(self):
        result = self.install("project", "balanced")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        _, config, _, _ = self.paths("project")
        original = config.read_text()
        edited = original.replace('model = "gpt-6.3-astra"', 'model = "user-selected-model"', 1)
        self.assertNotEqual(edited, original, "fixture must edit a key owned by the installer")
        config.write_text(edited)

        for args in (("--update",), ("--uninstall",)):
            result = self.run_setup("--project", self.project, *args, "--yes")
            self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertEqual(config.read_text(), edited)

        config.write_text(original)
        result = self.run_setup("--project", self.project, "--update", "--yes")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    @unittest.skipIf(os.name == "nt", "Creating symlinks may require elevated privileges on Windows")
    def test_symlink_and_unrelated_files_are_not_followed_or_removed(self):
        result = self.install("project", "balanced")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        victim = self.base / "outside.txt"
        victim.write_text("safe")
        linked = self.project / ".codex/linked.txt"
        linked.symlink_to(victim)
        unrelated = self.project / ".codex/unmanaged.txt"
        unrelated.write_text("keep")

        result = self.run_setup("--project", self.project, "--update", "--yes")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        result = self.run_setup("--project", self.project, "--uninstall", "--yes")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(victim.read_text(), "safe")
        self.assertTrue(linked.is_symlink())
        self.assertEqual(unrelated.read_text(), "keep")


if __name__ == "__main__":
    unittest.main()
