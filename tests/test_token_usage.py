import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from scripts.token_usage import analyze_thread, build_comparison, collect_sessions, thread_labels, thread_role

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "token_usage.py"
STRING_ROLES = ("review", "compact", "memory_consolidation")


class ThreadRoleTests(unittest.TestCase):
    def test_missing_thread_id_is_reported_as_unknown(self):
        self.assertEqual(thread_labels([None, "worker"]), {None: "unknown", "worker": "worker"})

    def test_simultaneous_siblings_have_distinct_labels(self):
        labels = thread_labels(["01a079f5-one", "01a079f5-two", "01a079fa-three"])
        self.assertNotEqual(labels["01a079f5-one"], labels["01a079f5-two"])
        self.assertEqual(labels["01a079fa-three"], "01a079fa")

    def test_string_subagent_sources(self):
        for role in STRING_ROLES:
            with self.subTest(role=role):
                self.assertEqual(thread_role({"source": {"subagent": role}}), (role, ""))

    def test_existing_source_shapes(self):
        cases = [
            ({"id": "root", "session_id": "root", "source": "cli"}, ("root", "")),
            (
                {
                    "source": {
                        "subagent": {
                            "thread_spawn": {
                                "agent_role": "worker",
                                "agent_nickname": "Luna",
                            }
                        }
                    }
                },
                ("worker", "Luna"),
            ),
            ({"source": {"subagent": {"other": "guardian"}}}, ("guardian", "")),
            (
                {"id": "child", "source": "cli", "thread_source": "guardian_review"},
                ("guardian_review", ""),
            ),
        ]
        for meta, expected in cases:
            with self.subTest(meta=meta):
                self.assertEqual(thread_role(meta), expected)


