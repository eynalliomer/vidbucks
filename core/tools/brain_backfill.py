#!/usr/bin/env python
"""brain_backfill.py - turn the films and references Vidbucks already has into memory records, so the director brain
does not start empty. Nothing is approved here: every card is a draft until the user approves it (brain_memory approve).

Adapters:
  from_visuals(dir)        ShotFilm / MultiStyle films: visuals.json (+ timing.json, script.txt, gate.json); one beat per line
  from_newsfilm(dir)       NewsFilm films: shots.json; one beat per shot
  dna_from_fingerprint(p)  analyze_reference fingerprint.json (+ review/) -> reference edit DNA

  python tools/brain_backfill.py [--root core/videos]      # walks the videos folder, prints added and skipped
  python tools/brain_backfill.py --reference knowledge/references/<slug>/fingerprint.json
"""
import argparse, json, pathlib, sys

import brain_memory as BM
import brain_text as BT

ROOT = pathlib.Path(__file__).resolve().parent.parent


def _json(p):
    return json.loads(pathlib.Path(p).read_text(encoding="utf-8"))


def _gates(d):
    for name in ("gate.json", "gates.json"):
        p = d / name
        if p.exists():
            try: checks = _json(p).get("checks", [])
            except (ValueError, AttributeError): continue
            return {"fail": sum(c.get("severity") == "FAIL" for c in checks), "warn": sum(c.get("severity") == "WARN" for c in checks)}
    return None


def _channel(d):
    parent = d.parent.name
    return "vidbucks-demos" if parent in ("films", "videos") else parent


def from_visuals(d):
    d = pathlib.Path(d); V = _json(d / "visuals.json")
    T = _json(d / "timing.json") if (d / "timing.json").exists() else {"lines": []}
    texts = BT.script_lines(d / "script.txt") if (d / "script.txt").exists() else []
    tl = {l["id"]: l for l in T.get("lines", [])}
    act_of = {lid: a for a in V.get("acts", []) for lid in a.get("lines", [])}
    lines, beats, prev_act = [], [], None
    for i, L in enumerate(V.get("lines", [])):
        lid = L["line"]; a = act_of.get(lid, {}); dr = a.get("direction") or {}
        text = texts[lid - 1] if 0 < lid <= len(texts) else (tl.get(lid, {}).get("text") or "")
        m = BT.meaning(text) if text else "statement"
        lines.append({"id": lid, "text": text, "meaning": m})
        t0 = tl.get(lid, {}).get("start"); nxt = V["lines"][i + 1]["line"] if i + 1 < len(V["lines"]) else None
        t1 = tl.get(nxt, {}).get("start") if nxt else T.get("duration")
        dur = round((t1 - t0) if (t0 is not None and t1 is not None) else 3.0, 2)
        beats.append({"lines": [lid], "meaning": m, "style": a.get("style") or "unknown", "duration_s": max(0.2, dur),
                      "device": {"layout": L.get("shot") or "photo", "entrance": dr.get("enter"), "camera": dr.get("camera"),
                                 "transition_in": "start" if i == 0 else ("act-change" if a.get("id") != prev_act else "cut"),
                                 "frame": dr.get("frame"), "caption": dr.get("caption")},
                      "why": a.get("why") if a.get("id") != prev_act else None})
        prev_act = a.get("id")
    if beats and T.get("lines"):                      # the first beat starts at 0 (the lead belongs to it)
        beats[0]["duration_s"] = round(beats[0]["duration_s"] + (tl.get(V["lines"][0]["line"], {}).get("start") or 0), 2)
    return {"film": d.name, "channel": _channel(d), "input": {"topic": texts[0] if texts else d.name, "reference": None, "mode": "original"},
            "lines": lines, "plan": {"film": d.name, "mode": "original", "beats": beats}, "kits": ["ShotFilm"],
            "gates": _gates(d), "source": str(d.relative_to(d.parents[2]) if len(d.parents) > 2 else d), "status": "draft"}


def from_newsfilm(d):
    d = pathlib.Path(d); S = _json(d / "shots.json"); beats = []
    for i, s in enumerate(S.get("shots", [])):
        text = s.get("text") or " ".join(s.get("lines") or [])
        beats.append({"lines": [i + 1], "meaning": BT.meaning(text) if text else "statement", "style": "news-package",
                      "duration_s": round(max(0.2, float(s.get("t1", 0)) - float(s.get("t0", 0))), 2),
                      "device": {"layout": s.get("kind") or "photo", "transition_in": s.get("trans") or "cut", "entrance": None, "camera": None}})
    texts = BT.script_lines(d / "script.txt") if (d / "script.txt").exists() else []
    return {"film": d.name, "channel": _channel(d), "input": {"topic": S.get("topic") or d.name, "reference": None, "mode": "original"},
            "lines": [{"id": i + 1, "text": t, "meaning": BT.meaning(t)} for i, t in enumerate(texts)],
            "plan": {"film": d.name, "mode": "original", "beats": beats}, "kits": ["NewsFilm"], "gates": _gates(d), "status": "draft"}


def dna_from_fingerprint(p, slug=None):
    p = pathlib.Path(p); fp = _json(p)
    mix = (fp.get("transitions") or {}).get("mix") or {}
    n = sum(mix.values()) or 1
    dna = {"slug": slug or p.parent.name, "duration_s": fp.get("duration_s"),
           "pace": {"cuts_per_min": fp.get("cuts_per_min"), "shot_len_s": {"p10": fp.get("shot_len_p10_s"), "median": fp.get("shot_len_median_s"), "p90": fp.get("shot_len_p90_s")},
                    "take_len_median_s": fp.get("take_len_median_s")},
           "transitions": {k: round(v / n, 4) for k, v in mix.items()},
           "look": {"brightness_mean": fp.get("brightness_mean"), "dark_frame_ratio": fp.get("dark_frame_ratio"), "palette": fp.get("palette")},
           "motion": {"mean": fp.get("motion_mean"), "p90": fp.get("motion_p90")}, "beat": fp.get("beat"),
           "review": (fp.get("review") or {}).get("mix") if isinstance(fp.get("review"), dict) else None}
    return dna


def backfill(videos=ROOT / "videos"):
    videos = pathlib.Path(videos); added, skipped = [], []
    for d in sorted(p for p in videos.rglob("*") if p.is_dir() and "node_modules" not in p.parts):
        try:
            if (d / "visuals.json").exists(): card = from_visuals(d)
            elif (d / "shots.json").exists(): card = from_newsfilm(d)
            else:
                if (d / "script.txt").exists() or (d / "STATUS.md").exists(): skipped.append((d.name, "no visuals.json or shots.json (edit not recorded in a readable plan)"))
                continue
            try:                                       # keep the user's decisions on a re-run
                old = BM.load_film(card["film"])
                for k in ("status", "approved_by", "approved_on", "revisions", "channel"): card[k] = old.get(k, card.get(k))
            except (OSError, ValueError):
                pass
            BM.save_film(card); added.append(card["film"])
        except (OSError, ValueError, KeyError) as e:
            skipped.append((d.name, f"unreadable: {e}"))
    return {"added": added, "skipped": skipped}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=str(ROOT / "videos")); ap.add_argument("--reference")
    a = ap.parse_args()
    if a.reference:
        dna = dna_from_fingerprint(a.reference); BM.save_reference(dna); print("reference", dna["slug"]); return
    r = backfill(a.root)
    print(f"added {len(r['added'])}: {', '.join(r['added'])}")
    for n, why in r["skipped"]: print(f"skipped {n}: {why}")


if __name__ == "__main__":
    BM.cli(main)
