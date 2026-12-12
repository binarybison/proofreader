# Installing Proofreader

Proofreader is written as a Claude Code plugin, and the same skills and agents run in Codex, OpenCode and Antigravity. For those three tools, `scripts/port.py` translates the plugin into each tool's own format and copies it into that tool's configuration directories. The pipeline, the prompts and the report format are the same everywhere.

| | Claude Code | Codex | OpenCode | Antigravity |
|---|---|---|---|---|
| Install | plugin marketplace | `port.py install codex` | `port.py install opencode` | `port.py install antigravity` |
| Run the pipeline | `/proofread paper.pdf` | `$proofread paper.pdf` | `/proofread paper.pdf` | `/proofread paper.pdf` |
| Fresh-context subagents (defender, arbiter, …) | yes | yes | yes | yes |
| Per-agent tool limits (e.g. arbiter cannot edit files) | yes | no: agents inherit the session's sandbox | yes | yes |
| Reading a PDF page as an image | native | renders the page to PNG, then `view_image` | native for whole PDFs; renders single pages | native page ranges; render fallback |
| Fetching cited sources (unless `fetch=no`) | WebFetch | `curl` through the shell, if network access is allowed | `webfetch` | `read_url_content` |

## Common prerequisites

- **Python 3.9+**. The installer uses only the standard library.
- **PyMuPDF** for PDF input: `pip install pymupdf pymupdf4llm`. `pymupdf4llm` is the preferred text extractor, and PyMuPDF renders PDF pages to images in tools that cannot open a PDF page directly.
- **For the optional formalization stage**: a Rocq or Lean toolchain and a built library. For real-time systems papers we recommend Rocq with [Prosa](https://prosa.mpi-sws.org/); see [Rocq and Prosa](#rocq-and-prosa) below. For a Lean library, you need `elan` and the library built (e.g. `cd ~/lean/my-library && lake exe cache get && lake build`). `/proofreader-setup` checks all of these, offers to install or build what is missing (only after you approve each step), and test-compiles your library.

Clone the repository once:

```sh
git clone https://github.com/binarybison/proofreader.git ~/proofreader
cd ~/proofreader
```

**Updating**: `git pull`, then re-run the same `install` command. Files removed from Proofreader are removed from your install too.

**Uninstalling**: `python3 scripts/port.py uninstall <tool>` (add the same `--project` you installed with).

**Safety**: `install` never overwrites a file it did not put there; if a skill or agent of the same name already exists, it stops and names it. It records what it installed in `~/.proofreader/installs/`, which is also what `uninstall` removes.

**Project scope**: every tool also accepts `--project <dir>`, which installs into that project's configuration directories instead of your user-level ones. Use it to try Proofreader in one repository, or to commit a pinned copy alongside a paper.

**First run**: after installing, run `/proofreader-setup` (`$proofreader-setup` in Codex) in your working directory. It checks the prerequisites above and writes `.claude/proofreader.local.md` with your choices.

**Settings**: standing choices (`mode`, `format`, `formalize`, `library`, `opam_switch`, `targets`, `hunt`, `budget`, `total_budget`, `fetch`, `domain`) go in `.claude/proofreader.local.md` in your working directory in every tool; see the [README Options table](../README.md#options).

## Rocq and Prosa

Formalization is optional and library-agnostic, but for real-time systems papers [Prosa](https://prosa.mpi-sws.org/) is the exemplar: the established, readable Rocq library of definitions and proofs for schedulability analysis. `/proofreader-setup` installs it for you, step by step and with your approval, or prints the commands for you to run. The manual steps are below. Prosa's [README](https://gitlab.mpi-sws.org/RT-PROOFS/rt-proofs/-/blob/master/README.md) is the authority on versions. The commands below contain no version numbers: they install the latest Prosa release and let Prosa's own files pick the matching Rocq and MathComp.

**1. opam**, the OCaml package manager through which Rocq and Prosa are distributed (skip if `opam --version` works):

```sh
brew install opam      # macOS; on Linux see https://opam.ocaml.org/doc/Install.html
opam init
```

**2. Install the latest Prosa release.** Use whichever route gives you the latest release. Compare the latest release tag with the newest opam package:

```sh
git ls-remote --tags --refs https://github.com/PROSA-Project/prosa.git | sed 's#.*refs/tags/##' | sort -V | tail -1   # latest release
gh api repos/rocq-prover/opam/contents/released/packages/rocq-prosa --jq '.[].name'                           # opam packages
```

(Without the GitHub CLI, browse https://github.com/rocq-prover/opam/tree/master/released/packages/rocq-prosa.) If opam has the latest release, use 2a; otherwise use 2b. Either way, creating a switch compiles OCaml, Rocq and MathComp, which takes a while.

**2a. Released package**, when opam has the latest release. Install it in a dedicated, initially empty switch, so it cannot disturb your other OCaml or Rocq work and opam picks a compatible OCaml itself:

```sh
opam switch create proofreader-prosa --empty \
  --repositories=default,rocq-released=https://rocq-prover.org/opam/released
opam install --switch=proofreader-prosa rocq-prosa
```

Settings: `library: prosa`, `opam_switch: proofreader-prosa`.

**2b. From source**, when opam trails the latest release, or to browse or modify Prosa. Prosa's own script creates a switch pinned to the Rocq and MathComp versions the checked-out release requires (it also installs CoqEAL, which only Prosa's optional POET refinements need):

```sh
git clone https://gitlab.mpi-sws.org/RT-PROOFS/rt-proofs.git ~/prosa   # mirror: https://github.com/PROSA-Project/prosa
cd ~/prosa
git checkout "$(git tag --sort=-v:refname | head -1)"                  # latest release
less scripts/mk-opam-switch.sh                                          # read it first: it names the switch it creates
bash scripts/mk-opam-switch.sh
opam exec --switch=<switch-it-created> -- make -j"$(getconf _NPROCESSORS_ONLN)"
```

Settings: `library: ~/prosa` (absolute path), `opam_switch: <switch-it-created>`.

**3. Test.** Prosa built under one Rocq version cannot be loaded by another (Rocq reports a *bad version number*), which is why Proofreader records the switch. Check that a one-line import compiles:

```sh
printf 'Require Import prosa.model.task.concept.\n' > /tmp/prosa_test.v
opam exec --switch=<switch> -- rocq c -w -notation-overridden -R ~/prosa prosa /tmp/prosa_test.v
# released package: use proofreader-prosa and drop  -R ~/prosa prosa
```

Then save the settings in `.claude/proofreader.local.md` (or let `/proofreader-setup` write them):

```markdown
---
formalize: rocq
library: /Users/you/prosa        # or: prosa, for the released package
opam_switch: <switch>            # or: proofreader-prosa
---
```

**Other Rocq libraries** work the same way: build the library in an opam switch, and set `library:` to its checkout path and `opam_switch:` to the switch. Proofreader reads the logical name from the library's `_CoqProject`.

---

## Claude Code

```text
/plugin marketplace add ~/proofreader
/plugin install proofreader@binarybison
```

Claude Code reads the plugin from the clone, so a `git pull` updates it with no reinstall. Note that the plugin follows the clone's checked-out branch.

---

## Codex

Requires a Codex release with subagents (CLI 0.174 or later has them on by default).

```sh
python3 scripts/port.py install codex
```

This installs:

- the skills into `~/.agents/skills/`, including `proofread`, `proofreader-setup`, `stress-test-defense` and `diff-proofread`. Codex has deprecated custom prompts in favor of skills, so the slash commands become skills;
- the six agents into `~/.codex/agents/` as TOML agent definitions (`$CODEX_HOME/agents/` if you set `CODEX_HOME`).

Start Codex and run:

```text
$proofread papers/my-draft.pdf mode=adversarial
```

(or pick the skill from `/skills`). Everything after the skill name is the argument string, just as after `/proofread` in Claude Code.

Notes:

- **Use the installer, not `codex plugin` or `/import`.** Codex can read a Claude plugin's manifest, but it does not load plugin agents, and it skips any command that uses `$ARGUMENTS`, which includes all of Proofreader's. The installer converts both.
- **Project scope** (`--project <dir>`) writes `<dir>/.agents/skills/` and `<dir>/.codex/agents/`. Codex loads project agents only in a project you have marked as trusted.
- **Subagent independence.** Codex's `spawn_agent` copies the parent conversation into the subagent unless told not to. Proofreader's orchestrators ask for `fork_turns: "none"`; if you dispatch an agent by hand, ask for a fresh context too.
- **Tool limits are not enforced per agent.** Every agent inherits your session's sandbox and approval settings, so the arbiter and statement reviewer *could* edit files; their instructions tell them not to.
- **Sandbox.** The counterexample hunt and the formalization run Python, Lean or Rocq. A `workspace-write` sandbox with the report directory inside the workspace is enough for most runs. Fetching cited sources needs network access, so leave `fetch=no` unless you enable it.
- `~/.agents/skills/` is also read by OpenCode and Antigravity. The skills are tool-neutral, so sharing them is harmless.

---

## OpenCode

Requires OpenCode 2.4 or later (V2 configuration).

```sh
python3 scripts/port.py install opencode
```

This installs into `~/.config/opencode/` (or `$XDG_CONFIG_HOME/opencode/`):

- `skills/`: the skills, unchanged;
- `agents/`: the six agents as `mode: subagent`, with each agent's Claude Code tool list translated into an OpenCode `permissions` list (for instance, the arbiter may read, search and run shell commands, but not edit or write files);
- `commands/`: `/proofread`, `/proofreader-setup`, `/stress-test-defense` and `/diff-proofread`.

Start OpenCode and run:

```text
/proofread papers/my-draft.pdf mode=adversarial
```

Notes:

- **Project scope** (`--project <dir>`) writes `<dir>/.opencode/{skills,agents,commands}/`.
- **Subagents run in the background** in OpenCode; the orchestrator waits for each completion message before using its report. They inherit the session's model.
- **Stopping a run.** Subagents run on OpenCode's background server (`opencode serve --service`), even when the run itself was started with `opencode run --standalone`. Killing the `opencode run` process stops the orchestrator but not subagents it has already dispatched; they keep calling the model until they finish. To stop everything, run `opencode service stop` (this ends every session on the server; OpenCode starts it again on next use). With a local model, check that it has gone idle (for LM Studio, `lms ps`).
- **Nesting depth.** OpenCode allows one level of subagents by default. Proofreader only dispatches from the main session, so this is enough.
- To check the agents loaded: `opencode debug agents` lists them; Proofreader's six should show `mode: subagent`.

---

## Antigravity

Works in the Antigravity App, the IDE and the CLI (`agy`), in releases with plugins and custom subagents (late 2026; tested with `agy` 1.5.26).

```sh
python3 scripts/port.py install antigravity
agy plugin list          # proofreader should appear, enabled, with 10 skills and 6 agents
```

This installs a native Antigravity plugin into `~/.gemini/config/plugins/proofreader/`, which the App, IDE and CLI all read. It contains:

- the skills, plus `proofread`, `proofreader-setup`, `stress-test-defense` and `diff-proofread` as skills, because Antigravity plugins do not load commands. Skills are invoked as slash commands, so usage is unchanged;
- the six agents as custom subagents, with Antigravity tool names (`read_file`, `run_command`, `read_url_content`, …).

Run:

```text
/proofread papers/my-draft.pdf mode=adversarial
```

Notes:

- **Project scope** (`--project <dir>`) installs the plugin into `<dir>/.agents/plugins/proofreader/`. Sessions started in that project load it, but `agy plugin list` and `agy agents` (as of `agy` 1.5.26) list only user-level plugins, so don't use them to check a project install.
- **Use the installer rather than `agy plugin import`.** Antigravity can import a Claude Code plugin, but it maps tool names generically and rewrites `$ARGUMENTS` heuristically. The installer's output is what has been validated (`agy plugin validate --strict` passes).
- **Skill size.** Antigravity loads only the first 24,000 bytes of a skill. The installer moves overflow sections of the longest skill (`audit-proof`) into a `references/` file and tells the agent to read it first, so nothing is lost.
- **PDFs.** Antigravity's file viewer can read PDF page ranges, but has been reported unreliable with non-Gemini models; the skills fall back to rendering the page to PNG.
- **Command execution.** The App runs shell commands in a sandbox by default. The counterexample hunt and formalization need Python and your Lean/Rocq toolchain; if commands are blocked, allow them for the session or adjust the agent's `commandExecutionPolicy`.

---

## Any other tool

Every skill, agent and command is plain Markdown. In a tool without these mechanisms, paste the body of `skills/<name>/SKILL.md`, `agents/<name>.md` or `commands/<name>.md` as a prompt and append your inputs. Run the defender and arbiter in **separate conversations** so they stay independent, and mark such reports `independence: degraded`.
