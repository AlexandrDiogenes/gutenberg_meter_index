import gzip
import json
from itertools import islice
from pathlib import Path

base_dir = Path("C:/INSTALLS/GUTENBERG")
corpus_path = base_dir / "corpus" / "gutenberg-poetry-v001.ndjson.gz"
out_path = base_dir / "paradise_lost_clean.txt"

def extract_gid(target_gid):
    lines = tuple()
    extracted = []
    with gzip.open(corpus_path, "rt", encoding="utf-8") as f:
        for raw_line in f:
            record = json.loads(raw_line)
            if str(record.get("gid", "")).strip() == target_gid:
                line_text = record.get("s", "").rstrip("\r\n")
                extracted.append(line_text)
    return tuple(extracted)

pl_lines = extract_gid("26")
total = len(pl_lines)
print(f"Total lines extracted for gid 26: {total}")

print("\n--- FIRST 15 LINES ---")
for idx, text in enumerate(islice(pl_lines, 15), start=1):
    print(f"{idx:>4}: {text}")

print("\n--- LAST 15 LINES ---")
start_tail = max(0, total - 15)
for idx, text in enumerate(islice(pl_lines, start_tail, total), start=start_tail + 1):
    print(f"{idx:>4}: {text}")

with out_path.open("w", encoding="utf-8", newline="\n") as out_f:
    for text in pl_lines:
        out_f.write(text + "\n")

print(f"\nSaved clean copy to: {out_path}")
