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

echo "## the window ends when it is told to"
tried 15 ends cli/window_tests.blood -k 'picked as the window opens'

echo "## the lost message"
mkdir -p "$out/wire"
export WIRETAP_RUNTIME=$real WIRETAP_LOGS="$out/wire" CHEAPHAND_TEST_RUNTIME="$PWD/scripts/wiretap.py"
for i in 1 2 3; do rm -f "$out"/wire/*; tried 1 late testkit/late_tests.blood || break; done
if [ ! -s "$out/late-1.txt" ]; then
  for i in 1 2 3 4; do rm -f "$out"/wire/*; tried 1 back testkit/waiting_tests.blood -k 'taking back while' || break; done
fi
export CHEAPHAND_TEST_RUNTIME=$real

echo "## the server's memory"
export CHEAPHAND_TEST_NUMBERS="$out/numbers.txt"
blood test cli/speed_tests.blood -k 'no more and more' > "$out/long.txt" 2>&1 &
job=$!
n=0
while kill -0 $job 2>/dev/null; do
  sleep 6
  p=$(pgrep -f 'cheaphand serve' | head -1); [ -n "$p" ] || continue
  n=$((n + 1))
  sudo vmmap -summary "$p" > "$out/vmmap-$n.txt" 2>&1
  sudo heap "$p" > "$out/heap-$n.txt" 2>&1
  grep -E "Physical footprint:|^MALLOC_[A-Z]+ |^Stack |DefaultMallocZone" "$out/vmmap-$n.txt" | cut -c1-120
done
cut -c1-300 "$out/long.txt" | tail -15; cat "$out/numbers.txt"
