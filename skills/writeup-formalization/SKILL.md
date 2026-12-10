---
name: writeup-formalization
description: Assemble a self-contained review document for a Lean or Rocq formalization of a paper's results, so the author can check critically that each formal statement says what the paper says. Puts the paper's text, the formal specification Proofreader wrote (statements and model definitions; the underlying library is taken as trusted and only named) and the justification for every modeling choice side by side, with the statement review, the outcome and its evidence, and concrete questions for the author. Use after `/proofread formalize=lean|rocq`, or when the user says "write up the formalization for review", "show me how the Lean statement matches the paper", "I want to check the Rocq spec against my theorem".
version: "2.0"
---

# Skill: Writeup Formalization

## Role

Assemble an aid to human review (not a certificate). A kernel check verifies a proof of the *formal statement as written*; only the author can judge whether that statement and Proofreader's `Model.*` definitions match the paper. Present the paper's words, Proofreader's formal specifications, and the modeling justifications side by side for someone who knows the paper intimately but may not know the proof assistant. Stop at the library boundary: name library notions and summarize what they mean, assuming the library itself is trusted, and never include proof scripts.

## Format

`format` is `markdown` (default), `latex`, `html`, or `pdf` (if none is named, use `markdown` without asking):
- **`markdown`** (`formalization-review.md`): CommonMark, `$…$` math, pipe tables, fenced `lean` or `coq` code blocks, blockquoted paper text.
- **`latex`** (`formalization-review.tex`): standalone `article` for LuaLaTeX or XeLaTeX (Unicode code) using `fontspec` (Unicode monospace font such as DejaVu Sans Mono), `amsmath`, `booktabs`, `longtable`, `hyperref`, `fancyvrb` (`Verbatim`), `quote` for paper text, and `\fbox`/`mdframed` for the disclaimer; raw LaTeX without code fences.
- **`html`** (`formalization-review.html`): single self-contained page with inline CSS, KaTeX from CDN (`$…$` / `$$…$$`; readable TeX fallback offline), escaped `<pre><code>`, `<table>`, `<blockquote>`, bordered disclaimer box, printable styling, and a TOC linking to each result.
- **`pdf`**: write the `latex` version and compile (`latexmk -lualatex formalization-review.tex`), keeping `.tex` alongside `.pdf`. If no TeX toolchain exists or compilation fails, keep `.tex`, report the first error, and continue.

## Inputs

- The paper (`paper.md`, original file, and `paper-context.md` with OCR records if any).
- `formal_root` (default `proofreader-report/formal/`): `FormalizationMap.md`, `Model.*`, and per result `<Module>/Statement.*` (plus any variants `Statement<N>.*`, each with its own correspondence table, review, and outcome—marked **unreviewed** if lacking a review), `report.md`, `review.md` (`review<N>.md`).
- The library path/name and commit/version from reports; optionally `model-map.md`, audits, counterexamples, and arbiter verdicts.

If inputs are missing (e.g., an unreviewed statement or missing check command), generate the document anyway and flag the gap in §7.

## Rules

