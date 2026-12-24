# scent

**Code search for coding agents, in one small program.** Ask what the code does, get the place where it does it.



https://github.com/user-attachments/assets/04250913-1f9e-4ca1-aa16-56b63355a466



```console
$ scent "how is the session cookie signed" -n 1 -l 3
src/flask/sessions.py:284-296
class SecureCookieSessionInterface(SessionInterface):
    """The default session interface that stores sessions in signed cookies
    through the :mod:`itsdangerous` module.
```

An agent that looks for code with `grep` reads whole files to find a few lines. With scent it gets the lines.

- **Fast.** The first search of Flask takes 12 ms, with the index made on the way. The next takes 2.5 ms.
- **Always up to date.** Each search looks for changed files first and reads only those again.
- **Private.** No API key, no server, no GPU. The program has no right to use the network or to start other programs, and [Blood](https://github.com/anomalyco/blood), the language it is written in, holds it to that.
- **Any language.** It needs no grammars.

In a real terminal:

![Three searches of Flask: how the session cookie is signed, how an exception becomes an error page, and a file written a second earlier](demo.gif)

## Install

```sh
curl -fsSL https://raw.githubusercontent.com/alvi-uiu/scent/main/install.sh | sh
```

For Linux (x86-64 and ARM) and Macs with Apple silicon. It puts the program in `~/.local/bin` and its model in `~/.local/share/scent`. To remove scent, delete both, and `~/.cache/scent` (on a Mac `~/Library/Caches/scent`).

## Give it to your agent

```sh
claude mcp add --scope user scent -- scent mcp      # Claude Code
codex mcp add scent -- scent mcp                    # Codex
```

For OpenCode, in `opencode.json`:

```json
{ "mcp": { "scent": { "type": "local", "command": ["scent", "mcp"] } } }
```

The agent gets two tools: `search`, and `related` for code like the code at a place.

## Use it yourself

```sh
scent "where are errors handled"            # this folder
scent SessionStore ../shop                  # a name, in another folder
scent related src/login.py:42               # code like the code there
scent "how to deploy" --docs                # documents; or --config, --all
```

`-n 10` shows more places, `-l all` shows them whole, `--json` is for scripts. scent leaves out what `.gitignore` and `.ignore` name.

## Compared with semble

[semble](https://github.com/MinishLab/semble) is a popular code search tool for agents, and both use the same two models. I ran both on the same laptop (Ryzen 5 5500U), with semble 0.9.2 and its models already downloaded. "First" makes the index, "again" uses it. Each is the time of the whole command.

| | semble, first | scent, first | semble, again | scent, again |
| --- | --: | --: | --: | --: |
| Flask | 1,398 ms | **12 ms** | 1,325 ms | **2.5 ms** |
| Rails (the part in the benchmark) | 1,469 ms | **17 ms** | 1,346 ms | **5.1 ms** |
| Laravel | 3,444 ms | **116 ms** | 1,500 ms | **12.5 ms** |

Most of semble's time is Python starting and loading the models. Its agent server does that once, so inside an agent the difference is much smaller than here.

**Quality is the same.** On semble's own benchmark, 1,251 questions about 63 projects in 19 languages:

| | semble | scent |
| --- | --: | --: |
| NDCG@10 (higher is better) | 0.856 | 0.859 |
| Code given for each question, ten results | 7,919 characters | **6,123 characters** |
| Installed | 312 MB | **21 MB** |

The difference in NDCG is +0.003, with a 95% interval from −0.003 to +0.009, so neither is better. The questions were written by the authors of semble with an AI model.

What semble has and scent doesn't: searching a git address, searching several projects at once, Windows, and an installer for many agents.

## How it works

1. **Cut.** Files are cut into pieces of up to 750 bytes, where a reader would cut them: at little indentation, after a blank line, never between a comment and its function. semble uses a grammar for each language here. On its benchmark that made no difference.
2. **Read.** One model gives each piece a direction, the average of a row of 256 numbers for each word. The other gives it weights for its words and for related words. Both are tables, so nothing has to be computed by layers.
3. **Search.** Both models rank the pieces and the ranks are added up. Then rules for code apply: a definition beats a use, a file with a fitting name beats others, and tests and examples come later.

The index lies in your cache folder and holds no code, only places and numbers. A project of 12,000 pieces needs 10 MB.

## Build and test it

With [Blood](https://github.com/anomalyco/blood) 0.0.21:

```sh
blood pkg fetch
blood build scent.main --release -o build/scent
tools/get_model.sh build/scent build/model                  # downloads both models and packs them
export SCENT_MODEL=$PWD/build/model

blood test                                                  # the rules, the cutter, the command line
python3 tools/compare.py build/scent build/model            # both models against the originals
python3 tests/test_cli.py build/scent build/model           # the command and the agent server
python3 tests/test_update.py build/scent build/model .      # an updated index equals a new one
```

I also compared 4,542 texts, with every Unicode character among them. All words were the same, and no number differed by more than 0.000001.

## Credits and licence

The two models and the rules for ordering results are by the authors of [semble](https://github.com/MinishLab/semble), under the MIT licence. [NOTICE.md](NOTICE.md) has the details.

scent is under the MIT licence too.
