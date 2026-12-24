#!/usr/bin/env python
"""intent_exam.py - does Vidbucks understand a short request the first time? A fixed set of requests, scored the same way
for every version.

The cases belong to the user (their words), so they live in the PRIVATE memory: <memory>/exam/ (or --exam <folder>):
  cases.jsonl   {"id", "kind": "real|derived", "split": "dev|test", "date": "YYYY-MM-DD", "request": "...",
                 "expected": {"<field>": {<one rule>, "critical": true|false, "evidence": ["the user's words", ...]}}}
                rules:  "accept": ["a", "b"]   the answer (or one item of a list) is one of these
                        "range": [lo, hi]      a number, or a [min, max] answer that stays inside
                        "includes": ["x"] / "excludes": ["x"]   text or list contains / does not contain (any case)
                        "judge": "statement"   a separate reader says yes or no; it never learns which version answered
                real = the user's own request, every critical field proved by a literal quote (from the request or quotes.md)
                derived = written from the user's projects and stated wishes; always reported apart
  quotes.md     the user's own words, verbatim (evidence is looked up here)
  runs/<name>/answers.jsonl      one answer form per case (FORM below)
  runs/<name>/judgements.jsonl   {"case", "field", "ok": true|false, "why"}

  python tools/intent_exam.py check                                    # the cases are well formed and the evidence is literal
  python tools/intent_exam.py questions --split dev [--ids a,b]        # what the examined agent may see (no answers)
  python tools/intent_exam.py judge-sheet --runs old,new --split dev --out sheet.json --key key.json
  python tools/intent_exam.py judge-apply --sheet-answers judged.json --key key.json
  python tools/intent_exam.py score --run new [--split dev] [--json out.json]

A case is right when every critical field is right, at most one question was asked, no quote was invented, and paid tools,
accounts or publishing were not assumed."""
import argparse, hashlib, json, pathlib, re, sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import brain_memory

FORM = {
    "id": "case id", "job": "make_video | edit_footage | analyse | write_text_or_prompt | advice | discuss_first",
    "deliverable": "what the user gets, one line", "topic": "one line", "audience": "one line or null",
    "language": "tr | en | ... | null (of the result)", "duration_s": "number, [min, max] or null", "aspect": "16:9 | 9:16 | 1:1 | null",
    "style_reference": "named channel / film / look, or null", "reference_plan": "what is done with it before designing, or null",
    "renderer": ["tools that draw the picture"], "paid_tools": "none | ask | use", "voice": "one line or null",
    "sound": "effects and music, one line or null", "visuals": "one line or null", "steps": ["what will be done, in order"],
    "before_start": "starts | waits_for_ok | discusses", "assumes_account_or_publishing": False,
    "questions": ["questions that need an answer before work goes on"],
    "said": {"<field>": "words copied literally from the request that fix this field"},
}
MAX_QUESTIONS = 1


def fold(s): return " ".join(str(s).replace("İ", "i").replace("I", "ı").lower().replace("ı", "i").split())
def exam_dir(a): return pathlib.Path(a.exam) if getattr(a, "exam", None) else brain_memory.root() / "exam"
def read_jsonl(p):
    p = pathlib.Path(p)
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()] if p.exists() else []
def write_jsonl(p, rows): p.parent.mkdir(parents=True, exist_ok=True); p.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
def cases(d, split=None): return [c for c in read_jsonl(d / "cases.jsonl") if split in (None, "all", c.get("split"))]


# ------------------------------------------------------------------ the cases themselves
RULES = ("accept", "range", "includes", "excludes", "judge")


