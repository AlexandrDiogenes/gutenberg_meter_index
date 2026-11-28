import csv
import json
from pathlib import Path

root = Path("C:/INSTALLS/GUTENBERG/output")
hits_csv = root / "spectrometer_12line" / "AS_And_Hendecasyllabic_Tuned_Hits.csv"
ranked_jsonl = root / "spectrometer_12line" / "Ranked_12Line_Candidates.jsonl"
mixed_jsonl = root / "Duple_Mixed_Parity_Review.jsonl"

target_keys = set()
gate1_rows = []
with hits_csv.open("r", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    for row in reader:
        if row.get("Clearance") == "Gate1>=51%":
            gate1_rows.append(row)
            target_keys.add((row.get("Source_Tier"), row.get("GID"), row.get("First_Line")))

print(f"Total Gate1>=51% Hits: {len(gate1_rows)}\n")
for idx, r in enumerate(gate1_rows, start=1):
    print(f"{idx:>2}. [{r['Source_Tier']} | gid:{r['GID']}] {r['New_Template_Match']} ({r['Match_Pct']}) | Header: {r['Header_Or_Title']}")
    print(f"    First line: {r['First_Line']}")

print("\n================ FULL WINDOWS FOR GATE 1 HITS ================")
for src_file, tier_filter in ((ranked_jsonl, ("M0", "M1")), (mixed_jsonl, ("MixedParity",))):
    with src_file.open("r", encoding="utf-8") as f:
        for raw in f:
            rec = json.loads(raw)
            gid = str(rec.get("gid", "")).strip()
            lns = rec.get("window_lines") or rec.get("sample_lines") or rec.get("lines") or ()
            first_ln = next(iter(lns), "").strip()
            for t_tier in tier_filter:
                if (t_tier, gid, first_ln) in target_keys:
                    print(f"\n--- [{t_tier} | gid:{gid}] {rec.get('book_info', '')} | {rec.get('nearest_poem_header', '')} ---")
                    for ln in lns:
                        print(f"  {ln}")
