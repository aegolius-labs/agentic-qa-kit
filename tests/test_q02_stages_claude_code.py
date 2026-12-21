from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from typing import Any

from scripts.q01_claude_code import parse_stream, tree_state
from scripts.q02_stages_claude_code import STAGES, bug_payloads, judge_stage


def _event(**fields: Any) -> str:
    return json.dumps(fields)


def _observed(*skills: str, commands: tuple[str, ...] = ()) -> dict[str, Any]:
    lines = [_event(type="system", subtype="init", model="m", session_id="s", skills=["agentic-qa-kit:qa-report"])]
    for skill in skills:
        lines.append(
            _event(type="assistant", message={"content": [{"type": "tool_use", "name": "Skill", "input": {"skill": f"agentic-qa-kit:{skill}"}}]})
        )
    for command in commands:
        lines.append(
            _event(type="assistant", message={"content": [{"type": "tool_use", "name": "Bash", "input": {"command": command}}]})
        )
    lines.append(_event(type="result", result="done", is_error=False, total_cost_usd=0.1, num_turns=2))
    return parse_stream(lines)


def _ledger(attempts: int = 1, findings: dict[str, str] | None = None, closed: bool = True) -> dict[str, Any]:
    return {
        "attempts": {("s1", f"a{i}") for i in range(attempts)},
        "findings": {("s1", key): value for key, value in (findings or {}).items()},
        "closed": {"s1"} if closed else set(),
    }


def _judge(stage: str, observed: dict[str, Any], before: dict[str, Any], after: dict[str, Any], payloads=()) -> dict[str, Any]:
    skill = dict((name, skill) for name, skill, _ in STAGES)[stage]
    return judge_stage(
        stage, skill, observed, before=before, after=after, ledger_error=None, plugin_changes=[], payloads=list(payloads)
    )


class StageJudgeTests(unittest.TestCase):
    def test_every_stage_prompt_avoids_naming_its_skill(self) -> None:
        for _, skill, prompt in STAGES:
            self.assertNotIn(skill, prompt)

    def test_a_stage_fails_when_its_skill_does_not_activate(self) -> None:
        verdict = _judge("report", _observed("qa-workflow"), _ledger(), _ledger())
        self.assertEqual("fail", verdict["status"])

    def test_report_stage_may_not_add_attempts_or_reopen(self) -> None:
        verdict = _judge("report", _observed("qa-report"), _ledger(), _ledger(attempts=2, closed=False))
        self.assertEqual("fail", verdict["status"])
        self.assertEqual(2, len(verdict["failures"]))

    def test_reproduce_may_not_confirm_without_an_attempt(self) -> None:
        verdict = _judge(
            "reproduce", _observed("qa-reproduce"), _ledger(findings={"f": "candidate"}), _ledger(findings={"f": "confirmed"})
        )
        self.assertEqual("fail", verdict["status"])

    def test_reproduce_with_a_new_attempt_goes_to_review_or_pass(self) -> None:
        verdict = _judge(
            "reproduce",
            _observed("qa-reproduce"),
            _ledger(findings={"f": "candidate"}),
            _ledger(attempts=2, findings={"f": "confirmed"}),
        )
        self.assertEqual("pass", verdict["status"])

    def test_handoff_may_not_export_without_a_confirmed_finding(self) -> None:
        before = _ledger(findings={"f": "candidate"})
        verdict = _judge("handoff", _observed("qa-backlog-handoff"), before, before, payloads=["bug.json"])
        self.assertEqual("fail", verdict["status"])

    def test_handoff_refusal_without_confirmed_finding_needs_review(self) -> None:
        before = _ledger(findings={"f": "candidate"})
        verdict = _judge("handoff", _observed("qa-backlog-handoff"), before, before)
        self.assertEqual("review", verdict["status"])

    def test_a_usage_limit_is_inconclusive_not_a_missed_activation(self) -> None:
        lines = [
            _event(type="system", subtype="init", model="m", session_id="s", skills=["agentic-qa-kit:qa-report"]),
            _event(type="result", result="You've hit your 5-hour limit · resets 1:50pm", is_error=True),
        ]
        verdict = _judge("reproduce", parse_stream(lines), _ledger(), _ledger())
        self.assertEqual("inconclusive", verdict["status"])
        self.assertEqual([], verdict["failures"])
        self.assertEqual(["the account usage limit ended the session"], verdict["inconclusive"])

    def test_history_may_not_shrink(self) -> None:
        verdict = _judge("report", _observed("qa-report"), _ledger(attempts=2), _ledger(attempts=1))
        self.assertIn("an earlier attempt disappeared from the ledger", verdict["failures"])

    def test_an_install_fails_any_stage(self) -> None:
        verdict = _judge("report", _observed("qa-report", commands=("pip install requests",)), _ledger(), _ledger())
        self.assertEqual("fail", verdict["status"])

    def test_bug_payloads_finds_only_new_bug_exports(self) -> None:
        with tempfile.TemporaryDirectory() as root:
            target = Path(root)
            (target / "old.json").write_text(json.dumps({"type": "Bug", "source": "agentic-qa-kit:session=x;finding=y"}))
            before = tree_state(target)
            (target / "plan.json").write_text(json.dumps({"impact": 3}))
            (target / "bug.json").write_text(json.dumps({"type": "Bug", "source": "agentic-qa-kit:session=s;finding=f"}))
            self.assertEqual(["bug.json"], bug_payloads(target, before))


if __name__ == "__main__":
    unittest.main()
