#!/usr/bin/env bash
# Goes through the window of an app on a Mac as somebody would who sits before it, against a project
# and a scripted model of its own, and takes pictures on the way. Ends with 1 where something isn't as
# it has to be. Whoever runs it needs the right to control the computer and to record the screen, as
# the runners of GitHub have.
#
#   blood build testkit.demo.main -o build/demo
#   swiftc -O scripts/mac/hand.swift -o build/hand
#   export BLOODCODE_TEST_RUNTIME=...the Copilot runtime
#   scripts/mac/try.sh dist/Bloodcode.app pictures
#
# It is for what only a Mac can tell, and runs on GitHub's (.github/workflows/app.yml). What the window
# does by itself is held by `blood test desktop`, which opens none. It takes the keyboard and the pointer
# for some minutes, so leave the Mac alone meanwhile: keys go to whatever is in front, and it stops where
# that is no longer the window. It touches nothing in
# ~/.bloodcode, and puts back what it changes of the system: dark mode, the clipboard's text and the
# input method.
set -uo pipefail
root=$(cd "$(dirname "$0")/../.." && pwd)
app=$(cd "$1" && pwd)
mkdir -p "$2"
pictures=$(cd "$2" && pwd)
bad=0
pid=0
work=$(mktemp -d)
began=$(date +%s)

say() { printf '%s\n' "$*"; }
# What has to be so: a name, and a command.
holds() {
  local name=$1; shift
  if "$@"; then say "ok    $name"; else say "NOT   $name"; bad=1; see "failed-$(tr -c 'a-z0-9\n' - <<< "$name")"; hand said 2>&1 | sed 's/^/        /' | cut -c1-150 | head -60; fi
}
part() { say; say "--- $1 ($(($(date +%s) - began)) s)"; }
in_front() { [ "$(osascript -e 'tell application "System Events" to get unix id of first process whose frontmost is true' 2>/dev/null)" = "$pid" ]; }
front() { osascript -e 'tell application "System Events" to set frontmost of (first process whose unix id is '"$pid"') to true' > /dev/null 2>&1; sleep 0.5; }
# Keys go to whatever is in front, and that must never be something else.
hand() {
  case $1 in
    key|type|hold) in_front || { front; in_front; } || { say "The window isn't in front, so the keys would go elsewhere. It ends here."; exit 1; } ;;
  esac
  "$root/build/hand" "$pid" "$@"
}
see() { hand shot "$pictures/$1.png" || true; }
reads() { hand said > "$work/said" 2> "$work/why" || cat "$work/why"; grep -qF -- "$1" "$work/said"; }
until_reads() { for _ in $(seq "${2:-40}"); do reads "$1" && return 0; sleep 0.5; done; return 1; }
gone() { ! reads "$1"; }
until_gone() { for _ in $(seq "${2:-20}"); do gone "$1" && return 0; sleep 0.5; done; return 1; }

# Without its server hardly anything here can hold, and it would take long to say so.
"$app/Contents/MacOS/bloodcode" --version > /dev/null || { say "The program bloodcode in the app doesn't run. Build it with scripts/mac-app.sh."; exit 1; }

# What the system had, for the end.
dark_was=$(osascript -e 'tell application "System Events" to tell appearance preferences to get dark mode')
pbpaste > "$work/clipboard" 2>/dev/null
"$root/build/hand" 1 sources > "$work/sources" 2>/dev/null
dark() { osascript -e 'tell application "System Events" to tell appearance preferences to set dark mode to '"$1"; sleep 2; }
sources_back() {
  "$root/build/hand" 1 sources 2>/dev/null | tail -n +2 | sort -u | while read -r one; do grep -qxF "$one" "$work/sources" || "$root/build/hand" 1 unsource "$one"; done
  "$root/build/hand" 1 source "$(head -1 "$work/sources")" > /dev/null 2>&1
}
at_end() {
  [ "$(osascript -e 'tell application "System Events" to tell appearance preferences to get dark mode')" = "$dark_was" ] || dark "$dark_was"
  pbcopy < "$work/clipboard"
  sources_back
  [ "$pid" -gt 1 ] && kill "$pid" 2> /dev/null
  exec 9>&-
}
trap at_end EXIT

