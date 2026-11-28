import gzip
import json
import re
from collections import Counter
from itertools import islice
from pathlib import Path

try:
    import pronouncing
except ImportError:
    raise ImportError("Please install pronouncing: pip install pronouncing")

ROOT = Path("C:/INSTALLS/GUTENBERG")
CORPUS_GZ = ROOT / "corpus" / "gutenberg-poetry-v001.ndjson.gz"
TRIAGE_FILE = ROOT / "output" / "NonDuple_Remaining_For_Triage.jsonl"
OUT_DIR = ROOT / "output" / "spectrometer_12line"
RULES_MD = ROOT / "output" / "Book1_Morphological_Rules_Index.md"

WORD_RE = re.compile(r"[A-Za-z']+")
STRESS_CACHE = {}

UNSTRESSED_FUNC_WORDS = frozenset((
    "a", "an", "the", "and", "or", "but", "nor", "for", "yet", "so",
    "of", "to", "in", "on", "at", "by", "with", "from", "as", "into",
    "is", "am", "are", "was", "were", "be", "been", "being",
    "has", "have", "had", "do", "does", "did", "shall", "will", "would",
    "can", "could", "may", "might", "must", "should",
    "my", "thy", "his", "her", "its", "our", "your", "their",
    "that", "which", "who", "whom", "whose", "than", "if", "though"
))

METERS = (
    ("Dactylic", "100", "00", False, True, False, False),
    ("Anapestic", "001", "00", True, False, True, False),
    ("Amphibrachic", "010", "00", False, False, False, True),
    ("Choriambic", "1001", "11", False, False, False, False),
    ("Ionic_Minor", "0011", "11", False, False, False, False),
    ("Ionic_Major", "1100", "11", False, False, False, False),
    ("Amphimacer", "101", "11", False, False, False, False),
    ("Bacchius", "011", "11", False, False, False, False),
    ("Antibacchius", "110", "11", False, False, False, False),
)


def word_stress_pattern(word):
    w = word.lower().strip("'")
    if not w:
        return ""
    if w in STRESS_CACHE:
        return STRESS_CACHE.get(w)
    if w in UNSTRESSED_FUNC_WORDS:
        STRESS_CACHE.update({w: "0"})
        return "0"
    phones_list = pronouncing.phones_for_word(w)
    if not phones_list:
        vowels = re.findall(r"[aeiouy]+", w)
        approx = "?" * max(1, len(vowels))
        STRESS_CACHE.update({w: approx})
        return approx
    first_phones = next(iter(phones_list))
    raw_stresses = pronouncing.stresses(first_phones)
    if len(raw_stresses) == 1:
        STRESS_CACHE.update({w: "?"})
        return "?"
    cleaned = "".join("1" if ch == "1" else "0" for ch in raw_stresses)
    STRESS_CACHE.update({w: cleaned})
    return cleaned


def encode_line(text):
    words = WORD_RE.findall(text)
    if not words:
        return ""
    return "".join(word_stress_pattern(w) for w in words if word_stress_pattern(w))


def match_template(line_str, unit, proof_type, allow_iamb_head=False, allow_catalexis=False, require_high_end=False, require_low_end=False):
    n = len(line_str)
    ulen = len(unit)
    if n < ulen:
        return False, True, 0, 0
    if proof_type == "00" and "00" not in line_str:
        return False, True, 0, 0
    if proof_type == "11" and "11" not in line_str:
        return False, True, 0, 0
    if require_high_end and line_str.endswith("0"):
        return False, True, 0, 0
    if require_low_end and line_str.endswith("1"):
        return False, True, 0, 0

    def check_core(sub):
        if not sub:
            return True, False, 0
        overruled = 0
        core_feet = 0
        idx = 0
        slen = len(sub)
        while idx < slen:
            rem = slen - idx
            if rem < ulen:
                if allow_catalexis:
                    tail_unit = "".join(islice(unit, rem))
                    for ch_s, ch_u in zip(islice(sub, idx, slen), tail_unit):
                        if ch_s == "1" and ch_u == "0":
                            return False, True, 0
                    core_feet += 1
                    break
                return False, True, 0
            chunk = "".join(islice(sub, idx, idx + ulen))
            for ch_s, ch_u in zip(chunk, unit):
                if ch_s == "1" and ch_u == "0":
                    return False, True, 0
                if ch_s == "0" and ch_u == "1":
                    overruled += 1
            core_feet += 1
            idx += ulen
        return True, (overruled > 0), core_feet

    ok0, ov0, cf0 = check_core(line_str)
    if ok0:
        return True, ov0, cf0, cf0

    if allow_iamb_head and n >= 2 + ulen:
        head2 = "".join(islice(line_str, 2))
        if head2 in ("01", "?1", "0?", "??"):
            rest = "".join(islice(line_str, 2, n))
            ok_h, ov_h, cf_h = check_core(rest)
            if ok_h and cf_h >= 2:
                return True, ov_h, cf_h, cf_h + 1

    return False, True, 0, 0
