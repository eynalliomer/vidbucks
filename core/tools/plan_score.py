#!/usr/bin/env python
"""plan_score.py - the director brain's judge. The agent writes candidate edit plans; this code measures them, so a plan
cannot approve itself. Parts (0..1 each, findings in plain words):
  flow       no template feel inside the film: a pattern that comes back every 4-16 s (periodicity of beat signatures),
             the same move within 3 beats, a 3-beat sequence used more than twice, beats all the same length (CV < 0.25)
  slop       one non-cut transition on >= 85 % of changes, Ken Burns as the only camera, the same layout back to back,
             one layout on more than a third of the beats, a launch-template skeleton
  text_fit   each beat's device suits what its line means (a number is counted, a place mapped, a quote set as a quote)
  band       edit similarity to the channel's approved films sits in a band set by how alike the CONTENT is:
             same channel: the channel's own learned band once it has 3 approved films, else [0.10 + 0.30 cs, 0.42 + 0.45 cs];
             above = template, below = identity break; other channels: above 0.25 + 0.45 cs = template
  identity   the channel identity is kept (style families, hook layout, beat tempo)
  ref_fit    (reference / blend mode) pace and transition mix near the reference's edit DNA
  rules      every hard rule in scope is applied (plan.rules_applied[id] says how) - a missing one ELIMINATES the plan;
             a missing soft rule costs; an avoid rule that the plan applies costs
  feasible   every device value is in the inventory or declared in plan.new_devices (then it is a gap to build)
  history    (when lessons.json exists) every avoid lesson in scope that the plan repeats costs 0.05, floor 0.7;
             prefer lessons and kit weaknesses are reported only

  python tools/plan_score.py cand-1.json cand-2.json cand-3.json --script videos/x/script.txt --channel X [--json out.json]
"""
import argparse, json, math, statistics, sys
from collections import Counter

import brain_plan as BP

MEANING_LAYOUTS = {
    "number": {"number", "ratio", "gauge", "counter", "chart", "bars", "stat", "count", "compare", "data", "bigword", "pictos", "headline"},
    "time": {"timeline", "number", "document", "photo", "title", "stamp", "map", "bigword", "headline"},
    "place": {"map", "photo", "split", "route", "detail", "collage"},
    "compare": {"compare", "split", "ratio", "chart", "bars", "versus", "number", "gauge"},
    "quote": {"quote", "document", "title", "headline", "xpost"},
    "list": {"list", "collage", "count", "number", "split", "pictos", "diagram"},
    "turn": {"title", "stamp", "photo", "detail", "split", "quote", "bigword", "headline"},
    "emotion": {"photo", "detail", "split", "title", "collage"},
}
NEUTRAL_TRANSITIONS = {"start", "cut", "act-change", None, "-"}
KENBURNS = {"kenburns", "ken-burns", "pan-zoom"}


def _clamp(x): return max(0.0, min(1.0, x))


def flow(plan):
    beats = plan.get("beats") or []; f = []; s = 1.0
    sigs = [BP.signature(b) for b in beats]; durs = [float(b.get("duration_s") or 0) for b in beats]
    per = BP.periodicity(BP.events(plan), sum(durs))
    if per["peak"] >= 0.6:
        s -= 0.25 + 0.5 * (per["peak"] - 0.6); f.append(f"periodic: the same edit pattern comes back every ~{per['period_s']} s ({per['peak']:.0%} of the time)")
    near = sum(1 for i in range(1, len(sigs)) if sigs[i] in sigs[max(0, i - 2):i])
    if len(sigs) >= 4 and near / (len(sigs) - 1) > 0.25:
        s -= 0.2; f.append(f"the same move returns within 3 beats {near} times")
    grams = Counter(tuple(sigs[i:i + 3]) for i in range(len(sigs) - 2))
    if grams and grams.most_common(1)[0][1] > 2:
        n = grams.most_common(1)[0][1]; s -= 0.1 * (n - 2); f.append(f"a 3-beat sequence is used {n} times")
    if len(durs) >= 4 and statistics.mean(durs) > 0:
        cv = statistics.pstdev(durs) / statistics.mean(durs)
        if cv < 0.25: s -= 0.2; f.append(f"beats are all about the same length (CV {cv:.2f}): no breathing in the rhythm")
    return {"score": round(_clamp(s), 3), "findings": f, "periodicity": per}


