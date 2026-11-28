import gzip
import json
import math
import re
from itertools import islice
from pathlib import Path
import scan_paradise_lost_hendecasyllabic as pl_mod
import italian_endecasillabo_scanner as it_mod

ROOT = Path("C:/INSTALLS/GUTENBERG")
CORPUS_GZ = ROOT / "corpus" / "gutenberg-poetry-v001.ndjson.gz"
PL_PATH = ROOT / "paradise_lost_clean.txt"
DANTE_PATH = ROOT / "Dante_Divine_Comedy.txt"


def joint_english_score(lines_iter):
    total_iso = 0
    joint_hits = 0
    for raw in lines_iter:
        line = raw.strip()
        if not line or len(line) < 12:
            continue
        if re.match(r"^(BOOK|Book)\s+[IVXLCDM0-9]+", line):
            continue
        tokens, _ = pl_mod.tokenize_line(line)
        flat = []
        for w_idx, (_, has_punct, syls) in enumerate(tokens):
            s_len = len(syls)
            for s_i, (st, phs) in enumerate(syls):
                is_end = (s_i + 1 == s_len)
                flat.append((st, phs, w_idx, is_end, has_punct and is_end))
        if len(flat) not in (10, 11):
            continue
        total_iso += 1
        s_str = pl_mod.resolve_stress_string(tuple(flat))
        if pl_mod.is_strict_iambic_10(s_str):
            continue
        a10 = (next(islice(s_str, 9, 10)) == "1")
        p4 = pl_mod.score_caesura_at(tuple(flat), tokens, 4)
        p6 = pl_mod.score_caesura_at(tuple(flat), tokens, 6)
        has_foot = ("1001" in s_str) or ("0011" in s_str)
        if a10 and (p4 >= 1 or p6 >= 1) and has_foot:
            joint_hits += 1
    return total_iso, joint_hits


def joint_dante_score(dante_path):
    with dante_path.open("r", encoding="utf-8", errors="replace") as f:
        raw_lines = tuple(ln.rstrip("\r\n").replace("\u2019", "'").replace("\u2018", "'") for ln in f)
    started = False
    total_iso = 0
    joint_hits = 0
    for ln in raw_lines:
        s = ln.strip()
        if not started:
            if "nel mezzo del cammin" in s.lower():
                started = True
            else:
                continue
        if "end of the project gutenberg" in s.lower() or "character set" in s.lower():
            break
        if not s or len(s) < 12 or re.match(r"^(INFERNO|PURGATORIO|PARADISO|Inferno|Purgatorio|Paradiso|Canto|CANTO)\b", s):
            continue
        tokens = it_mod.tokenize_italian_line(s)
        flat = []
        for w_idx, (w_txt, has_punct, syls) in enumerate(tokens):
            s_len = len(syls)
            for s_i, (st, _) in enumerate(syls):
                is_end = (s_i + 1 == s_len)
                flat.append((st, w_idx, is_end, has_punct and is_end))
        if len(flat) not in (10, 11, 12):
            continue
        total_iso += 1
        s_str = "".join(st for st, _, _, _ in flat)
        core10 = "".join(islice(s_str, 0, 10))
        if core10 == "0101010101":
            continue
        a10 = (len(s_str) >= 10 and next(islice(s_str, 9, 10)) == "1")
        p4 = it_mod.score_it_caesura(tuple(flat), tokens, 4)
        p6 = it_mod.score_it_caesura(tuple(flat), tokens, 6)
        has_foot = ("1001" in core10) or ("0011" in core10)
        if a10 and (p4 >= 1 or p6 >= 1) and has_foot:
            joint_hits += 1
    return total_iso, joint_hits


CONTROLS = (
    ("Cary_Inferno", "in the midway of this our mortal life"),
    ("Shakespeare_Sonnets", "from fairest creatures we desire increase"),
    ("Shakespeare_Hamlet", "to be, or not to be: that is the question"),
    ("Pope_EssayOnMan", "awake, my st. john! leave all meaner things"),
)

found = {}
buckets = {}
with gzip.open(CORPUS_GZ, "rt", encoding="utf-8") as f:
    for raw in f:
        rec = json.loads(raw)
        gid = str(rec.get("gid", "")).strip()
        line = rec.get("s", "")
        low = line.lower()
        for label, sig in CONTROLS:
            if label not in found and sig in low:
                found[label] = gid
                buckets[gid] = []
        if gid in buckets:
            buckets[gid].append(line)

with PL_PATH.open("r", encoding="utf-8") as f:
    n_pl, k_pl = joint_english_score(tuple(f.readlines()))

n_da, k_da = joint_dante_score(DANTE_PATH)

print("\n================ JOINT MULTI-FEATURE HENDECASYLLABIC SCORE ================")
print(f"{'CORPUS / AUTHOR':<24} | {'N':>6} | {'JOINT HITS':>10} | {'JOINT %':>8} | {'Z vs MILTON':>12} | {'p-VALUE':>12}")
print("-" * 86)

def print_joint_row(name, n, k, is_ref=False):
    pct = 100.0 * k / max(1, n)
    if is_ref:
        print(f"{name:<24} | {n:>6} | {k:>10} | {pct:>7.1f}% | {'REFERENCE':>12} | {'BASELINE':>12}")
    else:
        _, _, z, p = pl_mod.two_prop_z(k_pl, n_pl, k, n)
        print(f"{name:<24} | {n:>6} | {k:>10} | {pct:>7.1f}% | {z:>+12.2f} | {p:>12.2e}")

print_joint_row("Dante_DivinaCommedia", n_da, k_da)
print_joint_row("Milton_ParadiseLost", n_pl, k_pl, is_ref=True)
for label, _ in CONTROLS:
    gid = found.get(label)
    if gid:
        n_c, k_c = joint_english_score(tuple(buckets[gid]))
        print_joint_row(label, n_c, k_c)
