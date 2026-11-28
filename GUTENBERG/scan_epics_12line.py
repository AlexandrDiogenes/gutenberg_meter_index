import gzip
import json
import re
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
        return False, True
    if proof_type == "00" and "00" not in line_str:
        return False, True
    if proof_type == "11" and "11" not in line_str:
        return False, True
    if require_high_end and line_str.endswith("0"):
        return False, True
    if require_low_end and line_str.endswith("1"):
        return False, True

    def check_core(sub):
        if not sub:
            return True, False
        overruled = 0
        idx = 0
        slen = len(sub)
        while idx < slen:
            rem = slen - idx
            if rem < ulen:
                if allow_catalexis:
                    tail_unit = "".join(islice(unit, rem))
                    for ch_s, ch_u in zip(islice(sub, idx, slen), tail_unit):
                        if ch_s == "1" and ch_u == "0":
                            return False, True
                    break
                return False, True
            chunk = "".join(islice(sub, idx, idx + ulen))
            for ch_s, ch_u in zip(chunk, unit):
                if ch_s == "1" and ch_u == "0":
                    return False, True
                if ch_s == "0" and ch_u == "1":
                    overruled += 1
            idx += ulen
        return True, (overruled > 0)

    ok0, ov0 = check_core(line_str)
    if ok0:
        return True, ov0

    if allow_iamb_head and n >= 2 + ulen:
        head2 = "".join(islice(line_str, 2))
        if head2 in ("01", "?1", "0?", "??"):
            rest = "".join(islice(line_str, 2, n))
            ok_h, ov_h = check_core(rest)
            if ok_h:
                return True, ov_h

    return False, True


def score_window(lines):
    encoded = tuple(encode_line(ln) for ln in lines if len(encode_line(ln)) >= 4)
    total = len(encoded)
    if total < 4:
        return "Unclassified", "M0", 0.0, 0.0

    meters = (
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

    best_m = "Duple_or_Mixed"
    best_g1 = 0.0
    best_fin = 0.0
    best_ov = True

    for m_name, unit, proof, iamb_h, cat, hi_e, lo_e in meters:
        if m_name == "Amphibrachic":
            low_ends = sum(1 for s in encoded if s.endswith("0"))
            if (low_ends / total) < 0.80:
                continue
        g1_hits = 0
        g2_hits = 0
        any_ov = False
        for s in encoded:
            ok1, ov1 = match_template(s, unit, proof, False, cat, hi_e, lo_e)
            if ok1:
                g1_hits += 1
                g2_hits += 1
                if ov1:
                    any_ov = True
            elif iamb_h:
                ok2, ov2 = match_template(s, unit, proof, True, cat, hi_e, lo_e)
                if ok2:
                    g2_hits += 1
                    if ov2:
                        any_ov = True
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


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    singles = []
    with TRIAGE_FILE.open("r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            rec = json.loads(line)
            if int(rec.get("block_count", 0)) == 1:
                span = int(rec.get("end_line", 0)) - int(rec.get("start_line", 0)) + 1
                rec.update({"_span": span})
                singles.append(rec)

    singles.sort(key=lambda r: r.get("_span", 0), reverse=True)
    epics = tuple(islice(singles, 25))
    print(f"Auditing top {len(epics)} longest single-block continuous poems (spans {epics[-1].get('_span')} to {epics[0].get('_span')} lines)...")

    line_targets = {}
    for idx, ep in enumerate(epics):
        s_line = int(ep.get("start_line", 0))
        e_line = int(ep.get("end_line", 0))
        w1_start = s_line
        w1_end = min(e_line + 1, s_line + 12)
        for ln in range(w1_start, w1_end):
            line_targets.setdefault(ln, []).append((idx, 1))
        if e_line - s_line >= 24:
            mid = (s_line + e_line) // 2
            for ln in range(mid, min(e_line + 1, mid + 12)):
                line_targets.setdefault(ln, []).append((idx, 2))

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
                    for ep_idx, win_num in hits:
                        fetched.setdefault((ep_idx, win_num), []).append(txt)

    out_path = OUT_DIR / "Continuous_Epics_Scored.jsonl"
    print("\n=== TOP 25 CONTINUOUS SINGLE-BLOCK POEMS 12-LINE AUDIT ===")
    with out_path.open("w", encoding="utf-8") as wf:
        for idx, ep in enumerate(epics):
            w1 = fetched.get((idx, 1), ())
            w2 = fetched.get((idx, 2), ())
            m1, g1, g1_p1, fin_p1 = score_window(w1)
            m2, g2, g1_p2, fin_p2 = score_window(w2) if w2 else (m1, g1, g1_p1, fin_p1)

            if fin_p2 > fin_p1:
                best_m, best_g, best_g1, best_fin, sample = m2, g2, g1_p2, fin_p2, w2
            else:
                best_m, best_g, best_g1, best_fin, sample = m1, g1, g1_p1, fin_p1, w1

            span = ep.get("_span", 0)
            title = str(ep.get("nearest_poem_header") or ep.get("book_info", ""))
            short_title = "".join(islice(title, 55))
            print(f"{idx+1:02d} | CID:{ep.get('cluster_id')} | GID:{ep.get('gid')} | Span:{span} | {best_m} -> {best_g} (G1:{best_g1}% / Fin:{best_fin}%) | {short_title}")
            if best_g in ("M4", "M3", "M2"):
                for sln in islice(sample, 4):
                    print(f"     > {sln}")

            rec_out = dict(ep)
            rec_out.update({
                "detected_meter": best_m,
                "fujita_grade": best_g,
                "gate1_pct": best_g1,
                "final_pct": best_fin,
                "sample_lines": sample,
            })
            wf.write(json.dumps(rec_out, ensure_ascii=False) + "\n")

    print(f"\nSaved full epic audit to: {out_path}")


if __name__ == "__main__":
    main()
