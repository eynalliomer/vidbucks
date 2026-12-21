#!/usr/bin/env python
"""brain_inventory.py - what Vidbucks can do, read from the code itself, so the director brain plans only what can be
built and records what it is missing. Never edited by hand: run it (the smoke test does) and it follows the code.

Items (knowledge/memory/inventory.json): compositions (src/templates/index.tsx), kits (src/kits/*), tools (core/tools,
first docstring line), shot cards (docs/shots), style specs (core/styles/specs), each with the films that used it
(evidence from the film cards). Vocabulary per device slot (layout, transition_in, entrance, camera): what the kits draw,
plus every value an approved or drafted film already used.
gaps.jsonl: a plan needed something the inventory does not have (film, meaning, wanted, note) - the code side's to-do list.

  python tools/brain_inventory.py                 # rebuild inventory.json, print a summary
  python tools/brain_inventory.py has layout map  # yes/no
  python tools/brain_inventory.py gaps
"""
import ast, datetime, json, pathlib, re, sys

import brain_memory as BM

CORE = pathlib.Path(__file__).resolve().parent.parent
REPO = CORE.parent
GUIDE_LAYOUTS = ["photo", "detail", "split", "compare", "number", "quote", "document", "map", "timeline", "list", "ratio",
                 "title", "stamp", "collage"]
BASE_TRANSITIONS = ["start", "cut", "act-change", "fade", "dissolve", "wipe", "iris", "knife", "push", "zoom", "dip", "flash", "whip"]


def _tool_line(p):
    try:
        if p.suffix == ".py":
            doc = ast.get_docstring(ast.parse(p.read_text(encoding="utf-8"))) or ""
        else:
            m = re.match(r"(?:#![^\n]*\n)?((?://[^\n]*\n)+)", p.read_text(encoding="utf-8"))
            doc = re.sub(r"^//\s?", "", m.group(1), flags=re.M) if m else ""
    except (OSError, SyntaxError, ValueError):
        return ""
    return doc.strip().splitlines()[0][:200] if doc.strip() else ""


def build():
    items = []
    idx = CORE / "src" / "templates" / "index.tsx"
    for cid in re.findall(r'<Composition id="([^"]+)"', idx.read_text(encoding="utf-8")):
        items.append({"kind": "composition", "id": cid, "does": "", "evidence": []})
    for d in sorted((CORE / "src" / "kits").iterdir()):
        if d.is_dir(): items.append({"kind": "kit", "id": d.name, "does": "", "evidence": []})
    for p in sorted((CORE / "tools").iterdir()):
        if p.suffix in (".py", ".mjs") and not p.name.startswith("_"):
            items.append({"kind": "tool", "id": p.name, "does": _tool_line(p), "evidence": []})
    for p in sorted((REPO / "docs" / "shots").glob("*/*.md")):
        fm = dict(re.findall(r"^(\w+): (.*)$", p.read_text(encoding="utf-8").split("---")[1], re.M)) if p.read_text(encoding="utf-8").startswith("---") else {}
        items.append({"kind": "shot_card", "id": f"{p.parent.name}/{p.stem}", "does": fm.get("one_line", ""), "use": fm.get("use", ""), "energy": fm.get("energy", ""), "evidence": []})
    for p in sorted((CORE / "styles" / "specs").glob("*.json")):
        if p.stem.startswith("_"): continue
        s = json.loads(p.read_text(encoding="utf-8"))
        items.append({"kind": "style", "id": s["id"], "does": s.get("signature", ""), "family": s.get("family"), "three": s.get("three", False), "evidence": []})
    tsx = (CORE / "src" / "kits" / "transitions.tsx").read_text(encoding="utf-8")
    m = re.search(r"export type TKind = ([^;]+);", tsx)
    vocab = {"layout": set(GUIDE_LAYOUTS), "transition_in": set(BASE_TRANSITIONS) | set(re.findall(r'"([a-z-]+)"', m.group(1) if m else "")),
             "entrance": set(), "camera": set(), "style": {it["id"] for it in items if it["kind"] == "style"}}
    by_id = {(it["kind"], it["id"]): it for it in items}
    for c in BM.films():
        for k in c.get("kits") or []:
            it = by_id.get(("kit", k[0].lower() + k[1:])) or by_id.get(("composition", f"Tpl-{k}"))
            if it is not None: it["evidence"].append({"film": c["film"], "status": c.get("status")})
        for b in (c.get("plan") or {}).get("beats", []):
            for slot in ("layout", "transition_in", "entrance", "camera"):
                v = (b.get("device") or {}).get(slot)
                if v: vocab[slot].add(v)
            st = by_id.get(("style", b.get("style")))
            if st is not None and not any(e["film"] == c["film"] for e in st["evidence"]): st["evidence"].append({"film": c["film"], "status": c.get("status")})
    inv = {"built": datetime.date.today().isoformat(), "items": items, "vocab": {k: sorted(v) for k, v in vocab.items()}}
    (BM.root() / "inventory.json").write_text(json.dumps(inv, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return inv


def load():
    p = BM.root() / "inventory.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else build()


def has(inv, slot, value):
    return value in set(inv.get("vocab", {}).get(slot, []))


def gap(film, meaning, wanted, note=""):
    ev = {"date": datetime.date.today().isoformat(), "film": film, "meaning": meaning, "wanted": wanted, "note": note}
    BM.guard("gap")
    with open(BM.root() / "gaps.jsonl", "a", encoding="utf-8") as f: f.write(json.dumps(ev, ensure_ascii=False) + "\n")
    return ev


def gaps():
    p = BM.root() / "gaps.jsonl"
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()] if p.exists() else []


def main():
    if len(sys.argv) >= 4 and sys.argv[1] == "has":
        print("yes" if has(load(), sys.argv[2], sys.argv[3]) else "no"); return
    if len(sys.argv) >= 2 and sys.argv[1] == "gaps":
        for g in gaps(): print(f"{g['date']} {g['film']}: {g['meaning']} -> {g['wanted']} ({g['note']})"); return
    inv = build()
    n = {}
    for it in inv["items"]: n[it["kind"]] = n.get(it["kind"], 0) + 1
    print("inventory:", ", ".join(f"{v} {k}s" for k, v in n.items()), "| vocab:", ", ".join(f"{k} {len(v)}" for k, v in inv["vocab"].items()))


if __name__ == "__main__":
    BM.cli(main)
