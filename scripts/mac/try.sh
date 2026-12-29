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
grep -q '^cd ' "$work/world" || { say "The demo doesn't run. Is \$BLOODCODE_TEST_RUNTIME set?"; exit 1; }

# The scripted model's commands are written for the sed of Linux, which takes -i without a name.
mkdir "$work/bin"
printf '#!/bin/sh\n[ "$1" = -i ] || exec /usr/bin/sed "$@"\nshift\nexec /usr/bin/sed -i "" "$@"\n' > "$work/bin/sed"
chmod +x "$work/bin/sed"
echo "export PATH='$work/bin:$PATH'" >> "$work/world"
home=$(sed -n "s/^export BLOODCODE_HOME='\(.*\)'$/\1/p" "$work/world")

start() {
  # TERM says that the environment is whole, and no shell is asked for it.
  (. "$work/world"; export TERM=xterm-256color; exec "$app/Contents/MacOS/bloodcode-desktop" "$@") > "$work/log" 2>&1 &
  pid=$!
  for _ in $(seq 60); do hand window > "$work/where" 2>/dev/null && break; sleep 0.5; done
  say "The window of $pid: $(cat "$work/where")"
  sleep 2
}
ended() { for _ in $(seq 30); do kill -0 "$pid" 2>/dev/null || return 0; sleep 0.3; done; return 1; }

# Where something stands that is read aloud: the middle of it, by its name. The window and its title may
# have the same name as a button, which is what is meant then.
middle() { hand said 2>/dev/null | grep -v AXWindow | awk '/AXButton/ { print; next } { rest = rest $0 "\n" } END { printf "%s", rest }' | sed -n 's/.*"'"$1"'".* \[\(-*[0-9]*\) \(-*[0-9]*\) \([0-9]*\) \([0-9]*\)\]$/\1 \2 \3 \4/p' | awk 'NR == 1 { print int($1 + $3 / 2), int($2 + $4 / 2) }'; }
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
menu View "Hide the List"; sleep 1; see 6-no-sessions; holds "the menu says how to bring the list back" menu View "Show the List"
menu View "Go to…"; holds "the menu opens the list" until_reads 'Search' 6; see 7-go-to; hand key escape
hand type "abc"; menu Edit "Select All"; menu Edit "Cut"; holds "the menu cuts" gone '"abc"'
menu Edit "Paste"; holds "the menu pastes" until_reads '= "abc"' 6
menu Edit "Undo"; holds "the menu takes back" gone '= "abc"'
hand key cmd+a backspace
can() { osascript -e 'tell application "System Events" to tell (first process whose unix id is '"$pid"') to get enabled of menu item "'"$2"'" of menu 1 of menu bar item "'"$1"'" of menu bar 1' | grep -qx "$3"; }
holds "what can't be done now is grey" can Chat "Stop" false
holds "what can be done isn't" can Chat "Rename…" true
menu Chat "Rename…"; sleep 0.5; hand key cmd+a; hand type "By the menu"; see 7-renames; hand key enter; holds "a menu has the name written in its line" until_reads 'AXButton "By the menu"' 12
open_menu() { osascript -e 'tell application "System Events" to tell (first process whose unix id is '"$pid"') to click menu bar item "'"$1"'" of menu bar 1' > /dev/null 2>&1 & sleep 1.5; screencapture -x "$pictures/menu-$1.png"; hand key escape; sleep 0.5; }
for m in Bloodcode File View Chat Intent Window Help; do open_menu "$m"; done
hand key cmd+m; sleep 2; holds "Cmd-M puts the window into the Dock" eval '! hand window > /dev/null 2>&1'
osascript -e 'tell application "System Events" to tell (first process whose unix id is '"$pid"') to set value of attribute "AXMinimized" of window 1 to false'; sleep 2; holds "and it comes back" hand window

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
holds "it stays an arrow on a button" points $(middle Settings) arrow
sleep 1; see 10-note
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
holds "what is ready to be looked at says so" until_reads 'Ready for you to look at' 12
click_on 'Local 1 [^"]*'; sleep 3
holds "the review opens" gone 'send me a review'
see 13-review
holds "it is on this Mac" reads 'On this Mac'
click_on 'VS Code'; holds "the switch shows it as VS Code does" until_reads 'files viewed' 12; sleep 1; see 35-vscode
click_on 'ycode'; holds "and as ycode does" until_reads 'Commits' 12; sleep 1; see 36-ycode
click_on 'GitHub'; holds "and as GitHub does again" until_reads 'Files changed' 12
click_on 'Merge'; holds "Merge says first what lands" until_reads 'Nothing is pushed' 12; sleep 0.5; see 37-merge
hand key escape; holds "which Escape calls off" gone 'Nothing is pushed'
hand key escape; sleep 0.5
click_on 'Done with It'; holds "one press, and it doesn't wait any more" eval 'sleep 1; gone "Ready for you to look at"'

