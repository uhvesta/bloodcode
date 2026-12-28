#!/usr/bin/env bash
# Installs packed files with Homebrew, as a person would, over the release that is out and beside a
# folder of the Rust app, and starts the program with nobody signed in. A release is published only
# once this passes on Linux.
#
#   scripts/try-release.sh FOLDER VERSION          with Homebrew, from a tap of its own, bloodcode/try
#   scripts/try-release.sh FOLDER VERSION SYSTEM   without, from the archive for SYSTEM
#
# It installs bloodcode on this machine, and writes to ~/.bloodcode and ~/.cheaphand:
# it is for a machine that nobody uses. It publishes nothing.
set -euo pipefail
folder=$(cd "${1:?}" && pwd)
version=${2:?}
scripts=$(cd "$(dirname "$0")" && pwd)
export HOMEBREW_NO_AUTO_UPDATE=1 HOMEBREW_NO_INSTALL_CLEANUP=1 HOMEBREW_NO_ENV_HINTS=1
# Whoever is signed in here isn't: it takes a sign-in from any of these.
unset GH_TOKEN GITHUB_TOKEN COPILOT_GITHUB_TOKEN BLOODCODE_HOME CHEAPHAND_HOME

step() { echo "== $*"; }

step "What is in the archives"
names=$(mktemp)
for file in "$folder"/bloodcode-"$version"-*.tar.gz; do
  tar -tzf "$file" > "$names"
  for paper in LICENSE THIRD-PARTY-NOTICES.md LICENSES-OF-BLOOD.txt LICENSE-APACHE.txt; do
    grep -q "/$paper\$" "$names" || { echo "$(basename "$file") has no $paper." >&2; exit 1; }
  done
  # Each grammar that code has its colors from, and its license.
  [ "$(grep -cE '/grammars/[a-z]+\.(so|dylib)$' "$names")" = 16 ]
  [ "$(grep -cE '/grammars/licenses/[a-z-]+$' "$names")" = 15 ]
done

home=$(mktemp -d)
if [ -z "${3:-}" ]; then
  step "Install the one that is out, and use it"
  brew tap uhvesta/tap
  brew trust uhvesta/tap 2>/dev/null || true
  brew install uhvesta/tap/bloodcode
  bloodcode --version
  used=$home/used
  export BLOODCODE_HOME=$used BLOODCODE_NEIGHBOUR=-
  bloodcode setup
  bloodcode config effort high
  bloodcode config background bloodcode || bloodcode config background cheaphand
  bloodcode mcp add notes echo hello
  id=abc00000-0000-4000-8000-000000000000
  mkdir -p "$used/sessions/$id" "$used/hooks" "$used/skills/own"
  echo '{"cwd": "'"$PWD"'", "title": "Fix the tax", "model": "m", "used": 1700000000000, "created": 1700000000000}' > "$used/sessions/$id/session.json"
  : > "$used/sessions/$id/transcript.jsonl"
  echo '{"version": 1, "hooks": {}}' > "$used/hooks/a.json"
  printf -- '---\nname: own\ndescription: d\n---\n' > "$used/skills/own/SKILL.md"
  bloodcode sessions | grep -q "Fix the tax"
  before=$(cat "$used/config.json"; ls -R "$used/sessions" "$used/hooks" "$used/skills")
  bloodcode stop || true
  brew uninstall uhvesta/tap/bloodcode

  step "Install this one"
  brew tap-new --no-git bloodcode/try > /dev/null
  tap=$(brew --repository bloodcode/try)
  python3 "$scripts/tap.py" "$version" "$folder" "$tap" "file://$folder"
  brew trust bloodcode/try 2>/dev/null || true
  # It takes programs that Homebrew builds from source on an Intel Mac, which takes half an hour.
  if [ "$(uname)" = Linux ]; then brew style bloodcode/try; fi
  brew install bloodcode/try/bloodcode
  brew test bloodcode/try/bloodcode

  step "All that was there is there"
  [ "$(bloodcode --version)" = "bloodcode $version" ]
  bloodcode config effort | grep -q high
  bloodcode config background | grep -q bloodcode
  bloodcode mcp | grep -q notes
  bloodcode sessions | tee "$home/sessions"
  grep -q "Fix the tax" "$home/sessions"
  bloodcode setup
  [ "$(cat "$used/config.json"; ls -R "$used/sessions" "$used/hooks" "$used/skills")" = "$before" ]
  bloodcode stop || true
  unset BLOODCODE_HOME BLOODCODE_NEIGHBOUR
else
  step "Unpack it"
  tar -xzf "$folder/bloodcode-$version-$3.tar.gz" -C "$home" --strip-components=1
  PATH=$home:$PATH
fi
[ "$(bloodcode --version)" = "bloodcode $version" ]
export GH_CONFIG_DIR="$home/gh"

step "Set it up alone, without npm"
BLOODCODE_NEIGHBOUR=- BLOODCODE_HOME="$home/alone" PATH="$(dirname "$(command -v bloodcode)"):/usr/bin:/bin" bloodcode setup

if [ -z "${3:-}" ]; then
  step "Set it up beside a folder of the Rust app, which stays as it was"
  # That app had the same files in it.
  rust() { BLOODCODE_HOME=$HOME/.cheaphand BLOODCODE_NEIGHBOUR=- bloodcode "$@"; }
  rust setup
  rust config effort high
  (rust serve > "$home/rust" 2>&1 &)
  sums() { find ~/.cheaphand -type f ! -name '*.log' ! -path '*/runtime/*' -exec cksum {} + | sort; }
  sleep 2
  before=$(sums)
  bloodcode setup | tee "$home/setup"
  bloodcode config effort | grep -q high
  # Its files are the same on the disk, and take no room.
  if [ "$(uname)" = Linux ]; then [ -n "$(find ~/.bloodcode/runtime -name copilot-runtime -links +1)" ]; fi
  "$scripts/opens.py" 60 "No GitHub sign-in was found" bloodcode
  bloodcode stop
  # That stopped its own server alone, and wrote nothing there.
  rust stop 2>&1 | tee "$home/stopped"
  if grep -q "no server" "$home/stopped"; then exit 1; fi
  [ "$(sums)" = "$before" ]
else
  bloodcode setup
  "$scripts/opens.py" 60 "No GitHub sign-in was found" bloodcode
  bloodcode stop
fi

step "Look for what is missing"
bloodcode doctor | tee "$home/doctor" || true
# The sign-in, and nothing else.
[ "$(grep -c '^  FIX ' "$home/doctor")" = 1 ]
grep -q 'FIX .*no GitHub sign-in' "$home/doctor"
grep -q '~/.bloodcode/config.json' "$home/doctor"
grep -q 'ok .*colors of code: [0-9]* languages' "$home/doctor"

step "Ask it something"
if bloodcode -p hello > "$home/answer" 2>&1; then
  echo "It answered with nobody signed in." >&2
  exit 1
fi
cat "$home/answer"
grep -q "not signed in" "$home/answer"
if grep -q "blood trap" "$home/answer"; then exit 1; fi
bloodcode stop || true
step "bloodcode $version installs and starts"
