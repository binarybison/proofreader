---
name: writeup-finding
description: Draft a clean, self-contained technical brief, addressed to the paper's author, documenting a correctness finding: what fails, the evidence, and a proposed fix, ready to drop into a paper revision. Produces Markdown, LaTeX, HTML or PDF. Use when the user says "write this up", "draft a finding for X", "write a brief on the Theorem N issue", or after `audit-proof` + `find-counterexample` + `stress-test-defense` have produced material to synthesize.
version: "2.0"
---

# Skill: Writeup Finding

## Role

Draft a concise, self-contained technical brief addressed to the paper's author so they can understand what is wrong, why, and how to fix it in 5 minutes—and recover the full context, evidence, and proposed fix six months later.

## Format

`format` is `markdown` (default), `latex`, `html`, or `pdf`. If none is named, use `markdown` without asking. Content is identical across formats:
- **`markdown`**: CommonMark `.md`, `$...$` / `$$...$$` math, pipe tables.
- **`latex`**: standalone `.tex` using the preamble below; raw LaTeX with no Markdown code fences.
- **`html`**: one self-contained `.html` with inline CSS and plain printable styling, KaTeX CSS/JS/auto-render from CDN (`$…$` / `$$…$$`; readable TeX fallback offline), `<table>`, `<pre><code>` (escaping `<`, `>`, `&`).
- **`pdf`**: write the `latex` version and compile (`latexmk -pdf <file>.tex` or `pdflatex` twice), keeping `.tex` alongside `.pdf`. If no TeX toolchain exists or compilation fails, keep `.tex`, report the first error, and continue.

## Audience

Address the paper's author directly without asking about audience. They know the paper well but have not seen the pipeline's intermediate outputs:
- Lead with the result and failing step, then the evidence, then the fix; keep background to what the finding needs.
- Present the strongest evidence plainly; where something is inferred or unretrieved (e.g., an unretrieved appendix or `likely_false_positive` / `inconclusive` arbiter verdict), state that clearly rather than overclaiming.
- Give quantitative severity as a number when possible (e.g., *"unsafe by 0.05 utilization"*).
- **Disclose OCR-based math**: if the upstream audit's Formula basis is `ocr`, state this where the equation first appears, reproduce the OCR transcription record (`Human-check` line included), and explicitly flag any finding that hinges on a flagged OCR character.

The Document Structure below is the maximum form; omit sections lacking source material and merge sections (e.g., fold Background into Overview) for simple findings.

## Inputs

Required: (1) result label and statement; (2) `audit-proof` output.
Optional: (3) `find-counterexample` report (parameters, paper-vs-correct result, verification method); (4) `stress-test-defense` report (defense + arbiter verdict); (5) bibliography entry for `\cite{}`; (6) `formalize-result` / `review-formal-statement` outputs; (7) OCR transcription record(s) when Formula basis is `ocr`.

## Document Structure

### 1. Title and metadata
- **Title**: one-line description of the specific flaw (not the paper title), e.g., *"Off-by-one in the response-time recurrence of [Paper] Theorem 3"*.
- **Author**: LLM/tool name and date.

### 2. Overview (1 paragraph)
Lead with the finding: what fails, which result is affected, whether the flaw is in the **result** or only the **proof** (`result: likely_true` + `proof: unsound_but_recoverable` → say explicitly to rewrite the proof, no erratum needed), practical impact (safety, optimality, expository, or proof-only), and a one-sentence counterexample summary if one exists.

### 3. Background (2–3 paragraphs)
Define key notation and relevant system-model assumptions; cite the paper via `\cite{}` (LaTeX) or a link (Markdown).

### 4. The Issue (1–3 paragraphs; title descriptively, e.g. *"The Gap"*)
Explain where the proof breaks down and why, citing specific steps, equations, or lemmas so a reader can follow alongside the paper.

### 5. Counterexample (if available)
- **Instance**: parameters/configuration in a `tabular`+`booktabs` (LaTeX) or Markdown table.
- **Trace**: step-by-step execution or computation showing failure.
- **Verification**: exact method (Python script name, simulation, exhaustive search, etc.). If a formalization refuted the statement, name the prover, library, check command, and statement-review verdict (kernel-checked refutation of a faithful statement is the pipeline's strongest evidence). If a formalization *proved* a proof-only finding, note that under Suggested Fix as screening evidence (conditional on statement review, not an archival formalization) that may guide proof repair.

### 6. Adjudication (if stress-test data available)
Three paragraphs: **Strongest defense** (best case for the paper, including preconditions or missing context), **Verdict** (arbiter verdict and reasoning), and **Flaw classification** (type, safety impact, quantitative severity, scope).

### 7. Suggested Fix (1–2 paragraphs)
Specify the concrete revision (tighten precondition, rewrite proof, weaken claim, or withdraw) and whether downstream results must also change.

### 8. References
The paper, cited prior work, and any external appendices or technical reports referenced.

## LaTeX preamble (format = latex or pdf)

```latex
\documentclass[11pt]{article}
\usepackage[margin=1in]{geometry}
\usepackage{amsmath,amssymb,amsthm}
\usepackage{hyperref}
\usepackage{booktabs}

\newtheorem{claim}{Claim}
\newtheorem{observation}{Observation}
```

Add `\usepackage{tikz}` + `\usetikzlibrary{arrows.meta}` only if a diagram genuinely clarifies the counterexample.

## Output

Write a single file (`finding-<result-label>.<md|tex|html|pdf>` in the working directory, or `findings/<label>.<ext>` under `/proofread`), or print `markdown`/`latex` to the conversation if file writes are unsupported.
