from pathlib import Path

p = Path("C:/INSTALLS/GUTENBERG/italian_endecasillabo_scanner.py")
code = p.read_text(encoding="utf-8")

old_func = '''def syllabify_italian_word(raw_word):
    w = raw_word.lower().strip("'")
    if not w:
        return ()
    groups = []
    i = 0
    n = len(w)
    while i < n:
        ch = w[i]
        if ch in VOWELS_ALL:
            start = i
            while i + 1 < n and w[i + 1] in VOWELS_ALL:
                cur = w[i]
                nxt = w[i + 1]
                if (cur in WEAK_VOWELS and nxt not in ACCENTED_VOWELS) or (nxt in WEAK_VOWELS and nxt not in ACCENTED_VOWELS):
                    i += 1
                else:
                    break
            groups.append((start, i))
        i += 1'''

new_func = '''APOCOPATED_OXYTONES = frozenset((
    "cammin", "pensier", "amor", "dolor", "onor", "signor", "valor",
    "splendor", "ardor", "furor", "timor", "error", "allor", "ancor",
    "fin", "piè", "mer", "cor", "fior", "ciel", "sol", "mar", "ver"
))

def syllabify_italian_word(raw_word):
    w = raw_word.lower().strip("'")
    if not w:
        return ()
    if w in ("ahi", "ehi", "ohi", "ah", "oh", "eh"):
        return (("1", w),)
    groups = []
    i = 0
    n = len(w)
    while i < n:
        ch = w[i]
        if ch in VOWELS_ALL:
            start = i
            while i + 1 < n and w[i + 1] in VOWELS_ALL:
                cur = w[i]
                nxt = w[i + 1]
                # Word-final -ai, -ei, -oi in Italian verb forms (ritrovai, passai, trovai) are disyllabic (hiatus)
                is_word_end_pair = (i + 2 == n) and (cur in "aeoAEO") and (nxt in "iI")
                if not is_word_end_pair and ((cur in WEAK_VOWELS and nxt not in ACCENTED_VOWELS) or (nxt in WEAK_VOWELS and nxt not in ACCENTED_VOWELS)):
                    i += 1
                else:
                    break
            groups.append((start, i))
        i += 1'''

assert old_func in code, "old_func not found"
code = code.replace(old_func, new_func, 1)

old_stress = '''        if w in ITALIAN_CLITICS:
            stressed_idx = -1
        elif num_syl == 1:
            stressed_idx = 0'''

new_stress = '''        if w in ITALIAN_CLITICS:
            stressed_idx = -1
        elif w in APOCOPATED_OXYTONES:
            stressed_idx = num_syl - 1
        elif num_syl == 1:
            stressed_idx = 0'''

assert old_stress in code, "old_stress not found"
code = code.replace(old_stress, new_stress, 1)

p.write_text(code, encoding="utf-8")
print("Patched Italian syllabifier & oxytones.")
