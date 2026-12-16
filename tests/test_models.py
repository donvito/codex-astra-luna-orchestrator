import contextlib
import io
import json
import subprocess
import sys
import unittest
from unittest.mock import patch
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import check_models


def model(slug, *levels):
    return {"slug": slug, "supported_reasoning_levels": [{"effort": level} for level in levels]}


class ModelCheckTests(unittest.TestCase):
    def run_checker(self, models=None, error=None):
        result = subprocess.CompletedProcess([], 0, json.dumps({"models": models}))
        output = io.StringIO()
        with patch.object(sys, "argv", ["check_models.py"]), \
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
