#!/usr/bin/env python3
"""Build and install Proofreader for Codex, OpenCode and Antigravity.

The Claude Code plugin layout in this repository (skills/, agents/, commands/)
is the single source of truth. This script translates it into each tool's own
format and copies the result into that tool's configuration directories.

    python3 scripts/port.py install codex              # user scope
    python3 scripts/port.py install opencode --project ~/papers/my-draft
    python3 scripts/port.py install antigravity
    python3 scripts/port.py uninstall codex
    python3 scripts/port.py build opencode --out /tmp/proofreader-opencode

What changes per tool:

  codex        skills -> ~/.agents/skills; agents -> ~/.codex/agents/*.toml;
               commands become skills (Codex custom prompts are deprecated).
  opencode     skills -> ~/.config/opencode/skills; agents -> .../agents/*.md
               (mode: subagent, permissions list); commands -> .../commands.
  antigravity  a native plugin in ~/.gemini/config/plugins/proofreader with
               skills and agents (Antigravity tool names); commands become
               skills (Antigravity plugins do not load commands/).

Re-run `install` after `git pull` to pick up changes. Install refuses to
overwrite anything it did not put there itself unless --force is given; the
record of what it installed lives in ~/.proofreader/installs/.

Standard library only; Python 3.9+.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import shutil
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
TARGETS = ("codex", "opencode", "antigravity")


# --------------------------------------------------------------------------
# Reading the Claude Code sources
# --------------------------------------------------------------------------

def parse_md(path: pathlib.Path) -> tuple[dict, str]:
    """Split a Markdown file into (frontmatter dict, body).

    The plugin's frontmatter is flat `key: value`, with JSON lists for tools,
    so a full YAML parser is unnecessary.
    """
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        return {}, text
    end = text.index("\n---\n", 4)
    meta: dict = {}
    for line in text[4:end].splitlines():
        if not line.strip():
            continue
        key, _, value = line.partition(":")
        value = value.strip()
        if value.startswith("["):
            value = json.loads(value)
        elif len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        meta[key.strip()] = value
    return meta, text[end + 5:].lstrip("\n")


def sources():
    skills = sorted(p for p in (ROOT / "skills").iterdir() if (p / "SKILL.md").is_file())
    agents = sorted((ROOT / "agents").glob("*.md"))
    commands = sorted((ROOT / "commands").glob("*.md"))
    return skills, agents, commands


def plugin_meta() -> dict:
    return json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))


def q(s: str) -> str:
    """A YAML/TOML-safe double-quoted string (JSON string syntax is valid in both)."""
    return json.dumps(s, ensure_ascii=False)


def frontmatter(fields: list[tuple[str, object]]) -> str:
    lines = ["---"]
    for key, value in fields:
        if isinstance(value, bool):
            lines.append(f"{key}: {'true' if value else 'false'}")
        elif isinstance(value, list):
            lines.append(f"{key}:")
            for item in value:
                if isinstance(item, dict):
                    inner = ", ".join(f"{k}: {q(v)}" for k, v in item.items())
                    lines.append(f"  - {{{inner}}}")
                else:
                    lines.append(f"  - {q(item)}")
        else:
            lines.append(f"{key}: {q(str(value))}")
    lines.append("---")
    return "\n".join(lines) + "\n\n"


# --------------------------------------------------------------------------
# Translations
# --------------------------------------------------------------------------

ARGS_PROSE = "the arguments the user gave with this request (the text after the skill's name)"


def command_as_skill(path: pathlib.Path) -> tuple[str, str]:
    """Turn a slash command into a skill, for tools whose commands are deprecated
    (Codex) or not loaded from plugins (Antigravity)."""
    meta, body = parse_md(path)
    name = path.stem
    body = body.replace("`$ARGUMENTS`", ARGS_PROSE).replace("$ARGUMENTS", ARGS_PROSE)
    hint = meta.get("argument-hint", "")
    usage = (f"Invoke this skill by name, followed by its arguments: `{name} {hint}`.\n"
             "Everything the user wrote after the skill's name is the argument string.\n\n")
    # Insert the usage note after the first heading line, if there is one.
    first, _, rest = body.partition("\n")
    body = f"{first}\n\n{usage}{rest.lstrip()}" if first.startswith("#") else usage + body
    desc = meta["description"]
    return name, frontmatter([("name", name), ("description", desc)]) + body


def codex_agent(path: pathlib.Path) -> str:
    meta, body = parse_md(path)
    body = body.rstrip() + "\n"
    # TOML multi-line basic string: escape backslashes and any run of three quotes.
    esc = body.replace("\\", "\\\\").replace('"""', '""\\"')
    lines = [
        "# Generated from agents/{} by proofreader scripts/port.py; edit the source, not this file.".format(path.name),
        f"name = {q(meta['name'])}",
        f"description = {q(meta['description'])}",
    ]
    if meta.get("effort"):
        lines.append(f"model_reasoning_effort = {q(meta['effort'])}")
    lines.append(f'developer_instructions = """\n{esc}"""')
    return "\n".join(lines) + "\n"


