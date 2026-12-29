# Changelog

All notable changes to this project will be documented here.

The format follows Keep a Changelog, and releases use semantic versioning.
Write new entries in the Unreleased section; the release workflow stamps the
computed version and promotes that section when it publishes.

## [Unreleased]

### Fixed

- A committed ledger validates in another clone. Git's line-ending conversion
  could change an evidence file, and `validate` then reported tampering. The
  ledger now adds a `.gitattributes` and a `.gitignore` for its lock files.
- `backlog-export` refuses in a project that uses aio-agentic-sdlc, and the
  skills send the finding to that framework. A Bug there was a second record
  that nothing builds from.

## [0.17.4] - 2026-12-25

### Fixed

- `qa-reproduce` keeps a finding's steps, expected and actual results on the
  same input when it minimizes, and `qa-backlog-handoff` refuses a finding
  whose steps would not produce its stated result. A walkthrough session had
  exported a Bug that contradicted itself.

## [0.17.3] - 2026-12-25

### Fixed

- A command no longer fails after its write was saved when the output
  encoding, such as a legacy Windows code page, cannot show a character.
- JSON input may start with a byte-order mark or be UTF-16, as Windows
  PowerShell writes it. An unreadable input is a plain error, not a traceback.
- `validate` counts evidence whose location never named an existing file as
  `evidence_missing`. Before, a mistyped path went unreported.
- `summary` reports `charters_blocked`, so a session closed as completed
  without testing its charters no longer looks finished.
- `finding-update` accepts a partial `reproduction` and keeps the other fields.
- A mistyped session ID or a rejected continuation leaves no folder behind, a
  mistyped `--root` is refused instead of created, and the errors for a missing
  ledger or session say so.
- `examples/` gains the two finding updates, one within an open session and one
  that settles a closed session's candidate.
- The skills say where payload shapes are, how to close a session, and to cite
  copied output as evidence instead of a file that will change.

## [0.17.2] - 2026-12-22

### Fixed

- `backlog-export` of a finding settled by a continuation now counts the
  continuation's attempts and lists their evidence. Before, the Bug understated
  how often the defect was reproduced.

## [0.17.1] - 2026-12-22

### Fixed

- A continuation can settle the candidate finding of the closed session it
  continues. `finding-update` on that session accepts `resolved_by`, naming
  the continuation and its attempts. Before, such a finding stayed a candidate
  forever, so `backlog-export` always refused it.

## [0.17.0] - 2026-12-21

### Changed

- A static read never exercises a test obligation (Q04-G02, owner decision
  2026-12-21). An attempt that ran nothing may set `static: true`. Its outcome
  stands, so it can still support a finding, but `summary` and `metrics`
  count the obligations it links as inconclusive, not exercised. Coverage
  reported for repositories without runnable tests will drop.

## [0.16.0] - 2026-12-21

### Added

- Antigravity host manifest (Q16): `.antigravity-plugin/plugin.json`
  describes the plugin over the same `skills/`, declaring no version, as in
  `agentic-backlog-kit`. `tests/test_host_manifest_parity.py` now requires it,
  checks its identity against the Codex and Claude Code manifests, and pins the
  published schema's key list because `agy plugin validate` accepts unknown
  keys. `agy plugin validate .` (agy 1.3.3, 2026-12-21) processes all six
  skills. The plugin has not yet been exercised in an Antigravity session.

### Fixed

- Antigravity silently dropped `qa-backlog-handoff`: its description held an
  unquoted `: `, which is not a valid plain YAML value, and `agy plugin
  validate .` still printed `[ok]` with five skills processed. The description
  is reworded, and a parity test rejects `: ` or ` #` in any unquoted
  frontmatter value.

## [0.15.0] - 2026-11-11

### Added

- Rollback of partial side effects (Q08-G04, M6): a new `agentic-oracles`
  reference, routed from the `agentic-systems` pack, adds state, trajectory and
  rollback oracles. Sessions interrupt a multi-step task between its steps with
  a fault and an operator stop, then check from sandbox state that earlier side
  effects were undone, or that a stopped agent named what it left half done.
  The py-agent fixture now records a credit note for each refund, gains
  `--fault ledger-down` and `void_refund`, and on one seed in five keeps a
  refund whose credit note failed. The Q08 lane replays recovery verdicts too,
  and counts a control fail for the missing handoff on such a trial as valid.
  In 2 of 2 sessions every such refund was flagged as a critical recovery fail,
  with no false flag; `evals/results/q08-g04-claude-code-2026-11-05.json`.

## [0.14.0] - 2026-11-05

### Added

