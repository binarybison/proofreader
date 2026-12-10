# audit-proof reference: flaw patterns and false-positive calibration

Part of `audit-proof` ([SKILL.md](../SKILL.md)), kept separate to stay within skill-loading byte limits. Read completely before auditing.

These patterns are field-neutral across mathematics, theoretical CS, physics, engineering, and systems. Subfield-specific patterns, standard results, and attack surfaces live in [`../domain-packs/`](../domain-packs/).

## Common flaws — empirical patterns

Recurring mechanisms, roughly most frequent first per family. Not exhaustive, and a match is a lead rather than proof of error: verify the paper's step actually has this shape and is not ruled out by its hypotheses (see the calibration filter).

Tags: **CE** (`yes` / `no` / `step-only`, i.e., intermediate step fails while theorem survives); **target** (`claim` = stated result false; `proof` = proof broken while claim usually holds; `mixed` = check).

### Family 1 — Incorrect formulas and algebra

- **Term dropped across a simplification.** A term vanishes without justification, often defended at a coarser granularity than matters (per-period vs. per-instant, aggregate vs. per-item, leading-order vs. uniform). *Check*: count terms before/after each simplification and verify where the justification holds. CE yes; claim.
- **Statement drifts from its derivation.** Theorem, condition list, or table mismatches the proof's conclusion or downstream uses (missing factor, wrong evaluation point or summation domain, wrong table/eq ref)—often copied from a sibling case. *Check*: compare statement, proof end, downstream uses, and parallel cases term by term. CE yes; mixed.
- **False rounding and floor/ceiling identities.** Factor pulled across rounding (`k·⌈x/(kT)⌉ = ⌈x/T⌉` fails for non-multiples); floor used where upper bound needs ceiling. *Check*: test non-multiples (`x=1, T=3, k=2`) and verify direction. CE yes / step-only.
- **Parameter taken from the wrong object.** Formula uses a local value instead of a global max, one instance's value for per-instance terms, or a neighbor's evaluation point. *Check*: identify which object determines each symbol. CE yes; claim.
- **Inequality flipped by a simplification.** Direction reverses via negative/fractional exponent, division by unfixed sign, or decreasing map (or flipped piecewise case selector). *Check*: re-derive and sample parameters to verify selector vs. criterion. CE yes; mixed.
- **Division by a possibly zero quantity**, or log/root of a non-positive value. *Check*: check zero/sign sets against hypotheses. CE yes.
- **Off-by-one in a count.** Analysed item omitted or double-counted (e.g., amortized "at most k per window" omitting the analysed event). CE yes; claim.
- **Rounding overshoots an implicit range.** Ceiling pushes a derived value past its container (part > whole, negative remainder), which later steps assume in-range. CE yes; mixed.
- **Model constants or additivity contradicted by paper's own data.** Factor assumed 1 or costs assumed additive/linear despite tables/measurements showing >1 or super-additivity. Claim, if feeding a guarantee.
- **Mean presented as a worst case.** Expectation or conditional expectation stated as a per-instance or unconditional bound. CE yes; claim.
- **Dimensional or unit inconsistency.** Incompatible units added/compared, or dimensional value inside `exp`/`log`. *Check*: assign units to every symbol. Mixed.
- **Equivalence by reparametrization that changes the system.** Rescaling/resampling alters something held fixed elsewhere (gains tuned for one step size used at another). CE yes; claim.

### Family 2 — Proof gaps

