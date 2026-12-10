---
description: Dispatches a fresh defender subagent and a fresh arbiter subagent to stress-test an audit finding. Each runs in isolated context for genuine independence — defender doesn't know about the arbiter, arbiter wasn't involved in producing the defense.
argument-hint: <result-label> [mode=adversarial|rigorous]
---

# /stress-test-defense

Stress-test an audit finding via fresh defender and arbiter subagents and synthesize their outputs. Parse `$ARGUMENTS` for `<result-label>` (e.g., `"Theorem 3"`, `"Lemma 4.2"`) and optional `mode=adversarial|rigorous` (default `adversarial`).

## Why two separate subagents

Running `defend-finding` and `arbitrate-finding` in separate fresh contexts preserves structural independence: the defender argues without anticipating a rebuttal, and the arbiter evaluates both sides cold while keeping intermediate noise out of the main conversation.

## Steps

### 1. Gather inputs
Required (from context or ask the user once): `audit-proof` Markdown and paper text/PDF path.
Optional: counterexample report, formalization report + statement review, extracted system model/notation.
Pass `fetch: yes` to the defender unless the user said not to fetch (then `fetch: no`); subagents cannot ask mid-run.

### 2. Dispatch the defender
Start fresh-context subagents without conversation history:
- **Claude Code**: `Agent` tool (`subagent_type` = agent name).
- **Codex**: `spawn_agent` (`agent_type` = agent name, `fork_turns: "none"`, or `fork_context: false`); `wait_agent`.
- **OpenCode**: `subagent` tool with agent ID; wait for completion message.
- **Antigravity**: `invoke_subagent` (`TypeName` = agent name); arrives via message.

Spawn `defend-finding` with: full paper text/path, verbatim audit, counterexample and formalization report/review (if any), `mode`, `fetch: yes|no`, applicable domain-pack paths (from audit or matching `detection_hints` in `audit-proof/domain-packs/`), and `model-map.md` (if present). Wait for its Markdown output.

### 3. Dispatch the arbiter
Spawn `arbitrate-finding` in a **separate** fresh subagent (never nested in or given the defender's reasoning trace) with: full paper text/path, verbatim audit, verbatim defense from Step 2, counterexample and formalization report/review (if any), `mode`, domain-pack paths, and `model-map.md` (if present). Wait for its Markdown output.

### 4. Synthesize and report

```markdown
# Stress-Test: <result label>

**Mode**: <mode>
**Arbiter verdict**: <verdict>
**Confidence**: <confidence>

## Bottom line
1–3 sentences summarizing the arbiter's rationale.

## Defense (full text)
<verbatim defender output>

## Arbiter verdict (full text)
<verbatim arbiter output>

## Recommended action
- `true_positive` / `likely_true_positive` → run `writeup-finding`.
- `inconclusive` → list unresolved references to retrieve.
- `likely_false_positive` / `false_positive` → summarize dismissal reasoning for the record.
```

## Tool fallback
If subagents are unavailable, warn that independence will be degraded and offer:
- **Option A (recommended)**: run [agents/defend-finding.md](../agents/defend-finding.md) and [agents/arbitrate-finding.md](../agents/arbitrate-finding.md) sequentially in two separate fresh conversations.
- **Option B**: run both inline here and mark the report `independence: degraded`.
