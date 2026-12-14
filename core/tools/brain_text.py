#!/usr/bin/env python
"""brain_text.py - what each script line MEANS, and how alike two scripts are. The director brain chooses a device from
the meaning of the line (a number is counted, a place is mapped, a turn earns a visible change) and keeps two films'
edits as alike as their content is (content similarity feeds the similarity band of plan_score.py).

Meanings: quote · turn · time · number · compare · place · list · emotion · statement (first rule that matches wins).
Turkish and English. Numbers by value through facts_check.py (digits and number words).

  python tools/brain_text.py meanings videos/x/script.txt          # one meaning per line
  python tools/brain_text.py sim a/script.txt b/script.txt         # content similarity 0..1
"""
import math, re, sys
from collections import Counter

import facts_check as FC

MEANINGS = ("quote", "turn", "time", "number", "compare", "place", "list", "emotion", "statement")
TURN = re.compile(r"^\W*(ama|fakat|ancak|oysa|halbuki|yine de|but|however|yet|still|instead)\b", re.I)
QUOTE = re.compile(r'^\W*["“«]|["”»]\s*(dedi|diyor|yazdı|said|says|wrote)\b', re.I)
YEAR = re.compile(r"\b(1[0-9]{3}|20[0-9]{2})(['’]?(te|ta|de|da|lerde|larda|li|lı|s))?\b")
ERA = re.compile(r"\b(dönem\w*|yüzyıl\w*|asır\w*|çağ\w*|century|centuries|decade|era|ancient|medieval|osmanlı\w*|antik)\b", re.I)
PERCENT = re.compile(r"%|\byüzde\b|\bpercent\b|\bper cent\b", re.I)
COMPARE = re.compile(r"\b(daha|göre|kıyasla|karşın|versus|vs\.?|than|compared|whereas|unlike|more than|less than)\b", re.I)
PLACE_SUFFIX = re.compile(r"\b[A-ZÇĞİÖŞÜ][\wçğıöşü]+['’](da|de|ta|te|nda|nde|dan|den|tan|ten|ya|ye|a|e)\b")
PLACE_WORD = re.compile(r"\b(şehr\w*|ülke\w*|kıta\w*|köy\w*|city|country|town|village|island|ada\w*)\b|\b(in|at|from) [A-Z][a-z]+", re.I)
EMOTION = re.compile(r"\b(korku\w*|umut\w*|sevgi\w*|öfke\w*|üzüntü\w*|mutlu\w*|yalnız\w*|özle\w*|fear\w*|hope\w*|love\w*|anger|sad\w*|happy|lonely|miss\w*)\b", re.I)
STOP = set("ve ile bir bu şu o da de ki için gibi çok daha en mi mı mu mü ne ya veya ama fakat ancak her şey olan olarak "
           "the a an and or of to in on at for with by is are was were be been it this that these those as from but not".split())


def _numbers(text):
    vals = [v for v, _ in FC.digit_numbers(text)] + [v for v in FC.word_numbers(text) if v != 1]
    return [v for v in vals if not (1000 <= v <= 2100 and YEAR.search(text))]


def meaning(line, lang=""):
    t = line.strip()
    if QUOTE.search(t): return "quote"
    if TURN.search(t): return "turn"
    if YEAR.search(t) or ERA.search(t) or any(1000 <= v <= 2100 for v in FC.word_numbers(t)): return "time"
    if PERCENT.search(t) or _numbers(t): return "number"
    if COMPARE.search(t): return "compare"
    if PLACE_SUFFIX.search(t) or PLACE_WORD.search(t): return "place"
    if t.count(",") >= 2 or (t.count(",") >= 1 and re.search(r"\b(ve|and)\b", t)): return "list"
    if re.search(r"\b(ve|and)\b", t) and len(t.split()) <= 8 and "," not in t: return "list"     # "a kit and a torch": items
    if EMOTION.search(t): return "emotion"
    return "statement"


def _terms(lines):
    out = Counter()
    for l in lines:
        for w in re.findall(r"[a-zçğıöşü]{3,}", l.replace("I", "ı").replace("İ", "i").lower()):
            if w not in STOP: out[w[:5]] += 1          # a 5-letter stem absorbs Turkish suffixes
    return {k: 1 + math.log(v) for k, v in out.items()}


def content_vector(lines):
    m = Counter(meaning(l) for l in lines if l.strip())
    n = sum(m.values()) or 1
    return {"meanings": {k: v / n for k, v in m.items()}, "terms": _terms(lines), "n": n}


def _cos(a, b):
    num = sum(a[k] * b.get(k, 0) for k in a)
    den = math.sqrt(sum(v * v for v in a.values())) * math.sqrt(sum(v * v for v in b.values()))
    return num / den if den else 0.0


def content_sim(a, b):
    """0..1: 0.3 x meaning-mix cosine + 0.7 x term cosine (the words carry the topic; meanings only its shape)"""
    return round(0.3 * _cos(a["meanings"], b["meanings"]) + 0.7 * _cos(a["terms"], b["terms"]), 4)


def script_lines(path):
    txt = open(path, encoding="utf-8").read()
    return [" ".join(p.split()) for p in re.split(r"\n\s*\n", txt) if p.strip() and not p.strip().startswith("[pause")]


def main():
    if len(sys.argv) < 3: sys.exit(__doc__)
    if sys.argv[1] == "meanings":
        for i, l in enumerate(script_lines(sys.argv[2]), 1): print(f"{i:3d} {meaning(l):9s} {l[:90]}")
    elif sys.argv[1] == "sim":
        a, b = (content_vector(script_lines(p)) for p in sys.argv[2:4]); print(content_sim(a, b))


if __name__ == "__main__":
    main()
