import json
from collections import Counter
from pathlib import Path

p = Path("C:/INSTALLS/GUTENBERG/output/NonDuple_Remaining_For_Triage.jsonl")
blocks = Counter()
first_rec = None
for line in p.open(encoding="utf-8"):
    if line.strip():
        r = json.loads(line)
        if first_rec is None:
            first_rec = r
        blocks[r.get("block_count")] += 1

print("SAMPLE KEYS:", tuple(first_rec.keys()) if first_rec else ())
print("SAMPLE REC:", first_rec)
print("BLOCK COUNTS:", sorted(blocks.items()))
