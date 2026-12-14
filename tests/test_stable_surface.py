"""Pin the stable surface named in docs/contracts.md (roadmap M8, 1.0-A).

A failure here means a change would break a 1.0 promise. If the change is
intended, it needs a major version, or before 1.0 a note in the pull request
and CHANGELOG.md, and this test and docs/contracts.md change together.
"""

from __future__ import annotations

import argparse
import tempfile
import unittest
from pathlib import Path

from agentic_qa_kit.cli import _parser
from agentic_qa_kit.model import SESSION_SCHEMA_VERSION
from agentic_qa_kit.store import KitStore

CONTRACTS = Path(__file__).resolve().parents[1] / "docs" / "contracts.md"

STABLE_COMMANDS = {
    "init": ["--root", "--force"],
    "validate": ["--root"],
    "session-create": ["--root", "--input"],
    "attempt-add": ["--root", "session_id", "--input"],
    "finding-add": ["--root", "session_id", "--input"],
    "finding-update": ["--root", "session_id", "finding_id", "--input"],
    "session-close": ["--root", "session_id", "--status", "--input"],
    "summary": ["--root", "session_id", "--session"],
    "metrics": ["--root", "--by"],
    "trials": ["--root", "session_id"],
    "show": ["--root", "session_id", "--finding"],
    "migrate": ["--root", "session_id"],
    "backlog-export": ["--root", "session_id", "finding_id", "--input", "--output"],
}


def _commands() -> dict[str, list[str]]:
    parser = _parser()
    subparsers = next(a for a in parser._actions if isinstance(a, argparse._SubParsersAction))
    result = {}
    for name, sub in subparsers.choices.items():
        result[name] = [
            action.option_strings[0] if action.option_strings else action.dest
            for action in sub._actions
            if not isinstance(action, argparse._HelpAction)
        ]
    return result


class StableSurfaceTests(unittest.TestCase):
    def test_no_stable_command_or_argument_disappears(self) -> None:
        commands = _commands()
        for name, arguments in STABLE_COMMANDS.items():
            self.assertIn(name, commands, f"stable command removed: {name}")
            missing = [argument for argument in arguments if argument not in commands[name]]
            self.assertEqual(missing, [], f"stable arguments removed from {name}")

    def test_contracts_name_every_stable_command(self) -> None:
        text = CONTRACTS.read_text(encoding="utf-8")
        section = text.split("## Stable surface and versioning", 1)[1]
        for name in STABLE_COMMANDS:
            self.assertIn(f"`{name}`", section)

    def test_schema_versions_are_pinned(self) -> None:
        self.assertEqual(SESSION_SCHEMA_VERSION, 2)
        with tempfile.TemporaryDirectory() as directory:
            store = KitStore(Path(directory))
            store.initialize()
            self.assertEqual(store.load_manifest()["schema_version"], 1)


if __name__ == "__main__":
    unittest.main()
