from itertools import islice
from pathlib import Path

script_path = Path("C:/INSTALLS/GUTENBERG/scan_paradise_lost_hendecasyllabic.py")
code = script_path.read_text(encoding="utf-8")

old_block = '''        # Anchor 1: 10th syllable stress & quantitative heaviness
        syl10_stressed = (stress_str == "1")
        syl10_heavy = (weight_str == "H")'''

new_block = '''        # Anchor 1: 10th syllable stress & quantitative heaviness (10th char = index 9)
        syl10_stressed = (next(islice(stress_str, 9, 10)) == "1")
        syl10_heavy = (next(islice(weight_str, 9, 10)) == "H")'''

assert old_block in code, "Target block not found!"
script_path.write_text(code.replace(old_block, new_block, 1), encoding="utf-8")
print("Patched Anchor 10 index successfully.")
