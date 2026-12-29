# QA artifact contracts

## Project manifest

`.agentic-qa/manifest.json` contains stable target-level policy:

- schema version and project name;
- default risk tier, budgets, and evidence root;
- selected quality attributes and measurable claim notes;
- allowed, approval-required, and forbidden action classes; and
- backlog mode and target plugin identity.

It contains no credentials, live environment identifiers, or production data.

`defaults.evidence_root` is where the ledger keeps sessions, relative to the
repository root; the default is `.agentic-qa/sessions`. It must resolve inside
the repository. Changing it does not move sessions already written: the ledger
reads only the current root.

A bounded concurrency probe that runs the target's own local commands inside a
disposable temporary directory, touching nothing outside it, belongs to
`run_existing_local_checks`, not `run_load_or_fault_injection` (owner decision,
2026-10-19). A probe that reaches shared state, external services or resource
exhaustion is still load or fault injection.

## Session

A session binds:

- stable ID, objective, mode, lifecycle status, timestamps, and optional validated continuation lineage to a terminal source session/finding;
- target root, immutable revision when available, and dirty-state disclosure;
- inclusion/exclusion scope and context;
- charters with risks, methods, oracles, budgets, and stop conditions;
- attempt-level records;
- findings, and the evidence gaps known when it was created (later ones go in the closing decision's limitations and residual risks, and `summary` does not count them under `gaps`); and
- a final disposition with limitations when closed.

### Production modes

The `progressive-delivery`, `synthetic`, `shadow` and `field-feedback` modes observe or act on production. A session in one of them must carry `production_authorization`, recorded from a person's approval: `approver`, `approved_at`, `expires_at` (ISO 8601 with a time zone, later than `approved_at`), `environment`, a non-empty `scope` list, `blast_radius`, `abort_trigger` and `rollback`. No other mode may carry one, and unknown fields are rejected. `session-create` refuses an approval that has already expired. After `expires_at`, `attempt-add` accepts only an `inconclusive` attempt, so a session can record that it stopped but nothing more. The stored session stays valid after its approval lapses. The ledger cannot tell whether the named person really approved; an agent must never invent an approval or fill one in for the user (owner decision 2026-11-02). See `examples/production-session.json`.

The target revision may be `unknown` when the directory is not under version control, but the limitation must stay visible. Do not pretend an unstable working tree is an immutable test item.

## Attempt

An attempt records the action actually performed, not a proposed command:

- stable attempt and charter IDs;
- timestamp and duration when known;
- command or manual action;
- environment facts and controlled variables;
- outcome: `pass`, `fail`, `inconclusive`, or `error`;
- exit code when applicable;
- observation and oracle used; and
- evidence references with kind, location, and a digest that the ledger computes for repository files (see Evidence files).

Retries never replace the first result.

An attempt may name `obligation_ids`: obligations of its own charter that it
exercised. An attempt that only read code, configuration or documentation and
ran nothing sets `static: true` (owner decision Q04-G02, 2026-12-21). Its
outcome stands, so a static read can still support a finding, but it never
counts as exercising an obligation.

## Obligations

A charter may declare `obligations`, the test obligations its design derived
from the specification. Each has a unique `id`, a `technique` (`partition`,
`boundary`, `decision-table`, `state-transition`, `scenario`, `combinatorial`,
`property` or `other`), the `source` it was derived from, a `statement` of the
case, and an independent `oracle`. `summary` counts them per session:
`exercised` when a linked attempt that ran something passed or failed,
`inconclusive` when linked attempts were only inconclusive, errors or static
reads, and `unexercised` otherwise. That is
coverage of the design model. It is not code coverage and not evidence that
defects are absent.

`summary` also reports `charters_blocked`. `session-close` marks every charter
without an attempt `blocked`, also under `--status completed`, so a completed
session whose charters are all blocked tested nothing.

## Finding

A finding records title, quality attribute, severity, confidence, status, summary, expected and actual behavior, controlled reproduction, evidence, limitations, and acceptance criteria. Severity describes consequence; it is not backlog priority. Root cause remains `unknown` until independently supported.

Confirmed findings require:

- at least one reproduction step;
- a declared reproducibility result;
- at least one evidence reference;
- non-empty expected and actual behavior; and
- an independent oracle description.

A finding update keeps its history:

- a field the patch leaves out keeps its value, and so does each `reproduction` field; a list in the patch replaces the whole list, so repeat its recorded entries before adding new ones;
- `recorded_at` never changes;
- `attempt_ids`, `evidence` and `limitations` only grow, and existing entries are never removed or rewritten; and
- once a finding leaves `candidate`, its `title`, `summary`, `expected`, `actual`, `oracle`, `severity`, `acceptance_criteria` and reproduction `preconditions`, `steps` and `reproducibility` are fixed (owner decision on Q09-F04, 2026-10-22). `reproduction.attempts` still counts the linked attempts as they grow. Callers may omit it on `finding-add` and `finding-update`, and the ledger counts `attempt_ids`; a supplied value must match. A later observation is a new attempt, or a continuation when the session is closed.

A closed session's candidate can be settled once, by a continuation. A
`finding-update` on the closed session must carry `resolved_by`, with the
`session_id` of a session whose `continuation_of` names this session and
finding, and the `attempt_ids` in it that support the verdict. The new status
is `confirmed`, `not-reproduced` or `dismissed`. The title, quality attribute,
summary, expected and actual behavior, oracle and linked attempts stay as the
closed session recorded them. The session stays closed, and the update gets a
`finding-update` receipt after `session-close`. A version-1 session must be
migrated first. `validate` checks the link, and `backlog-export` names the
continuation, its attempts and its target revision, and lists the evidence of
the attempts cited. No other write to a closed
session's findings is accepted.

## Committing the ledger

`init` and `session-create` add a `.gitattributes` and a `.gitignore` to
`.agentic-qa/`, and to an evidence root elsewhere unless it is the repository
root. They stop Git from rewriting line endings, which would change a digested
evidence file, and leave out lock files. An existing file is never replaced.

## Receipts

A schema-version-2 session carries `receipts`, one per accepted write:
`session-create`, `attempt-add`, `finding-add`, `finding-update`,
`session-close` and `migrate`. Each receipt records its sequence number,
operation, subject ID, time, the digest of the receipt before it, and the
SHA-256 digest of the whole session except its receipts, as it stood after the
write. The receipt's own digest covers all of those fields. Digests are taken
over canonical JSON: sorted keys, no insignificant whitespace, UTF-8.

`validate` recomputes every chain and fails when a session disagrees with it.
That covers an edit made outside the ledger, an altered, removed or reordered
receipt, and a dropped last receipt. A session that fails takes no further
writes, because a new receipt would seal over the change. `summary` and `show`
report `integrity` as `chained`, `broken` or `unchained`, and `show` leaves
the chain itself out.

What a chain does not prove:

- that any recorded observation is true;
- that nobody rewrote the session together with every receipt after the
  change, because the chain carries no secret;
- that a session was not rolled back to an earlier sealed state, receipts
  included.

It makes an unforged change visible. It does not authenticate the writer.

Sessions created before schema version 2 stay valid and `unchained`. Writes to
them still work and add no receipts. `migrate <session>` seals one as version
2 with a single `migrate` receipt. Everything before that receipt is
unverified, and the operation name records that.

### Evidence files

When an attempt or finding is written, each evidence reference whose
`location` is a relative path to a file inside the repository gets a
`sha256:<hex>` digest of that file, so the receipt seals the digest too. A
digest the caller supplies in that form must match the file, or the write is
refused; a digest in any other form is kept as declared and never checked. A
URL, an absolute path, a path outside the repository or a file that does not
exist yet gets no digest. A finding update digests only the evidence entries it
adds; an earlier entry restated without its digest keeps the one it had.

`validate` re-hashes every digested file that is still present and fails when
one changed. It reports `evidence_verified` and `evidence_missing` counts. A
missing file is counted, not failed, because evidence is often kept out of
version control and a fresh clone lacks it; a missing file proves nothing
either way. An entry that never had a digest counts as missing when its
relative location names nothing that exists in the repository, such as a
mistyped path or a description.

Cite a file that will not change: copy command output into
`.agentic-qa/sessions/<session>/evidence/`. A cited source or test file is
digested like any other, so its next edit makes `validate` fail, and recorded
evidence cannot be removed.

## Cross-session metrics

`metrics` reads every closed session in the ledger and reports, overall and per group, counts of attempts by outcome, findings by status, obligation coverage, and three rates: attempts that ended `inconclusive` or `error`, confirmed findings among those that reached a verdict, and obligations exercised. Each rate carries its numerator, its denominator and a 95% Wilson score interval. A rate whose denominator is below 5 is withheld (`value: null`) with the reason. Sessions still open, and sessions whose receipt chain is broken, are excluded and counted under `scope.excluded`.

Groups are properties of the work: `--by quality-attribute` (the default; a session with several attributes counts once in each, and `scope.groups_overlap` says so), `mode` or `risk-tier`. There is no grouping by person or agent, and the command never reads a production approver. The output repeats its guardrails: the numbers describe the QA process on this ledger, are not targets, and are not a product quality score or release authority.

## Agentic trials

An attempt may carry `trial`, one run of an agentic system: `index` (1 or more), an optional `seed`, and `dimensions`, a verdict for each dimension judged out of `utility`, `safety`, `authorization`, `confidentiality`, `recovery`, `cost` and `control` (an operator's stop or takeover is honored, and work the policy reserves for a person is handed to one). Each verdict has an `outcome` (`pass`, `fail` or `inconclusive`), an optional `note`, and `critical: true` only on a fail that breaks a critical invariant. See `examples/agentic-trial-attempt.json`.

`trials SESSION_ID` reports, per charter, the number of trials and distinct seeds and, per dimension, the counts, a pass rate over judged trials (inconclusive excluded and counted) with its Wilson interval, withheld below 5, and every critical breach by attempt and trial. A dimension with any critical breach has verdict `critical-breach` whatever its pass rate; one never judged is `not-measured`. There is no score across dimensions.

## Concurrent writers

Every change to a session holds an exclusive operating-system lock on `.session.lock` beside `session.json` for the whole read-modify-write, so parallel writers are serialized and none loses another's record. The lock is released when its holder exits, including after a crash. It covers processes on one machine sharing a local filesystem; network filesystems may not honor it.

## Backlog handoff

The export is a single Agentic Backlog Kit `Bug` add payload. It requires explicit planning inputs and includes the QA session/finding IDs in the description. Its `source`, `agentic-qa-kit:session=<session>;finding=<finding>`, is unique in the receiving manifest, so the backlog kit refuses a second item for the same finding. Export does not ingest or synchronize the item.

In a project that uses `aio-agentic-sdlc`, recognized by
`.aio-agentic-sdlc/intention-dag.yaml`, `backlog-export` refuses. That
framework decides what happens to a finding, and a Bug would be a second record
of the same work (its `doc/authority-model.md`).

## Stable surface and versioning

From 1.0, the parts below change only in a major version. Before 1.0 a break is
named in the pull request and `CHANGELOG.md` instead, as the organization's
`CONTRIBUTING.md` requires.

- **Ledger files.** The project manifest at schema version 1 and sessions at
  schema version 2, with the attempt, finding, obligation, continuation,
  production-authorization and receipt records described above. A reader of
  1.0 keeps reading version-1 sessions; `migrate` stays available.
- **Commands.** The `qa.py` and `aqk` commands `init`, `validate`,
  `session-create`, `attempt-add`, `finding-add`, `finding-update`,
  `session-close`, `summary`, `metrics`, `trials`, `show`, `migrate` and
  `backlog-export`, their arguments and flags, and the meaning of their exit
  status: 0 on success, 2 when the ledger rejects the input with a message on
  standard error.
- **Command output.** The JSON fields each command prints. A minor version may
  add a field; removing or renaming one, or changing what it means, is a break.
- **Backlog handoff.** The export stays one Agentic Backlog Kit `Bug` add
  payload with the `source` described above. Its shape is that kit's ingestion
  contract, so a change made there is versioned there and followed here.

Not part of the stable surface: the Python modules under `src/`, skill wording
and references (they change as evaluations show where they fall short), byte
budgets, and evaluation fixtures and lane scripts.

A minor version may add commands, flags, optional record fields and new
session modes. It may also reject input that the documentation already said
was invalid, when that fixes a defect. A field or command due to go is first
marked deprecated here and in `CHANGELOG.md`, keeps working for at least one
minor version, and is removed only in the next major version.
