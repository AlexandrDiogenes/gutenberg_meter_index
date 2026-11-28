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
REPORT_CSV = OUT_DIR / "spectrometer_12line" / "AS_And_Hendecasyllabic_Hits.csv"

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


def analyze_word_for_templates(raw_word):
    # Returns tuple of (stress_char, onset_key) per syllable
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
        onset = "VOWEL" if w[:1] in "aeiouy" else w[:1]
        res = tuple(("0" if is_func else "?", onset) for _ in range(cnt))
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
        # Determine onset phoneme for alliteration
        first_ph = next(iter(syl_phs)) if syl_phs else "AA0"
        if first_ph[-1:].isdigit():
            onset_key = "VOWEL"
        else:
            onset_key = first_ph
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
    # Returns tuple of (word_txt, has_punct, syls_tuple)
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
    # Each entry: (resolved_stress, onset_key, w_idx, is_word_end, punct_after)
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
    # Strict 11-syllable Catullan Phalaecean: [11|10|01] + 100 + 10 + 10 + 10
    if len(stress_str) != 11:
        return False
    base = "".join(islice(stress_str, 0, 2))
    tail = "".join(islice(stress_str, 2, 11))
    return (base in ("11", "10", "01")) and (tail == "100101010")


def is_standard_iambic_fem11(stress_str):
    if len(stress_str) != 11:
        return False
    # Reject standard 01 01 01 01 01 0 (or initial trochaic inversion 10 01 01 01 01 0)
    tail = "".join(islice(stress_str, 2, 11))
    head = "".join(islice(stress_str, 0, 2))
    return (head in ("01", "10")) and (tail == "010101010")


def is_loose_endecasillabo_line(flat_syls, tokens, stress_str):
    if len(stress_str) != 11:
        return False
    if is_standard_iambic_fem11(stress_str):
        return False
    # Terminal cadence lock: 10th syllable = '1', 11th syllable = '0'
    if "".join(islice(stress_str, 9, 11)) != "10":
        return False
    # Must have a 4th-syllable (a minore) or 6th-syllable (a maiore) caesural pivot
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
    # Require 4 primary lifts (2 in a-verse + 2 in b-verse) with structural head-stave alliteration
    lift_positions = []
    for idx, item in enumerate(flat_syls):
        st, onset, w_idx, is_end, p_after = item
        if st == "1":
            lift_positions.append((idx, onset, w_idx, is_end, p_after))

    if len(lift_positions) != 4:
        return False

    # Check midline caesura between lift 2 (index 1) and lift 3 (index 2):
    # Validated by punctuation break, word boundary separation, or lone stress collision (idx2 - idx1 == 1)
    a1, a2, b1, b2 = lift_positions
    _, on_a1, _, _, _ = a1
    idx_l2, on_a2, w_l2, end_l2, punct_l2 = a2
    idx_l3, on_b1, w_l3, _, _ = b1
    _, on_b2, _, _, _ = b2
    if w_l2 == w_l3:
        return False

    has_caesura = punct_l2 or (idx_l3 - idx_l2 == 1) or (w_l3 - w_l2 >= 1)
    if not has_caesura:
        return False

    # Germanic head-stave rule: b1 (first lift of b-verse) must alliterate with a1 or a2;
    # b2 must NOT alliterate with b1 (forbids AA|AA over-alliteration)
    b1_links_a = (on_b1 == on_a1) or (on_b1 == on_a2)
    b2_avoids_b1 = (on_b2 != on_b1)
    return b1_links_a and b2_avoids_b1


def evaluate_window(lines):
    valid_lines = [ln.strip() for ln in lines if ln and len(ln.strip()) >= 10]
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

        # Cascade: Strict Phalaecean first -> Second chance at Loose Endecasillabo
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

    # Gate 1 >= 51% clearance check
    if pct_strict >= 51.0:
        return ("Hendecasyllabic_Phalaecean_Strict", pct_strict, total)
    if pct_loose >= 51.0:
        return ("Hendecasyllabic_Endecasillabo_Loose", pct_loose, total)
    if pct_as >= 51.0:
        return ("AS_Accentual_Alliterative", pct_as, total)
    return None


hits = []
summary = Counter()

# 1. Smoke-test on Known_Benchmark_Hits.jsonl (includes Chesterton's White Horse)
if BENCH_FILE.exists():
    with BENCH_FILE.open("r", encoding="utf-8") as f:
        for raw in f:
            rec = json.loads(raw)
            res = evaluate_window(rec.get("sample_lines", ()))
            if res:
                m_type, pct, n_ln = res
                hits.append(("Benchmark", rec.get("gid"), rec.get("benchmark_title", ""), m_type, f"{pct:.1f}%", n_ln, next(iter(rec.get("sample_lines", ("",))))))
                summary[("Benchmark", m_type)] += 1

# 2. Scan Ranked_12Line_Candidates.jsonl across M0, MH, M1, M2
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
                m_type, pct, n_ln = res
                hits.append((grade, rec.get("gid"), rec.get("nearest_poem_header", ""), m_type, f"{pct:.1f}%", n_ln, next(iter(lines), "")))
                summary[(grade, m_type)] += 1

# 3. Scan Duple_Mixed_Parity_Review.jsonl for phase-shifted Strict Phalaecean poems
if MIXED_PARITY_FILE.exists():
    with MIXED_PARITY_FILE.open("r", encoding="utf-8") as f:
        for raw in f:
            rec = json.loads(raw)
            lines = rec.get("lines", ())
            res = evaluate_window(lines)
            if res:
                m_type, pct, n_ln = res
                if "Hendecasyllabic" in m_type:
                    hits.append(("MixedParity", rec.get("gid"), f"Line {rec.get('start_line')}", m_type, f"{pct:.1f}%", n_ln, next(iter(lines), "")))
                    summary[("MixedParity", m_type)] += 1

with REPORT_CSV.open("w", encoding="utf-8", newline="") as out_f:
    w = csv.writer(out_f)
    w.writerow(("Source_Tier", "GID", "Header_Or_Title", "New_Template_Match", "Match_Pct", "Window_Lines", "First_Line"))
    for row in hits:
        w.writerow(row)

print("\n================ NEW TEMPLATE DETECTOR SUMMARY ================")
for (tier, m_type), cnt in sorted(summary.items()):
    print(f"  {tier:<14} | {m_type:<36} | Hits: {cnt}")
print(f"\nTotal new template matches saved to: {REPORT_CSV}")
print("\n--- TOP 15 SAMPLE HITS ---")
for tier, gid, title, m_type, pct, n_ln, first_ln in islice(hits, 15):
    print(f"  [{tier} | gid:{gid}] {m_type} ({pct}) | {title} -> {first_ln}")
