# build_shots.py - paragraph -> shots for the NSA outage NewsFilm. Reads timing.json (narration clock) and the stock
# credits, writes src/kits/news/nsa_cfg.ts. Re-run after any narration or plan change.
#   python videos/nsa-kesinti/build_shots.py
import json, os, re
HERE = os.path.dirname(os.path.abspath(__file__)); CORE = os.path.dirname(os.path.dirname(HERE))
T = json.load(open(os.environ.get("TIMING") or os.path.join(HERE, "timing.json"), encoding="utf-8"))
PUB = os.path.join(CORE, "public")
cred = {c["file"]: c for c in json.load(open(os.path.join(PUB, "nsa/stock/credits.json"), encoding="utf-8"))}
vcred = {}
vp = os.path.join(PUB, "nsa/video/credits.json")
if os.path.exists(vp):
    try: vcred = {c["file"]: c for c in json.load(open(vp, encoding="utf-8")) if isinstance(c, dict)}
    except Exception: vcred = {}

def lic(l):
    l = (l or "").replace("CC BY-SA", "CC BY-SA").strip()
    return l
def P(f, **kw):   # photo shot with a credit line
    c = cred.get(f, {})
    who = re.sub(r"\s+", " ", c.get("creator", "") or "unknown")[:40]
    credit = f"File photo · {who} / {lic(c.get('license'))}" if c.get("attribution") else f"File photo · {who} ({lic(c.get('license')) or 'public domain'})"
    return dict(kind="photo", src="nsa/stock/" + f, credit=credit, **kw)
def V(f, fallback, **kw):   # video shot if the clip exists, else the fallback shot
    if os.path.exists(os.path.join(PUB, "nsa/video", f)) and f in vcred:
        c = vcred[f]; who = re.sub(r"\s+", " ", c.get("author", "unknown"))[:40]
        return dict(kind="video", src="nsa/video/" + f, credit=f"Video: {who} / {c.get('license')}", **kw)
    return fallback
H = lambda *lines, kicker=None, accent=None, bg=None: dict(kind="headline", lines=list(lines), **({"kicker": kicker} if kicker else {}), **({"accent": accent} if accent is not None else {}), **({"bgSrc": "nsa/stock/" + bg} if bg else {}))
Q = lambda who, role, text, src, bg=None: dict(kind="quote", who=who, role=role, text=text, src=src, **({"bgSrc": "nsa/stock/" + bg} if bg else {}))
S = lambda value, label, src, prefix="", suffix="", decimals=0, bg=None: dict(kind="stat", value=value, label=label, src=src, prefix=prefix, suffix=suffix, decimals=decimals, **({"bgSrc": "nsa/stock/" + bg} if bg else {}))
CH = lambda num, title, sub=None: dict(kind="chapter", num=num, title=title, **({"sub": sub} if sub else {}))

NSA_NIGHT = "nsa-headquarters-aerial-4.jpg"; NSA_DAY = "national-security-agency-headquarters-fo-1.jpg"; NSA_OLD = "national-security-agency-headquarters-fo-2.png"
NSA_AIR = "nsa-headquarters-aerial-5.jpg"; RACK = "network-router-rack-data-center-21.jpg"; RACK2 = "network-router-rack-data-center-20.jpg"; RACK3 = "network-router-rack-data-center-19.jpg"
BLUE = "server-room-data-center-23.jpg"; AISLE = "server-room-data-center-22.jpg"; CODE1 = "computer-code-screen-47.jpg"; CODE2 = "computer-code-screen-48.jpg"
WH = "white-house-north-portico-25.jpg"; CAP = "united-states-capitol-dome-29.jpg"; CAPD = "united-states-capitol-dome-28.jpg"; PENT = "pentagon-aerial-44.jpg"
BOARD1 = "airport-departure-board-cancelled-flight-13.jpg"; BOARD2 = "airport-departure-board-cancelled-flight-14.jpg"; ARTCC = "air-route-traffic-control-center-38.jpeg"
RADAR = "air-traffic-controllers-radar-scope-10.jpg"; TOWER = "air-traffic-control-tower-faa-8.jpg"; GATE = "airplanes-parked-airport-gate-36.jpg"
FIBER = "fiber-optic-cable-17.jpg"; FIBER2 = "fiber-optic-cable-16.jpg"; COPPER = "copper-telephone-cable-40.jpg"; PATCH = "ethernet-cables-patch-panel-31.jpg"; PATCH2 = "ethernet-cables-patch-panel-32.jpg"

