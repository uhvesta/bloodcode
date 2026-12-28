#!/usr/bin/env bash
# Installs packed files with Homebrew, as a person would, and starts the program with nobody signed
# in, beside the Rust app. A release is published only once this passes on Linux.
#
#   scripts/try-release.sh FOLDER VERSION          with Homebrew, from a tap of its own, bloodcode/try
#   scripts/try-release.sh FOLDER VERSION SYSTEM   without, from the archive for SYSTEM
#
# It installs bloodcode and bloodcode on this machine, and writes to ~/.bloodcode and ~/.bloodcode:
# it is for a machine that nobody uses. It publishes nothing.
set -euo pipefail
folder=$(cd "${1:?}" && pwd)
version=${2:?}
scripts=$(cd "$(dirname "$0")" && pwd)
export HOMEBREW_NO_AUTO_UPDATE=1 HOMEBREW_NO_INSTALL_CLEANUP=1 HOMEBREW_NO_ENV_HINTS=1
# Whoever is signed in here isn't: it takes a sign-in from any of these.
unset GH_TOKEN GITHUB_TOKEN COPILOT_GITHUB_TOKEN BLOODCODE_HOME BLOODCODE_HOME

step() { echo "== $*"; }

step "What is in the archives"
names=$(mktemp)
for file in "$folder"/bloodcode-"$version"-*.tar.gz; do
  tar -tzf "$file" > "$names"
  for paper in LICENSE THIRD-PARTY-NOTICES.md LICENSES-OF-BLOOD.txt LICENSE-APACHE.txt; do
    grep -q "/$paper\$" "$names" || { echo "$(basename "$file") has no $paper." >&2; exit 1; }
  done
done

home=$(mktemp -d)
if [ -z "${3:-}" ]; then
  step "Install it, beside the Rust app"
  brew tap uhvesta/tap
  brew trust uhvesta/tap 2>/dev/null || true
  brew install uhvesta/tap/bloodcode
  rust=$(bloodcode --version)
  brew tap-new --no-git bloodcode/try > /dev/null
  tap=$(brew --repository bloodcode/try)
  python3 "$scripts/tap.py" "$version" "$folder" "$tap" "file://$folder"
  brew trust bloodcode/try 2>/dev/null || true
  # It takes programs that Homebrew builds from source on an Intel Mac, which takes half an hour.
  if [ "$(uname)" = Linux ]; then brew style bloodcode/try; fi
  brew install bloodcode/try/bloodcode
  brew test bloodcode/try/bloodcode
  [ "$(bloodcode --version)" = "$rust" ]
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
  step "Set it up beside the Rust app, which goes on as it was"
  bloodcode setup
  bloodcode config effort high
  (bloodcode serve > "$home/rust" 2>&1 &)
  sums() { find ~/.bloodcode -type f ! -name '*.log' ! -path '*/runtime/*' -exec cksum {} + | sort; }
  sleep 2
  before=$(sums)
  bloodcode setup | tee "$home/setup"
  bloodcode config effort | grep -q high
  # Its files are the same on the disk, and take no room.
  if [ "$(uname)" = Linux ]; then [ -n "$(find ~/.bloodcode/runtime -name copilot-runtime -links +1)" ]; fi
  "$scripts/opens.py" 60 "No GitHub sign-in was found" bloodcode
  bloodcode stop
  # That stopped its own server alone, and wrote nothing there.
  bloodcode stop 2>&1 | tee "$home/stopped"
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
