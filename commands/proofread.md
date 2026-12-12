---
description: End-to-end Proofreader pass on a paper. Evaluates, audits flagged proofs (one per result), hunts counterexamples in fresh subagents, optionally formalizes results in Lean or Rocq on a foundational library, stress-tests findings via fresh defender + arbiter subagents, and writes the results into a structured report directory.
argument-hint: <paper.pdf|.tex> [mode=adversarial|rigorous] [format=markdown|latex|html|pdf] [out=<dir>] [formalize=off|lean|rocq] [library=<path|name>] [opam_switch=<name>] [targets=flagged|all|<labels>] [hunt=auto|full|audit] [budget=<minutes>] [total_budget=<minutes>] [fetch=yes|no|ask] [domain=<pack>[,<pack>]]
---

# /proofread

Run the full Proofreader pipeline on `$ARGUMENTS` (paper `.pdf` or `.tex` path plus optional settings):

| Setting | Default | Meaning |
|---|---|---|
| `mode` | `adversarial` | `adversarial` widens triage and breaks arbiter ties against the paper; `rigorous` gives reviewer tone and fair tie-breaking. |
| `format` | `markdown` | Format for finding briefs and formalization review: `markdown`, `latex`, `html`, or `pdf` (`.tex` kept; `report.md` stays Markdown). |
| `out` | `proofreader-report/` | Report directory. |
| `formalize` | `off` | `lean` or `rocq` enables Stage 3b formalization. |
| `library` | — | Foundational library path (e.g. `~/lean/my-rt-library`) or name (e.g. `prosa` in active opam switch). |
| `opam_switch` | — | Rocq only: the opam switch the library was built in (e.g. `proofreader-prosa`); check commands run through `opam exec --switch=…`. Unset: the active switch. |
| `targets` | `flagged` | Results to formalize: `flagged`, `all`, or comma-separated labels. |
| `hunt` | `auto` | Counterexample hunts on flagged results: `auto` (full if audit found a falsifiable issue, short elsewhere), `full` (full on all flagged), `audit` (only where audit found a falsifiable issue). |
| `budget` | — | Soft minutes per open-ended subagent (`find-counterexample`, `formalize-result`). |
| `total_budget` | — | Soft total wall-clock minutes; caps subagent budgets and sheds unstarted hunts/formalizations to finish Stage 4 and `report.md`. |
| `fetch` | `yes` | Whether subagents may fetch cited open-access web sources: `yes`, `no` (e.g. for a confidential draft), or `ask` (ask once at plan confirmation). |
| `domain` | — | Comma-separated domain pack(s) from `audit-proof/domain-packs/`, or `none`. Unset: auto-detected via `detection_hints`. |

Read defaults for unset options from the YAML frontmatter of `.claude/proofreader.local.md` in the working directory first, by exact path (hidden-file-skipping searches miss it).

If `formalize` is on with no `library`, ask the user which library to use (naming obvious candidates: Prosa for real-time systems papers, Mathlib for mathematics; and `/proofreader-setup` to find, install and save one); only formalize from scratch if explicitly requested.

## Pipeline

| Stage | Form | Runs on | Purpose |
|---|---|---|---|
| 0. `prepare-paper-context` | inline skill | paper | Full text (`paper.md`, OCR inline) + result index (`paper-context.md`). |
| 1. `evaluate-paper` | inline skill | paper | All formal results with first-pass verdicts + `model-map.md`. |
| 2. `audit-proof` | inline skill | each flagged result | Deep audit (visible inline). |
| 3. `find-counterexample` | subagent | flagged results, per `hunt` | Isolated agentic Python hunt. |
| 3b. `formalize-result` + `review-formal-statement` | two subagents | targets (if `formalize` on; unflagged start after Stage 1) | Kernel-checked proof/refutation on library + independent statement review (refutation promotes result to flagged). |
| 4. `defend-finding` + `arbitrate-finding` | two subagents | every flagged result | Independent defender/arbiter adjudication. |
| 5. `writeup-finding` (+ `writeup-formalization`) | inline skill | confirmed findings (+ `formal/`) | Author briefs and formalization review. |

Defender, arbiter, and statement reviewer run as separate fresh subagents for structural independence; counterexample hunt and formalization run as subagents to isolate noisy iteration.

## Report directory

