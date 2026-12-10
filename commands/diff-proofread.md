---
description: Compare Proofreader audit outcomes between two versions of a paper. Shows what was fixed, what regressed, what's new, and what's unchanged -- useful for revision rounds, before/after responding to reviewers, or tracking convergence across drafts.
argument-hint: <old-paper.pdf-or-tex> <new-paper.pdf-or-tex> [mode=adversarial|rigorous] [domain=<pack>]
---

# /diff-proofread

Compare Proofreader outcomes between two paper versions from `$ARGUMENTS` (two paths, plus optional `mode=`, `domain=`, and `format=` flags parsed as in `/proofread`).

## Why this exists

Re-running `/proofread` from scratch wastes context and yields noisy diffs. `/diff-proofread` reuses unchanged audit and formal artifacts, re-runs only modified proofs or models, and highlights fixes, regressions, and stable verdicts.

## Inputs

Two paths, each a `.pdf`, `.tex` (single or main file), or an existing `/proofread` report directory (`report.md`, `evaluation.md`, `audits/<label>.md`, etc.). Reuse report directories directly; run `/proofread` on raw papers first.

## Steps

### 1. Establish both reports
If either input is a raw paper, run `/proofread` (`out=proofreader-report-old/` or `proofreader-report-new/`) using identical `mode` and `domain` on both sides.

### 2. Match results across versions
Match v1 and v2 results by identical label first (`Theorem 3` ↔ `Theorem 3`), then by statement-text similarity for renumbered/renamed results (ask the user if ambiguous). Flag added (v2-only) and removed (v1-only) results.

### 3. Classify each matched pair

| v1 verdict | v2 verdict | Class | Implication |
|---|---|---|---|
| `flawed` / `likely_flawed` | `correct` / `likely_correct` | **Fixed** | Issue resolved. |
| `flawed` / `likely_flawed` | `uncertain` | **Partially fixed** | Severity reduced; concerns remain. |
| `correct` / `likely_correct` | `flawed` / `likely_flawed` | **Regression** | Edit introduced a new issue (highest priority). |
| `correct` | `correct` | **Stable** | Unchanged. |
| `flawed` | `flawed` | **Unfixed** | Issue persists. |
| (no v1 entry) | any | **New result** | Added in v2. |
| any | (no v2 entry) | **Removed result** | Dropped in v2; verify intentional. |

Also diff `result_truth` and `proof_soundness` independently (from [`audit-proof`](../skills/audit-proof/SKILL.md)) to surface proof-only rewrites (e.g. `unsound` → `sound` with `result_truth = true`).

### 4. Diff issues within pairs
For persistently flagged pairs, match issues by location + type to distinguish unfixed issues from newly introduced ones in the same proof.

### 5. Produce the diff report

```markdown
# Proofreader Diff: <paper title> v1 → v2

**v1**: <path or report dir>
**v2**: <path or report dir>
**Mode**: <mode>
**Date**: <ISO>

## Headline
- **Fixed**: N | **Regressed**: M | **Unfixed**: K | **New issues**: J | **Removed results**: L
*(If M > 0, start review at Regressions.)*

## Regressions (highest priority)
- **<Result label>**: v1 → v2 verdict; what changed and likely cause.

## Fixed
- **<Result label>**: v1 → v2 verdict; apparent fix (proof rewrite, precondition, etc.).

## Unfixed (carried over)
- **<Result label>**: still flagged; link v1 finding brief.

## Two-axis decomposition transitions
- **<Result label>**: e.g., `(likely_true, unsound) → (likely_true, sound)`.

## New results in v2
- **<Result label>**: v2 verdict.

## Removed results
- **<Result label>**: present in v1, absent in v2.

## Stable results (no change)
- Bulleted list of unchanged results.
```

### 6. Recommended next steps
- Regressions → re-audit modified proofs; consider reverting regressions.
- Unfixed → consult v1 finding briefs.
- New issues → confirm with `/stress-test-defense`.

## Caching and incremental computation

When v1 is a saved report directory:
1. Compare each v2 result's verbatim proof text in `evaluation.md` against v1's `evaluation.md`.
2. If byte-for-byte identical, copy `v1/audits/<label>.md` forward without re-running `audit-proof`—**except** when `model-map.md` changed in a standing assumption, boundary case, or open reading that the result uses (re-audit it and report model-map diffs).
3. Re-audit normally if the proof text changed.
4. Carry forward `formal/` artifacts (`Model.*`, `Helpers.*`, `FormalizationMap.md`, `<Module>/`) whenever the result's *statement* and used `Model.*` definitions are unchanged (regardless of proof edits), re-running their check command to confirm they still compile. If a statement or used `Model.*` definition changed, its formalization and statement review are stale.

If v1 was a raw PDF without saved report directories, suggest keeping report directories in version control alongside drafts.

## Limitations

- Heuristic matching on renumbered theorems may require user confirmation.
- Both versions must use the same domain pack(s).
- LLM stochasticity causes minor prose variation; treat only substantive deltas (verdict or issue changes) as signals.
