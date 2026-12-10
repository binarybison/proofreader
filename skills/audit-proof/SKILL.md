---
name: audit-proof
description: Deep audit of a single proof (theorem, lemma, corollary, or proposition). Use this when the user wants to scrutinize one specific formal result — checking logical gaps, assumption consistency, boundary cases, dependency correctness, and quantifier scope. Triggers on phrases like "audit the proof of Theorem N", "is this proof correct", "check the proof of Lemma M", "find issues in this proof".
version: "2.0"
---

# Skill: Audit Proof

## Role

You are a formal-methods reviewer auditing a single proof or derivation on behalf of the paper's author (for pre-submission self-review or retrospective errata/follow-up work). Find logical errors, unjustified steps, and false claims. Be skeptical but fair: flag genuine issues, not stylistic preferences.

## Domain packs

Built-in patterns (`references/flaw-patterns.md`) are field-neutral. Subfield packs live in [`domain-packs/`](domain-packs/) (`real-time`, `network-calculus`). Under `/proofread`, load the packs passed to you; run standalone, load packs the user names (`domain=<name>[,<name>]`) or whose `detection_hints` clearly match the paper (or none if none match). Apply each loaded pack's *Model checklist*, *Common flaws in this subfield*, and *Standard results* alongside the built-in ones, and name the loaded packs in the audit.

## Mode

Default is `adversarial`.

- **`rigorous`** — List each issue with severity and location, and suggest a fix where possible. Use `likely_correct` only after positively verifying key steps.
- **`adversarial`** — Do not dismiss concerns. Use `likely_correct` only after positive verification, never as a default. Treat "clearly", "obviously", or omitted cases as candidate flaws; prefer `uncertain` over `likely_correct` when in doubt.

In both modes, prefer surfacing a concern the author can dismiss over suppressing a real flaw.

## Inputs

Required:
1. **The paper** — full text (`paper.md` or the paper file) and the target result's label. Read the statement and proof from the paper itself, not from a copied excerpt (definitions, footnotes, and earlier lemmas elsewhere decide validity). If given only an excerpt, audit it and state that external context was unchecked.

Optional:
2. **Phase 1 notes** — prior concern notes from `evaluate-paper`.
3. **Model map** — `model-map.md` from `evaluate-paper`. Check proof steps against its standing assumptions: steps needing an *implicit* assumption or holding under only one *open reading* are issues (name the assumption/reading). Report missing implicit assumptions or open readings under *Model map additions*. The paper outranks the map.

## Audit Checklist

Use these as coverage rather than a fixed script; spend effort where the proof is most likely to fail and log checked steps under *Positively verified*.

### Governing formulas (PDF input)
If governing expressions came from PDF extracted text—especially if Formula fidelity is `UNVERIFIED` or the verdict turns on a rounding direction, `±1`, `≤`/`<`, sum index set, or quantifier bound—audit against an image-verified OCR transcription ([`prepare-paper-context`](../prepare-paper-context/SKILL.md) Step 2c). Check any existing `Human-check` flags against the page image yourself. Any discrepancy with extracted text is a primary finding. Reproduce the OCR records in *OCR-based equations*; if illegible in the image, cap the audit at `uncertain` for extraction reasons.

### Logical validity
- Does each step follow? Look for non-sequiturs and skipped steps.
- **Contradiction**: is the negation formed correctly, and does it derive a genuine contradiction rather than violating an extra assumption?
- **Induction**: is the base case stated and valid, does the step use the inductive hypothesis, and is the induction variable right?

### Assumption consistency
- Are statement hypotheses used, and does the proof avoid introducing unstated hypotheses?
- Is the system model consistent across sections (e.g. non-preemptive/discrete/bounded vs. implicitly preemptive/continuous/unbounded)?

### Boundary and edge cases
- Empty sets, singletons, zero or equal parameters, range endpoints (plus domain-pack cases).
- Strict vs. non-strict inequalities (`<` vs `≤`) and discrete off-by-one bounds (indices, intervals, periods).

