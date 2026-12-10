---
name: real-time
applies_to: Real-time scheduling theory and timing analysis — uniprocessor and multiprocessor scheduling, response-time and schedulability analysis, fixed-priority and EDF, mixed-criticality, DAG and parallel tasks, self-suspension, hierarchical and server-based scheduling, shared resources, probabilistic timing, real-time networks and control co-design.
detection_hints:
  - Task models with C_i, T_i, D_i (WCET, period, deadline); sporadic, periodic, DAG or mixed-criticality tasks
  - Schedulability tests, response-time analysis, demand- or supply-bound functions, utilization bounds
  - Scheduling policies such as EDF, RM, DM, fixed priority, global or partitioned multiprocessor scheduling
  - Terms such as critical instant, busy window, carry-in, blocking, jitter, hyperperiod, preemption, criticality mode
  - Venues or citations such as RTSS, RTAS, ECRTS, EMSOFT, Liu and Layland
---

# Domain pack: Real-time systems

Extends the built-in flaw patterns (`../references/flaw-patterns.md`, F1–F10) with real-time scheduling and timing-analysis specifics. For bounds here, the harmful direction is usually *optimistic* (too-small response-time bound, accepting an unschedulable system, understating miss probability).

## When this pack applies

Papers proving timing guarantees (response-time bounds, schedulability tests, latency/backlog bounds, miss probabilities) or scheduler properties (optimality, speedup, sustainability, approximation) under a task or workload model.

## Model checklist

Record each choice when reading the system model (many flaws stem from a proof assuming a different choice):
- **Task & deadline models**: periodic, sporadic, DAG, multiframe, mixed-criticality, self-suspending; implicit (`D = T`), constrained (`D ≤ T`), or arbitrary deadlines.
- **Scheduling & preemption**: EDF, fixed priority, global, partitioned, clustered, affinities; fully/limited/non-preemptive; work-conserving vs. non-work-conserving.
- **Processors & time**: uniprocessor, identical, uniform, heterogeneous; discrete vs. dense time.
- **Releases, blocking & criticality**: synchronous/offsets/jitter, overheads, resource-sharing protocol, criticality levels and mode-switch semantics.

Degenerate cases to check: empty task set, single task, `m = 1` (watch division by `m − 1`), utilization 0 or 1, `D = C`, `D = T`, zero blocking/jitter/suspension, hyperperiod-boundary releases.

## Triage red flags

For `evaluate-paper`, in addition to built-in red flags:
- Safety bound dropping a ceiling, jitter, blocking, context-switch, or critical-path term without justification.
- Worst case fixed by assumption (synchronous release, first job, single window alignment, omitted carry-in, zero-anchored windows, intended rather than permitted behavior).
- Classic argument imported (`"as in [X]"`) despite invariant-breaking features (self-suspension, probabilistic WCET, affinities, contracted DAG).
- Only the triggering job checked at a mode switch when the invariant covers all active jobs.
- At most one in-flight job per task assumed under arbitrary deadlines or `R ≤ D`-only tests.
- Split sub-jobs, reconvergent DAG paths, or multiple maxima treated as independent.
- Floor used where ceiling is required (undercounts interference/demand).

## Common flaws in this subfield

