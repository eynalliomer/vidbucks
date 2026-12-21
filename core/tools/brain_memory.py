#!/usr/bin/env python
"""brain_memory.py - the director brain's edit memory: what was made, how, for which channel, and what the user approved.

Where the memory lives (first that is set):
  1. VIDBUCKS_MEMORY=<folder>
  2. "memory" in .vidbucks/config.json (per machine, git-ignored): node bin/vidbucks.mjs config set memory ../vidbucks-memory
     (a relative path is read from the repository root)
  3. knowledge/memory/ in this repository: the PUBLIC DEMO memory. Writing to it is refused unless VIDBUCKS_MEMORY_DEMO=1,
     because a film card holds the script, the plan, the user's notes and approvals - keep your own in a private folder or
     repository (see knowledge/memory/README.md). Reading it is always allowed.
Plain JSON, no media:
  films/<film>.json        film card: input, lines + meanings, the edit plan (beats with devices), kits, gates, revisions,
                           rounds (one per render, brain_report.py; outcome pending until the film's fate is known:
                           approved / published / revised / superseded / dropped), status draft|approved|published|dropped
  references/<slug>.json   reference edit DNA (brain_backfill.dna_from_fingerprint)
  cases/<film>.json        written when a film is approved: input -> plan -> why (+ before/note/after of revisions)
  channels/<channel>.json  channel identity from its approved films (styles, hook layout, entrances, cameras, beat tempo)
  rules.jsonl              append-only events; rules() folds them: a note on a film that is then APPROVED is a soft rule,
                           a second film with the same note makes it hard, a REJECTED revision is an "avoid" rule
Success = approval by the user (Omer or whoever uses Vidbucks); nothing else counts as positive evidence.

  python tools/brain_memory.py add-film <card.json>
  python tools/brain_memory.py approve <film> --by <who>
  python tools/brain_memory.py revise <film> --note "..." --outcome approved|rejected|pending [--scope all|channel|genre|style]
  python tools/brain_memory.py query [--channel X] [--script videos/x/script.txt] [--k 8]
  python tools/brain_memory.py drop <film> --why "..."     |  publish <film>
  python tools/brain_memory.py identity <channel>
  python tools/brain_memory.py rules [--channel X]
"""
import argparse, datetime, hashlib, json, os, pathlib, re, statistics, sys
from collections import Counter

ROOT = pathlib.Path(__file__).resolve().parent.parent.parent
APPROVED = ("approved", "published")


DEMO = ROOT / "knowledge" / "memory"


def _configured():
    if os.environ.get("VIDBUCKS_MEMORY"): return pathlib.Path(os.environ["VIDBUCKS_MEMORY"])
    try: m = json.loads((ROOT / ".vidbucks" / "config.json").read_text(encoding="utf-8")).get("memory")
    except (OSError, ValueError): m = None
    if m:
        p = pathlib.Path(os.path.expanduser(m))
        return p if p.is_absolute() else (ROOT / p).resolve()
    return None


def root():
    r = _configured() or DEMO
    for d in ("films", "references", "cases", "channels"): (r / d).mkdir(parents=True, exist_ok=True)
    return r


def is_demo():
    return root().resolve() == DEMO.resolve()


class PublicMemory(RuntimeError):
    pass


def guard(what="write"):
    """refuse to write private evidence into the public demo memory"""
    if is_demo() and os.environ.get("VIDBUCKS_MEMORY_DEMO") != "1":
        raise PublicMemory(f"{what}: no private memory is set, and knowledge/memory/ is the PUBLIC demo memory of an open "
                           "repository. Set your own folder once: node bin/vidbucks.mjs config set memory ../vidbucks-memory "
                           "(or VIDBUCKS_MEMORY=<folder>). To edit the demo on purpose: VIDBUCKS_MEMORY_DEMO=1.")


def _today(): return datetime.date.today().isoformat()
def cli(fn):
    """run a tool's main(); a refused write prints its reason instead of a traceback"""
    try: fn()
    except PublicMemory as e: print(f"refused: {e}", file=sys.stderr); sys.exit(2)