ART = {}
for f in os.listdir(os.path.join(PUB, "nsa/articles")):
    if f.endswith(".json"): ART[f[:-5]] = json.load(open(os.path.join(PUB, "nsa/articles", f), encoding="utf-8"))
XP = json.load(open(os.path.join(PUB, "nsa/xposts/posts.json"), encoding="utf-8"))
OUT = {"cbs": ("CBS NEWS", "NOV 17, 2026"), "nextgov": ("NEXTGOV/FCW", "NOV 17, 2026"), "nbc": ("NBC NEWS", "NOV 17, 2026"), "yahoo_cnn": ("YAHOO NEWS / CNN", "NOV 17, 2026"),
       "yahoo_q": ("YAHOO NEWS / CNN", "NOV 17, 2026"), "jpost": ("THE JERUSALEM POST", "NOV 17, 2026"), "jpost_q": ("THE JERUSALEM POST", "NOV 17, 2026"), "cnbc_faa": ("CNBC", "NOV 14, 2026"),
       "cnbc_q": ("CNBC", "NOV 14, 2026"), "pbs_faa": ("PBS NEWSHOUR / AP", "NOV 17, 2026"), "fox_timeline": ("FOX NEWS", "NOV 17, 2026"), "cio_ms": ("CIO", "NOV 13, 2026"),
       "cisa_2024": ("CISA", "NOV 13, 2024"), "gcn_2000": ("GCN", "FEB 6, 2000"), "gcn_q": ("GCN", "FEB 6, 2000"), "latimes_q": ("LOS ANGELES TIMES", "MAR 13, 2000")}
CROP = {"nbc": [0, 0, 1120, 300], "fox_timeline": [180, 0, 1040, 360], "cio_ms": [0, 0, 1156, 420], "cisa_2024": [0, 0, 1260, 360], "pbs_faa": [0, 0, 809, 520], "cnbc_faa": [0, 0, 1120, 380]}
def A(key, mark=None, bg=None):
    m = ART[key]; o = OUT[key]
    return dict(kind="article", src=f"nsa/articles/{key}.png", meta={"w": m["w"], "h": m["h"], "scale": m["scale"], "marks": m["marks"]}, mark=mark, outlet=o[0], date=o[1],
                **({"crop": CROP[key]} if key in CROP else {}), **({"bg": "nsa/stock/" + bg} if bg else {}))
def X(key, color=None, bg=None):
    x = XP[key]; txt = re.sub(r"\s*(https?://\S+|pic\.twitter\.com/\S+)", "", re.sub(r"(\S)(https?://)", r"\1 \2", x["text"])).replace("\n\n", "\n").strip(); return dict(kind="xpost", author=x["author"], handle=x["handle"], text=txt, date=x["date"], **({"color": color} if color else {}), **({"bg": "nsa/stock/" + bg} if bg else {}))
ARC_CREDIT = {"43449": "Archive: “A Traveler Meets Air Traffic Control”, Federal Aviation Agency (public domain, National Archives)",
              "43445": "Archive: “Radar Contact”, Federal Aviation Agency (public domain, National Archives)"}
ARC_SRC = {"radar_green": "43445", "radar_tower": "43445", "radar_antenna": "43445", "equipment_racks": "43445", "equipment_cabinet": "43445", "radar_datablock": "43445",
           "controllers_scope": "43449", "scope_network": "43449", "radar_scope_a": "43449", "tower_jet": "43449", "radar_dome": "43449"}
def AR(clip, label, frm=0.0, sepia=0.35):
    return dict(kind="archive", src=f"nsa/archive/{clip}.mp4", len=6.0, **{"from": frm}, label=label, sepia=sepia, credit=ARC_CREDIT[ARC_SRC[clip]])
def WALL(keys, title=None):
    items = []
    for k in keys:
        m = ART[k]; c = CROP.get(k, [0, 0, m["w"], min(m["h"], 460)])
        items.append(dict(src=f"nsa/articles/{k}.png", w=m["w"], h=m["h"], cx=c[0], cy=c[1], cw=c[2], ch=c[3], outlet=OUT[k][0]))
    return dict(kind="wall", items=items, **({"title": title} if title else {}))
