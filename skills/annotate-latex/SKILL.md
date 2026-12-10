---
name: annotate-latex
description: Inject Proofreader audit findings as comment-only annotations into the paper's LaTeX source so the author can review them in their editor next to the actual proof text. Output is plain `%` comments that do NOT affect the rendered PDF and do NOT require any new packages. Produces a unified diff for review before applying. Triggers on "annotate my LaTeX with the findings", "add audit comments to my .tex", "patch my source with the audit results".
version: "2.0"
---

# Skill: Annotate LaTeX

## Role

Inject Proofreader audit findings (and optional counterexample, stress-test, or writeup references) into the paper's `.tex` source as **comment-only** annotations next to the affected environments, so the author can review them in their editor and track edits via `git diff`.

## Inviolable rules

1. **Comments only**: every annotation line begins with `%` (no `\todo{}`, `\marginpar`, macros, or `\textcolor` that affect the rendered PDF).
2. **No package or preamble edits**: never insert `\usepackage{...}` or modify the preamble.
3. **No content edits**: never alter proof text, theorem statements, or non-comment lines.
4. **No compilation**: never invoke `pdflatex` or any TeX builder.
5. **Diff first, apply on consent**: always show a unified diff and get user approval before editing files.

## Inputs

Required: (1) path to `.tex` source (or main project file); (2) audit findings (`audit-proof` or `/proofread` output).
Optional: (3) counterexample reports; (4) stress-test verdicts (skip `false_positive` findings); (5) writeup brief filenames.

## Annotation format

Every line starts with `% PROOFREADER` for mechanical removal; keep each block to 2–4 tight lines:

```latex
% PROOFREADER [<severity>] [<type>]: <one-line summary>
% PROOFREADER:   <continuation, indented two spaces>
% PROOFREADER:   See <finding-brief-filename> for the full audit.
```

- **Severities**: `minor` / `moderate` / `serious` / `critical`.
- **Types**: issue `type` from the audit (`incorrect_formula`, `missing_precondition`, `dependency_error`, etc.).

Examples:

```latex
\begin{theorem}\label{thm:foo}
% PROOFREADER [moderate] [missing_precondition]: theorem statement is missing the "continuously backlogged" precondition.
% PROOFREADER:   Proof of Lemma 6 requires continuous backlog; current statement only requires backlog.
% PROOFREADER:   See finding-thm-foo.md.
For any task set $\tau$ satisfying ...
\end{theorem}
\begin{proof}
% PROOFREADER [serious] [incorrect_formula]: load-bearing step on line 4 substitutes R^- where R^+ is required.
% PROOFREADER:   Inductive chain uses lower bound where upper bound was established. See finding-thm-foo.md.
... proof body ...
\end{proof}
```

```latex
\begin{equation}\label{eq:bound}
% PROOFREADER [moderate] [incorrect_formula]: constant gamma assumed = 1; Table 2 shows gamma exceeds 1.
R_i \leq C_i + \sum_j B_j
\end{equation}
```

## Placement rules

- Place annotations immediately **after** `\begin{...}` for theorem/proof/labeled-equation environments; group multiple issues on the same environment into one block without interleaving into the statement.
- For a specific equation inside a proof, place the annotation immediately above it; for inline equations, place it above the surrounding paragraph and name the inline location in the text.

## Process

### Step 1: Match findings to source locations
Look up `\label{}` in `.tex`. For PDF-derived audits without labels, match `\begin{theorem}` blocks by statement-text similarity (preferred) or ordinal count; if ambiguous, list candidates and ask the user once.

### Step 2: Compose annotations
- Header line: `% PROOFREADER [<severity>] [<type>]: <one-line summary>` (≤ 100 chars; state the *what*).
- 1–3 continuation lines: `% PROOFREADER:   <detail>` (why and quantitative detail).
- Optional trailing reference: `% PROOFREADER:   See <brief-filename>.`

### Step 3: Produce a unified diff
Present the unified diff without editing the file yet, then ask: *"Apply this diff to <file>.tex? (yes / no / show full diff)"*. Apply with `Edit` only on `yes`; on `no`, leave the diff as the deliverable.

```diff
--- a/paper.tex
+++ b/paper.tex
@@ -141,6 +141,8 @@
 \begin{theorem}\label{thm:foo}
+% PROOFREADER [moderate] [missing_precondition]: theorem statement omits "continuously backlogged".
+% PROOFREADER:   See finding-thm-foo.md.
 For any task set $\tau$ satisfying ...
```

### Step 4: Index file
After applying, write `annotations-index.md` next to the paper:

```markdown
# Proofreader annotations on <paper>

Applied <ISO date>. All annotations are LaTeX comments (`% PROOFREADER ...`)
and do not affect the rendered PDF.

| Location | Severity | Type | Finding brief |
|---|---|---|---|
| `\label{thm:foo}` (paper.tex:141) | moderate | missing_precondition | finding-thm-foo.md |

To remove ALL Proofreader annotations from this file:
    sed -i '/^% PROOFREADER/d' paper.tex
```

The `^%` anchor avoids touching `% PROOFREADER` inside verbatim blocks or string literals; for selective removal, revert individual hunks with `git diff` / `git checkout -p`.