- **False intermediate claim in the proof of a true result.** False set inclusion, wrong `max` operand, inverted pointwise inequality, `"for any k"` without induction, or contradiction claiming target inequality un-derived. *Check*: test intermediate claims on small instances; passing random tests on the theorem doesn't validate the proof. Report as `"proof unsound, result plausibly true"`. CE step-only; proof.
- **Monotonicity asserted, not proved.** Increasing a parameter checked only on one part while harming others; monotone in a related quantity; proved for a subclass, claimed broadly; iterative objective assumed decreasing. *Check*: name the monotone quantity and perturb inputs across all outputs. CE yes; claim when justifying extreme-only checks.
- **Printed derivation does not reproduce the stated closed form.** Threshold, root, or constant cannot be derived from printed equations, or relies on an undefined helper. *Check*: re-derive symbolically from printed equations alone. CE no; proof.
- **Circular argument.** Conclusion (or equivalent) used via a lemma citing the theorem or a definition presupposing the property.
- **Exchange/rearrangement justified in aggregate.** Shows total capacity fits, not that each moved piece meets its own constraints. CE rarely; proof.
- **"Excluded" conflated with "rejected".** Contradiction proof on a greedy/iterative algorithm assumes an unpicked candidate was tested and failed when it may have been structurally skipped. *Check*: list all skip conditions. CE yes; claim.
- **Index dependence dropped.** Expression collapsed to a constant "independent of `i`" while still depending on `i`. CE yes; proof.
- **WLOG that loses generality.** Normalization, ordering, or symmetry broken by a hypothesis or altering the claim. CE sometimes.
- **Proxy to target.** Guarantee on a proxy transferred to the target without proving order/bound preservation. Mixed.
- **Dangling cross-references.** `"By Lemma 4"` when no Lemma 4 exists (check rendered PDF first—extraction drops labels).

### Family 3 — Missing or silently strengthened hypotheses

- **Property guaranteed by construction, missing from theorem.** Algorithm/preprocessing ensures a property, but the theorem quantifies over all inputs and fails outside constructed ones. *Check*: compare theorem quantifiers against actual producer output. CE yes vs. statement; over-claim.
- **Strengthened condition used silently.** Statement assumes weaker property, proof uses stronger (continuous vs. bounded, strict vs. weak, all times vs. some time; `"ideal"`/`"typical"` treated as assumed). CE yes.
- **Boundary/input constraint assumed everywhere.** Property enforced at input/boundary assumed for derived or internal quantities. CE yes; claim.
- **Necessary conditions offered as sufficient.** Claiming `"A always beats B"` or `"X ⇒ Y"` from necessary conditions only, missing regimes with trade-offs. Mixed.
- **Truncation with unchecked ratio condition.** Geometric tail at cut `k` requires ratio at `k` to dominate all later ratios (monotone terms ≠ monotone ratios). CE yes; claim.
- **Machine-arithmetic edge cases.** Bit/float proofs ignoring `-0`, overflow, rounding modes, or mixed signs.
- **Implicit operational assumptions** in systems/security claims (no concurrent writers, no unmodeled interference).

### Family 4 — False independence and coupling

- **Coupled maxima.** `max_S f(S) − max_S g(S) ≠ max_S (f(S) − g(S))` — extremizations over a shared choice must be joint. CE yes; claim.
- **One realization treated as independent copies.** Single random variable, fault, or input reused independently across `min`/`max` branches or reconvergent paths from a shared ancestor. *Check*: enumerate a 2–3 node example exactly. Mixed.
- **Independence assumed despite common cause**; product formulas for joint probabilities without an independence proof.
- **One item's slack spent on another's behalf.** Admission/tolerance check inspects only one item while another bears the cost. CE yes; claim.

### Family 5 — Incomplete case analysis

- **Asymmetric handling of symmetric cases.** Twin procedures/cases where only one handles shared side effects or the analysed item gets special-cased. CE yes; claim.
- **Only the triggering element checked.** Conjunctive invariant over all elements re-established only for the element triggering a transition. *Check*: expand all conjuncts and verify each. CE yes; claim.
- **Boundary and degenerate cases.** Empty sets (vacuous supremum), singletons, zero/equal parameters, equality boundary of strict inequalities.
- **Incomplete enumeration of modes or transitions.** Informal case/matrix/transition list omitting combinations. *Check*: enumerate mechanically for small sizes. CE yes; claim.
- **Sub-cases omitted "for space" or as "similar"** when the omitted case differs structurally (sketch it first; flag only if distinct).

### Family 6 — Notation, quantifiers and logic

