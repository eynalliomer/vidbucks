"""Albastı demo: narration timing -> MythDoc props + sound cues. Run from core/:
   python videos/albasti-demo/build.py   (needs videos/albasti-demo/timing.json from make_narration.py)"""
import json, pathlib
V = pathlib.Path(__file__).parent
T = json.loads((V / "timing.json").read_text(encoding="utf-8"))
P = [(p["start"], p["end"]) for p in T["paras"]]
words = T.get("words", [])
LEAD, TAIL = 0.3, 1.1                               # picture before the first word, hold after the last
def word_at(token, after):
    toks = token if isinstance(token, (list, tuple)) else [token]   # Whisper may write a spelled number as digits
    for w in words:
        if w["s"] >= after and any(k in w["w"].lower() for k in toks): return w["s"]
    return None
dur = round(P[-1][1] + LEAD + TAIL, 2)
o = lambda t: round(t + LEAD, 3)                    # narration time -> film time (voice is delayed by LEAD)
A = "myth/albasti/"
suya = word_at("suya", P[5][0]) or (P[5][0] + 0.6 * (P[5][1] - P[5][0]))
shots = [
    {"kind": "art", "src": A + "village.jpg", "caption": "Kapadokya giysileri, Charles Texier (1882)", "push": [1.1, 0.55, 0.5], "pullFrom": 1.45, "tint": "warm", "from": 0},
    {"kind": "art", "src": A + "cradle2.jpg", "caption": "Beşik başında, Alman ressam (19. yüzyıl)", "push": [1.16, 0.55, 0.6], "from": o(P[1][0]) - 0.2},
    {"kind": "art", "src": A + "dagger.png", "caption": "Kınlı hançer, Metropolitan Müzesi", "push": [1.24, 0.5, 0.3], "from": o(P[2][0]) - 0.2},
    {"kind": "art", "src": A + "night.jpg", "caption": "Ay ışığında ağıl, Jean-François Millet", "push": [1.18, 0.3, 0.55], "keyword": "Kırk gün", "from": o(P[3][0]) - 0.2},
    {"kind": "title", "title": "AL KARISI", "sub": "ALBASTI", "bg": A + "nightmare.jpg", "from": o(P[4][0]) - 0.3},
    {"kind": "art", "src": A + "nightmare.jpg", "caption": "Kâbus, Henry Fuseli (1781)", "push": [1.16, 0.45, 0.35], "from": o(P[5][0]) - 0.2},
    {"kind": "art", "src": A + "river.jpg", "caption": "Ay ışığında nehir, Petrus van Schendel", "push": [1.08, 0.5, 0.6], "tint": "bw", "from": o(suya) - 0.3},
    {"kind": "art", "src": A + "nightmare_engraving.jpg", "caption": "Kâbus, Thomas Burke'ün gravürü (1783)", "push": [1.14, 0.5, 0.4], "tint": "bw", "from": o(P[6][0]) - 0.2},
    {"kind": "art", "src": A + "empty_cradle.png", "caption": "Beşik, Jacob Maris", "push": [1.14, 0.5, 0.5], "tint": "bw", "keyword": "Lohusa humması", "from": o(word_at("halk", P[6][0]) or P[6][0] + 3) - 0.2},
]
for i, s in enumerate(shots):
    s["at"] = round(s.pop("from"), 3); nxt = shots[i + 1]["from"] if i + 1 < len(shots) and "from" in shots[i + 1] else None
for i, s in enumerate(shots):
    s["dur"] = round((shots[i + 1]["at"] if i + 1 < len(shots) else dur) - s["at"], 3)
# keyword timing: on the spoken word
kirk = word_at(["kırk", "40"], P[3][0]); hum = word_at(["lohusa", "humm"], P[6][0] + 2)
if kirk: shots[3]["keywordAt"] = round(o(kirk) - shots[3]["at"], 2)
if hum: shots[8]["keywordAt"] = round(o(hum) - shots[8]["at"] - 0.3, 2)
props = {"cfg": {"duration": dur, "shots": shots, "audio": "videos/albasti-demo/mix.m4a", "trans": 0.3}}
(V / "props.json").write_text(json.dumps(props, ensure_ascii=False, indent=1), encoding="utf-8")
# sound: one hit per meaningful change (real CC0 samples via sfx_synth.py)
kapi = word_at("kapı", P[3][0]) or P[3][0] + 1.2
cues = [{"kind": "swell", "t": 0.0, "gain": 0.25, "dur": 2.5}]
cues += [{"kind": "whoosh", "t": round(s["at"] - 0.25, 2), "gain": 0.16, "dur": 0.6} for s in shots[1:4]]
cues += [{"kind": "thud", "sample": "kit-foley-wood-touch", "t": round(o(kapi) + 0.15, 2), "gain": 0.45}, {"kind": "thud", "sample": "kit-foley-wood-touch", "t": round(o(kapi) + 0.45, 2), "gain": 0.4}]   # a knock at the door
cues += [{"kind": "reverse", "t": round(shots[4]["at"] - 0.9, 2), "gain": 0.35, "dur": 0.9}, {"kind": "braam", "t": shots[4]["at"], "gain": 0.6}]
cues += [{"kind": "whoosh", "t": round(shots[5]["at"] - 0.25, 2), "gain": 0.15, "dur": 0.6}, {"kind": "splash", "t": round(o(suya) + 0.05, 2), "gain": 0.25}]
cues += [{"kind": "heartbeat", "t": round(shots[8]["at"] + 0.3, 2), "gain": 0.3}]
(V / "cues.json").write_text(json.dumps(cues, indent=1), encoding="utf-8")
print(f"{len(shots)} shots, {dur}s; cues {len(cues)}; lead {LEAD}s")
