import gzip
import json
import math
import re
from collections import Counter
from itertools import islice
from pathlib import Path
import pronouncing

ROOT = Path("C:/INSTALLS/GUTENBERG")
PL_PATH = ROOT / "paradise_lost_clean.txt"
CORPUS_GZ = ROOT / "corpus" / "gutenberg-poetry-v001.ndjson.gz"
OUT_DIR = ROOT / "output" / "paradise_lost_experiment"
OUT_DIR.mkdir(parents=True, exist_ok=True)

PUNCT_BREAK_RE = re.compile(r"[,;:.!?—-]")
VOWEL_START_RE = re.compile(r"^[aeiouyhAEIOUYH]")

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

POETIC_SYLLABLES = {
    "o'er": (("1", ("OW1", "ER0")),),
    "e'er": (("1", ("EH1", "ER0")),),
    "ne'er": (("1", ("N", "EH1", "ER0")),),
    "whene'er": (("0", ("W", "EH0", "N")), ("1", ("EH1", "ER0"))),
    "whate'er": (("0", ("W", "AH0", "T")), ("1", ("EH1", "ER0"))),
    "where'er": (("0", ("W", "EH0", "R")), ("1", ("EH1", "ER0"))),
    "howe'er": (("0", ("HH", "AW0")), ("1", ("EH1", "ER0"))),
    "'tis": (("0", ("T", "IH0", "Z")),),
    "'twas": (("0", ("T", "W", "AH0", "Z")),),
    "'twere": (("0", ("T", "W", "ER0")),),
    "'twill": (("0", ("T", "W", "IH0", "L")),),
    "'twould": (("0", ("T", "W", "UH0", "D")),),
    "'gainst": (("0", ("G", "EH0", "N", "S", "T")),),
    "'mid": (("0", ("M", "IH0", "D")),),
    "'midst": (("0", ("M", "IH0", "D", "S", "T")),),
    "'mong": (("0", ("M", "AH0", "NG")),),
    "'mongst": (("0", ("M", "AH0", "NG", "S", "T")),),
    "'neath": (("0", ("N", "IY0", "TH")),),
    "'round": (("1", ("R", "AW1", "N", "D")),),
    "'tween": (("0", ("T", "W", "IY0", "N")),),
    "th'": (("0", ("DH",)),),
    "t'": (("0", ("T",)),),
    "heav'n": (("1", ("HH", "EH1", "V", "N")),),
    "ev'n": (("1", ("IY1", "V", "N")),),
    "giv'n": (("1", ("G", "IH1", "V", "N")),),
    "sev'n": (("1", ("S", "EH1", "V", "N")),),
    "fall'n": (("1", ("F", "AO1", "L", "N")),),
    "stol'n": (("1", ("S", "T", "OW1", "L", "N")),),
    "ta'en": (("1", ("T", "EY1", "N")),),
    "e'en": (("1", ("IY1", "N")),),
    "pow'r": (("1", ("P", "AW1", "R")),),
    "flow'r": (("1", ("F", "L", "AW1", "R")),),
    "show'r": (("1", ("SH", "AW1", "R")),),
    "tow'r": (("1", ("T", "AW1", "R")),),
    "spir't": (("1", ("S", "P", "IH1", "R", "T")),),
}

