# Proofreader v2.0 design

Two changes: the harness is revised along the lines of [*Unhobbling agent harnesses*](https://claude.dev/blog/unhobbling-agent-harnesses) (Lance Martin, Dec 2026), and an optional formalization stage is added. This note records what changed, why, and what was deliberately left as it was.

## 1. Harness principles applied to Proofreader

The post's thesis is that structure added to patch an older model's limitations now often adds cost without adding accuracy, and that the cure is to state goals, reasons and completion criteria, keep hard rules only where they enforce a boundary, and show the model its real resources.

Proofreader v1 is mostly in good shape by this standard. Its subagents exist for *independence*, not to mirror an org chart, and its flaw-pattern lists are domain knowledge, not process. The problems are narrower than a general rewrite.

| Post's anti-pattern | Where it appeared in v1 | v2 |
|---|---|---|
| **Redundant review step** | After a failed counterexample hunt, `/proofread` re-ran `audit-proof` on the same result with a tighter brief before the defender and arbiter, who review it anyway. | **Removed.** The framing ("the hunt failed; the question is proof soundness") is passed to the defender and arbiter instead. |
| **Verification ritual** | The OCR/extraction-fidelity procedure was restated in six places (prepare-paper-context, evaluate-paper, audit-proof Step 0, find-counterexample Step 0, the arbiter, /proofread), each with "do this first" / "mandatory" framing. | **Consolidated.** The procedure lives in `prepare-paper-context`; each other file keeps a short trigger (when it applies) and the reason. The arbiter keeps its paragraph, since that is where the observed failures were decided. The human-checkable OCR record is a product feature and stays. |
| **Narrow tools as a ceiling** | The arbiter was asked to "check the arithmetic independently" but had no `Bash`; the defender likewise could not re-run a counterexample script. | **`Bash` added to both.** The arbiter can re-run counterexample scripts and formal check commands. Web access stays off the arbiter: that restriction is a boundary (it adjudicates the evidence in front of it), not a ceiling. |
| **Hidden resource signals** | Subagents had no budget; mode was expressed as prose about effort ("spend more iterations"). | The orchestrator passes each open-ended subagent a time budget and the start time (`budget=` sets per-subagent minutes; `total_budget=` caps the whole run, scaling down subagent budgets and shedding unstarted hunts/formalizations in time to finish adjudication). Subagents inherit the session's reasoning effort, with no per-agent or per-mode override, so the user's effort setting governs the whole run. Mode controls *what* agents do (tie-breaking, thresholds). |
| **Approvals that cannot be given** | Subagents were told to "ask the dispatcher once" for missing inputs, and the defender and `verify-restatement` to "pause and ask the user" before fetching. A subagent cannot ask anything mid-run, so these instructions end the run early with a question instead of a report — a plausible cause of the "subagents need nudges to deliver" behavior seen in the RTSS'26 #303 run. | Subagents proceed with what they have and list gaps under a new **Problems encountered** section. Fetch permission is collected once by the orchestrator, at the plan confirmation, and passed down as `fetch: yes/no`. The approval is kept; it moves to where it can actually be given. |
| **Unattended runs need a problem-report channel** | No place for an agent to report a tool or input failure, separately from findings. | Every subagent report has *Problems encountered*; `report.md` collects them. |
| **Fixed process / reasoning scaffolds** | `audit-proof` said "work through these systematically; for each item record an issue or note you verified it". | Reframed as coverage, not script. The checklist content stays. |
| **Friction** | `evaluate-paper` asked the user for a mode even though it has a default. | Removed. |
| **Boosters** | Bold MUST/NEVER-style emphasis throughout. | Toned down in every file v2 touched; reasons replace emphasis where the rule stays. |

### Deliberately not changed in v2.0

These are the larger candidates the post's principles point at, but each changes *what the pipeline flags*, not just how it runs, so v2.0 leaves them as they were:

1. **The audit's false-positive calibration filter** (`audit-proof`, "apply before flagging `likely_flawed`"). It asks the auditor to discount gaps covered by deferred material or standard results — the defender's job, which now always runs. It also cuts against the stated preference that Phases 1–2 flag aggressively and only adjudication be conservative. Candidate for removal; the risk is more CX hunts and more adjudication cost.
2. **Process scaffolds in the agents** (find-counterexample's Step 1–3 with (a)–(e); defend-finding's Steps 1–5; the arbiter's Steps 1–6). Most could become a goal plus completion criteria. Exception: the arbiter's "read the paper before either side's argument" is an ordering that protects independence, and the post explicitly keeps steps whose order matters.
3. **Flaw-pattern consolidation.** Done differently: field-neutral patterns live once, in `audit-proof/references/flaw-patterns.md`; everything specific to real-time systems lives in the `real-time` domain pack, which replaced `scheduling-theory`. The core prompts (`evaluate-paper`, `audit-proof`, `find-counterexample`, `defend-finding`, `arbitrate-finding`) keep only general guidance, so a mathematics, theory or physics paper gets the general patterns without real-time noise. `/proofread` chooses packs once and passes their paths to every stage; packs moved under `audit-proof/` so every port ships them.
4. **Mandatory one-subagent-per-candidate hunts.** The post found mandated delegation costly. Here the subagent isolates genuinely noisy work, so the case for keeping it is stronger than in the post's example; a hint ("check a trivial boundary case inline") may be enough.

### Not anti-patterns, despite appearances

- **The defender/arbiter split** is not an org-chart role split. Its justification is incentive independence, and the precursor pipeline's results support it.
- **The empirical flaw patterns** are knowledge of what actually goes wrong in RT papers, not instructions on how to think.
- **The verdict-discipline tables** are an interface contract between stages, not calibration rituals.
- **The plan confirmation before `/proofread`** is a required approval, which the post says to keep.

## 2. Formalization stage

### Goal

Higher assurance that a counterexample does not exist — or a kernel-checked one if it does — for selected results. Statement fidelity and the honesty of the check come first. The formalization is not a library contribution, but it is literate and well documented, because the author must be able to check it against the paper: `writeup-formalization` assembles the paper text, formal statements, definitions and justifications into one review document.

Formalization does not make Proofreader sound or complete. A kernel check validates the proof of the formal statement as written; whether that statement and its definitions mean what the paper means is a human judgment, which the statement review (itself an LLM) only assists. The generated code is not ready to merge into a proof library such as Prosa: its style, documentation and proof techniques serve this review, not that project's goals, and it has not been through the project's review. It is an artifact for the author to vet thoroughly and, if they wish, polish and present elsewhere. Every formal file and the review document carry a disclaimer saying so.

### Where it sits

Stage 3b, on by `formalize=lean|rocq` and off by default. A flagged target runs after its counterexample hunt and before the defender and arbiter; a target Stage 1 did not flag starts right after Stage 1, and a refutation promotes it to the audit and adjudication. Targets are formalized in dependency order, lemmas first. Targets default to every flagged result; `targets=all` or a list of labels widens or narrows it. It is most valuable where earlier stages leave doubt: a hunt that found nothing (a proof upgrades "could not break it" to "cannot be broken"), a Python counterexample (a kernel-checked refutation rules out simulator bugs), and headline results.

### Built on a named library

The user names the prover and a foundational library: e.g. `lean` + `~/lean/my-rt-library`, or `rocq` + `prosa`. Statements use the library's reviewed definitions of tasks, arrival sequences, schedules, policies and schedulability, so they inherit the library's rigor and don't have to rebuild foundations per paper. Anything the library lacks is defined locally and listed, because local definitions are where fidelity is weakest. If the library already formalizes the paper, the formalizer starts there.

The library is never modified. All formalized results for a paper live in one shared multi-module tree under `proofreader-report/formal/` — shared paper-specific definitions in `Model.lean|.v` (append-only), shared proved helper lemmas in `Helpers.lean|.v`, and each result in `<Module>/Statement.*` + `<Module>/Check.*` using valid Lean/Rocq module names (`Lemma1`, `Theorem4`, `Eqs10_11`, no hyphens). Files compile with `formal/` as the module root (`-R <formal_root>` + `LEAN_PATH` for Lean; `-Q <formal_root> Paper` for Rocq), so downstream results import `Model`, `Helpers`, and already-proved `<Dep>.Check` directly rather than duplicating the model or re-proving earlier lemmas. Tightly coupled dependency chains can be formalized together in a single `formalize-result` run. The report records the check command, library commit, and toolchain so anyone can re-run the build from scratch.

### Trust boundaries

Hard rules only where trust is at stake; each comes from a real failure in formalization work:

1. **Statement first, separate, fixed.** A `Prop`-valued definition quoting the paper and listing every implicit modeling choice, importing shared paper definitions from append-only `Model.*`. Proof/refutation code lives in separate neutrally named files (`Check.lean` / `Check.v`, plus shared `Helpers.*`) so a directory listing cannot leak the outcome, and may not weaken `Statement` or existing `Model` definitions. Already-proved paper dependencies are imported directly from `<Dep>.Check`; unproved dependencies may be taken as hypotheses, yielding a *conditional* outcome.
2. **Independent fidelity review.** `review-formal-statement` runs in a fresh context per target, sees only `<Module>/Statement.*`, `Model.*` (and imported `<Dep>/Statement.*`), the paper, and the library (never `Helpers.*`, `Check.*`, `report.md`, or directory listings), watches specifically for preconditions imported from the paper's proof rather than its statement, and returns `faithful`, `faithful_with_noted_choices`, `weaker`, `stronger`, `different` or `vacuous_suspect`. SHA-256 hashes of both `Statement.*` and `Model.*` tie the review to the exact versions reviewed.
3. **Non-vacuity witness**, checked directly rather than by applying the theorem.
4. **Clean check**: no `sorry`/`Admitted`/`native_decide`; axioms limited to `propext`, `Classical.choice`, `Quot.sound`.

Everything else — tactics, decomposition, whether to try proving or refuting first, how to spend the budget — is the formalizer's judgment.

### Counterexample-guided formalization loop

When a proof attempt stalls on an intermediate lemma or side condition, `formalize-result` probes the stuck goal mid-run using whichever engine fits the model: directly in Lean/Rocq (`#eval` or bounded `decide`/`vm_compute`) when the library already provides a fast computable model (zero translation overhead and zero simulator drift), or in Python/Z3 when the statement is `noncomputable` (`ℝ`, infinite schedules) or needs broad adversarial/SMT search (cross-checking candidates via `#eval`/`Compute` where available). Any witness to the main statement is brought back into `Check.lean`/`Check.v` as a kernel-checked refutation. If `formalize-result` still finishes `open` or `proved_restricted` with a concrete mathematical obstruction (not a library gap), `/proofread` dispatches at most one targeted `find-counterexample` hunt seeded with *Where it got stuck* and `Statement.*`, promoting an unflagged result if it breaks.

### What the outcome means

The outcome (`proved`, `refuted`, `proved_conditional`, `proved_restricted`, `bounded_check`, `open`, `not_formalized`) is read *through* the review's verdict. A proof establishes the paper's claim only when the formal statement is faithful or stronger; a refutation refutes it only when the statement is faithful or weaker. The arbiter applies this table, may re-run the check itself, and keeps in view that a proof that the *result* holds says nothing about whether the *paper's proof* is sound — proof-only findings survive formalization.

An ambiguity the formalizer finds (a reading of the paper under which the claim is false) is reported as a finding in its own right.

### Cost and practicality

Formalization is the most expensive stage and has the widest variance, so it is opt-in and budgeted. Running against an already-built library avoids a per-run Mathlib build. Builds are memory-hungry, so the orchestrator is told to use judgment about how many run in parallel rather than given a fixed limit.

### Open design questions

- **Feeding results back.** A refutation or a proved statement reviewed as faithful is close to what a library's per-paper modules or counterexample collection would accept. Turning it into a contribution belongs to the human author and the library's own process (its guidelines, statement lock and review), not to Proofreader.
- **Bounded checks outside the kernel** (z3) are allowed but labeled weaker. Whether they are worth reporting at all is a judgment to revisit after use.
- **Library choice when both apply.** Prosa has the more mature semantics; a Lean library may cover more published results and has a toolchain agents use more fluently. v2 leaves the choice to the user.

## 3. The model map

Several stages need the same thing: a precise reading of the paper's model. The counterexample hunt needs it to keep instances inside the model; the defender and arbiter, to judge whether a counterexample respects it; the formalizer, to start its formalization map. Before v2.0 each built its own, independently and late. The hunter's simulator semantics table and the formalizer's formalization map were two private versions, and a misreading, especially an assumption the paper needs but never states, surfaced only when a counterexample was disputed.

`evaluate-paper` now writes `model-map.md` in Stage 1:
- each concept's precise meaning and how to check an instance against it;
- the standing assumptions, marked stated or implicit;
- degenerate and boundary cases;
- readings the paper leaves open, with the results they affect.

The audit checks proof steps against it. The hunt builds its preconditions and semantics table from it and treats open readings as attack surfaces. A counterexample that violates only an implicit assumption is reported as such: it shows the statement lacks a hypothesis, which is not a break inside the paper's model. The formalizer extends the map into `FormalizationMap.md`, and the defender and arbiter read it. Later stages report *Model map additions*; `/proofread` appends them so subsequent stages see them.

The statement reviewer does not get the map. Its value is an independent reading of the paper, and the map would anchor it. Every consumer is told the map is a reading, not an authority: the paper decides.
