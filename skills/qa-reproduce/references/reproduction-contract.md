# Reproduction contract

## Evidence threshold

Confirmation requires all of:

- Exact target revision and dirty-state disclosure, or an explicit identity limitation.
- Preconditions, inputs, and ordered steps.
- Expected and actual behavior with an independent oracle.
- Attempt count and outcome sequence; first failure preserved.
- Environment/configuration facts material to the behavior.
- At least one durable evidence reference.
- Reproducibility classification and confidence.
- Known limitations and untested competing hypotheses.

Repeated execution is not always necessary when one valid execution proves a deterministic invariant breach or irreversible state difference, but explain why the single witness is sufficient. Repeats of a stochastic or concurrency-sensitive result do not become independent evidence merely because there are more runs.

## Updating the finding

Payload shapes are in the plugin root's `examples/`, two levels above the skill's folder: `attempt.json`, `finding-update.json`, and `finding-resolution.json` for a closed session's candidate.

`finding-update` takes a patch, and an omitted field keeps its value. A list replaces the old one, and `attempt_ids`, `evidence` and `limitations` may only grow: repeat the recorded entries in order, then add new ones. Cite test output copied into the session's `evidence/` folder, not the test file. The ledger digests a cited file, so a later edit to it fails `validate`.

Steps, expected, actual and reproducibility must all describe one input. When a smaller witness replaces the original, repeat it first, then update all four in the same patch, because confirming fixes them. Name the input in any count, such as "`55.00 SAVE10` failed 3 of 3".

## Minimization rules

Preserve the failure predicate while reducing one dimension at a time:

1. Input/data.
2. State/setup.
3. Action sequence.
4. Configuration and dependency set.
5. Concurrency/timing perturbation.
6. Environment/service topology.

Re-run the minimized witness and a negative control. If minimization changes the observed mechanism or invalidates the oracle, restore the last valid witness.

## Root cause

Do not infer root cause from the failing line, exception text, or correlated change alone. Record `unknown` or a clearly labeled hypothesis until change isolation, instrumentation, differential behavior, or a verified fix supplies stronger causal evidence.