MILTONIC_SYNCOPATED = {
    "heaven": (("1", ("HH", "EH1", "V", "N")),),
    "heavens": (("1", ("HH", "EH1", "V", "N", "Z")),),
    "heavenly": (("1", ("HH", "EH1", "V", "N")), ("0", ("L", "IY0"))),
    "even": (("1", ("IY1", "V", "N")),),
    "seven": (("1", ("S", "EH1", "V", "N")),),
    "given": (("1", ("G", "IH1", "V", "N")),),
    "driven": (("1", ("D", "R", "IH1", "V", "N")),),
    "fallen": (("1", ("F", "AO1", "L", "N")),),
    "stolen": (("1", ("S", "T", "OW1", "L", "N")),),
    "chosen": (("1", ("CH", "OW1", "Z", "N")),),
    "risen": (("1", ("R", "IH1", "Z", "N")),),
    "power": (("1", ("P", "AW1", "R")),),
    "powers": (("1", ("P", "AW1", "R", "Z")),),
    "flower": (("1", ("F", "L", "AW1", "R")),),
    "flowers": (("1", ("F", "L", "AW1", "R", "Z")),),
    "shower": (("1", ("SH", "AW1", "R")),),
    "showers": (("1", ("SH", "AW1", "R", "Z")),),
    "tower": (("1", ("T", "AW1", "R")),),
    "towers": (("1", ("T", "AW1", "R", "Z")),),
    "hour": (("1", ("AW1", "R")),),
    "hours": (("1", ("AW1", "R", "Z")),),
    "spirit": (("1", ("S", "P", "IH1", "R", "T")),),
    "spirits": (("1", ("S", "P", "IH1", "R", "T", "S")),),
    "devil": (("1", ("D", "EH1", "V", "L")),),
    "devils": (("1", ("D", "EH1", "V", "L", "Z")),),
    "evil": (("1", ("IY1", "V", "L")),),
    "evils": (("1", ("IY1", "V", "L", "Z")),),
    "every": (("1", ("EH1", "V")), ("0", ("R", "IY0"))),
    "several": (("1", ("S", "EH1", "V")), ("0", ("R", "AH0", "L"))),
    "general": (("1", ("JH", "EH1", "N")), ("0", ("R", "AH0", "L"))),
    "sovereign": (("1", ("S", "AA1", "V")), ("0", ("R", "IH0", "N"))),
    "conqueror": (("1", ("K", "AA1", "NG")), ("0", ("K", "R", "ER0"))),
    "conquerors": (("1", ("K", "AA1", "NG")), ("0", ("K", "R", "ER0", "Z"))),
    "emperor": (("1", ("EH1", "M")), ("0", ("P", "R", "ER0"))),
    "minister": (("1", ("M", "IH1", "N")), ("0", ("S", "T", "ER0"))),
    "sinister": (("1", ("S", "IH1", "N")), ("0", ("S", "T", "ER0"))),
    "dangerous": (("1", ("D", "EY1", "N")), ("0", ("JH", "R", "AH0", "S"))),
    "prisoner": (("1", ("P", "R", "IH1", "Z")), ("0", ("N", "ER0"))),
    "prisoners": (("1", ("P", "R", "IH1", "Z")), ("0", ("N", "ER0", "Z"))),
    "wondrous": (("1", ("W", "AH1", "N")), ("0", ("D", "R", "AH0", "S"))),
    "wandering": (("1", ("W", "AA1", "N")), ("0", ("D", "R", "IH0", "NG"))),
    "whispering": (("1", ("W", "IH1", "S")), ("0", ("P", "R", "IH0", "NG"))),
    "thundering": (("1", ("TH", "AH1", "N")), ("0", ("D", "R", "IH0", "NG"))),
    "murmuring": (("1", ("M", "ER1")), ("0", ("M", "R", "IH0", "NG"))),
    "gathering": (("1", ("G", "AE1")), ("0", ("DH", "R", "IH0", "NG"))),
    "covering": (("1", ("K", "AH1")), ("0", ("V", "R", "IH0", "NG"))),
    "suffering": (("1", ("S", "AH1")), ("0", ("F", "R", "IH0", "NG"))),
    "offering": (("1", ("AO1")), ("0", ("F", "R", "IH0", "NG"))),
    "glittering": (("1", ("G", "L", "IH1")), ("0", ("T", "R", "IH0", "NG"))),
    "flattering": (("1", ("F", "L", "AE1")), ("0", ("T", "R", "IH0", "NG"))),
    "threatening": (("1", ("TH", "R", "EH1")), ("0", ("T", "N", "IH0", "NG"))),
    "entering": (("1", ("EH1", "N")), ("0", ("T", "R", "IH0", "NG"))),
    "opening": (("1", ("OW1", "P")), ("0", ("N", "IH0", "NG"))),
    "being": (("1", ("B", "IY1", "NG")),),
    "seeing": (("1", ("S", "IY1", "NG")),),
    "doing": (("1", ("D", "UW1", "NG")),),
    "going": (("1", ("G", "OW1", "NG")),),
    "fire": (("1", ("F", "AY1", "R")),),
    "desire": (("0", ("D", "IH0")), ("1", ("Z", "AY1", "R"))),
    "higher": (("1", ("HH", "AY1", "R")),),
}

