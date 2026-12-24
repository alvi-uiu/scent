"""Writes tests/models.json: what the original models make of some texts. tools/compare.py checks scent against it.

    python tools/make_reference.py [OUTPUT] [NUMBER_OF_RANDOM_TEXTS]      needs semble installed
"""
import json, pathlib, random, sys
from model2vec import StaticModel
from semble.index.sparse_index import load_sparse_model
from semble.utils import DEFAULT_MODEL_NAME

out, count = sys.argv[1] if len(sys.argv) > 1 else "tests/models.json", int(sys.argv[2]) if len(sys.argv) > 2 else 60
rnd = random.Random(7)
texts = ["where is login handled", "", " ", "[UNK] [PAD] [CLS]foo[SEP]", "[unk][MASK]", "a" * 101 + " y", "é" * 100 + " x", "Ünïcödé ÀÉ ß ŒuvrE",
         "한국어 텍스트", "中文代码 日本語", "x\u200by\u00adz", "a\u0000b\ufffdc", "ﬁ ½ ² Ⅷ", "🙂 ok 👩‍💻", "getHTTPResponse2 my_func ##ing", "İstanbul ǅ", "tab\tnew\r\nline\u2028x\u3000y"]
for p in sorted(pathlib.Path(__file__).parent.parent.glob("*.blood")):
    if p.is_file() and p.name != "letters.blood":
        t = p.read_text()
        texts += [t[i:i + 750] for i in range(0, min(len(t), 3000), 750)]
chars = [chr(c) for c in range(0x110000) if not 0xD800 <= c < 0xE000]
small = [chr(c) for c in range(0x20, 0x3000)] + list("abcdefghij klmnop [](){}_-#ABC\n\t") * 300
texts += ["".join(rnd.choice(chars if i % 2 else small) for _ in range(rnd.randint(1, 200))) for i in range(count)]

dense, sparse = StaticModel.from_pretrained(DEFAULT_MODEL_NAME, force_download=False), load_sparse_model()
ids, rows = dense.tokenize(texts), dense.encode(texts, max_length=None)


def weights(m):
    m.sort_indices()
    return [[m.indices[a:b].tolist(), [float(f"{x:.7g}") for x in m.data[a:b]]] for a, b in zip(m.indptr, m.indptr[1:])]


document, question = weights(sparse.encode_document(texts, max_length=None)), weights(sparse.encode_query(texts, max_length=None))
# The pieces decide the direction, so its first 16 numbers are enough.
data = [dict(text=t, pieces=[int(x) for x in i], dense=[float(f"{x:.7g}") for x in r[:16]], document=d, question=q)
        for t, i, r, d, q in zip(texts, ids, rows, document, question)]
json.dump(data, open(out, "w"), separators=(",", ":"))
print(len(data), "texts")
