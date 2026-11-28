import json
from itertools import islice
from pathlib import Path

out_dir = Path("C:/INSTALLS/GUTENBERG/output")

targets = (
    out_dir / "NonDuple_Remaining_For_Triage.jsonl",
    out_dir / "Duple_Mixed_Parity_Review.jsonl",
    out_dir / "Known_Benchmark_Hits.jsonl",
)

for p in targets:
    if p.exists():
        print(f"=== {p.name} ({p.stat().st_size // 1024} KB) ===")
        with p.open("r", encoding="utf-8") as f:
            first = next(islice(f, 1), None)
            if first:
                rec = json.loads(first)
                print(f"  keys: {tuple(rec.keys())}")
                for k in ("gid", "tier", "meter", "block_count", "span"):
                    if k in rec:
                        print(f"  {k}: {rec.get(k)}")

spec_dir = out_dir / "spectrometer_12line"
if spec_dir.exists():
    print("\n=== spectrometer_12line/ contents ===")
    for child in sorted(spec_dir.iterdir()):
        print(f"  {child.name} ({child.stat().st_size // 1024} KB)")
        if child.suffix == ".jsonl":
            with child.open("r", encoding="utf-8") as f:
                first = next(islice(f, 1), None)
                if first:
                    rec = json.loads(first)
                    print(f"    keys: {tuple(rec.keys())}")
