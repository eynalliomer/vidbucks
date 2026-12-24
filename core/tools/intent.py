#!/usr/bin/env python
"""intent.py - the intent card: a short request -> a plan the user approves once -> a build that runs without stopping.
The agent writes the card (skill vidbucks-intent), this tool checks it: where every value comes from, that nobody's words are
invented, that the user's standing wishes are honoured, that money, accounts and publishing are never guessed.

videos/<film>/intent.json:
  {"film", "created": "YYYY-MM-DD", "ui": "tr|en", "messages": ["the request, verbatim", "later words of the user", ...],
   "job": make_video | edit_footage | analyse | write_text_or_prompt | advice | discuss_first, "channel": "<id>" | null,
   "understood": "one sentence in the user's language", "steps": ["what will be done, in order", ...],
   "fields": {"<field>": {"value", "source", "evidence", "if_wrong": "cheap|rework", "wishes": ["p003"], "overrides": {"p004": "words"}}},
   "question": null | {"field", "text", "why"}, "time": null | "measured or typical time of such a job", "approval": null}
source     evidence
  said       words copied literally from "messages"
  profile    the id of a standing wish in effect (user_profile.py)
  channel    what is known of the user's channel (profile "channels" or its approved films)
  history    a film id in the memory
  measured   a reference slug in <memory>/references or a measured folder
  guess      why this is the likely reading
"value" says only what its evidence carries; what you add yourself goes into "added" and is shown as yours.
style_reference also has "basis": "measured:<slug>" | "measure_first" | "unmeasured: <why>" | "none"

  python tools/intent.py context  --request "..." [--channel x] [--job make_video] [--as-of YYYY-MM-DD]   # what is already known
  python tools/intent.py check    <card>                     # exit 1 with the reasons
  python tools/intent.py show     <card>                     # the plan, ready to paste to the user
  python tools/intent.py approve  <card> --words "the user's yes"        # or --skip-words "words of the request that skip approval"
  python tools/intent.py set      <card> <field> --value .. --source .. --evidence .. [--if-wrong ..] [--words "new user message"]
  python tools/intent.py keep     <card> <field>             # looked at again after a change: still right
  python tools/intent.py ready    <card>                     # exit 1 unless approved and unchanged since
  python tools/intent.py decision-card <card> <out.json>     # fills the long-form decision card"""
import argparse, hashlib, json, pathlib, re, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import brain_memory as M
import user_profile as P

CORE = pathlib.Path(__file__).resolve().parents[1]
JOBS = {"make_video": ["deliverable", "topic", "audience", "language", "duration_s", "aspect", "style_reference", "renderer", "voice", "sound", "visuals", "paid_tools"],
        "edit_footage": ["deliverable", "language", "duration_s", "aspect", "sound", "paid_tools"],
        "analyse": ["deliverable", "topic", "paid_tools"], "write_text_or_prompt": ["deliverable", "topic", "language", "paid_tools"],
        "advice": ["deliverable"], "discuss_first": ["deliverable"]}
SOURCES = ("said", "profile", "channel", "history", "measured", "guess")
MONEY = {"paid_tools": "none", "accounts": "none", "publishing": "none"}      # anything else needs the user's words
DEPENDS = {"topic": ["deliverable", "audience", "visuals"], "channel": ["language", "audience", "duration_s", "aspect", "voice", "style_reference"],
           "style_reference": ["visuals", "sound", "renderer"], "language": ["voice", "audience"], "audience": ["language", "voice"], "renderer": ["visuals"]}
REDO = {"topic": "everything from the script on", "language": "script, voice, timing, render", "duration_s": "script, voice, timing, render",
        "voice": "voice, timing, render", "sound": "sound mix only", "visuals": "scenes and render", "renderer": "scenes and render",
        "style_reference": "look, scenes, render", "aspect": "layout and render", "audience": "script and look"}
