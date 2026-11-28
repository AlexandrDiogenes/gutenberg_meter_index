import csv
import json
import re
from collections import Counter
from itertools import islice
from pathlib import Path
import pronouncing

ROOT = Path("C:/INSTALLS/GUTENBERG")
OUT_DIR = ROOT / "output"
RANKED_FILE = OUT_DIR / "spectrometer_12line" / "Ranked_12Line_Candidates.jsonl"
BENCH_FILE = OUT_DIR / "Known_Benchmark_Hits.jsonl"
MIXED_PARITY_FILE = OUT_DIR / "Duple_Mixed_Parity_Review.jsonl"
REPORT_CSV = OUT_DIR / "spectrometer_12line" / "AS_And_Hendecasyllabic_Tuned_Hits.csv"

PUNCT_BREAK_RE = re.compile(r"[,;:.!?—-]")
WORD_PUNCT_RE = re.compile(r"([A-Za-z']+)([^A-Za-z']*)")

UNSTRESSED_FUNC_WORDS = frozenset((
    "a", "an", "the", "and", "or", "but", "nor", "for", "yet", "so",
    "of", "to", "in", "on", "at", "by", "with", "from", "as", "into",
    "is", "am", "are", "was", "were", "be", "been", "being",
    "has", "have", "had", "do", "does", "did", "shall", "will", "would",
    "can", "could", "may", "might", "must", "should",
    "my", "thy", "his", "her", "its", "our", "your", "their",
    "that", "which", "who", "whom", "whose", "than", "if", "though"
))

CLAUSE_STARTERS = frozenset((
    "and", "or", "but", "nor", "for", "yet", "so",
    "of", "to", "in", "on", "at", "by", "with", "from", "as", "into",
    "through", "under", "over", "amidst", "beyond", "against", "between",
    "that", "which", "who", "whom", "whose", "where", "when", "while",
    "though", "although", "till", "until", "lest", "if", "since", "ere"
))

TIGHT_CLITIC_HEADS = frozenset((
    "a", "an", "the", "my", "thy", "his", "her", "its", "our", "your", "their",
    "of", "to", "in", "on", "at", "by", "with", "from", "into"
))

WORD_CACHE = {}


def normalize_onset(raw_onset):
    if raw_onset == "VOWEL":
        return "VOWEL"
    if raw_onset == "HH":
        return "H"
    if raw_onset in ("SH", "ZH"):
        return "S"
    if raw_onset == "WH":
        return "W"
    return raw_onset


def analyze_word_for_templates(raw_word):
    w = raw_word.lower().strip("'")
    if not w:
        return ()
    if w in WORD_CACHE:
        return WORD_CACHE.get(w)

    is_func = w in UNSTRESSED_FUNC_WORDS
    phones_list = pronouncing.phones_for_word(w)
    if not phones_list:
        vowels = re.findall(r"[aeiouy]+", w)
        cnt = max(1, len(vowels))
        first_ch = w[:1]
        if first_ch in "aeiouy":
            onset = "VOWEL"
        elif first_ch == "c":
            onset = "S" if w[1:2] in "eiy" else "K"
        elif first_ch == "q":
            onset = "K"
        else:
            onset = first_ch.upper()
        res = tuple(("0" if is_func else "?", normalize_onset(onset)) for _ in range(cnt))
        WORD_CACHE.update({w: res})
        return res

    first_phones = next(iter(phones_list))
    toks = tuple(first_phones.split())
    vowel_idxs = [i for i, t in enumerate(toks) if t[-1:].isdigit()]
    if not vowel_idxs:
        res = (("0" if is_func else "?", "VOWEL"),)
        WORD_CACHE.update({w: res})
        return res

    num_s = len(vowel_idxs)
    out = []
    start = 0
    for s_i, v_i in enumerate(vowel_idxs):
        end = (v_i + 1) if (s_i + 1 < num_s) else len(toks)
        syl_phs = tuple(islice(toks, start, end))
        first_ph = next(iter(syl_phs)) if syl_phs else "AA0"
        onset_key = "VOWEL" if first_ph[-1:].isdigit() else normalize_onset(first_ph)
        s_dig = toks[v_i][-1]
        if is_func:
            st = "0"
        elif num_s == 1:
            st = "?"
        else:
            st = "1" if s_dig == "1" else "0"
        out.append((st, onset_key))
        start = end

    res = tuple(out)
    WORD_CACHE.update({w: res})
    return res


