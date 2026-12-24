"""Edits a project at random and checks that an updated index answers exactly as a new one.

    python3 tests/test_update.py PROGRAM MODEL FOLDER_WITH_CODE [ROUNDS] [SEED]
"""
import os, pathlib, random, shutil, subprocess, sys, tempfile

program, model, source = (os.path.abspath(p) for p in sys.argv[1:4])
rounds, rnd = int(sys.argv[4]) if len(sys.argv) > 4 else 25, random.Random(int(sys.argv[5]) if len(sys.argv) > 5 else 1)
QUESTIONS = ["error handling", "read the configuration", "Client", "parse_args", "where is a request sent", "cache", "StateManager init", "é [SEP] x"]


def ask(root, questions):
    p = subprocess.run([program, "bench", model, root, questions], capture_output=True)
    assert p.returncode == 0, p.stderr.decode()
    return p.stdout


with tempfile.TemporaryDirectory() as t:
    t = pathlib.Path(t)
    root = t / "project"
    pool = [p for p in sorted(pathlib.Path(source).rglob("*")) if p.is_file() and not p.is_symlink() and p.stat().st_size < 60000]
    texts = [p.read_bytes() for p in rnd.sample(pool, min(120, len(pool)))]
    names = ["a.py", "b.go", "lib/c.rs", "lib/d.js", "lib/deep/e.c", "tests/test_f.py", "Client.java", "z.ts", "lib.py", "lib-x.py"]
    root.mkdir()
    (root / "a.py").write_text("def main():\n    pass\n")
    (t / "q").write_text("\n".join(QUESTIONS) + "\n")
    for n in range(rounds):
        for _ in range(rnd.randint(1, 4)):
            p = root / rnd.choice(names)
            p.parent.mkdir(parents=True, exist_ok=True)
            what = rnd.random()
            if what < 0.6 or not p.exists():
                p.write_bytes(rnd.choice(texts))
            elif what < 0.8:
                p.unlink()
            else:
                p.write_bytes(p.read_bytes()[: rnd.randint(0, 3000)] + rnd.choice([b"", b"\n\n", b"\xff\xfe", b"\0", b"x" * 9000]))
        (root / ".gitignore").write_text(rnd.choice(["", "lib/\n", "*.go\n!b.go\n"]))
        updated = ask(root, t / "q")
        shutil.copy(t / "q", t / "fresh")
        (t / "fresh.index").unlink(missing_ok=True)
        assert ask(root, t / "fresh") == updated, f"round {n}: the updated index differs from a new one"
print(rounds, "rounds: an updated index always answers as a new one")
