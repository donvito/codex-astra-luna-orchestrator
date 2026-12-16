"""Inject faults immediately after the atomic replace, including the receipt itself."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import install_state


class ReceiptTests(unittest.TestCase):
    def test_interrupted_commit_reverts_target_and_receipt(self):
        for stop_after in ("config", "receipt"):
            with self.subTest(stop_after=stop_after), tempfile.TemporaryDirectory() as directory:
                home = Path(directory).resolve()
                path = home / "config.toml"
                path.write_bytes(b"prior contents")
                receipt = install_state.Receipt(home, None, {"config": path})
                original_write = install_state.write_file

                def interrupt_after_replace(dest, data):
                    original_write(dest, data)
                    if data not in (None, b"prior contents") and dest == (
                        path if stop_after == "config" else receipt.path
                    ):
                        raise KeyboardInterrupt()

                with patch.object(install_state, "write_file", interrupt_after_replace):
                    with self.assertRaises(KeyboardInterrupt):
                        receipt.commit("balanced", {"config": {}}, {path: (b"prior contents", b"new")})
                self.assertEqual(path.read_bytes(), b"prior contents")
                self.assertFalse(receipt.path.exists())
                self.assertFalse(receipt.pending.exists())

    def test_concurrent_changes_survive_and_recovery_file_remains(self):
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory).resolve()
            path = home / "config.toml"
            path.write_bytes(b"before")
            receipt = install_state.Receipt(home, None, {"config": path})

            def external_edit(dest, data):
                dest.write_bytes(b"outside edit")
                raise OSError("interrupted")

            with patch.object(install_state, "write_file", external_edit):
                with self.assertRaisesRegex(OSError, "Rollback incomplete"):
                    receipt.commit("balanced", {"config": {}}, {path: (b"before", b"after")})
            self.assertEqual(path.read_bytes(), b"outside edit")
            self.assertIn(install_state.encode(b"before"), receipt.pending.read_text())
