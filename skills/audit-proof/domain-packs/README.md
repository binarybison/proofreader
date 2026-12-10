# Domain packs

Built-in flaw patterns ([`../references/flaw-patterns.md`](../references/flaw-patterns.md)), the calibration filter, attack surfaces, and standard results are field-neutral across mathematics, theoretical CS, physics, engineering, and systems. **Domain packs** add subfield-specific flaw forms, standard results, standing assumptions, and counterexample shapes—extending the core without replacing it. Packs live under `audit-proof/domain-packs/` so every port ships them.

## How packs are selected

- `/proofread` selects packs once after Stage 0 (`domain=` if set, `domain=none` for none, or else packs whose `detection_hints` clearly match the paper), logs them in `report.md`, and passes their paths to every stage.
- Standalone `audit-proof` and `evaluate-paper` use user-named packs or clear `detection_hints` matches; papers matching no pack run on the built-in patterns alone.

## Which stage reads which section

| Section | Read by | Purpose |
|---|---|---|
| frontmatter `detection_hints` | `/proofread`, `audit-proof` | choosing the pack |
| *When this pack applies* | everyone | scope |
| *Model checklist* | `evaluate-paper`, `audit-proof` | model choices to record and check |
| *Triage red flags* | `evaluate-paper` | which results deserve an audit |
| *Common flaws in this subfield* | `audit-proof` | subfield forms of built-in families |
| *Standard results commonly invoked in this subfield* | `audit-proof`, `defend-finding`, `arbitrate-finding` | steps not treated as gaps when hypotheses hold |
| *Definitions and standing assumptions to check* | `defend-finding`, `arbitrate-finding` | assumptions that often exclude a concern |
| *Counterexample attack surfaces* | `find-counterexample` | instance shapes that break claims |
| *Short-hunt defaults* | `find-counterexample` | sizes and parameter ranges for short hunts |

Only the frontmatter and *When this pack applies* are required.

## Available packs

| Pack | Status | Scope |
|---|---|---|
| [`real-time`](real-time.md) | Full | Real-time scheduling and timing analysis: uniprocessor/multiprocessor, RTA, mixed-criticality, DAGs, probabilistic timing, shared resources, networks, control |
| [`network-calculus`](network-calculus.md) | Starter | Deterministic network calculus, `(min,+)` algebra, arrival/service curves |

Candidate future packs: control-theoretic bounds, probabilistic real-time, distributed real-time, shared hardware resources, online algorithms, numerical analysis, statistical physics.

## Contributing a pack

- **Hand-written**: start from [`real-time.md`](real-time.md) (full) or [`network-calculus.md`](network-calculus.md) (minimal). Avoid repeating built-in patterns—give the subfield's *form* tagged with its family (e.g., `carry-in omitted (F8)`), list standard results with hypotheses, add attack surfaces and short-hunt defaults, and write specific `detection_hints`.
- **From observed flaws**: tag mechanisms, group into built-in families keeping only subfield-specific details, draft in the template above using concrete phrasing without paper names, and hand-edit to prevent overgeneralization.

## Pack file format

```markdown
---
name: <pack-name>
applies_to: one line describing which papers this targets
detection_hints:
  - keywords, notation, venues or citations that signal the subfield
---

# Domain pack: <Pack name>

## When this pack applies
## Model checklist
## Triage red flags
## Common flaws in this subfield
## Standard results commonly invoked in this subfield
## Definitions and standing assumptions to check
## Counterexample attack surfaces
## Short-hunt defaults
```

Keep packs concise (a few thousand words at most), since several stages read them alongside the paper.
