from pathlib import Path

out = Path("C:/INSTALLS/GUTENBERG/output")
for p in sorted(out.rglob("*.jsonl")):
    lines = sum(1 for _ in p.open(encoding="utf-8", errors="replace"))
    print(f"{p.relative_to(out)}  ({lines} rows)")
    if "epic" in p.name.lower() or "long" in p.name.lower() or lines == 25:
        first = next(p.open(encoding="utf-8", errors="replace"), "").strip()
        print("   SAMPLE:", first)