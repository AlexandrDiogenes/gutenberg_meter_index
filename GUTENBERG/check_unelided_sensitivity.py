import gzip
import json
import re
from itertools import islice
from pathlib import Path
import scan_paradise_lost_hendecasyllabic as pl_mod

ROOT = Path("C:/INSTALLS/GUTENBERG")
PL_PATH = ROOT / "paradise_lost_clean.txt"
CORPUS_GZ = ROOT / "corpus" / "gutenberg-poetry-v001.ndjson.gz"


def scan_unelided_only(lines_iter):
    stats = {
        "unelided_iso": 0,
        "joint_4feat": 0,
        "choriamb_1001": 0,
        "ionic_0011": 0,
        "pivot4": 0,
        "pivot6": 0,
        "beats_3": 0,
    }
    for raw in lines_iter:
        line = raw.strip()
        if not line or len(line) < 12:
            continue
        if re.match(r"^(BOOK|Book)\s+[IVXLCDM0-9]+", line):
            continue
        tokens, elisions = pl_mod.tokenize_line(line)
        if elisions != 0:
            continue

        flat = []
        for w_idx, (_, has_punct, syls) in enumerate(tokens):
            s_len = len(syls)
            for s_i, (st, phs) in enumerate(syls):
                is_end = (s_i + 1 == s_len)
                flat.append((st, phs, w_idx, is_end, has_punct and is_end))

        if len(flat) not in (10, 11):
            continue

        stats["unelided_iso"] += 1
        s_str = pl_mod.resolve_stress_string(tuple(flat))
        core10 = "".join(islice(s_str, 0, 10))

        if core10.count("1") == 3:
            stats["beats_3"] += 1

        p4 = pl_mod.score_caesura_at(tuple(flat), tokens, 4)
        p6 = pl_mod.score_caesura_at(tuple(flat), tokens, 6)
        if p4 >= 1:
            stats["pivot4"] += 1
        if p6 >= 1:
            stats["pivot6"] += 1

        has_chor = "1001" in core10
        has_ion = "0011" in core10
        if has_chor:
            stats["choriamb_1001"] += 1
        if has_ion:
            stats["ionic_0011"] += 1

        if not pl_mod.is_strict_iambic_10(s_str):
            a10 = (next(islice(s_str, 9, 10)) == "1")
            if a10 and (p4 >= 1 or p6 >= 1) and (has_chor or has_ion):
                stats["joint_4feat"] += 1

    return stats


with PL_PATH.open("r", encoding="utf-8") as f:
    pl_u = scan_unelided_only(tuple(f.readlines()))

pope_lines = []
pope_gid = None
with gzip.open(CORPUS_GZ, "rt", encoding="utf-8") as f:
    for raw in f:
        rec = json.loads(raw)
        gid = str(rec.get("gid", "")).strip()
        line = rec.get("s", "")
        if pope_gid is None and "awake, my st. john! leave all meaner things" in line.lower():
            pope_gid = gid
        if pope_gid is not None and gid == pope_gid:
            pope_lines.append(line)

po_u = scan_unelided_only(tuple(pope_lines))

n_pl = max(1, pl_u["unelided_iso"])
n_po = max(1, po_u["unelided_iso"])

print(f"\n================ ZERO-ELISION SENSITIVITY CHECK (Elisions == 0) ================")
print(f"Milton Unelided Isometric Lines : {n_pl}")
print(f"Pope   Unelided Isometric Lines : {n_po}\n")
print(f"{'METRIC (ZERO-ELISION SUBSET)':<32} | {'MILTON':>8} | {'POPE':>8} | {'Z-SCORE':>9}")
print("-" * 68)

for key, label in (
    ("joint_4feat", "Joint 4-Feature Match"),
    ("pivot6", "Strong Pivot 6 (a maiore)"),
    ("pivot4", "Strong Pivot 4 (a minore)"),
    ("choriamb_1001", "Accentual Choriamb (1001)"),
    ("ionic_0011", "Accentual Ionic Minor (0011)"),
    ("beats_3", "Bridges 3-Beat Lines"),
):
    k_pl = pl_u[key]
    k_po = po_u[key]
    _, _, z, _ = pl_mod.two_prop_z(k_pl, n_pl, k_po, n_po)
    print(f"{label:<32} | {100.0 * k_pl / n_pl:>7.1f}% | {100.0 * k_po / n_po:>7.1f}% | {z:>+9.2f}")