def SPLIT(l, r, credit):
    return dict(kind="split", left=l, right=r, credit=credit)
UTAH = "utah-data-center-nsa-bluffdale-50.jpg"; WASHN = "washington-monument-skyline-night-52.jpg"; TAKEOFF = "airplane-takeoff-runway-sunset-56.jpg"
TWRN = "air-traffic-control-tower-night-57.jpg"; LAX = "air-traffic-control-tower-night-58.jpg"; SPLICE = "fiber-optic-splicing-60.jpg"; SPLICE2 = "fiber-optic-splicing-59.jpg"
RACKJ = "juniper-networks-router-62.jpg"; ELDO = "el-dorado-arkansas-downtown-63.jpg"; FAAHQ = "faa-building-washington-72.jpg"; CAPN = "capitol-at-night-70.jpg"
BOARD3 = "airport-departure-board-cancelled-flight-15.jpg"; CRT = "computer-code-screen-46.jpg"; PATCH3 = "ethernet-cables-patch-panel-33.jpg"; PENT2 = "pentagon-aerial-45.jpg"

PLAN = {
 0: [dict(kind="breaking", kicker="BREAKING", text="NSA's classified network goes down", bg="nsa/stock/" + NSA_NIGHT), dict(kind="network", down=0.6, label="NSA Net")],
 1: [P(NSA_NIGHT, move="in", tag="Fort Meade, Maryland", focus=[0.4, 0.45])],
 2: [WALL(["cio_ms", "cnbc_faa", "fox_timeline", "nbc", "nextgov", "yahoo_cnn"], title="Six days of failures")],
 3: [H("Email. Flights.", "Banks. Spies.", accent=1, bg=BOARD1), H("Was it", "an attack?", accent=1)],
 4: [CH("01", "What happened at Fort Meade", "Tuesday, November 17, 2026"), A("nbc"), S(6, "people familiar with the matter confirmed the outage", "CNN; Nextgov")],
 5: [A("nextgov"), P(RACK, move="up", tag="NSA Net", grade="cool")],
 6: [H("A highly classified", "workplace chat", kicker="HOW A CNN REPORTER DESCRIBED IT", accent=1)],
 7: [P(NSA_DAY, move="left", tag="NSA headquarters")],
 8: [A("cbs", mark=2), dict(kind="map", pins=["Fort Meade"], label="FORT MEADE, MARYLAND", zoom=1.0)],
 9: [H("Code", "Gray", kicker="CBS NEWS SOURCES · MODIFIED SCHEDULE", accent=1), P(UTAH, move="right", tag="An NSA facility in Utah")],
 10: [A("cbs", mark=0), H("Mission-critical", "fully operational", kicker="NSA STATEMENT", accent=1, bg=NSA_DAY)],
 11: [P(BLUE, move="left", tag="Multiple layers of redundancy"), P(SPLICE2, move="in", tag="Planned maintenance")],
 12: [CH("02", "What caused it"), H("Inward,", "not outward", accent=1), A("nextgov", mark=0)],
 13: [P(CODE2, move="in", tag="Routine system patching", grade="cool")],
 14: [X("deese_nsa", color="#2b6cb0", bg=CODE1), A("jpost")],
 15: [P(WH, move="in", tag="The White House"), A("yahoo_q", mark=0)],
 16: [A("cbs", mark=1)],
 17: [H("No evidence", "is not proof", accent=1)],
 18: [P(WASHN, move="in", tag="Urgent intelligence to the president"), dict(kind="network", down=0, label="Backup networks")],
 19: [P(PATCH2, move="left", tag="Allied intelligence sharing"), H("Five Eyes", "sharing system:", "not affected", kicker="CNN SOURCES", accent=2)],
 20: [CH("03", "Six days of failures", "Thursday Nov 12 to Tuesday Nov 17"), dict(kind="timeline", active=-1)],
 21: [dict(kind="timeline", active=0), A("cio_ms")],
 22: [S(24, "hours: the Microsoft 365 outage, roughly", "Microsoft admin centre record", prefix="~", bg=AISLE), P(RACK2, move="in", tag="Software defect, per Fox News")],
 23: [P(CRT, move="left", tag="Root cause report still to come", grade="cool")],
 24: [dict(kind="timeline", active=1), X("cbs_faa", color="#1a1a1a", bg=TOWER), AR("radar_dome", "FAA AIRWAYS MAP, 1960s")],
 25: [X("wapo_faa", color="#111111", bg=BOARD2), S(9000, "flights cancelled on Friday", "CNBC", suffix="+", bg=BOARD1), S(6500, "more cancellations on Saturday", "FlightAware via CNBC", prefix="~", bg=BOARD3)],
 26: [X("fox_duffy", color="#003366", bg=TWRN), P(ELDO, move="in", tag="El Dorado, Arkansas"), dict(kind="grid", n=22, lit=17, label="regional air traffic control centres hit", src="Sec. Duffy via AP")],
 27: [SPLIT(dict(src="nsa/stock/" + COPPER, label="Copper", filter="grayscale(1) contrast(1.15) brightness(0.85)"), dict(src="nsa/stock/" + SPLICE, label="Fiber"), "File photos: NARA (public domain); MTA (CC BY 2.0)")],
 28: [S(1000, "connection attempts every 4 to 5 seconds", "FAA via AP"), AR("radar_green", "RADAR SCOPE, FAA FILM 1960s")],
 29: [A("cnbc_q", mark=0)],
 30: [H("“Zero evidence”", "of anything nefarious", kicker="FAA ADMINISTRATOR BRYAN BEDFORD · CNBC", accent=0, bg=RADAR)],
 31: [H("Where is", "the fault?", accent=1), Q("Hewlett Packard Enterprise", "Owner of router maker Juniper", "The device functioned as it was configured to by the installer.", "HPE via ABC News, AP", bg=RACKJ)],
 32: [A("pbs_faa"), AR("equipment_racks", "FAA EQUIPMENT, 1960s FILM", frm=2.6)],
 33: [dict(kind="timeline", active=2), P(PATCH3, move="in", tag="Chase: software release")],
 34: [P(GATE, move="left", tag="Monday, November 16"), P(TAKEOFF, move="right", tag="United: computer problem")],
 35: [dict(kind="timeline", active=4), dict(kind="causes", title="WHERE A CAUSE WAS GIVEN", items=["Software defect", "Router in an upgrade", "Software release", "Scheduled maintenance"])],
 36: [WALL(["cbs", "cio_ms", "cnbc_faa", "fox_timeline", "pbs_faa", "yahoo_cnn"], title="A pattern?"), H("Or four", "different causes?", accent=1)],
 37: [H("No official links.", "No attack found.", kicker="CBS · CNN · FOX NEWS", accent=1)],
 38: [S(98, "Mullin: certain the flight outage came from a 50-year-old system", "Fox News via The Daily Beast", suffix="%", bg=FAAHQ)],
 39: [P(FAAHQ, move="up", tag="Warn customers before upgrades")],
 40: [CH("04", "Why everyone suspected an attack"), P(PENT, move="in", tag="Washington", grade="red")],
 41: [A("cisa_2024"), H("Salt", "Typhoon", kicker="NOV 2024 · FBI AND CISA: CHINA-LINKED HACKERS IN US TELECOM", accent=1, bg=PATCH)],
 42: [P(CODE1, move="up", tag="Critical infrastructure", grade="red"), H("Iran-linked", "hackers", kicker="JOINT US ADVISORY · SPRING 2026", accent=1)],
 43: [A("jpost_q", mark=0)],
 44: [P(NSA_AIR, move="in", tag="“Firewalled”", grade="red")],
 45: [H("Seeing patterns", "where none exist", kicker="BETH SANNER · CNN", accent=1), dict(kind="network", down=0, label="Sometimes, there is no pattern")],
 46: [CH("05", "It happened before", "January 2000"), A("latimes_q", mark=1)],
 47: [A("gcn_q", mark=0), dict(kind="compare", left=dict(head="2000", lines=["~72 hours down", "~$1.5 million to rebuild", "Processing hit, collection not"]), right=dict(head="2026", lines=["Duration: unknown", "Cause: maintenance (NSA)", "Mission-critical work continued"]))],
 48: [H("Not a virus.", "Not Y2K.", kicker="NSA SPOKESWOMAN, 2000", accent=1, bg=NSA_OLD)],
 49: [A("latimes_q", mark=0)],
 50: [H("26 years", "apart", accent=1), AR("scope_network", "CONTROL PANEL, FAA FILM 1960s")],
 51: [CH("06", "The upgrade problem"), dict(kind="causes", title="EVERY EXPLANATION INVOLVES A CHANGE", items=["An upgrade", "A patch", "A new router", "A software release"])],
 52: [P(RACK3, move="left", tag="Chris Krebs · CNN"), H("Every patch can", "destabilize a system", kicker="CHRIS KREBS, FORMER CISA DIRECTOR · CNN", accent=1, bg=RACK3)],
 53: [P(AISLE, move="in", tag="Patching faster, with AI's help"), P("fiber-optic-cable-18.jpg", move="left", tag="Every update is a change")],
 54: [H("More disruptions", "expected", kicker="KREBS · THE COMING MONTHS", accent=1)],
 55: [SPLIT(dict(src="nsa/archive/radar_antenna.mp4", video=True, len=6.0, **{"from": 2.5}, label="Decades old", filter="sepia(0.4) contrast(1.1)"), dict(src="nsa/stock/" + FIBER, label="Modern fiber"), "Archive: “Radar Contact”, FAA (public domain); photo: Asurnipal (CC BY-SA 4.0)")],
 56: [AR("controllers_scope", "AIR TRAFFIC CONTROL, FAA FILM 1960s"), P(TWRN, move="up", tag="“Neglected for decades”")],
 57: [S(50.1, "requested to modernise air traffic and airports", "Administration request via AP", prefix="$", suffix="B", decimals=1, bg=LAX), S(10.1, "of it for air traffic control itself", "Administration request via AP", prefix="$", suffix="B", decimals=1, bg=TOWER)],
 58: [P(CAPN, move="in", tag="A question of people"), S(1000, "CISA employees left in 2025", "Axios", prefix="~", bg=CAP)],
 59: [H("Close to", "a third", "of the workforce", accent=1)],
 60: [S(300, "new hires planned this year", "CISA, March 2026", suffix="+")],
 61: [P(RACKJ, move="right", tag="Patches pushed by private companies"), P(PATCH, move="in", tag="Vendors decide the patch cycle")],
 62: [CH("07", "What we know")],
 63: [dict(kind="board", col="confirmed", items=["NSA internal network disrupted on Tuesday", "NSA: during scheduled maintenance", "Officials: no evidence of a cyberattack"])],
 64: [WALL(["cnbc_faa", "cio_ms", "fox_timeline"], title="Also confirmed"), dict(kind="board", col="confirmed", items=["FAA stop tied to a router in an upgrade", "Microsoft: no malicious activity", "Chase: its own software release"])],
 65: [dict(kind="board", col="reported", items=["“Code Gray” arrival schedule", "Work moved to other NSA sites", "Five Eyes system unaffected", "Patching detail (WSJ source)"])],
 66: [dict(kind="board", col="unknown", items=["How long NSA Net was down", "Which update caused it", "Why the FAA router failed", "Microsoft's final report"])],
 67: [P(CAPD, move="up", tag="Congress"), Q("Senate Democrats", "Letter to Secretary Duffy", "Identifying the device that failed does not establish why it failed.", "AP", bg=CAPN)],
 68: [P(NSA_NIGHT, move="out", tag="The most likely explanation")],
 69: [H("Reassuring?", "Or a warning?", accent=1)],
 70: [dict(kind="network", down=1.2, label="How well do they hold up?")],
 71: [H("Coincidence", "or warning?", kicker="TELL US IN THE COMMENTS", accent=1)],
 72: [P(NSA_DAY, move="out", tag="Sources in the description")],
}
CHAPTERS = {4: "What happened at Fort Meade", 12: "What caused it", 20: "Six days of failures", 40: "Why everyone suspected an attack", 46: "It happened before", 51: "The upgrade problem", 62: "What we know"}
TINT = {40: "#e3241b", 46: "#b07a3a"}
# each chapter cuts in its own language
STYLE = {0: ["glitch", "whip", "flash", "zoom"], 4: ["push", "luma", "zoom", "stack"], 12: ["diagonal", "push", "luma", "iris"], 20: ["whip", "push", "zoom", "flash", "stack"],
         40: ["glitch", "flash", "whip", "bars"], 46: ["luma", "iris", "wave"], 51: ["push", "diagonal", "zoom", "luma"], 62: ["luma", "stack", "push"]}