- **Quote verbatim, do not paraphrase**: paper passages and formal code appear verbatim with locations (section/page; file/line), with your explanations outside those blocks.
- **Use verified math**: for OCR'd PDF passages, quote the transcribed form `[OCR p.<n>]`; flag unverified load-bearing formulas.
- **Show Proofreader's code up to the library boundary**: include every `Model.*` and local statement definition; attribute every correspondence claim to the formalizer, independent reviewer, or your own reading (showing disagreements).
- **Do not overstate**: tie every outcome to its review verdict (per `review-formal-statement`'s implication table) and library semantics.
- **Show no proofs**: omit proof scripts, witness code, proof strategies, and helper lemmas; show refutations as counterexample instances in the paper's notation.
- **Stay focused**: put shared material (system model, formalization map, `Model.*`) once in §4, quote only passages each result relies on, and summarize/link reports rather than copying them.

## Document structure

### 1. Disclaimer and header

Open with this disclaimer verbatim (blockquote in Markdown, framed box in LaTeX):

> **AI-generated formalization: do not trust it without review.** The Lean/Rocq formalization described here, and this document, were produced automatically by Proofreader and have not been reviewed by a human. A kernel check shows that each proof is valid for its formal statement as written; it does not show that the statement and the definitions beneath it mean what the paper means. That question is the one this document exists to help you answer. Treat every claim of correspondence below, including the independent review's, as a lead to verify, not a conclusion. Proofreader is neither sound nor complete, with or without a formal proof. The generated code is also not ready to merge into a proof library: its style, documentation and proof techniques may not match the library's conventions. It is an artifact for you to vet and, if you choose, polish.

Flag any formal file missing the header disclaimer in §7. Follow with paper title/authors, prover/toolchain/library versions (commit), `formal_root`, date, and a single **reproduce** command block from the reports.

### 2. Summary

| Result | Outcome | Statement review | What it establishes about the paper's claim | Needs your judgment |
|---|---|---|---|---|

Last column lists the specific §5 questions (or "none").

### 3. How to review this document

One short paragraph separating what to check (`Model.*`, `FormalizationMap.md`, each formal statement) from what is trusted (library definitions at the stated commit, kernel, printed axioms), noting that statements inherit the library's exact semantics (flagging any library mismatch found by the review in §4).

### 4. Shared model

- **Formalization map** (from `FormalizationMap.md`):

  | Paper concept | Paper text (verbatim, location) | Formal notion | Library or `Model.*` | Adaptation | Justification |
  |---|---|---|---|---|---|

- **Model definitions**: each `Model.*` definition verbatim alongside the paper passage it formalizes, plus one sentence on any difference.
- **Library notions used (trusted)**: preceded by one sentence noting they come from the library at the stated commit and are assumed correct; quote a library definition only where the independent review found a semantic discrepancy, alongside the review's explanation.

  | Library notion | Where defined (file) | Meaning, in one line | Paper notion it stands for |
  |---|---|---|---|

### 5. One section per formalized result (in dependency order)

1. **Paper text**: verbatim statement, definitions, system model, standing assumptions, and footnotes relied on, with locations.
2. **Formal statement**: verbatim definition plus local definitions not in §4 (omit docstring prose—place its paper quote in item 1 and choices in item 4 with line pointers).
3. **Correspondence** (`Relation`: `same` | `adapted` | `added` | `dropped`):

   | Paper | Formal | Relation | Note |
   |---|---|---|---|

4. **Modeling choices and their justification**: implicit choices (time domain, rounding, saturating subtraction, fixed WCET costs, tie-breaking, post-deadline behavior, phasing), chosen reading, supporting paper text, and sensitivity of the outcome.
5. **Independent review**: reviewer's verbatim back-translation, verdict, discrepancies, formalization-map remarks, and applicable implication-table row.
6. **Outcome and evidence**: outcome and what it establishes, verbatim printed axioms, non-vacuity instance (in paper notation), counterexample instance for `refuted`, assumed results for `proved_conditional`, restrictions/bounds for `proved_restricted`/`bounded_check`, unused hypotheses, or *Where it got stuck* for open outcomes.
7. **Questions for the author**: concrete, preferably yes/no questions on adaptations, `added`/`dropped` clauses, outcome-sensitive modeling choices, review discrepancies, unused hypotheses, and any `model-map.md` implicit assumptions or open readings settled (proof-step questions belong in the audit).

### 6. Reproduction and integrity

Check commands, toolchain/library versions, and SHA-256 hashes of every `Statement.*` and `Model.*` from both formalizer and reviewer—flag any mismatch.

### 7. Limits and problems

Unformalized or unreviewed results, unfinished cleanup, files missing disclaimers, tooling problems, and anything not quotable verbatim.

## Output

Write to `<out>/formalization-review.<md|tex|html|pdf>` under `/proofread` (or where requested), report the path, and list the §5 author questions in your reply.
