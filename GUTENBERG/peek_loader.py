from itertools import islice
from pathlib import Path

base_dir = Path("C:/INSTALLS/GUTENBERG")
for fname in ("prosody_sieve.py", "spectrometer_12line_3G.py"):
    p = base_dir / fname
    if p.exists():
        print(f"=== {fname} (first 65 lines) ===")
        with p.open("r", encoding="utf-8") as f:
            for idx, line in enumerate(islice(f, 65), start=1):
                print(f"{idx:>3}: {line.rstrip()}")