def _write(p, obj): guard(f"write {p.name}"); p.write_text(json.dumps(obj, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
def _read(p): return json.loads(p.read_text(encoding="utf-8"))
def _slug(s): return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:60] or "x"


# ------------------------------------------------------------------ films and references
def save_film(card):
    card = dict(card); card.setdefault("status", "draft"); card.setdefault("revisions", []); card["updated"] = _today()
    _write(root() / "films" / f"{_slug(card['film'])}.json", card); return card


def load_film(name): return _read(root() / "films" / f"{_slug(name)}.json")


def films(channel=None, status=None):
    out = [_read(p) for p in sorted((root() / "films").glob("*.json"))]
    return [c for c in out if (channel is None or c.get("channel") == channel) and (status is None or c.get("status") in status)]


def save_reference(dna): _write(root() / "references" / f"{_slug(dna['slug'])}.json", dna); return dna
def load_reference(slug): return _read(root() / "references" / f"{_slug(slug)}.json")


# ------------------------------------------------------------------ rounds: every render leaves evidence (brain_report.py)
def add_round(film, rnd):
    """append a measured round to the film card; outcome stays pending until the film's fate is known"""
    c = load_film(film); rs = c.setdefault("rounds", [])
    rnd = dict(rnd); rnd["round"] = len(rs) + 1; rnd.setdefault("date", _today()); rnd["outcome"] = "pending"; rnd.setdefault("kept", True)
    rs.append(rnd); save_film(c); return rnd


def _stamp(c, kept_to, other_to):
    """pending rounds get their outcome: the last kept round -> kept_to, every other pending round -> other_to"""
    rs = c.get("rounds") or []
    pend = [r for r in rs if r.get("outcome") == "pending"]
    last_kept = next((r for r in reversed(pend) if r.get("kept", True)), None)
    for r in pend: r["outcome"] = kept_to if r is last_kept else other_to


def drop(film, why=""):
    c = load_film(film); c["status"] = "dropped"; c["dropped_why"] = why; _stamp(c, "dropped", "dropped"); save_film(c); return c


def publish(film):
    c = load_film(film); c["status"] = "published"; c["published_on"] = _today()
    for r in c.get("rounds") or []:
        if r.get("outcome") == "approved": r["outcome"] = "published"
    _stamp(c, "published", "superseded"); save_film(c); return c


# ------------------------------------------------------------------ approval -> case + channel identity
def approve(film, by):
    c = load_film(film); c["status"] = "approved"; c["approved_by"] = by; c["approved_on"] = _today(); _stamp(c, "approved", "superseded"); save_film(c)
    case = {"film": c["film"], "channel": c.get("channel"), "input": c.get("input"), "lines": c.get("lines"), "plan": c.get("plan"),
            "why": [b.get("why") for b in (c.get("plan") or {}).get("beats", []) if b.get("why")],
            "revisions": [r for r in c.get("revisions", []) if r.get("outcome") == "approved"], "approved_by": by}
    _write(root() / "cases" / f"{_slug(c['film'])}.json", case)
    if c.get("channel"): refresh_identity(c["channel"])
    return c


def _style_family(style):
    p = ROOT / "core" / "styles" / "specs" / f"{style}.json"
    try: return _read(p).get("family")
    except (OSError, ValueError): return None


def refresh_identity(channel):
    fs = films(channel, APPROVED)
    beats = [b for f in fs for b in (f.get("plan") or {}).get("beats", [])]
    durs = sorted(float(b.get("duration_s") or 0) for b in beats if b.get("duration_s"))
    hooks = Counter(((f.get("plan") or {}).get("beats") or [{}])[0].get("device", {}).get("layout") for f in fs)
    styles = Counter(b.get("style") for b in beats if b.get("style"))
    ident = {"channel": channel, "films": [f["film"] for f in fs], "updated": _today(),
             "styles": [s for s, _ in styles.most_common(6)],
             "families": [f for f, _ in Counter(_style_family(s) for s in styles.elements() if _style_family(s)).most_common(3)],
             "hook_layouts": [h for h, _ in hooks.most_common(3) if h],
             "entrances": [e for e, _ in Counter(b.get("device", {}).get("entrance") for b in beats).most_common(4) if e],
             "cameras": [e for e, _ in Counter(b.get("device", {}).get("camera") for b in beats).most_common(4) if e],
             "beat_s": [round(durs[len(durs) // 4], 2), round(durs[(3 * len(durs)) // 4], 2)] if len(durs) >= 4 else None}
    _write(root() / "channels" / f"{_slug(channel)}.json", ident); return ident


def channel_identity(channel):
    p = root() / "channels" / f"{_slug(channel)}.json"
    return _read(p) if p.exists() else refresh_identity(channel)


# ------------------------------------------------------------------ revisions -> rules (event log)
def _norm(note): return " ".join(re.findall(r"[a-zçğıöşü0-9]+", note.replace("I", "ı").replace("İ", "i").lower()))


def _rule_id(note):
    n = _norm(note); return "-".join(n.split()[:5])[:40] + "-" + hashlib.sha1(n.encode()).hexdigest()[:6]


def _same(a, b):
    A, B = set(_norm(a).split()), set(_norm(b).split())
    return bool(A and B) and len(A & B) / len(A | B) >= 0.6


def _events():
    p = root() / "rules.jsonl"
    if not p.exists(): return []
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def revise(film, note, outcome="pending", scope=None, channel=None, scope_value=None):
    """record a revision on the film card; an approved or rejected outcome becomes rule evidence. -> the rule or None"""
    c = load_film(film)
    c.setdefault("revisions", []).append({"date": _today(), "note": note, "outcome": outcome})
    for r in c.get("rounds") or []:                       # the rounds the user asked to change were not the final film
        if r.get("outcome") == "pending": r["outcome"] = "revised"; r.setdefault("revision_notes", []).append(note)
    save_film(c)
    if outcome not in ("approved", "rejected"): return None
    channel = channel or c.get("channel")
    scope = scope or ("channel" if channel else "all")
    existing = next((r for r in rules() if _same(r["text"], note)), None)
    rid = existing["id"] if existing else _rule_id(note)
    ev = {"event": "evidence", "rule": rid, "text": note, "outcome": outcome, "film": c["film"], "date": _today(),
          "scope": scope, "scope_value": scope_value or (channel if scope == "channel" else None)}
    guard("revise")
    with open(root() / "rules.jsonl", "a", encoding="utf-8") as f: f.write(json.dumps(ev, ensure_ascii=False) + "\n")
    return next(r for r in rules() if r["id"] == rid)


def rules(scope_value=None):
    """fold the event log: approved evidence on 1 film = soft, on 2+ films = hard; rejected only = avoid"""
    by = {}
    for e in _events():
        r = by.setdefault(e["rule"], {"id": e["rule"], "text": e["text"], "scope": e["scope"], "scope_value": e.get("scope_value"), "evidence": []})
        r["evidence"].append({"film": e["film"], "outcome": e["outcome"], "date": e["date"]})
    out = []
    for r in by.values():
        ok = {x["film"] for x in r["evidence"] if x["outcome"] == "approved"}
        r["strength"] = "hard" if len(ok) >= 2 else "soft" if ok else "avoid"
        if scope_value is None or r["scope"] == "all" or r.get("scope_value") == scope_value: out.append(r)
    return out


# ------------------------------------------------------------------ retrieval
def query(channel=None, script=None, k=8):
    """approved films nearest to the input: same channel first, then by content similarity of the script"""
    import brain_text as BT
    cand = films(None, APPROVED)
    tv = BT.content_vector(script) if script else None
    def key(c):
        same = c.get("channel") == channel
        sim = BT.content_sim(tv, BT.content_vector([l["text"] for l in c.get("lines") or []])) if tv else 0.0
        return (not same, -sim)
    return sorted(cand, key=key)[:k]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["add-film", "approve", "revise", "query", "identity", "rules", "drop", "publish"]); ap.add_argument("arg", nargs="?")
    ap.add_argument("--by"); ap.add_argument("--note"); ap.add_argument("--why", default=""); ap.add_argument("--outcome", default="pending"); ap.add_argument("--scope")
    ap.add_argument("--channel"); ap.add_argument("--script"); ap.add_argument("--k", type=int, default=8)
    a = ap.parse_args()
    if a.cmd in ("add-film", "approve", "revise", "drop", "publish"): guard(a.cmd)
    if a.cmd == "add-film": print(save_film(_read(pathlib.Path(a.arg)))["film"])
    elif a.cmd == "approve":
        if not a.by: sys.exit("--by <who> is required: approval is the user's")
        print(json.dumps({k: v for k, v in approve(a.arg, a.by).items() if k in ("film", "status", "approved_by")}, ensure_ascii=False))
    elif a.cmd == "revise": print(json.dumps(revise(a.arg, a.note, a.outcome, a.scope, a.channel), ensure_ascii=False, indent=1))
    elif a.cmd == "query":
        import brain_text as BT
        lines = BT.script_lines(a.script) if a.script else None
        for c in query(a.channel, lines, a.k): print(c["film"], c.get("channel"), c.get("status"))
    elif a.cmd == "drop": print(drop(a.arg, a.why)["status"])
    elif a.cmd == "publish": print(publish(a.arg)["status"])
    elif a.cmd == "identity": print(json.dumps(channel_identity(a.arg), ensure_ascii=False, indent=1))
    elif a.cmd == "rules":
        for r in rules(a.channel): print(f"{r['strength']:5s} {r['scope']:7s} {r['text']}")


if __name__ == "__main__":
    cli(main)
