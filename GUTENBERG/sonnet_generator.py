def generate_sonnet_variations():
    # Constraints
    MAX_RUN = 2
    MAX_GAP = 2  # Max intervening items, so max distance = 3
    
    valid_octaves = []
    valid_sestets = []
    valid_sonnets = []

    def is_valid_step(sequence, next_val):
        # Check Run Length (No 3 consecutive)
        if len(sequence) >= 2:
            if sequence[-1] == next_val and sequence[-2] == next_val:
                return False
        
        # Check Gap (Max 2 intervening items between consecutive occurrences)
        # Find the last occurrence of next_val
        if next_val in sequence:
            last_index = -1
            for i in range(len(sequence) - 1, -1, -1):
                if sequence[i] == next_val:
                    last_index = i
                    break
            
            if last_index != -1:
                gap = (len(sequence) - 1) - last_index - 1
                if gap > MAX_GAP:
                    return False
        return True

    def backtrack(current_seq, max_val_used, target_length, results):
        if len(current_seq) == target_length:
            results.append(tuple(current_seq))
            return

        # Try existing values
        for val in range(max_val_used + 1):
            if is_valid_step(current_seq, val):
                current_seq.append(val)
                backtrack(current_seq, max_val_used, target_length, results)
                current_seq.pop()
        
        # Try new value (Canonical labeling: must be max_val_used + 1)
        new_val = max_val_used + 1
        # Optimization: If adding a new value, check if it violates gap rules for future? 
        # No, new values have no history, so always valid regarding gap/run initially.
        # But we must ensure we don't exceed available "alphabet" implicitly? 
        # Canonical RGS allows infinite alphabet theoretically, limited by length.
        if new_val < 26: # Arbitrary limit, practically limited by length 14
             if is_valid_step(current_seq, new_val):
                current_seq.append(new_val)
                backtrack(current_seq, new_val, target_length, results)
                current_seq.pop()

    # Generate Octaves (Length 8)
    backtrack([], -1, 8, valid_octaves)
    
    # Generate Sestets (Length 6)
    backtrack([], -1, 6, valid_sestets)
    
    # Generate Full Sonnets (Length 14) - Optional, takes a few seconds
    # backtrack([], -1, 14, valid_sonnets) 

    return valid_octaves, valid_sestets, valid_sonnets

def to_rhyme_scheme(seq):
    mapping = {}
    next_char_code = ord('A')
    scheme = []
    for val in seq:
        if val not in mapping:
            mapping[val] = chr(next_char_code)
            next_char_code += 1
        scheme.append(mapping[val])
    return "".join(scheme)

if __name__ == "__main__":
    print("Generating valid variations...")
    octaves, sestets, sonnets = generate_sonnet_variations()
    
    print(f"Exact Count Octaves (Length 8): {len(octaves)}")
    print(f"Exact Count Sestets (Length 6): {len(sestets)}")
    print(f"Exact Count Full Sonnets (Length 14): {len(sonnets)}")
    
    # Save to file
    with open("sonnet_variations.txt", "w") as f:
        f.write(f"OCTAVES ({len(octaves)}):\n")
        for seq in octaves:
            f.write(to_rhyme_scheme(seq) + "\n")
        
        f.write(f"\nSESTETS ({len(sestets)}):\n")
        for seq in sestets:
            f.write(to_rhyme_scheme(seq) + "\n")
            
        f.write(f"\nFULL SONNETS ({len(sonnets)}):\n")
        for seq in sonnets:
            f.write(to_rhyme_scheme(seq) + "\n")
            
    print("Saved to 'sonnet_variations.txt'")