OPENCODE_TOOLS = {
    "Read": ["read"], "Grep": ["grep"], "Glob": ["glob"],
    "Edit": ["edit", "patch"], "Write": ["write"], "Bash": ["shell"],
    "WebFetch": ["webfetch"], "WebSearch": ["websearch"],
}


def opencode_agent(path: pathlib.Path) -> str:
    meta, body = parse_md(path)
    fields: list[tuple[str, object]] = [("description", meta["description"]), ("mode", "subagent")]
    tools = meta.get("tools")
    if tools:
        # Deny everything, then allow the agent's tools; the last matching rule wins.
        rules = [{"action": "*", "resource": "*", "effect": "deny"}]
        for t in tools:
            for action in OPENCODE_TOOLS[t]:
                rules.append({"action": action, "resource": "*", "effect": "allow"})
        # Re-assert OpenCode's default guard on secret files, which the broad
        # read allow above would otherwise override (last match wins).
        rules += [{"action": "read", "resource": "*.env", "effect": "ask"},
                  {"action": "read", "resource": "*.env.*", "effect": "ask"},
                  {"action": "read", "resource": "*.env.example", "effect": "allow"}]
        fields.append(("permissions", rules))
    return frontmatter(fields) + body


ANTIGRAVITY_TOOLS = {
    # Antigravity retired its grep/find tools; searching goes through run_command.
    "Read": ["read_file"], "Grep": ["read_file", "run_command"], "Glob": ["read_file", "run_command"],
    "Edit": ["edit_file"], "Write": ["write_file"], "Bash": ["run_command", "manage_task"],
    "WebFetch": ["read_url_content"], "WebSearch": ["search_web"],
}
ANTIGRAVITY_ALL = ["read_file", "edit_file", "write_file", "run_command", "manage_task",
                   "search_web", "read_url_content"]


def antigravity_agent(path: pathlib.Path) -> str:
    meta, body = parse_md(path)
    if meta.get("tools"):
        tools: list[str] = []
        for t in meta["tools"]:
            for name in ANTIGRAVITY_TOOLS[t]:
                if name not in tools:
                    tools.append(name)
    else:
        tools = list(ANTIGRAVITY_ALL)  # Claude Code: no tools line means every tool.
    fields = [("name", meta["name"]), ("description", meta["description"]), ("tools", tools),
              ("subagent", True), ("mainAgent", False), ("model", "inherit")]
    return frontmatter(fields) + body


ANTIGRAVITY_SKILL_BYTES = 24000   # Antigravity loads only this much of a SKILL.md body.
KEEP_INLINE = ("Role", "Inputs", "Mode", "Output", "Task")