def parse_line_units(line):
    tokens = []
    for m in WORD_PUNCT_RE.finditer(line):
        w_txt = m.group(1)
        trailing = m.group(2)
        has_punct = bool(PUNCT_BREAK_RE.search(trailing))
        syls = analyze_word_for_templates(w_txt)
        if syls:
            tokens.append((w_txt, has_punct, syls))
    return tuple(tokens)


def flatten_syllables(tokens):
    raw_flat = []
    for w_idx, (w_txt, has_punct, syls) in enumerate(tokens):
        s_len = len(syls)
        for s_i, (st, onset) in enumerate(syls):
            is_end = (s_i + 1 == s_len)
            raw_flat.append((st, onset, w_idx, is_end, has_punct and is_end))

    st_only = tuple(item_st for item_st, _, _, _, _ in raw_flat)
    resolved = []
    for idx, (st, onset, w_idx, is_end, p_after) in enumerate(raw_flat):
        if st == "?":
            prev_1 = (idx > 0 and next(islice(st_only, idx - 1, idx)) == "1")
            next_1 = (idx + 1 < len(st_only) and next(islice(st_only, idx + 1, idx + 2)) == "1")
            r_st = "0" if (prev_1 or next_1) else "1"
        else:
            r_st = st
        resolved.append((r_st, onset, w_idx, is_end, p_after))
    return tuple(resolved)
def is_strict_phalaecean_line(stress_str):
    if len(stress_str) != 11:
        return False
    base = "".join(islice(stress_str, 0, 2))
    tail = "".join(islice(stress_str, 2, 11))
    return (base in ("11", "10", "01")) and (tail == "100101010")


def is_standard_iambic_fem11(stress_str):
    if len(stress_str) != 11:
        return False
    tail = "".join(islice(stress_str, 2, 11))
    head = "".join(islice(stress_str, 0, 2))
    return (head in ("01", "10")) and (tail == "010101010")


def is_loose_endecasillabo_line(flat_syls, tokens, stress_str):
    if len(stress_str) != 11 or is_standard_iambic_fem11(stress_str):
        return False
    if "".join(islice(stress_str, 9, 11)) != "10":
        return False
    for target in (4, 6):
        idx0 = target - 1
        st, _, w_idx, is_end, has_punct = flat_syls[idx0]
        if is_end and st == "1":
            w_txt, _, _ = tokens[w_idx]
            if w_txt.lower() not in TIGHT_CLITIC_HEADS:
                if has_punct:
                    return True
                if w_idx + 1 < len(tokens):
                    nxt_w, _, _ = tokens[w_idx + 1]
                    if nxt_w.lower() in CLAUSE_STARTERS:
                        return True
    return False


def is_as_alliterative_line(flat_syls):
    lifts = []
    for idx, item in enumerate(flat_syls):
        st, onset, w_idx, is_end, p_after = item
        if st == "1":
            lifts.append((idx, onset, w_idx, is_end, p_after))

    n_lifts = len(lifts)
    if n_lifts < 3 or n_lifts > 5:
        return False

    a_lifts = tuple(islice(lifts, 0, 2))
    b_lifts = tuple(islice(lifts, 2, n_lifts))

    _, _, w_a2, _, _ = a_lifts[-1]
    _, on_b1, w_b1, _, _ = next(iter(b_lifts))
    if w_a2 == w_b1:
        return False

    a_onsets = frozenset(on for _, on, _, _, _ in a_lifts)
    return on_b1 in a_onsets


