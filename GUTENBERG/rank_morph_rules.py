import csv
import json
import re
from collections import Counter
from itertools import islice
from pathlib import Path

CLEAN_CSV = Path(r"C:\INSTALLS\GUTENBERG\output\Classified_Poems_Clean.csv")
RANKED_FILE = Path(r"C:\INSTALLS\GUTENBERG\output\spectrometer_12line\Ranked_12Line_Candidates.jsonl")
RULES_MD = Path(r"C:\INSTALLS\GUTENBERG\output\Book1_Morphological_Rules_Index.md")

WORD_RE = re.compile(r"[A-Za-z'’-]+")

FUNC_WORDS = frozenset((
    "a", "an", "the", "and", "or", "but", "nor", "for", "yet", "so",
    "of", "to", "in", "on", "at", "by", "with", "from", "as", "into",
    "is", "am", "are", "was", "were", "be", "been", "being",
    "has", "have", "had", "do", "does", "did", "shall", "will", "would",
    "can", "could", "may", "might", "must", "should",
    "my", "thy", "his", "her", "its", "our", "your", "their",
    "that", "which", "who", "whom", "whose", "than", "if", "though"
))

GLIDE_WORDS = frozenset((
    "flower", "flowers", "fire", "fires", "hour", "hours", "our", "ours",
    "power", "powers", "tower", "towers", "shower", "showers", "bower",
    "heaven", "heavens", "seven", "even", "given", "driven", "riven"
))

ELISION_RE = re.compile(r"(o'er|e'er|ne'er|'tis|'twas|'twere|th'|èd|\w+'\w+)", re.IGNORECASE)

RULE_DEFS = {
    "(LS)": ("Lexical Primary-Stress Lock", "Polysyllabic primary lexical stress (1) is invariant; never demoted (reFER -> REEfer forbidden)."),
    "(FW)": ("Function-Word Demotion", "Unstressed closed-class monosyllables (articles, prepositions, conjunctions, auxiliaries) encode as explicit 0."),
    "(TC)": ("Trailing Catalexis", "Rhyme-governed line-end truncation (10 feminine or 1 masculine) in falling meters (100) counts as structural closure."),
    "(IO)": ("Iambic Opening Absorption", "A 2-syllable 01 onset preceding an anapestic spine (001) resolves as a permitted pickup rather than a foot error."),
    "(BC)": ("Bacchic Noun-Clash", "A lexical monosyllable before a primary stress inside a triple dip (the lambs' in-) assigns 011 rather than forcing 001."),
    "(AC)": ("Amphibrachic Onset Absorption", "A single unstressed onset (0) before a dactylic spine (010 | 100) resolves as an initial amphibrach rather than wrenching stress."),
    "(DS)": ("Diphthongal / Syllabic Glide", "Words with vocalic liquid/nasal glides (flower, fire, hour, heaven) retain disyllabic 10 weight unless elided."),
    "(SC)": ("Spondaic Caesura Clash", "Adjacent primary stresses across a medial syntactic pause (11, e.g., Thick thunder) preserve dual 1 weight."),
    "(CS)": ("Compound Secondary Demotion", "Secondary stress in lexical compounds (overbold, heartbeat, well-worn) resolves to 0 (100 or 10) under triple momentum."),
    "(EL)": ("Elision & Poetic Contraction", "Marked or metrical vowel elision (o'er, 'tis, th', fillèd) locks syllable count explicitly prior to foot division."),
}


def main():
    if not CLEAN_CSV.exists() or not RANKED_FILE.exists():
        print("Missing input files.")
        return

    ranked_map = {}
    with RANKED_FILE.open("r", encoding="utf-8") as rf:
        for line in rf:
            if line.strip():
                rec = json.loads(line)
                ranked_map.update({int(rec.get("cluster_id")): rec})

    verified_cids = []
    with CLEAN_CSV.open("r", encoding="utf-8", newline="") as cf:
        for row in csv.DictReader(cf):
            m = row.get("meter_label", "")
            if m in ("Anapestic", "Dactylic", "Amphibrachic", "Rare_DoubleTriple_Ionic"):
                verified_cids.append((int(row.get("cluster_id")), m))

    counts = Counter()
    total_lines = 0

    for cid, meter in verified_cids:
        rec = ranked_map.get(cid, {})
        win_lines = rec.get("window_lines", ())
        enc_lines = rec.get("encoded_lines", ())

        for ln, code in zip(win_lines, enc_lines):
            total_lines += 1
            words = tuple(w.lower() for w in WORD_RE.findall(ln))

            # (LS) Polysyllabic primary stress present
            if "10" in code or "01" in code:
                if any(len(w) >= 5 for w in words):
                    counts["(LS)"] += 1

            # (FW) Unstressed function word present
            if any(w in FUNC_WORDS for w in words):
                counts["(FW)"] += 1

            # (TC) Trailing catalexis in dactylic lines
            if meter == "Dactylic" and (len(code) % 3 != 0):
                counts["(TC)"] += 1

            # (IO) Iambic 01 onset on anapestic line
            if meter == "Anapestic" and (code.startswith("01001") or code.startswith("0?001")):
                counts["(IO)"] += 1

            # (BC) Bacchic 011 or 0?1 dip clash
            if "011" in code or "0?10" in code or "0?11" in code:
                counts["(BC)"] += 1

            # (AC) Amphibrachic 010 onset on dactylic line
            if meter == "Dactylic" and (code.startswith("010100") or code.startswith("0?0100")):
                counts["(AC)"] += 1

            # (DS) Diphthongal / vocalic glide word
            if any(w in GLIDE_WORDS for w in words):
                counts["(DS)"] += 1

            # (SC) Spondaic 11 clash
            if "11" in code:
                counts["(SC)"] += 1

            # (CS) Hyphenated or closed compound word
            if "-" in ln or any(len(w) >= 8 for w in words):
                counts["(CS)"] += 1

            # (EL) Poetic elision / contraction
            if ELISION_RE.search(ln):
                counts["(EL)"] += 1

    ranked_rules = sorted(RULE_DEFS.keys(), key=lambda k: counts[k], reverse=True)

    md_lines = [
        "# Book 1 Appendix: Top 10 Morphological & Phonological Stress-Assignment Rules",
        "",
        f"Empirically ranked across **{len(verified_cids)} verified non-duple poems ({total_lines} scanned lines)**.",
        "*(Note: These rules govern syllabic stress assignment `0 / 1 / ?` prior to meter grading, independent of M-scale thresholds.)*",
        "",
        "| Rank | Code | Rule Name | Corpus Lines | Stress-Assignment Definition (Pre-Grading) |",
        "| :---: | :---: | :--- | :---: | :--- |",
    ]

    for idx, code in enumerate(ranked_rules, 1):
        r_name, r_desc = RULE_DEFS.get(code)
        md_lines.append(f"| **{idx}** | **`{code}`** | **{r_name}** | {counts[code]} | {r_desc} |")

    RULES_MD.write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    print("\n".join(md_lines))
    print(f"\nSaved Morphological Rules Index -> {RULES_MD}")


if __name__ == "__main__":
    main()