# What the keys bring, each told by what is there then.
clean() { hand key escape; sleep 0.4; hand click $(box); hand key cmd+a backspace; sleep 0.3; }
brings() { hand key "$1"; holds "$1 brings $2" until_reads "$3" 12; }
clean
hand type "one"; hand key shift+enter; hand type "two"
holds "Shift-Enter begins a line" until_reads '= "one\ntwo"' 6
holds "and no more than that" gone '= "onetwo"'
clean; brings up "the last message back" 'or / for commands" = "send me a review"'
holds "and the box was empty for it" gone 'two"'
clean; brings cmd+f "a search" '= "/find '
clean; brings cmd+shift+m "the models" 'quick-2'; see 16-models
clean; brings cmd+, "the settings" 'Search the settings'; see 17-settings; hand key escape
brings cmd+shift+x "the archive" 'Search the archive'; hand key escape; sleep 0.5
hand key cmd+b; holds "cmd+b hides the list" gone 'All chats'; hand key cmd+b
brings cmd+shift+r "the changes beside the chat" 'Close the changes'; sleep 2; see 18-changes
hand key cmd+shift+r; holds "and once more in the whole window" until_reads 'Filter changed files' 12; see 18-whole
hand key escape; sleep 0.5; holds "which Escape closes" gone 'Filter changed files'
clean; hand key cmd+0 f2; sleep 0.5; hand key cmd+a; hand type "Shop"; hand key enter
holds "F2 renames a session" until_reads 'AXButton "Shop"' 12
hand other $(middle Shop); holds "the right button opens a small menu" until_reads 'New Chat Under It' 6; see 19-row; hand key escape; holds "which Escape closes" gone 'New Chat Under It'

# A long turn, whose steps share lines and whose edits gather on one card, and the lines between the parts.
config() { (. "$work/world"; "$app/Contents/MacOS/bloodcode" config "$@"); }
config profile full; config permissions edits
hand move $(middle Shop); sleep 0.5; click_on 'New chat under this one'; sleep 2; hand click $(box); hand type "go through the whole list"; hand key enter
grew=
for i in $(seq 50); do
  sleep 1; hand said > "$work/said" 2> /dev/null
  grep -q 'Editing ' "$work/said" && { [ -n "$grew" ] || see 44-editing; grew=1; }
  grep -q 'All of the list is done' "$work/said" && break
  grep -qE 'Yes|The cart is free' "$work/said" && hand key enter
done
holds "a long turn comes to its end" reads 'All of the list is done'
holds "its edits gathered while it worked" [ -n "$grew" ]
# The cart is right by now, so one of four has nothing left to change.
holds "and stand on one card" reads 'Edited 3 files'
holds "and its steps on lines" reads 'ran '
see 45-gathered
hand key cmd+shift+r; holds "its changes stand beside it" eval 'until_reads "Close the changes" 12 && reads "All of the list is done"'; sleep 1; see 46-beside
# Without the list there is room for more of the one or the other.
hand key cmd+b; sleep 1
line=$(hand said 2>/dev/null | sed -n 's/.*AXStaticText.*"Changes".* \[\([0-9]*\) .*/\1/p' | sort -n | tail -1)
say "      the changes begin at $line"
[ -z "$line" ] || { hand drag $((line - 21)) 400 $((line + 79)) 400; sleep 1; }
is=$(hand said 2>/dev/null | sed -n 's/.*AXStaticText.*"Changes".* \[\([0-9]*\) .*/\1/p' | sort -n | tail -1)
holds "the line between them is dragged ($line, $is)" [ "${is:-0}" -gt "${line:-0}" ]; see 47-dragged
hand key cmd+b; sleep 0.5; hand key escape; sleep 0.5
list_at() { hand said 2>/dev/null | sed -n 's/.*"Hide the list[^"]*".* \[\([0-9]*\) .*/\1/p' | head -1; }
config profile default; config permissions ask

