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

start
see 1-start
screencapture -x "$pictures/screen.png"
holds "a screen reader finds the message box" until_reads 'AXTextArea' 10
hand said > "$pictures/said.txt"

# Keys, and the scripted model.
hand type "The coupon counts twice."
holds "what is typed is in the box" until_reads '= "The coupon counts twice."' 6
see 2-typed
hand key enter
holds "it asks before it runs something" until_reads 'Yes' 60
see 3-asks
hand type 2
for i in 1 2 3 4 5 6; do sleep 3; reads 'Yes' && hand type 2; done
holds "the answer comes" until_reads 'The coupon was taken off' 60
see 4-answer

# Letters that take two keys, and those with Option.
hand click $(box)
hand key alt+e
sleep 0.5
see 5-composing
hand key e
holds "Option-E and E are one letter" until_reads '= "é"' 6
hand key alt+5
holds "Option-5 writes a sign" until_reads '= "é∞"' 6
hand key cmd+a backspace

# The menu bar.
osascript -e 'tell application "System Events" to tell (first process whose unix id is '"$pid"') to get name of every menu item of menu 1 of every menu bar item of menu bar 1'
menu View "Sessions"; sleep 1; see 6-no-sessions; menu View "Sessions"
menu View "Go to Session…"; holds "the menu opens the list" until_reads 'Search' 6; see 7-go-to; hand key escape
hand type "abc"; menu Edit "Select All"; menu Edit "Cut"; holds "the menu cuts" gone '"abc"'
menu Edit "Paste"; holds "the menu pastes" until_reads '= "abc"' 6
menu Edit "Undo"; holds "the menu takes back" gone '= "abc"'
hand key cmd+a backspace

# Files that are let go of.
echo notes > "$work/notes.txt"
SHOT="$pictures/8-carried.png" hand files 600 400 "$work/notes.txt"
holds "a file goes into the message box" until_reads 'notes.txt' 6
see 9-dropped
hand key cmd+a backspace
hand key cmd+shift+i; sleep 1
hand files 900 400 "$work/notes.txt"
sleep 1; see 10-panel
holds "a file is kept in the panel" until_reads 'notes.txt' 6

# The pointer.
holds "it is a bar in the message box" points $(box) text
holds "it is a hand on a button" points $(middle settings) hand
holds "it is an arrow elsewhere" points 500 25 arrow

# A terminal.
hand key 'ctrl+`'; sleep 2
hand type 'echo $((6*7)) > made'; hand key enter; sleep 2
see 11-terminal
holds "a command runs in the terminal" grep -q 42 "$(sed -n "s/^cd '\(.*\)'$/\1/p" "$work/world")/made"
hand key 'ctrl+`'

# A review.
hand click $(box)
hand type "send me a review"; hand key enter
for i in $(seq 12); do sleep 3; reads 'Yes' && hand key enter; reads 'for you to review' && break; done
see 12-sent
click_on 'Take the coupon off once'; sleep 3
holds "the review opens" gone 'send me a review'
see 13-review
hand key escape

# It stands where it stood.
osascript -e 'tell application "System Events" to tell (first process whose unix id is '"$pid"') to set position of window 1 to {120, 90}' -e 'tell application "System Events" to tell (first process whose unix id is '"$pid"') to set size of window 1 to {980, 640}'
sleep 2; was=$(hand window); see 14-smaller
menu cheaphand "Quit cheaphand"
holds "the menu ends it" ended
start
holds "it opens where it was ($was)" [ "$was" = "$(hand window)" ]
say "      it is at $(hand window), and kept $(cat "$(sed -n "s/^export CHEAPHAND_HOME='\(.*\)'$/\1/p" "$work/world")/window.json")"
hand key cmd+w
holds "Cmd-W ends it" ended; kill "$pid" 2> /dev/null
cat "$work/log"

# Whether keys go to a program of Apple's here that is opened the same way tells what to make of it.
open -a TextEdit "$work/notes.txt"; sleep 5
pid=$(pgrep -n TextEdit); hand type "with"; sleep 1
say "      TextEdit has: $(osascript -e 'tell application "TextEdit" to get text of document 1' | tr '\n' ' ')"
hand keys | sed 's/^/      /'
kill "$pid"; sleep 1
# As the Finder opens it: in the root, and without what a shell sets.
mkdir -p ~/.cheaphand; [ -e ~/.cheaphand/config.json ] || printf '{"runtime":"%s"}' "$CHEAPHAND_TEST_RUNTIME" > ~/.cheaphand/config.json
open "$app"; sleep 8
say "      in front: $(lsappinfo info -only name "$(lsappinfo front)")"
pid=$(pgrep -nf "$app/Contents/MacOS/cheaphand-desktop")
holds "the Finder opens it" [ -n "$pid" ]
screencapture -x "$pictures/finder.png"
hand keys | sed 's/^/      /'
hand type "without a click"
holds "keys come to it without a click" until_reads '= "without a click"' 6
see 15-finder
osascript -e 'tell application "cheaphand" to quit' || hand key cmd+q
holds "it quits when it is told to" ended
if ls ~/Library/Logs/DiagnosticReports 2>/dev/null | grep -i cheaphand; then cp ~/Library/Logs/DiagnosticReports/*heaphand* "$pictures/"; bad=1; fi
exec 9>&-
exit $bad
