import json
import re
from pathlib import Path

BASE_DIR = Path(r"C:\INSTALLS\GUTENBERG\output")
CANDIDATES_FILE = BASE_DIR / "NonDuple_Candidate_Poems.jsonl"
EPICS_FILE = BASE_DIR / "Continuous_Epics_Summary.txt"
HITS_OUT = BASE_DIR / "Known_Benchmark_Hits.jsonl"
REMAINING_OUT = BASE_DIR / "NonDuple_Remaining_For_Triage.jsonl"

BENCHMARK_TITLES = [
    {"title": "The Bridge of Sighs", "author": "Thomas Hood", "fujita": "MH"},
    {"title": "Bridge of Sighs", "author": "Thomas Hood", "fujita": "MH"},
    {"title": "Charge of the Light Brigade", "author": "Alfred, Lord Tennyson", "fujita": "M1"},
    {"title": "Misconceptions", "author": "Robert Browning", "fujita": "M3"},
    {"title": "Pasa Thalassa Thalassa", "author": "Robert Browning", "fujita": "M3"},
    {"title": "The Lost Leader", "author": "Robert Browning", "fujita": "M3"},
    {"title": "Lost Leader", "author": "Robert Browning", "fujita": "M3"},
    {"title": "The Voice", "author": "Thomas Hardy", "fujita": "M3"},
    {"title": "Children of the Lord's Supper", "author": "Henry Wadsworth Longfellow", "fujita": "M3"},
    {"title": "Hexameters", "author": "Samuel Taylor Coleridge", "fujita": "M3"},
    {"title": "The Train Dogs", "author": "Emily Pauline Johnson", "fujita": "M2"},
    {"title": "Train Dogs", "author": "Emily Pauline Johnson", "fujita": "M2"},
    {"title": "The Paradox", "author": "Paul Laurence Dunbar", "fujita": "M3"},
    {"title": "Black Samson of Brandywine", "author": "Paul Laurence Dunbar", "fujita": "M3"},
    {"title": "Factory Windows Are Always Broken", "author": "Vachel Lindsay", "fujita": "M2"},
    {"title": "Union and Liberty", "author": "Oliver Wendell Holmes", "fujita": "M3"},
    {"title": "At Last the Women Are Moving", "author": "Genevieve Taggard", "fujita": "M3"},
    {"title": "For Sleep or Death", "author": "Ruth Pitter", "fujita": "M3"},
]

def normalize(text: str) -> str:
    return re.sub(r"[^a-z0-9\s]", "", text.lower()).strip()

# Compile word-boundary patterns for safe title matching
COMPILED_PATTERNS = [
    (
        re.compile(r"\b" + re.escape(normalize(item["title"])) + r"\b"),
        item
    )
    for item in BENCHMARK_TITLES
]

def extract_title_fields(record: dict) -> str:
    # Inspect all non-line string/list metadata fields (e.g., title, poem_title, book_title, header)
    parts = []
    for k, v in record.items():
        if k in {"lines", "blocks", "stanzas", "text"}:
            continue
        if isinstance(v, str):
            parts.append(v)
        elif isinstance(v, list):
            parts.extend(str(x) for x in v if isinstance(x, (str, int)))
    return normalize(" ".join(parts))

def main():
    hits = []
    remaining = []
    matched_titles = set()

    with CANDIDATES_FILE.open("r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            rec = json.loads(line)
            title_blob = extract_title_fields(rec)

            matched_item = None
            for pattern, item in COMPILED_PATTERNS:
                if pattern.search(title_blob):
                    matched_item = item
                    break

            if matched_item:
                rec["benchmark_title"] = matched_item["title"]
                rec["benchmark_author"] = matched_item["author"]
                rec["upgraded_fujita"] = matched_item["fujita"]
                hits.append(rec)
                matched_titles.add(matched_item["title"])
            else:
                remaining.append(rec)

    with HITS_OUT.open("w", encoding="utf-8") as f:
        for rec in hits:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    with REMAINING_OUT.open("w", encoding="utf-8") as f:
        for rec in remaining:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    print(f"Scanned {len(hits) + len(remaining):,} candidate clusters.")
    print(f"Moved {len(hits):,} matched clusters -> {HITS_OUT.name}")
    print(f"Wrote {len(remaining):,} remaining clusters -> {REMAINING_OUT.name}")
    print("\nUnique Benchmark Titles Matched in Candidates:")
    for t in sorted(matched_titles):
        print(f"  - {t}")

    if EPICS_FILE.exists():
        epics_text = normalize(EPICS_FILE.read_text(encoding="utf-8", errors="ignore"))
        epic_hits = [
            item["title"]
            for pattern, item in COMPILED_PATTERNS
            if pattern.search(epics_text)
        ]
        if epic_hits:
            print("\nAlso found in Continuous_Epics_Summary.txt:")
            for t in sorted(set(epic_hits)):
                print(f"  - {t}")

if __name__ == "__main__":
    main()
