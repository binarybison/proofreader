---
name: prepare-paper-context
description: Normalize a paper input (PDF, LaTeX source, multi-file LaTeX project, or pre-extracted text) into a clean structured representation that downstream Proofreader skills can consume. Use this once at the start of any non-trivial Proofreader session so the audit, counterexample, defender, and writeup skills don't each re-parse the source. Especially useful for LaTeX projects, where it preserves theorem-environment fidelity that PDF extraction loses. Triggers on "prepare this paper", "set up context for my .tex source", "extract theorems from this project", or when the user supplies a .tex / project root.
version: "2.0"
---

# Skill: Prepare Paper Context

## Role

Normalize a paper input (PDF, single `.tex`, multi-file LaTeX project, or extracted text) once so downstream skills (`evaluate-paper`, `audit-proof`, `find-counterexample`, etc.) consume a clean representation without re-parsing.

## Source fidelity

Prefer `.tex` source whenever available: `\begin{theorem}...\end{theorem}` boundaries and math symbols are exact, `\ref`/`\label` cross-references can be diffed mechanically, bibliographies are structured, and [`annotate-latex`](../annotate-latex/SKILL.md) can write in-place review comments.

For PDFs (standard for already-published papers without source), make extraction loss visible rather than hiding it:
- Surface extraction warnings (mangled equations, ambiguous theorem boundaries, lost refs, unparsed tables), flag math-dense statements for author verification, and record partial bibliographies without inventing entries.
- Guard against **silently plausible extraction errors**: a `⌈·⌉` read as `⌊·⌋` or `[·]`, a dropped `+1`, `≤` read as `<`, a flipped subscript, or `∀ℓ>1` read as `∀ℓ>0`. Display equations and proofs rendered as embedded images (`math-as-figure`) or with corrupted symbols (`glyph-mangled`) are the highest-risk failure mode; OCR them yourself from the page image (Step 2c) instead of passing broken parser output downstream.

## Inputs

One of: single `.tex` file; main `.tex` file (with `\documentclass`); `.pdf` file; directory (auto-detect `main.tex` / `paper.tex` / `<dirname>.tex`, else largest PDF); or already-extracted text. Optionally an external `.bib` path.

## Process

### Step 1: Identify the input format

