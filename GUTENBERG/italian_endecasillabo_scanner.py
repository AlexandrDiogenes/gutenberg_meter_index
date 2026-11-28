import re
import sys
from collections import Counter
from itertools import islice
from pathlib import Path

ROOT = Path("C:/INSTALLS/GUTENBERG")
PUNCT_BREAK_RE = re.compile(r"[,;:.!?—-]")
WORD_PUNCT_RE = re.compile(r"([A-Za-zÀ-ÖØ-öø-ÿ']+)([^A-Za-zÀ-ÖØ-öø-ÿ']*)")

ITALIAN_CLITICS = frozenset((
    "il", "lo", "la", "i", "gli", "le", "un", "uno", "una",
    "di", "del", "dello", "della", "dei", "degli", "delle",
    "a", "al", "allo", "alla", "ai", "agli", "alle",
    "da", "dal", "dallo", "dalla", "dai", "dagli", "dalle",
    "in", "nel", "nello", "nella", "nei", "negli", "nelle",
    "con", "col", "coi", "su", "sul", "sullo", "sulla", "sui", "sugli", "sulle",
    "per", "tra", "fra", "e", "ed", "o", "od", "ma", "che", "se", "non",
    "mi", "ti", "si", "ci", "vi", "ne", "me", "te", "ce", "ve",
    "l", "d", "m", "t", "s", "c", "v", "n", "ch", "qu"
))

ITALIAN_CLAUSE_STARTERS = frozenset((
    "e", "ed", "o", "od", "ma", "che", "se", "non", "per", "tra", "fra",
    "di", "a", "da", "in", "con", "su", "nel", "nella", "del", "della",
    "al", "alla", "dal", "dalla", "ove", "dove", "quando", "mentre",
    "come", "quanto", "poi", "però", "quindi", "onde", "cui", "chi"
))

ITALIAN_SDRUCCIOLE = frozenset((
    "anima", "anime", "animo", "ultimo", "ultima", "ultimi", "ultime",
    "lagrime", "lacrime", "popolo", "secolo", "secoli", "spirito", "spiriti",
    "misero", "misera", "miseri", "subito", "subita", "candida", "candido",
    "vergine", "vergini", "uomo", "uomini", "angelo", "angeli", "tenebre",
    "fulmine", "turbine", "margine", "ordine", "carcere", "cenere",
    "polvere", "albero", "alberi", "nuvole", "piccola", "piccolo", "simile"
))

ACCENTED_VOWELS = frozenset("àèéìòóùÀÈÉÌÒÓÙ")
VOWELS_ALL = frozenset("aeiouyAEIOUYàèéìòóùÀÈÉÌÒÓÙ")
WEAK_VOWELS = frozenset("iuIUìùÌÙ")


