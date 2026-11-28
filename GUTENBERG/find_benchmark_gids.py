import gzip
import json
from collections import Counter
from itertools import islice
from pathlib import Path

base_dir = Path("C:/INSTALLS/GUTENBERG")
corpus_path = base_dir / "corpus" / "gutenberg-poetry-v001.ndjson.gz"

# Target signature phrases / Italian markers / English control authors
markers = (
    ("Dante_Inferno", "nel mezzo del cammin"),
    ("Dante_Paradiso", "la gloria di colui che tutto move"),
    ("Dante_Purgatorio", "per correr miglior acque"),
    ("Dante_Cary_EN", "in the midway of this our mortal life"),
    ("Dante_Longfellow_EN", "midway upon the journey of our life"),
    ("Petrarch_IT", "voi ch'ascoltate in rime sparse"),
    ("Pope_Rape_of_Lock", "what dire offence from am'rous causes springs"),
    ("Pope_Essay_on_Man", "awake, my st. john! leave all meaner things"),
    ("Dryden_Absalom", "in pious times, e'r priest-craft did begin"),
)

found_gids = {}
gid_counts = Counter()
gid_samples = {}

print("Scanning corpus for benchmark texts (Dante, Petrarch, Pope, Dryden)...")
with gzip.open(corpus_path, "rt", encoding="utf-8") as f:
    for raw_line in f:
        rec = json.loads(raw_line)
        gid = str(rec.get("gid", "")).strip()
        line = rec.get("s", "").strip()
        gid_counts[gid] += 1
        if gid not in gid_samples:
            gid_samples[gid] = []
        if len(gid_samples[gid]) < 3:
            gid_samples[gid].append(line)

        low = line.lower()
        for label, phrase in markers:
            if label not in found_gids and phrase in low:
                found_gids[label] = gid

print("\n--- MATCHED BENCHMARK GIDS ---")
for label, _ in markers:
    gid = found_gids.get(label, "NOT FOUND")
    count = gid_counts.get(gid, 0)
    print(f"{label:<22} | gid: {gid:<8} | lines: {count}")
    if gid in gid_samples:
        for sample in gid_samples[gid]:
            print(f"    sample: {sample}")

# Check available dictionary/cache files in C:/INSTALLS/GUTENBERG
print("\n--- LOCAL DICTIONARY / RESOURCE FILES ---")
for p in sorted(base_dir.iterdir()):
    if p.is_file():
        print(f"  {p.name} ({p.stat().st_size // 1024} KB)")
