---
description: One-time Proofreader setup for a new user or project. Checks what Proofreader needs on this machine (PDF extraction, optional LaTeX, and for formalization a Lean or Rocq toolchain with a built library such as Prosa), offers to install or build what is missing (each step only after the user approves it), test-compiles the library, and saves standing settings to .claude/proofreader.local.md. Use when the user is setting up Proofreader, asks how to point it at Prosa or a Lean library, or a /proofread run failed on a missing tool or library.
argument-hint: "[formalize=off|lean|rocq] [library=<path|name>] [opam_switch=<name>] [check]"
---

# /proofreader-setup

Get a new user from "plugin installed" to "`/proofread` runs with the settings they want". At the end, every tool their settings need is present and tested, and `.claude/proofreader.local.md` in the working directory records their choices, so later runs need no flags.

Parse `$ARGUMENTS`: `formalize=`, `library=` and `opam_switch=` answer those questions in advance; `check` means verify only — install nothing and write nothing, just report.

## How to work

- **Ask, then act.** Before every install, build, clone or file write, show the exact command or file content and wait for approval. Installs change the user's machine and can take minutes; the user decides. If they decline, record the step as not done and move on.
- **Use what is there.** Install into the active Python environment (`python3 -m pip`), an existing opam switch the user names (or a new dedicated one, as below), or the user's existing `elan`. Never use `sudo`, `--break-system-packages`, or a new global environment without asking specifically. Never modify a library checkout except to build it.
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

Proofreader works with any Lean or Rocq library; the library supplies the reviewed definitions that formal statements are built on. Help the user choose:
- **Real-time systems paper → Rocq with [Prosa](https://prosa.mpi-sws.org/)** (recommended). Prosa is the established, peer-reviewed library of definitions and proofs for real-time scheduling, written to be readable by scheduling researchers without a background in formal proofs. Its trace-based semantics, task and arrival models, scheduling policies and response-time analyses (`behavior/`, `model/`, `analysis/`, `results/`) cover most of what such papers assume, so statements built on it rest on definitions the community has already reviewed, and the user can read those definitions when checking the formalization review.
- **Mathematics or theory paper → Lean with Mathlib**, or a Lean library built on it.
- **A library they already use** (another Rocq development, a Lean project): set it up as below and record its path.

**Rocq with Prosa.** Prosa's own README and opam files are the source of truth for versions, which change with each release; read them (from the user's checkout, or fetched from `https://gitlab.mpi-sws.org/RT-PROOFS/rt-proofs`, mirrored at `https://github.com/PROSA-Project/prosa`) rather than relying on memory, and quote the commands you take from them.

1. **opam.** Check `opam --version`. If it is missing, explain that opam is the OCaml package manager through which Rocq and Prosa are distributed, and offer the platform's install (`brew install opam` on macOS; the distribution package or the official installer from https://opam.ocaml.org/doc/Install.html on Linux), followed by `opam init`. Show the commands first.
2. **Find an existing Prosa.** Prosa compiled under one Rocq version cannot be loaded by another, so a Prosa is usable only together with the opam switch it was built in. Check every switch (`opam switch list`), not only the active one: for each, `opam list --switch=<s> --installed --columns=name,version rocq-prosa coq-prosa rocq-core coq-core`. Ask whether the user has a checkout, then look in likely places (`~/prosa`, and the user's usual source folders such as `~/src` or `~/code`, a few levels deep, for directories named `prosa*` or `rt-proofs*` containing `_CoqProject` and `behavior/`). For a checkout, find the switch it was built with: try the switches whose `rocq-core` matches the checkout's `rocq-prosa.opam` dependency.
3. **Test-compile** each candidate, in a temporary directory, with a one-line file `Require Import prosa.model.task.concept.`:
   `opam exec --switch=<s> -- rocq c -w -notation-overridden -R "<prosa-path>" prosa <file>` (drop `-R …` for an opam-installed Prosa; use `coqc` instead of `rocq c` before Rocq 9). The first candidate that compiles is the one to record; if several do, prefer the newest Prosa and say which you chose. If it is older than the latest release (step 4 shows how to find it), say so and offer to install the latest alongside it; keep the existing one if the user prefers.
4. **If no Prosa compiles, offer to install the latest release.** New users should get the newest Prosa release. Find it, and what the opam package provides, without installing anything:
   - latest release: `git ls-remote --tags --refs https://github.com/PROSA-Project/prosa.git | sed 's#.*refs/tags/##' | sort -V | tail -1`
   - newest opam package: `gh api repos/rocq-prover/opam/contents/released/packages/rocq-prosa --jq '.[].name'` (or browse https://github.com/rocq-prover/opam/tree/master/released/packages/rocq-prosa)

   Recommend the route that gives the latest release: the released package if opam already has it, otherwise from source. Tell the user both versions and why you recommend that route; let them choose; then show each command and run it only on approval. Creating a switch compiles OCaml, Rocq and MathComp and can take a long time; say so before starting. Do not write version numbers into commands from memory: take them from the steps here or from Prosa's own files.
   - **Released package** (when opam has the latest release). The simplest route, and the one Prosa's README prefers for using rather than modifying Prosa. Install it in a dedicated, initially empty switch, so it cannot disturb the user's other OCaml or Rocq work and opam chooses a compatible OCaml itself:
     ```sh
     opam switch create proofreader-prosa --empty \
       --repositories=default,rocq-released=https://rocq-prover.org/opam/released
     opam install --switch=proofreader-prosa rocq-prosa
     ```
     Record `library: prosa` and `opam_switch: proofreader-prosa`.
   - **From source** (when opam trails the latest release, or to browse the sources and `coqdoc` locally, or to work on Prosa itself). Clone to a path the user chooses and check out the latest release tag found above, unless they want the development branch. Create a switch with Prosa's own `scripts/mk-opam-switch.sh`, which pins the Rocq and MathComp versions that release requires; read the script and show it to the user first (it also installs CoqEAL, needed only for Prosa's optional POET refinements, and names the switch it creates). Then build: `opam exec --switch=<s> -- make -j<cores>` in the checkout (a few minutes). Record the checkout's absolute path as `library:` and the switch as `opam_switch:`.
   - **Guide only.** If the user would rather run the installation themselves, or declines a step, write out the complete command sequence for the route they chose, as a commented, copy-pasteable block, and tell them how to come back: re-run `/proofreader-setup` (in Claude Code they can run each line with the `!` prefix so its output lands in the conversation). Record what was not done.
   After installing, repeat the test compile.
5. **Record** `library:` (checkout path, or `prosa` for an opam install) and `opam_switch:` (the switch that compiled). Recording the switch lets `/proofread` use the right Rocq whatever switch the user's shell has active.
6. **Point the user to Prosa's documentation** (https://prosa.mpi-sws.org/documentation.html, or `make htmlpretty` in a checkout): the formalization review names the Prosa definitions each statement rests on, and reading them is part of checking it.

**Another Rocq library.** Ask for the checkout path; read its `_CoqProject` for the `-R`/`-Q` logical name and its README for dependencies and build steps; find the switch it builds in, as for Prosa; test-compile a two-line file importing one of its modules with `opam exec --switch=<s> -- rocq c -R "<path>" <logical-name> <file>`; record `library:` and `opam_switch:`.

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

End with a short table: each check (PDF extraction, LaTeX, prover, opam switch (Rocq), library, test compile, settings file), its status (`ok`, `installed`, `skipped`, `missing`, `failed`), and for anything not `ok`, the exact command or step that would fix it. Then give the command to run next, e.g. `/proofread papers/my-draft.pdf`, plus `formalize=…` if formalization is set up but they left it off by default.
