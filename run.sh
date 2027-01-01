#!/bin/sh
# Atlas at the direction of Drake Stapleton
# Build every check with the Omega compiler and run it.
#   OMC=/path/to/omc sh run.sh
set -u
ROOT=$(CDPATH= cd -- "$(dirname "$0")" && pwd)
cd "$ROOT" || exit 2
OMC=${OMC:?set OMC to an omc binary}
H=x86linux; [ "$(uname -m)" = aarch64 ] && H=a64linux
T=$(mktemp -d) || exit 2
trap 'rm -rf "$T"' EXIT INT TERM
pass=0; fail=0
for c in $(find "${1:-checks}" -name '*.blood' | sort); do
  n=$(echo "$c" | sed 's,^checks/,,; s,\.blood$,,; s,/,_,g')
  deps=$(sed -n 's,^// deps:,,p' "$c")
  if ! "$OMC" --mode blood --target $H --out "$T/$n" $deps "$c" 2>"$T/$n.err"; then
    echo "FAIL $n (build): $(head -c 300 "$T/$n.err")"; fail=$((fail+1)); continue
  fi
  chmod +x "$T/$n"
  if ! "$T/$n" >"$T/$n.out" 2>"$T/$n.run"; then
    echo "FAIL $n (run rc): $(tail -c 300 "$T/$n.out") $(head -c 200 "$T/$n.run")"; fail=$((fail+1)); continue
  fi
  if [ -f "verify/$n.py" ] && ! python3 -I "verify/$n.py" "$T/$n.out" >"$T/$n.ver" 2>&1; then
    echo "FAIL $n (outside check): $(tail -c 300 "$T/$n.ver")"; fail=$((fail+1)); continue
  fi
  pass=$((pass+1))
  [ -f "verify/$n.py" ] && echo "PASS $n (plus outside check)" || echo "PASS $n"
done
echo "modules passed: $pass  failed: $fail"
[ "$fail" -eq 0 ]
