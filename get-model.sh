#!/bin/sh
# SPDX-License-Identifier: MIT
# Atlas at the direction of Drake Stapleton
# Prints the path of a SmolLM2-135M-Instruct model file, downloading it once into models/ and checking its SHA-256.
# usage: get-model.sh [q8|f16]     q8: 8-bit, 145 MB, the fast one.  f16: 16-bit, 271 MB, the exact one.
# The model is by Hugging Face, Apache License 2.0. The GGUF files are published by bartowski on huggingface.co.
set -eu
ROOT=$(CDPATH= cd -- "$(dirname "$0")" && pwd)
REV=09816acd5d99df7be770d85ea30822623dab342c
case "${1:-q8}" in
  q8)  N=SmolLM2-135M-Instruct-Q8_0.gguf; WANT=5a1395716f7913741cc51d98581b9b1228d80987a9f7d3664106742eb06bba83 ;;
  f16) N=SmolLM2-135M-Instruct-f16.gguf; WANT=f535f83ec568d040f88ddc04a199fa6da90923bbb41d4dcaed02caa924d6ef57 ;;
  *) echo "usage: get-model.sh [q8|f16]" >&2; exit 2 ;;
esac
D=${MODELS:-$ROOT/models}; F=$D/$N
sum() { if command -v sha256sum >/dev/null 2>&1; then sha256sum "$1"; else shasum -a 256 "$1"; fi | cut -d' ' -f1; }
if [ ! -f "$F" ]; then
  mkdir -p "$D"
  curl -fL --progress-bar -o "$F.part" "https://huggingface.co/bartowski/SmolLM2-135M-Instruct-GGUF/resolve/$REV/$N" >&2
  [ "$(sum "$F.part")" = "$WANT" ] || { rm -f "$F.part"; echo "model download does not match its SHA-256" >&2; exit 1; }
  mv "$F.part" "$F"
fi
echo "$F"
