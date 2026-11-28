import json
from pathlib import Path

p = Path("C:/INSTALLS/GUTENBERG/output/Trochaic_Clean.jsonl")
with p.open(encoding="utf-8") as f:
    for line in f:
        if line.strip():
            rec = json.loads(line)
            print("KEYS:", tuple(rec.keys()))
            print("FIRST:", rec)
            break