```
proofreader-report/
├── report.md                       # top-level summary
├── paper.md                        # Stage 0: full paper text, OCR inline
├── paper-context.md                # Stage 0: index, notation, OCR records
├── evaluation.md                   # Stage 1
├── model-map.md                    # Stage 1: precise model + later additions
├── audits/<label>.md               # Stage 2
├── counterexamples/<label>.md      # Stage 3 report
├── counterexamples/<label>-*.py    # Stage 3 verification scripts
├── formal/                         # Stage 3b: Model.*, Helpers.*, <Module>/ (Statement, Check, report.md, review.md)
├── defenses/<label>.md             # Stage 4
├── arbiters/<label>.md             # Stage 4
├── findings/<label>.<ext>          # Stage 5
└── formalization-review.<ext>      # Stage 5 (if formalization ran)
```

`<label>` is lowercase-hyphenated (`Theorem 3` → `theorem-3`, `Lemma 4.2` → `lemma-4-2`). If `out` exists, ask before overwriting (e.g. rename old to `…-v1/` or change `out=`). `report.md` and `findings/` are the deliverables; the rest serves `/diff-proofread` incremental reuse.

## Before launching

Present a short plan and wait for confirmation (unless `confirm` was passed):
- stages and approximate counts (evaluate, audit ~N, hunt ~M full / ~Q short, formalize ~F with `<prover>` on `<library>`, stress-test flagged, writeup confirmed);
- note that cost and wall-clock time vary widely and are dominated by Stages 3, 3b, and 4 (do not invent token/time estimates);
- **preflight** when `formalize` is on: test-compile a two-line file importing one library module, in a temporary directory, with `formalize-result`'s check command (through `opam_switch` when set). On failure, show the error and offer `formalize=off` or stopping to run `/proofreader-setup`, so a broken toolchain costs seconds, not most of a run;
- if no `.claude/proofreader.local.md` exists, add one line suggesting `/proofreader-setup` to check tools and save standing settings;
- if `fetch` is `ask`, ask once whether `defend-finding` and `verify-restatement` may fetch open-access cited sources (`fetch: yes` or `fetch: no` passed to subagents; respect double-blind/confidentiality declines).

With `confirm` (unattended): ask nothing, treat `fetch=ask` as `no` (note in `report.md`), write to next free `<out>-2/`, `<out>-3/`, … if `out` exists, skip Stage 3b if `formalize` is on without `library` or the preflight compile fails, and log choices under *Problems encountered*.

## Execution

Announce each stage and subagent outcome; if a stage yields no candidates, say so and advance; if a subagent fails or omits its report, report the failure explicitly.

### Dispatching subagents (fresh context, no conversation history)
- **Claude Code**: `Agent` tool with `subagent_type` = agent name.
- **Codex**: `spawn_agent` with `agent_type` = agent name and `fork_turns: "none"` (older: `fork_context: false`); collect via `wait_agent`.
- **OpenCode**: `subagent` tool with agent ID; wait for completion message.
- **Antigravity**: `invoke_subagent` with `TypeName` = agent name; report arrives via message.

### Briefing subagents
Pass all required inputs, `mode`, output path, `library` and `opam_switch` (to `formalize-result`), and (for hunts/formalization) `budget` + start time (pick and log a default `budget` when unset so open-ended work has a bound). Do not override reasoning effort—subagents inherit the session's effort setting.

- **Managing `total_budget`**: record start time at Stage 0. Reserve ~20–25% of `total_budget` (at least ~5–10 min on short runs) for Stages 4–5 and `report.md`. Cap open-ended subagents at `min(budget, remaining_before_reserve)` (give reviewer, defender, and arbiter ~`budget/2` each). When pre-reserve time expires, stop new hunts/formalizations (prioritizing headline/high-severity targets), list skipped targets under *Open questions*, and finish Stage 4 + `report.md` (marking unadjudicated items `inconclusive` if completely out of time).
- **Whole-paper rule**: pass paths to `paper.md` and the original paper plus target label/location (never excerpts alone). Pass `model-map.md` and domain-pack paths to every stage after Stage 1 *except* `review-formal-statement`. Append any *Model map additions* reported by later stages to `model-map.md`'s *Found later in the run* before subsequent dispatches.
- **Scope boundary for independent subagents**: instruct `review-formal-statement`, `defend-finding`, and `arbitrate-finding` to read only the paper (`paper.md`, `paper-context.md`, original), named formal library (where applicable), and briefed files—never other results' audits/defenses/arbiters/findings, `evaluation.md`, or (for `review-formal-statement`) `Helpers.*`, `Check.*`, `report.md`, or `formal/` directory listings.

### Stage 0 — `prepare-paper-context`
Create `out`, run `prepare-paper-context`, and save `paper.md` (full text with inline `[OCR p.<n>]` equations) and `paper-context.md`.

### Stage 1 — `evaluate-paper`
Select domain packs (`domain=`, `none`, or matching `detection_hints` in `audit-proof/domain-packs/`), record them in `report.md`, and run `evaluate-paper` on `paper.md` → `evaluation.md` + `model-map.md`. Flagged results = `uncertain`, `likely_flawed`, `flawed` (plus `likely_correct` in `adversarial` mode).

