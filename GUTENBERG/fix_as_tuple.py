from pathlib import Path

p = Path("C:/INSTALLS/GUTENBERG/scan_as_and_hendecasyllabic.py")
code = p.read_text(encoding="utf-8")

old_res = '''            prev_1 = (idx > 0 and next(islice(raw_flat, idx - 1, idx)) == "1")
            next_1 = (idx + 1 < len(raw_flat) and next(islice(raw_flat, idx + 1, idx + 2)) == "1")'''

new_res = '''            prev_1 = (idx > 0 and next(islice(raw_flat, idx - 1, idx)) == "1")
            next_1 = (idx + 1 < len(raw_flat) and next(islice(raw_flat, idx + 1, idx + 2)) == "1")'''

# Fix tuple unpacking cleanly using an inline helper check
old_block = '''    resolved = []
    for idx, (st, onset, w_idx, is_end, p_after) in enumerate(raw_flat):
        if st == "?":
            # Content monosyllable defaults to '1' unless flanked by two '1's
            prev_1 = (idx > 0 and next(islice(raw_flat, idx - 1, idx)) == "1")
            next_1 = (idx + 1 < len(raw_flat) and next(islice(raw_flat, idx + 1, idx + 2)) == "1")
            r_st = "0" if (prev_1 and next_1) else "1"
        else:
            r_st = st
        resolved.append((r_st, onset, w_idx, is_end, p_after))'''

new_block = '''    st_only = tuple(item_st for item_st, _, _, _, _ in raw_flat)
    resolved = []
    for idx, (st, onset, w_idx, is_end, p_after) in enumerate(raw_flat):
        if st == "?":
            prev_1 = (idx > 0 and next(islice(st_only, idx - 1, idx)) == "1")
            next_1 = (idx + 1 < len(st_only) and next(islice(st_only, idx + 1, idx + 2)) == "1")
            r_st = "0" if (prev_1 or next_1) else "1"
        else:
            r_st = st
        resolved.append((r_st, onset, w_idx, is_end, p_after))'''

assert old_block in code, "old_block not found"
code = code.replace(old_block, new_block, 1)
p.write_text(code, encoding="utf-8")
print("Fixed 5-tuple stress resolution in flatten_syllables.")