LONG_VOWELS = frozenset(("AA", "AO", "AW", "AY", "EY", "IY", "OW", "OY", "UW"))
INTERNAL_HIATUS_RE = re.compile(r"[aeiouy][aeiou]", re.IGNORECASE)
WORD_CACHE = {}


def split_phones_into_syllables(phones_str, is_func):
    tokens = tuple(phones_str.split())
    vowel_indices = []
    for idx, tok in enumerate(tokens):
        if tok[-1:].isdigit():
            vowel_indices.append(idx)
    if not vowel_indices:
        return ()

    num_syl = len(vowel_indices)
    syllables = []
    start_idx = 0
    for s_idx, v_idx in enumerate(vowel_indices):
        if s_idx + 1 < num_syl:
            next_v = vowel_indices[s_idx + 1]
            if next_v - v_idx > 1:
                end_idx = next_v - 1
            else:
                end_idx = next_v
        else:
            end_idx = len(tokens)

        syl_phones = tuple(islice(tokens, start_idx, end_idx))
        v_tok = tokens[v_idx]
        s_digit = v_tok[-1]
        if is_func:
            stress = "0"
        elif num_syl == 1:
            stress = "?"
        else:
            stress = "1" if s_digit == "1" else "0"
        syllables.append((stress, syl_phones))
        start_idx = end_idx
    return tuple(syllables)


def analyze_word(raw_word):
    w = raw_word.lower().strip("'")
    if not w:
        return ()
    if w in WORD_CACHE:
        return WORD_CACHE.get(w)
    if w in POETIC_SYLLABLES:
        res = POETIC_SYLLABLES.get(w)
        WORD_CACHE.update({w: res})
        return res

    is_func = w in UNSTRESSED_FUNC_WORDS
    phones_list = pronouncing.phones_for_word(w)
    if not phones_list:
        vowels = re.findall(r"[aeiouy]+", w)
        count = max(1, len(vowels))
        fallback = tuple(("0" if is_func else "?", ("AH0",)) for _ in range(count))
        WORD_CACHE.update({w: fallback})
        return fallback

    first_phones = next(iter(phones_list))
    res = split_phones_into_syllables(first_phones, is_func)
    WORD_CACHE.update({w: res})
    return res
