import json
import re
from collections import Counter, defaultdict

try:
    import pronouncing
    def word_stresses(w):
        p = pronouncing.phones_for_word(w)
        if not p:
            return None
        return tuple(int(c) for c in p[0] if c.isdigit())
except ImportError:
    from nltk.corpus import cmudict
    _CMU = cmudict.dict()
    def word_stresses(w):
        e = _CMU.get(w)
        if not e:
            return None
        return tuple(int(ch[-1]) for ph in e[0] if ch[-1].isdigit())

FUNC_WORDS = {
    "a","an","the","and","but","or","nor","for","yet","so",
    "in","on","at","to","by","of","with","from","as","into",
    "is","am","are","was","were","be","been","being",
    "have","has","had","do","does","did","will","would","shall","should",
    "can","could","may","might","must","that","which","who","whom","whose",
    "it","its","he","him","his","she","her","hers","they","them","their",
    "we","us","our","you","your","i","me","my","if","than","then"
}

WORD_RE = re.compile(r"[a-zA-Z]+(?:'[a-zA-Z]+)*")

def encode_line(line):
    words = WORD_RE.findall(line.lower())
    if not words:
        return None
    syms = []
    for w in words:
        st = word_stresses(w)
        if not st:
            return None
        if len(st) == 1:
            syms.append("0" if w in FUNC_WORDS else "?")
        else:
            for d in st:
                syms.append("1" if d == 1 else "0")
    return tuple(syms)

def score_iambic_line(syms):
    n = len(syms)
    if n < 4 or n % 2 != 0:
        return (0, max(1, n // 2), False)
    nf = n // 2
    matched = 0
    overruled = False
    for i in range(nf):
        a, b = syms[2 * i], syms[2 * i + 1]
        if a == "1" or b == "0":
            overruled = True
        else:
            matched += 1
    return (matched, nf, overruled)

def fujita_grade(pct, any_overruled):
    if pct >= 96.0 and not any_overruled:
        return "M5 (raw)"
    if pct >= 90.0 and not any_overruled:
        return "M4"
    if pct >= 75.0:
        return "M3"
    if pct >= 51.0:
        return "M2"
    if pct >= 35.0:
        return "M1"
    return "M0"

by_gid = defaultdict(list)
for fname in ("output/Iambic_Clean.jsonl", "output/Duple_Substituted.jsonl"):
    with open(fname, encoding="utf8") as f:
        for l in f:
            if l.strip():
                r = json.loads(l)
                by_gid[str(r.get("gid", ""))].append((int(r.get("start_line", 0)), r.get("lines", ())))

poems = []
for gid, blocks in by_gid.items():
    blocks.sort(key=lambda x: x[0])
    cur_lines = []
    prev_end = -999
    for s_ln, lns in blocks:
        if not cur_lines or s_ln <= prev_end + 3:
            cur_lines.extend(lns)
            prev_end = s_ln + len(lns)
        else:
            if len(cur_lines) >= 8:
                poems.append((gid, cur_lines))
            cur_lines = list(lns)
            prev_end = s_ln + len(lns)
    if len(cur_lines) >= 8:
        poems.append((gid, cur_lines))

grades = Counter()
for gid, lns in poems:
    tot_m = 0
    tot_f = 0
    any_ov = False
    valid_lines = 0
    for ln in lns:
        syms = encode_line(ln)
        if syms:
            m, nf, ov = score_iambic_line(syms)
            tot_m += m
            tot_f += nf
            if ov:
                any_ov = True
            valid_lines += 1
    if valid_lines >= 8 and tot_f > 0:
        grades[fujita_grade((tot_m / tot_f) * 100.0, any_ov)] += 1

print("Total whole iambic poems (8+ lines):", sum(grades.values()))
for k in ("M5 (raw)", "M4", "M3", "M2", "M1", "M0"):
    print(f"  {k}: {grades[k]:,}")
