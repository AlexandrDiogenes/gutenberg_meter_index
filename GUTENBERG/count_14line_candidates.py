import csv
import json
from collections import defaultdict
from itertools import islice
from pathlib import Path

ROOT = Path("C:/INSTALLS/GUTENBERG/output")
CLEAN_CSV = ROOT / "Classified_Poems_Clean.csv"
TROCHAIC_FILE = ROOT / "Trochaic_Clean.jsonl"

ana_14 = []
if CLEAN_CSV.exists():
    with CLEAN_CSV.open("r", encoding="utf-8", newline="") as cf:
        for row in csv.DictReader(cf):
            if row.get("meter_label") == "Anapestic":
                s_raw = str(row.get("start_line", "")).strip()
                e_raw = str(row.get("end_line", "")).strip()
                if s_raw.isdigit() and e_raw.isdigit():
                    span = int(e_raw) - int(s_raw) + 1
                    if 13 <= span <= 16:
                        ana_14.append((span, row.get("gid"), row.get("fujita_grade"), row.get("poem_header")))

by_gid = defaultdict(list)
if TROCHAIC_FILE.exists():
    with TROCHAIC_FILE.open("r", encoding="utf-8") as tf:
        for line in tf:
            if line.strip():
                r = json.loads(line)
                s_raw = str(r.get("start_line", "")).strip()
                e_raw = str(r.get("end_line", "")).strip()
                if s_raw.isdigit() and e_raw.isdigit():
                    by_gid[str(r.get("gid", ""))].append((
                        int(s_raw),
                        int(e_raw),
                        r.get("nearest_poem_header", "")
                    ))

tro_exact14 = []
tro_13_to_15 = []
for gid, spans in by_gid.items():
    spans.sort()
    cur_s, cur_e, cur_hdr = 0, 0, ""
    for s_ln, e_ln, hdr in spans:
        if cur_s == 0:
            cur_s, cur_e, cur_hdr = s_ln, e_ln, hdr
        elif s_ln <= cur_e + 4:
            cur_e = max(cur_e, e_ln)
        else:
            sz = cur_e - cur_s + 1
            if sz == 14:
                tro_exact14.append((sz, gid, cur_hdr))
            elif 13 <= sz <= 15:
                tro_13_to_15.append((sz, gid, cur_hdr))
            cur_s, cur_e, cur_hdr = s_ln, e_ln, hdr
    if cur_s > 0:
        sz = cur_e - cur_s + 1
        if sz == 14:
            tro_exact14.append((sz, gid, cur_hdr))
        elif 13 <= sz <= 15:
            tro_13_to_15.append((sz, gid, cur_hdr))

print(f"Anapestic 13-16 line candidates: {len(ana_14)}")
for item in ana_14:
    print("  ANA:", item)

print(f"\nTrochaic exact 14-line candidates: {len(tro_exact14)}")
for item in islice(tro_exact14, 15):
    print("  TRO-14:", item)

print(f"\nTrochaic 13 or 15-line neighbors: {len(tro_13_to_15)}")
