"""Compares what scent makes of the texts in tests/models.json with what the original models make of them.

    python3 tools/compare.py PROGRAM MODEL [REFERENCE]
"""
import json, os, struct, subprocess, sys, tempfile

program, model = sys.argv[1:3]
data = json.load(open(sys.argv[3] if len(sys.argv) > 3 else os.path.join(os.path.dirname(__file__), "../tests/models.json")))
with tempfile.TemporaryDirectory() as t:
    json.dump([x["text"] for x in data], open(f"{t}/texts", "w"))
    subprocess.run([program, "compare", model, f"{t}/texts", f"{t}/out"], check=True)
    got = open(f"{t}/out", "rb").read()
at = 0


def take(n, kind):
    global at
    at += 4 * n
    return list(struct.unpack_from(f"<{n}{kind}", got, at - 4 * n))


wrong, worst = [], 0.0
for x in data:
    ok = take(take(1, "I")[0], "I") == x["pieces"]
    far = max(abs(a - b) for a, b in zip(take(256, "f"), x["dense"]))
    for name in ("document", "question"):
        n = take(1, "I")[0]
        ids, values = take(n, "I"), take(n, "f")
        ok = ok and ids == x[name][0]
        far = max([far] + [abs(a - b) for a, b in zip(values, x[name][1])])
    worst = max(worst, far)
    if not ok or far > 1e-5:
        wrong.append(x["text"][:60])
assert at == len(got)
print(f"{len(data) - len(wrong)} of {len(data)} texts the same, largest difference {worst:.1e}")
for t in wrong[:5]:
    print("  differs:", repr(t))
sys.exit(bool(wrong))