# From a chat to an intent, its page, and where it stands.
hand key cmd+n; sleep 2; hand click $(box); hand type "we count the till by hand"; hand key enter
holds "a new chat answers" until_reads 'Somebody counts it each evening' 60
click_on 'Make Intent'; holds "Make Intent has a page written" until_reads 'Keep as Draft' 60; sleep 1; see 28-card
click_on 'Keep as Draft'; holds "it is an intent" until_reads 'AXButton "History' 20; sleep 1; see 29-page
hand click $(middle 'Cash stays as it is.'); sleep 1; hand key end; hand type " For now."; see 30-writes; hand key cmd+enter
holds "what is written in the page stays" until_reads 'Cash stays as it is. For now.' 12
hand key cmd+z; holds "and is taken back" gone 'For now.'
# Words of it that are marked: they are folded away, and somebody says something about them.
marks() { local at; at=$(hand said 2>/dev/null | sed -n 's/.*"'"$1"'".* \[\(-*[0-9]*\) \(-*[0-9]*\) \([0-9]*\) \([0-9]*\)\]$/\1 \2 \3 \4/p' | awk 'NR == 1 { y = int($2 + $4 / 2); print $1 + 1, y, $1 + $3 + 6, y }'); [ -n "$at" ] || return 1; hand drag $at; sleep 0.7; }
marks 'Cash stays as it is.'; holds "marked words have a bar under them" until_reads 'Compact' 6; see 38-marked
hand key cmd+alt+c; sleep 0.7; hand key cmd+a; hand type "About cash"; hand key enter
holds "they are folded away behind one line" eval 'until_reads "About cash" 12 && gone "Cash stays as it is."'; see 39-folded
hand key cmd+z; holds "and come back" until_reads 'Cash stays as it is.' 12
marks 'Cash stays as it is.'; hand key cmd+alt+m; sleep 0.7; hand type "Until when?"; sleep 0.5; see 40-comment; hand key cmd+enter
holds "a comment stands with them" until_reads 'Not sent yet' 12; see 41-commented
click_on 'Click to write more'; sleep 0.7; hand type "It began in [[sho"; holds "what is there to point to shows" until_reads 'Shop' 6; see 42-points; hand key enter; hand key cmd+enter
holds "a pointer says what it is and not how it's written" eval 'until_reads "It began in" 12 && gone "[["'; see 43-pointer
hand key cmd+z; sleep 0.5
click_on 'History'; holds "its versions show" until_reads 'As It Was' 12; see 31-history; hand key escape; sleep 0.5
left() { hand said 2>/dev/null | sed -n 's/.*AXButton "\('"$1"'\)[^"]*" \[\([0-9]*\) .*/\2/p' | sort -n | head -1; }
till=$(middle 'The till counts itself'); shop=$(middle Shop); was=$(left 'The till')
SHOT="$pictures/32-dragged.png" hand drag $till $shop; sleep 1; see 33-under
holds "what is dragged onto a chat goes under it" [ "$(middle 'The till counts itself')" != "$till" ]
hand key cmd+z; sleep 1; holds "and is taken back too ($was, $(left 'The till'))" [ "$(middle 'The till counts itself')" = "$till" ]
hand key cmd+2; holds "Cmd-2 goes to the intents" until_reads 'All intents' 6; sleep 1; see 34-intents
hand key cmd+1; holds "and Cmd-1 to the chats" until_reads 'All chats' 6
hand click $(middle Shop); sleep 1

