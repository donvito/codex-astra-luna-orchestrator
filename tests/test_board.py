import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "templates" / "board.py"


class BoardCliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name) / "project"
        self.root.mkdir()
        self.board = Path(self.tmp.name) / "task.sqlite"
        (self.root / "src.py").write_text("value = 1\n")

    def tearDown(self):
        self.tmp.cleanup()

    def cli(self, *args, ok=True):
        p = subprocess.run(
            [sys.executable, str(SCRIPT), "--board", str(self.board), *args],
            cwd=self.root,
            text=True,
            capture_output=True,
            check=False,
            timeout=20,
        )
        if ok and p.returncode:
            self.fail(f"command failed: {p.stderr}")
        if not ok and not p.returncode:
            self.fail(f"command unexpectedly succeeded: {args}")
        return p

    def init(self, cap=3):
        self.cli("init", "--root", str(self.root), "--max-active", str(cap))

    def add(self, task_id, kind, file=None, *extra):
        args = ["add", task_id, "--title", task_id, "--kind", kind]
        if file:
            args += ["--file", file]
        args += list(extra)
        self.cli(*args)

    def test_limits_ownership_runner_and_investigation_during_runner(self):
        self.init(cap=1)
        self.add("i1", "investigate", None, "--related", "i-follow")
        self.add("i2", "investigate")
        self.add("w1", "implement", "src.py")
        self.add("w2", "implement", "src.py")
        self.cli("runner", "acquire", "--owner", "root")
        self.cli("start", "i1", "--owner", "agent-a")
        self.cli("start", "i2", "--owner", "agent-b", ok=False)  # active cap
        self.cli("runner", "acquire", "--owner", "other", ok=False)
        self.cli("finish", "i1")
        self.cli("start", "i2", "--owner", "agent-b")
        self.cli("evidence", "i2", "inspected second area")
        self.cli("finish", "i2")
        self.cli("phase", "implement", ok=False)  # diagnostic runner still active
        self.cli("runner", "release", "--owner", "root")
        self.cli("phase", "implement", ok=False)  # requires evidence
        self.cli("evidence", "i1", "source confirms behavior")
        # Completed investigation can record later evidence; phase gate is then satisfied.
        self.cli("coverage", "i1", "--area", "callers", "--status", "gap", "--evidence", "missing")
        self.cli("phase", "implement", ok=False)
        self.cli("coverage", "i1", "--area", "callers", "--status", "covered", "--evidence", "checked")
        self.cli("phase", "implement")
        self.cli("start", "w1", "--owner", "writer-a")
        self.cli("start", "w2", "--owner", "writer-b", ok=False)
        self.cli("finish", "w1")

    def implementation(self, cap=4):
        self.init(cap=cap)
        self.add("trace", "investigate")
        self.cli("start", "trace", "--owner", "explorer")
        self.cli("evidence", "trace", "found duplicate")
        self.cli("finish", "trace")
        self.cli("phase", "implement")

    def test_writer_cap_and_file_ownership(self):
        self.implementation(cap=8)
        self.cli("add", "escape", "--kind", "implement", "--title", "escape", "--file", "../other", ok=False)
        self.cli("add", "blank", "--kind", "implement", "--title", "missing files", ok=False)
        self.add("w1", "implement", "src.py")
        self.add("w2", "implement", "./src.py")
        self.cli("start", "w1", "--owner", "writer-1")
        conflict = self.cli("start", "w2", "--owner", "writer-2", ok=False)
        self.assertIn("ownership conflict", conflict.stderr)
        for i in range(3, 7):
            self.add(f"w{i}", "implement", f"file{i}.py")
            result = self.cli("start", f"w{i}", "--owner", f"writer-{i}", ok=i < 6)
        self.assertIn("writer cap", result.stderr)
        self.cli("phase", "review", ok=False)
        self.assertIn("writer-1", self.cli("status", "--summary").stdout)
        self.assertNotIn("found duplicate", self.cli("status", "--summary").stdout)
        self.assertIn("found duplicate", self.cli("status", "--task", "trace").stdout)

    def reviewed_build(self):
        self.implementation(cap=2)
        self.add("w", "implement", "src.py")
        self.cli("start", "w", "--owner", "writer")
        self.cli("finish", "w")
        self.cli("phase", "review")
        self.add("r", "review")
        self.cli("start", "r", "--owner", "writer", ok=False)
        self.cli("start", "r", "--owner", "reviewer")
        (self.root / "src.py").write_text("changed during review")
        self.cli("finish", "r")
        self.cli("phase", "validate", ok=False)
        self.add("r2", "review")
        self.cli("start", "r2", "--owner", "reviewer2")
        self.cli("finish", "r2")
        self.cli("phase", "validate")
        self.cli("phase", "build", ok=False)
        self.cli("validate", "--result", "pass", "--note", "focused checks pass")
        self.cli("phase", "build")
        self.cli("runner", "acquire", "--owner", "tester")

    def test_active_build_allows_independent_reads_and_records_outcome(self):
        self.reviewed_build()
        self.add("next", "investigate")
        self.cli("start", "next", "--owner", "explorer-2")
        self.add("later", "investigate")
        self.cli("start", "later", "--owner", "explorer-3", ok=False)
        self.cli("build-result", "--owner", "other", "--result", "pass", "--note", "wrong", ok=False)
        self.cli("coverage", "trace", "--area", "callers", "--status", "gap", "--evidence", "missed")
        self.cli("build-result", "--owner", "tester", "--result", "pass", "--note", "open gap", ok=False)
        self.cli("coverage", "trace", "--area", "callers", "--status", "covered", "--evidence", "checked")
        self.cli("build-result", "--owner", "tester", "--result", "pass", "--note", "full suite passed")
        self.cli("finish", "next")
        report = self.cli("status").stdout
        self.assertIn("phase: complete", report)
        self.assertIn("full suite passed", report)
        self.cli("runner", "acquire", "--owner", "tester", ok=False)
        self.cli("phase", "investigate")
        self.cli("start", "later", "--owner", "explorer-3")
        self.assertIn("explorer-3", self.cli("status", "--summary").stdout)

    @unittest.skipIf(os.name == "nt", "Windows symlink creation may need privileges")
    def test_reject_linked_inputs_before_and_after_registration(self):
        self.implementation()
        (self.root / "link").symlink_to("src.py")
        self.cli("add", "alias", "--kind", "implement", "--title", "linked", "--file", "link", ok=False)
        self.add("edit", "implement", "src.py")
        self.cli("start", "edit", "--owner", "writer")
        self.cli("finish", "edit")
        self.cli("phase", "review")
        self.add("review", "review")
        (self.root / "src.py").rename(self.root / "elsewhere")
        (self.root / "src.py").symlink_to("elsewhere")
        self.cli("start", "review", "--owner", "reviewer", ok=False)

    def test_reject_changed_candidate_and_reset_retry(self):
        self.reviewed_build()
        self.add("later", "investigate")
        (self.root / "src.py").write_text("changed while compiling")
        self.cli("build-result", "--owner", "tester", "--result", "pass", "--note", "stale", ok=False)
        self.cli("build-result", "--owner", "tester", "--result", "interrupted", "--note", "changed")
        self.cli("phase", "implement", ok=False)
        self.assertIn("build interrupted", self.cli("status").stdout)
        self.cli("start", "later", "--owner", "explorer")

    def test_phase_readiness_candidate_staleness_and_reopen(self):
        self.init()
        self.add("investigate", "investigate", "src.py")
        self.cli("start", "investigate", "--owner", "agent")
        self.cli("evidence", "investigate", "inspected source")
        self.cli(
            "coverage",
            "investigate",
            "--area",
            "input handling",
            "--status",
            "covered",
            "--evidence",
            "test path",
        )
        self.cli("finish", "investigate")
        self.cli("phase", "implement")
        self.add("change", "implement", "src.py")
        self.cli("start", "change", "--owner", "writer")
        (self.root / "src.py").write_text("value = 2\n")
        self.cli("finish", "change")
        self.cli("phase", "review")
        self.add("review", "review")
        self.cli("start", "review", "--owner", "reviewer")
        self.cli("finish", "review")
        self.cli("phase", "validate")
        self.cli("validate", "--result", "fail", "--note", "cheap check failed")
        self.cli("phase", "investigate")
        self.add("investigate2", "investigate", "src.py")
        self.cli("start", "investigate2", "--owner", "agent")
        self.cli("evidence", "investigate2", "fix confirmed")
        self.cli("finish", "investigate2")
        self.cli("phase", "implement")
        self.add("fix", "implement", "src.py")
        self.cli("start", "fix", "--owner", "writer")
        (self.root / "src.py").write_text("value = 3\n")
        self.cli("finish", "fix")
        self.cli("phase", "review")
        self.add("review2", "review")
        self.cli("start", "review2", "--owner", "reviewer")
        self.cli("finish", "review2")
        self.cli("phase", "validate")
        (self.root / "src.py").write_text("value = 4\n")
        self.cli("validate", "--result", "pass", "--note", "checks pass", ok=False)
        self.cli("phase", "review")
        self.add("review3", "review")
        self.cli("start", "review3", "--owner", "reviewer")
        self.cli("finish", "review3")
        self.cli("phase", "validate")
        self.cli("validate", "--result", "pass", "--note", "checks pass")
        self.cli("phase", "build")
        self.cli("runner", "acquire", "--owner", "root")
        self.cli("build-result", "--result", "fail", "--note", "build failed", "--owner", "root")
        self.cli("runner", "acquire", "--owner", "root")
        self.cli("runner", "release", "--owner", "root")
        self.assertIn("phase: investigate", self.cli("status").stdout)


if __name__ == "__main__":
    unittest.main()
