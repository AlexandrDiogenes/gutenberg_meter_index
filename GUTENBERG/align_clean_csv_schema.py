import csv
import shutil
from itertools import islice
from pathlib import Path

out_dir = Path("C:/INSTALLS/GUTENBERG/output")
clean_csv = out_dir / "Classified_Poems_Clean.csv"
pre_align_bak = out_dir / "Classified_Poems_Clean_pre_align.csv.bak"

shutil.copy2(clean_csv, pre_align_bak)

with clean_csv.open("r", encoding="utf-8", newline="") as f:
    reader = csv.reader(f)
    headers = next(reader)
    rows = list(reader)

fixed_rows = []
for idx, r in enumerate(rows, start=1):
    # Rows 1..114 had duplicate (fujita, gate1, final) at cols 8..10 shifting gid/header/info/start/end/blocks/syls
    if len(r) == 15 and idx <= 114:
        c1_7 = list(islice(r, 0, 7))
        # col 11=gid, col 12=header, col 13=book_info, col 14=start_line, col 15=first_line
        gid_val, hdr_val, info_val, sline_val, fline_val = islice(r, 10, 15)
        fixed_rows.append(c1_7 + [gid_val, hdr_val, info_val, sline_val, "", "", "", fline_val])
    else:
        # Tidy has_onset_flier on rows 115..116 to match "No"
        row_copy = list(r)
        if len(row_copy) == 15:
            c1_5 = list(islice(row_copy, 0, 5))
            c7_15 = list(islice(row_copy, 6, 15))
            fixed_rows.append(c1_5 + ["No"] + c7_15)
        else:
            fixed_rows.append(row_copy)

with clean_csv.open("w", encoding="utf-8", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(headers)
    writer.writerows(fixed_rows)

print(f"Aligned all {len(fixed_rows)} rows to exact 15-column schema (backup: {pre_align_bak.name}).")
