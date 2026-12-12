#!/usr/bin/env python3
"""Instruction integrity: every file a manual points the agent to must exist.

The agent follows CLAUDE.md, AGENTS.md, the skills, the slash commands and the docs literally. A renamed tool or a
deleted doc left behind in those files sends it to a path that is not there, and nothing else notices. This check
collects every repo path they mention (tools/x.py, core/tools/x.py, docs/x.md, scripts/x.mjs, knowledge/..., src/...)
and fails on the ones that do not resolve.

    python scripts/doc_check.py          # exit 1 on a missing path (smoke test + CI)
"""
import pathlib, re, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
MANUALS = ["CLAUDE.md", "AGENTS.md", "README.md", "skills/*/SKILL.md", "skills/*/references/*.md", "commands/*.md",
           "agents/*.md", "docs/*.md", "docs/shots/*.md", "docs/shots/*/*.md", "flow-bridge/*.md"]
# a path-looking token in backticks or plain text: a known top folder, then segments, then a file extension
PATH = re.compile(r"(?<![\w./-])((?:core/)?(?:tools|docs|scripts|knowledge|src|templates|skills|references|commands|agents|bin|hooks|flow-bridge|styles)/[\w./-]+\.(?:json|jsonl|yaml|yml|tsx|ts|mjs|js|py|md|swift|ps1|sh))(?![\w])")
# a bare tool name such as quality_gate.py or doctor.mjs: it must be a file somewhere in the repo
BARE = re.compile(r"(?<![\w./-])([a-z][\w-]*\.(?:py|mjs|swift|ps1))(?![\w.])")
EXTERNAL = {"setup.py", "manage.py", "main.py", "app.py", "index.mjs", "server.mjs", "cli.py", "train.py", "render.py", "grade.py", "timeline_view.py", "transcribe.py"}
SKIP = re.compile(r"[<>*{}$]|/x\.|/X\.|\.\.\.|example|your-|my-")


def bases(manual):
    """where a relative path in this manual may live"""
    out = [ROOT, ROOT / "core", manual.parent]
    if manual.parent.parent.name == "skills" or manual.parent.name == "references":
        out.append(manual.parent.parent if manual.parent.name == "references" else manual.parent)
    return out


def local_only(p):
    """paths under git-ignored folders (reference analyses, renders) exist only on the user's machine"""
    r = subprocess.run(["git", "check-ignore", "-q", str(ROOT / p)], cwd=ROOT, capture_output=True)
    return r.returncode == 0


def main():
    names = {q.name for q in ROOT.rglob("*") if q.is_file() and "node_modules" not in q.parts and ".git" not in q.parts}
    missing, seen = [], 0
    for pat in MANUALS:
        for m in sorted(ROOT.glob(pat)):
            text = m.read_text(encoding="utf-8")
            for no, line in enumerate(text.splitlines(), 1):
                for p in PATH.findall(line):
                    p = p.rstrip(".")
                    if SKIP.search(p):
                        continue
                    seen += 1
                    if not any((b / p).exists() for b in bases(m)) and not local_only(p):
                        missing.append(f"{m.relative_to(ROOT)}:{no}: {p}")
                for t in BARE.findall(line):
                    if t in EXTERNAL or SKIP.search(t):
                        continue
                    seen += 1
                    if t not in names:
                        missing.append(f"{m.relative_to(ROOT)}:{no}: {t} (no such file in the repo)")
    for x in missing:
        print("MISSING", x)
    print(f"doc check: {seen} path references, {len(missing)} missing")
    sys.exit(1 if missing else 0)


if __name__ == "__main__":
    main()