def split_large_skill(skill_dir: pathlib.Path, limit: int) -> list[str]:
    """Move whole `## ` sections of an oversized SKILL.md into references/, largest
    first, until the body fits. Each moved section leaves a pointer telling the
    agent to read it before starting, so the instructions stay complete."""
    path = skill_dir / "SKILL.md"
    text = path.read_text(encoding="utf-8")
    head, sep, body = text.partition("\n---\n")  # frontmatter | body
    if len(body.encode()) <= limit:
        return []
    # Split at `## ` headings, ignoring any inside fenced code blocks (output templates have them).
    chunks: list[list[str]] = [[]]
    in_fence = False
    for line in body.split("\n"):
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
        if line.startswith("## ") and not in_fence:
            chunks.append([])
        chunks[-1].append(line)
    preamble, sections = "\n".join(chunks[0]), ["\n".join(c) for c in chunks[1:]]
    moved: list[str] = []
    while len("\n".join([preamble] + sections).encode()) > limit:
        candidates = [(len(s.encode()), i) for i, s in enumerate(sections)
                      if not s.startswith("## Moved:")
                      and not any(s[3:].startswith(k) for k in KEEP_INLINE)]
        if not candidates:
            raise SystemExit(f"{path}: cannot fit under {limit} bytes")
        _, i = max(candidates)
        title = sections[i].splitlines()[0][3:].strip()
        slug = "".join(c if c.isalnum() else "-" for c in title.lower()).strip("-")
        while "--" in slug:
            slug = slug.replace("--", "-")
        (skill_dir / "references").mkdir(exist_ok=True)
        (skill_dir / "references" / f"{slug}.md").write_text(sections[i].rstrip() + "\n", encoding="utf-8")
        sections[i] = (f"## Moved: {title}\n\nThis section is in `references/{slug}.md` next to this "
                       "file. Read it before you start: it is part of these instructions.\n")
        moved.append(slug)
    path.write_text(head + sep + "\n".join([preamble] + sections), encoding="utf-8")
    return moved


# --------------------------------------------------------------------------
# Build: write the translated tree into a directory
# --------------------------------------------------------------------------