APOCOPATED_OXYTONES = frozenset((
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
        i += 1

    if not groups:
        return (("0", w),)

    num_syl = len(groups)
    stressed_idx = None
    for idx, (s, e) in enumerate(groups):
        nuc = "".join(islice(w, s, e + 1))
        if any(c in ACCENTED_VOWELS for c in nuc):
            stressed_idx = idx

    if stressed_idx is None:
        if w in ITALIAN_CLITICS:
            stressed_idx = -1
        elif w in APOCOPATED_OXYTONES:
            stressed_idx = num_syl - 1
        elif num_syl == 1:
            stressed_idx = 0
        elif w in ITALIAN_SDRUCCIOLE and num_syl >= 3:
            stressed_idx = num_syl - 3
        else:
            stressed_idx = num_syl - 2

    out = []
    for idx in range(num_syl):
        st = "1" if idx == stressed_idx else "0"
        out.append((st, w))
    return tuple(out)


def tokenize_italian_line(line):
    raw_tokens = []
    for m in WORD_PUNCT_RE.finditer(line):
        w_txt = m.group(1)
        trailing = m.group(2)
        has_punct = bool(PUNCT_BREAK_RE.search(trailing))
        syls = syllabify_italian_word(w_txt)
        if syls:
            raw_tokens.append((w_txt, has_punct, syls))

    merged_tokens = []
    idx = 0
    total = len(raw_tokens)
    while idx < total:
        w_txt, has_punct, syls = raw_tokens[idx]
        low = w_txt.lower()
        if w_txt.endswith("'") and idx + 1 < total:
            nxt_w, nxt_p, nxt_s = raw_tokens[idx + 1]
            raw_tokens[idx + 1] = (w_txt + nxt_w, nxt_p, nxt_s)
            idx += 1
            continue

        if not has_punct and idx + 1 < total:
            nxt_w, _, _ = raw_tokens[idx + 1]
            nxt_low = nxt_w.lower().lstrip("'")
            if low[-1:] in VOWELS_ALL and nxt_low[:1] in VOWELS_ALL:
                last_st, _ = syls[-1]
                if last_st == "0" and len(syls) > 1:
                    syls = tuple(islice(syls, 0, len(syls) - 1))
                elif last_st == "0" and len(syls) == 1:
                    idx += 1
                    continue
        merged_tokens.append((w_txt, has_punct, syls))
        idx += 1
    return tuple(merged_tokens)
def score_it_caesura(flat_syls, tokens, target_1based):
    for pos in (target_1based, target_1based + 1):
        idx0 = pos - 1
        if idx0 >= len(flat_syls):
            continue
        st, w_idx, is_end, has_punct = flat_syls[idx0]
        if not is_end:
            continue
        anchor_st, anchor_w, _, _ = flat_syls[target_1based - 1]
        if anchor_st != "1" or anchor_w != w_idx:
            continue
        w_txt, _, _ = tokens[w_idx]
        if w_txt.lower() in ITALIAN_CLITICS:
            continue
        if has_punct:
            return 3
        if w_idx + 1 < len(tokens):
            nxt_w, _, _ = tokens[w_idx + 1]
            if nxt_w.lower() in ITALIAN_CLAUSE_STARTERS:
                return 2
        return 1
    return 0


def scan_italian_lines(lines_iter):
    stats = Counter()
    samples = []

    for raw in lines_iter:
        line = raw.strip().replace("\u2019", "'").replace("\u2018", "'")
        if not line or len(line) < 10:
            continue
        tokens = tokenize_italian_line(line)
        flat = []
        for w_idx, (w_txt, has_punct, syls) in enumerate(tokens):
            s_len = len(syls)
            for s_i, (st, _) in enumerate(syls):
                is_end = (s_i + 1 == s_len)
                flat.append((st, w_idx, is_end, has_punct and is_end))

        n = len(flat)
        stats["total_lines"] += 1
        if n not in (10, 11, 12):
            stats["non_endeca"] += 1
            continue

        stats["endeca_lines"] += 1
        stress_str = "".join(st for st, _, _, _ in flat)

        if len(stress_str) >= 10 and next(islice(stress_str, 9, 10)) == "1":
            stats["anchor10_stress"] += 1

        p4 = score_it_caesura(tuple(flat), tokens, 4)
        p6 = score_it_caesura(tuple(flat), tokens, 6)
        if p4 >= 2:
            stats["pivot4_strong"] += 1
        if p6 >= 2:
            stats["pivot6_strong"] += 1

        core10 = "".join(islice(stress_str, 0, 10))
        beats = core10.count("1")
        stats[f"beats_{beats}"] += 1

        if "1001" in core10:
            stats["stress_choriamb_1001"] += 1
        if "0011" in core10:
            stats["stress_ionic_0011"] += 1

        if len(samples) < 12:
            samples.append((p4, p6, stress_str, line))

    return stats, samples


BUILTIN_ITALIAN_CORPUS = (
    "Nel mezzo del cammin di nostra vita",
    "mi ritrovai per una selva oscura,",
    "ché la diritta via era smarrita.",
    "Ahi quanto a dir qual era è cosa dura",
    "esta selva selvaggia e aspra e forte",
    "che nel pensier rinova la paura!",
    "Tant' è amara che poco è più morte;",
    "ma per trattar del ben ch'i' vi trovai,",
    "dirò de l'altre cose ch'i' v'ho scorte.",
    "Io non so ben ridir com' i' v'intrai,",
    "tant' era pien di sonno a quel punto",
    "che la verace via abbandonai.",
    "Ma poi ch'i' fui al piè d'un colle giunto,",
    "là dove terminava quella valle",
    "che m'avea di paura il cor compunto,",
    "guardai in alto e vidi le sue spalle",
    "vestite già de' raggi del pianeta",
    "che mena dritto altrui per ogne calle.",
    "Allor fu la paura un poco queta,",
    "che nel lago del cor m'era durata",
    "la notte ch'i' passai con tanta pieta.",
    "Amor, ch'al cor gentil ratto s'apprende,",
    "prese costui de la bella persona",
    "che mi fu tolta; e 'l modo ancor m'offende.",
    "Amor, ch'a nullo amato amar perdona,",
    "mi prese del costui piacer sì forte,",
    "che, come vedi, ancor non m'abbandona.",
    "Amor condusse noi ad una morte.",
    "Caina attende chi a vita ci spense.",
    "Voi ch'ascoltate in rime sparse il suono",
    "di quei sospiri ond' io nudriva 'l core",
    "in sul mio primo giovenile errore",
    "quand' era in parte altr' uom da quel ch'i' sono,",
    "del vario stile in ch'io piango et ragiono",
    "fra le vane speranze e 'l van dolore,",
    "ove sia chi per prova intenda amore,",
    "spero trovar pietà, nonché perdono.",
    "Ma ben veggio or sì come al popol tutto",
    "favola fui gran tempo, onde sovente",
    "di me medesmo meco mi vergogno;",
    "et del mio vaneggiar vergogna è 'l frutto,",
    "e 'l pentersi, e 'l conoscer chiaramente",
    "che quanto piace al mondo è breve sogno.",
    "Solo et pensoso i più deserti campi",
    "vo mesurando a passi tardi et lenti,",
    "et gli occhi porto per fuggire intenti",
    "ove vestigio uman l'arena stampi.",
    "Erano i capei d'oro a l'aura sparsi",
    "che 'n mille dolci nodi gli avolgea,",
    "e 'l vago lume oltra misura ardea",
    "di quei begli occhi, ch'or ne son sì scarsi;",
)


args = tuple(islice(sys.argv, 1, None))
if args:
    in_path = Path(next(iter(args)))
    with in_path.open("r", encoding="utf-8") as f:
        lines_to_scan = tuple(f.readlines())
    source_label = f"ITALIAN FILE: {in_path.name}"
else:
    lines_to_scan = BUILTIN_ITALIAN_CORPUS
    source_label = "BUILTIN DANTE & PETRARCH CALIBRATION SAMPLE"

st, ex = scan_italian_lines(lines_to_scan)
n = max(1, st["endeca_lines"])
print(f"\n================ {source_label} ================")
print(f"Total lines scanned        : {st['total_lines']}")
print(f"Valid Endecasillabo (10-12): {st['endeca_lines']} ({100.0 * st['endeca_lines'] / max(1, st['total_lines']):.1f}%)")
print(f"Anchor 10 Stressed         : {100.0 * st['anchor10_stress'] / n:.1f}%")
print(f"Strong Pivot 4 (a minore)  : {100.0 * st['pivot4_strong'] / n:.1f}%")
print(f"Strong Pivot 6 (a maiore)  : {100.0 * st['pivot6_strong'] / n:.1f}%")
print(f"Accentual Choriamb (1001)  : {100.0 * st['stress_choriamb_1001'] / n:.1f}%")
print(f"Accentual Ionic (0011)     : {100.0 * st['stress_ionic_0011'] / n:.1f}%")
print(f"Bridges 3-Beat Lines       : {100.0 * st['beats_3'] / n:.1f}%")
print("\n--- SAMPLE ITALIAN SCANSIONS ---")
for p4, p6, s_str, ln in ex:
    print(f"  [P4={p4} P6={p6}] S:{s_str:<11} | {ln}")