def slop(plan):
    beats = plan.get("beats") or []; f = []; s = 1.0
    tr = [(b.get("device") or {}).get("transition_in") for b in beats]
    special = [t for t in tr if t not in NEUTRAL_TRANSITIONS]
    if len(beats) >= 5 and special:
        k, n = Counter(special).most_common(1)[0]
        if n / len(beats) >= 0.85: s -= 0.35; f.append(f"one transition everywhere: '{k}' on {n}/{len(beats)} changes")
    cams = [(b.get("device") or {}).get("camera") for b in beats]
    if beats and all(c in KENBURNS for c in cams): s -= 0.35; f.append("Ken Burns is the only camera move")
    lay = [(b.get("device") or {}).get("layout") for b in beats]
    rep = sum(1 for i in range(1, len(lay)) if lay[i] == lay[i - 1])
    if rep: s -= min(0.4, 0.1 * rep, 2.0 * rep / max(1, len(lay))); f.append(f"the same layout back to back {rep} time(s)")
    if len(lay) >= 6:
        k, n = Counter(lay).most_common(1)[0]
        if n / len(lay) > 1 / 3: s -= 0.15; f.append(f"'{k}' carries {n}/{len(lay)} beats (> a third)")
    if len(lay) >= 5 and set(lay[-2:]) <= {"logo", "cta", "endcard", "title"} and len(set(lay[1:-2])) <= 2:
        s -= 0.2; f.append("launch-template skeleton: hook, the same feature card repeated, logo/CTA")
    return {"score": round(_clamp(s), 3), "findings": f}


def text_fit(plan):
    beats = plan.get("beats") or []; f = []; ok = 0; judged = 0
    for i, b in enumerate(beats, 1):
        m = b.get("meaning"); lay = (b.get("device") or {}).get("layout")
        if m not in MEANING_LAYOUTS: continue
        judged += 1
        if lay in MEANING_LAYOUTS[m]: ok += 1
        else: f.append(f"beat {i}: a '{m}' line shown as '{lay}' (fits: {', '.join(sorted(MEANING_LAYOUTS[m])[:5])})")
    return {"score": round(ok / judged, 3) if judged else 1.0, "findings": f}


def _ngrams(plan):
    sigs = [BP.signature(b) for b in plan.get("beats") or []]
    c = Counter(sigs); c.update("»".join(sigs[i:i + 2]) for i in range(len(sigs) - 1)); return c


def _cos(a, b):
    num = sum(v * b.get(k, 0) for k, v in a.items())
    den = math.sqrt(sum(v * v for v in a.values())) * math.sqrt(sum(v * v for v in b.values()))
    return num / den if den else 0.0


def _rhythm(plan):
    d = [float(b.get("duration_s") or 0) for b in plan.get("beats") or []] or [0.0]
    m = statistics.median(d); return m, (statistics.pstdev(d) / statistics.mean(d) if statistics.mean(d) else 0)


def edit_sim(a, b):
    """0.6 move vocabulary (signature 1-/2-grams) + 0.2 styles + 0.2 rhythm"""
    sa = {x.get("style") for x in a.get("beats") or []}; sb = {x.get("style") for x in b.get("beats") or []}
    (ma, ca), (mb, cb) = _rhythm(a), _rhythm(b)
    rh = 1 - min(1.0, abs(ma - mb) / max(ma, mb, 1e-6) + abs(ca - cb))
    return round(0.6 * _cos(_ngrams(a), _ngrams(b)) + 0.2 * (len(sa & sb) / len(sa | sb) if sa | sb else 0) + 0.2 * rh, 4)


def _lines(film): return [l.get("text", "") for l in film.get("lines") or []]


def channel_band(films, min_films=3):
    """learn the channel's own band from its approved films: edit_sim = a + b x content_sim (least squares, b >= 0) over
    every pair, width = max(0.08, 2 x residual sd). None until the channel has min_films approved films."""
    import itertools
    import brain_text as BT
    fs = [f for f in films if f.get("status") in ("approved", "published") and f.get("plan")]
    if len(fs) < min_films: return None
    vec = {f["film"]: BT.content_vector(_lines(f)) for f in fs}
    pts = [(BT.content_sim(vec[a["film"]], vec[b["film"]]), edit_sim(a["plan"], b["plan"])) for a, b in itertools.combinations(fs, 2)]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    mx, my = statistics.mean(xs), statistics.mean(ys); vx = sum((x - mx) ** 2 for x in xs)
    b = max(0.0, sum((x - mx) * (y - my) for x, y in pts) / vx) if vx > 1e-9 else 0.0
    a = my - b * mx
    res = statistics.pstdev([y - (a + b * x) for x, y in pts]) if len(pts) > 1 else 0.0
    w = max(0.08, 2 * res)
    return {"a": round(a, 4), "b": round(b, 4), "width": round(w, 4), "pairs": len(pts), "center_at": lambda cs: a + b * cs}