TICKER = ["NSA: “temporary degradation during scheduled routine maintenance”", "White House: no evidence of a cyberattack", "FAA pauses new router installations after nationwide ground stop",
          "Microsoft: no indication of malicious activity in the Nov 12 outage", "Chase points to a software release in Monday's disruption", "Allied sharing system unaffected, sources tell CNN",
          "Duration of the NSA outage not disclosed"]

paras, words, sents = T["paras"], T["words"], T["sentences"]
assert len(paras) == len(PLAN), (len(paras), len(PLAN))
shots, ti = [], 0
for i, p in enumerate(paras):
    start = 0.0 if i == 0 else p["start"] - 0.12          # cut slightly before the words
    end = paras[i + 1]["start"] - 0.12 if i + 1 < len(paras) else T["duration"] + 1.2
    plan = [dict(x) for x in PLAN[i]]
    # a lone photo held longer than 8 s gets a punch-in second angle (a new picture every 3-8 s)
    if len(plan) == 1 and plan[0]["kind"] == "photo" and end - start > 8:
        b = dict(plan[0]); b["move"] = {"in": "left", "left": "in", "right": "out", "out": "right", "up": "in"}.get(b.get("move", "in"), "in"); b.pop("tag", None)
        plan.append(b)
    n = len(plan)
    # split points: sentence starts inside the paragraph closest to equal shares; chapter cards get ~2.6 s
    inner = [s["start"] - 0.1 for s in sents if start + 1.5 < s["start"] < end - 1.5]
    cuts = []
    for k in range(1, n):
        if plan[0]["kind"] == "chapter" and k == 1: cuts.append(start + 2.6); continue
        want = start + (end - start) * k / n
        c = min(inner, key=lambda x: abs(x - want)) if inner and min(abs(x - want) for x in inner) < (end - start) / (2 * n) else want
        cuts.append(max(c, (cuts[-1] + 1.6) if cuts else start + 1.6))
    bounds = [start] + cuts + [end]
    for k, sh in enumerate(plan):
        sh["t0"], sh["t1"] = round(bounds[k], 3), round(bounds[k + 1], 3)
        chk = max(k for k in STYLE if k <= i); pool = STYLE[chk]
        if sh["kind"] == "chapter": sh["trans"] = ["glitch", "bars", "tiles"][ti % 3]
        elif sh["kind"] == "breaking" or i == 0 and k == 0: sh["trans"] = "flash"
        else: sh["trans"] = pool[ti % len(pool)]
        ti += 1
        shots.append(sh)
