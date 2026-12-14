#!/usr/bin/env python
"""brain_plan.py - the edit plan format of the director brain, and the periodicity measure both the plan scorer and the
render rhythm check use.

An edit plan (edit_plan.json) is what the brain decides before anything is built: for each BEAT (one or more script
lines) what the line means, how it is shown (layout, entrance, transition in, camera, motion), in which style, for how
long and why. Format:
  {"film", "channel", "mode": "reference|original|blend", "reference": "<slug>|null",
   "beats": [{"lines": [ids], "meaning", "device": {"layout", "shot_type", "entrance", "transition_in", "camera", "motion",
              "card"}, "style", "duration_s", "why"}], "identity_keep": [...], "notes"}

  python tools/brain_plan.py validate <edit_plan.json>      # errors, exit 1 when invalid
  python tools/brain_plan.py events <edit_plan.json>        # the signature timeline and its periodicity
"""
import json, sys

MODES = ("reference", "original", "blend")
DEVICE_KEYS = ("layout", "shot_type", "entrance", "transition_in", "camera", "motion")
SIG_KEYS = ("layout", "entrance", "transition_in", "camera")      # what the eye reads as "the same edit move"


def load(path):
    return json.load(open(path, encoding="utf-8"))


def validate(plan):
    errs = []
    if plan.get("mode") not in MODES: errs.append(f"mode must be one of {MODES}")
    if plan.get("mode") in ("reference", "blend") and not plan.get("reference"): errs.append("mode reference/blend needs a reference slug")
    beats = plan.get("beats") or []
    if not beats: errs.append("no beats")
    for i, b in enumerate(beats, 1):
        if not b.get("lines"): errs.append(f"beat {i}: no lines")
        if not b.get("meaning"): errs.append(f"beat {i}: no meaning")
        if not (b.get("device") or {}).get("layout"): errs.append(f"beat {i}: device.layout missing")
        if not b.get("style"): errs.append(f"beat {i}: no style")
        try:
            if float(b.get("duration_s", 0)) <= 0: errs.append(f"beat {i}: duration_s must be > 0")
        except (TypeError, ValueError):
            errs.append(f"beat {i}: duration_s is not a number")
    return errs


def signature(beat):
    d = beat.get("device") or {}
    return "|".join(str(d.get(k) or "-") for k in SIG_KEYS)


def events(plan):
    """[(start_s, signature)] per beat"""
    t, out = 0.0, []
    for b in plan.get("beats") or []:
        out.append((t, signature(b)))
        t += float(b.get("duration_s") or 0)
    return out


def periodicity(events, total_s, lags=(4.0, 16.0), step=0.5, tol=0.6):
    """How strongly the edit repeats itself in time. For each lag L in [4, 16] s: the share of events whose signature
    equals the signature of the event found near t + L (within tol). peak = the best share (over lags with >= 5 pairs);
    1.0 = a pattern that comes back exactly every L seconds, ~1/k for k signatures in random order.
    -> {"peak", "period_s", "pairs"}"""
    ev = sorted(events)
    if len(ev) < 6: return {"peak": 0.0, "period_s": None, "pairs": 0}
    times = [t for t, _ in ev]
    best = (0.0, None, 0)
    L = lags[0]
    while L <= lags[1] + 1e-9:
        same = pairs = 0
        for t, s in ev:
            if t + L > total_s: break
            j = min(range(len(times)), key=lambda k: abs(times[k] - (t + L)))
            if abs(times[j] - (t + L)) <= tol:
                pairs += 1; same += ev[j][1] == s
        if pairs >= 5 and same / pairs > best[0]: best = (same / pairs, L, pairs)
        L += step
    return {"peak": round(best[0], 3), "period_s": best[1], "pairs": best[2]}


def main():
    if len(sys.argv) < 3: sys.exit(__doc__)
    p = load(sys.argv[2])
    if sys.argv[1] == "validate":
        e = validate(p)
        for x in e: print("ERROR", x)
        print(f"plan: {len(p.get('beats') or [])} beats, {len(e)} error(s)"); sys.exit(1 if e else 0)
    if sys.argv[1] == "events":
        ev = events(p); tot = sum(float(b.get("duration_s") or 0) for b in p.get("beats") or [])
        for t, s in ev: print(f"{t:7.2f}  {s}")
        print("periodicity:", periodicity(ev, tot))


if __name__ == "__main__":
    main()