- **Term dropped across simplification (F1).** Ceiling/jitter dropped via server-level `"no budget carryover"` argument despite non-harmonic task phasing; critical-path term dropped giving `C/m` instead of `(C−L)/m + L`; blocking covering only overhead rather than full non-preemptive region; device-timing term omitted on analysed request. Unsafe.
- **Parameter from wrong entity (F1).** Analysed task's response time used where another entity's (service/reclamation task) worst-case governs; single jitter reused across per-processor terms; demand evaluated at a neighbor condition's point. Unsafe.
- **Self-exclusion in windowed limits (F1).** Sliding-window limit on DRAM/shared-memory/shaper requests omits the request under analysis. Unsafe.
- **Resampling equivalence in control co-design (F1).** `m` consecutive misses at period `T` treated as clean execution at `(m+1)·T`, ignoring gains tuned for `T`. Unsafe (stability).
- **Monotonicity and sustainability (F2).** Longer budget/WCET traced only on modified task while harming others; completion time monotone but response time not (TDMA/slot arbitration); sustainability proved for global/FP claimed for affinities or arbitrary JLFP. Unsafe when justifying minimal-parameter-only checks.
- **Exchange arguments (F2).** Total moved work fits freed interval, but moved piece leaves its release–deadline window or runs in parallel with itself.
- **Eligibility vs. rejection in priority assignment (F2).** Contradiction proof on DAG/precedence (e.g. mixed-criticality) treats non-sink ineligible nodes as tested and rejected. Breaks speedup bounds.
- **At most one job in flight (F3).** Per-segment/stage bounds composed additively under arbitrary deadlines or `R ≤ D` tests allowing backlogged consecutive jobs; constrained-deadline lemma used in induction with `D > T`. Unsafe.
- **Ingress constraint assumed everywhere (F3).** Source rate/spacing assumed for forwarded replies/fan-in; `"routes collide at most once"` under shared-tail dimension-ordered NoC routing. Unsafe.
- **Implicit system properties (F3).** Continuous vs. intermittent backlog, work-conservation, FIFO, or homogeneity assumed unstated; interrupts/DMA missed as unprotected write paths in RTOS security claims.
- **Split sub-jobs treated as independent sporadic jobs (F4).**
- **Blocking allowed by one job's slack, paid by another (F4).** Admission/limited-preemption check tests only highest-priority waiting job while another delayed job bears blocking. Unsafe.
- **Only triggering job checked at mode switch (F5).** New-mode obligation missed for other active high-criticality jobs. Unsafe (often by 1 time unit).
- **Incomplete transition-mode set (F5).** JSR control stability under deadline misses omits queue/overflow transitions.
- **Interrupt vs. context-switch preemption conflated (F5).**
- **Contracted/clustered DAG bound applied to original (F7).** Runtime schedules original vertices; contraction serializes work and drops internal precedence, enabling Graham anomalies. Unsafe.
- **Classic arguments imported (F7).** Idle-instant DBF under self-suspension (processor can idle with pending demand); first-fit half-full invariant under distinctness/anti-affinity; synchronous release under probabilistic execution times.
- **Critical-instant assumption invalid (F8).** Synchronous release or first job assumed worst under probabilistic execution, self-suspension, non-harmonic server periods, or arbitrary deadlines. Unsafe.
- **Single extremal alignment (F8).** Workload bound fixes last job at window end, missing carry-out when window isn't a multiple of `T`. Unsafe.
- **Carry-in omitted (F8).** `⌈t/T⌉` misses prior-released job executing inside window (high risk in probabilistic analyses borrowing deterministic counts). Unsafe.
- **Zero-anchored windows or cumulative masking (F8).** Overload extractors/regulators proved on prefixes or cumulative stats rather than all sub-windows. Unsafe.
- **Intended behavior as worst case (F8).** Adaptive/ML scheduler bounded by converged behavior rather than everything the monitor/barrier permits.
- **Mitigation credited early (F8).** Skip/abort/degradation credited to jobs released before the triggering overrun. Unsafe.
- **Demand counted by deadline under non-deadline scheduler (F8).** Under criticality order, fixed table, or FP, later-deadline jobs can execute inside `[t₁, t₂)`. Unsafe.
- **Jobs assumed present in affinity migration chains (F8)** when sporadic arrivals need not supply them. Unsafe.
- **Mean as worst case (F1)** in queueing/network delay; **truncated tail ratio (F3)** and **"almost surely" (F6)** in probabilistic miss analysis.

## Standard results commonly invoked in this subfield

Valid without restatement when hypotheses hold in the paper's model:
- **Liu–Layland & Dertouzos**: uniprocessor RM/EDF optimality and utilization bounds.
- **Processor-demand analysis**: Baruah DBF/SBF calculus, Chetto / Silly-Chetto inequalities, Mok–Dertouzos / Spuri equivalence, release/deadline points of interest, generalized-multiframe construction.
- **Response-time analysis**: fixed-point recurrence and least-fixed-point convergence; Bertogna interference bound; Davis–Burns global FP recurrence.
- **Priority & multiprocessor**: Audsley's optimal priority assignment (for priority-monotone tests); McNaughton wrap-around; Graham list-scheduling (work-span) and federated bounds; LPT and first-fit invariants; single-machine non-preemptive left-shift argument.
- **Structural**: hyperperiod periodicity of deterministic synchronous schedules; no timing anomalies under preemptive uniprocessor EDF.
- **Network calculus basics**: concatenation, backlog/delay/output bounds, left-over service curves (see `network-calculus` pack).