def band(plan, lines, channel_films, channel):
    """design default until the channel has 3 approved films (same channel [0.10 + 0.30 cs, 0.42 + 0.45 cs], calibrated
    on the 12 style demos: knowledge/memory/CALIBRATION.md); then the channel's own learned band (channel_band)"""
    import brain_text as BT
    cv = BT.content_vector(lines); f = []; fits = []; rows = []
    learned = channel_band([x for x in channel_films if x.get("channel") == channel])
    for film in channel_films:
        if film.get("status") not in ("approved", "published") or not film.get("plan"): continue
        cs = BT.content_sim(cv, BT.content_vector(_lines(film)))
        es = edit_sim(plan, film["plan"]); same = film.get("channel") == channel
        if same and learned: c = learned["center_at"](cs); lo, hi = c - learned["width"], c + learned["width"]
        elif same: lo, hi = 0.10 + 0.30 * cs, 0.42 + 0.45 * cs
        else: lo, hi = 0.0, 0.25 + 0.45 * cs
        rows.append({"film": film["film"], "content_sim": round(cs, 3), "edit_sim": es, "band": [round(lo, 3), round(hi, 3)], "same_channel": same})
        if es > hi: fits.append(_clamp(1 - (es - hi) / 0.25)); f.append(f"template: edit {es:.2f} vs '{film['film']}' above its band (content {cs:.2f} -> max {hi:.2f})")
        elif same and es < lo: fits.append(_clamp(1 - (lo - es) / 0.25)); f.append(f"identity break: edit {es:.2f} vs '{film['film']}' below its band (content {cs:.2f} -> min {lo:.2f})")
        else: fits.append(1.0)
    return {"score": round(statistics.mean(fits), 3) if fits else 1.0, "findings": f, "pairs": rows}


def identity(plan, ident):
    if not ident or not ident.get("films"): return {"score": 1.0, "findings": ["no channel identity yet (no approved film): identity is being set by this film"]}
    import brain_memory as BM
    f = []; parts = []
    fams = {BM._style_family(b.get("style")) for b in plan.get("beats") or []} - {None}
    if ident.get("families"):
        ok = bool(fams & set(ident["families"])); parts.append(ok)
        if not ok: f.append(f"style families {sorted(fams)} leave the channel's {ident['families']}")
    hook = ((plan.get("beats") or [{}])[0].get("device") or {}).get("layout")
    if ident.get("hook_layouts"):
        ok = hook in ident["hook_layouts"]; parts.append(ok or 0.5)
        if not ok: f.append(f"hook layout '{hook}' differs from the channel's {ident['hook_layouts']} (allowed when the content asks for it)")
    if ident.get("beat_s"):
        m, _ = _rhythm(plan); lo, hi = ident["beat_s"]
        ok = lo * 0.7 <= m <= hi * 1.3; parts.append(ok)
        if not ok: f.append(f"median beat {m:.1f} s outside the channel's tempo {lo}-{hi} s")
    return {"score": round(sum(float(p) for p in parts) / len(parts), 3) if parts else 1.0, "findings": f}


def ref_fit(plan, dna):
    if not dna or plan.get("mode") == "original": return None
    f = []; parts = []
    m, _ = _rhythm(plan); target = ((dna.get("pace") or {}).get("shot_len_s") or {}).get("median")
    if target:
        ok = abs(m - target) / target <= 0.35; parts.append(ok)
        if not ok: f.append(f"median beat {m:.1f} s vs reference shots {target} s")
    mix = dna.get("transitions") or {}
    if mix:
        tr = [(b.get("device") or {}).get("transition_in") for b in plan.get("beats") or []]
        hard = sum(t in NEUTRAL_TRANSITIONS for t in tr) / max(1, len(tr)); rh = mix.get("hard cut", 0)
        ok = abs(hard - rh) <= 0.25; parts.append(ok)
        if not ok: f.append(f"plain cuts {hard:.0%} vs reference {rh:.0%}")
    return {"score": round(sum(parts) / len(parts), 3) if parts else 1.0, "findings": f}


def rule_fit(plan, rules):
    applied = plan.get("rules_applied") or {}; f = []; s = 1.0; elim = False
    for r in rules:
        if r["strength"] == "hard" and r["id"] not in applied: elim = True; f.append(f"hard rule not applied: {r['text']}")
        elif r["strength"] == "soft" and r["id"] not in applied: s -= 0.1; f.append(f"soft rule not applied: {r['text']}")
        elif r["strength"] == "avoid" and r["id"] in applied: s -= 0.2; f.append(f"applies a rejected idea: {r['text']}")
    return {"score": round(_clamp(s), 3), "findings": f, "eliminated": elim}