def apply_miltonic_elision(tokens):
    total_syls = sum(len(syls) for _, _, syls in tokens)
    if total_syls <= 10:
        return tokens, 0

    elisions_applied = 0
    working = list(tokens)

    idx = 0
    while idx < len(working) and total_syls > 10:
        w_txt, has_punct, syls = working[idx]
        low = w_txt.lower().strip("'")
        if low in MILTONIC_SYNCOPATED:
            new_syls = MILTONIC_SYNCOPATED.get(low)
            saved = len(syls) - len(new_syls)
            if saved > 0:
                working[idx] = (w_txt, has_punct, new_syls)
                total_syls -= saved
                elisions_applied += saved
        idx += 1

    idx = 0
    while idx + 1 < len(working) and total_syls > 10:
        w_txt, has_punct, syls = working[idx]
        next_w, _, _ = working[idx + 1]
        low = w_txt.lower().strip("'")
        if not has_punct and VOWEL_START_RE.match(next_w):
            if low in ("the", "to") and len(syls) == 1:
                working[idx] = (w_txt, has_punct, ())
                total_syls -= 1
                elisions_applied += 1
            elif len(syls) >= 2 and low[-1:] in ("a", "e", "i", "o", "u", "y"):
                last_st, _ = syls[-1]
                if last_st == "0":
                    working[idx] = (w_txt, has_punct, tuple(islice(syls, 0, len(syls) - 1)))
                    total_syls -= 1
                    elisions_applied += 1
        idx += 1

    idx = 0
    while idx < len(working) and total_syls > 10:
        w_txt, has_punct, syls = working[idx]
        if len(syls) >= 3 and INTERNAL_HIATUS_RE.search(w_txt):
            s_idx = 0
            merged = []
            did_merge = False
            while s_idx < len(syls):
                st, phs = syls[s_idx]
                if not did_merge and s_idx + 1 < len(syls):
                    nxt_st, nxt_phs = syls[s_idx + 1]
                    if nxt_phs and next(iter(nxt_phs))[-1:].isdigit() and st == "0" and nxt_st == "0":
                        merged.append(("0", phs + nxt_phs))
                        s_idx += 2
                        did_merge = True
                        total_syls -= 1
                        elisions_applied += 1
                        continue
                merged.append((st, phs))
                s_idx += 1
            if did_merge:
                working[idx] = (w_txt, has_punct, tuple(merged))
        idx += 1

    cleaned = tuple((w, p, s) for w, p, s in working if len(s) > 0)
    return cleaned, elisions_applied


def tokenize_line(line):
    tokens = []
    for match in re.finditer(r"([A-Za-z']+)([^A-Za-z']*)", line):
        word_txt = match.group(1)
        trailing = match.group(2)
        has_punct = bool(PUNCT_BREAK_RE.search(trailing))
        syls = analyze_word(word_txt)
        if syls:
            tokens.append((word_txt, has_punct, syls))
    return apply_miltonic_elision(tuple(tokens))


def compute_quantitative_weights(flat_syls):
    weights = []
    total = len(flat_syls)
    for idx, item in enumerate(flat_syls):
        _, phones, _, _, punct_after = item
        vowel_base = "AH"
        coda_consonants = 0
        seen_vowel = False
        for ph in phones:
            if ph[-1:].isdigit():
                vowel_base = ph[:-1]
                seen_vowel = True
            elif seen_vowel:
                coda_consonants += 1

        onset_next = 0
        if idx + 1 < total and not punct_after:
            _, next_phones, _, _, _ = flat_syls[idx + 1]
            for ph in next_phones:
                if ph[-1:].isdigit():
                    break
                onset_next += 1
        elif idx + 1 == total or punct_after:
            onset_next = 1 if coda_consonants >= 1 else 0

        cluster_len = coda_consonants + onset_next
        if vowel_base in LONG_VOWELS or cluster_len >= 2:
            weights.append("H")
        else:
            weights.append("L")
    return "".join(weights)


def resolve_stress_string(flat_syls):
    resolved = []
    for idx, item in enumerate(flat_syls):
        st, _, _, _, _ = item
        if st == "?":
            resolved.append("1" if (idx % 2 == 1) else "0")
        else:
            resolved.append(st)
    return "".join(resolved)


def is_strict_iambic_10(stress_str):
    if len(stress_str) not in (10, 11):
        return False
    core = stress_str[:10]
    idx = 0
    while idx < 10:
        expected = "0" if (idx % 2 == 0) else "1"
        actual = core[idx]
        if idx == 0 and core.startswith("10"):
            idx += 2
            continue
        if actual != expected:
            return False
        idx += 1
    return True


def score_caesura_at(flat_syls, tokens, target_syl_1based):
    idx0 = target_syl_1based - 1
    if idx0 >= len(flat_syls):
        return 0
    st, _, w_idx, is_word_end, has_punct = flat_syls[idx0]
    if not is_word_end or st == "0":
        return 0

    w_txt, _, _ = tokens[w_idx]
    if w_txt.lower() in TIGHT_CLITIC_HEADS:
        return 0

    if has_punct:
        return 3
    if w_idx + 1 < len(tokens):
        next_w, _, _ = tokens[w_idx + 1]
        if next_w.lower() in CLAUSE_STARTERS:
            return 2
    return 1
