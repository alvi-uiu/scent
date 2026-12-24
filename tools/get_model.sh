#!/bin/sh
# Downloads the two models at fixed versions, checks them, and makes scent's model file from them.
#   tools/get_model.sh PROGRAM OUTPUT
set -eu
program="$1"
output="$2"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
sum() { if command -v sha256sum >/dev/null 2>&1; then sha256sum "$1"; else shasum -a 256 "$1"; fi; }
get() {
    mkdir -p "$tmp/$1"
    curl -fsSL --retry 5 --retry-all-errors --connect-timeout 20 --max-time 300 -o "$tmp/$1/$3" "https://huggingface.co/minishlab/$1/resolve/$2/$3"
    got="$(sum "$tmp/$1/$3")"
    [ "${got%% *}" = "$4" ] || { echo "$1/$3 has the wrong checksum" >&2; exit 1; }
}
dense=fab6ed20c9564d7c2b285cabcb977b21544bcd2c
sparse=5340bba846fb05cd1f1b8f027f2659f5fdbf2f06
get blink-code-16M-int8 $dense model.safetensors afaf3ca9c7b23fe7f15f2b815b3c506f2aa2440c0d0482a2d5c2e453c09aa625
get blink-code-16M-int8 $dense tokenizer.json e045b2a8f3fefb32d2a3e3a0b50ef7c9bfa019387513d80cbb17bc4368d964d1
get shimmer $sparse model.safetensors 19c678d93f5680294327eb08cd33d25c96c8393344e7097d7833cb039a187f5d
get shimmer $sparse tokenizer.json dbe21f216e39951df09e272ebf6627eaea54c9ccc1a3a0ea5c48ba6b6f6c0a35
mkdir -p "$(dirname "$output")"
"$program" pack "$tmp/blink-code-16M-int8" "$tmp/shimmer" "$output"
got="$(sum "$output")"
[ "${got%% *}" = 6022defd1a9162144027d3425f0c8324b5ca9f11819c86db98f53cb12ea54b61 ] || { echo "The model file came out different: ${got%% *}" >&2; exit 1; }
echo "Made $output"
