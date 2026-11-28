import csv
from pathlib import Path

out_dir = Path("C:/INSTALLS/GUTENBERG/output")
bak_csv = out_dir / "Classified_Poems_Clean.csv.bak"
clean_csv = out_dir / "Classified_Poems_Clean.csv"

with bak_csv.open("r", encoding="utf-8", newline="") as f:
    reader = csv.reader(f)
    headers = next(reader)
    rows = list(reader)

rows.append([
    "AS_MH_001", "AS_Alliterative", "MH", "87.5", "87.5", "False", "1", "981",
    "Beowulf (Gummere Imitative Alliterative Translation)",
    "Beowulf, trans. Francis B. Gummere (1910)", "", "", "1", "10.0",
    "LO, praise of the prowess of people-kings"
])
rows.append([
    "AS_MH_002", "AS_Alliterative", "MH", "60.0", "60.0", "False", "1", "31172",
    "Maxims I (Exeter Book Old English Gnomic Verse)",
    "Old English Gnomic Verse (Exeter Book)", "", "", "1", "10.2",
    "A king shall with cups     secure his queen,"
])

with clean_csv.open("w", encoding="utf-8", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(headers)
    writer.writerows(rows)

print("Aligned all 15 columns cleanly for rows 115 and 116.")
