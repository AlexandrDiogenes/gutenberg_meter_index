import json
from pathlib import Path

base = Path("C:/INSTALLS/GUTENBERG/output")
target = base / "spectrometer_12line" / "Continuous_Epics_Scored.jsonl"

if not target.exists():
    matches = tuple(base.rglob("*Epics_Scored*.jsonl"))
    if matches:
        target = next(iter(matches))
    else:
        print("Could not find Continuous_Epics_Scored.jsonl under", base)
        raise SystemExit(1)

with target.open(encoding="utf-8") as fh:
    for idx, line in enumerate(fh, 1):
        if not line.strip():
            continue
        r = json.loads(line)
        span = int(r.get("end_line", 0)) - int(r.get("start_line", 0))
        title = r.get("nearest_poem_header") or r.get("book_info", "")
        print(f"{idx:02d} | GID:{r.get('gid')} | Lines:{span} | {r.get('detected_meter')} -> {r.get('fujita_grade')} (G1:{r.get('gate1_pct')}% / Fin:{r.get('final_pct')}%) | {title}")
        if r.get("fujita_grade") in ("M4", "M3", "M2"):
            for s in r.get("sample_lines", ()):
                print(f"    > {s}")