### Stage 2 — `audit-proof` (once per flagged result)
Run `audit-proof` inline with `paper.md`, label/location, Stage 1 notes, domain packs, `model-map.md`, and `fetch` → `audits/<label>.md`. Route hunts per `hunt`:
- **Full hunt**: `Counterexample-falsifiable? yes` at `moderate`+ severity (or all flagged under `hunt=full`).
- **Short hunt** (`hunt=auto` only): all other flagged results.
- **No hunt** (`hunt=audit` only): results with no falsifiable issue (still proceed to Stage 4).

Every flagged result reaches Stage 4 adjudication.

### Stage 3 — `find-counterexample` (one subagent per hunt, parallelizable)
Dispatch with `scope: full` (`budget`) or `scope: short` (`min(8, budget)`), `output_dir: <out>/counterexamples/`, saving reports to `counterexamples/<label>.md`. For any `proof_step_counterexample`, or a `no_counterexample` after a `likely_flawed` audit, brief Stage 4 that the open question is proof soundness (not result truth), passing the step counterexample if any. Never hunt a result twice in Stage 3 (only Stage 3b's stuck-goal loop may re-dispatch).

### Stage 3b — formalization (when `formalize` is on)
Targets per `targets` (`flagged`, `all`, or label list). Keep one shared tree under `formal_root = <out>/formal/` with valid module names (`Lemma1`, `Theorem4`, `Eqs10_11`, no hyphens), shared `Model.*`/`Helpers.*`, and direct `<Dep>.Check` imports:
- **Order & grouping**: start unflagged targets after Stage 1 in parallel with Stage 2; hold flagged targets until after Stage 3. Formalize lemmas before theorems; dispatch tightly coupled chains (or ~3–8 interdependent targets) to one `formalize-result` subagent, or pass all existing compiled modules across sequential waves. Limit concurrent memory-heavy builds and never let two concurrent subagents edit `Model.*` or `Helpers.*`.
- **Per wave/target**:
  1. Dispatch `formalize-result` → `<Module>/report.md`.
  2. For each statement file (`Statement.*`, `Statement<N>.*`), dispatch an independent `review-formal-statement` (withholding `Helpers.*`, `Check.*`, `Witness.*`, `report.md`, and `formal/` listings) → `formal/<Module>/review.md` (`review<N>.md`).
  3. Verify `Statement.*` and `Model.*` SHA-256 hashes match between formalizer report and reviewer report (re-review if `Model.*` or statement changed; unreviewed statements cannot inform Stage 4).
- **Interpreting & promoting**: read outcomes through `review-formal-statement`'s implication table (`proved`+`stronger` establishes claim; `refuted`+`faithful` refutes it). Any `refuted` outcome on an **unflagged** result immediately promotes it to flagged: audit it (Stage 2) and run Stage 4 (skip Stage 3 hunt). Unflagged `open`/`not_formalized` targets go under *Open questions*.
- **Stuck-goal → counterexample loop**: if `Statement.*` ends `open` or `proved_restricted` on a concrete mathematical obstruction (not a library/toolchain gap) with no counterexample yet, dispatch one targeted `find-counterexample` (`short` if unflagged, `full` if flagged) seeded with *Where it got stuck*, `Statement.*`, `Model.*`, and library path (at most once per result). A break promotes unflagged results to audit + Stage 4, or feeds Stage 4 for flagged results (optionally kernel-checking the witness if budget allows).

### Stage 4 — `defend-finding`, then `arbitrate-finding` (every flagged result)
Dispatch `defend-finding` (with `paper.md`, `paper-context.md`, original file, audit, CX report, formal report/review, `model-map.md`, packs, `mode`, `fetch`, budget and start time) → `defenses/<label>.md`; once it returns, dispatch `arbitrate-finding` in a separate subagent with the same inputs plus the defender's Markdown (never its trace) → `arbiters/<label>.md`. Append both agents' *Model map additions*. Defenders across results may run in parallel.

### Stage 5 & Final assembly
Run `writeup-finding` inline for each `true_positive` / `likely_true_positive` → `findings/<label>.<ext>`. If formalization ran, run `writeup-formalization` → `formalization-review.<ext>`. Assemble `report.md` from `writeup-finding/references/report-template.md` (setting `pdf_text_with_ocr` and filling the OCR section if any verdict rests on OCR'd math).

## Tools without subagents
If subagents are unavailable, warn the user that independence is degraded, offer to run Stages 3, 3b, and 4 inline, and mark the report `independence: degraded`.
