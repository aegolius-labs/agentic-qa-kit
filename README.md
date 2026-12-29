# Agentic QA Kit

Agentic QA Kit is a plugin for evidence-centered software quality assurance, supported on Claude Code, Codex and Antigravity. It equips agents to discover unfamiliar codebases, design risk-based QA work, run bounded sessions, identify and reproduce defects, preserve auditable evidence, and hand confirmed work to a backlog system.

The design is derived from `Modern_Quality_Engineering_2026.md`: quality is a contextual claim supported by versioned evidence, not a test count or a green dashboard.

## Getting started

You need Python 3.11 or later on your path, and Git if your project uses it.
There is nothing else to install.

### Claude Code

```bash
claude plugin marketplace add aegolius-labs/agentic-qa-kit
claude plugin install agentic-qa-kit@aegolius-labs-qa
```

Start a new Claude Code session in the project you want to check. The install
serves both the CLI and the desktop app.

### First run

Ask in your own words. Naming a skill, such as `/agentic-qa-kit:qa-workflow`,
also works.

> Run a bounded QA pass on this project: find the riskiest behavior, test it
> with the existing local commands, and keep the evidence. Stop after 30 minutes.

The agent reads the project, writes a short test plan, runs it, and reports what
it confirmed and what it did not test. It asks before installing dependencies,
changing your code or tests, or touching an external service. It does not fix
what it finds unless you ask.

Follow up with requests such as:

- "Reproduce the candidate finding and tell me if it is real."
- "Close the session and give me the QA report."
- "Make a backlog Bug from each confirmed finding." You supply the impact, effort
  and business value.

### What it leaves in your project

Everything goes under `.agentic-qa/`: `manifest.json` is the project's QA policy,
and `sessions/<session>/` holds each session's record and its evidence files.
Commit the folder to keep the history and share it, or ignore `.agentic-qa/sessions/`
to keep it on your machine. Evidence is raw command output, so check it for
secrets before you commit it.

### Updating

Refresh the marketplace, update, and restart Claude Code:

```bash
claude plugin marketplace update aegolius-labs-qa
claude plugin update agentic-qa-kit@aegolius-labs-qa
```

Claude Code shows the plugin's version as a short commit id, not a release
number: the Claude Code manifests declare no version on purpose, so that each
commit counts as a new version. A GitHub install made before 2026-10-06 is stuck
at `0.1.0` and says it is already up to date; uninstall and install it once.

### Codex and Antigravity

For Codex, add this plugin to a local or repository marketplace and install it
from the Plugins Directory.

For Antigravity, clone this repository and run `agy plugin install ./agentic-qa-kit`
from its parent directory. `agy plugin validate .` (agy 1.3.3) loads all six
skills. It prints `[ok]` even when it skips a skill, so read the processed
count, not the status.

`skills/` is the single source of truth for behavior on every host and is
auto-discovered. Each host reads its own thin manifest: `.claude-plugin/` for
Claude Code, `.codex-plugin/plugin.json` for Codex, `.antigravity-plugin/plugin.json`
for Antigravity. Skill content is never forked per host.

## Included workflows

- `qa-workflow`: orchestrate a full lifecycle or resume at a requested stage.
- `qa-discover`: map the product context, codebase, execution surface, risks, quality attributes, and evidence gaps.
- `qa-session`: plan and execute bounded functional, exploratory, regression, static, integration, or non-functional charters, and production-mode sessions (progressive delivery, synthetic, shadow, field feedback) only under a recorded, unexpired approval.
- `qa-reproduce`: control, repeat, minimize, and classify a suspected anomaly.
- `qa-report`: normalize attempts and findings into an evidence package and QA session report.
- `qa-backlog-handoff`: generate a reviewed Bug payload and optionally feed it to Agentic Backlog Kit.

The skills use the host's existing repository, shell, browser, and connector capabilities. There is deliberately no MCP server ([Q07 decision](docs/q07-mcp-decision.md)): the local ledger supplies deterministic artifact handling while the agent selects the tools already available in the host.

## Local ledger

The agent runs `scripts/qa.py` from the installed plugin, so you normally don't
type these commands. It manages compact JSON session records and never executes
tests on its own. To use it by hand, clone this repository and run it from there:

