"""A continuation can settle the candidate finding of the closed session it continues."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from agentic_qa_kit.cli import _parser, run
from agentic_qa_kit.model import ValidationError
from agentic_qa_kit.receipts import integrity
from agentic_qa_kit.store import KitStore

from tests.helpers import attempt_input, backlog_fields, candidate_finding, confirmed_finding, decision, session_input


class ContinuationResolutionTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.store = KitStore(self.root)
        self.store.initialize()
        self.store.create_session(session_input())
        self.store.add_attempt("qa-example", attempt_input())
        self.store.add_finding("qa-example", candidate_finding())
        self.store.close_session("qa-example", "completed", decision())
        self._continue("qa-continuation", "finding-rounding")

    def _continue(self, session_id: str, finding_id: str | None) -> None:
        payload = session_input()
        payload["id"] = session_id
        payload["target"]["revision"] = "def456"
        payload["continuation_of"] = {"session_id": "qa-example"}
        if finding_id:
            payload["continuation_of"]["finding_id"] = finding_id
        self.store.create_session(payload)
        self.store.add_attempt(session_id, {**attempt_input(), "id": "attempt-again"})

    def _patch(self, **changes) -> dict:
        patch = {
            "status": "confirmed",
            "confidence": "high",
            "reproduction": confirmed_finding()["reproduction"],
            "resolved_by": {"session_id": "qa-continuation", "attempt_ids": ["attempt-again"]},
        }
        patch.update(changes)
        return patch

    def _update(self, **changes) -> dict:
        return self.store.update_finding("qa-example", "finding-rounding", self._patch(**changes))

    def _export(self) -> dict:
        fields = self.root / "fields.json"
        fields.write_text(json.dumps(backlog_fields()), encoding="utf-8")
        return run(
            _parser().parse_args(
                ["backlog-export", "qa-example", "finding-rounding", "--root", str(self.root), "--input", str(fields)]
            )
        )

    def test_confirms_and_exports_a_closed_candidate(self) -> None:
        with self.assertRaisesRegex(ValidationError, "only confirmed"):
            self._export()
        self._update()
        session = self.store.load_session("qa-example")
        self.assertEqual(session["status"], "completed")
        self.assertEqual(session["findings"][0]["status"], "confirmed")
        self.assertEqual([r["op"] for r in session["receipts"][-2:]], ["session-close", "finding-update"])
        self.assertEqual(integrity(session), "chained")
        self.assertEqual(self.store.validate_all()["sessions"], 2)
        item = self._export()
        self.assertEqual(item["source"], "agentic-qa-kit:session=qa-example;finding=finding-rounding")
        self.assertIn(
            "Confirmed in continuation session: `qa-continuation` (attempts `attempt-again`), revision `def456`",
            item["description"],
        )

    def test_export_counts_and_cites_the_continuation_attempts(self) -> None:
        self._continue("qa-second", "finding-rounding")
        evidence = [{"kind": "test-output", "location": "evidence/again.txt"}]
        self.store.add_attempt("qa-second", {**attempt_input(), "id": "attempt-cited", "evidence": evidence})
        uncited = [{"kind": "test-output", "location": "evidence/uncited.txt"}]
        self.store.add_attempt("qa-second", {**attempt_input(), "id": "attempt-uncited", "evidence": uncited})
        self._update(resolved_by={"session_id": "qa-second", "attempt_ids": ["attempt-cited"]})
        description = self._export()["description"]
        self.assertIn("1 attempts, plus 1 in the continuation", description)
        self.assertIn("evidence/again.txt", description)
        self.assertNotIn("evidence/uncited.txt", description)

    def test_can_also_settle_as_not_reproduced(self) -> None:
        reproduction = {**candidate_finding()["reproduction"], "reproducibility": "not-reproduced"}
        self.assertEqual(self._update(status="not-reproduced", reproduction=reproduction)["status"], "not-reproduced")

    def test_terminal_update_without_continuation_stays_refused(self) -> None:
        with self.assertRaisesRegex(ValidationError, "terminal session"):
            self.store.update_finding("qa-example", "finding-rounding", {"status": "confirmed"})

    def test_requires_a_verdict(self) -> None:
        with self.assertRaisesRegex(ValidationError, "candidate finding cannot carry"):
            self._update(status="candidate")

    def test_settles_only_once(self) -> None:
        self._update()
        with self.assertRaisesRegex(ValidationError, "already confirmed"):
            self._update()

    def test_original_observation_is_fixed(self) -> None:
        for field in ("title", "summary", "expected", "actual", "oracle"):
            with self.subTest(field=field), self.assertRaisesRegex(ValidationError, f"finding.{field} records"):
                self._update(**{field: "Rewritten."})

    def test_refuses_evidence_that_is_not_in_a_linked_continuation(self) -> None:
        self._continue("qa-unlinked", None)
        cases = (
            ({"session_id": "qa-unlinked", "attempt_ids": ["attempt-again"]}, "is not a continuation"),
            ({"session_id": "qa-example", "attempt_ids": ["attempt-boundary"]}, "is not a continuation"),
            ({"session_id": "qa-continuation", "attempt_ids": ["attempt-none"]}, "unknown attempts"),
            ({"session_id": "qa-continuation", "attempt_ids": []}, "attempt_ids"),
        )
        for resolution, message in cases:
            with self.subTest(resolution=resolution), self.assertRaisesRegex(ValidationError, message):
                self._update(resolved_by=resolution)

    def test_refuses_a_tampered_continuation(self) -> None:
        path = self.store.session_path("qa-continuation")
        payload = json.loads(path.read_text(encoding="utf-8"))
        payload["attempts"][0]["observation"] = "Edited by hand"
        path.write_text(json.dumps(payload), encoding="utf-8")
        with self.assertRaisesRegex(ValidationError, "integrity"):
            self._update()

    def test_open_session_cannot_use_resolved_by(self) -> None:
        with self.assertRaisesRegex(ValidationError, "its session is open"):
            finding = {**confirmed_finding(), "id": "finding-other", "attempt_ids": ["attempt-again"]}
            finding["resolved_by"] = {"session_id": "qa-example", "attempt_ids": ["attempt-boundary"]}
            self.store.add_finding("qa-continuation", finding)

    def test_validate_catches_a_missing_continuation(self) -> None:
        self._update()
        self.store.session_path("qa-continuation").unlink()
        with self.assertRaisesRegex(ValidationError, "unknown session"):
            self.store.validate_all()


if __name__ == "__main__":
    unittest.main()
