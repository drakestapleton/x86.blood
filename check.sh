#!/bin/sh
# SPDX-License-Identifier: MIT
# Atlas at the direction of Drake Stapleton
# Build everything and check it. Needs python3 with NumPy, and downloads the two model files the first time (416 MB).
# On another kind of chip the program runs under qemu-user emulation, with a shorter set of checks.
set -eu
cd "$(dirname "$0")"
NAME=X86 CHIP=x86 MACHINE=x86_64 EMU=qemu-x86_64
t=$(mktemp -d); trap 'wait; rm -rf "$t"' EXIT
OMC=$(sh ./get-omc.sh); export OMC
q8=$(sh ./get-model.sh q8); f16=$(sh ./get-model.sh f16)
OPENBLAS_NUM_THREADS=${OPENBLAS_NUM_THREADS:-4}; export OPENBLAS_NUM_THREADS

run=
if [ "$(uname -s)-$(uname -m)" != "Linux-$MACHINE" ]; then
  run=$(command -v "$EMU" || true)
  [ -n "$run" ] || { echo "NOT_RUN: this computer is not Linux $MACHINE, and $EMU is not installed"; exit 75; }
  printf '#!/bin/sh\nexec %s -cpu max "$@"\n' "$run" > "$t/run"; chmod +x "$t/run"; run=$t/run
fi

sh ./build.sh > "$t/build"; sh engine/build.sh "$CHIP" "$t/again" > /dev/null
cat "$t/build"
start() { n=$1; shift; { "$@" > "$t/$n.log" 2>&1 && echo 0 || echo $?; } > "$t/$n.rc" & }
start twice sh -c 'cmp out/blood "$1" && echo "two builds are the same, byte for byte"' sh "$t/again"
start tokens python3 check/model.py tokens out/blood "$q8" "$f16" $run
start answers python3 check/model.py answers out/blood "$q8" "$f16" $run
start scores python3 check/model.py scores out/blood "$q8" "$f16" $run
start unicode sh -c 'python3 -I engine/unicode_table.py > "$1/u" && { cmp -s "$1/u" engine/unicode.om && echo "the letter table matches Unicode" || { [ "$(sed -n 3p "$1/u")" != "$(sed -n 3p engine/unicode.om)" ] && echo "this Python has another Unicode version; not compared"; }; }' sh "$t"
start damage python3 check/model.py damage out/blood "$q8" "$f16" $run
names="twice unicode tokens answers scores damage"
if [ -z "$run" ]; then
  start server python3 -I check/server.py out/blood "$q8"
  start blood sh ./run.sh
  names="$names server blood"
fi
wait
bad=0
for n in $names; do
  rc=$(cat "$t/$n.rc")
  if [ "$rc" = 0 ]; then echo "$(tail -1 "$t/$n.log" | sed "s,^PASS ,,; s,^,PASS $n: ,")"; else echo "FAIL $n"; cat "$t/$n.log"; bad=1; fi
done
[ -z "$run" ] || echo "NOT_RUN server blood: these need a real $MACHINE chip"
[ $bad = 0 ] && echo "${NAME}_BLOOD_CHECK PASS" || { echo "${NAME}_BLOOD_CHECK FAIL"; exit 1; }
