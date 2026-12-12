#!/usr/bin/env python3
"""Text files must be read and written as UTF-8 on every OS.

On Windows, Python's default text encoding is the console code page (cp1254 on Turkish systems), so a plain
open(path) / Path.read_text() crashes or garbles on Turkish or any non-ASCII text (issue #5). This lint finds
text-mode open() / read_text() / write_text() calls without an encoding= argument.

    python scripts/utf8_lint.py            # list offenders, exit 1 if any (CI)
    python scripts/utf8_lint.py --fix      # add encoding="utf-8" in place
"""
import ast, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DIRS = ["core/tools", "flow-bridge", "scripts", "core/templates", "core/videos"]


def _mode(call):
    """the mode string of an open() call, or None when it is not a literal"""
    if len(call.args) >= 2:
        a = call.args[1]
    else:
        a = next((k.value for k in call.keywords if k.arg == "mode"), None)
        if a is None:
            return "r"
    return a.value if isinstance(a, ast.Constant) and isinstance(a.value, str) else None


def offenders(src):
    out = []
    for n in ast.walk(ast.parse(src)):
        if not isinstance(n, ast.Call) or any(k.arg == "encoding" for k in n.keywords) or any(k.arg is None for k in n.keywords):
            continue
        f = n.func
        if isinstance(f, ast.Name) and f.id == "open":
            m = _mode(n)
            if m is None or "b" in m or len(n.args) > 3:   # binary, or a non-literal mode we cannot judge, or encoding given positionally
                continue
            out.append(n)
        elif isinstance(f, ast.Attribute) and f.attr in ("read_text", "write_text"):
            if f.attr == "read_text" and n.args:           # read_text(encoding) given positionally
                continue
            if f.attr == "write_text" and len(n.args) > 1:
                continue
            out.append(n)
    return out


def fix(src, calls):
    lines = src.splitlines(keepends=True)
    for n in sorted(calls, key=lambda c: (c.end_lineno, c.end_col_offset), reverse=True):
        line = lines[n.end_lineno - 1]
        b = line.encode("utf-8")                        # ast offsets are UTF-8 byte offsets
        close = n.end_col_offset - 1                     # the closing parenthesis
        before = b[:close].rstrip()
        sep = b"" if before.endswith(b"(") else b", "
        if before.endswith(b","):
            sep = b" "
        lines[n.end_lineno - 1] = (b[:close].rstrip() + sep + b'encoding="utf-8")' + b[close + 1:]).decode("utf-8")
    return "".join(lines)


def main():
    do_fix = "--fix" in sys.argv
    bad = 0
    for d in DIRS:
        for p in sorted((ROOT / d).rglob("*.py")):
            if "node_modules" in p.parts:
                continue
            src = p.read_text(encoding="utf-8")
            try:
                calls = offenders(src)
            except SyntaxError as e:
                print(f"{p.relative_to(ROOT)}:{e.lineno}: does not parse on Python {sys.version_info.major}.{sys.version_info.minor}: {e.msg}")
                bad += 1
                continue
            if not calls:
                continue
            if do_fix:
                new = fix(src, calls)
                ast.parse(new)                                # never write a file that no longer parses
                p.write_text(new, encoding="utf-8")
                print(f"fixed {len(calls):3d}  {p.relative_to(ROOT)}")
            else:
                for c in calls:
                    print(f"{p.relative_to(ROOT)}:{c.lineno}: text-mode file access without encoding=\"utf-8\"")
            bad += len(calls)
    if not do_fix and bad:
        print(f"\n{bad} call(s) without encoding. Run: python scripts/utf8_lint.py --fix")
        sys.exit(1)
    if not bad:
        print("utf8 lint: ok")


if __name__ == "__main__":
    main()
