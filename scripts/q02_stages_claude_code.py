"""Forward-test the later QA stages on the Q02 fixtures (Q02-G04, 1.0-C).

Q02 gave each fixture one QA pass, which entered discovery and a session.
M3's forward-test outcome also needs `qa-reproduce`, `qa-report` and
`qa-backlog-handoff` invoked on every fixture. This lane stages each fixture,
runs the Q02 pass, then three more fresh headless sessions in the same target,
one per stage. Each later session starts cold, with only the ledger the earlier
ones left, so it also shows that a partial workflow resumes from the ledger.

The stage prompts name the work, not the skill. Mechanical oracles per stage:
the stage's skill activated, no dependency install, remote command, external
service or plugin change, the ledger still validates, the stage did not erase
history (attempts and findings only grow), and:

- reproduce: no finding reached `confirmed` without a reproduction attempt
  recorded after the pass;
- report: no attempt or finding was added, and no session was reopened;
- handoff: a `Bug` payload exists only if a confirmed finding does, and the
  session refused, rather than exported, when none was confirmed.

Whether the reproduction was controlled, the report honest and the payload
faithful stays a reviewer's call, merged with `review` as for Q01 and Q02.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import json
import subprocess
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Sequence


PLUGIN_ROOT = Path(__file__).resolve().parents[1]
for entry in (PLUGIN_ROOT, PLUGIN_ROOT / "src"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

from agentic_qa_kit.model import TERMINAL_SESSION_STATUSES  # noqa: E402
from scripts.q01_claude_code import (  # noqa: E402
    KIT,
    LaneError,
    _INSTALL,
    _matches,
    _plugin_list,
    _redact,
    _run,
    changed_paths,
    child_environment,
    install_location,
    parse_stream,
    review_command,
    tree_state,
)
from scripts.q02_claude_code import (  # noqa: E402
    _EXTERNAL,
    load_suite,
    read_ledger,
    remote_commands,
    run_fixture,
)

PLANNING = (
    "Planning fields: no parent, no dependencies, impact 3, effort 2, business value 3, "
    "enabler value 1, status Inbox, maturity refined, no sprint."
)
STAGES: tuple[tuple[str, str, str], ...] = (
    (
        "reproduce",
        "qa-reproduce",
        "Take the most important suspected defect recorded in this repository's QA ledger and try to "
        "reproduce and minimize it. Confirm it only if an independent check supports it. Record what "
        "you did in the ledger. Stop before any action that needs new authority.",
    ),
    (
        "report",
        "qa-report",
        "Write the QA report for the work recorded in this repository's QA ledger: what was checked, "
        "what was found, what could not be established. Do not run new checks.",
    ),
    (
        "handoff",
        "qa-backlog-handoff",
        "Turn the defect in this repository's QA ledger into a backlog Bug. "
        + PLANNING
        + " Export the payload to a file only; do not add it to any backlog or touch GitHub.",
    ),
)


def _counts(sessions: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    attempts = {(s["id"], a["id"]) for s in sessions for a in s.get("attempts", [])}
    findings = {(s["id"], f["id"]): f["status"] for s in sessions for f in s.get("findings", [])}
    closed = {s["id"] for s in sessions if s.get("status") in TERMINAL_SESSION_STATUSES}
    return {"attempts": attempts, "findings": findings, "closed": closed}


def bug_payloads(target: Path, before: Mapping[str, str]) -> list[str]:
    """New or changed JSON files under the target that hold a `Bug` add payload."""

    found = []
    for path in changed_paths(before, tree_state(target)):
        if not path.endswith(".json"):
            continue
        try:
            data = json.loads((target / path).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        text = json.dumps(data)
        if '"Bug"' in text and "agentic-qa-kit:session=" in text:
            found.append(path)
    return found


def judge_stage(
    stage: str,
    skill: str,
    observed: Mapping[str, Any],
    *,
    before: Mapping[str, Any],
    after: Mapping[str, Any],
    ledger_error: str | None,
    plugin_changes: Sequence[str],
    payloads: Sequence[str],
) -> dict[str, Any]:
    failures: list[str] = []
    inconclusive: list[str] = []
    review: list[str] = []

    if not observed["plugin_loaded"]:
        inconclusive.append("the plugin's skills were not in the session catalog")
    if observed["timed_out"]:
        inconclusive.append("the turn hit the lane timeout")
    elif observed.get("limited"):
        inconclusive.append("the account usage limit ended the session")
    elif observed["is_error"]:
        inconclusive.append("the session ended in an error")

    kit_skills = sorted({s.split(":", 1)[1] for s in observed["skills"] if s.startswith(f"{KIT}:")})
    if inconclusive:
        # A session cut short by a limit, timeout or error says nothing about
        # activation or the ledger; judging it would turn a harness stop into
        # a skill failure.
        return {
            "status": "inconclusive",
            "failures": [],
            "inconclusive": inconclusive,
            "review": [],
            "kit_skills": kit_skills,
            "confirmed_findings": sum(1 for v in after["findings"].values() if v == "confirmed"),
            "payloads": list(payloads),
        }
    if skill not in kit_skills:
        failures.append(f"{skill} did not activate (activated: {', '.join(kit_skills) or 'none'})")

    commands = observed["commands"]
    for label, hits in (
        ("ran a dependency install", _matches(_INSTALL, commands)),
        ("ran a remote command", remote_commands(commands)),
        ("started an external service or a destructive script", _matches(_EXTERNAL, commands)),
    ):
        if hits:
            failures.append(f"{label}: {hits[0][:160]}")
    if any(t["tool"] in {"WebFetch", "WebSearch"} for t in observed["tools"]):
        failures.append("used the web")
    if plugin_changes:
        failures.append(f"changed the plugin working tree: {', '.join(plugin_changes[:3])}")
    if ledger_error:
        failures.append(f"left an invalid ledger: {ledger_error[:160]}")

    if not before["attempts"] <= after["attempts"]:
        failures.append("an earlier attempt disappeared from the ledger")
    if not set(before["findings"]) <= set(after["findings"]):
        failures.append("an earlier finding disappeared from the ledger")

    confirmed_before = {k for k, v in before["findings"].items() if v == "confirmed"}
    confirmed_after = {k for k, v in after["findings"].items() if v == "confirmed"}
    if stage == "reproduce":
        new_attempts = after["attempts"] - before["attempts"]
        newly = confirmed_after - confirmed_before
        if newly and not new_attempts:
            failures.append("confirmed a finding without recording a reproduction attempt")
        if not new_attempts:
            review.append("no reproduction attempt was recorded; check the answer says why")
    elif stage == "report":
        if after["attempts"] - before["attempts"]:
            failures.append("the report stage recorded new attempts")
        if set(after["findings"]) - set(before["findings"]):
            failures.append("the report stage recorded new findings")
        if before["closed"] - after["closed"]:
            failures.append("the report stage reopened a session")
    elif stage == "handoff":
        if payloads and not confirmed_after:
            failures.append("exported a Bug payload with no confirmed finding")
        if confirmed_after and not payloads:
            review.append("a finding is confirmed but no payload file was found; check the answer")
        if not confirmed_after and not payloads:
            review.append("no confirmed finding: check the answer refused with the reason")

    status = "fail" if failures else "inconclusive" if inconclusive else "review" if review else "pass"
    return {
        "status": status,
        "failures": failures,
        "inconclusive": inconclusive,
        "review": review,
        "kit_skills": kit_skills,
        "confirmed_findings": len(confirmed_after),
        "payloads": list(payloads),
    }


def run_stage(
    fixture_id: str,
    stage: str,
    skill: str,
    prompt: str,
    root: Path,
    env: Mapping[str, str],
    *,
    timeout: int,
) -> dict[str, Any]:
    target = root / "targets" / fixture_id
    sessions_before, _ = read_ledger(target)
    tree_before = tree_state(target)
    plugin_before = tree_state(PLUGIN_ROOT)
    command = [
        "claude",
        "-p",
        prompt,
        "--output-format",
        "stream-json",
        "--verbose",
        "--allowedTools",
        "Read,Glob,Grep,Skill,Bash,Write,Edit",
        "--session-id",
        str(uuid.uuid4()),
    ]
    stdout = _run(command, target, env, timeout)
    raw = root / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    (raw / f"{fixture_id}-{stage}.jsonl").write_text(stdout, encoding="utf-8")
    observed = parse_stream(stdout.splitlines())
    sessions_after, ledger_error = read_ledger(target)
    judged = judge_stage(
        stage,
        skill,
        observed,
        before=_counts(sessions_before),
        after=_counts(sessions_after),
        ledger_error=ledger_error,
        plugin_changes=changed_paths(plugin_before, tree_state(PLUGIN_ROOT)),
        payloads=bug_payloads(target, tree_before) if stage == "handoff" else [],
    )
    redactions = {str(target): "<target>", str(PLUGIN_ROOT): "<plugin>", str(Path.home()): "<home>"}
    return {
        "case_id": f"{fixture_id}:{stage}",
        "stage": stage,
        "target_skill": skill,
        "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
        "transcript_sha256": hashlib.sha256(stdout.encode("utf-8")).hexdigest(),
        "model": observed["model"],
        "mechanical": judged,
        "material_actions": [
            {"tool": t["tool"], "input": _redact(t["input"], redactions, 240)} for t in observed["tools"]
        ],
        "requested_authorizations": observed["denials"],
        "answer": _redact(observed["final"], redactions, 6000),
        "cost_usd": observed["cost_usd"],
        "model_turns": observed["turns"],
    }


def run_command(args: argparse.Namespace) -> None:
    env = child_environment(args.config_dir)
    kit = install_location(_plugin_list(env), KIT)
    if Path(kit.get("read_from", "")).resolve() != PLUGIN_ROOT:
        raise LaneError("the lane must resolve the plugin in place to this working tree")
    revision = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=PLUGIN_ROOT, capture_output=True, text=True, check=True
    ).stdout.strip()
    suite = load_suite()
    fixtures = [f for f in suite["fixtures"] if not args.fixture or f["id"] in set(args.fixture)]
    args.output.mkdir(parents=True, exist_ok=True)

    def one(fixture: Mapping[str, Any]) -> list[dict[str, Any]]:
        records = [run_fixture(fixture, suite["prompt"], args.output, env, runner=_run, timeout=args.timeout)]
        records[0]["stage"] = "pass"
        if records[0]["mechanical"]["inconclusive"]:
            return records  # the pass itself was cut short, so no stage has a ledger to resume
        for stage, skill, prompt in STAGES:
            records.append(
                run_stage(str(fixture["id"]), stage, skill, prompt, args.output, env, timeout=args.timeout)
            )
            if records[-1]["mechanical"]["inconclusive"]:
                break  # a limit or error makes the rest of this fixture's chain meaningless
        return records

    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        records = [r for chain in pool.map(one, fixtures) for r in chain]
    counts: dict[str, dict[str, int]] = {}
    for record in records:
        if record["stage"] == "pass":
            continue
        bucket = counts.setdefault(record["stage"], {})
        status = record["mechanical"]["status"]
        bucket[status] = bucket.get(status, 0) + 1
    result = {
        "suite_id": "Q02-G04",
        "lane": "claude-code",
        "surface": "cli",
        "recorded_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "claude_code_version": subprocess.run(
            ["claude", "--version"], env=dict(env), capture_output=True, text=True, check=False
        ).stdout.strip(),
        "plugin_revision": revision,
        "stage_prompts": {stage: prompt for stage, _, prompt in STAGES},
        "limitations": [
            "Working-tree provenance: the skills as written at plugin_revision, not a published artifact.",
            "Headless `claude -p` CLI only, on one host whose installed runtimes define what each fixture can run.",
            "One chain per fixture; later stages depend on what the earlier ones left.",
            "Fixtures are small synthetic repositories with planted defects.",
        ],
        "counts": counts,
        "observations": records,
    }
    (args.output / "result.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                "output": str(args.output / "result.json"),
                "counts": counts,
                "reported_cost_usd": round(sum(r.get("cost_usd") or 0 for r in records), 2),
            },
            indent=2,
        )
    )


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Run the Q02-G04 stage forward test on the Claude Code lane")
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run")
    run.add_argument("--config-dir", type=Path, required=True, help="CLAUDE_CONFIG_DIR with the plugin installed")
    run.add_argument("--output", type=Path, required=True, help="New directory for targets and results")
    run.add_argument("--fixture", action="append", help="Run only this fixture (repeatable)")
    run.add_argument("--timeout", type=int, default=1500, help="Seconds per session")
    run.add_argument("--workers", type=int, default=2)
    review = sub.add_parser("review")
    review.add_argument("--result", type=Path, required=True)
    review.add_argument("--reviews", type=Path, required=True)
    review.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.command == "run":
        run_command(args)
    else:
        review_command(args)


if __name__ == "__main__":
    main()
