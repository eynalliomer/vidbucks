#!/usr/bin/env python
"""brain_fix.py - the one-round fix: what a measured round (brain_report.py) says to change, what each change costs,
and whether the second render is kept.

Cost classes:
  free        a pass over the finished file, no re-render (loudness, blur a burned-in word)
  one-render  change the edit / props and render once more (hold, framing, card text, rhythm)
  paid        needs new generated media (regenerate an AI clip) - only when the free and one-render fixes are not enough
One round only: fix -> render once -> report -> keep the better (better()). Never loop on the same film.

  python tools/brain_fix.py <film>                    # the fix list for the film's last round
  python tools/brain_fix.py <film> --compare 1 2      # keep round 2 only if it is not worse; marks the other kept=false
"""
import sys

import brain_memory as BM

# gate / slide / sync check id -> (action, cost)
FIX = {
    "audio":       ("normalise loudness on the mix (ffmpeg loudnorm, target in the gate message)", "free"),
    "text":        ("blur the burned-in word (ffmpeg delogo on its box)", "free"),
    "streams":     ("rebuild the concat so picture and sound end together", "one-render"),
    "settle":      ("hold the landed frame longer before the next move", "one-render"),
    "hook":        ("open on an action: move the strongest moving shot to the first 2 s", "one-render"),
    "life":        ("give still shots their own motion (an element enters, builds, changes state)", "one-render"),
    "repeats":     ("change size, angle or lens at the cut between same-framed shots", "one-render"),
    "rhythm":      ("vary the repeating edit move: change the layout/entrance of every other repeat", "one-render"),
    "delivery":    ("upscale the source to 720p+ before the render", "one-render"),
    "defects":     ("cut around the flash / clip / dropout", "one-render"),
    "facts":       ("make the on-screen number match the source", "one-render"),
    "taste":       ("apply the taste rule the gate names", "one-render"),
    "reference":   ("bring the named element closer to the reference", "one-render"),
    "transitions": ("cut most changes hard; keep the special transition for act changes", "one-render"),
    "kenburns":    ("replace pan/zoom-only shots with shots that move on their own", "one-render"),
    "tiers":       ("one text size leads: drop or delay the second line", "one-render"),
    "total":       ("re-time the cues to the narration (timing.json)", "one-render"),
    "render":      ("re-render: the picture does not cover the narration", "one-render"),
    "script":      ("regenerate the clip whose line is not spoken as written", "paid"),
    "brief":       ("regenerate the clip that carries the missing line", "paid"),
}
READBACK = {
    ("number", "mismatch"): ("put the spoken number on the card", "one-render"),
    ("number", "weak"):     ("show the number the voice says (a stat / counter card), or accept voice-only knowingly", "one-render"),
    ("turn", "weak"):       ("make the turn visible: a hard cut to a new layout or a title beat", "one-render"),
    ("graphic", "mismatch"): ("the beat promises a map/chart: render the graphic instead of the photo", "one-render"),
}
ORDER = {"free": 0, "one-render": 1, "paid": 2}


def plan_fixes(rnd):
    out = []
    for c in (rnd.get("gates") or {}).get("checks") or []:
        a, cost = FIX.get(c, (f"see the gate report for '{c}'", "one-render"))
        out.append({"finding": f"gate {c}", "action": a, "cost": cost, "target": None})
    for c in (rnd.get("slide") or {}).get("findings") or []:
        a, cost = FIX.get(c, (f"see slide_check '{c}'", "one-render"))
        out.append({"finding": f"slide {c}", "action": a, "cost": cost, "target": None})
    for r in (rnd.get("sync") or {}).get("rows") or []:
        if r.get("sev") in ("FAIL", "WARN"):
            a, cost = FIX.get(r.get("check"), ("fix the sync finding", "one-render"))
            out.append({"finding": f"sync {r.get('check')}: {r.get('msg', '')}"[:160], "action": a, "cost": cost, "target": None})
    for b in (rnd.get("readback") or {}).get("beats") or []:
        if b.get("status") == "ok": continue
        key = ("graphic" if b.get("status") == "mismatch" and b.get("meaning") not in ("number",) else b.get("meaning"), b.get("status"))
        a, cost = READBACK.get(key, ("make the beat show what it says", "one-render"))
        out.append({"finding": f"readback beat {b.get('beat')}: {'; '.join(b.get('why') or [])}", "action": a, "cost": cost,
                    "target": {"beat": b.get("beat"), "start": b.get("start"), "end": b.get("end")}})
    # one finding id once; cheapest first
    seen, uniq = set(), []
    for f in out:
        k = (f["finding"], f["action"])
        if k not in seen: seen.add(k); uniq.append(f)
    return sorted(uniq, key=lambda f: ORDER[f["cost"]])


def _n(r, key):
    return int(((r.get("gates") or {}).get(key)) or 0)


def _mism(r):
    return int(((r.get("readback") or {}).get("summary") or {}).get("mismatch") or 0)


def _plan(r):
    return (r.get("plan_score") or {}).get("total")


def better(r1, r2):
    """is round 2 at least as good as round 1 on every measure both rounds have? (keep round 2 only then)"""
    if _n(r2, "fail") > _n(r1, "fail") or _n(r2, "warn") > _n(r1, "warn"): return False
    if _mism(r2) > _mism(r1): return False
    p1, p2 = _plan(r1), _plan(r2)
    if p1 is not None and p2 is not None and p2 < p1 - 1e-9: return False
    return True


def keep(film, a, b):
    """compare rounds a and b of a film card; the loser gets kept=false. Returns the kept round number."""
    import brain_memory as BM
    c = BM.load_film(film); rs = {r["round"]: r for r in c.get("rounds") or []}
    win = b if better(rs[a], rs[b]) else a
    for n in (a, b): rs[n]["kept"] = (n == win)
    BM.save_film(c); return win


def main():
    a = sys.argv[1:]
    if not a: print(__doc__); sys.exit(2)
    import brain_memory as BM
    if "--compare" in a:
        i = a.index("--compare"); r1, r2 = int(a[i + 1]), int(a[i + 2])
        w = keep(a[0], r1, r2)
        print(f"keep round {w}" + ("" if w == r2 else f" (round {r2} is worse on gates, readback or plan score)")); return
    rs = BM.load_film(a[0]).get("rounds") or []
    if not rs: print("no rounds yet: run brain_report.py after the render"); sys.exit(1)
    fx = plan_fixes(rs[-1])
    for f in fx: print(f"[{f['cost']:10}] {f['finding']}\n               -> {f['action']}")
    print(f"{len(fx)} fix(es) for round {rs[-1]['round']}" + ("" if fx else ": nothing to fix, keep it"))


if __name__ == "__main__":
    BM.cli(main)