SKIP = re.compile(r"sormadan|bana sorma|soru sorma|sen hallet|onay beklem|direkt (yap|başla)|don'?t ask|without asking|just (do|make) it", re.I)
LABEL = {"tr": dict(deliverable="Teslim", topic="Konu", goal="Amaç", audience="İzleyici", language="Dil", duration_s="Süre", aspect="Biçim", style_reference="Tarz örneği",
                    renderer="Araçlar", voice="Anlatım sesi", sound="Efekt ve müzik", visuals="Görüntü", paid_tools="Ücretli araç", accounts="Hesap", publishing="Yayın", delivery="Teslim şekli"),
         "en": dict(deliverable="Delivery", topic="Topic", goal="Goal", audience="Audience", language="Language", duration_s="Length", aspect="Format", style_reference="Style reference",
                    renderer="Tools", voice="Narration", sound="Effects and music", visuals="Picture", paid_tools="Paid tools", accounts="Accounts", publishing="Publishing", delivery="Handover")}
TEXT = {"tr": dict(understood="Anladığım", will="Yapacağım", plan="Plan", guess="Tahminlerim (yanlışsa söyle)", cost="Maliyet", free="Ücretli araç yok.", time="İş ne kadar sürer", notime="ölçülmüş benzer iş yok, tahmin vermiyorum",
                   ask="Tek sorum", ok="Onaylıyor musun? \"Başla\" demen yeter; sonra durmadan çalışırım.", stop="Yalnız para, hesap ya da yayın gerekirse veya plan tutmazsa dururum.", sec="sn", min="dk",
                   src=dict(said="sen söyledin", profile="kalıcı isteğin", channel="kanal bilgisi", history="önceki film", measured="ölçüldü", guess="tahmin"),
                   first="önce ölçeceğim", known="ölçüsü hafızada", why="Neden", added="eklediğim", unmeasured="ölçülemedi", rework="yanlışsa baştan yapılır"),
        "en": dict(understood="What I understood", will="What I will do", plan="Plan", guess="My guesses (correct me)", cost="Cost", free="No paid tools.", time="How long the work takes", notime="no measured job like this, so no estimate",
                   ask="My one question", ok="Do you approve? \"Go\" is enough; after that I work without stopping.", stop="I stop only for money, accounts, publishing, or when the plan breaks.", sec="s", min="min",
                   src=dict(said="you said it", profile="your standing wish", channel="known channel", history="earlier film", measured="measured", guess="guess"),
                   first="measured first", known="already measured", why="Why", added="added by me", unmeasured="could not be measured", rework="wrong means a rebuild")}


class IntentError(ValueError):
    pass