# The one list: what needs its user stands on top, and is answered from any chat.
hand key cmd+n; sleep 2; hand click $(box); hand type "which database should it be"; hand key enter
holds "a chat asks" until_reads 'Which database should the shop use?' 60
hand click $(middle Shop); sleep 1
holds "what waits stands on top of the list" until_reads 'Needs you' 12; see 49-needs
hand key cmd+j; holds "Cmd-J goes to it" until_reads 'Postgres' 12; sleep 1; see 50-next
hand type 2; hand key enter; holds "it is answered there" until_reads "Good, I'll use that." 30
holds "and is off the list" gone 'Needs you'
hand key cmd+0 backspace; holds "a key that did something else says so once" until_reads 'Delete archives now' 6
hand key cmd+0 backspace; holds "then it archives" until_reads 'Archived "' 12; see 51-archived
hand key cmd+z; holds "and Cmd-Z brings it back" until_reads "Good, I'll use that." 12
usual=$(list_at); hand drag 256 300 560 300; sleep 1; holds "dragged wide the list says how each stands" until_reads 'State"' 6; see 52-wide
hand drag 560 300 256 300; sleep 1
hand click $(middle Shop); sleep 1

# What is on the disk, and cleaning it up.
mkdir -p "$home/cache"; head -c 600000 /dev/zero | tr '\0' x > "$home/cache/models.json"
hand key cmd+,; holds "the settings are on a page" until_reads 'What runs without asking' 12; sleep 0.5; see 53-settings
click_on 'Asks first'; holds "what there are more than three of is a menu" until_reads 'Edits run' 6; see 54-menu; hand key escape; sleep 0.5; hand key escape; sleep 0.5
menu View "Storage"; holds "Storage says what is there" until_reads 'Can go at any time' 60; sleep 2; see 44-storage
click_on 'Clean Up [^"]*'; holds "it says what goes before it does" until_reads "It isn't put in the Trash" 20; sleep 0.5; see 45-clean
click_on 'Clean Up'; holds "and it goes" until_reads 'Freed' 20; see 46-cleaned
hand key escape; sleep 0.5; hand key escape; hand click $(middle Shop); sleep 1

clean; hand key cmd+k; sleep 0.5; hand type "archive"; sleep 0.5; see 20-go; hand key escape

# Everything larger, and back.
wide() { hand said 2>/dev/null | sed -n 's/.*AXButton "Send" \[[-0-9]* [-0-9]* \([0-9]*\) .*/\1/p'; }
was=$(wide); hand key cmd+=; sleep 1; is=$(wide); see 21-larger; hand key cmd+-; sleep 1
holds "Cmd and + makes it all larger ($was, $is), and - smaller again" [ "$is" -gt "$was" ] && holds "as it was" [ "$(wide)" = "$was" ]

# What is marked, copied and pasted goes by the clipboard of the system.
# Its first word: in the middle there is the space between two.
first() { hand said 2>/dev/null | sed -n 's/.*"'"$1"'".* \[\(-*[0-9]*\) \(-*[0-9]*\) \([0-9]*\) \([0-9]*\)\]$/\1 \2 \3 \4/p' | awk 'NR == 1 { print $1 + 8, int($2 + $4 / 2) }'; }
hand double $(first "send me a review"); hand key cmd+c; sleep 0.5
holds "two clicks mark a word, which Cmd-C copies ($(pbpaste))" grep -qxE 'send|me|a|review' <(pbpaste; echo)
clean; printf 'from elsewhere' | pbcopy; hand key cmd+v; holds "Cmd-V pastes a text" until_reads '= "from elsewhere"' 6
clean; osascript -e 'set the clipboard to (read (POSIX file "'"$pictures/1-start.png"'") as «class PNGf»)'; hand key cmd+v; holds "and a picture" until_reads 'Picture' 10; see 22-picture
clean; osascript -e 'set the clipboard to (POSIX file "'"$work/notes.txt"'")'; hand key cmd+v; holds "and a file from the Finder" until_reads 'notes.txt' 6
clean