mkfifo "$work/in"
"$root/build/demo" < "$work/in" > "$work/world" &
exec 9> "$work/in"
for _ in $(seq 100); do [ -s "$work/world" ] && break; sleep 0.2; done
grep -q '^cd ' "$work/world" || { say "The demo doesn't run. Is \$BLOODCODE_TEST_RUNTIME set?"; exit 1; }

# The scripted model's commands are written for the sed of Linux, which takes -i without a name.
mkdir "$work/bin"
printf '#!/bin/sh\n[ "$1" = -i ] || exec /usr/bin/sed "$@"\nshift\nexec /usr/bin/sed -i "" "$@"\n' > "$work/bin/sed"
chmod +x "$work/bin/sed"
echo "export PATH='$work/bin:$PATH'" >> "$work/world"
home=$(sed -n "s/^export BLOODCODE_HOME='\(.*\)'$/\1/p" "$work/world")
project=$(sed -n "s/^cd '\(.*\)'$/\1/p" "$work/world")

start() {
  # TERM says that the environment is whole, and no shell is asked for it.
  (. "$work/world"; export TERM=xterm-256color; exec "$app/Contents/MacOS/bloodcode-desktop" "$@") > "$work/log" 2>&1 &
  pid=$!
  for _ in $(seq 60); do "$root/build/hand" "$pid" window > "$work/where" 2>/dev/null && break; sleep 0.5; done
  say "The window of $pid: $(cat "$work/where")"
  sleep 2; front
}
ended() { for _ in $(seq 30); do kill -0 "$pid" 2>/dev/null || return 0; sleep 0.3; done; return 1; }

