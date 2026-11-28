import re
from pathlib import Path
import italian_endecasillabo_scanner as it_mod

ROOT = Path("C:/INSTALLS/GUTENBERG")
DANTE_PATH = ROOT / "Dante_Divine_Comedy.txt"

with DANTE_PATH.open("r", encoding="utf-8", errors="replace") as f:
    raw_lines = tuple(line.rstrip("\r\n") for line in f)

# Extract pure verse lines between "Nel mezzo del cammin" and "End of The Project Gutenberg"
verse_lines = []
started = False
for ln in raw_lines:
    s = ln.strip()
    if not started:
        if "nel mezzo del cammin" in s.lower():
            started = True
        else:
            continue
    if "end of the project gutenberg" in s.lower() or "character set" in s.lower():
        break
    if not s or len(s) < 12:
        continue
    # Skip Cantica / Canto headers
    if re.match(r"^(INFERNO|PURGATORIO|PARADISO|Inferno|Purgatorio|Paradiso|Canto|CANTO)\b", s):
        continue
    verse_lines.append(s)

print(f"Extracted Dante Etext #1012 verse lines: {len(verse_lines)}")
dante_stats, dante_samples = it_mod.scan_italian_lines(tuple(verse_lines))

n_it = max(1, dante_stats["endeca_lines"])
print(f"\n================ DANTE: DIVINA COMMEDIA (PG Etext #1012, N={n_it}) ================")
print(f"Valid Endecasillabo (10-12 syl) : {n_it} / {dante_stats['total_lines']} ({100.0 * n_it / max(1, dante_stats['total_lines']):.1f}%)")
print(f"Anchor 10 Stressed              : {100.0 * dante_stats['anchor10_stress'] / n_it:.1f}%")
print(f"Strong Pivot 4 (a minore)       : {100.0 * dante_stats['pivot4_strong'] / n_it:.1f}%")
print(f"Strong Pivot 6 (a maiore)       : {100.0 * dante_stats['pivot6_strong'] / n_it:.1f}%")
print(f"Accentual Choriamb (1001)       : {100.0 * dante_stats['stress_choriamb_1001'] / n_it:.1f}%")
print(f"Accentual Ionic Minor (0011)    : {100.0 * dante_stats['stress_ionic_0011'] / n_it:.1f}%")
print(f"Bridges 3-Beat Lines            : {100.0 * dante_stats['beats_3'] / n_it:.1f}%")

print("\n--- SAMPLE DANTE SCANSIONS (Etext #1012) ---")
for p4, p6, s_str, ln in dante_samples:
    print(f"  [P4={p4} P6={p6}] S:{s_str:<11} | {ln}")