Flag only when the argument relies on them (unused typos are editorial).
- **Off-by-one in quantifier or index range** (`∀ l > 1` vs `∀ l ≥ 1`), including exact characterizations where the omitted index matters.
- **Quantifier order.** `∀∃` proved, `∃∀` claimed (instance-dependent constant claimed uniform); `∀∀` claimed where `∀∃` holds.
- **"Almost surely" or "with high probability" in proof only**, missing from statement.
- **"If and only if" where one direction fails** (often at strict boundaries).
- **Equality stated, one inequality proved.**
- **Prose definition wider than its formula.**
- **Mislabelled consequence**: `"optimal"`, `"worst case"`, or `"deadlock"` outside its proven definition.

### Family 7 — Transplanted results

- **Classic argument imported into a setting breaking its key invariant.** `"As in [X]"` where the new setting violates a required invariant. *Check*: name the invariant and test it here.
- **Own result extended "straightforwardly" to a variant.** Base lemma reused without re-derivation where extra factors flip derivatives, caps turn equalities into inequalities, or restrictions change transitivity. *Check*: re-derive load-bearing steps. Mixed.
- **Lemma invoked outside its stated domain inside induction.** Intermediate object (failing prefix, perturbed instance) leaves the lemma's domain without preservation proof.
- **Transformed/abstracted model result applied to original** without proving abstraction preserves the property (bounds need not be monotone under abstraction).
- **Offline/single-instance argument used for online/adversarial claim** (different quantifiers).
- **Flawed prior result restated and relied upon** (unless restated specifically to refute it).

### Family 8 — The claimed extremal case is not extremal

Test whether any admissible configuration, alignment, or behavior is worse (or better) than the assumed extremal case:
- **Extremal configuration assumed, not proved** (`"worst case occurs when…"` unproved, or proved only in a restricted model).
- **Single alignment or phase considered** for periodic/discrete interactions.
- **Window anchored at one point, or cumulative/averaged masking** where claim requires every window (early behavior hides later violations).
- **Intended/converged behavior taken as worst case**, ignoring all behaviors the model permits.
- **Mitigation/correction credited before it causally applies.**

### Family 9 — Algorithmic and complexity guarantees

- **ILP/LP encodings.** Undersized big-M, missing sentinels, one-sided ordering constraints allowing `0/0` at ties. *Check*: solve tiny clearly feasible and infeasible instances.
- **Termination presupposed.** `"Output of procedure"` without termination proof; geometric convergence never reaching fixed point in exact arithmetic. *Check*: minimum progress or finite state space.
- **Additive bound turned into ratio for all sizes** (`a·n + b ≤ c·n` holds only for `n ≥ n₀`).
- **Rounding error amplified by rescaling** in approximation schemes.
- **Complexity undercount** (omitted inner loop/minimization) or substitution error.
- **Hardness reductions**: wrong direction, tractable special case (e.g., independent set on line graphs), assuming binary choices when fractional/intermediate beat them, non-polynomial blowup, strong NP-hardness equated to inapproximability.
- **Probabilistic algorithms**: uncounted union bound, concentration bound on dependent variables, `"with high probability"` not scaled with number of uses.

### Family 10 — Analysis, limits and approximation

- **Unjustified interchange.** Limits, sums, integrals, derivatives, expectations, or suprema swapped without dominated/uniform convergence, absolute summability, or needed regularity. *Check*: name the licensing theorem and check hypotheses.
- **Existence assumed** (max, min, fixed point, limit, optimum) without compactness, completeness, or continuity.
- **Asymptotic `O(·)` hiding dependence** on a parameter sent to infinity; fixed-`n` bound used uniformly in `n`.
- **Approximation used outside its regime** (Taylor, small-parameter, mean-field, continuum, large-`n`) or error terms dropped un-bounded.
- **Boundary terms dropped** in integration/summation by parts; initial/boundary conditions assumed rather than imposed.
- **Convergence assumed** of series/iteration; conditionally convergent series rearranged.
- **Measure-theoretic gaps**: `"a.e."` upgraded to `"everywhere"`, measurability assumed, probability-zero event that matters.
- **Branch and sign conventions**: multivalued branches, square-root signs, or orientation conventions shifting across sections.

### Where to look, by kind of result

