#!/usr/bin/env bash
# Updates uhvesta/homebrew-tap with bloodcode's formula and/or desktop cask and pushes to main.
#
#   KEY="$HOMEBREW_TAP_DEPLOY_KEY" scripts/push-tap.sh VERSION FOLDER_OR_SUMS [tap.py flags...]
#
# Uses TAP_REPO (default: git@github.com:uhvesta/homebrew-tap.git) and TAP_BRANCH (default: main).
set -euo pipefail

scripts=$(cd "$(dirname "$0")" && pwd)
version=${1:?missing VERSION}
place=${2:?missing FOLDER_OR_SUMS}
shift 2

tap_repo=${TAP_REPO:-git@github.com:uhvesta/homebrew-tap.git}
tap_branch=${TAP_BRANCH:-main}
key=${KEY:-${HOMEBREW_TAP_DEPLOY_KEY:-}}

work=$(mktemp -d "${RUNNER_TEMP:-/tmp}/push-tap.XXXXXX")
trap 'rm -rf "$work"' EXIT

if [[ "$tap_repo" == git@* || "$tap_repo" == ssh://* ]]; then
  if [ -z "$key" ]; then
    echo "::error::HOMEBREW_TAP_DEPLOY_KEY is not set; cannot push to $tap_repo." >&2
    exit 1
  fi
  ssh="$work/ssh"
  mkdir -p "$ssh"
  (umask 077 && printf '%s\n' "$key" > "$ssh/key")
  # Signed in via gh when available, as GitHub rate-limits unauthenticated meta requests.
  for wait in 5 15 30 0; do
    if command -v gh >/dev/null 2>&1 && [ -n "${GH_TOKEN:-}" ]; then
      gh api meta --jq '.ssh_keys[] | "github.com " + .' > "$ssh/known_hosts" && break
    else
      curl -fsSL https://api.github.com/meta | python3 -c 'import json, sys; print("\n".join("github.com " + k for k in json.load(sys.stdin)["ssh_keys"]))' > "$ssh/known_hosts" && break
    fi
    [ "$wait" = 0 ] && { echo "::error::Failed to fetch GitHub SSH host keys." >&2; exit 1; }
    sleep "$wait"
  done
  export GIT_SSH_COMMAND="ssh -i $ssh/key -o UserKnownHostsFile=$ssh/known_hosts -o StrictHostKeyChecking=yes"
fi

tap="$work/tap"
git clone --depth 1 --branch "$tap_branch" "$tap_repo" "$tap"

python3 "$scripts/tap.py" "$@" "$version" "$place" "$tap"

if command -v ruby >/dev/null 2>&1; then
  for rb in "$tap/Formula/bloodcode.rb" "$tap/Casks/bloodcode-desktop.rb"; do
    [ -f "$rb" ] && ruby -c "$rb" >/dev/null
  done
fi

cd "$tap"
git config user.name "github-actions[bot]"
git config user.email "41898282+github-actions[bot]@users.noreply.github.com"

to_add=()
for file in Formula/bloodcode.rb Casks/bloodcode-desktop.rb README.md; do
  [ -e "$file" ] && to_add+=("$file")
done
if [ "${#to_add[@]}" -eq 0 ]; then
  echo "Nothing to add to $tap_repo."
  exit 0
fi

git add -- "${to_add[@]}"
if git diff --cached --quiet; then
  echo "No changes to push to $tap_repo."
  exit 0
fi

changed=$(git diff --cached --name-only)
has_formula=false
has_cask=false
grep -qx 'Formula/bloodcode.rb' <<< "$changed" && has_formula=true
grep -qx 'Casks/bloodcode-desktop.rb' <<< "$changed" && has_cask=true

if [ "$has_formula" = true ] && [ "$has_cask" = true ]; then
  msg="bloodcode $version"
elif [ "$has_cask" = true ]; then
  msg="bloodcode-desktop $version"
elif [ "$has_formula" = true ]; then
  msg="bloodcode $version (cli)"
else
  msg="bloodcode $version"
fi

git commit -m "$msg"

# Other projects push to the tap as well, and may be first.
for wait in 1 5 15 30 0; do
  git push origin "HEAD:$tap_branch" && exit 0
  [ "$wait" = 0 ] && break
  sleep "$wait"
  git pull --rebase origin "$tap_branch"
done
exit 1
