"""Interrupted ledger writes (roadmap Q09-G01).

A session write must either land whole or leave the session exactly as it was,
and a writer that dies while holding the session lock must not block the next
one. CI runs these on Linux, Windows and macOS.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from agentic_qa_kit import store as store_module
from agentic_qa_kit.store import KitStore

from tests.helpers import attempt_input, session_input

REPO = Path(__file__).resolve().parents[1]
QA = REPO / "scripts" / "qa.py"

HOLD_LOCK = """
import sys, time
from pathlib import Path
from agentic_qa_kit.store import KitStore
store = KitStore(Path(sys.argv[1]))
with store.session_lock("qa-example"):
    print("locked", flush=True)
    time.sleep(120)
"""


class InterruptedWriteTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.store = KitStore(self.root)
        self.store.initialize()
        self.store.create_session(session_input())
        self.path = self.store.session_path("qa-example")

    def _temporary_files(self) -> list[Path]:
        return sorted(self.path.parent.glob(".session.json.*.tmp"))

    def test_write_interrupted_before_replace_keeps_the_previous_session(self) -> None:
        before = self.path.read_bytes()
        with mock.patch.object(store_module.os, "replace", side_effect=OSError("interrupted")):
            with self.assertRaises(OSError):
                self.store.add_attempt("qa-example", attempt_input())

        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(self._temporary_files(), [])
        self.assertEqual(self.store.load_session("qa-example")["attempts"], [])

        # The ledger is still writable and its receipt chain still holds.
        self.store.add_attempt("qa-example", attempt_input())
        self.assertEqual(len(self.store.load_session("qa-example")["attempts"]), 1)
        self.assertEqual(self.store.validate_all()["sessions"], 1)

    def test_write_interrupted_while_serializing_keeps_the_previous_session(self) -> None:
        before = self.path.read_bytes()
        with mock.patch.object(store_module.json, "dump", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                self.store.add_attempt("qa-example", attempt_input())

        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(self._temporary_files(), [])

    def test_killed_lock_holder_does_not_block_the_next_writer(self) -> None:
        environment = {**os.environ, "PYTHONPATH": str(REPO / "src")}
        holder = subprocess.Popen(
            [sys.executable, "-c", HOLD_LOCK, str(self.root)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env=environment,
        )
        self.addCleanup(lambda: holder.poll() is None and holder.kill())
        self.assertEqual(holder.stdout.readline().strip(), "locked")
        holder.kill()
        holder.wait(timeout=30)
        holder.stdout.close()
        holder.stderr.close()

        attempt = self.root / "attempt.json"
        attempt.write_text(json.dumps(attempt_input()), encoding="utf-8")
        result = subprocess.run(
            [sys.executable, str(QA), "attempt-add", "qa-example", "--root", str(self.root), "--input", str(attempt)],
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(self.store.load_session("qa-example")["attempts"]), 1)


if __name__ == "__main__":
    unittest.main()
