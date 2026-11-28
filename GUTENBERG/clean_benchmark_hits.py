import json
import re
from pathlib import Path

BASE_DIR = Path(r"C:\INSTALLS\GUTENBERG\output")
CANDIDATES_FILE = BASE_DIR / "NonDuple_Candidate_Poems.jsonl"
PREV_HITS_FILE = BASE_DIR / "Known_Benchmark_Hits.jsonl"
HITS_OUT = BASE_DIR / "Known_Benchmark_Hits.jsonl"
REMAINING_OUT = BASE_DIR / "NonDuple_Remaining_For_Triage.jsonl"

OTHER_FILES = [
    "Duple_Monosyllable_Review.jsonl",
    "Duple_Mixed_Parity_Review.jsonl",
    "Prose_And_Editorial_Noise.jsonl",
]

BENCHMARKS = [
    {"title": "The Bridge of Sighs", "author": "Hood", "fingerprint": "one more unfortunate", "fujita": "MH"},
    {"title": "Charge of the Light Brigade", "author": "Tennyson", "fingerprint": "half a league", "fujita": "M1"},
    {"title": "Misconceptions", "author": "Browning", "fingerprint": "spray the bird clung", "fujita": "M3"},
    {"title": "Pasa Thalassa Thalassa", "author": "Browning", "fingerprint": "faded out of the story", "fujita": "M3"},
    {"title": "The Lost Leader", "author": "Browning", "fingerprint": "handful of silver", "fujita": "M3"},
    {"title": "The Voice", "author": "Hardy", "fingerprint": "woman much missed", "fujita": "M3"},
    {"title": "Children of the Lord's Supper", "author": "Longfellow", "fingerprint": "pentecost day of rejoicing", "fujita": "M3"},
    {"title": "Hexameters", "author": "Coleridge", "fingerprint": "william my teacher my friend", "fujita": "M3"},
    {"title": "The Train Dogs", "author": "Johnson", "fingerprint": "out of the night and the north", "fujita": "M2"},
    {"title": "The Paradox", "author": "Dunbar", "fingerprint": "mother of sorrows", "fujita": "M3"},
    {"title": "Black Samson of Brandywine", "author": "Dunbar", "fingerprint": "black samson of brandywine", "fujita": "M3"},
    {"title": "Factory Windows Are Always Broken", "author": "Lindsay", "fingerprint": "factory windows are always", "fujita": "M2"},
    {"title": "Union and Liberty", "author": "Holmes", "fingerprint": "flag of the heroes", "fujita": "M3"},
    {"title": "At Last the Women Are Moving", "author": "Taggard", "fingerprint": "stiff legs as if they carried", "fujita": "M3"},
    {"title": "For Sleep or Death", "author": "Pitter", "fingerprint": "cure me with quietness", "fujita": "M3"},
]

def normalize(text: str) -> str:
    return re.sub(r"[^a-z0-9\s]", "", text.lower()).strip()

def get_lines(record: dict) -> list[str]:
    lines = []
    for k in ("lines", "blocks", "stanzas", "text"):
        v = record.get(k)
        if isinstance(v, list):
            for item in v:
                if isinstance(item, str):
                    lines.append(item)
                elif isinstance(item, dict) and "lines" in item:
                    lines.extend(str(x) for x in item["lines"])
        elif isinstance(v, str):
            lines.append(v)
    return lines

def extract_blobs(record: dict) -> tuple[str, str]:
    meta_parts = []
    for k, v in record.items():
        if k in {"lines", "blocks", "stanzas", "text"}:
            continue
        if isinstance(v, str):
            meta_parts.append(v)
        elif isinstance(v, list):
            meta_parts.extend(str(x) for x in v if isinstance(x, (str, int)))
    line_parts = get_lines(record)
    return normalize(" ".join(meta_parts)), normalize(" ".join(line_parts))

def match_benchmark(record: dict):
    meta_blob, line_blob = extract_blobs(record)
    for b in BENCHMARKS:
        title_ok = normalize(b["title"]) in meta_blob
        author_ok = normalize(b["author"]) in meta_blob
        fp_ok = normalize(b["fingerprint"]) in line_blob
        if fp_ok or (title_ok and author_ok):
            return b
    return None

def main():
    # 1. Audit the previous 51 hits so you see every restored item
    if PREV_HITS_FILE.exists():
        print("=== AUDITING PREVIOUS 51 HITS ===")
        kept_prev, restored_prev = 0, 0
        with PREV_HITS_FILE.open("r", encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                rec = json.loads(line)
                gid = rec.get("gid", "?")
                raw_title = rec.get("poem_title") or rec.get("title") or rec.get("header") or "(no title)"
                lines = get_lines(rec)
                first_line = lines[0][:65] if lines else "(no lines)"
                m = match_benchmark(rec)
                if m:
                    kept_prev += 1
                    print(f"  [KEEP]    gid:{gid} | {raw_title} -> {m['title']} ({m['author']})")
                else:
                    restored_prev += 1
                    print(f"  [RESTORE] gid:{gid} | {raw_title} | L1: {first_line}")
        print(f"Audit summary: {kept_prev} kept, {restored_prev} false positives restored.\n")

    # 2. Rebuild clean files from untouched NonDuple_Candidate_Poems.jsonl
    hits, remaining = [], []
    with CANDIDATES_FILE.open("r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            rec = json.loads(line)
            m = match_benchmark(rec)
            if m:
                rec["benchmark_title"] = m["title"]
                rec["benchmark_author"] = m["author"]
                rec["upgraded_fujita"] = m["fujita"]
                hits.append(rec)
            else:
                remaining.append(rec)

    with HITS_OUT.open("w", encoding="utf-8") as f:
        for rec in hits:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    with REMAINING_OUT.open("w", encoding="utf-8") as f:
        for rec in remaining:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    print("=== REBUILT TRIAGE FILES ===")
    print(f"  Verified Hits:   {len(hits):,} -> {HITS_OUT.name}")
    print(f"  Remaining Queue: {len(remaining):,} -> {REMAINING_OUT.name}")
    for h in hits:
        print(f"    * gid:{h.get('gid', '?')} | {h['benchmark_title']} ({h['benchmark_author']}) [{h['upgraded_fujita']}]")

    # 3. Read-only check across other output buckets to locate remaining PD benchmarks
    print("\n=== CROSS-BUCKET BENCHMARK LOCATOR (READ-ONLY) ===")
    for fname in OTHER_FILES:
        fpath = BASE_DIR / fname
        if not fpath.exists():
            continue
        found = []
        with fpath.open("r", encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                rec = json.loads(line)
                m = match_benchmark(rec)
                if m:
                    found.append((rec.get("gid", "?"), m["title"], m["author"], m["fujita"]))
        if found:
            print(f"  {fname}:")
            for gid, title, author, fujita in sorted(set(found)):
                print(f"    - gid:{gid} | {title} ({author}) [{fujita}]")

if __name__ == "__main__":
    main()
