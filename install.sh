#!/bin/sh
# Installs scent into ~/.local/bin (or $SCENT_DIR) and its model into ~/.local/share/scent. It changes nothing else.
#   curl -fsSL https://raw.githubusercontent.com/alvi-uiu/scent/main/install.sh | sh
set -eu

# Downloads $1 to $2. GitHub sometimes says no for a moment, so it tries four times.
get() {
    for pause in 1 3 6; do
        curl -fsSL -o "$2" "$1" 2>/dev/null && return 0
        sleep "$pause"
    done
    curl -fsSL -o "$2" "$1" || { echo "Could not download $1" >&2; return 1; }
}

sum() { if command -v sha256sum >/dev/null 2>&1; then sha256sum "$1"; else shasum -a 256 "$1"; fi | cut -d' ' -f1; }

main() {
    from="${SCENT_FROM:-https://github.com/alvi-uiu/scent/releases/latest/download}"
    dir="${SCENT_DIR:-$HOME/.local/bin}"
    data="${XDG_DATA_HOME:-$HOME/.local/share}/scent"
    case "$(uname -s) $(uname -m)" in
        "Linux x86_64") name=scent-linux-x86_64 ;;
        "Linux aarch64" | "Linux arm64") name=scent-linux-arm64 ;;
        "Darwin arm64") name=scent-macos-arm64 ;;
        *) echo "There is no ready-made scent for $(uname -s) $(uname -m). The README says how to build it." >&2; exit 1 ;;
    esac

    mkdir -p "$dir" "$data"
    tmp="$(mktemp -d)"
    trap 'rm -rf "$tmp" "$data/model.new"' EXIT
    get "$from/SHA256SUMS" "$tmp/sums" || exit 1
    want() { awk -v n="$1" '$2 == n { print $1 }' "$tmp/sums"; }
    fetch() {
        get "$from/$1" "$tmp/$1" || exit 1
        if [ -z "$(want "$1")" ] || [ "$(want "$1")" != "$(sum "$tmp/$1")" ]; then echo "The download of $1 is damaged: its checksum is wrong. Nothing was installed." >&2; exit 1; fi
    }
    fetch "$name"
    chmod 755 "$tmp/$name"
    # A program that cannot start here must not replace one that can.
    "$tmp/$name" --version >/dev/null 2>&1 || { echo "scent does not start on this computer. Linux needs glibc 2.34 or newer and a processor from 2013 or later." >&2; exit 1; }
    # The model is 20 MB and seldom changes.
    if [ ! -f "$data/model" ] || [ "$(sum "$data/model")" != "$(want scent-model)" ]; then
        fetch scent-model
        cp "$tmp/scent-model" "$data/model.new"
        mv -f "$data/model.new" "$data/model"
    fi
    cp "$tmp/$name" "$dir/.scent.new"
    mv -f "$dir/.scent.new" "$dir/scent"
    echo "Installed $dir/scent and $data/model"
    echo
    echo "To give it to your coding agent, run one of these:"
    echo
    echo "  claude mcp add --scope user scent -- \"$dir/scent\" mcp"
    echo "  codex mcp add scent -- \"$dir/scent\" mcp"
    echo
    echo "Or try it yourself in a project: scent \"where are errors handled\""
    case ":$PATH:" in *":$dir:"*) ;; *) echo; echo "Your shell doesn't look in $dir yet. Add it to your PATH, or type $dir/scent." ;; esac
}

main
