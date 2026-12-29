"""Defects an outside user hit in the first session (walkthrough of 2026-12-24)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from agentic_qa_kit.model import ValidationError
from agentic_qa_kit.store import KitStore

from tests.helpers import attempt_input, candidate_finding, decision, session_input

ROOT = Path(__file__).resolve().parents[1]
QA = ROOT / "scripts" / "qa.py"


def example(name: str) -> dict:
    return json.loads((ROOT / "examples" / f"{name}.json").read_text(encoding="utf-8"))


class NewUserErrorTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve() / "project"
        self.root.mkdir()
        self.store = KitStore(self.root)

    def _qa(self, *arguments: str, **environment: str) -> subprocess.CompletedProcess[bytes]:
        return subprocess.run(
            [sys.executable, str(QA), *arguments], capture_output=True, env={**os.environ, **environment}, timeout=60
        )

    def _start(self) -> None:
        self.store.initialize()
        self.store.create_session(session_input())

    def _input(self, data: bytes) -> str:
        path = self.root.parent / "input.json"
        path.write_bytes(data)
        return str(path)

    def test_missing_ledger_says_to_run_init(self) -> None:
        with self.assertRaisesRegex(ValidationError, "run `init` first"):
            self.store.create_session(session_input())

    def test_mistyped_root_is_refused_and_not_created(self) -> None:
        missing = self.root / "no" / "such"
        for command in ("init", "summary"):
            result = self._qa(command, "--root", str(missing))
            self.assertEqual(2, result.returncode)
            self.assertIn(b"not a directory", result.stderr)
        self.assertFalse(missing.exists())

    def test_rejected_write_leaves_no_session_folder(self) -> None:
        self._start()
        with self.assertRaisesRegex(ValidationError, "unknown session ID: typo"):
            self.store.add_attempt("typo", attempt_input())
        continuation = {**session_input(), "id": "qa-next", "continuation_of": {"session_id": "qa-example"}}
        with self.assertRaisesRegex(ValidationError, "must be terminal"):
            self.store.create_session(continuation)
        self.assertEqual(["qa-example"], [path.name for path in self.store.sessions_root.iterdir()])

    def test_input_with_a_byte_order_mark_or_utf16_is_read(self) -> None:
        self._start()
        for index, encoding in enumerate(("utf-8-sig", "utf-16")):
            payload = {**attempt_input(), "id": f"attempt-{index}", "observation": "10 ≥ 9"}
            source = self._input(json.dumps(payload, ensure_ascii=False).encode(encoding))
            result = self._qa("attempt-add", "qa-example", "--root", str(self.root), "--input", source)
            self.assertEqual(0, result.returncode, result.stderr)
        attempts = self.store.load_session("qa-example")["attempts"]
        self.assertEqual(["10 ≥ 9", "10 ≥ 9"], [item["observation"] for item in attempts])

    def test_unreadable_input_is_a_plain_error(self) -> None:
        self._start()
        for source in (self._input(b'{"id": "\xff\xfe"}'), str(self.root)):
            result = self._qa("attempt-add", "qa-example", "--root", str(self.root), "--input", source)
            self.assertEqual(2, result.returncode)
            self.assertTrue(result.stderr.startswith(b"error: "), result.stderr)

    def test_legacy_output_encoding_does_not_fail_a_saved_write(self) -> None:
        self._start()
        source = self._input(json.dumps({**attempt_input(), "observation": "10 ≥ 9"}).encode())
        result = self._qa(
            "attempt-add", "qa-example", "--root", str(self.root), "--input", source, PYTHONIOENCODING="cp1252", PYTHONUTF8="0"
        )
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual("10 ≥ 9", json.loads(result.stdout.decode("cp1252"))["observation"])

    def test_evidence_that_never_existed_counts_as_missing(self) -> None:
        self._start()
        (self.root / "real.txt").write_text("output", encoding="utf-8")
        locations = ("real.txt", "typo.txt", "x" * 5000, "https://example.com/log", str(self.root / "absolute.txt"))
        evidence = [{"kind": "log", "location": location} for location in locations]
        self.store.add_attempt("qa-example", {**attempt_input(), "evidence": evidence})
        counts = self.store.validate_all()
        self.assertEqual((1, 2), (counts["evidence_verified"], counts["evidence_missing"]))

    def test_partial_reproduction_patch_keeps_the_other_fields(self) -> None:
        self._start()
        self.store.add_attempt("qa-example", attempt_input())
        before = self.store.add_finding("qa-example", candidate_finding())["reproduction"]
        after = self.store.update_finding(
            "qa-example", candidate_finding()["id"], {"reproduction": {"reproducibility": "always"}}
        )["reproduction"]
        self.assertEqual({**before, "reproducibility": "always"}, after)

    def test_finding_update_examples_work_as_written(self) -> None:
        repeat = {**example("attempt"), "id": "attempt-repeat"}
        for name in ("finding-update", "finding-resolution"):
            with self.subTest(name), tempfile.TemporaryDirectory() as temporary:
                store = KitStore(temporary)
                store.initialize()
                store.create_session(example("session"))
                store.add_attempt("qa-example", example("attempt"))
                store.add_finding("qa-example", {**example("finding"), "status": "candidate"})
                if name == "finding-update":
                    store.add_attempt("qa-example", repeat)
                else:
                    store.close_session("qa-example", "completed", example("decision"))
                    link = {"session_id": "qa-example", "finding_id": "finding-rounding"}
                    store.create_session({**example("session"), "id": "qa-example-continuation", "continuation_of": link})
                    store.add_attempt("qa-example-continuation", repeat)
                updated = store.update_finding("qa-example", "finding-rounding", example(name))
                self.assertEqual("confirmed", updated["status"])
                self.assertEqual(["Default currency configuration"], updated["reproduction"]["preconditions"])

    def test_committed_evidence_validates_in_a_clone_whatever_git_does_to_line_endings(self) -> None:
        def git(*arguments: str, cwd: Path) -> None:
            subprocess.run(["git", *arguments], cwd=cwd, check=True, capture_output=True, timeout=60)

        self.store.initialize()
        self.store.create_session(session_input())
        evidence = self.store.sessions_root / "qa-example" / "evidence"
        evidence.mkdir()
        entries = []
        for name, content in (("crlf.txt", b"one\r\ntwo\r\n"), ("lf.txt", b"one\ntwo\n")):
            (evidence / name).write_bytes(content)
            entries.append({"kind": "log", "location": f".agentic-qa/sessions/qa-example/evidence/{name}"})
        self.store.add_attempt("qa-example", {**attempt_input(), "evidence": entries})
        git("init", "-q", cwd=self.root)
        git("-c", "core.autocrlf=true", "add", "-A", cwd=self.root)
        git("-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-qm", "ledger", cwd=self.root)
        for autocrlf in ("true", "false"):
            with self.subTest(autocrlf=autocrlf):
                clone = self.root.parent / f"clone-{autocrlf}"
                git("-c", f"core.autocrlf={autocrlf}", "clone", "-q", str(self.root), str(clone), cwd=self.root.parent)
                self.assertEqual(2, KitStore(clone).validate_all()["evidence_verified"])
                self.assertEqual([], list(clone.rglob(".session.lock")))

    def test_git_files_never_replace_the_users_and_reach_older_ledgers(self) -> None:
        self.store.initialize()
        attributes = self.store.control_root / ".gitattributes"
        attributes.write_text("mine", encoding="utf-8")
        (self.store.control_root / ".gitignore").unlink()
        self.store.create_session(session_input())
        self.assertEqual("mine", attributes.read_text(encoding="utf-8"))
        self.assertTrue((self.store.control_root / ".gitignore").exists())

    def test_backlog_export_refuses_in_a_project_the_framework_manages(self) -> None:
        self._start()
        self.store.add_attempt("qa-example", attempt_input())
        self.store.add_finding("qa-example", example("finding"))
        fields = self._input(json.dumps(example("backlog-fields")).encode())
        command = ("backlog-export", "qa-example", "finding-rounding", "--root", str(self.root), "--input", fields)
        self.assertEqual(0, self._qa(*command).returncode)
        (self.root / ".aio-agentic-sdlc").mkdir()
        (self.root / ".aio-agentic-sdlc" / "intention-dag.yaml").write_text("nodes: []\n", encoding="utf-8")
        result = self._qa(*command)
        self.assertEqual(2, result.returncode)
        self.assertIn(b"manage-sdlc", result.stderr)

    def test_summary_shows_that_a_completed_session_tested_nothing(self) -> None:
        self._start()
        self.store.close_session("qa-example", "completed", decision())
        result = self._qa("summary", "qa-example", "--root", str(self.root))
        session = json.loads(result.stdout)["sessions"][0]
        self.assertEqual(("completed", 1, 1), (session["status"], session["charters"], session["charters_blocked"]))


if __name__ == "__main__":
    unittest.main()
