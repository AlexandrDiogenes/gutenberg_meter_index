from itertools import islice
from pathlib import Path

root = Path("C:/INSTALLS/GUTENBERG")

for fname in ("Dante_Divine_Comedy.txt", "Petrarch_15_sonnets.txt"):
    p = root / fname
    print(f"\n================ {fname} (exists={p.exists()}) ================")
    if not p.exists():
        continue
    with p.open("r", encoding="utf-8", errors="replace") as f:
        lines = tuple(line.rstrip("\r\n") for line in f)
    print(f"Total lines: {len(lines)}")
    print("--- FIRST 30 LINES ---")
    for idx, ln in enumerate(islice(lines, 30), start=1):
        print(f"{idx:>4}: {ln}")
    print("--- LAST 20 LINES ---")
    start_tail = max(0, len(lines) - 20)
    for idx, ln in enumerate(islice(lines, start_tail, len(lines)), start=start_tail + 1):
        print(f"{idx:>4}: {ln}")
