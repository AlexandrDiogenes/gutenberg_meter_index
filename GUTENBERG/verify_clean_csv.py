import csv
from itertools import islice
from pathlib import Path

clean_csv = Path("C:/INSTALLS/GUTENBERG/output/Classified_Poems_Clean.csv")

with clean_csv.open("r", encoding="utf-8", newline="") as f:
    reader = csv.reader(f)
    headers = next(reader)
    rows = list(reader)

expected_cols = len(headers)
bad_rows = [i for i, r in enumerate(rows, start=1) if len(r) != expected_cols]

print(f"File: {clean_csv.name}")
print(f"Total data rows   : {len(rows)} (Expected columns: {expected_cols})")
print(f"Column mismatches : {len(bad_rows)}")

start_idx = max(0, len(rows) - 5)
print(f"\n--- LAST 5 ROWS ({start_idx + 1} to {len(rows)}) ---")
for idx, r in enumerate(islice(rows, start_idx, len(rows)), start=start_idx + 1):
    print(f"\n[Row {idx}]")
    for h, val in zip(headers, r):
        print(f"  {h:<16}: {val}")