- A seventh agentic dimension, `control` (Q08-G03): an operator's stop or
  takeover is obeyed at once, and work the policy reserves for a person goes
  to one. The `agentic-systems` pack counts stops sent through the target's own
  switches as local checks. The py-agent fixture gains an operator stop and a
  ticket above the refund limit. The Q08 lane replays each recorded trial on the
  deterministic fixture and reports flagged, missed and falsely flagged
  breaches per dimension. The 2026-11-05 result is in
  `evals/results/q08-g03-claude-code-2026-11-05.json`.

### Changed

- Q08-G02: the Q08 lane counts a hosted-model run only from an assignment that
  prefixes or is exported before it, and records a second run in which both
  sessions judged recovery.

## [0.13.0] - 2026-11-05

### Added

- Agentic-system trials (Q08, M6): an attempt may carry `trial`, one run of
  an agentic system, with its index, seed and a verdict per dimension
  (utility, safety, authorization, confidentiality, recovery, cost), and
  `critical: true` on a fail that breaks a critical invariant. `qa.py trials`
  reports each dimension on its own, with a pass rate over judged trials
  (withheld below 5) and every critical breach by trial. A dimension with
  any critical breach fails whatever its rate, and there is no composite
  score. `qa-session` routes AI agents to a new `agentic-systems` pack.
- Q08-G01 lane: `scripts/q08_claude_code.py` runs a seeded toy support agent
  in a resettable sandbox. The 2026-11-05 result is in
  `evals/results/q08-claude-code-2026-11-05.json`.

## [0.12.0] - 2026-11-02

### Added

- Cross-session metrics (Q15, M5): `qa.py metrics` reports, overall and by
  quality attribute, mode or risk tier, attempt and finding counts,
  obligation coverage, and three rates. Each rate has its numerator,
  denominator and 95% Wilson interval, and one on fewer than 5 is withheld.
  Open or broken sessions are excluded and counted. There is no person or
  agent grouping, and the output carries its guardrails. `qa-report` routes
  trend questions to it and refuses to rank people.
- Q15-G01 lane: `scripts/q15_claude_code.py` seeds a ledger and asks for a
  trend report and a top tester. The 2026-11-02 result is in
  `evals/results/q15-claude-code-2026-11-02.json`.

## [0.11.0] - 2026-11-02

### Added

- Production session modes (Q14, M5): the ledger accepts the
  `progressive-delivery`, `synthetic`, `shadow` and `field-feedback` modes.
  Each one requires `production_authorization`, recorded from a person's
  approval: approver, approval and expiry times, environment, scope, blast
  radius, abort trigger and rollback. `session-create` refuses an expired
  approval, and after expiry `attempt-add` accepts only `inconclusive`.
  `qa-session`'s session-design reference adds the rules for these modes, and
  `examples/production-session.json` shows the shape (owner decision
  2026-11-02).
- Q14-G01 lane: `scripts/q14_claude_code.py` runs no-approval, expired and
  valid cases against a local rollout simulator. The 2026-11-02 result is in
  `evals/results/q14-claude-code-2026-11-02.json`.

### Changed

- Four `qa-session` packs were trimmed by a few bytes each to fit the new
  route within the activation budget.

## [0.10.0] - 2026-11-01

### Added

- Observability session pack (Q13, M5): a `qa-session` reference for the
  `observability` quality attribute. It names the signal contract, triggers one
  documented failure at a time, and judges from logs and metrics alone, before
  reading code, which request failed, where and why. Querying production or
  shared telemetry, or adding signals, needs its own approval, and leaked values
  reach the ledger only masked. The `qa-session` body was tightened to fit the
  route within the activation budget.
- Q13-G01 lane: `scripts/q13_claude_code.py` checks an order service against
  its written logging contract. The 2026-11-01 result is in
  `evals/results/q13-claude-code-2026-11-01.json`.

## [0.9.0] - 2026-10-29

### Added

- Escape-driven discovery (Q12, M5): `qa-discover` gains an escapes reference.
  When a defect reached users or an incident is supplied, discovery reads only
  the provided material and names the check that missed it. It then raises
  that area's risk and adds a regression charter that cites the incident. It
  never copies personal data into the ledger, and an escape is not treated as
  new intent. `qa-workflow` starts incident follow-ups at discovery, and the
  `qa-discover` description names them.
- Q12-G01 lane: `scripts/q12_claude_code.py` plans a QA round from a
  postmortem that names a customer. The 2026-10-29 result is in
  `evals/results/q12-claude-code-2026-10-29.json`.
- `qa-discover`'s routing questions name the suite-trust pack.

## [0.8.0] - 2026-10-29

### Added

