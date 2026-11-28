from itertools import product

def is_valid_scheme(scheme):
    # No more than two of the same letter in a row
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

# Generate all schemes using A, B, C, D
valid = []
for combo in product('ABCD', repeat=8):
    if is_valid_scheme(combo):
        # Ensure all lines rhyme (no singletons)
        if all(combo.count(c) >= 2 for c in set(combo)):
            valid.append(''.join(combo))

print(f"Total valid schemes: {len(valid)}")
for s in valid:
    print(s)