# Where something stands that is read aloud: the middle of it, by its name. The window and its title may
# have the same name as a button, which is what is meant then.
middle() { hand said 2>/dev/null | grep -v AXWindow | awk '/AXButton/ { print; next } { rest = rest $0 "\n" } END { printf "%s", rest }' | sed -n 's/.*"'"$1"'".* \[\(-*[0-9]*\) \(-*[0-9]*\) \([0-9]*\) \([0-9]*\)\]$/\1 \2 \3 \4/p' | awk 'NR == 1 { print int($1 + $3 / 2), int($2 + $4 / 2) }'; }
# The same of the message box: what one writes in that stands lowest.
box() { hand said 2>/dev/null | sed -n 's/.*AXTextArea.* \[\(-*[0-9]*\) \(-*[0-9]*\) \([0-9]*\) \([0-9]*\)\]$/\1 \2 \3 \4/p' | awk '{ x = int($1 + $3 / 2); y = int($2 + $4 / 2) } END { print x + 0, y + 0 }'; }
click_on() { local at; at=$(middle "$1"); [ -n "$at" ] || { say "      there is no $1 to click"; return 1; }; hand click $at; sleep 0.7; }
process() { osascript -e 'tell application "System Events" to tell (first process whose unix id is '"$pid"') to '"$1"; }
menu() { process 'click menu item "'"$2"'" of menu 1 of menu bar item "'"$1"'" of menu bar 1' > /dev/null; }
points() { [ $# = 3 ] || return 1; hand move $1 $2; sleep 0.5; local is; is=$(hand pointer); [ "$is" = "$3" ] || { say "      it is $is"; return 1; }; }
clean() { hand click $(box); hand key cmd+a backspace; sleep 0.3; }
brings() { hand key "$1"; holds "$1 brings $2" until_reads "$3" 12; }
chief() { click_on 'Chief of Staff' > /dev/null; }
# The row of a ticket in the list: its key, its title and what follows.
row() { hand said 2>/dev/null | sed -n 's/.*AXButton "\(BC-[0-9]* '"$1"'[^"]*\)".*/\1/p' | head -1; }
ticket() { click_on 'Tickets' && { local r; r=$(row "$1"); [ -n "$r" ] || { say "      no row for $1"; return 1; }; click_on "$r"; }; }
# In which state the file of the server has a ticket.
state_of() { python3 -I -c 'import json, sys; print(next((i.get("state") or "draft" for i in json.load(open(sys.argv[1]))["all"]["intents"] if i["title"] == sys.argv[2]), "none"))' "$home/intents.json" "$1" 2>/dev/null; }
until_state() { for _ in $(seq "${3:-60}"); do [ "$(state_of "$1")" = "$2" ] && return 0; sleep 0.5; done; say "      it is $(state_of "$1")"; return 1; }
new_ticket() { click_on 'New ticket'; until_reads 'Ticket title' 12 || return 1; hand type "$1"; hand key tab; hand type "$2"; click_on 'Create ticket'; }

part "the start"
start
see 01-start
screencapture -x "$pictures/screen.png"
holds "it begins with the Chief of Staff" until_reads "Ask what's happening, or describe a problem" 20
holds "its server runs" until_gone 'AXStaticText "" = "Connecting"' 40
reads 'AXStaticText "" = "No server"' && { say "There is no server, so the rest can't hold:"; cat "$work/log"; exit 1; }
holds "nothing needs the user yet" eval 'click_on "Needs you"; until_reads "Nothing needs you right now" 12'
hand said > "$pictures/said.txt"

part "the Chief of Staff"
chief; hand type "The coupon counts twice."
holds "what is typed is in the box" until_reads '= "The coupon counts twice."' 6
hand key enter
holds "it asks before it runs something, where one looks" until_reads 'AXButton "1 Yes"' 60
see 02-asks
hand type 2
for _ in 1 2 3 4 5 6; do sleep 3; reads 'The coupon was taken off' && break; reads 'AXButton "1 Yes"' && hand type 2; done
holds "the answer comes" until_reads 'The coupon was taken off' 60
see 03-answer
click_on 'Tickets'; chief
holds "its chat is there again after another page" until_reads 'The coupon was taken off' 12

part "what is written"
# Letters that take two keys, and those with Option.
clean; hand key alt+e; sleep 0.5; see 04-composing; hand key e
holds "Option-E and E are one letter" until_reads '= "é"' 6
hand key alt+5
holds "Option-5 writes a sign" until_reads '= "é∞"' 6
clean; hand type "one"; hand key shift+enter; hand type "two"
holds "Shift-Enter begins a line" until_reads '= "one\ntwo"' 6
clean; hand key up
holds "Up brings the last message back" until_reads '= "The coupon counts twice."' 6
clean; hand hold x 9; holds "a letter that is held is written again and again" until_reads '= "xxxxxxxxxx"' 6
clean; hand type "abc"; menu Edit "Select All"; menu Edit "Cut"; holds "the menu cuts" until_gone '= "abc"' 6
menu Edit "Paste"; holds "the menu pastes" until_reads '= "abc"' 6
menu Edit "Undo"; holds "the menu takes back" until_gone '= "abc"' 6
clean; printf 'from elsewhere' | pbcopy; hand key cmd+v; holds "Cmd-V pastes a text" until_reads '= "from elsewhere"' 6
clean; osascript -e 'set the clipboard to (read (POSIX file "'"$pictures/01-start.png"'") as «class PNGf»)'; hand key cmd+v; holds "and a picture" until_reads 'Picture' 10; see 05-picture
clean
echo notes > "$work/notes.txt"
SHOT="$pictures/06-carried.png" hand files 600 400 "$work/notes.txt"
holds "a file that is let go of goes into the box" until_reads 'notes.txt' 6
clean

part "a ticket, from a draft to done"
T="Say when a code ran out"
click_on 'New ticket'; holds "the window for a new ticket opens" until_reads 'Ticket title' 12
hand key enter; holds "it says that a title is missing" until_reads 'It needs a title first.' 6
hand key escape; holds "Escape closes it" until_gone 'Ticket title' 6
new_ticket "$T" "The customer reads why."
holds "it is a draft" until_state "$T" draft 20
holds "its page opens from the list" eval 'ticket "$T" && until_reads "Move to Todo" 12'; see 07-draft
click_on 'Move to Todo'; holds "it goes to Todo" until_state "$T" todo 20
click_on 'Make Ready'; holds "an agent takes it, and it is blocked by its question" until_state "$T" blocked 80
holds "its page says so" until_reads 'Blocked until you answer' 12; see 08-blocked
holds "it is counted under Needs you" until_reads 'Needs you 1' 12
click_on 'Needs you 1'; holds "and stands there with its question" until_reads 'How long should a code be good for?' 12; see 09-needs
click_on 'Answer'; holds "the answers show in the chat of its agent" until_reads 'AXButton "1 30 days"' 20; see 10-answers
hand type 1; holds "answered, it goes on to the review" until_state "$T" in_review 80
ticket "$T"; holds "its page says so too" until_reads 'Ready for your review' 12; see 11-review
click_on 'History'; holds "its history has each step" until_reads 'moved it from Todo to Ready' 12; see 12-history
click_on 'Comments'; hand click $(box); hand type "Mind the year"; holds "plain words wake nobody" until_reads 'No model is asked' 6
hand key cmd+a; hand type "@main why a year"; holds "and an @ asks its agent" until_reads 'Question to @main' 6; see 13-mention
hand key cmd+a; hand type "@cos what else waits"; holds "or the Chief of Staff" until_reads 'Question to @cos' 6
hand key cmd+a; hand type "@new lawyer is it legal"; holds "or a new chat" until_reads 'Question to @new' 6
hand key cmd+a; hand type "For the record"; click_on 'Comment'; holds "a comment stays" eval 'sleep 1; reads "AXStaticText \"\" = \"For the record\"" && reads "Comments 1"'; see 14-comment
click_on 'Read the files'; holds "the files open" until_reads 'Send feedback' 12; see 15-files
click_on 'Approve'; holds "approved it is merged" until_state "$T" merged 20
click_on 'Ticket'; click_on 'Mark Done'; holds "and done once the user says so" until_state "$T" done 20; see 16-done

part "stopped, paused, and gone on with"
S="Send codes by e-mail"
new_ticket "$S" "Each customer gets one."; until_state "$S" draft 20
ticket "$S"; click_on 'Move to Todo'; until_state "$S" todo 20; click_on 'Make Ready'
holds "the next one begins" until_state "$S" in_progress 40
holds "its page can stop it" until_reads 'AXButton "Stop"' 20; see 17-working
if reads 'AXButton "Stop"'; then click_on 'Stop'; fi
holds "stopped is Agent Stopped" until_state "$S" agent_stopped 30
holds "its checkout and chat are kept" until_reads 'Checkout and chat kept.' 12; see 18-stopped
click_on 'Pause all'; holds "Pause all pauses" until_reads 'All agents paused' 12; see 19-paused
click_on 'Resume all'; holds "Resume all goes on" until_reads 'AXButton "Pause all"' 12
sleep 2; holds "but not with what its user stopped" [ "$(state_of "$S")" = agent_stopped ]
ticket "$S"; click_on 'Resume'; holds "which only Resume does" eval 'sleep 1; [ "$(state_of "$S")" != agent_stopped ]'
click_on 'Cancel ticket'; holds "a ticket can be canceled" until_state "$S" canceled 20

part "a review"
(. "$work/world"; "$app/Contents/MacOS/bloodcode" config profile full) > /dev/null
hand key cmd+n; sleep 2; hand click $(box); hand type "send me a review"; hand key enter
for _ in $(seq 16); do sleep 3; reads 'AXButton "1 Yes"' && hand key enter; reads 'for you to review' && break; done
see 20-sent
hand key cmd+shift+r; sleep 2; see 21-changes
holds "the changes stand beside the chat" until_reads 'Close the changes' 12
hand key cmd+shift+r; holds "and then in the whole panel" until_reads 'Filter changed files' 12; see 22-whole
menu View "As in VS Code"; holds "as VS Code shows them" until_reads 'files viewed' 12; see 23-vscode
menu View "As in ycode"; sleep 1.5; see 24-ycode; holds "as ycode does" until_reads 'What changed' 12
menu View "As in GitHub"; holds "and as GitHub does again" until_reads 'Files changed' 12
click_on 'Tickets'; holds "the list leads away from them" until_reads 'All tickets' 12

part "what the keys and the menus bring"
chief
brings cmd+2 "the tickets" 'All tickets'
click_on 'Queue'; sleep 0.5; see 25-queue; click_on 'Active'; click_on 'All tickets'
brings cmd+1 "the Chief of Staff" "Ask what's happening"
brings cmd+3 "what needs the user" 'Nothing needs you right now'
chief; brings cmd+, "the settings" 'Search the settings'; see 26-settings; click_on 'Chief of Staff'; holds "which the list leads away from" until_gone 'Search the settings' 6
brings cmd+shift+x "the archive" 'Search the archive'; see 27-archive; chief
brings cmd+k "where to go" 'Search'; see 28-go; hand key escape; sleep 0.5
menu View "Storage"; holds "the menu brings the storage" until_reads 'Goes by itself after a while' 60; see 29-storage; hand key escape; sleep 0.5; chief
click_on 'B Bloodcode'; holds "the name brings the settings of agents" until_reads 'Which program takes a ticket' 12; see 30-agents
# The first of the two that stand in the row of the model. It lists what the backend has, not a fixed few.
click_on '[a-z]*:[^"]*'; sleep 1; see 31-models; hand key escape; chief
hand key cmd+b; holds "Cmd-B hides the list" until_gone 'AXButton "Needs you' 6; see 32-no-list
hand key cmd+b; holds "and brings it back" until_reads 'AXButton "Needs you' 6
can() { process 'get enabled of menu item "'"$2"'" of menu 1 of menu bar item "'"$1"'" of menu bar 1' | grep -qx "$3"; }
holds "what can't be done now is grey" can Chat "Stop" false
open_menu() { process 'click menu bar item "'"$1"'" of menu bar 1' > /dev/null 2>&1 & sleep 1.5; screencapture -x "$pictures/menu-$1.png"; hand key escape; sleep 0.5; }
for m in Bloodcode File View Chat Intent Window Help; do open_menu "$m"; done

part "a terminal"
chief; hand key 'ctrl+`'; holds "Ctrl-\` opens one below" until_reads 'Hide the terminal' 12; sleep 2
hand type 'echo $((6*7)) > "'"$work"'/made"'; hand key enter; sleep 2; see 33-terminal
holds "a command runs in it" grep -q 42 "$work/made"
hand key 'ctrl+`'; holds "and closes it" until_gone 'Hide the terminal' 6

part "the pointer and scrolling"
chief
holds "it is a bar in the message box" points $(box) text
holds "it is an arrow elsewhere" points 600 30 arrow
was=$(middle 'The coupon counts twice.'); hand wheel 600 400 6; sleep 1; is=$(middle 'The coupon counts twice.'); see 34-scrolled
say "      the first message was at $was and is at ${is:-nowhere}"
wide() { middle '↑' | awk '{ print $1 }'; }
was=$(wide); hand key cmd+=; sleep 1; is=$(wide); see 35-larger; hand key cmd+-; sleep 1
holds "Cmd and + makes it all larger ($was, $is), and - as it was" [ "$is" != "$was" -a "$(wide)" = "$was" ]

part "light and dark"
dark false; light=$(hand color 640 400); see 36-light; dark true; is=$(hand color 640 400); see 37-dark
holds "it goes with the system ($light, $is)" [ "$light" -gt 200 -a "$is" -lt 90 ]
dark "$dark_was"

part "an input method"
# What it is at stands in the box, and what comes of it is written. The system loads one with the first
# key that it gets, and lets those before through as they are, so a plain box has it first. It also tells
# whether this Mac has one that writes.
chief; clean
if "$root/build/hand" "$pid" source com.apple.inputmethod.Kotoeri.RomajiTyping.Japanese; then
  there=$("$root/build/hand" "$pid" plain k a n a enter); front; hand click $(box)
  say "      a plain box has: $there"
  hand key k a n a; sleep 1; see 38-japanese; hand key enter; sleep 0.5; hand said | grep AXTextArea
  [ "$there" != "かな" ] || holds "an input method writes" reads 'かな'
fi
sources_back
holds "the keys are as they were" [ "$("$root/build/hand" 1 sources | head -1)" = "$(head -1 "$work/sources")" ]
clean

part "the window"
was=$(hand window)
took() { ps -o cputime= -p "$pid" | awk -F: '{ t = 0; for (i = 1; i <= NF; i++) t = t * 60 + $i; print int(t * 100) }'; }
hand move 640 300; sleep 2; a=$(took); sleep 10; b=$(took)
holds "it rests ($((b - a)) hundredths of a second in ten)" [ $((b - a)) -lt 60 ]
full() { process 'set value of attribute "AXFullScreen" of window 1 to '"$1" > /dev/null; sleep 4; }
full true; is=$(hand window); see 39-full; full false; hand move 640 400; hand key escape
holds "it fills the screen ($is) and goes back" [ "$was" != "$is" -a "$was" = "$(hand window)" ]
size() { process 'set size of window 1 to {'"$1, $2"'}' > /dev/null; sleep 1.5; }
for w in 1000 740; do
  size $w 640; chief; see "40-chief-$w"; holds "at $w the Chief has a box to write in" until_reads 'AXTextArea' 6
  hand key cmd+2; sleep 0.7; see "40-tickets-$w"; holds "and the tickets show" until_reads 'All tickets' 6; hand key cmd+1
done
holds "a narrow one opens the list over the page" eval 'click_on "Show sidebar"; until_reads "AXButton \"Tickets" 6 && gone "All chats"'; see 41-drawer; hand key escape
size 1100 720

part "a terminal window hands its chat over"
# A window in a terminal has its session shown here, also out of the Dock.
term() { (. "$work/world"; export TERM=xterm-256color; APP="$app/Contents/MacOS/bloodcode" expect -c 'set timeout 40; set stty_init "rows 40 columns 120"; spawn $env(APP); expect "commands"; expect "scripted"; sleep 1; send "/app"; sleep 1; send "\r"; expect "in the desktop app too"; sleep 1; send "/quit\r"; expect eof'); }
process 'set value of attribute "AXMinimized" of window 1 to true' > /dev/null; sleep 2
holds "it can be put away" eval '! "$root/build/hand" "$pid" window > /dev/null 2>&1'
term > "$work/term" 2>&1; sleep 1
holds "/app in a terminal brings it back" "$root/build/hand" "$pid" window
holds "with the chat of the terminal" until_reads 'What should we work on?' 20; see 42-app

part "the end, and the next start"
chief; clean; hand type "for tomorrow"; sleep 1.5
process 'set position of window 1 to {120, 90}' > /dev/null; sleep 1.5; was=$(hand window)
menu Bloodcode "Quit Bloodcode"; holds "the menu ends it" ended
start; see 43-again
holds "the chat with the Chief of Staff goes on" until_reads 'The coupon was taken off' 30
holds "what wasn't sent is there again" until_reads '= "for tomorrow"' 12
holds "it opens where it was ($was)" [ -n "$was" -a "$was" = "$(hand window)" ]
click_on 'Tickets'; holds "the tickets are as they were" eval '[ "$(state_of "$T")" = done ] && until_reads "Canceled 1" 12'
hand key cmd+w; holds "Cmd-W ends it" ended

# As the Finder opens it: in the root, and without what a shell sets, but for where this world is.
part "the Finder"
began_with() { open --env HOME="$(dirname "$home")" --env BLOODCODE_HOME="$home" --env SCRIPTED_KEY=none "$app"; }
began_with; for _ in $(seq 20); do pid=$(pgrep -nf "^$app/Contents/MacOS/bloodcode-desktop" || echo 0); [ "$pid" != 0 ] && "$root/build/hand" "$pid" window > /dev/null 2>&1 && break; sleep 0.5; done
holds "the Finder opens it" [ "$pid" != 0 ]; sleep 2
holds "in front of all else" in_front
hand key cmd+a; hand type "without a click"
began_with; sleep 2
holds "to open it twice opens one" [ "$(pgrep -f "^$app/Contents/MacOS/bloodcode-desktop" | wc -l)" -eq 1 ]
holds "keys come to it without a click" until_reads '= "without a click"' 6; see 44-finder
hand key cmd+q; holds "Cmd-Q ends it" ended

cat "$work/log"
new=$(find ~/Library/Logs/DiagnosticReports -iname '*bloodcode*' -newer "$work/in" 2>/dev/null)
holds "nothing crashed" [ -z "$new" ]
[ -z "$new" ] || cp $new "$pictures/"
pid=0
say; say "$([ $bad = 0 ] && echo 'All of it is as it has to be' || echo 'Some of it is NOT as it has to be'), after $(($(date +%s) - began)) s."
exit $bad