class TokenUsageCliTests(unittest.TestCase):
    def test_context_transitions_do_not_reuse_effort_across_models(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "rollout-root.jsonl"
            meta = {"id": "root", "session_id": "root", "source": "cli"}
            records = [
                {"type": "turn_context", "timestamp": "2026-09-09T12:00:00Z", "payload": {"model": "model-a", "effort": "medium"}},
                {"type": "turn_context", "timestamp": "2026-09-09T12:01:00Z", "payload": {"model": "model-b"}},
                {"type": "turn_context", "timestamp": "2026-09-09T12:02:00Z", "payload": {"model": "model-b", "effort": "high"}},
                {"type": "turn_context", "timestamp": "2026-09-09T12:03:00Z", "payload": {"model": "model-a", "effort": "medium"}},
            ]
            path.write_text("\n".join(json.dumps(record) for record in records), encoding="utf-8")

            report = analyze_thread(path, meta)

        self.assertEqual(
            [(item["model"], item["effort"]) for item in report["context_transitions"]],
            [("model-a", "medium"), ("model-b", None), ("model-b", "high"), ("model-a", "medium")],
        )
        self.assertEqual(report["effort"], "medium")

    def test_child_context_does_not_inherit_parent_effort(self):
        with tempfile.TemporaryDirectory() as directory:
            parent_path = Path(directory) / "parent.jsonl"
            child_path = Path(directory) / "child.jsonl"
            parent_path.write_text(json.dumps({
                "type": "turn_context", "payload": {"model": "model-a", "effort": "medium"}
            }), encoding="utf-8")
            child_path.write_text(json.dumps({
                "type": "turn_context", "payload": {"model": "model-a"}
            }), encoding="utf-8")

            parent = analyze_thread(parent_path, {"id": "root", "session_id": "root", "source": "cli"})
            child = analyze_thread(child_path, {
                "id": "child", "session_id": "root",
                "source": {"subagent": {"thread_spawn": {"agent_role": "worker"}}},
            })

        self.assertEqual(parent["effort"], "medium")
        self.assertIsNone(child["effort"])
        self.assertEqual(child["context_transitions"][0]["effort"], None)

    def test_report_distinguishes_requested_names_from_observed_settings(self):
        with tempfile.TemporaryDirectory() as directory:
            sessions = Path(directory) / "sessions"
            sessions.mkdir()
            for role, contexts in (
                ("root", [("gpt-6.3-astra", "medium")]),
                ("worker", [("gpt-6-luna", "high"), ("gpt-6-luna", "medium"),
                            ("gpt-6-luna", "medium"), ("gpt-6-luna", None)]),
                ("explorer", []),
            ):
                records = [{"type": "session_meta", "payload": {
                    "id": role, "session_id": "root",
                    "source": "cli" if role == "root" else {"subagent": role},
                }}]
                for model, effort in contexts:
                    records.append({"type": "turn_context", "payload": {"model": model, "effort": effort}})
                (sessions / f"rollout-{role}.jsonl").write_text(
                    "\n".join(json.dumps(item) for item in records), encoding="utf-8"
                )
            command = [sys.executable, str(SCRIPT), "--root", "root"]
            env = dict(os.environ, CODEX_HOME=directory)
            markdown = subprocess.check_output(command, text=True, env=env)
            self.assertIn("gpt-6-luna / high -> gpt-6-luna / medium -> gpt-6-luna / unknown effort", markdown)
            self.assertIn("explorer (`explorer`) no turn_context recorded", markdown)
            report = json.loads(subprocess.check_output([*command, "--format", "json"], env=env))
            worker = next(t for t in report["threads"] if t["role"] == "worker")
            self.assertEqual(len(worker["context_transitions"]), 3)
            self.assertIsNone(worker["effort"])

    def run_cli(self, *args):
        with tempfile.TemporaryDirectory() as directory:
            for index, role in enumerate(("root", *STRING_ROLES)):
                source = "cli" if role == "root" else {"subagent": role}
                records = [
                    {
                        "type": "session_meta",
                        "payload": {
                            "id": role,
                            "session_id": "root",
                            "source": source,
                            "timestamp": "2026-09-09T12:00:00Z",
                            "cwd": "/example",
                        },
                    },
                    {"type": "turn_context", "payload": {"model": "test-model"}},
                    {
                        "type": "token_usage_record",
                        "payload": {
                            "usage": {"input_tokens": 90, "output_tokens": 10, "total_tokens": 100},
                        },
                    },
                ]
                path = Path(directory) / f"rollout-{index}.jsonl"
                path.write_text(
                    "\n".join(json.dumps(record) for record in records), encoding="utf-8"
                )
            result = subprocess.run(
                [sys.executable, str(SCRIPT), "--sessions-dir", directory, *args],
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def test_list_counts_string_subagent_sources(self):
        output = self.run_cli("--list")
        self.assertRegex(output, r"root\s+3\s+/example")

    def test_latest_renders_string_subagent_roles(self):
        output = self.run_cli("--latest")
        self.assertIn("4 (4 counted, 0 auto-review skipped)", output)
        for role in STRING_ROLES:
            self.assertIn(f"| {role} | test-model", output)

    def test_root_json_preserves_roles_and_usage(self):
        report = json.loads(self.run_cli("--root", "root", "--format", "json"))
        self.assertEqual({thread["role"] for thread in report["threads"]}, {"root", *STRING_ROLES})
        self.assertEqual(
            sum(thread["per_model"]["test-model"]["total_tokens"] for thread in report["threads"]),
            400,
        )

    def write_rollout(self, directory, session_id, role, started, ended, usage):
        thread_id = session_id if role == "root" else f"{session_id}-{role}"
        source = "cli" if role == "root" else {
            "subagent": {"thread_spawn": {"agent_role": role}}
        }
        model = "gpt-6.3-astra" if role == "root" else "gpt-6-luna"
        records = [
            {
                "type": "session_meta",
                "payload": {
                    "id": thread_id,
                    "session_id": session_id,
                    "source": source,
                    "timestamp": started,
                    "cwd": "/benchmark",
                },
            },
            {"type": "turn_context", "timestamp": started, "payload": {"model": model, "effort": "medium"}},
        ]
        if usage is not None:
            records.append({"type": "token_usage_record", "timestamp": ended, "payload": {"usage": usage}})
        path = Path(directory) / f"rollout-{thread_id}.jsonl"
        path.write_text("\n".join(json.dumps(record) for record in records), encoding="utf-8")

    def make_session(self, directory, session_id, start, duration_seconds, root_usage, agent_usage=None):
        start_dt = datetime.fromisoformat(start.replace("Z", "+00:00"))
        end_dt = start_dt + timedelta(seconds=duration_seconds)
        end = end_dt.isoformat().replace("+00:00", "Z")
        self.write_rollout(directory, session_id, "root", start, end, root_usage)
        if agent_usage is not None:
            agent_start = (start_dt + timedelta(seconds=10)).isoformat().replace("+00:00", "Z")
            agent_end = (start_dt + timedelta(seconds=30)).isoformat().replace("+00:00", "Z")
            self.write_rollout(directory, session_id, "worker", agent_start, agent_end, agent_usage)

    def test_compare_aggregates_runs_and_keeps_unknown_outcomes_unknown(self):
        with tempfile.TemporaryDirectory() as directory:
            self.make_session(
                directory,
                "balanced-one",
                "2026-09-09T12:00:00Z",
                60,
                {"input_tokens": 100, "cached_input_tokens": 20, "output_tokens": 10, "reasoning_output_tokens": 4},
                {"input_tokens": 50, "cached_input_tokens": 10, "output_tokens": 6, "reasoning_output_tokens": 2},
            )
            self.make_session(
                directory,
                "balanced-two",
                "2026-09-09T13:00:00Z",
                120,
                {"input_tokens": 200, "cached_input_tokens": 50, "output_tokens": 20, "reasoning_output_tokens": 5},
            )
            self.make_session(
                directory,
                "deep-one",
                "2026-09-09T14:00:00Z",
                30,
                {"input_tokens": 40, "cached_input_tokens": 5, "output_tokens": 4, "reasoning_output_tokens": 1},
            )
            manifest_path = Path(directory) / "benchmark.json"
            manifest_path.write_text(json.dumps({"runs": [
                {
                    "profile": "balanced",
                    "task": "invoice-export",
                    "session_id": "balanced-one",
                    "completed": True,
                    "tests_passed": True,
                    "escalated": False,
                },
                {
                    "profile": "balanced",
                    "task": "invoice-export",
                    "session_id": "balanced-two",
                    "completed": True,
                    "tests_passed": None,
                    "escalated": True,
                },
                {"profile": "deep|work\nprofile", "session_id": "deep-one"},
            ]}), encoding="utf-8")

            result = subprocess.run(
                [sys.executable, str(SCRIPT), "--sessions-dir", directory, "--compare", str(manifest_path), "--format", "json"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            report = json.loads(result.stdout)

            balanced = report["profiles"][0]
            self.assertEqual(balanced["profile"], "balanced")
            self.assertEqual(balanced["run_count"], 2)
            self.assertEqual(balanced["usage"]["totals"], {
                "uncached_input_tokens": 270,
                "cached_input_tokens": 80,
                "output_tokens": 36,
                "reasoning_output_tokens": 11,
            })
            self.assertEqual(balanced["usage"]["averages_per_known_run"]["uncached_input_tokens"], 135)
            self.assertEqual(balanced["wall_time_seconds"]["average"], 90)
            self.assertEqual(balanced["agent_count"]["average"], 0.5)
            self.assertEqual(balanced["outcomes"]["completion"]["rate"], 1.0)
            self.assertEqual(balanced["outcomes"]["test_pass"]["unknown_runs"], 1)
            self.assertEqual(balanced["outcomes"]["escalation"]["rate"], 0.5)

            deep = report["profiles"][1]
            self.assertIsNone(deep["outcomes"]["completion"]["rate"])
            self.assertEqual(deep["outcomes"]["completion"]["unknown_runs"], 1)

            markdown = subprocess.run(
                [sys.executable, str(SCRIPT), "--sessions-dir", directory, "--compare", str(manifest_path)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(markdown.returncode, 0, markdown.stderr)
            self.assertIn("135 / 270", markdown.stdout)
            self.assertIn("1/1 (100%; 1 unknown)", markdown.stdout)
            self.assertIn("balanced-one", markdown.stdout)
            self.assertIn("deep\\|work<br>profile", markdown.stdout)

    def test_compare_marks_missing_agent_usage_as_partial(self):
        with tempfile.TemporaryDirectory() as directory:
            start = "2026-09-09T15:00:00Z"
            start_dt = datetime.fromisoformat(start.replace("Z", "+00:00"))
            root_end = (start_dt + timedelta(seconds=60)).isoformat().replace("+00:00", "Z")
            agent_start = (start_dt + timedelta(seconds=10)).isoformat().replace("+00:00", "Z")
            self.write_rollout(
                directory,
                "partial-one",
                "root",
                start,
                root_end,
                {"input_tokens": 100, "cached_input_tokens": 20, "output_tokens": 10, "reasoning_output_tokens": 4},
            )
            self.write_rollout(directory, "partial-one", "worker", agent_start, root_end, None)
            manifest_path = Path(directory) / "benchmark.json"
            manifest_path.write_text(json.dumps({"runs": [
                {"profile": "partial", "session_id": "partial-one"}
            ]}), encoding="utf-8")

            result = subprocess.run(
                [sys.executable, str(SCRIPT), "--sessions-dir", directory, "--compare", str(manifest_path), "--format", "json"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            profile = json.loads(result.stdout)["profiles"][0]
            run = profile["runs"][0]
            self.assertEqual(run["usage_status"], "partial")
            self.assertEqual(run["usage_missing_threads"][0]["role"], "worker")
            self.assertEqual(profile["usage"]["known_runs"], 0)
            self.assertEqual(profile["usage"]["partial_runs"], 1)
            self.assertIsNone(profile["usage"]["averages_per_known_run"]["uncached_input_tokens"])

    def test_compare_rejects_duplicate_sessions_and_missing_root(self):
        with tempfile.TemporaryDirectory() as directory:
            start = "2026-09-09T12:00:00Z"
            self.make_session(directory, "session-1", start, 30, {"input_tokens": 5})
            self.write_rollout(directory, "orphan", "worker", start, start, {"input_tokens": 2})
            sessions = collect_sessions(Path(directory), None)
            run = dict(profile="balanced", session_id="session", task=None,
                       completed=None, tests_passed=None, escalated=None)
            with self.assertRaisesRegex(ValueError, "more than once"):
                build_comparison([run, dict(run, session_id="session-1")], sessions, False)
            with self.assertRaisesRegex(ValueError, "root rollout"):
                build_comparison([dict(run, session_id="orphan")], sessions, False)

    def test_empty_usage_and_guardian_accounting(self):
        with tempfile.TemporaryDirectory() as directory:
            start = "2026-09-09T12:00:00Z"
            self.make_session(directory, "sample", start, 30, {})
            self.write_rollout(directory, "sample", "guardian", start, start, {"input_tokens": 5})
            sessions = collect_sessions(Path(directory), None)
            run = dict(profile="balanced", session_id="sample", task=None,
                       completed=None, tests_passed=None, escalated=None)
            summary = build_comparison([run], sessions, False)["profiles"][0]
            self.assertEqual(summary["usage"]["unknown_runs"], 1)
            included = build_comparison([run], sessions, True)["profiles"][0]["runs"][0]
            self.assertEqual(included["agent_count"], 0)
            self.assertEqual(included["usage_status"], "partial")
            self.assertEqual(included["uncached_input_tokens"], 5)

    def test_compare_rejects_non_boolean_outcome_values(self):
        with tempfile.TemporaryDirectory() as directory:
            manifest_path = Path(directory) / "benchmark.json"
            manifest_path.write_text(json.dumps({"runs": [
                {"profile": "economy", "session_id": "abc", "completed": "yes"}
            ]}), encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(SCRIPT), "--sessions-dir", directory, "--compare", str(manifest_path)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(result.returncode, 2)
            self.assertIn("completed' must be true, false, or null", result.stderr)

    def test_compare_separates_scale_and_workflow_and_aggregates_build_metrics(self):
        with tempfile.TemporaryDirectory() as directory:
            for session_id in ("profile-fast", "s1-fast", "s1-build"):
                self.make_session(directory, session_id, "2026-09-09T12:00:00Z", 30, {"input_tokens": 10})
            entries = [
                {"profile": "balanced", "scale": "profile", "workflow": "fast", "session_id": "profile-fast",
                 "first_pass_compilation_success": True, "interrupted_build_minutes": 2,
                 "fixes_per_completed_validation_cycle": 1.5, "validation_cycles_per_resolved_defect": 2},
                {"profile": "balanced", "scale": "s1", "workflow": "fast", "session_id": "s1-fast",
                 "first_pass_compilation_success": None, "interrupted_build_minutes": None},
                {"profile": "balanced", "scale": "s1", "workflow": "build-optimized", "session_id": "s1-build",
                 "first_pass_compilation_success": False, "interrupted_build_minutes": 8},
            ]
            manifest = Path(directory) / "benchmark.json"
            manifest.write_text(json.dumps({"runs": entries}), encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(SCRIPT), "--sessions-dir", directory, "--compare", str(manifest), "--format", "json"],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            groups = json.loads(result.stdout)["profiles"]
            self.assertEqual([(g["scale"], g["workflow"]) for g in groups], [
                ("profile", "fast"), ("s1", "fast"), ("s1", "build-optimized")
            ])
            self.assertEqual(groups[0]["outcomes"]["first_pass_compilation_success"]["rate"], 1.0)
            self.assertEqual(groups[0]["build_metrics"]["interrupted_build_minutes"]["average"], 2)
            self.assertEqual(groups[0]["build_metrics"]["validation_cycles_per_resolved_defect"]["average"], 2)
            self.assertEqual(groups[1]["outcomes"]["first_pass_compilation_success"]["unknown_runs"], 1)
            self.assertEqual(groups[1]["build_metrics"]["interrupted_build_minutes"]["unknown_runs"], 1)
            markdown = subprocess.run(
                [sys.executable, str(SCRIPT), "--sessions-dir", directory, "--compare", str(manifest)],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(markdown.returncode, 0, markdown.stderr)
            self.assertIn("| balanced | profile | fast |", markdown.stdout)
            self.assertIn("First-pass compile", markdown.stdout)
            self.assertIn("balanced / s1 / build-optimized `s1-build`", markdown.stdout)

    def test_manifest_rejects_invalid_dimensions_and_build_metrics(self):
        cases = [
            ({"scale": "s4"}, "field 'scale'"),
            ({"workflow": "slow"}, "field 'workflow'"),
            ({"interrupted_build_minutes": -1}, "non-negative number"),
            ({"fixes_per_completed_validation_cycle": True}, "non-negative number"),
            ({"first_pass_compilation_success": "yes"}, "true, false, or null"),
        ]
        with tempfile.TemporaryDirectory() as directory:
            manifest = Path(directory) / "benchmark.json"
            for extra, expected in cases:
                with self.subTest(extra=extra):
                    manifest.write_text(json.dumps({"runs": [{"profile": "p", "session_id": "id", **extra}]}), encoding="utf-8")
                    result = subprocess.run(
                        [sys.executable, str(SCRIPT), "--sessions-dir", directory, "--compare", str(manifest)],
                        capture_output=True, text=True, check=False,
                    )
                    self.assertEqual(result.returncode, 2)
                    self.assertIn(expected, result.stderr)


if __name__ == "__main__":
    unittest.main()
