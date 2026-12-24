# scent

**Code search for coding agents, in one small program.** A question about what the code does returns the place where it does it.

https://github.com/user-attachments/assets/04250913-1f9e-4ca1-aa16-56b63355a466

```console
$ scent "how is the session cookie signed" -n 1 -l 3
src/flask/sessions.py:284-296
class SecureCookieSessionInterface(SessionInterface):
    """The default session interface that stores sessions in signed cookies
    through the :mod:`itsdangerous` module.
```

![Three searches of Flask: how the session cookie is signed, how an exception becomes an error page, and a file written a second earlier](demo.gif)

## Features

- **Fast.** The first search of Flask takes 12 ms, including the index. The next takes 2.5 ms.
- **Always up to date.** Each search checks for changed files and reads only those again.
- **Private.** No API key, server or GPU. The program has no permission to use the network or to start other programs, which is enforced by [Blood](https://github.com/anomalyco/blood), the language it is written in.
- **Any programming language.** No grammars are required.

## Install

```sh
curl -fsSL https://raw.githubusercontent.com/alvi-uiu/scent/main/install.sh | sh
```

Linux (x86-64, ARM) and macOS (Apple silicon). The program is stored in `~/.local/bin`, its model in `~/.local/share/scent`, and the index in `~/.cache/scent` (`~/Library/Caches/scent` on macOS). To uninstall, delete all three.

## Agent setup

```sh
claude mcp add --scope user scent -- scent mcp      # Claude Code
codex mcp add scent -- scent mcp                    # Codex
```

For OpenCode, in `opencode.json`:

```json
{ "mcp": { "scent": { "type": "local", "command": ["scent", "mcp"] } } }
```

The agent receives two tools: `search`, and `related`, which finds code similar to a given place.

## Command line

```sh
scent "where are errors handled"            # the current folder
scent SessionStore ../shop                  # a name, in another folder
scent related src/login.py:42               # code similar to the code there
scent "how to deploy" --docs                # documents; also --config, --all
```

| Option | Effect |
| --- | --- |
| `-n 10` | Number of results |
| `-l all` | Show results in full |
| `--json` | Output for scripts |

Files listed in `.gitignore` and `.ignore` are skipped.

## Comparison with semble

[semble](https://github.com/MinishLab/semble) is a code search tool for agents that uses the same two models. Times are for the whole command on a Ryzen 5 5500U, with semble 0.9.2 and its models already downloaded. The first search builds the index.

| | semble, first | scent, first | semble, next | scent, next |
| --- | --: | --: | --: | --: |
| Flask | 1,398 ms | **12 ms** | 1,325 ms | **2.5 ms** |
| Rails (the part in the benchmark) | 1,469 ms | **17 ms** | 1,346 ms | **5.1 ms** |
| Laravel | 3,444 ms | **116 ms** | 1,500 ms | **12.5 ms** |

Most of semble's time is spent starting Python and loading the models. Its agent server does this once, so the difference inside an agent is much smaller.

Results on semble's benchmark of 1,251 questions about 63 projects in 19 languages:

| | semble | scent |
| --- | --: | --: |
| NDCG@10 (higher is better) | 0.856 | 0.859 |
| Code returned per question, ten results | 7,919 characters | **6,123 characters** |
| Installed size | 312 MB | **21 MB** |

The NDCG difference is not significant (+0.003, 95% interval −0.003 to +0.009).

semble also supports searching a git address, searching several projects at once, Windows, and automatic setup for many agents. scent does not.

## How it works

1. **Split.** Files are divided into pieces of up to 750 bytes at natural boundaries, such as blank lines and low indentation. A comment stays with its function.
2. **Index.** One model represents each piece as a vector of 256 numbers. The other assigns weights to its words and to related words. Both are lookup tables, so no neural network runs.
3. **Rank.** The rankings of both models are combined and adjusted for code: definitions rank above uses, files with matching names rank higher, and tests and examples rank lower.

The index contains only positions and numbers, no code. A project of 12,000 pieces needs 10 MB.

## Build from source

Requires [Blood](https://github.com/anomalyco/blood) 0.0.21, and on Linux Clang and LLD 18.

```sh
blood pkg fetch
blood build scent.main --release -o build/scent
tools/get_model.sh build/scent build/model                  # downloads and packs both models
export SCENT_MODEL=$PWD/build/model
```

Tests:

```sh
blood test                                                  # ranking rules, splitting, command line
python3 tools/compare.py build/scent build/model            # both models against the originals
python3 tests/test_cli.py build/scent build/model           # the command and the agent server
python3 tests/test_update.py build/scent build/model .      # an updated index equals a new one
```

## Credits

The two models and the ranking rules are by the authors of [semble](https://github.com/MinishLab/semble), under the MIT license. See [NOTICE.md](NOTICE.md).

## License

MIT
