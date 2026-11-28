import json
import re
from collections import defaultdict
from pathlib import Path

try:
    import pronouncing
except ImportError:
    pronouncing = None

TROCHAIC_FILE = Path("C:/INSTALLS/GUTENBERG/output/Trochaic_Clean.jsonl")
OUT_MD = Path("C:/INSTALLS/GUTENBERG/output/Trochaic_Sonnets_Check.md")
WORD_RE = re.compile(r"[A-Za-z]+")


def end_rhyme_key(line):
    words = WORD_RE.findall(line.lower())
    if not words:
        return ""
    last = words.pop()
    if pronouncing:
        phones = pronouncing.phones_for_word(last)
        if phones:
            return pronouncing.rhyming_part(next(iter(phones)))
    vowels = re.findall(r"[aeiouy]+.*", last)
    return next(iter(vowels), last)


def looks_like_sonnet_rhyme(lines):
    if len(lines) != 14:
        return False
    keys = tuple(end_rhyme_key(ln) for ln in lines)
    if any(not k for k in keys):
        return False
    k1, k2, k3, k4, k5, k6, k7, k8, k9, k10, k11, k12, k13, k14 = keys
    shakespearean = (k1 == k3 or k2 == k4) and (k13 == k14)
    petrarchan = (k1 == k4 and k2 == k3) or (k1 == k3 and k2 == k4 and k5 == k7 and k6 == k8)
    unique_rhymes = len(set(keys))
    return (shakespearean or petrarchan) and (4 <= unique_rhymes <= 8)


def main():
    by_gid = defaultdict(list)
    with TROCHAIC_FILE.open(encoding="utf-8") as tf:
        for line in tf:
            if line.strip():
                r = json.loads(line)
                s_ln = int(r.get("start_line", 0))
                lns = tuple(r.get("lines", ()))
                if s_ln > 0 and lns:
                    by_gid[str(r.get("gid", ""))].append((s_ln, lns))

    exact14_clusters = []
    for gid, blocks in by_gid.items():
        blocks.sort(key=lambda b: b)
        line_map = {}
        for s_ln, lns in blocks:
            for offset, txt in enumerate(lns):
                line_map.update({s_ln + offset: txt})

        sorted_nums = sorted(line_map.keys())
        cur_nums = []
        prev_num = -999
        for num in sorted_nums:
            if not cur_nums or num <= prev_num + 2:
                cur_nums.append(num)
                prev_num = num
            else:
                if len(cur_nums) == 14:
                    exact14_clusters.append((gid, next(iter(cur_nums)), tuple(line_map.get(n) for n in cur_nums)))
                cur_nums = [num]
                prev_num = num
        if len(cur_nums) == 14:
            exact14_clusters.append((gid, next(iter(cur_nums)), tuple(line_map.get(n) for n in cur_nums)))

    rhyme_verified = []
    for gid, s_ln, lns in exact14_clusters:
        if looks_like_sonnet_rhyme(lns):
            rhyme_verified.append((gid, s_ln, lns))

    print(f"Total contiguous 14-line trochaic runs: {len(exact14_clusters)}")
    print(f"Rhyme-verified 14-line Trochaic Sonnets: {len(rhyme_verified)}")

    md_lines = [
        "# Gutenberg Trochaic Sonnet Sanity Check",
        "",
        f"- **Contiguous 14-line trochaic runs:** {len(exact14_clusters)}",
        f"- **Rhyme-verified 14-line trochaic sonnets:** {len(rhyme_verified)}",
        "",
    ]
    for idx, (gid, s_ln, lns) in enumerate(rhyme_verified, 1):
        print(f"\n--- Trochaic Sonnet #{idx} (GID: {gid}, start_line: {s_ln}) ---")
        md_lines.append(f"## Trochaic Sonnet #{idx} (GID: {gid}, line {s_ln})")
        md_lines.append("")
        for ln in lns:
            print("  ", ln)
            md_lines.append(f"> {ln}")
        md_lines.append("")

    OUT_MD.write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    print(f"\nSaved report -> {OUT_MD}")


if __name__ == "__main__":
    main()
