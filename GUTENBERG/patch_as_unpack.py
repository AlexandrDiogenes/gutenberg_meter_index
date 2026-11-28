from pathlib import Path

p = Path("C:/INSTALLS/GUTENBERG/scan_as_and_hendecasyllabic.py")
code = p.read_text(encoding="utf-8")

old_as = '''    idx_l2, on_l2, w_l2, end_l2, punct_l2 = lift_positions
    idx_l3, on_l3, w_l3, _, _ = lift_positions
    if w_l2 == w_l3:
        return False

    has_caesura = punct_l2 or (idx_l3 - idx_l2 == 1) or (w_l3 - w_l2 >= 1)
    if not has_caesura:
        return False

    on_a1 = lift_positions
    on_a2 = on_l2
    on_b1 = on_l3
    on_b2 = lift_positions'''

new_as = '''    a1, a2, b1, b2 = lift_positions
    _, on_a1, _, _, _ = a1
    idx_l2, on_a2, w_l2, end_l2, punct_l2 = a2
    idx_l3, on_b1, w_l3, _, _ = b1
    _, on_b2, _, _, _ = b2
    if w_l2 == w_l3:
        return False

    has_caesura = punct_l2 or (idx_l3 - idx_l2 == 1) or (w_l3 - w_l2 >= 1)
    if not has_caesura:
        return False'''

assert old_as in code, "old_as not found"
code = code.replace(old_as, new_as, 1)

old_print = '''for row in islice(hits, 15):
    print(f"  [{row} | gid:{row}] {row} ({row}) -> {row} | {row}")'''

new_print = '''for tier, gid, title, m_type, pct, n_ln, first_ln in islice(hits, 15):
    print(f"  [{tier} | gid:{gid}] {m_type} ({pct}) | {title} -> {first_ln}")'''

assert old_print in code, "old_print not found"
code = code.replace(old_print, new_print, 1)

p.write_text(code, encoding="utf-8")
print("Patched is_as_alliterative_line and print loop cleanly.")
