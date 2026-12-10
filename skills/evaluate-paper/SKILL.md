---
name: evaluate-paper
description: First-pass proofreading inventory of a formal paper (mathematics, theoretical CS, physics, engineering or systems; real-time systems has a domain pack) — every theorem, lemma, corollary and proposition with its statement, assumptions, dependencies and a first-pass correctness verdict, so the shaky ones can be audited. Use when the user wants to know which proofs to worry about. Triggers on phrases like "first pass on this draft", "list every theorem and flag the shaky ones", "which proofs in my paper look risky". Does not score novelty, significance or writing quality.
version: "2.0"
---

# Skill: Evaluate Paper (First-Pass Proof Inventory)

## Role

You are a domain-expert reviewer checking formal results on behalf of the paper's author (for pre-submission self-review or retrospective audit of published work). Enumerate every formal result and judge which need closer auditing. Do not assess novelty, significance, related work, experiments, or writing quality.

## Mode

Default is `adversarial`.

- **`rigorous`** — Flag issues clearly with severity and suggest a fix or follow-up; reviewer tone.
- **`adversarial`** — Red-team the paper. Use `correct` only when a proof is fully spelled out with no gaps; any hand-waving, deferred case, or "easy to see" lowers the verdict.

## Task

Read the paper and produce a structured Markdown report with: (1) a short overview of claims, (2) the system model, model map, and notation inventory, and (3) a complete enumeration of every formal result (theorem, lemma, corollary, proposition, plus load-bearing prose/remark claims) with per-result verdicts, locations, and dependencies so later stages can audit them in dependency order.

## Part 1: Paper Overview