def scan_lines(lines_iter):
    stats = Counter()
    beat_heavy_sums = Counter()
    residual_examples = []

    for raw in lines_iter:
        line = raw.strip()
        if not line or len(line) < 12:
            continue
        if re.match(r"^(BOOK|Book)\s+[IVXLCDM0-9]+", line):
            continue

        tokens, elisions = tokenize_line(line)
        if elisions > 0:
            stats["elided_lines"] += 1

        flat_syls = []
        for w_idx, tok in enumerate(tokens):
            _, has_punct, syls = tok
            s_len = len(syls)
            for s_i, s_pair in enumerate(syls):
                st, phs = s_pair
                is_end = (s_i + 1 == s_len)
                punct_after = has_punct and is_end
                flat_syls.append((st, phs, w_idx, is_end, punct_after))

        n_syl = len(flat_syls)
        stats["total_lines"] += 1
        if n_syl not in (10, 11):
            stats["non_decasyllabic"] += 1
            continue

        stats["decasyllabic_lines"] += 1
        if n_syl == 10:
            stats["exact_10_lines"] += 1
        else:
            stats["feminine_11_lines"] += 1

        stress_str = resolve_stress_string(tuple(flat_syls))
        weight_str = compute_quantitative_weights(tuple(flat_syls))

        beat_count = stress_str[:10].count("1")
        heavy_count = weight_str[:10].count("H")
        stats[f"beats_{beat_count}"] += 1
        beat_heavy_sums[f"heavy_sum_{beat_count}"] += heavy_count

        syl10_stressed = (next(islice(stress_str, 9, 10)) == "1")
        syl10_heavy = (next(islice(weight_str, 9, 10)) == "H")
        if syl10_stressed:
            stats["anchor10_stress"] += 1
        if syl10_heavy:
            stats["anchor10_heavy"] += 1

        p4 = score_caesura_at(tuple(flat_syls), tokens, 4)
        p6 = score_caesura_at(tuple(flat_syls), tokens, 6)
        if p4 >= 2:
            stats["pivot4_strong"] += 1
        if p6 >= 2:
            stats["pivot6_strong"] += 1

        if beat_count in (3, 4) and syl10_stressed and (p4 >= 1 or p6 >= 1):
            stats["bridges_3_4_anchored"] += 1

        has_stress_choriamb = ("1001" in stress_str)
        has_quant_choriamb = ("HLLH" in weight_str)
        has_stress_ionic = ("0011" in stress_str)
        has_quant_ionic = ("LLHH" in weight_str)

        if has_stress_choriamb:
            stats["stress_choriamb_1001"] += 1
        if has_quant_choriamb:
            stats["quant_choriamb_HLLH"] += 1
        if has_stress_ionic:
            stats["stress_ionic_0011"] += 1
        if has_quant_ionic:
            stats["quant_ionic_LLHH"] += 1

        if is_strict_iambic_10(stress_str):
            stats["strict_iambic_pass"] += 1
        else:
            stats["iambic_friction_residual"] += 1
            anchored_hendeca = syl10_stressed and (p4 >= 1 or p6 >= 1)
            if anchored_hendeca:
                stats["residual_anchored_4_6_10"] += 1
            if anchored_hendeca and (has_stress_choriamb or has_quant_choriamb or has_stress_ionic or has_quant_ionic):
                stats["residual_hendeca_with_classical_foot"] += 1
                if len(residual_examples) < 10:
                    residual_examples.append((line, stress_str, weight_str, p4, p6))

    return stats, beat_heavy_sums, residual_examples


