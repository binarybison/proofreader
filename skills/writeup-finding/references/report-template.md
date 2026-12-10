# Template: `report.md`

Top-level summary written by `/proofread`. Fill applicable sections; omit conditional sections (*only when*) that do not apply. `<ext>` is the run's `format` extension.

```markdown
# Proofreader Report: <paper title>

**Mode**: rigorous | adversarial
**Date**: <ISO date>
**Paper**: <path>
**Formalization**: off | <prover> on <library @ version>

## Summary

- What the paper claims: 1–2 sentences and headline results
- Formal results: <N total>, <K flagged>, <C confirmed flaws>
- **Extraction basis**: latex_source | pdf_text_clean | pdf_text_with_ocr
- **Domain packs**: <names> | none

Stage outputs: [paper text](paper.md) · [evaluation](evaluation.md) · [model map](model-map.md) · [audits/](audits/) · [counterexamples/](counterexamples/) · [formal/](formal/) · [defenses/](defenses/) · [arbiters/](arbiters/) · [findings/](findings/) · [formalization review](formalization-review.<ext>)  *(omit `formal/` and the formalization review when formalization was off)*

## OCR-based equations  *(only when PDF input had OCR'd equations)*

Each image-transcribed equation with its OCR record and `Human-check` line for single-place author verification.

## Confirmed findings

`true_positive` and `likely_true_positive` verdicts, marking proof-only flaws *proof only*.

- **<label>**: one-line description. → finding · audit · arbiter · formal (if any)

## Formal evidence  *(only when formalization ran)*

| Result | Outcome | Statement review | What it establishes about the paper's claim |
|---|---|---|---|

One row per statement file: `Statement.*` first, then variants labeled by reading (mark any unreviewed variant *unreviewed*).

A compiled proof is not a certificate: assurance depends on the statement and library definitions matching the paper; verify in [formalization review](formalization-review.<ext>).

## Errors in examples and figures  *(only when Stage 1 found any)*

Inconsistencies in worked examples, figures or tables (not formal results, not adjudicated), from `evaluation.md`'s cross-cutting concerns, with locations and the likely intended value.

## Open questions

`inconclusive` verdicts (with what resolves each) and `open` / `not_formalized` formalizations (with where each got stuck).

## Dismissed concerns

`likely_false_positive` / `false_positive` verdicts with dismissal reasons, so future runs do not re-flag them blindly.

## Proof-style concerns only

Flagged results without a confirmed finding where concerns are purely expository: suggested rewrites, hunt outcome, and arbiter verdict. Confirmed proof gaps belong under *Confirmed findings*.

## Run record

If `total_budget` was set, give it alongside total elapsed wall-clock time and any skipped/shortened stages or targets. Then one row per dispatched subagent (including failures): stage, result label, budget given (minutes, default vs. capped), wall-clock and tokens (or `n/a`), and whether it stopped on budget.

## Problems encountered

Subagent *Problems encountered* entries (tool failures, missing inputs, unretrieved sources, build failures) — gaps in the run, not in the paper.
```
