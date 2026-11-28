from itertools import product

def normalize_scheme(scheme):
    # Map first occurrence of each letter to A, B, C, etc.
    letter_map = {}
    next_letter = 'A'
    normalized = []
    for c in scheme:
        if c not in letter_map:
            letter_map[c] = next_letter
            next_letter = chr(ord(next_letter) + 1)
        normalized.append(letter_map[c])
    return ''.join(normalized)

def is_valid_scheme(scheme):
    # No triple consecutive rhymes
    for i in range(len(scheme) - 2):
        if scheme[i] == scheme[i+1] == scheme[i+2]:
            return False
    # No rhyme separated by more than two lines
    last_seen = {}
    for i, c in enumerate(scheme):
        if c in last_seen:
            if i - last_seen[c] > 3:  # more than 2 lines between
                return False
        last_seen[c] = i
    return True

# Generate all schemes using A, B, C, D for 8 lines
valid = set()
for combo in product('ABCD', repeat=8):
    if is_valid_scheme(combo):
        # Ensure all rhymes appear at least twice
        if all(combo.count(c) >= 2 for c in set(combo)):
            # Normalize to canonical form
            norm = normalize_scheme(combo)
            valid.add(norm)

print(f"Total unique (non-redundant) valid schemes: {len(valid)}")
for s in sorted(valid):
    print(s)   