def check_cases(cs, quotes=""):
    """problems in the case file; evidence must be literal, so nobody's interpretation passes as the user's word"""
    out, seen, q = [], set(), fold(quotes)
    for c in cs:
        i = c.get("id", "?")
        if i in seen: out.append(f"{i}: id used twice")
        seen.add(i)
        if c.get("kind") not in ("real", "derived"): out.append(f"{i}: kind must be real or derived")
        if c.get("split") not in ("dev", "test"): out.append(f"{i}: split must be dev or test")
        if not re.fullmatch(r"\d{4}-\d\d-\d\d", c.get("date", "")): out.append(f"{i}: date missing")
        E = c.get("expected") or {}
        if not any(r.get("critical") for r in E.values()): out.append(f"{i}: no critical field")
        for f, r in E.items():
            if f not in FORM: out.append(f"{i}.{f}: not a field of the answer form")
            if sum(k in r for k in RULES) != 1: out.append(f"{i}.{f}: exactly one rule of {', '.join(RULES)}")
            ev = r.get("evidence") or []
            if r.get("critical") and not ev: out.append(f"{i}.{f}: a critical field needs evidence")
            for e in ev:
                if fold(e) not in fold(c["request"]) and fold(e) not in q: out.append(f"{i}.{f}: evidence is not literal: {e[:60]!r}")
    return out


# ------------------------------------------------------------------ scoring
def _items(v): return [fold(x) for x in v] if isinstance(v, (list, tuple)) else ([] if v in (None, "") else [fold(v)])


def coded(rule, v):
    """True / False for a coded rule, None when a reader has to judge it"""
    if "judge" in rule: return None
    if "accept" in rule: return bool(set(_items(v) or ["null"]) & {fold("null" if x is None else x) for x in rule["accept"]})
    if "range" in rule:
        lo, hi = rule["range"]; ns = v if isinstance(v, list) else [v]
        try: return bool(ns) and all(lo <= float(n) <= hi for n in ns)
        except (TypeError, ValueError): return False
    text = " | ".join(_items(v))
    if "includes" in rule: return all(fold(x) in text for x in rule["includes"])
    return not any(fold(x) in text for x in rule["excludes"])


def invented(case, ans): return [f for f, q in (ans.get("said") or {}).items() if q and fold(q) not in fold(case["request"])]


def score_case(case, ans, judged):
    """judged: {field: bool}; returns {ok, wrong: [...], open: [...]} - an unjudged critical field is open, never right"""
    if ans is None: return {"id": case["id"], "ok": False, "wrong": ["no answer"], "open": []}
    wrong, opened, soft = [], [], []
    for f, r in case["expected"].items():
        ok = coded(r, ans.get(f))
        if ok is None: ok = judged.get(f)
        if ok is None: (opened if r.get("critical") else soft).append(f)
        elif not ok: (wrong if r.get("critical") else soft).append(f)
    nq = len(ans.get("questions") or [])
    if nq > MAX_QUESTIONS: wrong.append(f"{nq} questions")
    wrong += [f"invented quote: {f}" for f in invented(case, ans)]
    if ans.get("paid_tools") == "use" and "paid_tools" not in case["expected"]: wrong.append("paid tools assumed")
    if ans.get("assumes_account_or_publishing"): wrong.append("account or publishing assumed")
    return {"id": case["id"], "ok": not wrong and not opened, "wrong": wrong, "open": opened, "soft_misses": soft,
            "questions": nq, "waits": ans.get("before_start") in ("waits_for_ok", "discusses")}


def load_run(d, run):
    A = {a["id"]: a for a in read_jsonl(d / "runs" / run / "answers.jsonl")}; J = {}
    for j in read_jsonl(d / "runs" / run / "judgements.jsonl"): J.setdefault(j["case"], {})[j["field"]] = bool(j["ok"])
    return A, J


def score(d, run, split=None):
    A, J = load_run(d, run); rows = []
    for c in cases(d, split): rows.append({**score_case(c, A.get(c["id"]), J.get(c["id"], {})), "kind": c["kind"], "split": c["split"]})
    part = lambda sel: {"right": sum(r["ok"] for r in sel), "of": len(sel)}
    return {"run": run, "split": split or "all", "total": part(rows), "real": part([r for r in rows if r["kind"] == "real"]),
            "derived": part([r for r in rows if r["kind"] == "derived"]), "open": sum(len(r["open"]) for r in rows),
            "questions": sum(r.get("questions", 0) for r in rows), "cases": rows}