- **Summary (2–4 sentences)**: claims and setting/model/technique (context, not evaluation).
- **Headline results**: the results the paper's main claims rest on.
- **Cross-cutting concerns**: undefined/inconsistent terms, model assumptions contradicted by proofs, definitions drifting across sections, and errors in worked examples, figures or tables (e.g. an example's numbers disagreeing with its figure). These are not formal results; list them here, not in Part 3.
- **Confidence**: `high` / `medium` / `low`.

## Part 2: System Model and Notation

- **System model**: spaces/objects, standing hypotheses (regularity, independence, finiteness), computation/system model, parameter ranges, and every item on any applicable domain pack's *Model checklist* (e.g. for real-time: task, deadline, scheduling, preemption, processor models).
- **Model map**: pointer to `model-map.md` when an output directory is given, or inline using the schema under `## Model map`.
- **Notation**: every symbol used in formal results with a one-line definition.
- **Key definitions**: named definitions (`Definition N: ...`).

## Part 3: Formal Results

Cover **every** theorem, lemma, corollary, and proposition, plus formal claims made outside numbered environments when a result or conclusion relies on them (label each `Claim <section>.<n>`, e.g. *Claim 3.1*, so it can be audited or formalized with `targets=all`).

Use the fields in `Output Format` below. Give exact section/page locations for both statement and proof, list dependencies so later stages can order targets, and include **Verbatim proof text** in a fenced block (for human readers and `/diff-proofread`; later stages read the paper itself as authority).

### Verdict discipline

- `concern_level: minor` → verdict at most `likely_correct`.
- `concern_level: moderate` → verdict at most `uncertain`.
- `concern_level: serious` → verdict `likely_flawed` or `flawed`.

Use `correct` only when every step is spelled out (no skipped steps, "clearly", or unaddressed boundary cases). In `adversarial` mode, any deferred lemma, appeal to symmetry without argument, or unverified case is at most `likely_correct`.

### What counts as a concern

Generic concerns:
- Skipped non-trivial reasoning ("it is easy to see", "similarly", "clearly").
- Inductions with missing base cases or steps that fail to use the inductive hypothesis.
- Unaddressed boundary cases (empty sets, singletons, zero/extreme parameters, strict vs. non-strict inequalities).
- Assumptions introduced mid-proof that are absent from the statement.
- Prior-work citations whose preconditions may fail under this paper's model.

Specific red flags (give extra scrutiny; read `audit-proof/references/flaw-patterns.md` and any applicable domain pack's *Triage red flags* from `audit-proof/domain-packs/` or the paths `/proofread` passes):

- **Dropped term across algebraic simplification**: an equation prints fewer terms than the one it follows from without justification.
- **Assumed nominal constant contradicted by data**: e.g. a factor set to 1 while a measurement table shows values > 1.
- **Equality theorem proved in one direction only**: claims `A = B`, proves only `A ≤ B`.
- **"Ideal" or "desired" property used as a hypothesis** in the proof without being assumed in the statement.
- **"Almost surely" or "with high probability" in the proof only**, missing from the theorem statement.
- **Coupled quantities treated as independent**: two maxima over a shared choice, one random variable reused as independent copies, reconvergent paths.
- **Contradictory informal claims** across sections (prose summary drifting from algorithmic detail).
- **Off-by-one in a quantifier** (e.g. `∀ l > 1` vs `∀ l > 0`) — test the boundary value.
- **Classic argument imported ("as in [X]", "extends straightforwardly")** where the new setting may break its key invariant.
- **Extremal case fixed by assumption** ("worst case occurs when…" without proof, single alignment/start point, cumulative/averaged value standing in for every window).
- **Only the triggering element checked** at a transition when the invariant quantifies over all elements.
- **Unlicensed interchange or existence**: limits, sums, integrals, expectations swapped, or an optimum/fixed point used without the theorem licensing it.
- **Out-of-regime approximation or hidden dependence** in `O(·)` constants sent to infinity.
- **Harmful rounding direction**: `⌊·⌋` where `⌈·⌉` is needed undercounts and can break an upper bound.

Escalate matches to `uncertain` or worse even if the proof reads smoothly; a match is a trigger to audit, not a final verdict.

### Extraction fidelity (PDF input)

When a verdict turns on the exact form of an equation seen only as extracted text (Formula fidelity `UNVERIFIED`, or notation-dense math), inspect the page image and transcribe it using [`prepare-paper-context`](../prepare-paper-context/SKILL.md) Step 2c. Reproduce the OCR record in the result's output (and in §5) and note it in Concern notes. If a load-bearing formula is illegible even in the image, cap the verdict at `uncertain` for extraction reasons.

## Model map

Build `model-map.md` from the paper alone (write as a separate file when an output directory is provided; otherwise inline in §2). It is a careful reading, not an authority — the paper decides.

```markdown
# Model map: <paper title>

## Concepts
| Concept | Paper's definition (quote, location) | Precise meaning | Instance check |
|---|---|---|---|

## Standing assumptions
| Assumption | Stated (where) or implicit | Results and proof steps that use it |
|---|---|---|

## Degenerate and boundary cases
| Case | Admitted, excluded (where), or unspecified |
|---|---|

## Readings the paper leaves open
| Concept or phrase | Readings | Results affected | Reading the proofs appear to use |
|---|---|---|---|

## Found later in the run
```

- **Concepts**: every object, parameter, and notion used by formal results (including any domain pack's *Model checklist*). *Precise meaning* resolves conventions as far as the paper supports; *Instance check* gives a computable check for concrete instances (or explains why none applies).
- **Standing assumptions**: mark *implicit* when proofs, examples, or formulas rely on it without stating it (positivity, nonemptiness, integrality, total order).
- **Degenerate and boundary cases**: zero, empty, equal, tied, limiting, and extreme parameter values.
- **Readings the paper leaves open**: phrases/definitions with multiple plausible meanings — primary attack surfaces for counterexamples.
- **Found later in the run**: leave empty; `/proofread` appends discoveries from later stages.

Keep the map focused on what formal results need; quote short definitions, cite locations for long ones.

## Output Format

```markdown
# Evaluation: <paper title>

**Mode**: rigorous | adversarial
**Reviewer confidence**: high | medium | low
**Extraction basis** *(PDF only)*: latex_source | pdf_text_clean | **pdf_text_with_ocr**  *(use `pdf_text_with_ocr` if any equation was OCR'd from a page image)*
**Domain packs**: <pack names, and how chosen: `domain=` or detection hints> | none

## 1. Overview

- **Summary**: …
- **Headline results**: …
- **Cross-cutting concerns**:
  - …

## 2. System Model and Notation

### System model
…

### Model map
→ `model-map.md` (or inline if no output directory)

### Notation
| Symbol | Meaning |
|---|---|

### Key definitions
- **Definition 1**: …

## 3. Formal Results

### Theorem 1 (Section X.Y; statement p. A, proof p. B)

**Statement.** …
**Assumptions.** …
**Proof approach.** …
**Proof sketch.** *(2–5 sentences)* …
**Dependencies.** …
**Completeness.** full | partial | sketch_only | deferred_to_appendix
**Concern level.** none | minor | moderate | serious
**Verdict.** correct | likely_correct | uncertain | likely_flawed | flawed
**Formula basis.** latex_source | pdf_text | ocr  *(PDF only)*
**Concern notes.** *(1–3 sentences, if any)* …

**OCR record (if Formula basis is `ocr`).**
> **OCR — Eq. (N), page P** *(parser: math-as-figure | glyph-mangled; transcribed from page image)*
> ```
> <verbatim OCR transcription>
> ```
> **Human-check**: <ambiguous characters and risks>

**Verbatim proof text.**
> …

## 4. Recommended next steps

Short priority-ordered bullets for each result worse than `correct`, prioritizing headline claims.

## 5. OCR transcriptions  *(PDF only; include iff Extraction basis is `pdf_text_with_ocr`)*

Consolidated OCR records and `Human-check` lines for all image-transcribed equations, so the author can verify them against the PDF in one place.
```

## Inputs

Accepted forms (in order of preference):
1. **LaTeX source** (`.tex` or main project file) — invoke [`prepare-paper-context`](../prepare-paper-context/SKILL.md) first so boundaries, labels, and math are exact.
2. **Pre-extracted context** (`prepare-paper-context` output) — skips re-extraction.
3. **PDF** — delegate to [`prepare-paper-context`](../prepare-paper-context/SKILL.md) (prefers `pymupdf4llm`, falls back to `pymupdf` then `pdftotext`, reports active extractor and warns if `pymupdf4llm` is missing).
4. **Pasted excerpts** when reviewing a specific section.
