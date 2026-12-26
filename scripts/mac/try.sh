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
  if "$@"; then say "ok    $name"; else say "NOT   $name"; bad=1; see "failed-$(tr -c 'a-z0-9\n' - <<< "$name")"; hand said 2>&1 | sed 's/^/        /' | cut -c1-150 | head -60; fi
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
  # A program that a shell starts isn't always given the keys, until somebody clicks into it.
  hand click $(box)
  sleep 1
}
ended() { for _ in $(seq 30); do kill -0 "$pid" 2>/dev/null || return 0; sleep 0.3; done; return 1; }

# Where something stands that is read aloud: the middle of it, by its name.
middle() { hand said 2>/dev/null | sed -n 's/.*"'"$1"'".* \[\(-*[0-9]*\) \(-*[0-9]*\) \([0-9]*\) \([0-9]*\)\]$/\1 \2 \3 \4/p' | awk 'NR == 1 { print int($1 + $3 / 2), int($2 + $4 / 2) }'; }
# The same of the message box: what one writes in that stands lowest.
box() { hand said 2>/dev/null | sed -n 's/.*AXTextArea.* \[\(-*[0-9]*\) \(-*[0-9]*\) \([0-9]*\) \([0-9]*\)\]$/\1 \2 \3 \4/p' | awk '{ x = int($1 + $3 / 2); y = int($2 + $4 / 2) } END { print x + 0, y + 0 }'; }
click_on() { local at; at=$(middle "$1"); [ -n "$at" ] || return 1; hand click $at; }
menu() { osascript -e 'tell application "System Events" to tell (first process whose unix id is '"$pid"') to click menu item "'"$2"'" of menu 1 of menu bar item "'"$1"'" of menu bar 1' > /dev/null; }
points() { [ $# = 3 ] || return 1; hand move $1 $2; sleep 0.5; local is; is=$(hand pointer); [ "$is" = "$3" ] || { say "      it is $is"; return 1; }; }

rm -f /tmp/ch.log
# As the Finder opens it: in the root, and without what a shell sets.
mkdir -p ~/.cheaphand; [ -e ~/.cheaphand/config.json ] || printf '{"runtime":"%s"}' "$CHEAPHAND_TEST_RUNTIME" > ~/.cheaphand/config.json
open "$app"; sleep 8
say "      in front: $(lsappinfo info -only name "$(lsappinfo front)")"
pid=$(pgrep -nf "$app/Contents/MacOS/cheaphand-desktop")
holds "the Finder opens it" [ -n "$pid" ]
screencapture -x "$pictures/finder.png"
hand keys | sed 's/^/      /'
# On a runner nobody sits before the screen, and the system gives the keys to no program before the
# first click, whatever is in front. So these go to the program itself.
hand send "without a click"
holds "keys come to it without a click" until_reads '= "without a click"' 6
cat /tmp/ch.log; echo "# by the system"; hand type "typed"; sleep 1; hand said | grep TextArea; tail -12 /tmp/ch.log
echo "# after a click"; hand click $(box); sleep 1; hand type "clicked"; sleep 1; hand said | grep TextArea; tail -12 /tmp/ch.log
osascript -e 'tell application "cheaphand" to quit' || hand key cmd+q
holds "it quits when it is told to" ended
if ls ~/Library/Logs/DiagnosticReports 2>/dev/null | grep -i cheaphand; then cp ~/Library/Logs/DiagnosticReports/*heaphand* "$pictures/"; bad=1; fi
exec 9>&-
exit $bad
