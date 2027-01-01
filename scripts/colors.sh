#!/usr/bin/env bash
# Builds the grammars that code has its colors from into build/grammars, with their licenses. They are
# those of ycode, whose highlighter this has: its own script builds them, at the commit in package.lock.
#
#   scripts/colors.sh          for this machine
#   scripts/colors.sh both     for both kinds of processor: on a Mac each is for both, and Linux on
#                              x86-64 has those for arm64 in build/grammars-arm64, which takes
#                              gcc-aarch64-linux-gnu
#
# Needs git, curl, patch, npx and a C compiler. It does nothing if they are built already.
set -euo pipefail
cd "$(dirname "$0")/.."
kinds=${1:-this}
url=$(grep -oE '"[a-z]+://[^"]*/ycode(\.git)?"' package.lock | sort -u | tr -d '"')
rev=$(grep -A2 "\"$url\"" package.lock | sed -n 's/.*commit: "\([0-9a-f]*\)".*/\1/p' | sort -u)
[ "$(wc -w <<< "$rev")" -eq 1 ] || { echo "package.lock doesn't name one commit of ycode." >&2; exit 1; }
out=$PWD/build/grammars also=$PWD/build/grammars-arm64
key="$rev $kinds $(git hash-object scripts/colors.sh)"
if [ "$(cat "$out/made" 2>/dev/null)" = "$key" ]; then exit 0; fi

work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
git init -q "$work/ycode"
git -C "$work/ycode" fetch -q --depth 1 "$url" "$rev"
git -C "$work/ycode" checkout -q FETCH_HEAD

# The compiler that ycode's script is to use.
{
  echo '#!/usr/bin/env bash'
  if [ "$(uname)" = Darwin ]; then
    # A bundle and no library, so that Homebrew has no name in it to change, which it may lack the room for.
    echo 'args=(); for a in "$@"; do [ "$a" = -shared ] && a=-bundle; args+=("$a"); done'
    echo "exec cc -mmacosx-version-min=15.0 $([ "$kinds" = both ] && echo '-arch arm64 -arch x86_64') \"\${args[@]}\""
  else
    echo 'cc "$@" || exit 1'
    if [ "$kinds" = both ]; then
      mkdir -p "$work/arm64"
      echo "args=(); for a in \"\$@\"; do case \$a in */resources/grammars/*.so) a=$work/arm64/\${a##*/} ;; esac; args+=(\"\$a\"); done"
      echo 'exec aarch64-linux-gnu-gcc "${args[@]}"'
    fi
  fi
} > "$work/cc"
chmod +x "$work/cc"
CC=$work/cc "$work/ycode/scripts/grammars.sh"

made=$work/ycode/resources/grammars
if [ "$(uname)" = Darwin ]; then codesign --force --sign - "$made"/*.dylib; fi
rm -rf "$out" "$also"
mkdir -p "$(dirname "$out")"
cp -R "$made" "$out"
if [ -d "$work/arm64" ]; then cp -R "$work/arm64" "$also"; cp -R "$out/licenses" "$also/"; fi
echo "$key" > "$out/made"
du -sh "$out"
