#!/usr/bin/env python
"""user_profile.py - what this user has already told Vidbucks, so they never have to say it twice.

Lives in the PRIVATE memory (<memory>/profile.json); the public demo memory refuses writes. One entry = one wish:
  {"id", "field", "value", "quote": "the user's own words", "date", "source", "scope", "status", "why"}
field   a card field, or a part of one when wishes stand side by side: sound, voice, visuals.variety, script.language ...
scope   all | channel:<id> | job:<job>      the narrower scope wins, then the newer entry
status  active    the user said it as a standing wish (a literal quote is required)
        proposed  the assistant's own reading; NEVER used until the user confirms it
        retired   replaced or withdrawn; kept as history (an old card can still be explained)
A wish for one film only does not belong here: it is part of that request.
"channels": {"<id>": {"aliases": [...], "language", "about", "source"}} are facts about the user's channels, so that a request
naming one of them ("a new one for ...") is understood.

  python tools/user_profile.py list [--all]
  python tools/user_profile.py add     --field sound --value "few effects, quiet" --quote "..." [--scope channel:x] [--date YYYY-MM-DD] [--source chat]
  python tools/user_profile.py propose --field delivery --value "..." --why "what it was read from" [--quote "..."] [--scope ...]
  python tools/user_profile.py confirm <id> --quote "the user's yes"
  python tools/user_profile.py retire  <id> --why "..." [--date YYYY-MM-DD]
  python tools/user_profile.py resolve [--channel x] [--job make_video] [--as-of YYYY-MM-DD]
  python tools/user_profile.py channel <id> --aliases "a,b" [--language en] [--about "..."] --source "where this is known from"
"""
import argparse, json, pathlib, re, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import brain_memory as M

EMPTY = {"_help": "standing wishes of the user; written only by core/tools/user_profile.py", "entries": [], "channels": {}}
SCOPE = re.compile(r"^(all|channel:[\w.-]+|job:[\w-]+)$")
DATE = re.compile(r"^\d{4}-\d\d-\d\d$")


class ProfileError(ValueError):
    pass


def path(): return M.root() / "profile.json"
def load():
    p = path(); d = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    return {**json.loads(json.dumps(EMPTY)), **d}
def save(d):
    M.guard("profile"); path().write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def _find(d, i):
    for e in d["entries"]:
        if e["id"] == i: return e
    raise ProfileError(f"no profile entry {i!r}")


def _new(d, field, value, scope, date, source, **more):
    if not field or not str(value).strip(): raise ProfileError("field and value are required")
    if not SCOPE.match(scope): raise ProfileError(f"scope {scope!r}: use all, channel:<id> or job:<job>")
    if not DATE.match(date): raise ProfileError(f"date {date!r}: use YYYY-MM-DD")
    n = max([int(e["id"][1:]) for e in d["entries"]] or [0]) + 1
    e = {"id": f"p{n:03d}", "field": field, "value": value, "quote": more.pop("quote", None), "date": date, "source": source, "scope": scope, **more}
    d["entries"].append(e); return e


def _activate(d, e, date):
    """the newer wish replaces an older active one on the same field and scope; the older stays as history"""
    for o in d["entries"]:
        if o is not e and o["status"] == "active" and (o["field"], o["scope"]) == (e["field"], e["scope"]):
            older, newer = (o, e) if o["date"] <= date else (e, o)
            older.update(status="retired", retired=newer.get("confirmed") or newer["date"], why=f"replaced by {newer['id']}")


def add(field, value, quote, scope="all", date=None, source="chat"):
    """a wish the user stated; without their words it can only be proposed"""
    if not (quote or "").strip(): raise ProfileError("an active entry needs the user's own words (--quote); use propose for a reading of yours")
    d = load(); date = date or M._today(); e = _new(d, field, value, scope, date, source, quote=quote, status="active")
    _activate(d, e, date); save(d); return e


def propose(field, value, why, scope="all", date=None, source="assistant", quote=None):
    if not (why or "").strip(): raise ProfileError("a proposal says what it was read from (--why)")
    d = load(); e = _new(d, field, value, scope, date or M._today(), source, quote=quote, status="proposed", why=why); save(d); return e


