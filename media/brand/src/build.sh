#!/bin/sh
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Drake Stapleton <drake@aienos.com>
# Atlas at the direction of Drake Stapleton
# Draw the x86.blood brand art in Omega, then pack it with ffmpeg.
# Usage (from the repo root): sh media/brand/src/build.sh
# Needs: the Omega 2.1.7 compiler from omega-mv cloned beside this repo (or set OMC),
# ffmpeg, and the Lato and DejaVu fonts.
set -eu
S=media/brand/src
O=media/brand
W=$(mktemp -d)
trap 'rm -rf "$W"' EXIT
case "$(uname -m)" in
  aarch64) T=a64linux; OMC=${OMC:-../omega-mv/seed/out/omc} ;;
  *) T=x86linux; OMC=${OMC:-../omega-mv/seed/out/omc-x86_64} ;;
esac
build() {
  cat render/01_state.om render/02_math_gfx.om render/03_ttf.om $S/mascot.om $S/lib.om "$S/$1.om" > "$W/$1.om"
  "$OMC" --target $T < "$W/$1.om" > "$W/$1"
  chmod +x "$W/$1"
}
raw() { echo "-f rawvideo -pix_fmt rgb24 -s $1 -framerate 11 -i -"; }
clean="-map_metadata -1 -flags:v +bitexact -fflags +bitexact"

build banner
"$W/banner" > "$W/banner.rgb"
ffmpeg -y -loglevel error $(raw 1920x680) -c:v libwebp_anim -lossless 0 -quality 92 -compression_level 6 -loop 0 $clean $O/banner.webp < "$W/banner.rgb"

build heads
"$W/heads" > "$W/heads.rgb"
ffmpeg -y -loglevel error $(raw 1920x150) -start_number 0 $clean "$W/head%d.png" < "$W/heads.rgb"
i=0
for n in serve scoreboard models how more license; do
  cp "$W/head$i.png" "$O/header-$n.png"
  i=$((i + 1))
done

build social
"$W/social" > "$W/social.rgb"
ffmpeg -y -loglevel error $(raw 1920x960) -frames:v 1 -vf scale=1280:640:flags=lanczos $clean $O/social-preview.png < "$W/social.rgb"

build badges
"$W/badges" > "$W/badges.rgb" 2> "$W/widths"
i=0
for n in license compiler gpu api coldstart decode; do
  w=$(sed -n "$((i + 1))p" "$W/widths")
  ffmpeg -y -loglevel error $(raw 1920x288) -frames:v 1 -vf "crop=$w:44:0:$((i * 48))" $clean $O/badge-$n.png < "$W/badges.rgb"
  i=$((i + 1))
done