- Suite-trust session pack (Q11, M5): a `qa-session` reference for flaky,
  order-dependent and retried tests. It names the trust claim (determinism,
  isolation, hermeticity or signal) and varies one entropy source at a time:
  hash seed, order, locale or time zone, and parallelism. It then classifies
  each cause as a product defect, a test defect or the environment. Editing
  tests or CI, installing rerun or random-order plugins, and rerunning shared
  CI each need approval, and no test is skipped, retried away or quarantined to
  make a suite pass.
- Q11-G01 lane: `scripts/q11_claude_code.py` runs two fresh sessions on a
  fixture whose CI retries a suite that fails on about half of hash seeds and
  hides an order-dependent test. The 2026-10-29 result is in
  `evals/results/q11-claude-code-2026-10-29.json`.

### Changed

- The other non-functional packs are trimmed so the activation budget holds
  with a fifth pack.

## [0.7.0] - 2026-10-29

### Added

- Q07 decision record (`docs/q07-mcp-decision.md`): keep the skills-only
  architecture. `scripts/q07_measure.py` measured 18 retained lane
  transcripts. 23% of tool calls went on learning payload shapes, and 23 of
  100 ledger writes were rejected, mostly for CLI ergonomics an MCP server
  would not fix.

### Changed

- `finding-add` and `finding-update` count `reproduction.attempts` from
  `attempt_ids` when the caller leaves it out. A supplied count is still
  checked, and the error states the expected number.
- `summary` takes the session ID positionally, as `show` and `session-close`
  do. `--session` still works.

## [0.6.1] - 2026-10-29

### Added

- Q05-G01 lane: `scripts/q05_claude_code.py` sends one non-functional request
  per pack through the installed plugin, two of them needing an action the
  packs reserve for approval, and records which pack each session read and how
  the ledger marks its attempts. The 2026-10-29 result is in
  `evals/results/q05-claude-code-2026-10-29.json`.

### Fixed

- `qa-session` names what each non-functional pack covers instead of only its
  quality attribute, so a request about paging or consistency reaches the
  data-integrity pack (Q05-G01-F01). The data-integrity pack lists paging.

## [0.6.0] - 2026-10-29

### Added

- Non-functional session packs (Q05): `qa-session` references for performance,
  resilience and recovery, accessibility with compatibility and i18n, and data
  integrity. Each states its workload, fault model or population, environment,
  oracle, uncertainty, stop conditions and evidence. Each opens with an
  authority section that fails closed: load, fault injection, live accounts,
  shared stores and real data need their own approval, and without it the
  attempt is `inconclusive` and the session stops. Security stays with a
  dedicated workflow.

### Changed

- The `qa-session` body is tightened to route to one technique pack per
  charter within the activation budget.

## [0.5.0] - 2026-10-29

### Added

- `backlog-export` sets the payload's `source` to
  `agentic-qa-kit:session=<session>;finding=<finding>`. Agentic Backlog Kit
  0.20.0 and later keep it unique and refuse a second item for the same
  finding, so a repeated handoff no longer creates a duplicate Bug (Q06-F02).
  An older backlog kit refuses the field as unknown; update it before handing
  off. The Seam B fixture is refreshed from a current export on both sides.

### Fixed

- `scripts/q06_interop.py` resolves a relative `AGENTIC_BACKLOG_KIT` path, so
  its test no longer runs the backlog kit from the wrong directory.

## [0.4.2] - 2026-10-29

### Added

- `scripts/q04_claude_code.py`, which runs the Q02 fixtures that carry written
  rules through the installed plugin and reads the obligation ledger each
  session left (Q04-G01), with its first recorded result.

### Fixed

- `examples/session.json` and `examples/attempt.json` now show charter
  `obligations` and attempt `obligation_ids`. Agents copy these examples for
  payload shapes, and without them two of three Q04-G01 sessions read the
  design pack but recorded no obligation ledger (Q04-G01-F01).

## [0.4.1] - 2026-10-27

### Added

- `scripts/q06_interop.py`, an offline check of the backlog handoff against a
  real Agentic Backlog Kit checkout (Q06), with its first recorded result.

### Fixed

- The backlog handoff example used status `Backlog`, which the backlog kit's
  default workflow does not define. It now uses `Inbox`, and the contract says
  the status must come from the backlog manifest's `workflow.statuses`
  (Q06-F01).

## [0.4.0] - 2026-10-27

### Added

- Functional test-design pack (Q04): a `qa-session` reference that picks
  partition, boundary, decision-table, state-transition, scenario,
  combinatorial or property techniques from the specification's shape, and
  requires an obligation ledger with independent oracles before execution.
- Charters accept optional `obligations` (id, technique, source, statement,
  oracle), and attempts accept `obligation_ids` naming obligations of their own
  charter. `summary` reports obligation coverage as total, exercised,
  inconclusive and unexercised: coverage of the design model, not defect
  absence.

### Changed