def two_prop_z(k1, n1, k2, n2):
    p1 = k1 / max(1, n1)
    p2 = k2 / max(1, n2)
    p_pool = (k1 + k2) / max(1, n1 + n2)
    se = math.sqrt(max(1e-12, p_pool * (1.0 - p_pool) * (1.0 / max(1, n1) + 1.0 / max(1, n2))))
    z = (p1 - p2) / se
    odds1 = p1 / max(1e-9, 1.0 - p1)
    odds2 = p2 / max(1e-9, 1.0 - p2)
    or_val = odds1 / max(1e-9, odds2)
    return p1 * 100.0, p2 * 100.0, z, or_val


def extract_gid_lines(target_gid):
    out = []
    with gzip.open(CORPUS_GZ, "rt", encoding="utf-8") as f:
        for raw in f:
            rec = json.loads(raw)
            if str(rec.get("gid", "")).strip() == target_gid:
                out.append(rec.get("s", ""))
    return tuple(out)


with PL_PATH.open("r", encoding="utf-8") as f:
    pl_lines = tuple(f.readlines())

pl_s, pl_h, pl_ex = scan_lines(pl_lines)
pope_s, pope_h, _ = scan_lines(extract_gid_lines("2428"))

n_pl = pl_s["decasyllabic_lines"]
n_po = pope_s["decasyllabic_lines"]

print(f"\n================ STATISTICAL COMPARISON: MILTON (N={n_pl}) vs POPE (N={n_po}) ================")
print(f"Milton Isometric 10/11-syl: {n_pl}/{pl_s['total_lines']} ({100.0*n_pl/pl_s['total_lines']:.1f}%) | Exact 10: {pl_s['exact_10_lines']} | Elided: {pl_s['elided_lines']}")
print(f"Pope   Isometric 10/11-syl: {n_po}/{pope_s['total_lines']} ({100.0*n_po/pope_s['total_lines']:.1f}%) | Exact 10: {pope_s['exact_10_lines']} | Elided: {pope_s['elided_lines']}\n")

metrics = (
    ("Iambic-Friction Residual (Zero-Err)", "iambic_friction_residual", n_pl, n_po),
    ("Strong Pivot 6 (a maiore)", "pivot6_strong", n_pl, n_po),
    ("Strong Pivot 4 (a minore)", "pivot4_strong", n_pl, n_po),
    ("Accentual Choriamb (1001)", "stress_choriamb_1001", n_pl, n_po),
    ("Quantitative Choriamb (HLLH)", "quant_choriamb_HLLH", n_pl, n_po),
    ("Accentual Ionic Minor (0011)", "stress_ionic_0011", n_pl, n_po),
    ("Quantitative Ionic Minor (LLHH)", "quant_ionic_LLHH", n_pl, n_po),
    ("Bridges 3-Beat Lines", "beats_3", n_pl, n_po),
    ("Bridges 3/4-Beat w/ 4/6+10 Anchor", "bridges_3_4_anchored", n_pl, n_po),
    ("Residual w/ 4/6 + 10 Anchor", "residual_anchored_4_6_10", n_pl, n_po),
    ("Residual Anchored + ClassFoot", "residual_hendeca_with_classical_foot", n_pl, n_po),
)

print(f"{'METRIC':<36} | {'MILTON':>7} | {'POPE':>7} | {'Z-SCORE':>8} | {'ODDS RATIO':>10}")
print("-" * 80)
for name, key, d1, d2 in metrics:
    p1, p2, z, or_v = two_prop_z(pl_s[key], d1, pope_s[key], d2)
    print(f"{name:<36} | {p1:>6.1f}% | {p2:>6.1f}% | {z:>+8.2f} | {or_v:>9.2f}x")

print("\n--- SAMPLE REFINED RESIDUAL LINES (True Liaison W: + Anchored 4/6 + 10) ---")
for ln, st_s, wt_s, p4, p6 in pl_ex:
    print(f"  [P4={p4} P6={p6}] S:{st_s} | W:{wt_s} | {ln}")
