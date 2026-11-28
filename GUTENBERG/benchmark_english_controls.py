import gzip
import json
import math
import re
from collections import Counter
from itertools import islice
from pathlib import Path
import scan_paradise_lost_hendecasyllabic as pl_mod

ROOT = Path("C:/INSTALLS/GUTENBERG")
CORPUS_GZ = ROOT / "corpus" / "gutenberg-poetry-v001.ndjson.gz"
PL_PATH = ROOT / "paradise_lost_clean.txt"

CONTROLS = (
    ("Shakespeare_Hamlet", "to be, or not to be: that is the question"),
    ("Shakespeare_Sonnets", "from fairest creatures we desire increase"),
    ("Thomson_Seasons", "come, gentle spring, ethereal mildness, come"),
    ("Cowper_Task", "i sing the sofa. i, who lately sang"),
    ("Young_NightThoughts", "tir'd nature's sweet restorer, balmy sleep"),
    ("Cary_Dante_Inferno", "in the midway of this our mortal life"),
    ("Pope_EssayOnMan", "awake, my st. john! leave all meaner things"),
)

found = {}
buckets = {}

print("Scanning corpus for English blank-verse & heroic controls...")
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
    pl_stats, _, _ = pl_mod.scan_lines(tuple(f.readlines()))

n_pl = pl_stats["decasyllabic_lines"]

print(f"\n{'AUTHOR / WORK':<24} | {'N':>6} | {'RESID%':>6} | {'PIV4%':>6} | {'PIV6%':>6} | {'CHOR%':>6} | {'3BEAT%':>6} | {'Z(PIV6)':>8} | {'Z(CHOR)':>8}")
print("-" * 98)

def row_str(name, st, ref_st=None):
    n = max(1, st["decasyllabic_lines"])
    res_p = 100.0 * st["iambic_friction_residual"] / n
    p4_p = 100.0 * st["pivot4_strong"] / n
    p6_p = 100.0 * st["pivot6_strong"] / n
    ch_p = 100.0 * st["stress_choriamb_1001"] / n
    b3_p = 100.0 * st["beats_3"] / n
    if ref_st is None:
        return f"{name:<24} | {n:>6} | {res_p:>5.1f}% | {p4_p:>5.1f}% | {p6_p:>5.1f}% | {ch_p:>5.1f}% | {b3_p:>5.1f}% | {'REF':>8} | {'REF':>8}"
    _, _, z_p6, _ = pl_mod.two_prop_z(ref_st["pivot6_strong"], n_pl, st["pivot6_strong"], n)
    _, _, z_ch, _ = pl_mod.two_prop_z(ref_st["stress_choriamb_1001"], n_pl, st["stress_choriamb_1001"], n)
    return f"{name:<24} | {n:>6} | {res_p:>5.1f}% | {p4_p:>5.1f}% | {p6_p:>5.1f}% | {ch_p:>5.1f}% | {b3_p:>5.1f}% | {z_p6:>+8.2f} | {z_ch:>+8.2f}"

print(row_str("Milton_ParadiseLost", pl_stats))
for label, _ in CONTROLS:
    gid = found.get(label)
    if gid:
        st, _, _ = pl_mod.scan_lines(tuple(buckets[gid]))
        print(row_str(label, st, pl_stats))
    else:
        print(f"{label:<24} | NOT FOUND IN CORPUS")
