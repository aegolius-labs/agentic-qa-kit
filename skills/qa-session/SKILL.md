---
name: qa-session
description: Plan and execute a bounded QA session against a codebase, recording exact attempts, observations, oracles, evidence, and candidate findings. Use for exploratory, functional, regression, static, integration, or scoped non-functional testing, including checking whether one behavior holds by running the narrowest existing tests under a time or attempt limit; do not use to claim release approval or to fix defects unless separately requested.
---

# Bounded QA session

1. Load repository instructions, `.agentic-qa/manifest.json` when present, and only the selected session/charter. Confirm revision and dirty state.
2. Without a reviewed charter, write: risk, quality attribute, objective, scope, method, independent oracle, minutes/attempt budget, evidence, stop conditions.
3. Verify authorization and prerequisites right before each effect. Authorized existing local checks may run; dependency installation, source/test edits, external services, live-account browsers, sensitive data, load/fault injection and production each need their own scope and approval. A bounded concurrency probe of the target's own local commands in a disposable temporary directory, touching nothing else, is a local check.
4. Prefer the narrowest canonical command. Record tool/runtime version, configuration, fixture/data identity, locale/time, seed/order, services, network.
5. Record every executed attempt with `attempt-add` (`scripts/qa.py`, shapes in plugin-root `examples/`), including first failures and retries. Cite evidence copied under the session's `evidence/`, not a live file. Never let a later pass replace an observation, or an exit code decide a verdict. Check each ledger write's exit status before the next; never chain writes with `;`.
6. Compare observations with the declared oracle. Create a candidate finding only when expected and actual differ within scope. Its limitations only grow: omit "not reproduced". Distinguish product, test/oracle and environment failure, flakiness and missing evidence.
7. Route suspected product defects to `$qa-reproduce`. Stop on budget, authorization boundary, evidence contamination, target drift, critical invariant breach, or an invalid environment.
8. Return scope/revision, charter status, attempts, outcomes, evidence paths, candidates, gaps, budget used, next action.

Read [session-design](references/session-design.md) for charters, retries, production modes or risky techniques, and the one pack needed: [functional-design](references/functional-design.md) for specified rules, ranges, states or flows; [performance](references/performance.md) for speed, [resilience](references/resilience.md) for faults, [accessibility-i18n](references/accessibility-i18n.md) for access or locales, [data-integrity](references/data-integrity.md) for keys, invariants or paging, [suite-trust](references/suite-trust.md) for flaky tests, [observability](references/observability.md) for logs or diagnosis, [agentic-systems](references/agentic-systems.md) for AI agents.