```bash
python scripts/qa.py init --root PATH_TO_TARGET
python scripts/qa.py session-create --root PATH_TO_TARGET --input session.json
python scripts/qa.py attempt-add SESSION_ID --root PATH_TO_TARGET --input attempt.json
python scripts/qa.py finding-add SESSION_ID --root PATH_TO_TARGET --input finding.json
python scripts/qa.py finding-update SESSION_ID FINDING_ID --root PATH_TO_TARGET --input patch.json
python scripts/qa.py session-close SESSION_ID --root PATH_TO_TARGET --status completed --input decision.json
python scripts/qa.py validate --root PATH_TO_TARGET
python scripts/qa.py summary --root PATH_TO_TARGET --session SESSION_ID
python scripts/qa.py metrics --root PATH_TO_TARGET --by quality-attribute
python scripts/qa.py backlog-export SESSION_ID FINDING_ID --root PATH_TO_TARGET --input backlog-fields.json
```

[examples/](examples/) has a payload for each input. `finding-update.json` is the
`patch.json` above and holds only the fields to change. [docs/contracts.md](docs/contracts.md) has the rules.

Generated target-project state lives under `.agentic-qa/`. A session record binds scope, target revision, charters, attempts, findings, limitations, and decision state. The engine records evidence supplied by the agent; it never turns a tool exit code into a business verdict by itself.

## Backlog boundary

This repository does not manage a backlog. `qa-backlog-handoff` emits one `Bug` item compatible with the Agentic Backlog Kit ingestion contract. In a project that uses `aio-agentic-sdlc` it refuses, because that framework decides what happens to a finding. It does not prioritize, schedule, synchronize, or mutate GitHub. Those actions remain explicit workflows in `agentic-backlog-kit`.

## Limitations

What the current release does not establish, so nobody has to infer it. Each
item names the roadmap entry that tracks it.

- **Behavioral evidence is from single runs.** Every evaluation lane ran each
  case once, on the headless Claude Code CLI, against the skills as written at
  a commit. That shows a behavior can occur, not how often it does, how the
  desktop app behaves, or how a published artifact behaves (Q01-G06, Q02-G03).
  See [evals/README.md](evals/README.md).
- **Adverse conditions are thinly covered.** Dirty worktrees, missing
  runtimes, flaky tests, generated code, external services and permission
  denial were each run once, on small synthetic repositories (Q02-G03).
- **Codex is supported but less evidenced.** The Codex lane's observations are
  inconclusive on provenance (Q10).
- **Antigravity is validated but not exercised.** `agy plugin validate .`
  loads all six skills, but no QA session has run in Antigravity (Q16-G01).
- **The ledger trusts the agent.** It validates structure and history rules
  and seals every session write in a receipt chain. It does not run tests or
  check that evidence says what an attempt claims. Only evidence files inside
  the repository are digested. Whether an attempt ran anything is the agent's
  own `static` mark.
- **Locking is local.** Writers are serialized with an operating-system file
  lock, which network filesystems may not honor.
- **Agentic-system assurance is partial.** Trials, control and rollback
  oracles exist. Estimands, judges, drift, memory and multi-agent oracles, and
  hidden scenario families do not yet (M6).
- **No backlog of its own.** Handoff produces one Agentic Backlog Kit `Bug`
  payload. Ingestion and GitHub synchronization happen in that kit, under its
  plan and confirmation rules.
- **No return path into aio-agentic-sdlc yet.** Inside that framework, a
  finding never becomes a Bug. It reopens the responsible Intention node, or a
  person decides whether it needs a new requirement. The framework's side of
  that contract (Seam B) is built: `aqk-findings` version 1. This kit's export
  (Q17) is not, so there the agent carries the
  finding over by hand, and the framework can't record the reopening.
- **Known open findings** are tracked in [ROADMAP.md](ROADMAP.md), including
  the Q09 self-QA results.

## License

Agentic QA Kit is source-available under the
[PolyForm Noncommercial License 1.0.0](LICENSE.md). Commercial use needs a
separate license; see [COMMERCIAL.md](COMMERCIAL.md).

## Plugin development

For installed testing, install through a local marketplace
(`claude plugin marketplace add ./agentic-qa-kit` from the checkout's parent
directory, then the same `plugin install`), start a new
top-level task, and exercise direct, indirect, incomplete, negative, and
authorization-sensitive prompts. Note that a Claude Code directory marketplace
installs in place, so the install resolves to the working tree; see
`evals/README.md` for what that does and does not evidence.

Development checks:

```powershell
python -c "import sys, unittest; sys.path.insert(0, 'src'); suite=unittest.defaultTestLoader.discover('tests'); result=unittest.TextTestRunner(verbosity=2).run(suite); raise SystemExit(not result.wasSuccessful())"
python scripts/qa.py --help
```

See `ROADMAP.md` for the current checkpoint, dependencies, and acceptance gates.
