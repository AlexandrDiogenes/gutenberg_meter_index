from pathlib import Path

p = Path("C:/INSTALLS/GUTENBERG/italian_endecasillabo_scanner.py")
code = p.read_text(encoding="utf-8")

old_line = "        line = raw.strip()"
new_line = "        line = raw.strip().replace(\"\\u2019\", \"'\").replace(\"\\u2018\", \"'\")"
assert old_line in code, "old_line not found"
code = code.replace(old_line, new_line, 1)

p.write_text(code, encoding="utf-8")
print("Normalized curly apostrophes in italian_endecasillabo_scanner.py.")