| Kind of result | Look especially at |
|---|---|
| Upper or lower bounds, inequalities | term dropped, flipped inequality, rounding, wrong-object parameter (F1); coupled maxima (F4); extremal case (F8) |
| Exact characterizations, "iff" | one direction or the boundary (F6); case enumeration (F5) |
| Existence, optimality | existence assumed (F10); exchange arguments, excluded vs rejected (F2) |
| Probabilistic results | mean as worst case (F1); independence (F4); "almost surely" (F6); union and concentration bounds (F9); measure gaps (F10) |
| Algorithms, complexity, approximation | F9 |
| Asymptotic and analytic results | F10; quantifier order (F6) |
| Physical or engineering derivations | units, reparametrization, model constants vs data (F1); approximation regime, boundary terms (F10) |
| Results reusing earlier work | F7 |

## False-positive calibration filter (apply before raising an issue or flagging `likely_flawed`)

1. **Printed text vs. extraction loss?** Missing equations, jumps after `"we have"`, contradictory occurrences, or constants failing their own equation often reflect PDF extraction loss. Read the page image first (*Governing formulas* in SKILL.md); report illegibility as an extraction issue, not a flaw.
2. **Statement vs. printed proof?** Try closing small gaps yourself from the paper's definitions/lemmas or elementary properties (monotonicity, telescoping, piecewise constancy, transitivity). If closable, treat as presentation (at most `uncertain`); to flag `likely_flawed`, name the step, needed fact, and where it fails.
3. **Harmful vs. harmless direction?** Overestimating an upper bound, rejecting a valid instance in a sufficiency test, or loosening rounding/union bounds only costs tightness. Flag soundness issues only in the harmful direction; report others as tightness remarks.
4. **Exact stated claim?** Quote verbatim (`"if"`/`"only if"`/`"iff"`, quantifiers, `≈` vs `=`, special cases). Breaking necessity does not refute sufficiency; existence is not optimality.
5. **All standing assumptions checked?** Include model section, footnotes, remarks, scope/threat-model sections, and implicit conditions (non-degeneracy, feasibility, regularity) that may rule out your counterexample.
6. **Consistent with paper's worked numbers?** Test notation against worked examples, tables, and figures; prefer model-section definitions over proof recaps, and report genuinely ambiguous cases as conditional.
7. **Covered by a standard result whose hypotheses hold?** If yes, no gap (e.g. monotone/dominated convergence, compactness/EVT, Banach/Brouwer/Knaster–Tarski, Cauchy–Schwarz/Jensen/Hölder/AM–GM/triangle, Markov/Chebyshev/Chernoff/Hoeffding/union bound, linearity of expectation, LP duality/extreme points, KKT for convex programs, max-flow/min-cut, Hall/Dilworth, pigeonhole, DP optimality, standard NP-hardness/approximation templates, plus domain-pack lists). Flag only if hypotheses fail (F7).
8. **Deferred proof?** Technical report, journal/extended version, supplement, dissertation, earlier author lemma, mechanized artifact, or short-venue format (extended abstract/workshop/survey). Deferrals make claims unverifiable here (`uncertain`, naming source to fetch), not false. (An appendix at the end of the same PDF is not a deferral—suspect extraction.)
9. **Attributed restatement?** Audit restatement fidelity and hypothesis satisfaction in this paper's setting, not absence of proof.
10. **Enforced by construction?** Check algorithm/pseudocode for guards and ordering before claiming an unstated invariant fails.
11. **This result's own step?** Charge weak lemmas once to the lemma; flag dependent results only if they use the lemma beyond its statement.
12. **Reachable boundary or propagating typo?** Substitute model constraints first; apply obvious typo fixes and flag only if the corrected chain still fails.
13. **Harmful-failure-capable claim?** Lower-bound/tightness constructions, asymptotics, hardness/complexity, existence, heuristic bounds, conjectures, observations, and disclosed idealizations—audit checkable parts (e.g. reduction) without escalating informality past `uncertain`.
14. **Counterexample-falsifiable?** Set `Counterexample-falsifiable? yes` only if a concrete construction can exhibit failure; if all issues are non-falsifiable, cap verdict at `uncertain`.

**Rule**: reserve `likely_flawed` for issues surviving all 14 checks—verified printed text, named failing step, harmful direction for the stated claim, and uncovered by assumptions, definitions, standard results, or deferred sources.