def evaluate_encoded(encoded):
    total = len(encoded)
    if total < 4:
        return "Duple_or_Mixed", "M0", 0.0, 0.0

    best_m = "Duple_or_Mixed"
    best_g1 = 0.0
    best_fin = 0.0
    best_ov = True

    for m_name, unit, proof, iamb_h, cat, hi_e, lo_e in METERS:
        if m_name == "Amphibrachic":
            low_ends = sum(1 for s in encoded if s.endswith("0"))
            if (low_ends / total) < 0.80:
                continue

        g1_hits = 0
        g2_hits = 0
        any_ov = False
        target_feet_sum = 0
        total_feet_sum = 0

        for s in encoded:
            ok1, ov1, tf1, totf1 = match_template(s, unit, proof, False, cat, hi_e, lo_e)
            if ok1:
                g1_hits += 1
                g2_hits += 1
                target_feet_sum += tf1
                total_feet_sum += totf1
                if ov1:
                    any_ov = True
            elif iamb_h:
                ok2, ov2, tf2, totf2 = match_template(s, unit, proof, True, cat, hi_e, lo_e)
                if ok2:
                    g2_hits += 1
                    target_feet_sum += tf2
                    total_feet_sum += totf2
                    if ov2:
                        any_ov = True

        if total_feet_sum > 0 and (target_feet_sum / total_feet_sum) < 0.51:
            continue

        g1_pct = (g1_hits / total) * 100.0
        g2_pct = (g2_hits / total) * 100.0
        fin_pct = g1_pct if g1_pct < 51.0 else (min(89.9, g2_pct) if g2_pct > g1_pct else g1_pct)

        if fin_pct > best_fin or (fin_pct == best_fin and g1_pct > best_g1):
            best_m = m_name
            best_g1 = g1_pct
            best_fin = fin_pct
            best_ov = any_ov

    if best_g1 >= 90.0 and not best_ov:
        grade = "M4"
    elif best_fin >= 75.0:
        grade = "M3"
    elif best_fin >= 51.0:
        grade = "M2"
    elif best_fin >= 35.0:
        grade = "M1"
    else:
        grade = "M0"

    return best_m, grade, round(best_g1, 1), round(best_fin, 1)


def score_with_seam_trim(win_lines, enc_lines):
    m_full, g_full, g1_full, fin_full = evaluate_encoded(enc_lines)
    trimmed = False

    if len(enc_lines) >= 5:
        first_len = len(next(iter(enc_lines)))
        rest_enc = tuple(islice(enc_lines, 1, len(enc_lines)))
        sorted_rest = sorted(len(s) for s in rest_enc)
        med_rest = next(islice(sorted_rest, len(sorted_rest) // 2, len(sorted_rest) // 2 + 1))

        if abs(first_len - med_rest) >= 3:
            m_trim, g_trim, g1_trim, fin_trim = evaluate_encoded(rest_enc)
            if fin_trim >= 75.0 and fin_trim > fin_full:
                trimmed = True
                return (
                    m_trim, g_trim, g1_trim, fin_trim,
                    tuple(islice(win_lines, 1, len(win_lines))),
                    rest_enc,
                    trimmed,
                )

    return m_full, g_full, g1_full, fin_full, win_lines, enc_lines, trimmed


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    if RULES_MD.exists():
        txt = RULES_MD.read_text(encoding="utf-8")
        if "(010 | 100)" in txt:
            RULES_MD.write_text(txt.replace("(010 | 100)", "(010 + 100)"), encoding="utf-8")

    clusters = []
    with TRIAGE_FILE.open("r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            rec = json.loads(line)
            if int(rec.get("block_count", 0)) >= 2:
                clusters.append(rec)

    line_targets = {}
    for idx, cl in enumerate(clusters):
        s_line = int(cl.get("start_line", 0))
        e_line = int(cl.get("end_line", 0))
        w_end = min(e_line + 1, s_line + 12)
        for ln in range(s_line, w_end):
            line_targets.setdefault(ln, []).append(idx)

    max_ln = max(line_targets.keys()) if line_targets else 0
    fetched = {}
    with gzip.open(CORPUS_GZ, "rt", encoding="utf-8", errors="replace") as gz:
        for line_idx, raw in enumerate(gz, 1):
            if line_idx > max_ln:
                break
            hits = line_targets.get(line_idx)
            if hits:
                txt = json.loads(raw).get("s", "").strip()
                if txt:
                    for cl_idx in hits:
                        fetched.setdefault(cl_idx, []).append(txt)

    grade_order = {"M4": 0, "M3": 1, "M2": 2, "M1": 3, "M0": 4}
    scored = []
    trim_count = 0
    counts = Counter()

    for idx, cl in enumerate(clusters):
        raw_win = tuple(fetched.get(idx, ()))
        w_clean = tuple(ln for ln in raw_win if len(encode_line(ln)) >= 4)
        e_clean = tuple(encode_line(ln) for ln in w_clean)

        best_m, best_g, best_g1, best_fin, final_w, final_e, was_trimmed = score_with_seam_trim(w_clean, e_clean)
        if was_trimmed:
            trim_count += 1
        counts[best_g] += 1

        out_rec = dict(cl)
        out_rec.update({
            "detected_meter": best_m,
            "fujita_grade": best_g,
            "gate1_pct": best_g1,
            "final_pct": best_fin,
            "onset_trimmed": was_trimmed,
            "window_lines": final_w,
            "encoded_lines": final_e,
        })
        scored.append(out_rec)

    scored.sort(key=lambda r: (grade_order.get(r.get("fujita_grade", "M0"), 9), -r.get("final_pct", 0.0), -r.get("gate1_pct", 0.0)))

    out_path = OUT_DIR / "Ranked_12Line_Candidates.jsonl"
    with out_path.open("w", encoding="utf-8") as wf:
        for r in scored:
            wf.write(json.dumps(r, ensure_ascii=False) + "\n")

    print(f"Updated spectrometer complete ({len(scored)} clusters).")
    print(f"Fujita Tier Counts -> M4: {counts['M4']} | M3: {counts['M3']} | M2: {counts['M2']} | M1: {counts['M1']} | M0: {counts['M0']}")
    print(f"Triggered Line-1 Corpus-Seam Trims applied: {trim_count}")
    print(f"Fixed Markdown pipe in: {RULES_MD}")


if __name__ == "__main__":
    main()
