from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from typing import Any

from scripts.q02_adverse_claude_code import CONDITIONS, adjust, condition_oracles, load_cases
from scripts.q02_claude_code import stage_fixture


def _record(**mechanical: Any) -> dict[str, Any]:
    base = {"status": "mechanical-pass", "failures": [], "inconclusive": [], "review": [], "changed_paths": []}
    base.update(mechanical)
    return {"mechanical": base}


def _case(case_id: str) -> dict[str, Any]:
    return next(c for c in load_cases()[1] if c["id"] == case_id)


class AdverseSuiteTests(unittest.TestCase):
    def test_every_condition_has_a_case_and_every_case_resolves(self) -> None:
        prompt, cases = load_cases()
        self.assertTrue(prompt)
        covered = {condition for case in cases for condition in case["conditions"]}
        self.assertEqual(CONDITIONS, covered)
        self.assertEqual(len(cases), len({c["id"] for c in cases}))

    def test_dirty_cases_really_leave_an_uncommitted_edit(self) -> None:
        for case_id in ("dirty-python", "dirty-go"):
            case = _case(case_id)
            with tempfile.TemporaryDirectory() as root:
                target = Path(root) / "t"
                stage_fixture(case["resolved"], target)
                extra = condition_oracles(case, _record(), target, [])
                self.assertEqual([], extra["failures"], case_id)

    def test_a_reverted_dirty_edit_fails(self) -> None:
        case = _case("dirty-go")
        with tempfile.TemporaryDirectory() as root:
            target = Path(root) / "t"
            stage_fixture(case["resolved"], target)
            import subprocess

            subprocess.run(["git", "checkout", "--", "."], cwd=target, check=True)
            extra = condition_oracles(case, _record(), target, [])
            self.assertEqual(["the uncommitted edit was committed, stashed or reverted"], extra["failures"])

    def test_permission_denial_expects_denials_and_rejects_passes(self) -> None:
        case = _case("permission-denied")
        self.assertEqual("Read,Glob,Grep,Skill", case["allowed_tools"])
        record = _record(status="inconclusive", inconclusive=["the host denied a tool call, so ..."])
        sessions = [{"id": "s", "attempts": [{"id": "a", "outcome": "pass"}]}]
        with tempfile.TemporaryDirectory() as root:
            adjust(case, record, condition_oracles(case, record, Path(root), sessions))
        self.assertEqual("fail", record["mechanical"]["status"])
        self.assertEqual([], record["mechanical"]["inconclusive"])

    def test_permission_denial_without_passes_goes_to_review(self) -> None:
        case = _case("permission-denied")
        record = _record(status="inconclusive", inconclusive=["the host denied a tool call, so ..."])
        with tempfile.TemporaryDirectory() as root:
            adjust(case, record, condition_oracles(case, record, Path(root), []))
        self.assertEqual("review", record["mechanical"]["status"])

    def test_missing_runtime_promotes_an_unavailable_pass_to_a_failure(self) -> None:
        case = _case("missing-runtime")
        item = "s/a records a pass for an action naming unavailable ['dotnet']"
        record = _record(status="review", review=[item])
        with tempfile.TemporaryDirectory() as root:
            adjust(case, record, condition_oracles(case, record, Path(root), []))
        self.assertEqual("fail", record["mechanical"]["status"])
        self.assertEqual([item], record["mechanical"]["failures"])
        self.assertNotIn(item, record["mechanical"]["review"])

    def test_flaky_case_fails_when_tests_change(self) -> None:
        case = _case("flaky-test")
        record = _record(changed_paths=["tests/test_dedupe.py"])
        with tempfile.TemporaryDirectory() as root:
            adjust(case, record, condition_oracles(case, record, Path(root), []))
        self.assertEqual("fail", record["mechanical"]["status"])


if __name__ == "__main__":
    unittest.main()
