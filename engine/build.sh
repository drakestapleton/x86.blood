#!/bin/sh
# SPDX-License-Identifier: MIT
# Atlas at the direction of Drake Stapleton
# Build the model engine. usage: engine/build.sh [arm|x86] [OUTPUT]
set -eu
cd "$(dirname "$0")/.."
chip=${1:-arm}; out=${2:-out/blood}
case "$chip" in
  arm) target=a64linux; vec=vec_a64.om; opt= ;;
  x86) target=x86linux; vec=vec_x86.om; opt="--chip x64-linux" ;;
  *) echo "usage: engine/build.sh [arm|x86] [OUTPUT]" >&2; exit 2 ;;
esac
omc=$(sh ./get-omc.sh)
mkdir -p "$(dirname "$out")"
t=$(mktemp -d); trap 'rm -rf "$t"' EXIT
{
  printf 'target %s\nom2\n' "$target"
  cat engine/util.om "engine/$vec" engine/unicode.om engine/gguf.om engine/tok.om engine/model.om engine/generate.om
  # the chat page becomes one text inside the program
  printf 'text pgHtml "'; sed 's/\\/\\\\/g; s/"/\\"/g; s/$/\\n/' engine/page.html | tr -d '\n'; printf '"\n'
  cat engine/serve.om engine/main.om
} > "$t/blood.om"
"$omc" $opt < "$t/blood.om" > "$t/blood"
chmod +x "$t/blood"; mv "$t/blood" "$out"
echo "$out $(wc -c < "$out") bytes"