- `.tex` → LaTeX (check for `\input{}`, `\include{}`, `\subfile{}`).
- `.pdf` → PDF (use Step 2's extractor probe).
- Directory → main `.tex` if present, else largest PDF.
- Plain text → already extracted; skip extraction.

### Step 2: Extract paper text

**LaTeX** (plain text processing; do not run `pdflatex`):
- Recursively resolve `\input{}`, `\include{}`, `\subfile{}`, keeping file boundaries for error reporting.
- Strip `%` comments outside verbatim environments; preserve any `% PROOFREADER` comments separately.
- Expand `\newcommand` / `\def` best-effort (leave complex macros intact and warn).
- Keep theorem-like environments verbatim with their labels.

**PDF** (probe in order and record the first available tool in `**PDF extractor**`):
1. `python -c "import pymupdf4llm"` — preferred (Markdown structure, headings, lists, tables).
2. `python -c "import pymupdf"` — fallback (plain text).
3. `pdftotext --version` — last-resort fallback.

If the active extractor is not `pymupdf4llm`, add this extraction warning:
> `pymupdf4llm` is the preferred PDF extractor but is not installed in this environment; falling back to `<tool>`. Install with `pip install pymupdf4llm` and re-run for better math/table fidelity.

If none of the three is installed, stop and ask the user to install `pymupdf4llm` (preferred), `pymupdf`, or `pdftotext` (poppler-utils). Heuristically detect sections (numbered headings, all-caps/bold lines) and theorem-like blocks (formatting cues such as `"Theorem 3."`, `"Lemma 2.1"`, italic statements followed by `"Proof."`), and flag any mangled equations.

### Step 2a (LaTeX only): consume `.aux` if present

If a sibling `.aux` exists, parse `\newlabel{thm:foo}{{3}{5}{...}}` (Theorem 3, rendered page 5) into the label topology and `\bibcite{key}{2}` into citation matching. If absent, omit rendered page numbers and note this in Extraction warnings; do not invoke `pdflatex` to generate one.

### Step 2b (LaTeX only): parse bibliography

Parse inline `\begin{thebibliography}` (`\bibitem[<label>]{<key>}`) or external `.bib` (`\bibliography{}`, `\addbibresource{}`), and match `\cite`/`\citet`/`\citep` keys. Mark each entry as *invoked* (cited without reproducing the statement) or *restated* (detected by `\begin{theorem}[<Citation>]`, italic `"Theorem N (Author Year)."` / `"Lemma N ([Smith 2003])."`, or `"We restate ... \cite{key}"`). Restatements go to the `Restatements` table for [`verify-restatement`](../../agents/verify-restatement.md).

### Step 2c (PDF only): detect and OCR missed or mangled equations

Text extractors fail silently on **math-as-figure** (equations/proofs embedded as images) and **glyph-mangled** math (`Σ Ci /Ti`, `□`/``/missing glyphs, flattened ceilings, dropped scripts, collapsed fractions).

**Step 2c.1 — Detect suspect regions:**
- Check `page.get_images()` and `page.get_drawings()` via PyMuPDF for image/drawing content in equation bands with little adjacent text.
- Cross-check prose references (`Eq. (10)` / `Equation (10)`): if no extracted line on that page parses as that equation, treat it as a figure.
- Flag any `□`/``/missing-glyph runs or empty/whitespace display lines.

**Step 2c.2 — OCR from the page image (mandatory in PDF mode):**
1. View the page as an image (vision is the OCR engine; do not pass broken parser text downstream): in Claude Code, `Read` the PDF with `pages: <n>`; in tools without native PDF-page vision (e.g., Codex), render to PNG with `scripts/render_page.py paper.pdf <n>` (writes `paper-p<n>.png`), or `python3 -c "import pymupdf,sys; pymupdf.open(sys.argv[1])[int(sys.argv[2])-1].get_pixmap(dpi=200).save(sys.argv[3])" paper.pdf <n> page.png` (1-based page numbers), or `pdftoppm -png -r 200 -f <n> -l <n> paper.pdf page`.
2. Transcribe verbatim into LaTeX (or Unicode), preserving rounding operators (`⌈·⌉` vs `⌊·⌋` vs `[·]`), relations (`≤` vs `<` vs `=`), `±1` and additive terms, sub/superscripts, and sum/product index sets.
3. Emit a canonical **OCR transcription record** (reproduced verbatim by downstream reports) with a mandatory `Human-check` line naming every ambiguous character and its risk (or `none — all symbols rendered clearly.` if unambiguous):

> **OCR — Eq. (10), page 7** *(parser: math-as-figure; transcribed from page image)*
> ```
> L_i = C_i + \sum_{j \in hp(i)} \left\lceil \frac{R_i}{T_j} \right\rceil C_j
> ```
> **Human-check**: the two `\lceil … \rceil` were rendered tightly and could be brackets `[ ]` or floors `⌊ ⌋` in the original — **verify the rounding direction on page 7**. `hp(i)` index set assumed to be higher-priority tasks; confirm against the page.

**Figures carry facts too.** When a figure states facts a proof or construction relies on (schedule order, table values, diagram cases), transcribe it in the same format titled `OCR — Fig. N, page P`, with `Human-check` naming what the reading depends on.

If a region is genuinely illegible even in the image, do not invent a transcription: mark it `OCR-failed` in the record and cap any dependent result at `uncertain` for extraction reasons.

### Step 3: Build the structured representation

```markdown
# Paper context: <title>

**Source format**: pdf | latex_single | latex_project | text
**Source path**: <path>
**PDF extractor**: pymupdf4llm | pymupdf | pdftotext  *(PDF only; note "(preferred)" or "(fallback — `pymupdf4llm` not installed)")*
**Title**: <title>
**Authors**: <authors>

## Sections

- 1. Introduction (lines L1–L2)
- …

## Formal results

### thm:foo — Theorem 3 (Section 4.1)
- **Type**: theorem | lemma | corollary | proposition | definition
- **Label**: thm:foo (LaTeX) or "Theorem 3" (PDF)
- **Statement**: <verbatim>
- **Formula fidelity**: verified (LaTeX source) | text-extracted (plausible) | ocr (transcribed from page image — see OCR record, human-check flagged characters) | UNVERIFIED (`OCR-failed` — read PDF page N before trusting) — name at-risk equations, page, and link OCR record
- **Proof present**: yes | no | deferred_to_appendix | cited_to_prior_work
- **Proof text**: <verbatim, if present>

## Label / ref topology

| Label | Defined at | Referenced at |
|---|---|---|
| thm:foo | paper.tex:142 (rendered page 5) | paper.tex:89, 203, 305 |

**Unresolved references** (referenced, no matching `\label`): informational only for the author; Proofreader does NOT treat these as flaws.
**Unused labels** (defined, never referenced): informational only.

## Bibliography

| Citation key | Title | Authors | Venue / year | URL or DOI |
|---|---|---|---|---|
| liuLayland1973 | Scheduling algorithms for multiprogramming in a hard-real-time environment | Liu, Layland | JACM 1973 | https://doi.org/... |

## Restatements

| Restated label | Cited as | Citation key | Citation type | Worth verifying? |
|---|---|---|---|---|
| thm:liu-layland-utility-bound | Liu-Layland 1973 | liuLayland1973 | restatement | yes if fetchable |
| thm:dbf-bound | Baruah 2003 | baruah2003 | invocation | no — invocation only |

## Notation table

Extract verbatim if present; otherwise infer best-effort from theorem statements.

## OCR transcriptions  *(PDF only; omit if LaTeX/text or all equations parsed cleanly)*

All Step 2c OCR records in equation-number order, then figure records in figure order.

## Extraction warnings

- Unresolved `\input{}` files, unexpanded complex macros, missing `.aux`, unusual PDF theorem blocks, `OCR-failed` regions, and (if applicable) the `pymupdf4llm` fallback warning.
```

### Step 4: Full text

Produce the complete paper text in reading order: flattened LaTeX, or extracted PDF text with every Step 2c OCR'd equation substituted inline and marked `[OCR p.<n>]`. Keep footnotes, appendices, algorithms, and captions verbatim; do not summarize or paraphrase.

### Step 5: Persist

Under `/proofread`, save the full text as `paper.md` and the structured representation as `paper-context.md` in the report directory. Otherwise save only if requested, as `<paper-stem>.md` and `<paper-stem>.context.md`. Downstream skills accept either a raw paper path (invoking this skill once) or a pre-prepared context file (skipping extraction).