## Definitions and standing assumptions to check

For defender and arbiter (often exclude concerns via model section or footnotes):
- Implicit vs. constrained vs. arbitrary deadlines (e.g., `D > T` counterexample against `D ≤ T` paper).
- Work-conserving vs. non-work-conserving; fully vs. limited vs. non-preemptive.
- Synchronous vs. arbitrary phasing; harmonic periods; continuous vs. intermittent server backlog; `"bound"` vs. `"unbound"` tasks; warm vs. cold caches.
- Utilization within admissible bound / non-overload; mode-switch/abort/overrun/overflow-reset semantics; discrete vs. dense time (discrete time can make a floor safe).

## Counterexample attack surfaces

| Claim type | Shapes worth trying |
|---|---|
| Workload, carry-in, RBF | window misaligned with releases (`C = T`, non-multiple of `T`, first release just inside); all integer offsets `0..T−1` |
| "Synchronous release / first job is worst" | non-harmonic periods over hyperperiod so later job sees higher interference; probabilistic WCET, suspensions, non-preemptive segments |
| Runtime admission, blocking, limited preemption | burst of higher-priority releases during lower-priority job; non-preemptive segment > higher-priority slack |
| Mixed-criticality mode switches | late switch in window; overruns on every job; multiple active high-criticality jobs at switch |
| Interference with local quantity | heavily loaded other core so global max ≫ local value |
| Per-processor parameters | same interfering task with differing jitter across two cores vs. single formula value |
| Additive end-to-end / segment bounds | segments misaligned with TDMA/slots; segment > period causing pipeline backlog; two concurrent jobs of same task |
| Slot-based arbitration | start just before vs. after owned slot (non-monotone response time) |
| DAG and parallel tasks | chain-then-fork; fan-in to single sink; contracted graph vs. work-conserving original schedule; ≤ 6 vertices on 2 cores |
| Networks-on-chip | fan-in at common destination; routes sharing a common tail |
| Event models, regulators | early burst saturating running max followed by later burst; late-starting windows |
| Control under deadline misses | unstable plant with `m` consecutive misses vs. `"period (m+1)·T"` |

Hunt pitfalls: hyperperiod-boundary releases, deadline-model confusion, ignored self-suspensions or DAG topological order, tie dependence (prefer distinct periods/deadlines or test all tie orders).

## Short-hunt defaults

- **Size**: 1–3 tasks (4 for affinities/mixed-criticality), 1–3 cores, DAGs ≤ 6 vertices, NoCs ≤ 4×4.
- **Parameters**: periods `2..12` (harmonic, non-harmonic, ≥ 1 coprime pair); `C ∈ 1..T` (include `C = T`); `D ∈ C..T` (both ends).
- **Phasing & windows**: synchronous plus all integer offsets `0..T−1`; simulate full hyperperiod (2–3 with offsets) checking every job; window lengths `1..2·max T` (including `< T` and non-multiples).
- **Events**: overruns/failures/degradations at every job and integer instant of first busy window.
- **Invariants asserted**: no execution before release, no concurrent jobs of a sequential task, per-window demand ≤ supply, Graham bound `makespan ≤ L + (vol − L)/m` for work-conserving DAGs, base-policy feasibility.

## Subfield index

| Subfield | Look especially at |
|---|---|
| DAG / parallel | perfect parallelism; independent copies and reconvergence; contracted-graph bound; eligibility vs rejection |
| Mixed-criticality | only the triggering job checked; mitigation credited early; deadline-window demand under criticality order |
| Probabilistic timing | mean as worst case; truncated tails; critical instant; carry-in; "almost surely" |
| Networks, NoC, queueing | ingress constraint; windowed limits; routes colliding more than once |
| Event models, regulation | windows anchored at zero, cumulative masking |
| Shared resources, memory | partial blocking terms; self-exclusion; blocking paid by another job |
| Control, weakly-hard | resampling equivalence; transition-mode set |
| Self-suspension | idle-instant argument; critical instant |
| Hierarchical / server-based | server-level justification for dropping task-level phasing terms |
| Multiprocessor with affinities | monotonicity under one scheduler class; jobs assumed present |
| Learning-enabled scheduling | intended behaviour as worst case |
