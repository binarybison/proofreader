---
name: network-calculus
applies_to: Deterministic network calculus, (min,+) and (max,+) algebra, arrival / service / departure curves, real-time networking.
detection_hints:
  - References (min,+) algebra, arrival curves, service curves, departure curves
  - Uses ⊗ (min-plus convolution), ⊘ (deconvolution), ⊕ (min-plus addition / min)
  - Cites Le Boudec, Thiran, Cruz, Chang, Bouillard
  - Defines latency-rate servers, leaky-bucket arrival curves, token buckets, GCRA
---

# Domain pack: Network calculus (starter)

**Status**: starter pack (contributions welcome; see [README](README.md)).

## When this pack applies

Papers proving end-to-end latency bounds, backlog bounds, or arrival-curve transformations in deterministic network calculus—including TSN, AVB, deterministic Ethernet, shared-link arbitration (TDMA, FIFO, priority queueing), and `(min,+)` algebra analyses.

## Common flaws in this subfield

- **Direction of deconvolution.** `(min,+)` deconvolution `α ⊘ β` is neither commutative nor associative; proofs misapply ordinary-algebra identities (`(α ⊘ β) ⊘ γ = α ⊘ (β ⊗ γ)`) in the wrong direction or without required hypotheses. *Check*: verify operand types (curve vs. function) and identity against Le Boudec & Thiran. CE yes (small piecewise-linear curves).
- **Sub-additive closure assumed without proof.** Proofs assume `α ⊗ α = α` (idempotency) for curves that are not sub-additive, or misapply `α*`. *Check*: verify sub-additivity whenever `α* = α ⊗ α ⊗ …` is invoked. CE yes (curves with concave segments).
- **Backlog vs. delay duality.** Horizontal deviation (delay bound) confused with vertical deviation (backlog bound) via heuristic rate multiplication, which fails for non-affine curves. *Check*: verify exact deviation conversion formula. CE yes (piecewise-linear curves).
- **Service curve type confusion.** Simple, strict, and weakly-strict service curves (and latency-rate servers) differ; theorems like concatenation are invoked under the wrong curve type. *Check*: verify service-curve type against theorem preconditions. CE yes.
- **Pay-multiplexing-only-once (PMOO) misapplied.** PMOO grouped over flows that do not actually share the claimed multiplexing arbiter, giving optimistic bounds. *Check*: verify flow-grouping topology at the shared arbiter. CE yes (multi-hop topology).

## Standard results commonly invoked in this subfield

- **Le Boudec & Thiran** `(min,+)` and `(max,+)` identity tables.
- **Cruz's framework**: arrival/service curves and output, delay, and backlog bounds.
- **Concatenation theorem**: tandem end-to-end service curve as `(min,+)` convolution.
- **Pay-bursts-only-once (PBOO)** and **Pay-multiplexing-only-once (PMOO)** tandem bound improvements.
- **Chang's stochastic network calculus** (probabilistic setting); **Total Flow Analysis (TFA)** and **Separated Flow Analysis (SFA)**.

## Counterexample attack surfaces

- **Single-kink piecewise-linear curves**: minimal curves exposing sub-additivity or convexity breaks at one slope change.
- **Two-flow tandem with reverse priority**: priority swap between hops exposing PMOO misuse.
- **Burst-only (`α(t) = b` for `t > 0`) and rate-only (`α(t) = rt`) limits**: expose boundary-of-form bugs.
- **Backpressure / blocking**: service curve dropping to zero over an interval, breaking assumed continuity.
- **Cyclic topologies**: expose hidden DAG assumptions.
- **Per-flow vs. aggregate**: single-flow bounds applied to aggregates (or vice versa) without valid decomposition.