# Scrolling: by lines as a mouse, by points as a trackpad, and by keys that are held.
top() { hand said 2>/dev/null | grep -A400 'AXButton "~' | grep AXStaticText | sed -n 1,3p; }
hand key cmd+end; sleep 0.5; was=$(top); hand wheel 600 300 8; sleep 1; is=$(top); holds "the wheel scrolls" [ "$was" != "$is" ]
hand key cmd+end; sleep 0.5; hand swipe 600 300 400; sleep 1; holds "a trackpad scrolls" [ "$was" != "$(top)" ]; see 23-swiped
hand key cmd+end; sleep 0.5; holds "Cmd-End goes to the end" [ "$was" = "$(top)" ]
hand hold pageup 20; sleep 0.5; one=$(top); hand key cmd+home; sleep 0.5; holds "PageUp that is held gets to the begin" [ "$one" = "$(top)" ]
hand key cmd+end
hand hold x 9; holds "a letter that is held is written again and again" until_reads '= "xxxxxxxxxx"' 6; clean

# Light and dark, with the system.
dark() { osascript -e 'tell application "System Events" to tell appearance preferences to set dark mode to '"$1"; sleep 2; }
light=$(hand color 640 80); dark true; is=$(hand color 640 80); see 24-dark; dark false
holds "it turns dark with the system ($light, $is)" [ "$light" -gt 200 -a "$is" -lt 90 ]
holds "and light again" [ "$(hand color 640 80)" = "$light" ]

# An input method: what it is at stands in the box, and what comes of it is written. The system loads one
# with the first key that it gets, and lets those before through as they are, so a plain box has it first.
# It also tells whether this Mac has one that writes.
front() { osascript -e 'tell application "System Events" to set frontmost of (first process whose unix id is '"$pid"') to true'; sleep 1; }
if hand source com.apple.inputmethod.Kotoeri.RomajiTyping.Japanese; then
  there=$(hand plain k a n a enter); front; hand click $(box)
  say "      a plain box has: $there"
  hand key k a n a; sleep 1; see 25-japanese; hand said | grep AXTextArea
  hand key enter; sleep 0.5; hand said | grep AXTextArea
  [ "$there" != "かな" ] || holds "an input method writes" reads 'かな'
  hand source com.apple.keylayout.US
fi
clean

# Nothing is done while nothing moves.
took() { ps -o cputime= -p "$pid" | awk -F: '{ t = 0; for (i = 1; i <= NF; i++) t = t * 60 + $i; print int(t * 100) }'; }
hand move 640 80; sleep 2; was=$(took); sleep 10; is=$(took)
holds "it rests ($((is - was)) hundredths of a second in ten)" [ $((is - was)) -lt 60 ]

# The whole screen, and back.
was=$(hand window)
full() { osascript -e 'tell application "System Events" to tell (first process whose unix id is '"$pid"') to set value of attribute "AXFullScreen" of window 1 to '"$1"; sleep 4; }
full true; is=$(hand window); see 26-full; full false
# macOS may have opened the menu of the green button meanwhile, and then the app waits for that.
hand move 640 400; hand key escape
holds "it fills the screen ($is) and goes back" [ "$was" != "$is" -a "$was" = "$(hand window)" ]