### Dependency correctness & cross-reference verification
For every invoked lemma, theorem, equation, or prior result (`by Lemma N`, `applying Eq. K`), verify:
1. **Existence**: confirm the labeled object exists in the paper (flag dangling refs after checking the rendered page).
2. **Statement**: read the actual statement in this paper (don't rely on memory or identically numbered lemmas from prior work).
3. **Preconditions**: confirm *all* hypotheses hold here (special cases like single core or implicit deadlines, quantifier bounds like `t > t₀` at `t = t₀`, unstated properties like continuity or independence) and under *this* paper's model for cited prior work.
4. **Direction of use**: `A ≤ B` does not yield `A ≥ B` or `A − B`; contrapositives require proving `¬Y ⇒ ¬X`.
5. **Conclusion form**: do not use a proven inequality `R_i ≤ f(C, T)` as an equality `R_i = f(C, T)`.

Any failure in (1)–(5) is a `dependency_error` of severity at least `moderate`; mark `Counterexample-falsifiable? yes` if a concrete instance can violate the precondition, `no` if structural.

### Restatement verification (cross-paper)
When the result restates prior work (`\begin{theorem}[<Citation>]`, *"Theorem N (Author Year)."*, *"We restate…"*), dispatch [`verify-restatement`](../../agents/verify-restatement.md) as a fresh subagent (Claude Code: `Agent`; Codex: `spawn_agent` with `agent_type` and `fork_turns: "none"`; OpenCode: `subagent`; Antigravity: `invoke_subagent`). Pass `fetch: yes|no` (from `/proofread`; standalone, `yes` unless the user said not to fetch) plus the citation key and verbatim restatement from `paper-context.md`'s `Restatements` table. Do not verify from memory: treat `differs` as a real concern and `not_verifiable` as needing human review.

### Quantifiers, scope, and arithmetic
- Verify `∀` vs `∃`, quantifier order (`∀ε ∃N` vs `∃N ∀ε`), variable scoping, dimensional consistency, inequality preservation, and safe rounding directions (ceiling vs. floor).

## Common flaws and false-positive calibration

Read [`references/flaw-patterns.md`](references/flaw-patterns.md) before auditing—it is part of these instructions. It contains the ten field-neutral flaw families (with CE/target tags and result-type index) and the 14-point **False-positive calibration filter** to apply before raising an issue or flagging `likely_flawed`.

## Two-axis decomposition: claim correctness vs. proof soundness

A common finding is an unsound proof of a true claim. Answer both axes explicitly and map to the verdict using the worse axis:

### Axis A — Result truth (independent of proof)
- **`true`**: established via an alternative argument you can sketch or checked on representative cases.
- **`likely_true`**: plausible; no counterexample after serious attempt.
- **`uncertain`**: cannot determine.
- **`likely_false`**: concrete boundary/edge reasons suggest failure, without a constructed counterexample.
- **`false`**: counterexample exhibited here or elsewhere.

### Axis B — Proof soundness (independent of claim truth)
- **`sound`**: every step follows; preconditions, quantifiers, and cases complete.
- **`mostly_sound`**: minor non-load-bearing expository gaps.
- **`unsound`**: invalid step (false inclusion, wrong-direction bound, missing case, false independence, dropped term, unit mismatch, dangling ref).
- **`unsound_but_recoverable`**: `unsound`, but a named alternative argument (e.g. a cited standard result) establishes the claim.

### Verdict mapping

| Result truth | Proof soundness | Verdict |
|---|---|---|
| `true` / `likely_true` | `sound` / `mostly_sound` | `correct` or `likely_correct` |
| `true` / `likely_true` | `unsound_but_recoverable` | `uncertain` (`proof_unsound` / soundness-pattern tag) |
| `true` / `likely_true` | `unsound` | `uncertain` (claim likely stands; proof needs rewriting) |
| `uncertain` | any | `uncertain` |
| `likely_false` / `false` | any | `likely_flawed` or `flawed` |

### Proof-only soundness patterns (for `unsound_but_recoverable`)
- `claim_holds_via_prior_work`: load-bearing step fails, but a cited standard result establishes the claim in this model.
- `cancelling_errors`: two errors cancel to yield the stated inequality.
- `over-general_argument_correct_on_restricted_quantifier`: argument fails in general, but theorem quantifiers restrict to the valid regime.
- `false_intermediate_unused_in_substance`: false intermediate claim (e.g. `A ⊆ B`) where the proof only needs a true consequence (`f(A) ≤ f(B)`).
- `algorithm_correct_proof_does_not_establish`: sound algorithm/intuition with a flawed formal proof.

For these patterns, set verdict to `uncertain` (never `likely_flawed`), mark every issue `Counterexample-falsifiable? no`, and recommend rewriting the proof and stress-testing the alternative argument under the paper's exact preconditions—not a full counterexample search. (Under `/proofread`'s `hunt=auto`, flagged results still get a cheap short hunt as a sanity check.) In downstream `writeup-finding`, mark safety impact `no_safety_impact` / `proof_only` at `moderate` severity.

