#!/usr/bin/env bash
# Goes through the window of an app on a Mac as somebody would who sits before it, against a project
# and a scripted model of its own, and takes pictures on the way. Ends with 1 where something isn't as
# it has to be. Whoever runs it needs the right to control the computer and to record the screen, as
# the runners of GitHub have.
#
#   blood build testkit.demo.main -o build/demo
#   swiftc -O scripts/mac/hand.swift -o build/hand
#   export CHEAPHAND_TEST_RUNTIME=...the Copilot runtime
#   scripts/mac/try.sh dist/CheapHand.app pictures
set -uo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd)
app=$(cd "$1" && pwd)
mkdir -p "$2"
pictures=$(cd "$2" && pwd)
bad=0
work=$(mktemp -d)

say() { printf '%s\n' "$*"; }
# What has to be so: a name, and a command.
holds() {
  local name=$1; shift
  if "$@"; then say "ok    $name"; else say "NOT   $name"; bad=1; see "failed-$(tr -c 'a-z0-9\n' - <<< "$name")"; fi
}
hand() { "$root/build/hand" "$pid" "$@"; }
see() { hand shot "$pictures/$1.png" || true; }
reads() { hand said > "$work/said" 2> "$work/why" || cat "$work/why"; grep -qF -- "$1" "$work/said"; }
until_reads() { for _ in $(seq "${2:-40}"); do reads "$1" && return 0; sleep 0.5; done; return 1; }
gone() { ! reads "$1"; }

mkfifo "$work/in"
"$root/build/demo" < "$work/in" > "$work/world" &
exec 9> "$work/in"
for _ in $(seq 100); do [ -s "$work/world" ] && break; sleep 0.2; done
grep -q '^cd ' "$work/world" || { say "The demo doesn't run. Is \$CHEAPHAND_TEST_RUNTIME set?"; exit 1; }

start() {
  # TERM says that the environment is whole, and no shell is asked for it.
  (. "$work/world"; export TERM=xterm-256color; exec "$app/Contents/MacOS/cheaphand-desktop" "$@") > "$work/log" 2>&1 &
  pid=$!
  for _ in $(seq 60); do hand window > "$work/where" 2>/dev/null && break; sleep 0.5; done
  say "The window of $pid: $(cat "$work/where")"
  sleep 2
}
ended() { for _ in $(seq 30); do kill -0 "$pid" 2>/dev/null || return 0; sleep 0.3; done; return 1; }

start
see 1-start
screencapture -x "$pictures/screen.png"
hand click 700 700
hand type "The coupon counts twice."
sleep 1
see 2-typed
hand key enter
sleep 8
see 3-asks
hand said | head -200
osascript -e 'tell application "System Events" to tell (first process whose unix id is '"$pid"') to get name of every menu bar item of menu bar 1'
hand key cmd+q
holds "Cmd-Q ends it" ended
cat "$work/log"
exec 9>&-
exit $bad