def build(target: str, out: pathlib.Path) -> dict[str, list[str]]:
    """Write the target's files under `out`. Returns {kind: [relative paths]}."""
    skills, agents, commands = sources()
    made: dict[str, list[str]] = {"skills": [], "agents": [], "commands": []}

    def write(rel: str, text: str) -> None:
        dest = out / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(text, encoding="utf-8")

    for skill in skills:
        shutil.copytree(skill, out / "skills" / skill.name,
                        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        made["skills"].append(f"skills/{skill.name}")

    if target in ("codex", "antigravity"):
        for cmd in commands:
            name, text = command_as_skill(cmd)
            write(f"skills/{name}/SKILL.md", text)
            made["skills"].append(f"skills/{name}")
    else:
        for cmd in commands:
            meta, body = parse_md(cmd)
            write(f"commands/{cmd.name}", frontmatter([("description", meta["description"])]) + body)
            made["commands"].append(f"commands/{cmd.name}")

    for agent in agents:
        if target == "codex":
            rel, text = f"agents/{agent.stem}.toml", codex_agent(agent)
        elif target == "opencode":
            rel, text = f"agents/{agent.name}", opencode_agent(agent)
        else:
            rel, text = f"agents/{agent.name}", antigravity_agent(agent)
        write(rel, text)
        made["agents"].append(rel)

    if target == "antigravity":
        for rel in made["skills"]:
            split_large_skill(out / rel, ANTIGRAVITY_SKILL_BYTES)
        pm = plugin_meta()
        manifest = {
            "$schema": "https://antigravity.google/schemas/v1/plugin.json",
            "name": pm["name"],
            "displayName": "Proofreader",
            "version": pm["version"],
            "description": "Pre-submission self-review of formal proofs: audits, counterexample hunts, "
                           "optional Lean/Rocq formalization, and independent defender/arbiter adjudication.",
            "author": {"name": pm["author"]["name"]},
            "homepage": pm["homepage"],
            "repository": pm["homepage"],
            "license": "MIT",
            "keywords": pm["keywords"],
            "suggestedPrompts": [
                "/proofread paper.pdf mode=adversarial",
                "Audit the proof of Theorem 3 in my draft",
                "/proofread paper.tex formalize=lean library=~/lean/my-rt-library",
            ],
        }
        write("plugin.json", json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
    return made


# --------------------------------------------------------------------------
# Install / uninstall
# --------------------------------------------------------------------------

def destinations(target: str, project: pathlib.Path | None) -> dict[str, pathlib.Path]:
    """Where each kind of file goes, for user scope (project=None) or a project."""
    home = pathlib.Path.home()
    if target == "codex":
        codex_home = pathlib.Path(os.environ.get("CODEX_HOME", home / ".codex"))
        if project:
            return {"skills": project / ".agents" / "skills", "agents": project / ".codex" / "agents"}
        return {"skills": home / ".agents" / "skills", "agents": codex_home / "agents"}
    if target == "opencode":
        base = project / ".opencode" if project else \
            pathlib.Path(os.environ.get("XDG_CONFIG_HOME", home / ".config")) / "opencode"
        return {k: base / k for k in ("skills", "agents", "commands")}
    if target == "antigravity":
        base = project / ".agents" / "plugins" if project else home / ".gemini" / "config" / "plugins"
        return {"plugin": base / plugin_meta()["name"]}
    raise ValueError(target)


def record_path(target: str, project: pathlib.Path | None) -> pathlib.Path:
    scope = "user" if project is None else hashlib.sha256(str(project.resolve()).encode()).hexdigest()[:12]
    return pathlib.Path.home() / ".proofreader" / "installs" / f"{target}-{scope}.json"


def remove(path: pathlib.Path) -> None:
    if path.is_dir() and not path.is_symlink():
        shutil.rmtree(path)
    elif path.exists() or path.is_symlink():
        path.unlink()


def install(target: str, project: pathlib.Path | None, force: bool) -> None:
    dest = destinations(target, project)
    rec = record_path(target, project)
    previous = set(json.loads(rec.read_text())["paths"]) if rec.exists() else set()

    with tempfile.TemporaryDirectory() as tmp:
        staged = pathlib.Path(tmp)
        made = build(target, staged)
        if target == "antigravity":
            pairs = [(staged, dest["plugin"])]
        else:
            pairs = [(staged / rel, dest[kind] / pathlib.Path(rel).name)
                     for kind, rels in made.items() for rel in rels]

        clashes = [str(d) for _, d in pairs if (d.exists() or d.is_symlink()) and str(d) not in previous]
        if clashes and not force:
            sys.exit("Refusing to overwrite files Proofreader did not install:\n  "
                     + "\n  ".join(clashes) + "\nRemove them, or re-run with --force.")

        # Remove what an earlier install put there but this version no longer ships.
        current = {str(d) for _, d in pairs}
        for stale in sorted(previous - current):
            remove(pathlib.Path(stale))

        for src, d in pairs:
            remove(d)
            d.parent.mkdir(parents=True, exist_ok=True)
            if src.is_dir():
                shutil.copytree(src, d)
            else:
                shutil.copy2(src, d)

    rec.parent.mkdir(parents=True, exist_ok=True)
    rec.write_text(json.dumps({"target": target, "project": str(project) if project else None,
                               "version": plugin_meta()["version"], "paths": sorted(current)}, indent=2))
    where = "project " + str(project) if project else "user scope"
    print(f"Installed Proofreader {plugin_meta()['version']} for {target} ({where}):")
    for d in sorted(current):
        print(f"  {d}")


def uninstall(target: str, project: pathlib.Path | None) -> None:
    rec = record_path(target, project)
    if not rec.exists():
        sys.exit(f"No Proofreader install for {target} recorded at {rec}.")
    for p in json.loads(rec.read_text())["paths"]:
        remove(pathlib.Path(p))
        print(f"removed {p}")
    rec.unlink()


def main() -> int:
    ap = argparse.ArgumentParser(description="Build and install Proofreader for other agent tools.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("install", "uninstall", "build"):
        p = sub.add_parser(name)
        p.add_argument("target", choices=TARGETS)
        if name != "build":
            p.add_argument("--project", type=pathlib.Path, default=None,
                           help="install into this project instead of user scope")
        if name == "install":
            p.add_argument("--force", action="store_true",
                           help="overwrite existing files Proofreader did not install")
        if name == "build":
            p.add_argument("--out", type=pathlib.Path, required=True)
    args = ap.parse_args()

    project = getattr(args, "project", None)
    project = project.expanduser().resolve() if project else None
    if args.cmd == "build":
        out = args.out.expanduser()
        if out.exists() and any(out.iterdir()):
            sys.exit(f"{out} is not empty.")
        made = build(args.target, out)
        print(f"Built {args.target} into {out}: " + ", ".join(f"{len(v)} {k}" for k, v in made.items() if v))
    elif args.cmd == "install":
        install(args.target, project, args.force)
    else:
        uninstall(args.target, project)
    return 0


if __name__ == "__main__":
    sys.exit(main())
