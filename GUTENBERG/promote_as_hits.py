import csv
import shutil
from itertools import islice
from pathlib import Path

out_dir = Path("C:/INSTALLS/GUTENBERG/output")
clean_csv = out_dir / "Classified_Poems_Clean.csv"
backup_csv = out_dir / "Classified_Poems_Clean.csv.bak"

shutil.copy2(clean_csv, backup_csv)

with clean_csv.open("r", encoding="utf-8", newline="") as f:
    reader = csv.reader(f)
    headers = next(reader, ())
    existing_rows = list(reader)

print(f"Backup saved to: {backup_csv.name}")
print(f"Detected columns ({len(headers)}): {headers}")

existing_gids = {next(iter(r), "").strip() for r in existing_rows if r}

new_entries = (
    {
        "gid": "981",
        "title": "Beowulf (Gummere Imitative Alliterative Translation)",
        "author": "Anonymous / Francis B. Gummere (trans.)",
        "meter": "AS_Alliterative",
        "fujita": "MH",
        "pct": "87.5%",
        "sample": "LO, praise of the prowess of people-kings / of spear-armed Danes, in days long sped",
    },
    {
        "gid": "31172",
        "title": "Maxims I (Exeter Book Old English Gnomic Verse)",
        "author": "Anonymous (Old English)",
        "meter": "AS_Alliterative",
        "fujita": "MH",
        "pct": "60.0%",
        "sample": "A king shall with cups     secure his queen, / Buy her with bracelets.     Both shall at first",
    },
)

added = 0
for entry in new_entries:
    if entry["gid"] in existing_gids:
        print(f"Skipping gid:{entry['gid']} (already present in Classified_Poems_Clean.csv)")
        continue
    row_out = []
    for col in headers:
        low = col.lower()
        if "gid" in low:
            row_out.append(entry["gid"])
        elif "title" in low or "header" in low or "poem" in low:
            row_out.append(entry["title"])
        elif "author" in low:
            row_out.append(entry["author"])
        elif "fujita" in low or "grade" in low or "tier" in low:
            row_out.append(entry["fujita"])
        elif "meter" in low or "class" in low:
            row_out.append(entry["meter"])
        elif "pct" in low or "score" in low or "purity" in low:
            row_out.append(entry["pct"])
        elif "sample" in low or "line" in low:
            row_out.append(entry["sample"])
        else:
            row_out.append("")
    existing_rows.append(row_out)
    added += 1

with clean_csv.open("w", encoding="utf-8", newline="") as f:
    writer = csv.writer(f)
    writer.writerow(headers)
    writer.writerows(existing_rows)

print(f"Promoted {added} verified AS_Alliterative (MH) entries into {clean_csv.name} (total rows now: {len(existing_rows)}).")