def feasible(plan, inv):
    vocab = (inv or {}).get("vocab") or {}; declared = set(plan.get("new_devices") or []); f = []; bad = 0; n = 0
    for i, b in enumerate(plan.get("beats") or [], 1):
        for slot in ("layout", "transition_in", "entrance", "camera"):
            v = (b.get("device") or {}).get(slot)
            if not v or slot not in vocab: continue
            n += 1
            if v not in vocab[slot] and v not in declared: bad += 1; f.append(f"beat {i}: {slot} '{v}' is not in the inventory (declare it in new_devices to build it)")
    return {"score": round(1 - bad / n, 3) if n else 1.0, "findings": f}


def history(plan, lessons, kits=None):
    """what finished films taught (brain_lessons.py): every avoid lesson in scope that this plan repeats costs 0.05
    (at most 0.3); prefer lessons are only reported"""
    import brain_lessons as BL
    feats = BL.plan_feats(plan); ch = plan.get("channel"); kits = set(kits or plan.get("kits") or []); s = 1.0; f = []
    for l in lessons or []:
        sc = l.get("scope") or {}
        if sc.get("channel") and sc["channel"] != ch: continue
        if sc.get("kit") and sc["kit"] not in kits: continue
        if l["kind"] == "kit_weakness":
            if sc.get("kit") in kits: f.append(f"kit {l['value']} keeps failing {l['check']} ({l['support']} films): check it early")
            continue
        if (l["feature"], l["value"]) not in feats: continue
        if l["kind"] == "avoid":
            s -= 0.05; f.append(f"repeats {l['feature']} {l['value']}: {l['support']} films, {l['share']:.0%} ended in revision")
        else:
            f.append(f"uses {l['feature']} {l['value']}: {l['support']} films, {l['share']:.0%} approved")
    return {"score": round(max(0.7, s), 3), "findings": f}


def score(plan, ctx):
    parts = {"flow": flow(plan), "slop": slop(plan), "text_fit": text_fit(plan),
             "band": band(plan, ctx.get("lines") or [], ctx.get("channel_films") or [], plan.get("channel")),
             "identity": identity(plan, ctx.get("identity")), "rules": rule_fit(plan, ctx.get("rules") or []),
             "feasible": feasible(plan, ctx.get("inventory"))}
    rf = ref_fit(plan, ctx.get("reference"))
    if rf: parts["ref_fit"] = rf
    if ctx.get("lessons"): parts["history"] = history(plan, ctx["lessons"], ctx.get("kits"))
    errs = BP.validate(plan)
    total = statistics.mean(p["score"] for p in parts.values())
    return {"film": plan.get("film"), "total": round(total, 3), "eliminated": bool(errs) or parts["rules"]["eliminated"],
            "errors": errs, "parts": {k: v["score"] for k, v in parts.items()},
            "findings": [f"{k}: {x}" for k, v in parts.items() for x in v["findings"]], "band_pairs": parts["band"].get("pairs", [])}


def pick(cands, ctx, threshold=0.7):
    reps = [score(p, ctx) for p in cands]
    ok = sorted((r for r in reps if not r["eliminated"]), key=lambda r: -r["total"])
    win = ok[0] if ok else None
    return {"winner": next((p for p in cands if win and p.get("film") == win["film"]), None), "report": reps,
            "passes": bool(win and win["total"] >= threshold), "threshold": threshold}


def load_ctx(script=None, channel=None, reference=None):
    import brain_inventory as BI
    import brain_lessons as BL
    import brain_memory as BM
    import brain_text as BT
    return {"lines": BT.script_lines(script) if script else [], "channel_films": BM.films(None, BM.APPROVED),
            "identity": BM.channel_identity(channel) if channel else None, "rules": BM.rules(channel),
            "inventory": BI.load(), "reference": BM.load_reference(reference) if reference else None,
            "lessons": BL.load()}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("plans", nargs="+"); ap.add_argument("--script"); ap.add_argument("--channel"); ap.add_argument("--reference")
    ap.add_argument("--json"); ap.add_argument("--threshold", type=float, default=0.7)
    a = ap.parse_args()
    cands = [BP.load(p) for p in a.plans]
    for c, p in zip(cands, a.plans): c.setdefault("film", p)
    r = pick(cands, load_ctx(a.script, a.channel, a.reference), a.threshold)
    for rep in r["report"]:
        flag = "ELIMINATED" if rep["eliminated"] else f"{rep['total']:.2f}"
        print(f"{rep['film']}: {flag}  " + "  ".join(f"{k} {v:.2f}" for k, v in rep["parts"].items()))
        for x in rep["errors"] + rep["findings"]: print("   -", x)
    w = r["winner"]
    print(f"\nwinner: {w['film'] if w else 'none'}" + ("" if r["passes"] else f"  (below {r['threshold']}: rewrite with the findings above)"))
    if a.json: json.dump(r["report"], open(a.json, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    sys.exit(0 if w else 1)


if __name__ == "__main__":
    main()
