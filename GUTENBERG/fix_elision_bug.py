from pathlib import Path

p = Path("C:/INSTALLS/GUTENBERG/scan_paradise_lost_hendecasyllabic.py")
code = p.read_text(encoding="utf-8")

code = code.replace(
    "total_syls = sum(len(tok) for tok in tokens)",
    "total_syls = sum(len(tok[2]) for tok in tokens)"
)
code = code.replace(
    "cleaned = tuple(tok for tok in working if len(tok) > 0)",
    "cleaned = tuple(tok for tok in working if len(tok[2]) > 0)"
)
code = code.replace(
    'if nxt_phs and nxt_phs[-1:].isdigit() and st == "0" and nxt_st == "0":',
    'if nxt_phs and next(iter(nxt_phs))[-1:].isdigit() and st == "0" and nxt_st == "0":'
)

p.write_text(code, encoding="utf-8")
print("Fixed elision tuple checks.")