# A window in a terminal has its session shown here, also out of the Dock.
term() { (. "$work/world"; export TERM=xterm-256color; APP="$app/Contents/MacOS/bloodcode" expect -c 'set timeout 40; set stty_init "rows 40 columns 120"; spawn $env(APP); expect "commands"; expect "scripted"; sleep 1; send "/app"; sleep 1; send "\r"; expect "in the desktop app too"; sleep 1; send "/quit\r"; expect eof'); }
osascript -e 'tell application "System Events" to tell (first process whose unix id is '"$pid"') to set value of attribute "AXMinimized" of window 1 to true'; sleep 2
holds "it can be put away" eval '! hand window > /dev/null 2>&1'
term > "$work/term" 2>&1
sleep 1
holds "/app in a terminal brings it back" hand window || true
hand window > /dev/null 2>&1 || {
  # What the terminal said, what the app is at, and whether it comes when it is asked otherwise.
  sed $'s/\x1b\\[[0-9;?<>=]*[a-zA-Z]/ /g' "$work/term" | tr -s ' ' | tail -c 1500; echo
  ls -l "$home" | sed 's/^/        /'
  osascript -e 'tell application "System Events" to tell (first process whose unix id is '"$pid"') to get {frontmost, visible, name of windows, value of attribute "AXMinimized" of windows}'
  sample "$pid" 1 5 -mayDie 2> /dev/null | sed -n '/^Call graph/,/^Total number/p' | cut -c1-150 | head -40
  open -a "$app"; sleep 3; say "      open -a brings: $(hand window 2>&1)"
  hand window > /dev/null 2>&1 || { osascript -e 'tell application "System Events" to tell (first process whose unix id is '"$pid"') to set value of attribute "AXMinimized" of window 1 to false'; sleep 2; say "      out of the Dock by hand: $(hand window 2>&1)"; }
}
holds "with the session of the terminal" until_reads 'What should we work on?' 20
see 27-app
hand click $(middle Shop); sleep 1; hand click $(box); hand type "for tomorrow"; sleep 1

# It stands where it stood.
osascript -e 'tell application "System Events" to tell (first process whose unix id is '"$pid"') to set position of window 1 to {120, 90}' -e 'tell application "System Events" to tell (first process whose unix id is '"$pid"') to set size of window 1 to {980, 640}'
sleep 2; was=$(hand window); see 14-smaller
usual=$(list_at); hand drag 256 300 300 300; sleep 1; see 48-list; listed=$(list_at)
holds "the list is dragged too ($usual, $listed)" [ "${listed:-0}" -gt "${usual:-0}" ]
menu Bloodcode "Quit Bloodcode"
holds "the menu ends it" ended
start
holds "what wasn't sent is there again" eval 'click_on Shop; until_reads "= \"for tomorrow\"" 12'
holds "it opens where it was ($was)" [ -n "$was" -a "$was" = "$(hand window)" ]
holds "its list is as wide as it was made" [ "$listed" = "$(list_at)" ]
say "      it is at $(hand window), and kept $(cat "$(sed -n "s/^export BLOODCODE_HOME='\(.*\)'$/\1/p" "$work/world")/window.json")"
hand key cmd+w
holds "Cmd-W ends it" ended
id=$(grep -rl '"Shop"' "$home/sessions" | sed -n '1s|.*/sessions/\([^/]*\)/.*|\1|p')
start --session "$id"
holds "it begins with the session that is asked for ($id)" until_reads 'AXWindow "Shop"' 20
hand key cmd+w; ended; kill "$pid" 2> /dev/null
cat "$work/log"

# As the Finder opens it: in the root, and without what a shell sets.
mkdir -p ~/.bloodcode; [ -e ~/.bloodcode/config.json ] || printf '{"runtime":"%s"}' "$BLOODCODE_TEST_RUNTIME" > ~/.bloodcode/config.json
open "$app"; sleep 8
say "      in front: $(lsappinfo info -only name "$(lsappinfo front)")"
pid=$(pgrep -nf "$app/Contents/MacOS/bloodcode-desktop")
holds "the Finder opens it" [ -n "$pid" ]
screencapture -x "$pictures/finder.png"
hand type "without a click"
open "$app"; sleep 2
holds "to open it twice opens one" [ "$(pgrep -f "$app/Contents/MacOS/bloodcode-desktop" | wc -l)" -eq 1 ]
holds "keys come to it without a click" until_reads '= "without a click"' 6
see 15-finder
osascript -e 'tell application "Bloodcode" to quit' || hand key cmd+q
holds "it quits when it is told to" ended
if ls ~/Library/Logs/DiagnosticReports 2>/dev/null | grep -i bloodcode; then cp ~/Library/Logs/DiagnosticReports/*loodcode* "$pictures/"; bad=1; fi
exec 9>&-
exit $bad