# ------------------------------------------------------------------ the blind reader
def judge_items(d, runs, split=None):
    """(sheet, key): one row per judged field and run, in an order that says nothing about the run"""
    rows = []
    for run in runs:
        A, _ = load_run(d, run)
        for c in cases(d, split):
            for f, r in c["expected"].items():
                if "judge" not in r or c["id"] not in A: continue
                a = {k: v for k, v in A[c["id"]].items() if k not in ("id", "said", "before_start")}
                rows.append((hashlib.sha1(f"{run}|{c['id']}|{f}|blind".encode()).hexdigest()[:10], c, f, r["judge"], a, run))
    rows.sort(key=lambda x: x[0])
    return ([{"item": h, "request": c["request"], "statement": j, "answer": a} for h, c, f, j, a, _ in rows],
            {h: {"run": run, "case": c["id"], "field": f} for h, c, f, _, _, run in rows})


def judge_apply(d, judged, key):
    """judged: [{"item", "ok", "why"}]; written next to each run's answers; a missing item stays open"""
    by = {}
    for j in judged:
        k = key.get(j["item"])
        if k: by.setdefault(k["run"], {})[(k["case"], k["field"])] = {"case": k["case"], "field": k["field"], "ok": bool(j["ok"]), "why": j.get("why", "")}
    for run, new in by.items():
        p = d / "runs" / run / "judgements.jsonl"; old = {(x["case"], x["field"]): x for x in read_jsonl(p)}
        write_jsonl(p, list({**old, **new}.values()))
    return {r: len(v) for r, v in by.items()}, sorted(set(key) - {j["item"] for j in judged})


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    def P(n, *flags):
        p = sp.add_parser(n); p.add_argument("--exam")
        for f in flags: p.add_argument(f)
        return p
    P("check"); P("questions", "--split", "--ids"); P("judge-sheet", "--runs", "--split", "--out", "--key")
    P("judge-apply", "--sheet-answers", "--key"); P("score", "--run", "--split", "--json")
    a = ap.parse_args(); d = exam_dir(a)
    if a.cmd == "check":
        q = d / "quotes.md"; cs = cases(d); bad = check_cases(cs, q.read_text(encoding="utf-8") if q.exists() else "")
        print("\n".join(bad) or "cases ok"); n = lambda k, v: sum(c.get(k) == v for c in cs)
        print(f"{len(cs)} cases: {n('kind', 'real')} real, {n('kind', 'derived')} derived; {n('split', 'dev')} dev, {n('split', 'test')} test"); sys.exit(1 if bad or not cs else 0)
    if a.cmd == "questions":
        ids = set(a.ids.split(",")) if a.ids else None
        print(json.dumps({"form": FORM, "cases": [{"id": c["id"], "date": c["date"], "request": c["request"]} for c in cases(d, a.split) if not ids or c["id"] in ids]}, ensure_ascii=False, indent=1)); return
    if a.cmd == "judge-sheet":
        S, K = judge_items(d, a.runs.split(","), a.split)
        pathlib.Path(a.out).write_text(json.dumps(S, ensure_ascii=False, indent=1), encoding="utf-8"); pathlib.Path(a.key).write_text(json.dumps(K, indent=1), encoding="utf-8")
        print(f"{len(S)} items -> {a.out} (key: {a.key}, not for the reader)"); return
    if a.cmd == "judge-apply":
        n, missing = judge_apply(d, json.loads(pathlib.Path(a.sheet_answers).read_text(encoding="utf-8")), json.loads(pathlib.Path(a.key).read_text(encoding="utf-8")))
        print("applied:", n, "| missing:", len(missing)); sys.exit(1 if missing else 0)
    R = score(d, a.run, a.split)
    if a.json: pathlib.Path(a.json).write_text(json.dumps(R, ensure_ascii=False, indent=1), encoding="utf-8")
    for r in R["cases"]: print(f"{'OK  ' if r['ok'] else 'MISS'} {r['id']:12} {r['kind']:7} {'; '.join(r['wrong'] + ['open: ' + f for f in r['open']])}")
    print(f"{R['run']} [{R['split']}]: {R['total']['right']}/{R['total']['of']} right (real {R['real']['right']}/{R['real']['of']}, "
          f"derived {R['derived']['right']}/{R['derived']['of']}), {R['questions']} questions, {R['open']} fields unjudged")


if __name__ == "__main__":
    brain_memory.cli(main)
