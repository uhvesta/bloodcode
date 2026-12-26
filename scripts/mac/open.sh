#!/usr/bin/env bash
# What is open on a Mac: tried many times, with what a fault leaves behind.
set -uo pipefail
out=$PWD/pictures/open; mkdir -p "$out"
export CHEAPHAND_TEST_PROGRAM="$PWD/build/cheaphand" SLOWER=6 BLOOD_NO_VERDICT_CACHE=1
real=$CHEAPHAND_TEST_RUNTIME
tried() { local n=$1 name=$2; shift 2
  for i in $(seq "$n"); do
    if ! blood test "$@" > "$out/$name-$i.txt" 2>&1; then echo "NOT $name, try $i"; cut -c1-400 "$out/$name-$i.txt" | grep -m3 -A3 "fail "; return 1; fi
    grep -E "^(ok|pass|test result|[0-9]+ )" "$out/$name-$i.txt" | tail -1; rm "$out/$name-$i.txt"
  done; echo "ok  $name, $n times"; }

echo "## the lost message"
mkdir -p "$out/wire"
printf '#!/bin/sh\nWIRETAP_RUNTIME=%s WIRETAP_LOGS=%s exec %s %s "$@"\n' "$real" "$out/wire" "$(command -v python3)" "$PWD/scripts/wiretap.py" > "$out/tap"
chmod +x "$out/tap"; export CHEAPHAND_TEST_RUNTIME="$real"
for i in 1 2; do rm -f "$out"/wire/*; tried 1 late testkit/late_tests.blood || break; done
if [ ! -s "$out/late-1.txt" ]; then
  for i in 1 2 3 4 5 6 7 8; do rm -f "$out"/wire/*; tried 1 back testkit/waiting_tests.blood -k 'taking back while' || break; done
fi
export CHEAPHAND_TEST_RUNTIME=$real

echo "## the server's memory"
export CHEAPHAND_TEST_NUMBERS="$out/numbers.txt"
TURNS=320 blood test cli/speed_tests.blood -k 'no more and more' > "$out/long.txt" 2>&1 &
job=$!
n=0
while kill -0 $job 2>/dev/null; do
  sleep 6
  p=$(pgrep -nf 'cheaphand serve'); [ -n "$p" ] || continue
  n=$((n + 1))
  sudo vmmap -summary "$p" > "$out/vmmap-$n.txt" 2>&1
  sudo heap "$p" > "$out/heap-$n.txt" 2>&1
  [ "$n" = 4 ] && sudo vmmap "$p" > "$out/regions.txt" 2>&1
  echo "$n $(grep -E "Physical footprint:" "$out/vmmap-$n.txt") $(grep -E '^VM_ALLOCATE  |^MALLOC_[A-Z]*  |^Stack  ' "$out/vmmap-$n.txt" | tr -s ' ' | tr '\n' ';')"
done
cut -c1-300 "$out/long.txt" | tail -15; cat "$out/numbers.txt"

for i in 1 "$n"; do echo "# vmmap $i"; sed -n '/REGION TYPE/,$p' "$out/vmmap-$i.txt" | cut -c1-130; echo "# heap $i"; sed -n '/COUNT/,$p' "$out/heap-$i.txt" | head -40; done
grep '^VM_ALLOCATE' "$out/regions.txt" | cut -c1-110 | head -150
f=$(ls "$out"/late-*.txt "$out"/back-*.txt 2>/dev/null | tail -1)
if [ -n "$f" ]; then
  echo "# what it said"; cut -c1-300 "$f" | grep -v system | tail -120
  for w in "$out"/wire/*; do echo "# $w"; cut -c1-700 "$w" | tail -400; done
fi
