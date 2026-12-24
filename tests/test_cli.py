"""Runs the command and the agent server on a small project.

    python3 tests/test_cli.py PROGRAM MODEL
"""
import json, os, pathlib, subprocess, sys, tempfile

program, model = (os.path.abspath(p) for p in sys.argv[1:3])
LOGIN = "def check_password(user, password):\n    \"\"\"Log a user in if the password is right.\"\"\"\n    return hash(password) == user.hash\n"
FILES = {"src/login.py": LOGIN, "src/cart.js": "// Adds a product to the shopping cart\nfunction addToCart(item) { cart.push(item) }\n",
         "src/store.go": "type SessionStore struct {\n\tpath string\n}\n", "secret/login.py": LOGIN, ".gitignore": "secret/\n",
         "README.md": "# Shop\n\nHow to deploy the shop to a server.\n", "wide.js": "let x = '" + "y" * 2000 + "'\n"}

with tempfile.TemporaryDirectory() as t:
    t = pathlib.Path(t)
    for name, text in FILES.items():
        (t / "shop" / name).parent.mkdir(parents=True, exist_ok=True)
        (t / "shop" / name).write_text(text)
    env = {**os.environ, "SCENT_MODEL": model, "SCENT_CACHE": str(t / "cache")}

    def run(*args, code=0, stdin=None, **more):
        p = subprocess.run([program, *args], cwd=t / "shop", env={**env, **more}, input=stdin, capture_output=True, text=True, timeout=60)
        assert p.returncode == code, (args, p.returncode, p.stdout, p.stderr)
        return p.stdout + p.stderr

    assert run("--version").startswith("scent ")
    out = run("where is the password checked", "-n", "1")
    assert out == "src/login.py:1-3\n" + LOGIN, out
    assert "secret/" not in run("password", "-n", "50"), "a file that .gitignore names was found"
    assert run("SessionStore", "-n", "1", "-l", "0") == "src/store.go:1-3\n"
    assert run("add product to basket", "-n", "1", "-l", "0", str(t / "shop" / "src")).startswith("cart.js:")
    assert "README.md" in run("deploy", "--docs")
    assert len(json.loads(run("password", "--json", "-n", "2"))) == 2
    assert "src/login.py" not in run("related", "src/login.py:2", "-n", "9", "-l", "0")
    assert max(map(len, run("let x", "-n", "9").splitlines())) < 500, "a long line was not shortened"
    assert os.listdir(t / "cache")
    assert run("SessionStore", "-n", "1", "-l", "0", SCENT_CACHE="/dev/null/no") == "src/store.go:1-3\n"
    assert "found nothing" in run("x", "--config", code=1)
    assert "no folder" in run("x", "nowhere", code=1)
    assert "model file" in run("x", code=1, SCENT_MODEL="/dev/null")

    # A new file, a changed one and one that is gone.
    (t / "shop/src/mail.py").write_text("def send_mail(to):\n    smtp.send(to)\n")
    (t / "shop/src/login.py").unlink()
    assert run("send an email", "-n", "1", "-l", "0") == "src/mail.py:1-2\n"
    assert "login.py" not in run("password", "-n", "50")

    def message(n, method, **params):
        return json.dumps({"jsonrpc": "2.0", "id": n, "method": method, "params": params})

    lines = [message(1, "initialize", protocolVersion="2025-06-18"), '{"jsonrpc":"2.0","method":"notifications/initialized"}', message("two", "tools/list"),
             message(3, "tools/call", name="search", arguments={"query": "send an email", "count": 1, "lines": "1"}),
             message(4, "tools/call", name="search", arguments={}), message(5, "what"), "junk"]
    got = [json.loads(x) for x in run("mcp", stdin="\n".join(lines) + "\n").splitlines()]
    assert [x["id"] for x in got] == [1, "two", 3, 4, 5, None]
    assert got[0]["result"]["protocolVersion"] == "2025-06-18"
    assert [x["name"] for x in got[1]["result"]["tools"]] == ["search", "related"]
    assert got[2]["result"]["content"][0]["text"] == "src/mail.py:1-2\ndef send_mail(to):\n" and not got[2]["result"]["isError"]
    assert got[3]["result"]["isError"] and got[4]["error"]["code"] == -32601 and got[5]["error"]["code"] == -32700
print("the command and the agent server work")
