import csv
import re
from itertools import islice
from pathlib import Path
import scan_paradise_lost_hendecasyllabic as pl_mod

ROOT = Path("C:/INSTALLS/GUTENBERG")
PL_PATH = ROOT / "paradise_lost_clean.txt"
OUT_CSV = ROOT / "output" / "paradise_lost_experiment" / "Paradise_Lost_Scansion_Audit.csv"

with PL_PATH.open("r", encoding="utf-8") as f:
    raw_lines = tuple(f.readlines())

rows_written = 0
residual_anchored_count = 0

with OUT_CSV.open("w", encoding="utf-8", newline="") as out_f:
    writer = csv.writer(out_f)
    writer.writerow((
        "Line_Num", "Syllables", "Elisions", "Strict_Iambic",
        "Beat_Count", "Heavy_Count", "Anchor10_Stress",
        "Pivot4_Score", "Pivot6_Score",
        "Choriamb_1001", "Ionic_0011",
        "Stress_Pattern", "Weight_Pattern", "Text"
    ))

    line_num = 0
    for raw in raw_lines:
        line = raw.strip()
        if not line or len(line) < 12:
            continue
        if re.match(r"^(BOOK|Book)\s+[IVXLCDM0-9]+", line):
            continue
        line_num += 1

        tokens, elisions = pl_mod.tokenize_line(line)
        flat_syls = []
        for w_idx, tok in enumerate(tokens):
            _, has_punct, syls = tok
            s_len = len(syls)
            for s_i, s_pair in enumerate(syls):
                st, phs = s_pair
                is_end = (s_i + 1 == s_len)
                flat_syls.append((st, phs, w_idx, is_end, has_punct and is_end))

        n_syl = len(flat_syls)
        stress_str = pl_mod.resolve_stress_string(tuple(flat_syls))
        weight_str = pl_mod.compute_quantitative_weights(tuple(flat_syls))

        if n_syl in (10, 11):
            strict_iamb = int(pl_mod.is_strict_iambic_10(stress_str))
            core10_s = "".join(islice(stress_str, 0, 10))
            core10_w = "".join(islice(weight_str, 0, 10))
            beats = core10_s.count("1")
            heavies = core10_w.count("H")
            a10 = int(next(islice(stress_str, 9, 10)) == "1")
            p4 = pl_mod.score_caesura_at(tuple(flat_syls), tokens, 4)
            p6 = pl_mod.score_caesura_at(tuple(flat_syls), tokens, 6)
            chor = int("1001" in stress_str)
            ionic = int("0011" in stress_str)
            if strict_iamb == 0 and a10 == 1 and (p4 >= 1 or p6 >= 1):
                residual_anchored_count += 1
        else:
            strict_iamb = 0
            beats = stress_str.count("1")
            heavies = weight_str.count("H")
            a10 = 0
            p4 = 0
            p6 = 0
            chor = int("1001" in stress_str)
            ionic = int("0011" in stress_str)

        writer.writerow((
            line_num, n_syl, elisions, strict_iamb,
            beats, heavies, a10, p4, p6, chor, ionic,
            stress_str, weight_str, line
        ))
        rows_written += 1

print(f"Exported {rows_written} lines to: {OUT_CSV}")
print(f"Anchored Non-Iambic Hendecasyllabic Lines (Strict_Iambic=0, Anchor10=1, P4/P6>=1): {residual_anchored_count}")
