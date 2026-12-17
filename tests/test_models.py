import contextlib
import io
import json
import subprocess
import sys
import tomllib
import unittest
from unittest.mock import patch
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import check_models


def model(slug, *levels):
    return {"slug": slug, "supported_reasoning_levels": [{"effort": level} for level in levels]}


class ModelCheckTests(unittest.TestCase):
    def run_checker(self, models=None, error=None, args=()):
        result = subprocess.CompletedProcess([], 0, json.dumps({"models": models}))
        output = io.StringIO()
        with patch.object(sys, "argv", ["check_models.py", *args]), \
                patch.object(subprocess, "run", return_value=result, side_effect=error) as run, \
                contextlib.redirect_stderr(output), contextlib.redirect_stdout(output):
            code = check_models.main()
            self.assertEqual(run.call_args.args[0], ["codex", "debug", "models"])
            self.assertTrue(run.call_args.kwargs["timeout"])
        return code, output.getvalue()

    def test_required_models_and_efforts(self):
        luna = model("gpt-6-luna", "high", "max")
        astra = model("gpt-6.3-astra", "medium", "high")
        self.assertEqual(self.run_checker([luna, astra])[0], 0)
        self.assertIn("max reasoning", self.run_checker([model("gpt-6-luna", "high"), astra])[1])
        code, warning = self.run_checker([model("gpt-6.3-astra", "medium")])
        self.assertEqual(code, 1)
        self.assertIn("gpt-6-luna missing", warning)
        self.assertIn("high reasoning", warning)
        self.assertEqual(self.run_checker([luna, dict(astra, visibility="hide")])[0], 1)

    def test_unavailable_or_incompatible_cli(self):
        for error in [FileNotFoundError(), subprocess.TimeoutExpired("codex", 12), None]:
            self.assertEqual(self.run_checker(error=error)[0], 2)

    def test_preview_applies_a_worker_cap_without_changing_other_roles(self):
        catalog = [model("gpt-6-luna", "high", "medium", "low"), model("gpt-6.3-astra", "high", "medium")]
        for role, args, slug, effort, route in [
            ("worker", ["--cap", "medium"], "gpt-6-luna", "medium", "generic"),
            ("explorer", [], "gpt-6-luna", "high", "named"),
            ("reviewer", [], "gpt-6.3-astra", "high", "named"),
            ("reviewer", ["--cap", "medium"], "gpt-6.3-astra", "medium", "generic"),
        ]:
            with self.subTest(role=role, args=args):
                code, output = self.run_checker(catalog, args=["--role", role, *args])
                self.assertEqual(code, 0)
                plan = json.loads(output)
                self.assertEqual((plan["model"], plan["reasoning_effort"], plan["route"]),
                                 (slug, effort, route))

    def test_preview_never_inherits_from_an_available_root(self):
        for workers in ([], [model("gpt-6-luna", "high")],
                        [dict(model("gpt-6-luna", "medium"), visibility="hide")]):
            with self.subTest(workers=workers):
                code, output = self.run_checker(
                    [model("gpt-6.3-astra", "medium"), *workers],
                    args=["--role", "worker", "--cap", "medium"],
                )
                plan = json.loads(output)
                self.assertEqual(code, 1)
                self.assertEqual(plan["route"], "unavailable")
                self.assertEqual(plan["model"], "gpt-6-luna")
                self.assertIsNone(plan["reasoning_effort"])
                self.assertTrue(plan["problem"])

    def test_preview_skips_effort_gaps_and_never_promotes_a_lower_preset(self):
        catalog = [model("gpt-6-luna", "high", "low", "max")]
        for profile, cap, expected in [
            ("balanced", "medium", "low"),
            ("deep-work", "high", "high"),
            ("economy", "max", "low"),
        ]:
            with self.subTest(profile=profile, cap=cap):
                code, output = self.run_checker(catalog, args=[
                    "--role", "tester", "--profile", profile, "--cap", cap,
                ])
                self.assertEqual(code, 0)
                self.assertEqual(json.loads(output)["reasoning_effort"], expected)

    def test_all_profile_role_previews_match_installed_pins_and_candidate_order(self):
        levels = ["low", "medium", "high", "xhigh", "max"]
        for profile in check_models.load_profiles():
            folder = ROOT / "profiles" / profile.slug
            skill = (folder / "agents/skills/astra-orchestrator/SKILL.md").read_text()
            for role in check_models.ROLES:
                pin = tomllib.loads((folder / f"codex/agents/{role}.toml").read_text())
                slug, preferred = pin["model"], pin["model_reasoning_effort"]
                order = " > ".join(reversed(levels[:levels.index(preferred) + 1]))
                self.assertIn(f"`{slug}` at `{preferred}` | {order} |", skill)
                for cap in levels:
                    with self.subTest(profile=profile.slug, role=role, cap=cap):
                        plan = check_models.preview_role(profile, {"models": [model(slug, *levels)]}, role, cap)
                        self.assertEqual(plan["model"], slug)
                        self.assertEqual(plan["reasoning_effort"], min(preferred, cap, key=levels.index))
                        self.assertEqual(plan["route"], "named" if levels.index(preferred) <= levels.index(cap)
                                         else "generic")