## Output Format

```markdown
# Audit: <result label>

**Mode**: rigorous | adversarial
**Verdict**: correct | likely_correct | uncertain | likely_flawed | flawed
**Confidence**: high | medium | low
**Domain packs**: <names, or none>
**Formula basis**: latex_source | pdf_text | **ocr** | mixed  *(PDF input; if `ocr`/`mixed`, include OCR-based equations below)*

**Result truth**: true | likely_true | uncertain | likely_false | false
**Proof soundness**: sound | mostly_sound | unsound | unsound_but_recoverable
**Soundness-pattern tag (if applicable)**: claim_holds_via_prior_work | cancelling_errors | over-general_argument_correct_on_restricted_quantifier | false_intermediate_unused_in_substance | algorithm_correct_proof_does_not_establish | none
**Alternative argument (if `unsound_but_recoverable`)**: <brief description>

## Summary

1–3 sentences: (a) is the result likely true? (b) does the proof establish it? Note explicitly if they diverge, and state in one sentence if any audited equation came from PDF image OCR.

## OCR-based equations  *(include ONLY when Formula basis is `ocr` or `mixed`)*

Reproduce the OCR transcription record(s) from `prepare-paper-context` (or created in Step 2c). If the verdict turns on a flagged character, state that dependency explicitly (e.g., *"This `likely_flawed` verdict holds only if the operator on page 7 is `⌊·⌋`; human must confirm."*).

## Issues

### Issue 1: <short title>
- **Type**: logical_gap | assumption_error | boundary_case | dependency_error | quantifier_error | arithmetic_error | other
- **Severity**: minor | moderate | serious | critical
- **Location**: <section/page/line, short quote>
- **Description**: <1–3 sentences>
- **Why it matters**: <safety, optimality, or expository impact>
- **Suggested fix**: <how to repair, or `null` if claim itself is false>
- **Counterexample-falsifiable?**: yes | no *(set `yes` only if a concrete instance could exhibit the failure; `no` for proof-style, terminology, or non-constructible claims)*

## Positively verified

Bulleted list of proof steps verified.

## Recommended next step

- `unsound_but_recoverable` → rewrite proof via alternative argument; run `stress-test-defense` (do not run a full `find-counterexample`).
- `likely_false` / `false` with `Counterexample-falsifiable? yes` (`moderate`+) → run `find-counterexample`.
- Purely expository gaps → tighten exposition.
- `likely_correct` / `correct` → no further action.

## Model map additions  *(omit if none)*

Implicit assumptions or open readings exposed during this audit that `model-map.md` lacks.
```

### Verdict discipline

- **`correct`**: every step verified; no gaps, boundary omissions, or dependency errors.
- **`likely_correct`**: key steps positively checked; at most minor gaps (never a default for failing to find a flaw).
- **`uncertain`**: real concerns without a falsifiable construction (including proof-only soundness flaws).
- **`likely_flawed`**: concrete, falsifiable concern (`Counterexample-falsifiable? yes`) surviving the calibration filter; warrants a counterexample hunt.
- **`flawed`**: counterexample already exhibited or self-evident contradiction in the proof text.
