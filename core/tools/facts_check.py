#!/usr/bin/env python
"""facts_check.py - every number on screen must come from somewhere: the narration, the script, the brief or a facts file.

An agent that writes on-screen text can invent a figure ("73 % of viewers", "$4.2M") that nobody said and no source
gives. This compares the numbers in on-screen text with the numbers in the words, by VALUE: "15 min" matches "fifteen
minutes", "%40" matches "yüzde kırk", "3,2 milyon" matches "3.2M" and "3200000". Small bare integers (1-10) are list
numbers, ranks and counters, so they are ignored unless they carry %, a currency or a unit of scale.
Idea from VEED open-edit (verify/numbers.ts, Apache-2.0); written from scratch for Vidbucks.

  python tools/facts_check.py --screen "Revenue up 73%" --said "sales rose seventy three percent"
  python tools/facts_check.py --screen-file screen.txt --script script.txt --brief brief.json --facts facts.txt
quality_gate.py runs it on the OCR spans of a render (with --script / --speech / --brief / --facts).
"""
import argparse, json, re, sys

EN_UNITS = {"zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
            "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16,
            "seventeen": 17, "eighteen": 18, "nineteen": 19, "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50,
            "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90}
TR_UNITS = {"sıfır": 0, "bir": 1, "iki": 2, "üç": 3, "dört": 4, "beş": 5, "altı": 6, "yedi": 7, "sekiz": 8, "dokuz": 9,
            "on": 10, "yirmi": 20, "otuz": 30, "kırk": 40, "elli": 50, "altmış": 60, "yetmiş": 70, "seksen": 80, "doksan": 90}
HUNDRED = {"hundred": 100, "yüz": 100}
SCALES = {"thousand": 1e3, "bin": 1e3, "million": 1e6, "milyon": 1e6, "billion": 1e9, "milyar": 1e9, "trillion": 1e12, "trilyon": 1e12}
SUFFIX = {"k": 1e3, "m": 1e6, "mn": 1e6, "b": 1e9, "bn": 1e9, "bin": 1e3, "milyon": 1e6, "milyar": 1e9,
          "thousand": 1e3, "million": 1e6, "billion": 1e9, "trilyon": 1e12, "trillion": 1e12}
CURRENCY = r"[$€£₺¥]"
WORD = re.compile(r"[a-zçğıöşü]+")


def low(s):
    return s.replace("I", "ı").replace("İ", "i").lower()


def _num(tok):
    """'1.250.000' / '1,250' / '3,5' / '3.2' -> float (Turkish and English separators)"""
    if re.fullmatch(r"\d{1,3}([.,]\d{3})+", tok):
        return float(re.sub(r"[.,]", "", tok))
    return float(tok.replace(",", "."))


def digit_numbers(text):
    """numbers written with digits: [(value, marked)] where marked = it carries %, a currency or a scale word"""
    out, t = [], low(text)
    pat = re.compile(r"(%\s*)?(" + CURRENCY + r"\s*)?(\d+(?:[.,]\d+)*)\s*(%|" + CURRENCY + r"|k\b|mn\b|m\b|bn\b|b\b|bin\b|milyon\b|milyar\b|thousand\b|million\b|billion\b|trilyon\b|trillion\b)?")
    for m in pat.finditer(t):
        pct_before, cur, raw, after = m.groups()
        try:
            v = _num(raw)
        except ValueError:
            continue
        marked = bool(pct_before or cur or after)
        if after and after.strip() in SUFFIX:
            v *= SUFFIX[after.strip()]
        out.append((v, marked))
    return out


def word_numbers(text):
    """numbers spelled out in English or Turkish: 'seventy three', 'iki bin yirmi dört', 'one hundred and five'"""
    toks = WORD.findall(low(text)) + ["."]
    out, cur, total, seen, chunks = [], 0.0, 0.0, False, []
    for i, w in enumerate(toks):
        if w in EN_UNITS or w in TR_UNITS:
            v = EN_UNITS.get(w, TR_UNITS.get(w))
            if w in EN_UNITS and v >= 10 and v % 10 == 0 and cur >= 10 and not total:
                chunks.append(cur); cur = 0          # "twenty twenty four", "nineteen ninety eight": spoken years
            if w == "bir" and not seen:          # "bir" is also the article "a": only a number next to other number words
                nxt = toks[i + 1]
                if nxt not in HUNDRED and nxt not in SCALES and nxt not in TR_UNITS:
                    continue
            cur += v; seen = True
        elif w in HUNDRED:
            cur = (cur or 1) * 100; seen = True
        elif w in SCALES:
            total += (cur or 1) * SCALES[w]; cur = 0; seen = True
        elif w == "and" and seen:
            continue
        else:
            if seen:
                out.append(total + cur + sum(chunks))
                if chunks:
                    out.append(float("".join(str(int(c)).zfill(2) for c in chunks + [cur])))
            cur, total, seen, chunks = 0.0, 0.0, False, []
    return out


def decimals(text):
    """'three point two million', 'üç virgül beş' -> the decimal value"""
    t = low(text); out = []
    for m in re.finditer(r"([a-zçğıöşü ]+?)\s+(?:point|virgül|nokta)\s+([a-zçğıöşü]+)(?:\s+(million|billion|thousand|milyon|milyar|bin))?", t):
        a, b = word_numbers(m.group(1)), word_numbers(m.group(2))
        if a and b:
            v = float(f"{int(a[-1])}.{int(b[0])}") * (SCALES.get(m.group(3), 1) if m.group(3) else 1)
            out.append(v)
    return out


def values(text):
    return {round(v, 6) for v, _ in digit_numbers(text)} | {round(v, 6) for v in word_numbers(text)} | {round(v, 6) for v in decimals(text)}


def known(v, pool):
    return any(abs(v - p) <= max(1e-6, abs(p) * 0.005) for p in pool)


def check(screen_spans, sources_text):
    """screen_spans: [{"text", "start"?}] ; sources_text: everything the numbers may come from.
    Returns [{"text", "value", "start"}] for every unsupported on-screen number."""
    pool = values(sources_text)
    bad = []
    for s in screen_spans:
        for v, marked in digit_numbers(s["text"]):
            if not marked and float(v).is_integer() and 0 <= v <= 10:
                continue                          # list numbers, ranks, counters
            if not known(v, pool):
                bad.append({"text": s["text"], "value": v, "start": s.get("start")})
    return bad


def brief_text(path):
    def walk(x):
        if isinstance(x, dict): return " ".join(walk(v) for v in x.values())
        if isinstance(x, list): return " ".join(walk(v) for v in x)
        return str(x)
    return walk(json.load(open(path, encoding="utf-8")))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--screen", action="append", default=[]); ap.add_argument("--screen-file")
    ap.add_argument("--said", default=""); ap.add_argument("--script"); ap.add_argument("--brief"); ap.add_argument("--facts")
    a = ap.parse_args()
    spans = [{"text": t} for t in a.screen]
    if a.screen_file: spans += [{"text": l} for l in open(a.screen_file, encoding="utf-8").read().splitlines() if l.strip()]
    src = a.said
    if a.script: src += " " + open(a.script, encoding="utf-8").read()
    if a.facts: src += " " + open(a.facts, encoding="utf-8").read()
    if a.brief: src += " " + brief_text(a.brief)
    bad = check(spans, src)
    for b in bad:
        print(f"UNSUPPORTED  {b['value']:g}  in \"{b['text']}\"")
    print(f"facts check: {len(spans)} on-screen line(s), {len(bad)} number(s) with no source")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