def fold(s): return " ".join(str(s).replace("İ", "i").replace("I", "ı").lower().replace("ı", "i").split())
def load(p): return json.loads(pathlib.Path(p).read_text(encoding="utf-8"))
def save(p, c): pathlib.Path(p).write_text(json.dumps(c, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
def digest(c): return hashlib.sha1(json.dumps({k: v for k, v in c.items() if k not in ("approval", "history")}, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:12]
def quoted(c, words): return bool(fold(words)) and any(fold(words) in fold(m) for m in c.get("messages") or [])


# ------------------------------------------------------------------ what is already known
def context(request, channel=None, job=None, as_of=None):
    prof = P.load(); ch = channel or P.channel_of(request, prof); wishes = P.resolve(ch, job, as_of, prof)
    films = [f for f in M.films() if not as_of or f.get("updated", "") <= as_of]
    refs = sorted(p.stem for p in (M.root() / "references").glob("*.json"))
    return {"private_memory": not M.is_demo(), "channel": ch, "channels": prof["channels"],
            "identity": M._read(M.root() / "channels" / f"{ch}.json") if ch and (M.root() / "channels" / f"{ch}.json").exists() else None,
            "wishes": {f: {k: e.get(k) for k in ("id", "value", "quote", "date", "scope")} for f, e in wishes.items()},
            "not_confirmed": [P.line(e) for e in prof["entries"] if e["status"] == "proposed"],
            "films": [{"film": f["film"], "channel": f.get("channel"), "status": f.get("status"), "topic": (f.get("input") or {}).get("topic")} for f in films if not ch or f.get("channel") == ch][-12:],
            "references_measured": refs, "references_named": [r for r in refs if re.search(rf"\b{re.escape(r.replace('-', ' '))}", request.lower().replace("-", " "))]}


# ------------------------------------------------------------------ checks
def _known(c, name, f, wishes, prof):
    """why the evidence of one field does not hold, or None"""
    s, ev = f.get("source"), f.get("evidence")
    if s not in SOURCES: return f"source must be one of {', '.join(SOURCES)}"
    if not str(ev or "").strip(): return f"source {s} needs evidence"
    if s == "said" and not quoted(c, ev): return f"the user never wrote {ev!r}"
    if s == "profile" and ev not in {e["id"] for e in prof["entries"] if e in wishes}: return f"{ev} is not a standing wish in effect on {c.get('created')} for this channel and job"
    if s == "channel" and not (c.get("channel") and (c["channel"] in prof["channels"] or (M.root() / "channels" / f"{c['channel']}.json").exists())): return "the card names no known channel"
    if s == "history" and not (M.root() / "films" / f"{ev}.json").exists(): return f"no film {ev!r} in the memory"
    if s == "measured" and not ((M.root() / "references" / f"{ev}.json").exists() or pathlib.Path(ev).exists()): return f"no measurement {ev!r}"
    return None


def problems(c):
    out = []; job = c.get("job"); F = c.get("fields") or {}
    if job not in JOBS: return [f"job must be one of {', '.join(JOBS)}"]
    if not c.get("messages"): return ["messages: the request itself is missing"]
    if not re.fullmatch(r"\d{4}-\d\d-\d\d", c.get("created", "")): out.append("created: use YYYY-MM-DD")
    if not (c.get("understood") or "").strip(): out.append("understood: one sentence in the user's language is missing")
    if not c.get("steps"): out.append("steps: say what will be done, in order")
    prof = P.load(); wishes = list(P.resolve(c.get("channel"), job, c.get("created"), prof).values())
    for n in JOBS[job]:
        if n not in F: out.append(f"{n}: missing")
    for n, f in F.items():
        if n not in LABEL["en"]: out.append(f"{n}: not a field of the card"); continue
        if f.get("value") in (None, "", []): out.append(f"{n}: empty value")
        w = _known(c, n, f, wishes, prof)
        if w: out.append(f"{n}: {w}")
        if f.get("source") == "guess" and f.get("if_wrong") not in ("cheap", "rework"): out.append(f"{n}: a guess says what it costs when wrong (if_wrong: cheap | rework)")
        if n in MONEY and f.get("value") != MONEY[n] and f.get("source") != "said": out.append(f"{n}: only the user's own words can allow this; the default is {MONEY[n]!r}")
        if f.get("recheck"): out.append(f"{n}: depends on {f['recheck']}, which changed; set it again or `keep` it")
        named = {f.get("evidence") if f.get("source") == "profile" else None, *(f.get("wishes") or [])}
        for e in wishes:
            if e["field"].split(".")[0] != n or e["id"] in named: continue
            o = (f.get("overrides") or {}).get(e["id"])
            if o and quoted(c, o): continue
            out.append(f"{n}: the standing wish {e['id']} ({e['value']}) is neither honoured (wishes) nor overridden by words of this request (overrides)")
    s = F.get("style_reference")
    if s and fold(s.get("value")) not in ("none", "yok"):
        b = str(s.get("basis") or "")
        if b.startswith("measured:"):
            if not (M.root() / "references" / f"{b[9:].strip()}.json").exists(): out.append(f"style_reference: {b} is not in the memory")
        elif b != "measure_first" and not b.startswith("unmeasured: "): out.append("style_reference: a named style is measured, measured first, or says why it could not be (basis)")
    q = c.get("question")
    if isinstance(q, list): out.append("question: at most one"); q = None
    if q:
        f = F.get(q.get("field"), {})
        if not q.get("text") or not q.get("why"): out.append("question: text and why are required")
        if q.get("field") not in MONEY and not (f.get("source") == "guess" and f.get("if_wrong") == "rework"): out.append("question: ask only about a guess that would mean a rebuild; decide the rest yourself")
    return out


# ------------------------------------------------------------------ the plan as text
def _val(n, f, ui):
    v = f["value"]; T = TEXT[ui]
    if n == "duration_s":
        one = lambda x: f"{x / 60:g} {T['min']}" if x >= 120 and x % 30 == 0 else f"{x:g} {T['sec']}"
        return " - ".join(one(x) for x in v) if isinstance(v, list) else one(v) if isinstance(v, (int, float)) else str(v)
    s = ", ".join(map(str, v)) if isinstance(v, list) else str(v)
    b = str(f.get("basis") or "")
    return s + (f" ({T['first']})" if b == "measure_first" else f" ({T['known']})" if b.startswith("measured:") else f" ({T['unmeasured']}{b[10:]})" if b.startswith("unmeasured") else "")


def show(c):
    ui = c.get("ui") if c.get("ui") in TEXT else "en"; T, L, F = TEXT[ui], LABEL[ui], c["fields"]
    out = [f"**{T['understood']}:** {c['understood']}", "", f"**{T['will']}:**", *[f"{i}. {s}" for i, s in enumerate(c["steps"], 1)], "", f"**{T['plan']}:**"]
    order = [n for n in L if n in F and n not in MONEY]
    out += [f"- {L[n]}: {_val(n, F[n], ui)} ({T['src'][F[n]['source']]})" + (f"; {T['added']}: {F[n]['added']}" if F[n].get("added") else "") for n in order if F[n]["source"] != "guess"]
    g = sorted((n for n in order if F[n]["source"] == "guess"), key=lambda n: F[n].get("if_wrong") != "rework")
    if g: out += ["", f"**{T['guess']}:**", *[f"- {L[n]}: {_val(n, F[n], ui)}" + (f" ({T['rework']})" if F[n].get("if_wrong") == "rework" else "") + f"\n  {T['why']}: {F[n]['evidence']}" for n in g]]
    paid = [f"{L[n]}: {_val(n, F[n], ui)}" for n in MONEY if n in F and F[n]["value"] != MONEY[n]]
    out += ["", f"**{T['cost']}:** " + ("; ".join(paid) or T["free"]), f"**{T['time']}:** {c.get('time') or T['notime']}"]
    if c.get("question"): out += ["", f"**{T['ask']}:** {c['question']['text']} ({c['question']['why']})"]
    return "\n".join(out + ["", f"{T['ok']} {T['stop']}"])


# ------------------------------------------------------------------ approval and changes
def approve(c, words=None, skip_words=None):
    bad = problems(c)
    if bad: raise IntentError("the card does not hold yet:\n  " + "\n  ".join(bad))
    if skip_words:
        if not quoted(c, skip_words) or not SKIP.search(skip_words): raise IntentError("skipping the approval needs the user's own words that say so (e.g. \"sormadan yap\")")
        if c.get("question"): raise IntentError("the user asked not to be asked: decide the open question yourself")
        spent = [n for n in MONEY if (c["fields"].get(n) or {}).get("value", MONEY[n]) != MONEY[n]]
        if spent: raise IntentError(f"{', '.join(spent)}: always needs a real yes, also when the user said not to ask")
    elif not (words or "").strip(): raise IntentError("approval is the user's: give their words (--words)")
    c["approval"] = {"words": words or skip_words, "how": "skip_words" if skip_words else "asked", "on": M._today(), "hash": digest(c)}
    return c


def ready(c):
    a = c.get("approval")
    if not a: return False, "the plan is not approved yet"
    if a.get("hash") != digest(c): return False, "the card changed after the approval"
    return True, f"approved: {a['words']!r}"


def change(c, field, value, source, evidence, if_wrong=None, words=None, basis=None):
    """one field changes; what depends on it is marked for a second look, the rest of the work stands"""
    if words: c["messages"].append(words)
    f = {**c["fields"].get(field, {}), "value": value, "source": source, "evidence": evidence}; f.pop("recheck", None)
    for k, v in (("if_wrong", if_wrong), ("basis", basis)):
        if v: f[k] = v
    if field == "channel": c["channel"] = value
    else: c["fields"][field] = f
    if (c.get("question") or {}).get("field") == field: c["question"] = None
    dep = [n for n in DEPENDS.get(field, []) if n in c["fields"] and n != field and c["fields"][n]["source"] != "said"]
    for n in dep: c["fields"][n]["recheck"] = field
    if c.get("approval"): c.setdefault("history", []).append(c["approval"]); c["approval"] = None
    return dep, REDO.get(field, "nothing already built")


def decision_card(c, template=None):
    """the long-form decision card from the intent card; guesses count only once the plan is approved"""
    D = json.loads((CORE / "templates" / "decision-card.json").read_text(encoding="utf-8")) if template is None else template
    ok, why = ready(c); prof = {e["id"]: e for e in P.load()["entries"]}
    def put(k, value, n):
        f = c["fields"][n]; s = f["source"]
        ev = f'"{f["evidence"]}"' if s == "said" else f'"{prof[f["evidence"]]["quote"]}" (profile {f["evidence"]})' if s == "profile" and f["evidence"] in prof else None
        D[k] = {"value": value, "source": "USER" if ev or ok else "UNRESOLVED", "evidence": ev or (f"plan {why}" if ok else f"{s}: {f['evidence']}")}
    D["video"]["value"] = c["film"]
    for k in ("language", "topic", "audience", "voice", "style_reference"):
        if k in c["fields"]: put(k, c["fields"][k]["value"], k)
    if "duration_s" in c["fields"]:
        v = c["fields"]["duration_s"]["value"]; put("length_minutes", [round(x / 60, 1) for x in v] if isinstance(v, list) else round(v / 60, 1), "duration_s")
    if ok:
        for k in ("title", "thumbnail_concept"): D[k] = {"value": "options offered with the finished film", "source": "RULE", "evidence": "CLAUDE.md section 2c: chosen by the user at delivery"}
        D["category"] = {"value": "evergreen", "source": "RULE", "evidence": "default when the plan names no category"}
        D["stock_keys"] = {"value": "free sources; keys only if already set", "source": "RULE", "evidence": "paid_tools: none"}
    return D


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("context"); p.add_argument("--request", required=True); p.add_argument("--channel"); p.add_argument("--job"); p.add_argument("--as-of")
    for n in ("check", "show", "approve", "set", "keep", "ready", "decision-card"):
        p = sp.add_parser(n); p.add_argument("card")
        if n == "approve": p.add_argument("--words"); p.add_argument("--skip-words")
        if n in ("set", "keep"): p.add_argument("field")
        if n == "set":
            for f in ("value", "source", "evidence"): p.add_argument("--" + f, required=True)
            for f in ("if-wrong", "words", "basis"): p.add_argument("--" + f)
        if n == "decision-card": p.add_argument("out")
    a = ap.parse_args()
    if a.cmd == "context": print(json.dumps(context(a.request, a.channel, a.job, a.as_of), ensure_ascii=False, indent=1)); return
    c = load(a.card)
    try:
        if a.cmd == "check":
            bad = problems(c); print("\n".join(bad) or "card ok"); sys.exit(1 if bad else 0)
        elif a.cmd == "show":
            bad = problems(c)
            if bad: raise IntentError("fix the card before showing it:\n  " + "\n  ".join(bad))
            print(show(c))
        elif a.cmd == "approve": save(a.card, approve(c, a.words, a.skip_words)); print("approved: the build runs to the end; stop only for money, accounts, publishing or a broken plan")
        elif a.cmd == "set":
            try: v = json.loads(a.value)
            except ValueError: v = a.value
            dep, redo = change(c, a.field, v, a.source, a.evidence, a.if_wrong, a.words, a.basis); save(a.card, c)
            print(f"{a.field} changed; look again at: {', '.join(dep) or 'nothing'}; to redo if already built: {redo}; approval needed again")
        elif a.cmd == "keep":
            if a.field not in c["fields"]: raise IntentError(f"no field {a.field}")
            c["fields"][a.field].pop("recheck", None); save(a.card, c); print(f"{a.field}: kept")
        elif a.cmd == "ready": ok, why = ready(c); print(("READY: " if ok else "NOT READY: ") + why); sys.exit(0 if ok else 1)
        else: pathlib.Path(a.out).write_text(json.dumps(decision_card(c), ensure_ascii=False, indent=1) + "\n", encoding="utf-8"); print(a.out)
    except IntentError as e: sys.exit(f"refused: {e}")


if __name__ == "__main__":
    M.cli(main)
