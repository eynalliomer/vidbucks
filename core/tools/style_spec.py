#!/usr/bin/env python
"""style_spec.py - Vidbucks' own style specs: one structured file per style in core/styles/specs/<id>.json.

A spec is direction the agent builds from: palette roles (bg, ink, accent, accent2, highlight), display/text fonts
(Google Fonts), texture, camera, the one signature device that makes the style itself, the family's motion grammar
(persona, shot lengths, transitions), sound palette, rules, what to avoid, the quality-gate profile, and whether a
three.js scene suits it (`three`). Family grammar lives in core/styles/specs/_families.json.

  python tools/style_spec.py show <id>        # the brief, readable
  python tools/style_spec.py list [--family evidence] [--three]
  python tools/style_spec.py validate         # every spec complete and consistent with registry.json (smoke + CI)
"""
import json, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SPECS = ROOT / "styles" / "specs"
HEX = re.compile(r"^#[0-9a-fA-F]{6}$")


def load(sid):
    return json.loads((SPECS / f"{sid}.json").read_text(encoding="utf-8"))


def ids():
    return sorted(p.stem for p in SPECS.glob("*.json") if not p.stem.startswith("_"))


def brief(s):
    p = s["look"]["palette"]
    return "\n".join([
        f"# {s['name']} ({s['id']}) - {s['family']} / {s['category']}",
        f"Signature: {s['signature']}",
        f"Palette: bg {p['bg']} · ink {p['ink']} · accent {p['accent']} · accent2 {p['accent2']} · highlight {p['highlight']}  ({'dark' if s['look']['dark'] else 'light'})",
        f"Texture: {s['look']['texture']}",
        f"Type: display {s['type']['display']}, text {s['type']['text']} - {s['type']['rule']}",
        f"Camera: {s['motion']['camera']}; persona {s['motion']['persona']}; shots {s['motion']['shot_len_s'][0]}-{s['motion']['shot_len_s'][1]} s; transitions: {', '.join(s['motion']['transitions'])}",
        f"Sound: {s['sound']}",
        "Rules: " + " | ".join(s["rules"]),
        "Avoid: " + " | ".join(s["avoid"]),
        f"Gate: quality_gate.py --profile {s['qa']['profile']}" + ("; a three.js scene suits this style (ThreeStage kit)" if s.get("three") else "")])


def validate():
    errs = []
    fam = json.loads((SPECS / "_families.json").read_text(encoding="utf-8"))
    reg = {r["id"]: r for r in json.loads((ROOT / "styles" / "registry.json").read_text(encoding="utf-8"))}
    for sid in ids():
        try: s = load(sid)
        except Exception as e: errs.append(f"{sid}: unreadable ({e})"); continue
        for k in ("id", "name", "family", "look", "type", "motion", "signature", "sound", "rules", "avoid", "qa"):
            if not s.get(k): errs.append(f"{sid}: missing {k}")
        if s.get("id") != sid: errs.append(f"{sid}: id field is {s.get('id')}")
        for role in ("bg", "ink", "accent", "accent2", "highlight"):
            if not HEX.match(str(s.get("look", {}).get("palette", {}).get(role, ""))): errs.append(f"{sid}: palette.{role} is not #rrggbb")
        if s.get("family") not in fam: errs.append(f"{sid}: unknown family {s.get('family')}")
        if sid in reg and reg[sid].get("style_doc") != f"core/styles/specs/{sid}.json": errs.append(f"{sid}: registry style_doc does not point here")
    for rid, r in reg.items():
        if r.get("style_doc") and not (ROOT.parent / r["style_doc"]).exists(): errs.append(f"registry {rid}: style_doc {r['style_doc']} missing")
    for e in errs: print("ERROR", e)
    print(f"style specs: {len(ids())} checked, {len(errs)} error(s)")
    return not errs


def main():
    if len(sys.argv) < 2: sys.exit(__doc__)
    cmd = sys.argv[1]
    if cmd == "show": print(brief(load(sys.argv[2])))
    elif cmd == "list":
        fam = sys.argv[sys.argv.index("--family") + 1] if "--family" in sys.argv else None
        for sid in ids():
            s = load(sid)
            if (fam and s["family"] != fam) or ("--three" in sys.argv and not s.get("three")): continue
            print(f"{sid:26s} {s['family']:12s} {s['signature'][:80]}")
    elif cmd == "validate": sys.exit(0 if validate() else 1)
    else: sys.exit(__doc__)


if __name__ == "__main__":
    main()
