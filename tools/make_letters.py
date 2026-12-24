"""Makes letters.blood: what the models' tokenizer turns each character beyond ASCII into.

    python3 tools/make_letters.py TOKENIZER_JSON [OTHER_TOKENIZER_JSON]      needs `tokenizers`

It asks the tokenizer itself, so the table is exact. A word is written as is; spaces mark where words are cut.
"""
import os, sys
from tokenizers import Tokenizer

def ask(path):
    t = Tokenizer.from_file(path)
    norm, pre = t.normalizer, t.pre_tokenizer
    out = {}
    for c in range(128, 0x110000):
        if 0xD800 <= c < 0xE000: continue
        n = norm.normalize_str("a" + chr(c) + "a")[1:-1]
        # Cut where the pre-tokenizer cuts.
        cuts = [w for w, _ in pre.pre_tokenize_str("a" + n + "a")]
        if len(cuts) == 1: s = cuts[0][1:-1]
        else: s = cuts[0][1:] + " " + " ".join(cuts[1:-1]) + " " + cuts[-1][:-1]
        out[c] = " " if not s.strip() and s else s.replace("  ", " ")
    return out

tables = [ask(p) for p in sys.argv[1:]]
assert all(t == tables[0] for t in tables), "the tokenizers differ"
table = tables[0]

L, V, T = 0x1100, 0x1161, 0x11A7
def hangul(c):
    i = c - 0xAC00
    return chr(L + i // 588) + chr(V + i % 588 // 28) + (chr(T + i % 28) if i % 28 else "")
def kind(c):
    s = table[c]
    if s == chr(c): return None
    if 0xAC00 <= c < 0xD7A4 and s == hangul(c): return "h"
    if s == "": return "-"
    if s == " ": return "_"
    if s == f" {chr(c)} ": return "|"
    if len(s) == 1: return f"{ord(s) - c:+d}"
    return "=" + s.replace(" ", "_")
runs, c = [], 128
codes = sorted(table)
i = 0
while i < len(codes):
    c = codes[i]; k = kind(c)
    if k is None: i += 1; continue
    # Runs of neighbours, or of every second letter as in Latin and Cyrillic capitals.
    best = (i + 1, 1)
    for step in (1, 2):
        j = i + step
        while j < len(codes) and codes[j] == codes[j - step] + step and kind(codes[j]) == k and (step == 1 or kind(codes[j - 1]) is None): j += step
        if (j - i) // step > (best[0] - i) // best[1]: best = (j, step)
    j, step = best; last = codes[j - step]
    runs.append((c, last, step, k)); i = j - step + 1
print(len(runs), "runs", file=sys.stderr)
lines, prev = [], 128
for a, b, step, k in runs:
    lines.append(f"{a - prev:x},{(b - a) // step:x},{step}{k}" if b != a else f"{a - prev:x}{'' if k[0] in '=+-_|h' else ''}{k}")
    prev = a
text = " ".join(lines)
here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "letters.blood")
rows, row = [], ""
for w in text.split(" "):
    if len(row) + len(w) > 150: rows.append(row); row = ""
    row += w + " "
rows.append(row)
with open(here, "w") as f:
    f.write('/// Made by tools/make_letters.py: what each character beyond ASCII becomes before words are looked up.\n///\n'
            '/// Entries are `gap[,more,step]kind`, in hex: the distance from the entry before, then how many more characters follow at\n'
            '/// that step. Kinds: `-` dropped, `_` a space, `|` a word of its own, `h` a Hangul syllable, `+N`/`-N` another character\n'
            '/// N places away, `=text` that text, with `_` for a space.\nnamespace scent\n\npub const LETTERS: str = r#"' + "\n".join(rows) + '"#;\n')
print(os.path.getsize(here), "bytes", file=sys.stderr)
