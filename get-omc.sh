#!/bin/sh
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Drake Stapleton <drake@aienos.com>
# Atlas at the direction of Drake Stapleton
# Prints the path of the Omega compiler. Uses $OMC if it is set, otherwise downloads the
# pinned Omega 2.1.7 compiler once into tools/ and checks its SHA-256.
set -eu
[ -z "${OMC:-}" ] || { echo "$OMC"; exit 0; }
ROOT=$(CDPATH= cd -- "$(dirname "$0")" && pwd)
PIN=46ba4cbbbb327b9c0b52710c3a5abb672e2cecad
case "$(uname -s)-$(uname -m)" in
  Linux-aarch64) NAME=omc; WANT=d459d32ddf26cc98a3f7402f525a0a16d65ce8184adda2c4f519be47a423a374 ;;
  Linux-x86_64)  NAME=omc-x86_64; WANT=8364b5de1610772698da89736368ca61ee89505e72c5a37eefc8d0b913ee2390 ;;
  Darwin-arm64)  NAME=omc-macos; WANT=db8345c404fecf079e609bc11fba712b615d5fc61e3b7ff78d5123375a575b5b ;;
  *) echo "no Omega compiler for $(uname -s) $(uname -m)" >&2; exit 2 ;;
esac
sum() { if command -v sha256sum >/dev/null 2>&1; then sha256sum "$1"; else shasum -a 256 "$1"; fi | cut -d' ' -f1; }
OUT=$ROOT/tools/$NAME
if [ ! -x "$OUT" ] || [ "$(sum "$OUT")" != "$WANT" ]; then
  mkdir -p "$ROOT/tools"
  curl -fsSL -o "$OUT.part" "https://raw.githubusercontent.com/drakestapleton/omega-mv/$PIN/seed/out/$NAME"
  [ "$(sum "$OUT.part")" = "$WANT" ] || { rm -f "$OUT.part"; echo "compiler download does not match its SHA-256" >&2; exit 1; }
  chmod +x "$OUT.part"; mv "$OUT.part" "$OUT"
fi
echo "$OUT"
