# Proofreader

An agentic LLM tool for pre-submission self-review of formal proof-based papers. Designed for the author who wants to find the holes in their own proofs before a reviewer — or a later reader — does.

> The name is a deliberate double entendre: the tool proofreads, in the copy-editor's sense, by reading proofs, in the formal sense.

> "Proofreading" here means scrutinizing the *correctness of the formal arguments* — not just typo-hunting. The core is human-language proof scrutiny, executed by an LLM with Python code execution for counterexample search. Since v2.0, an optional stage formalizes selected results in Lean or Rocq on a foundational library you choose, to raise confidence that no counterexample exists. Proofreader screens; it does not certify. Its output is stochastic and *neither sound nor complete* — it can flag results erroneously, and it can miss flaws entirely. That holds even when it produces a Lean or Rocq proof: a proof can compile and still not say what the paper says, and the generated code is not ready to merge into a proof library (see [Limits of formalization](#limits-of-formalization)). We have nonetheless found it useful in practice; every finding still needs the author's judgment.

## What's new in 2.0

See the [CHANGELOG](CHANGELOG.md) for the full list, and *Upgrading from 1.x* there for changed defaults.

- **Optional formalization in Lean or Rocq** on a library you name, with [Prosa](https://prosa.mpi-sws.org/) as the exemplar for real-time systems (`/proofreader-setup` can install Prosa and Rocq for you, or find, build and test another library), with an independent review of every formal statement and a formalization review document for you to check the statements against the paper. A compiled proof is not a certificate; read [Limits of formalization](#limits-of-formalization) before relying on one.
- **Model map.** Stage 1 writes `model-map.md`, the paper's model made precise: what each concept means, which assumptions are stated or only implicit, boundary cases, and readings the paper leaves open. The audit, counterexample hunt, formalizer, defender and arbiter all work from it, and later stages add what they discover.
- **Field-neutral flaw patterns plus domain packs.** The core patterns apply to any formal paper; real-time systems and network calculus knowledge lives in [domain packs](#domain-packs) chosen per paper.
- **More hunting, sharper outcomes.** Every flagged result gets a counterexample hunt (full or short), every stage reads the whole paper, and a counterexample to a proof step is reported separately from a counterexample to the theorem.
- **Unnumbered claims, figures and examples.** Formal claims outside numbered environments are inventoried and checked, figures that carry facts are transcribed for you to verify, and errors in worked examples are reported.
- **Codex, OpenCode and Antigravity** as well as Claude Code; writeups in Markdown, LaTeX, HTML or PDF; budgeted, unattended runs.
- **New defaults:** `mode=adversarial` and `fetch=yes`.
- **Unhobbled harness (refactor).** Under the hood, v2.0 applies the principle of Anthropic's [*Unhobbling agent harnesses*](https://claude.dev/blog/unhobbling-agent-harnesses) (Lance Martin, December 2026): structure added to patch older models' limits often costs more than it helps newer ones. Prompts now state the goal, the reasons behind each rule and what done looks like, rather than prescribing every step. Hard rules remain only where they protect something, such as the defender's, arbiter's and statement reviewer's independence. Subagents inherit your session's reasoning effort, get real time budgets instead of arbitrary caps, and report missing inputs rather than stopping to ask. See [`docs/v2-design.md`](docs/v2-design.md) for what changed and why.

## What it does

Inline **skills** (run in the main conversation), six **subagents** (fresh isolated context), and four **slash commands**: three orchestrators and a setup guide.

### Inline skills

| Skill | What it does |
|---|---|
| `evaluate-paper` | First-pass read: complete inventory of theorems/lemmas with per-result verdicts, so the shaky ones can be audited, plus a **model map** (`model-map.md`): the system model made precise, with each concept's meaning, standing assumptions (stated or implicit), boundary cases and readings the paper leaves open. Every later stage uses it. One call per paper. |
| `audit-proof` | Deep audit of one theorem or lemma. Lists issues by severity. The orchestrator calls this **once per flagged result** (mirroring the original pipeline). |
| `writeup-finding` | Produces a clean brief of a confirmed finding, addressed to the paper's author, in Markdown, LaTeX, HTML or PDF — share with coauthors or keep as a record. |
| `writeup-formalization` | Assembles a review document for a Lean or Rocq formalization: the paper's text, the formal statements and the definitions beneath them, and the justification for each modeling choice, side by side, with the independent statement review and concrete questions for the author. It opens with a disclaimer: the formalization is auto-generated and not to be trusted until a person has checked it; the document is an aid to that review, not a certificate. |

### Subagents

These run in fresh, isolated contexts. The main conversation dispatches them and receives a single report back. The structural independence matters for correctness (see [Why subagents?](#why-subagents) below).

| Agent | What it does |
|---|---|
| `find-counterexample` | Adversarial CX hunt for a flagged result: a full hunt on the audit's attack surfaces, or a short sweep of small instances and boundary values. Writes and runs Python to verify. Isolated context keeps the noisy iteration out of the main conversation. |
| `defend-finding` | Mounts the strongest legitimate defense of the paper against an audit finding. Fresh context means the defender has no idea about the eventual arbiter — and no incentive to soften its case in anticipation. May fetch cited references unless `fetch=no`. |
| `arbitrate-finding` | Impartial adjudicator. Reads paper + audit + defense (+ optional counterexample) with **fresh eyes** and renders a true/false-positive verdict with a flaw taxonomy. |
| `formalize-result` | *Optional.* Formalizes a result, dependency chain, or paper in Lean or Rocq as one shared module tree on a foundational library (e.g. [Prosa](#prosa-the-exemplar-library) for Rocq, or a Lean library), reusing already-proved lemmas across theorems, probing stuck subgoals for counterexamples, and kernel-checking proofs or refutations. |
| `review-formal-statement` | *Optional.* Independently checks that a formal statement says what the paper claims — without seeing whether it was proved — and says what a proof or refutation of it does and does not establish. |
| `verify-restatement` | When the paper restates a theorem from a cited source (`Theorem 1 (Liu-Layland)`), fetches the original (unless `fetch=no`) and compares — detects precondition drift, conclusion strengthening, quantifier-scope changes that propagate through the paper's downstream proofs. |

### Slash commands

| Command | What it does |
|---|---|
| `/proofread <paper.pdf>` | Full pipeline: `evaluate-paper` → `audit-proof` (per flagged result) → `find-counterexample` (per falsifiable audit, in subagents) → optionally `formalize-result` + `review-formal-statement` → `defend-finding` + `arbitrate-finding` (in subagents) → `writeup-finding` (and `writeup-formalization` when formalization ran). Writes a report directory. |
| `/proofreader-setup` | One-time setup: checks PDF extraction, LaTeX and (for formalization) your Lean or Rocq toolchain, installs Prosa and Rocq or finds or builds another library (each install only after you approve it, or as step-by-step commands for you to run), test-compiles it, and saves your standing settings to `.claude/proofreader.local.md`. Run it once per project, or with `check` to verify an existing setup. |
| `/stress-test-defense <result>` | Dispatches the defender subagent, then the arbiter subagent, then synthesizes their outputs. Use when you want to gut-check whether an audit finding is real. |
| `/diff-proofread <old> <new>` | Compares two versions of a draft and reports what was fixed, what regressed, what's new, and what's unchanged. Use it across revision rounds to confirm fixes took and to catch regressions early. |

### Why subagents?

The defender, arbiter, and counterexample-hunter are subagents (not inline skills) for one reason: **structural independence**. The original paper-evaluation pipeline got independence for free by making each role a separate API call; the plugin recreates that property via fresh-context subagents.

- The **defender** has an asymmetric incentive to defend. If it knew the arbiter would later rebut it in the same context, it would soften its case. Fresh context preserves the asymmetric incentive.
- The **arbiter** brings genuine independent judgment because it never produced the audit *or* the defense — it reads both as documents.
- The **counterexample hunt** is long, iterative, and Python-heavy. Isolating it keeps the noise out of the main conversation.

Claude Code, Codex, OpenCode and Antigravity all provide fresh-context subagents. In a tool without them, the orchestrators fall back to running these stages inline and mark the report `independence: degraded`.

Every skill has a **`mode`** knob:

- **`adversarial`** (default): red-team the paper. Don't give yourself the benefit of the doubt. Suited to self-review, where you want to break your own work before someone else does.
- **`rigorous`**: flags issues clearly with severity, always suggests a fix or follow-up. Reviewer tone for journal/conference feedback.

You set the mode by including `mode: rigorous` (or `mode: adversarial`) in your request, e.g. *"Audit the proof of Theorem 3 in rigorous mode."*

## Installation

### Claude Code (recommended)

This repo is a Claude Code plugin. It is not yet published to a public marketplace, so installation is from a local clone. Claude Code requires two steps: register the clone as a local marketplace, then install the plugin from it.

```bash
git clone https://github.com/binarybison/proofreader.git ~/proofreader
# Then from inside any Claude Code project:
/plugin marketplace add ~/proofreader
/plugin install proofreader@binarybison
```

The marketplace name (`binarybison`) comes from `.claude-plugin/marketplace.json` in this repo; the plugin name (`proofreader`) comes from `.claude-plugin/plugin.json`. Re-pull the clone (`git pull` in `~/proofreader`) to update — Claude Code re-reads the plugin from disk, so no reinstall is needed for edits to skill/agent/command Markdown.

After install, skills auto-load on relevant prompts; subagents are dispatchable by the orchestrators or by name; `/proofread`, `/proofreader-setup`, `/stress-test-defense` and `/diff-proofread` are available as slash commands.

**Then run `/proofreader-setup`** in the directory where you will work on your paper. It checks what Proofreader needs, offers to install what is missing, and, if you want formalization, installs Rocq and [Prosa](#prosa-the-exemplar-library) for you (or walks you through it), or finds or builds another Lean or Rocq library, and confirms it compiles.

### Codex, OpenCode and Antigravity

The same skills and agents run in these tools. A small installer translates the plugin into each tool's format (agent definitions, tool names, commands as skills where needed) and copies it into the tool's configuration directories:

```bash
git clone https://github.com/binarybison/proofreader.git ~/proofreader
cd ~/proofreader
python3 scripts/port.py install codex          # then: $proofread paper.pdf
python3 scripts/port.py install opencode       # then: /proofread paper.pdf
python3 scripts/port.py install antigravity    # then: /proofread paper.pdf
```

Add `--project <dir>` to install into one project instead of your user configuration, and run `python3 scripts/port.py uninstall <tool>` to remove it. [docs/install.md](docs/install.md) covers prerequisites, what goes where, and the differences between tools (for example, Codex does not enforce per-agent tool limits).

### Any other LLM tool

The skill, agent, and command files are plain Markdown with YAML frontmatter. Copy the body of `skills/<name>/SKILL.md`, `agents/<name>.md`, or `commands/<name>.md` into your tool as a prompt and append your inputs.

**Subagent independence in tools without subagents**: the defender / arbiter / counterexample-hunter rely on running in *separate, fresh contexts*. Without a subagent primitive, **open separate conversations** for `defend-finding` and `arbitrate-finding` and run them sequentially. Running them inline in one chat works as a fallback but is structurally weaker; mark such results `independence: degraded`.

## Quick start

First time? Run `/proofreader-setup` once to check your tools and save your settings. Then, end-to-end:

```text
> /proofread papers/my-rtss-submission.pdf
```

With formalization and a time cap:

```text
> /proofread papers/my-draft.tex formalize=rocq library=prosa budget=20 total_budget=60
```

## Options

Pass any of these after `/proofread <paper.pdf|.tex>` (or `$proofread` in Codex), or save standing defaults in `.claude/proofreader.local.md` in your working directory (YAML frontmatter, same keys):

| Option | Default | Meaning |
|---|---|---|
| `mode` | `adversarial` | `adversarial` (wider triage, breaks arbiter ties against the paper) or `rigorous` (reviewer tone, fair tie-breaking). |
| `format` | `markdown` | Output format for confirmed finding briefs and the formalization review: `markdown`, `latex`, `html`, or `pdf` (compiled from LaTeX, `.tex` kept). `report.md` is always Markdown. |
| `out` | `proofreader-report/` | Output report directory. |
| `formalize` | `off` | Turn on Stage 3b formalization: `off`, `lean`, or `rocq`. See [Formalization](#formalization-optional). |
| `library` | — | Foundational library to formalize against: `prosa` (installed with opam), a local path to a Prosa checkout or another Rocq library, or a Lean project (e.g. `~/lean/my-rt-library`). |
| `opam_switch` | — | Rocq only: the opam switch the library was built in (e.g. `proofreader-prosa`). `/proofreader-setup` records it so runs use the right Rocq whatever switch your shell has active. Unset: the active switch. |
| `targets` | `flagged` | Which results to formalize when `formalize` is on: `flagged`, `all`, or a comma-separated list of labels (e.g. `theorem-3,lemma-5`). |
| `hunt` | `auto` | Counterexample hunt policy on flagged results: `auto` (full hunt if the audit found a falsifiable issue, short sweep of small instances/boundaries elsewhere), `full` (full hunt on every flagged result), or `audit` (only where the audit found a falsifiable issue). |
| `budget` | — | Soft time budget in minutes **per open-ended subagent** (each full counterexample hunt or formalization pass; short hunts get `min(8, budget)`). Unset: the orchestrator picks a default and logs it in *Run record*. |
| `total_budget` | — | Soft overall wall-clock budget in minutes for the **entire `/proofread` run** (off/unlimited by default). Reserves ~20–25% for adjudication and report assembly, caps subagent budgets to fit, and skips unstarted hunts/formalizations when time runs short. |
| `fetch` | `yes` | Whether subagents may fetch cited open-access sources (arXiv, technical reports, author errata): `yes`, `no` (e.g. for a confidential draft or no network), or `ask` (asks once at plan confirmation). |
| `domain` | — | Comma-separated domain pack(s) from `skills/audit-proof/domain-packs/` (e.g. `network-calculus`), or `none`. Unset: auto-detected from the paper. |
| `confirm` | *(interactive)* | Bare flag (not `key=value`): skip the plan-confirmation pause for unattended/batch runs (treats `fetch=ask` as `no`). |

Example `.claude/proofreader.local.md`:

```markdown
---
mode: rigorous
formalize: rocq
library: prosa
opam_switch: proofreader-prosa
targets: flagged
hunt: auto
budget: 20
total_budget: 60
fetch: no
---
```

Every skill, agent, and command is also independently invokable. The workflows below show the end-to-end stories; the patterns after them cover narrower one-off uses.

## Workflows

### Pre-submission self-review

The intended workflow: you have a draft, you want to find the holes before a reviewer does.

1. **Hand it the LaTeX source if you have it.** Theorem-environment boundaries, math symbols, and `\label`/`\ref` topology survive LaTeX extraction exactly; PDF extraction is heuristic and lossier. Run `prepare-paper-context` once at the start of the session so downstream skills don't re-parse.
2. **Run the full pipeline** (adversarial mode is the default).
   ```text
   > /proofread papers/my-draft.tex mode=adversarial out=proofreader-report-v1/
   ```
   The orchestrator prints a per-stage plan and waits for confirmation before launching. Expect this to take a while and use a non-trivial amount of tokens: the audit stage runs once per flagged result, the counterexample subagent iterates Python verification scripts agentically until it succeeds or exhausts its attack-surface list, and the defender / arbiter chain runs separately per finding. Variance is large — a paper with two clean theorems is much cheaper than one with eight contested ones. Watch your provider's usage dashboard if cost matters. Adversarial mode is the right setting here: you want the worst plausible reading of your own work, so you can decide what to harden *before* submission.

   The output is a directory containing `report.md` (the top-level summary), `model-map.md`, per-result audits, counterexample reports and verification scripts, defender and arbiter outputs, and one finding brief per confirmed flaw (plus `formal/` and the formalization review when formalization ran). Naming the directory with a version suffix (`v1`, `v2`, …) makes step 6 below cheap.
3. **Triage findings as they come back.** For each `true_positive` / `likely_true_positive`, decide: is the fix a tightened precondition, a proof rewrite, or a result revision? The two-axis verdict (result truth vs. proof soundness) tells you which; findings marked *proof only* mean the result likely holds but the published proof does not establish it.
4. **Inject the findings into your source.** Run `annotate-latex` to write `% PROOFREADER` comments at the affected proof environments and labeled equations. The comments don't affect the rendered PDF, but they show up next to the proof text in your editor.
5. **Revise in your normal editor workflow.** Address one annotation at a time; remove it (or delete it via the `sed` line in the index file) as you fix the underlying issue.
6. **Verify the fixes took.** First run `/proofread` on the revised draft into a fresh directory:
   ```text
   > /proofread papers/my-draft.tex mode=adversarial out=proofreader-report-v2/
   ```
   Then diff the two report directories:
   ```text
   > /diff-proofread proofreader-report-v1/ proofreader-report-v2/
   ```
   `/diff-proofread` reuses per-result audits whose verbatim proof text didn't change between versions — only the touched proofs are re-audited, which keeps revision rounds cheap. The diff report leads with regressions (the highest-priority signal — your fix introduced a new problem), then fixes, unfixed issues, and new findings.
7. **Iterate** if regressions or new findings appear; otherwise submit.

A useful habit: keep the proofreader report directories under version control alongside the draft. The audit history becomes a record you can hand to coauthors or future-you, and `/diff-proofread` only pays the LLM cost for proofs that actually changed.

### Reviewing your past publications

The retrospective workflow: you want to audit results you've already published — to issue errata, inform follow-up papers that build on those results, or sharpen your own sense of what patterns to scrutinize harder in current drafts.

1. **Pick what to review, in priority order.** Token cost compounds across a publication record, so don't bulk-run blindly. Prioritize: results that downstream papers (yours or others') rely on; headline theorems whose retraction would matter; anything where you've had a nagging doubt; restated theorems from prior work (these are high-leverage for `verify-restatement`).
2. **Use the LaTeX source if you still have it; otherwise the PDF.** PDF extraction is lossier for older papers — surface any mangled equations from `evaluate-paper`'s extraction warnings before trusting the verdicts. If a paper's `.tex` source is still on disk, prefer it.
3. **Run `/proofread`** on each paper, in the default adversarial mode. Same rationale as pre-submission: you want the harshest plausible reading, the way a reader might find an issue later.
4. **Let the defender / arbiter chain filter false positives.** Older papers tend to defer proofs to companion technical reports, appendices on author webpages, or follow-up journal versions; the `defend-finding` subagent can fetch those (unless `fetch=no`) and surface defenses the audit missed. Trust the arbiter's `true_positive` / `likely_true_positive` verdicts — the chain is designed to be conservative against the audit.
5. **Cross-check against any existing public errata** before treating a finding as novel. Some issues may already be acknowledged by you, a coauthor, or a follow-up paper.
6. **Selectively run `verify-restatement`** on theorems your paper restated from prior work. Precondition drift and conclusion strengthening in restatements are a common, hard-to-spot flaw family that propagates as if it were the original result.
7. **Decide what to do with each confirmed finding.** Options, in roughly increasing severity: a private note for future-you; a footnote in a successor paper; an entry on your public errata page; a formal erratum to the venue; in rare cases, contacting authors who cited the affected result. `writeup-finding` drafts a brief addressed to the author that you can adapt for any of these.

The compounding value: even findings you choose not to act on tighten your intuition for the next paper. The flaw patterns Proofreader catches in your past work are typically the same ones it will catch in your next draft — and over time you internalize them.

## Patterns beyond `/proofread`

### Pattern 1 — Single-theorem counterexample hunt

You suspect one specific result. Skip everything else; just try to break it.

```text
> Use find-counterexample on Theorem 3 of papers/my-paper.pdf.
>   Theorem 3 states: "<paste statement>"
>   Proof: "<paste verbatim proof>"
>   System model: implicit-deadline sporadic task set, m identical processors,
>     non-preemptive global scheduling.
```

The `find-counterexample` agent dispatches to a fresh subagent, identifies attack surfaces from the proof, writes Python verification scripts to your working directory, iterates, and returns one Markdown report. No evaluation, no audit, no orchestrator.

If you've already done the audit by hand and know the suspect step:

```text
> Use find-counterexample on Theorem 3. The suspicious step is line 4 of the
>   proof, where the inductive step substitutes a lower bound for an upper
>   bound. Try parameter regimes where this gap is amplified.
```

The agent uses your hint as the primary attack surface and works from there.

### Pattern 2 — Audit one proof you just wrote

You're not sure about a single proof in your own draft. Skip the whole-paper inventory.

```text
> Use audit-proof in adversarial mode on the proof of Lemma 4 below.
>   Statement: "<paste>"
>   Proof: "<paste>"
>   System model: "<paste>"
>   Notation: <list>
```

Returns the issue list with severities. If any issue is `Counterexample-falsifiable? yes` at moderate severity or worse, follow up with Pattern 1.

### Pattern 3 — Stress-test a finding you already have

A coauthor flagged an issue. You want the defender + arbiter chain to decide whether it's real before you edit the paper. Skip the audit and CX stages.

```text
> /stress-test-defense Theorem 3 mode=adversarial
>
> Audit: "<paste audit description from coauthor>"
> Counterexample (if any): "<paste or 'none'>"
> Paper: papers/my-draft.pdf
```

This dispatches the `defend-finding` subagent first (fresh context, instructed to mount the strongest legitimate defense), then dispatches `arbitrate-finding` as a separate subagent that reads the defense as a document and renders an independent verdict. You get both sides plus a verdict with confidence and flaw taxonomy.

### Pattern 4 — First-pass triage only

You want a theorem inventory with first-pass verdicts, to see which proofs need attention before committing to the deep audit.

```text
> Use evaluate-paper on @papers/my-draft.pdf in rigorous mode.
```

Returns the report with per-result verdicts. Stop here if nothing flagged worse than `likely_correct`. Run `audit-proof` on the items that came back `uncertain` or worse.

### Pattern 5 — Generate the writeup from existing data

You already did the audit and built the counterexample manually. You just want the brief.

```text
> Use writeup-finding in latex format.
>   Result: Theorem 3 of my paper.
>   Audit summary: "<paste>"
>   Counterexample parameters: { τ₁: C=2 T=5 D=5, τ₂: C=3 T=7 D=7 }
>   Verification: ran 100k-cycle simulation; observed deadline miss at t=14.
>   Decided: revise theorem to add precondition D_i ≤ T_i / 2.
```

Returns a compilable LaTeX brief. Useful as a starting draft for an erratum, an internal memo, or a paper revision note.

### Pattern 6 — Audit chained with stress-test, skipping CX

The audit found a proof-style critique (gaps, unclear steps) but no falsifiable claim. CX search would waste effort; you still want the adversarial review.

```text
> Use audit-proof on Lemma 2 in adversarial mode.
>   <inputs>
> The audit returned likely_flawed but all issues are Counterexample-falsifiable? no.
> Run /stress-test-defense on this audit with no counterexample.
```

The defender will focus on whether the gaps are presentation-only or load-bearing (apply the four-question filter from `audit-proof`); the arbiter will weigh that against the audit's claims.

### Pattern 7 — Defense-only, anticipate referee objections

You want to know how a sympathetic but honest reader would defend your paper against a likely referee objection. Skip the arbiter step.

```text
> Use defend-finding on the following hypothetical objection:
>   "Theorem 5's proof implicitly assumes the schedule is work-conserving,
>    which contradicts the paper's claim to handle non-work-conserving policies."
> Paper: @papers/my-draft.pdf
```

The defender returns the strongest legitimate defense plus an `acknowledged flaws` section if any of the objection lands. Useful pre-submission to decide whether to harden the proof or revise the claim.

### Pattern 8 — Parallel audit of multiple independent theorems

For a paper with several theorems you want audited independently:

```text
> Audit Theorem 3, Theorem 5, and Lemma 7 of @papers/my-draft.pdf in
>   adversarial mode. Run them in parallel where possible.
```

Each audit runs inline in the main conversation (so you can follow along), but Claude Code dispatches independent calls concurrently where the tool allows.

### Pattern 9 — Harshest-plausible self-review

You want the worst plausible interpretation of your own draft, so you can decide what to harden before submission rather than after:

```text
> /proofread papers/my-draft.pdf
```

This is the default. Adversarial mode tightens `evaluate-paper`'s thresholds (cast a wide net during triage) and instructs the arbiter to break ties against the paper. Use this as your pre-submission "be the harshest reviewer you can" pass; pass `mode=rigorous` when you want a reviewer's tone instead.

## Composition with other tools

Proofreader is deliberately scoped to formal-proof scrutiny (see [Scope](#scope) below). For a complete pre-submission pass, chain it with a general writing-quality review:

```text
> /proofread papers/my-draft.pdf
> [review confirmed findings, revise the paper]
> /review papers/my-draft.pdf            # Anthropic's general /review skill
> [revise prose, organization, related work]
```

Run Proofreader first because correctness issues usually require larger revisions than prose issues, and prose review on a still-changing draft wastes effort.

## Scope

- **In scope**: papers whose contributions are formal proofs. The core patterns are field-neutral (mathematics, CS theory, physics and engineering analyses); domain packs add subfield knowledge for real-time systems (scheduling theory, response-time analysis, real-time queueing, control-theoretic bounds) and network calculus ((min,+) algebra).
- **Partially in scope**: experimental / systems papers — Proofreader checks whatever formal claims they make, but it does not evaluate experiments.
- **Partially in scope (v2.0): formalization in proof assistants.** The optional formalization stage uses Lean or Rocq to raise confidence in a verdict, built on an existing library of reviewed definitions. A compiled proof is evidence for you to vet, not a certificate, and the code is not ready to merge into the library; see [Limits of formalization](#limits-of-formalization).
- **Deliberately out of scope: general writing-quality review** — see below.

### Why general writing-quality review is out of scope

Proofreader is intentionally narrow. It does not comment on prose clarity, abstract structure, introduction motivation, related-work coverage, citation formatting, figure design, or the dozens of other dimensions that go into a well-written paper. Three reasons:

1. **Distinctiveness.** Proofreader's value is rigorous formal-proof scrutiny. The moment it also weighs in on prose and exposition, that signal gets diluted — peers stop trusting that a "this paper looks good" verdict means the *proofs* look good, because it now folds in writing quality. A tool that tries to do everything ends up being weakly trusted on each thing.

2. **Composition over monoliths.** Anthropic's `/review` skill (and many third-party writing-quality plugins) already cover general paper review well. The intended workflow is to chain them: run Proofreader for proof rigor → run a general review tool for exposition → revise. You do not need both inside one tool, and forcing them together makes both jobs worse.

3. **Audience.** Proofreader's audience is senior researchers who already have peer review, coauthors, and decades of writing practice for prose-quality feedback. What they cannot easily get is an adversarial reviewer who will catch a bound substituted in the wrong direction three pages deep in an induction chain, or a constant assumed to equal 1 when the paper's own measurements say otherwise. That is the gap Proofreader fills.

If you want general writing review, run a separate tool. If you want proof scrutiny, run Proofreader.

## Formalization (optional)

A counterexample hunt that finds nothing is weak evidence: it sampled the space and came back empty. With `formalize=lean` or `formalize=rocq`, `/proofread` adds Stage 3b to formalize the paper's target results and settle them with a kernel check.

```text
> /proofread papers/my-draft.tex formalize=rocq library=prosa
> /proofread papers/my-draft.tex formalize=rocq library=~/prosa targets=theorem-3,lemma-5 budget=25 total_budget=90
> /proofread papers/my-draft.tex formalize=lean library=~/lean/my-math-project
```

**Name a library.** Proofreader is library-agnostic: it formalizes on any Lean or Rocq library you name. Formal statements are built on the library's definitions (for a real-time paper: tasks, jobs, arrival sequences, schedules, policies and schedulability) rather than on definitions invented for the occasion. The library's definitions have been reviewed, so statements inherit their rigor, and nothing foundational has to be rebuilt per paper. The formalizer never modifies the library: it writes its files into `proofreader-report/formal/` and checks them against the library's build, recording the exact check command, library version, and toolchain.

- **Real-time systems: Rocq with [Prosa](#prosa-the-exemplar-library)** (recommended; see below).
- **Mathematics and theory: Lean with Mathlib**, or a Lean library built on it. There is no established Lean library for real-time scheduling today.
- **Any other Lean project or Rocq development** you already use: pass its path as `library=`.

**Paper-wide composition, not isolated copies.** All formalized results for a paper live in one shared multi-module tree under `proofreader-report/formal/`: shared paper-specific definitions go once in `Model.lean|.v` (append-only), shared helper lemmas in `Helpers.lean|.v`, and each result in `<Module>/Statement.*` + `<Module>/Check.*` (using valid module names like `Lemma1`, `Theorem4`). Coupled dependency chains can be formalized together in one pass, and downstream theorems import already-proved `<Dep>.Check` modules directly instead of copying the model or re-proving earlier lemmas.

**Counterexample-guided proof loop.** When a proof attempt stalls on an intermediate lemma or side condition, the formalizer probes the stuck goal right away — directly in Lean/Rocq (`#eval` or bounded checks) when the library already exposes a computable model, or in Python/Z3 when the statement is `noncomputable` (`ℝ`, infinite schedules) or needs broad adversarial search — and certifies any witness to the main statement back in `Check.*`. If a target still finishes `open` or `proved_restricted` on a concrete mathematical obstruction, `/proofread` can dispatch one targeted follow-up `find-counterexample` hunt seeded with *Where it got stuck* and `Statement.*`, promoting an unflagged result if it breaks.

**What you get per result** (for each statement file; when the paper's claim has several readings, the headline is the reading its proof argues for): `proved`, `refuted`, `proved_conditional` (assuming *unproved* lemmas of the paper), `proved_restricted` (a special case), `bounded_check` (every instance in a stated finite domain), `open`, or `not_formalized`, plus where the proof got stuck when it did.

**Safeguards.** A machine-checked proof of the wrong statement is worse than no proof, because it reads as certainty. Three safeguards reduce that risk; none removes it:

1. Each statement is written first in its own `<Module>/Statement.*` file (importing append-only `Model.*`), quoting the paper and listing every modeling choice the paper left implicit. Proof/refutation code lives in separate neutrally named `Check.*` files and may not weaken `Statement` or existing `Model` definitions. A variant the formalizer also settles (a repaired statement, a special case) gets its own `Statement<N>.*` file and its own review; an outcome on an unreviewed statement is reported as unreviewed.
2. A fresh `review-formal-statement` subagent — isolated from `Helpers.*`, `Check.*`, and `report.md` — judges whether each statement is faithful to the paper, stronger, weaker, or different (watching specifically for preconditions smuggled from the paper's proof), hashes both `Statement.*` and `Model.*`, and states what a proof or refutation actually establishes.
3. Each statement gets a non-vacuity witness checked directly, and final artifacts must use no `sorry`/`admit`, no `native_decide`, and no axioms beyond the standard three (`propext`, `Classical.choice`, `Quot.sound` in Lean; closed under the global context in Rocq).

**Check it yourself.** Only you can say for certain what your theorem means. The formalization review (`formalization-review.md`, or `.tex`/`.html`/`.pdf` per `format`; from `writeup-formalization`) puts everything that judgment needs in one place: the paper's text for each result, the formal statement verbatim, every model definition Proofreader wrote (the library's own definitions are trusted and only named), a formalization map from paper notions to library notions, the justification for each modeling choice, a part-by-part correspondence table, the independent review, the outcome with its axioms, and specific questions for you. It shows no proofs: the kernel has checked them, so your attention goes to what was proved.

The arbiter reads the formal outcome through the review's verdict. A formal proof that the *result* holds does not show the *paper's proof* is sound, so proof-only findings survive formalization. See [Options](#options) above for `targets=`, `budget=`, `total_budget=`, and `.claude/proofreader.local.md`.

### Prosa: the exemplar library

[Prosa](https://prosa.mpi-sws.org/) is the established open-source Rocq library of definitions and proofs for real-time schedulability analysis, developed since 2016 by the MPI-SWS Real-Time Systems group and contributors. Prosa prioritizes readability, so that its specifications stay accessible to real-time researchers without a background in formal proofs. That matters here: the formalization review names the Prosa definitions each statement rests on, and you can read them and judge whether they say what your paper means. Prosa defines a trace-based semantics of system behavior (`behavior/`), task, arrival and scheduling-policy models (`model/`), a large library of analysis facts (`analysis/`), and high-level results such as response-time analyses (`results/`). When Prosa already formalizes your result or a close variant, the formalizer starts from it.

**Installing Prosa.** `/proofreader-setup` checks every opam switch for a Prosa that compiles, and otherwise offers to install one, each step shown to you before it runs:

- **From source**: a checkout of the latest release, built in a switch created by Prosa's own `scripts/mk-opam-switch.sh`. Use `library=<checkout path>`. This is the route when the opam repository trails the newest Prosa release, and for browsing or modifying Prosa.
- **Released package**: a dedicated opam switch, `proofreader-prosa`, with the `rocq-prosa` package from the Rocq opam repository. Use `library=prosa`.

Setup checks the latest release tag against the newest opam package and recommends whichever route installs the latest release.
- **Guide only**: the complete command sequence, for you to run yourself.

Setup records `library` and `opam_switch` in `.claude/proofreader.local.md`. [docs/install.md](docs/install.md#rocq-and-prosa) gives the manual commands. If you publish a formalization built on Prosa after vetting it, cite Prosa as well (see its [publications page](https://prosa.mpi-sws.org/publications.html)).

### Limits of formalization

Formalization raises assurance; it does not make Proofreader sound or complete. Do not trust a formal result until you have checked its statement against your paper. Every generated Lean or Rocq file opens with this disclaimer:

> AI-GENERATED FORMALIZATION — NOT HUMAN-REVIEWED. Produced automatically by Proofreader. Kernel checking shows only that the proofs are valid for the statements as written; it does not show that the statements and definitions mean what the paper means. A human must review this file for semantic alignment with the paper before relying on any result in it. Not ready to merge into a proof library as is.

The formalization review opens with a matching disclaimer: it is an aid to your review, not evidence that the formalization is correct.

- **Not sound.** A `proved` outcome means the Lean or Rocq kernel accepted a proof of the *formal statement as written*. It does not mean that statement, or the model and library definitions beneath it, say what your paper says. An AI-generated statement can compile and be proved while dropping a hypothesis, adding one the paper never states, reading a quantifier differently, using a library notion that is stronger or weaker than yours, or fixing a modeling choice (discrete time, costs at their bound, tie-breaking) your claim does not make. The independent statement review is also an LLM and can miss the same things. The trusted base also includes the library's definitions, the toolchain and the printed axioms. And a proof that the result holds says nothing about whether the paper's own proof is sound.
- **Not complete.** An `open` or `not_formalized` outcome, or a run with no findings at all, is not evidence of a flaw or of correctness. Formalization covers only the targets chosen, within a time budget, and may stall on library gaps or proof difficulty.
- **Not ready to merge.** The generated code is written to settle a question and to be reviewed against the paper, not to join a proof library. Its style, documentation, structure, naming and proof techniques may not match what a project such as Prosa expects, and it has not been through that project's review. Contributing a result means reworking it under the library's own guidelines and with its maintainers.
- **Still a useful artifact.** The files in `proofreader-report/formal/` are kept, built and documented: every file says it is AI-generated and needs human review, every statement quotes the paper, and the [formalization review](#formalization-optional) lays out the correspondence for you to check. Once you have vetted it, you can polish the formalization and present it elsewhere if you choose: as supplementary material, in a follow-up paper, or as the starting point for a library contribution.

## Domain packs

Proofreader's built-in flaw patterns (in [`skills/audit-proof/references/flaw-patterns.md`](skills/audit-proof/references/flaw-patterns.md)), calibration filter, attack surfaces and standard results are field-neutral, so they apply to mathematics, theoretical CS and physics papers as well as to systems papers. Subfield knowledge lives in domain packs under [`skills/audit-proof/domain-packs/`](skills/audit-proof/domain-packs/), selected with `domain=<pack>` or detected from the paper: `real-time` (scheduling and timing analysis) and a starter `network-calculus` pack. A paper that matches no pack runs on the general patterns alone. Contribute a pack hand-written or generated mechanically from a subfield-specific flaw corpus — see [the domain-pack README](skills/audit-proof/domain-packs/README.md).

## LaTeX support

Proofreader accepts `.tex` source as a first-class input format, alongside PDF. The `prepare-paper-context` skill normalizes either form into a clean representation; `annotate-latex` injects audit findings as in-place `\todo{}` or `% PROOFREADER` comments in your source so you can address them in your normal editor workflow. See those skills' SKILL.md files for details.

## Provenance

Proofreader is described in *Proofreader: Informally Auditing Formal Proofs with LLMs* ([Ward, 2026](https://doi.org/10.5281/zenodo.21302109); see also the [project page](https://my.vanderbilt.edu/bryancward/projects/proofreader/)). The plugin's flaw-pattern library is empirically grounded — it was distilled from a retrospective screening pass over a corpus of real-time systems papers, in which a precursor pipeline acted as a mechanical first-pass reviewer to surface candidate flaws for human follow-up. Proofreader is the author-facing evolution of that work: rather than screening published papers retrospectively, it is meant to be run by authors on their own drafts (or their own prior work), before a reviewer or later reader has the chance to find the same issues. The skills in this plugin produce human-readable Markdown instead of pipeline-bound JSON, split the inventory and per-result audit into separately invocable skills, and run the defender and arbiter stages as fresh-context subagents — the same structural independence the precursor pipeline obtained by making each role a separate API call.

## How to cite

If Proofreader contributes to a paper of yours — whether by catching an issue you fixed before submission, or as the methodology in a paper-about-papers — please cite:

```bibtex
@misc{ward2026proofreader,
  author       = {Ward, Bryan C.},
  title        = {{Proofreader: Informally Auditing Formal Proofs with
                   LLMs}},
  year         = 2026,
  publisher    = {Zenodo},
  version      = {v1.0.0},
  doi          = {10.5281/zenodo.21302109},
  url          = {https://doi.org/10.5281/zenodo.21302109}
}
```

## License

MIT — see [LICENSE](LICENSE). Pull requests welcome.
