"""Contract between selected settings, installed instructions and generated pins."""

import sys
import tomllib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from orchestration import (
    SCALES,
    WORKFLOWS,
    render_components,
    resolve_scale,
    workflow_text,
)
from profile_data import ROLES, load_profiles


class OrchestrationTests(unittest.TestCase):
    def test_every_combination_preserves_pins_and_uses_exact_selected_policy(self):
        caps = {"s1": 4, "s2": 8, "s3": 12}
        self.assertEqual(set(SCALES), set(caps))
        self.assertEqual(set(WORKFLOWS), {"adaptive", "fast", "deep-investigation", "build-optimized"})
        for p in load_profiles():
            original = render_components(p)
            for scale, cap in {"profile": int(p.limit), **caps}.items():
                limits = resolve_scale(p, scale)
                self.assertEqual(limits.writers, min(cap, 4))
                self.assertTrue(
                    all(
                        0 < n <= cap
                        for n in (limits.mapping, limits.diagnosis, limits.validation, limits.review)
                    )
                )
                for workflow in WORKFLOWS:
                    with self.subTest(profile=p.slug, scale=scale, workflow=workflow):
                        files = render_components(p, scale, workflow)
                        config = tomllib.loads(files["config"])
                        self.assertEqual(config["agents"]["max_concurrent_threads_per_session"], cap)
                        self.assertEqual(
                            (config["model"], config["model_reasoning_effort"]), (p.root, p.effort)
                        )
                        for role in ROLES:
                            self.assertEqual(files[role], original[role])
                        skill = files["skill"]
                        self.assertIn(f"up to {cap} concurrent subagents", skill)
                        self.assertIn(f"Scale `{scale}`", skill)
                        self.assertIn(f"Workflow `{workflow}`", skill)
                        for key in WORKFLOWS:
                            part = (ROOT / "workflows" / f"{key}.md").read_text().strip()
                            expected = key == workflow or (
                                workflow == "build-optimized" and key == "deep-investigation"
                            )
                            self.assertEqual(skill.count(part), int(expected))

    def test_unknown_policy_cannot_read_a_file_as_a_workflow(self):
        with self.assertRaises(ValueError):
            workflow_text("../README")
        with self.assertRaises(ValueError):
            resolve_scale(load_profiles()[0], "s4")