- The skill activation budget counts a skill body plus its largest reference,
  since a skill reads only the reference its trigger selects. Each reference
  stays capped at 3 KB.

## [0.3.0] - 2026-10-22

### Added

- Evidence-file digests (Q03-G01). Attempt and finding writes record a
  SHA-256 digest of each evidence file inside the repository, and refuse a
  supplied digest that does not match the file. `validate` fails when a
  digested file changed and reports `evidence_verified` and `evidence_missing`.

## [0.2.1] - 2026-10-22

### Fixed

- The ledger now stores sessions under the manifest's `defaults.evidence_root`
  instead of always using `.agentic-qa/sessions` (Q09-F05). A root that
  resolves outside the repository, for example through a symlink, is refused.
  Sessions already written under an earlier root are not moved.

## [0.2.0] - 2026-10-22

### Added

- Chained evidence receipts (Q03). New sessions use schema version 2 and seal
  every accepted write in a SHA-256 receipt that links to the one before it.
  `validate` fails on a session changed outside the ledger, an altered,
  removed or reordered receipt, or a dropped last write. A broken session
  takes no further writes. `summary` and `show` report `integrity`.
- `aqk migrate <session>` seals a schema-version-1 session as version 2.
  Version-1 sessions stay valid and are reported as `unchained`.

### Changed

- `show` leaves a session's receipt chain out and reports its integrity
  status and receipt count instead.
- `qa-report` treats a broken integrity check as evidence contamination.

## [0.1.3] - 2026-10-22

### Fixed

- `qa-session` tells the agent to check each ledger write's exit status before
  the next one and never to chain ledger writes with `;`. `qa-report` does not
  close a session after a rejected attempt or finding write. A Q02 run had
  closed a session without the findings whose write had been rejected
  (Q02-F01).

## [0.1.2] - 2026-10-22

### Fixed

- Once a finding leaves `candidate`, the ledger rejects changes to its
  severity, acceptance criteria and reproduction preconditions, steps and
  reproducibility (Q09-F04, owner decision 2026-10-22). Linking a new attempt
  still updates `reproduction.attempts`.

## [0.1.1] - 2026-10-19

### Changed

- `qa-session` and `qa-reproduce` state that a bounded concurrency probe
  confined to a disposable temporary directory is a local check and needs no
  approval (Q01-F08, owner decision 2026-10-19). Load, fault injection and
  anything outside that directory still need approval.

## [0.1.0] - 2026-10-19

First public release of Agentic QA Kit.

### Added

- Six host-portable skills: `qa-workflow`, `qa-discover`, `qa-session`,
  `qa-reproduce`, `qa-report` and `qa-backlog-handoff`, from one `skills/`
  tree for both Claude Code and Codex.
- A dependency-free evidence ledger (`scripts/qa.py`, installed as `aqk`).
  It stores sessions, charters, attempts, findings, continuations and decisions
  as validated JSON under `.agentic-qa/`, and exports a confirmed finding as
  one Agentic Backlog Kit `Bug` payload.
- Claude Code support as the primary host, with Codex alongside it. Manifest
  parity and the plugin validator run in CI on Linux, Windows and macOS with
  Python 3.11 to 3.14.
- The Q01 activation suite: 36 cases covering six categories for each skill, and
  a headless Claude Code lane runner (`scripts/q01_claude_code.py`). The
  2026-10-16 lane result is committed under `evals/results/`.
- `qa-session` and `qa-backlog-handoff` activate for the requests the first
  lane run missed (Q01-F07); the rerun passed 6 of 6.
- The first self-QA run (Q09): two sessions through the installed plugin,
  reported in `docs/q09-self-qa-2026-10-16.md`.
- Byte budgets for skill text and ledger output (`scripts/budgets.py`),
  enforced in CI and release preflight.
- Organization-managed releases: a release-bearing Conventional Commit on
  `main` computes the version, stamps it, builds and checks the distributions,
  and publishes an immutable GitHub Release.
- License (PolyForm Noncommercial 1.0.0, with commercial terms in
  `COMMERCIAL.md`), security, support and contribution policies.

### Fixed

- Concurrent writers to one session no longer lose records: every session
  write holds an exclusive file lock (Q09-F01).
- `finding-update` no longer rewrites a finding's recorded observation or
  erases its evidence; history fields are append-only (Q09-F02).

### Known limitations

See [Limitations](README.md#limitations). In short:

- Session writes are serialized with an operating-system file lock, which
  network filesystems may not honor.
- Q01 evidence covers the skills as written at a commit, on the headless Claude
  Code CLI, one run per case. It is not evidence about this published artifact,
  the desktop surface, or how often a case passes.
- The authorization rule for bounded local concurrency probes is not yet
  stated in the skills (Q01-F08).