chapters = [{"t": round(paras[i]["start"], 2), "title": t, **({"tint": TINT[i]} if i in TINT else {})} for i, t in CHAPTERS.items()]
cfg = {"duration": round(T["duration"] + 1.2, 2), "fps": 30, "audio": "nsa/mix.m4a", "topic": "NSA NETWORK OUTAGE · WHAT WE KNOW", "shots": shots, "chapters": chapters, "ticker": TICKER}
geo = json.load(open(os.path.join(PUB, "nsa/geo/us.json"), encoding="utf-8"))
out = os.path.join(CORE, "src/kits/news/nsa_cfg.ts")
open(out, "w", encoding="utf-8").write("// generated by videos/nsa-kesinti/build_shots.py - do not edit by hand\nimport type { NewsCfg } from \"./NewsFilm\";\n"
                     f"export const NSA_CFG: NewsCfg = {json.dumps(cfg)};\nNSA_CFG.geo = {json.dumps(geo)};\n")
json.dump(cfg, open(os.path.join(HERE, "shots.json"), "w", encoding="utf-8"), indent=1)
from collections import Counter
use = Counter(s.get("src") for s in shots if s.get("src"))
print("assets used more than once:", {k: v for k, v in use.items() if v > 1})
lens = [s["t1"] - s["t0"] for s in shots]
print(f"{len(shots)} shots, {cfg['duration']:.1f} s, shot len median {sorted(lens)[len(lens)//2]:.2f}, max {max(lens):.1f}, min {min(lens):.1f}")