def evaluate_window(lines):
    valid_lines = [ln.strip() for ln in lines if ln and len(ln.strip()) >= 8]
    total = len(valid_lines)
    if total < 4:
        return None

    strict_phal = 0
    loose_endeca = 0
    as_allit = 0

    for ln in valid_lines:
        tokens = parse_line_units(ln)
        flat = flatten_syllables(tokens)
        if not flat:
            continue
        stress_str = "".join(st for st, _, _, _, _ in flat)

        if is_strict_phalaecean_line(stress_str):
            strict_phal += 1
            loose_endeca += 1
        elif is_loose_endecasillabo_line(flat, tokens, stress_str):
            loose_endeca += 1

        if is_as_alliterative_line(flat):
            as_allit += 1

    pct_strict = 100.0 * strict_phal / total
    pct_loose = 100.0 * loose_endeca / total
    pct_as = 100.0 * as_allit / total

    if pct_strict >= 35.0:
        grade = "Gate1>=51%" if pct_strict >= 51.0 else "M1_Plurality"
        return ("Hendecasyllabic_Phalaecean_Strict", grade, pct_strict, total)
    if pct_loose >= 51.0:
        return ("Hendecasyllabic_Endecasillabo_Loose", "Gate1>=51%", pct_loose, total)
    if pct_as >= 35.0:
        grade = "Gate1>=51%" if pct_as >= 51.0 else "M1_Plurality"
        return ("AS_Accentual_Alliterative", grade, pct_as, total)
    return None


hits = []
summary = Counter()

if BENCH_FILE.exists():
    with BENCH_FILE.open("r", encoding="utf-8") as f:
        for raw in f:
            rec = json.loads(raw)
            res = evaluate_window(rec.get("sample_lines", ()))
            if res:
                m_type, grd, pct, n_ln = res
                hits.append(("Benchmark", grd, rec.get("gid"), rec.get("benchmark_title", ""), m_type, f"{pct:.1f}%", n_ln, next(iter(rec.get("sample_lines", ("",))))))
                summary[("Benchmark", m_type, grd)] += 1

if RANKED_FILE.exists():
    with RANKED_FILE.open("r", encoding="utf-8") as f:
        for raw in f:
            rec = json.loads(raw)
            grade = rec.get("fujita_grade", "")
            if grade not in ("M0", "MH", "M1", "M2"):
                continue
            lines = rec.get("window_lines") or rec.get("sample_lines") or ()
            res = evaluate_window(lines)
            if res:
                m_type, grd, pct, n_ln = res
                hits.append((grade, grd, rec.get("gid"), rec.get("nearest_poem_header", ""), m_type, f"{pct:.1f}%", n_ln, next(iter(lines), "")))
                summary[(grade, m_type, grd)] += 1

if MIXED_PARITY_FILE.exists():
    with MIXED_PARITY_FILE.open("r", encoding="utf-8") as f:
        for raw in f:
            rec = json.loads(raw)
            lines = rec.get("lines", ())
            res = evaluate_window(lines)
            if res:
                m_type, grd, pct, n_ln = res
                if "Hendecasyllabic" in m_type:
                    hits.append(("MixedParity", grd, rec.get("gid"), f"Line {rec.get('start_line')}", m_type, f"{pct:.1f}%", n_ln, next(iter(lines), "")))
                    summary[("MixedParity", m_type, grd)] += 1

with REPORT_CSV.open("w", encoding="utf-8", newline="") as out_f:
    w = csv.writer(out_f)
    w.writerow(("Source_Tier", "Clearance", "GID", "Header_Or_Title", "New_Template_Match", "Match_Pct", "Window_Lines", "First_Line"))
    for row in hits:
        w.writerow(row)

print("\n================ TUNED A-S & HENDECASYLLABIC SUMMARY ================")
for (tier, m_type, grd), cnt in sorted(summary.items()):
    print(f"  {tier:<12} | {grd:<12} | {m_type:<35} | Hits: {cnt}")
print(f"\nTotal matches saved to: {REPORT_CSV}")
print("\n--- SAMPLE MATCHES (FIRST 20) ---")
for tier, grd, gid, title, m_type, pct, n_ln, first_ln in islice(hits, 20):
    print(f"  [{tier} | {grd} | gid:{gid}] {m_type} ({pct}) | {title} -> {first_ln}")
