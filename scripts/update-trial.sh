#!/usr/bin/env bash
# For a machine that nobody uses: installs the release before OLD..NEW from the tap, uses it, has
# Homebrew upgrade it, and looks whether all that was there is there.   update-trial.sh OLD NEW
set -euo pipefail
old=$1 new=$2
export HOMEBREW_NO_AUTO_UPDATE=1 HOMEBREW_NO_INSTALL_CLEANUP=1 HOMEBREW_NO_ENV_HINTS=1
step() { echo "== $*"; }
brew tap uhvesta/tap; brew trust uhvesta/tap 2>/dev/null || true
tap=$(brew --repository uhvesta/tap)
git -C "$tap" fetch -q --unshallow 2>/dev/null || true
git -C "$tap" fetch -q origin
main=$(git -C "$tap" rev-parse origin/HEAD 2>/dev/null || git -C "$tap" rev-parse HEAD)
was=$(git -C "$tap" log --format=%H -S"version \"$old\"" "$main" -- Formula/bloodcode.rb | tail -n 1)
step "Install $old"
git -C "$tap" checkout -q "$was"
brew install uhvesta/tap/bloodcode
[ "$(bloodcode --version)" = "bloodcode $old" ]

step "Use it"
work=$(mktemp -d); work=$(cd "$work" && pwd -P); cd "$work"; git init -q .
bloodcode setup
for s in "effort high" "background cheaphand" "review_look ycode" "langserve_problems all" "check_intents off" "details folded" "notify_command echo" "model m"; do
  # shellcheck disable=SC2086
  bloodcode config $s || echo "not in $old: $s"
done
bloodcode mcp add notes echo hello
mkdir -p kit/skills/sell && echo '{"name": "kit", "version": "1"}' > kit/plugin.json && printf -- '---\nname: sell\ndescription: d\n---\n' > kit/skills/sell/SKILL.md
bloodcode plugin add "$work/kit"
h=$HOME/.bloodcode; id=abc00000-0000-4000-8000-000000000000
mkdir -p "$h/hooks" "$h/skills/own" "$h/sessions/$id" .cheaphand/skills/theirs .cheaphand/hooks
echo '{"version": 1, "hooks": {}}' | tee "$h/hooks/a.json" > .cheaphand/hooks/a.json
printf -- '---\nname: own\ndescription: d\n---\n' > "$h/skills/own/SKILL.md"
printf -- '---\nname: theirs\ndescription: d\n---\n' > .cheaphand/skills/theirs/SKILL.md
echo '{"compact_at": "60%"}' > .cheaphand/config.json
echo "{\"cwd\": \"$work\", \"title\": \"Fix the tax\", \"model\": \"m\", \"used\": 1700000000000, \"created\": 1700000000000}" > "$h/sessions/$id/session.json"
: > "$h/sessions/$id/transcript.jsonl"
bloodcode skills --trust > /dev/null
cat > ask.py <<'X'
import json, os, socket, sys, time
s = socket.socket(socket.AF_UNIX); s.connect(os.path.expanduser("~/.bloodcode/server.sock")); f = s.makefile("rw")
def ask(n, method, **params):
    f.write(json.dumps({"jsonrpc": "2.0", "id": n, "method": method, "params": params}) + "\n"); f.flush()
    while True:
        a = json.loads(f.readline())
        if a.get("id") == n:
            if "error" in a: sys.exit(f"{method}: {a['error']}")
            return a["result"]
top = ask(1, "intents.add", title="Coupons at checkout", text="Done when:\n- A code takes money off")["session"]
ask(2, "intents.add", title="Refund a coupon", text="Done when:\n- It comes back", parent=top, due="2027-02-01")
X
bloodcode intents > /dev/null
python3 ask.py
look() {
  for what in "config" "mcp" "plugin" "skills" "sessions" "intents"; do echo "-- $what"; bloodcode $what 2>&1; done
  echo "-- hooks"; ls "$h/hooks" "$h/skills"; echo "-- file"; cat "$h/config.json"
}
look > before; cat before
grep -q theirs before; grep -q "Refund a coupon" before; grep -q "Fix the tax" before

step "Upgrade to $new, while the server of $old runs"
git -C "$tap" checkout -q "$main"
brew upgrade uhvesta/tap/bloodcode
[ "$(bloodcode --version)" = "bloodcode $new" ]
bloodcode setup
look > after
diff before after && echo "Nothing is different." || true
step "Without what may differ"
# The program's own name for its background, and the words about the variables of notify_command.
even() { sed -E 's/cheaphand/bloodcode/g; s/CHEAPHAND/BLOODCODE/g; s/[0-9]+ (second|minute)s? ago/now/; s/just now/now/' "$1"; }
# A newer release may have more, and nothing less.
if diff <(even before) <(even after) | grep "^<"; then echo "That is gone or another." >&2; exit 1; fi
grep -q theirs after
bloodcode doctor || true
bloodcode stop
step "All that was there is there"
