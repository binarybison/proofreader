---
description: One-time Proofreader setup for a new user or project. Checks what Proofreader needs on this machine (PDF extraction, optional LaTeX, and for formalization a Lean or Rocq toolchain with a built library such as Prosa), offers to install or build what is missing (each step only after the user approves it), test-compiles the library, and saves standing settings to .claude/proofreader.local.md. Use when the user is setting up Proofreader, asks how to point it at Prosa or a Lean library, or a /proofread run failed on a missing tool or library.
argument-hint: "[formalize=off|lean|rocq] [library=<path|name>] [check]"
---

# /proofreader-setup

Get a new user from "plugin installed" to "`/proofread` runs with the settings they want". At the end, every tool their settings need is present and tested, and `.claude/proofreader.local.md` in the working directory records their choices, so later runs need no flags.

Parse `$ARGUMENTS`: `formalize=` and `library=` answer those questions in advance; `check` means verify only — install nothing and write nothing, just report.

## How to work

- **Ask, then act.** Before every install, build, clone or file write, show the exact command or file content and wait for approval. Installs change the user's machine and can take minutes; the user decides. If they decline, record the step as not done and move on.
- **Use what is there.** Install into the active Python environment (`python3 -m pip`), the active opam switch, or the user's existing `elan`. Never use `sudo`, `--break-system-packages`, or a new global environment without asking specifically. Never modify a library checkout except to build it.
- **Test by compiling, not by looking.** A library counts as ready only when a two-line file importing one of its modules compiles with the command `formalize-result` uses (see its *Test the toolchain first*). Build directories and `opam list` can mislead.
- **Prefer the project's own instructions.** For exact dependency versions and build steps, read the library's README or INSTALL file in its checkout rather than relying on memory, and quote the commands you take from it.
- **Explain briefly.** The user is new to Proofreader. Say in a sentence why each piece matters, and what they lose by skipping it.

## Steps

### 1. Existing settings

Look for `.claude/proofreader.local.md` in the working directory (by exact path; hidden-file searches miss it). If it exists, show its settings and use them as the defaults for the questions below. Say that settings live per working directory, so a user with several papers can keep one per project or run from one directory.

### 2. Paper input

- **PDF extraction:** check `python3 -c "import pymupdf, pymupdf4llm"`. Without them Proofreader falls back to weaker text extraction and cannot render pages for equation OCR. Offer `python3 -m pip install pymupdf pymupdf4llm`.
- **LaTeX source** needs nothing extra. Mention that `.tex` input is more faithful than PDF when the user has it.

### 3. Output format

Ask which format they want for finding briefs and the formalization review: `markdown` (default, nothing to install), `latex`, `html`, or `pdf`. For `latex` or `pdf`, check `latexmk` and `lualatex` (or `xelatex`); if missing, say how to install a TeX distribution on their platform, but do not install one yourself — it is large.

### 4. Formalization (optional)

Ask whether they want the optional formalization stage, explaining in two sentences what it does (states results in Lean or Rocq on an existing library and tries to prove or refute them with a kernel check) and what it costs (a toolchain, a built library, and much longer runs). Make clear that a formal proof still needs their review against the paper. If they choose `off`, skip to step 5.

**Rocq with Prosa** — the established library for real-time scheduling:
1. Check for Rocq: `rocq --version` (or `coqc --version` on older installs) and `opam switch list`.
2. Find Prosa: ask whether they have a checkout. Otherwise check whether `prosa` is installed in the active switch, then look for checkouts in likely places (e.g. `~/prosa` and the user's usual source folders such as `~/src` or `~/code`, a few levels deep, directories named `prosa*` containing `_CoqProject` and `behavior/`).
3. Test-compile, in a temporary directory, a file containing `From mathcomp Require Import all_ssreflect.` and `Require Import prosa.model.task.concept.` with `rocq c -w -notation-overridden -R "<prosa-path>" prosa <file>` (drop `-R …` for an opam-installed Prosa).
4. If there is no working Prosa: the opam package `coq-prosa` stops at 0.5 (Coq < 8.17), so for Rocq 9 Prosa is built from source. Offer, step by step: clone `https://github.com/PROSA-Project/prosa` to a path they choose; create or reuse an opam switch with the Rocq and MathComp versions Prosa's README requires; install those dependencies; run `make -j<cores>` in the checkout (about 5 minutes on 8 cores). Then repeat the test compile.
5. Record `library:` as the checkout's absolute path, or `prosa` for an opam install.

**Lean** — Proofreader formalizes on a Lake project the user names:
1. Check for `elan`, `lake` and `lean`. If missing, offer the installer from the official `elan` repository (https://github.com/leanprover/elan), shown to the user first.
2. Ask which Lean library to use. Be candid: there is no established Lean library for real-time scheduling; for a real-time paper, Rocq with Prosa is the stronger choice today. For a mathematics or theory paper, Mathlib is enough: offer to create a Mathlib project (`lake new <name> math` in a directory they choose, then `lake exe cache get` and `lake build`).
3. For an existing project, read its `lakefile` for the library's root module, run `lake build` if the user agrees, and test-compile a two-line file importing that module with the `lake env lean` command from `formalize-result`.
4. Record `library:` as the project's absolute path.

Also ask (offering the defaults): which results to formalize (`targets`, default `flagged`) and a per-subagent time budget (`budget`, in minutes).

### 5. Other standing choices

Offer the remaining settings, each with its default and a one-line reason someone would change it:
- `mode`: `adversarial` (default; harshest reading, for self-review) or `rigorous` (reviewer tone).
- `fetch`: `yes` (default; subagents may fetch cited open-access sources) or `no` (for a confidential draft or no network), or `ask`.
- `total_budget`: an overall time cap in minutes, for unattended or cost-conscious runs.
- `domain`: leave unset to auto-detect the subfield pack, or name one from `audit-proof/domain-packs/`.

### 6. Save settings

Unless `check` was given, show the full proposed `.claude/proofreader.local.md`: YAML frontmatter with only the keys the user set or changed, followed by a short comment block recording what was tested and when. On approval, write it, keeping any keys from an existing file the user did not change.

## Report

End with a short table: each check (PDF extraction, LaTeX, prover, library, test compile, settings file), its status (`ok`, `installed`, `skipped`, `missing`, `failed`), and for anything not `ok`, the exact command or step that would fix it. Then give the command to run next, e.g. `/proofread papers/my-draft.pdf`, plus `formalize=…` if formalization is set up but they left it off by default.
