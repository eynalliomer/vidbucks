#!/usr/bin/env python
"""brain_lessons.py - what every finished film taught: patterns that keep ending in approval or in revision.

Every round of a film card (brain_report.py) is a labelled example once its outcome is known:
  approved / published = +1      revised / dropped = -1      pending / superseded = not used
A film without rounds counts once, labelled by its status (approved/published +1, dropped -1).
Features of a round: the plan's (meaning -> layout) pairs, styles, non-cut transitions, beat-length classes, channel and
kits, plus what that round measured: gate check ids that fired and readback mismatch kinds.
Per film, a feature's sign is the sum of its rounds' labels (ties say nothing). A (feature, value) seen in >= 3 distinct
films with >= 75 % of them one sign becomes a lesson: "avoid" (mostly negative) or "prefer" (mostly positive) - and only
when that share beats the share over ALL labelled films by >= 10 points (a style every film used is no lesson about it).
Kit weakness: the same gate check FAIL/WARN in >= 3 films of one kit -> a "kit_weakness" lesson and a gaps.jsonl entry
(once), so the inventory knows the kit needs work.

Lessons are derived, never hand-edited: lessons.json is rewritten from the film cards each run.
  python tools/brain_lessons.py            # print the lessons
  python tools/brain_lessons.py --write    # also write knowledge/memory/lessons.json and record kit gaps
"""
import collections, json, sys

import brain_memory as BM

POS, NEG = {"approved", "published"}, {"revised", "dropped"}
NEUTRAL_TRANSITIONS = {"start", "cut", "act-change", None, "-", ""}
MIN_FILMS, MIN_SHARE, MIN_LIFT = 3, 0.75, 0.10
PLAN_KINDS = ("pair", "style", "transition", "length")       # what a plan alone can show (plan_score.history uses these)


def _len_class(d):
    d = float(d or 0)
    return "short" if d < 2 else "long" if d > 5 else "mid"


def plan_feats(plan):
    out = set()
    for b in (plan or {}).get("beats") or []:
        dv = b.get("device") or {}
        if b.get("meaning") and dv.get("layout"): out.add(("pair", f"{b['meaning']}->{dv['layout']}"))
        if b.get("style"): out.add(("style", b["style"]))
        if dv.get("transition_in") not in NEUTRAL_TRANSITIONS: out.add(("transition", dv["transition_in"]))
        out.add(("length", f"{b.get('meaning') or 'beat'}:{_len_class(b.get('duration_s'))}"))
    return out


def round_feats(rnd):
    out = set()
    for c in ((rnd.get("gates") or {}).get("checks") or []): out.add(("gate", c))
    for b in ((rnd.get("readback") or {}).get("beats") or []):
        if b.get("status") == "mismatch": out.add(("readback", f"{b.get('meaning')}->{b.get('layout')}"))
    return out


def examples(card):
    """[(label, features)] for one film"""
    base = plan_feats(card.get("plan"))
    if card.get("channel"): base.add(("channel", card["channel"]))
    for k in card.get("kits") or []: base.add(("kit", k))
    rs = [r for r in card.get("rounds") or [] if r.get("outcome") in POS | NEG]
    if rs: return [(1 if r["outcome"] in POS else -1, base | round_feats(r)) for r in rs]
    st = card.get("status")
    return [(1, base)] if st in POS else [(-1, base)] if st == "dropped" else []


def mine(cards):
    signs = collections.defaultdict(dict)       # feature -> {film: summed label}
    chans = collections.defaultdict(set); whole = {}
    for c in cards:
        for lab, fs in examples(c):
            whole[c["film"]] = whole.get(c["film"], 0) + lab
            for f in fs:
                signs[f][c["film"]] = signs[f].get(c["film"], 0) + lab
                chans[f].add(c.get("channel"))
    w = [v for v in whole.values() if v]
    base_neg = sum(v < 0 for v in w) / len(w) if w else 0.5
    out = []
    for f, per in signs.items():
        if f[0] in ("channel", "kit"): continue                 # who made it is context, not a choice
        s = [v for v in per.values() if v]
        if len(s) < MIN_FILMS: continue
        neg = sum(v < 0 for v in s) / len(s); pos = 1 - neg
        if max(neg, pos) < MIN_SHARE: continue
        if (neg if neg >= MIN_SHARE else pos) - (base_neg if neg >= MIN_SHARE else 1 - base_neg) < MIN_LIFT: continue
        ch = chans[f] - {None}
        out.append({"kind": "avoid" if neg >= MIN_SHARE else "prefer", "feature": f[0], "value": f[1],
                    "support": len(s), "share": round(max(neg, pos), 2), "films": sorted(per),
                    "scope": {"channel": next(iter(ch)) if len(ch) == 1 else None}})
    out += kit_weakness(cards)
    return sorted(out, key=lambda l: (l["kind"], -l["support"], l["feature"], l["value"]))


def kit_weakness(cards):
    hits = collections.defaultdict(set)          # (kit, check) -> films
    for c in cards:
        checks = {x for r in c.get("rounds") or [] for x in ((r.get("gates") or {}).get("checks") or [])}
        for k in c.get("kits") or []:
            for x in checks: hits[(k, x)].add(c["film"])
    return [{"kind": "kit_weakness", "feature": "kit", "value": k, "check": x, "support": len(fs), "share": 1.0,
             "films": sorted(fs), "scope": {"kit": k}} for (k, x), fs in sorted(hits.items()) if len(fs) >= MIN_FILMS]


def record_gaps(lessons):
    import brain_inventory as BI
    have = {(g.get("meaning"), g.get("wanted")) for g in BI.gaps()}
    new = []
    for l in lessons:
        if l["kind"] != "kit_weakness": continue
        key = (f"kit:{l['value']}", l["check"])
        if key in have: continue
        new.append(BI.gap(l["films"][-1], key[0], key[1], f"gate {l['check']} fired in {l['support']} films of this kit"))
        have.add(key)
    return new


def load():
    p = BM.root() / "lessons.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []


def build(write=False):
    ls = mine(BM.films())
    if write:
        BM.guard("lessons --write")
        (BM.root() / "lessons.json").write_text(json.dumps(ls, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        record_gaps(ls)
    return ls


def main():
    ls = build("--write" in sys.argv)
    for l in ls:
        extra = f" check {l['check']}" if l.get("check") else ""
        print(f"{l['kind']:12} {l['feature']}={l['value']}{extra}  ({l['support']} films, {l['share']:.0%}) scope {l['scope']}")
    print(f"{len(ls)} lesson(s)")


if __name__ == "__main__":
    BM.cli(main)
