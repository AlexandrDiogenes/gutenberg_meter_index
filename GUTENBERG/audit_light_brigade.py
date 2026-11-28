import gzip
import json
import re
from collections import Counter
from itertools import islice
from pathlib import Path
import pronouncing

ROOT = Path("C:/INSTALLS/GUTENBERG")
CORPUS_GZ = ROOT / "corpus" / "gutenberg-poetry-v001.ndjson.gz"

WORD_RE = re.compile(r"[A-Za-z']+")
UNSTRESSED_FUNC = frozenset((
    "a", "an", "the", "and", "or", "but", "nor", "for", "yet", "so",
    "of", "to", "in", "on", "at", "by", "with", "from", "as", "into",
    "is", "am", "are", "was", "were", "be", "been", "being",
    "has", "have", "had", "do", "does", "did", "shall", "will", "would",
    "can", "could", "may", "might", "must", "should",
    "my", "thy", "his", "her", "its", "our", "your", "their",
    "that", "which", "who", "whom", "whose", "than", "if", "though",
    "he", "she", "it", "they", "them", "we", "us", "you", "i", "me"
))

OVERRIDES = {
    "half": "1", "league": "1", "onward": "10", "all": "1",
    "valley": "10", "death": "1", "rode": "1", "six": "0",
    "hundred": "10", "forward": "10", "light": "1", "brigade": "01",
    "charge": "1", "guns": "1", "said": "1", "dismayed": "01",
    "knew": "1", "soldier": "10", "blundered": "10", "theirs": "1",
    "not": "1", "make": "1", "reply": "01", "reason": "10",
    "why": "1", "do": "1", "die": "1", "cannon": "10",
    "right": "1", "left": "1", "front": "1", "behind": "01",
    "volleyed": "10", "thundered": "10", "stormed": "1", "shot": "1",
    "shell": "1", "boldly": "10", "well": "1", "jaws": "1",
    "mouth": "1", "hell": "1", "flashed": "1", "sabres": "10",
    "bare": "1", "turned": "1", "air": "1", "sabring": "10",
    "gunners": "10", "there": "1", "charging": "10", "army": "10",
    "while": "0", "world": "1", "wondered": "10", "plunged": "1",
    "battery": "10", "smoke": "1", "line": "1", "broke": "1",
    "cossack": "10", "russian": "10", "reeled": "1", "sabre": "10",
    "stroke": "1", "shattered": "10", "sundered": "10", "back": "1",
    "horse": "1", "hero": "10", "fell": "1", "fought": "1",
    "came": "1", "thro": "0", "through": "0", "back": "1",
    "glory": "10", "fade": "1", "wild": "1", "made": "1",
    "honour": "10", "honor": "10", "noble": "10", "o": "1",
}

def line_stress(line):
    words = WORD_RE.findall(line)
    out = []
    for w in words:
        low = w.lower().strip("'")
        if low in OVERRIDES:
            out.append(OVERRIDES.get(low))
        elif low in UNSTRESSED_FUNC:
            out.append("0")
        else:
            phs = pronouncing.phones_for_word(low)
            if phs:
                st = pronouncing.stresses(next(iter(phs)))
                out.append("".join("1" if c == "1" else "0" for c in st))
            else:
                out.append("1")
    return "".join(out)

# Locate Light Brigade block in corpus
found_gid = None
poem_lines = []
capturing = False

with gzip.open(CORPUS_GZ, "rt", encoding="utf-8") as f:
    for raw in f:
        rec = json.loads(raw)
        gid = str(rec.get("gid", "")).strip()
        s = rec.get("s", "").strip()
        low = s.lower()
        if not capturing and "half a league, half a league" in low:
            found_gid = gid
            capturing = True
        if capturing:
            if gid != found_gid:
                break
            if s:
                poem_lines.append(s)
            if "noble six hundred" in low and len(poem_lines) >= 50:
                break

print(f"Found in gid: {found_gid} | Lines captured: {len(poem_lines)}\n")

foot_counts = Counter()
syl_counts = Counter()
total_feet_strict_dimeter = 0
total_feet_actual = 0
dactyl_feet = 0

for idx, ln in enumerate(poem_lines, start=1):
    st = line_stress(ln)
    n_syl = len(st)
    syl_counts[n_syl] += 1
    # Parse greedy left-to-right feet: dactyl (100), amphimacer (101), trochee (10), iamb (01), spondee (11), monosyllable (1)
    feet = []
    pos = 0
    while pos < n_syl:
        rem = "".join(islice(st, pos, n_syl))
        if rem.startswith("100"):
            feet.append("100(Dact)")
            pos += 3
        elif rem.startswith("101") and len(rem) in (3, 5, 6):
            feet.append("101(Amphim)")
            pos += 3
        elif rem.startswith("10"):
            feet.append("10(Troch)")
            pos += 2
        elif rem.startswith("01"):
            feet.append("01(Iamb)")
            pos += 2
        elif rem.startswith("11"):
            feet.append("11(Spond)")
            pos += 2
        else:
            feet.append(f"{rem}(Cat)")
            pos += len(rem)

    for ft in feet:
        foot_counts[ft] += 1
        if ft == "100(Dact)":
            dactyl_feet += 1
    total_feet_actual += len(feet)
    total_feet_strict_dimeter += 2
    print(f"{idx:>2} [{n_syl} syl | {len(feet)} ft] {st:<8} | {' | '.join(feet):<34} | {ln}")

print("\n--- VERIFIED TOTALS ---")
print(f"Total Lines                 : {len(poem_lines)}")
print(f"Syllable Distribution       : {dict(sorted(syl_counts.items()))}")
print(f"Foot Breakdown              : {dict(foot_counts)}")
print(f"Dactyl Feet (/ x x)         : {dactyl_feet}")
print(f"If 2-ft Dimeter Denominator : {dactyl_feet} / {total_feet_strict_dimeter} ({100.0 * dactyl_feet / max(1, total_feet_strict_dimeter):.1f}%)")
print(f"If Actual Foot Denominator  : {dactyl_feet} / {total_feet_actual} ({100.0 * dactyl_feet / max(1, total_feet_actual):.1f}%)")