def confirm(i, quote, date=None):
    if not (quote or "").strip(): raise ProfileError("only the user confirms: give their words (--quote)")
    d = load(); e = _find(d, i)
    if e["status"] != "proposed": raise ProfileError(f"{i} is {e['status']}, not proposed")
    e.update(status="active", confirmed=date or M._today(), confirmed_quote=quote); _activate(d, e, e["confirmed"]); save(d); return e


def retire(i, why, date=None):
    if not (why or "").strip(): raise ProfileError("say why (--why)")
    d = load(); e = _find(d, i); e.update(status="retired", retired=date or M._today(), why=why); save(d); return e


def in_effect(e, as_of=None):
    """was this entry a standing wish on that day? (proposals never are)"""
    start = e.get("confirmed") or e["date"]
    if as_of and start > as_of: return False
    if e["status"] == "active": return True
    if e["status"] != "retired" or not as_of: return False
    was_active = bool(e.get("confirmed")) or bool(e.get("quote")) and e.get("source") != "assistant"
    return was_active and as_of < (e.get("retired") or start)


def resolve(channel=None, job=None, as_of=None, d=None):
    """{field: entry}: one wish per field; narrower scope first, then the newer one"""
    rank = {"all": 0, f"job:{job}": 1, f"channel:{channel}": 2}; best = {}
    for e in (d or load())["entries"]:
        if e["scope"] not in rank or not in_effect(e, as_of): continue
        k = (rank[e["scope"]], e.get("confirmed") or e["date"], e["id"]); o = best.get(e["field"])
        if o is None or k > o[0]: best[e["field"]] = (k, e)
    return {f: e for f, (_, e) in sorted(best.items())}


def channel_of(text, d=None):
    """the user's channel a request names, or None (an alias counts only as a whole word)"""
    t = " " + re.sub(r"[^\w]+", " ", text.lower()) + " "
    hits = {c for c, x in (d or load())["channels"].items() for a in [c, *x.get("aliases", [])]
            if " " + re.sub(r"[^\w]+", " ", a.lower()).strip() + " " in t}
    return hits.pop() if len(hits) == 1 else None


def set_channel(cid, aliases=(), source=None, **facts):
    if not source: raise ProfileError("say where this is known from (--source)")
    d = load(); d["channels"][cid] = {**d["channels"].get(cid, {}), "aliases": list(aliases), **{k: v for k, v in facts.items() if v}, "source": source}
    save(d); return d["channels"][cid]


def line(e): return f"{e['id']} {e['status']:8} {e['scope']:28} {e['field']}: {e['value']}" + (f'  <- "{e["quote"]}" ({e["date"]})' if e.get("quote") else f"  ({e['date']}; {e.get('why', '')})")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sp = ap.add_subparsers(dest="cmd", required=True)
    def P(n, pos=None, req=(), opt=()):
        p = sp.add_parser(n)
        if pos: p.add_argument(pos)
        for f in req: p.add_argument("--" + f, required=True)
        for f in opt: p.add_argument("--" + f)
        return p
    P("list").add_argument("--all", action="store_true")
    P("add", None, ("field", "value", "quote"), ("scope", "date", "source")); P("propose", None, ("field", "value", "why"), ("scope", "date", "quote"))
    P("confirm", "id", ("quote",), ("date",)); P("retire", "id", ("why",), ("date",)); P("resolve", None, (), ("channel", "job", "as-of"))
    P("channel", "id", ("source",), ("aliases", "language", "about"))
    a = ap.parse_args(); o = {k: v for k, v in vars(a).items() if v is not None and k not in ("cmd", "id")}
    try:
        if a.cmd == "list":
            for e in load()["entries"]:
                if a.all or e["status"] != "retired": print(line(e))
        elif a.cmd == "resolve":
            for f, e in resolve(a.channel, a.job, a.as_of).items(): print(line(e))
        elif a.cmd == "channel": print(json.dumps(set_channel(a.id, [x.strip() for x in (a.aliases or "").split(",") if x.strip()], a.source, language=a.language, about=a.about), ensure_ascii=False))
        elif a.cmd in ("add", "propose"): print(line({"add": add, "propose": propose}[a.cmd](**o)))
        else: print(line({"confirm": confirm, "retire": retire}[a.cmd](a.id, **o)))
    except ProfileError as e: sys.exit(f"refused: {e}")


if __name__ == "__main__":
    M.cli(main)
