# make_cues.py - one sound per meaningful visual change of the NewsFilm (shots.json -> cues.json for sfx_synth.py).
# The sound follows the picture: the transition kind picks the join sound, each infographic announces its own hits.
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
cfg = json.load(open(os.path.join(HERE, "shots.json"), encoding="utf-8"))
JOIN = {"luma": ("swell", 0.22), "push": ("whoosh", 0.32), "whip": ("whip", 0.42), "zoom": ("zoomin", 0.32), "diagonal": ("swipe", 0.3),
        "wave": ("whoosh", 0.28), "stack": ("slide", 0.32), "iris": ("swipe", 0.28), "flash": ("shutter", 0.32), "blob": ("swell", 0.25),
        "tiles": ("glitch", 0.3), "bars": ("glitch", 0.32), "glitch": ("glitch", 0.42)}
cues = []
def cue(kind, t, gain, **kw): cues.append(dict(kind=kind, t=round(t, 3), gain=gain, **kw))
shots = cfg["shots"]
for i, s in enumerate(shots):
    t0, d = s["t0"], s["t1"] - s["t0"]
    if i:
        k, g = JOIN.get(s.get("trans", "luma"), ("whoosh", 0.3)); cue(k, t0 - 0.12, g)
    k = s["kind"]
    if k == "chapter":
        cue("riser", t0 - 1.4, 0.35, dur=1.4); cue("braam" if i % 2 else "boom", t0 + 0.05, 0.55)
    elif k == "stat":
        cue("ticks", t0 + 0.2, 0.3, dur=1.2); cue("thunk", t0 + 1.45, 0.5)
    elif k == "headline":
        for j, _ in enumerate(s["lines"]): cue("impact" if j == s.get("accent", -1) else "thud", t0 + 0.15 + j * 0.35, 0.4 if j == s.get("accent", -1) else 0.28)
    elif k == "quote":
        cue("paper", t0 + 0.05, 0.3)
    elif k == "timeline":
        for j in range(5):
            if j <= s["active"]: cue("blip", t0 + 0.2 + j * 0.18, 0.22)
        if s["active"] >= 0: cue("highlight", t0 + 1.2, 0.3)
    elif k == "grid":
        for j in range(s["lit"]): cue("tick", t0 + 0.6 + j * 0.07, 0.22)
        cue("alarm" if False else "stinger", t0 + 0.6 + s["lit"] * 0.07 + 0.1, 0.35)
    elif k == "map":
        for j, _ in enumerate(s["pins"]): cue("scan", t0 + 0.4 + j * 0.5, 0.3)
    elif k == "network":
        if s["down"] > 0: cue("powerdown", t0 + s["down"], 0.45); cue("static", t0 + s["down"] + 0.2, 0.25, dur=1.2)
        else: cue("sparkle", t0 + 0.3, 0.2)
    elif k == "causes":
        step = min(1.2, (d - 1) / len(s["items"]))
        for j, _ in enumerate(s["items"]): cue("stamp", t0 + 0.4 + j * step + 0.1, 0.42)
    elif k == "board":
        step = min(1.4, (d - 1) / len(s["items"]))
        for j, _ in enumerate(s["items"]): cue("pop", t0 + 0.5 + j * step + 0.1, 0.3)
    elif k == "compare":
        cue("slide", t0 + 0.2, 0.3); cue("slide", t0 + 0.8, 0.3)
    elif k == "article":
        cue("paper", t0 + 0.05, 0.32)
        if s.get("mark") is not None: cue("highlight", t0 + d * 0.28 + 0.9, 0.38); cue("zoomin", t0 + d * 0.28, 0.22)
    elif k == "xpost":
        cue("notify", t0 + 0.1, 0.35)
    elif k == "archive":
        cue("switch", t0 + 0.05, 0.3); cue("tape", t0 + 0.1, 0.18, dur=min(2.0, d))
    elif k == "wall":
        for j, _ in enumerate(s["items"]): cue("pop", t0 + 0.15 + j * min(0.45, d * 0.5 / len(s["items"])), 0.26)
    elif k == "split":
        cue("whoosh", t0 + 0.1, 0.35); cue("snap", t0 + 0.85, 0.3)
    elif k == "breaking":
        cue("braam", t0 + 0.02, 0.6); cue("stinger", t0 + 0.5, 0.4)
    elif k in ("photo", "video") and s.get("tag"):
        cue("tap", t0 + 0.3, 0.18)
json.dump(cues, open(os.path.join(HERE, "cues.json"), "w", encoding="utf-8"), indent=0)
print(len(cues), "cues")
