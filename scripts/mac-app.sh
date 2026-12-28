#!/usr/bin/env bash
# Builds dist/Bloodcode.app on a Mac with Apple silicon, with the program `bloodcode` in it, and a
# .zip of it. It is signed ad hoc: Apple silicon runs nothing unsigned, but no developer that Apple
# knows vouches for it. It publishes nothing.
#
#   scripts/mac-app.sh          for this Mac
#   scripts/mac-app.sh both     for those with an Intel processor too
set -euo pipefail
cd "$(dirname "$0")/.."
[ "$(uname -sm)" = "Darwin arm64" ] || { echo "This takes a Mac with Apple silicon." >&2; exit 2; }
kinds=arm64
[ "${1:-}" = both ] && kinds="arm64 x64"

version=$(sed -n 's/^pub const VERSION: str = "\(.*\)"$/\1/p' protocol/protocol.blood)
app=$PWD/dist/Bloodcode.app
rm -rf "$app"
mkdir -p "$app/Contents/MacOS" "$app/Contents/Resources"
for kind in $kinds; do
  # In Blood 0.0.23 every place that may trap says how far off the name of its function is, which the
  # format of Intel Macs has no words for between two parts of a program. So a trap there says only
  # what went wrong, and not where.
  how="--release"
  [ "$kind" = x64 ] && how="--release --strip-blame"
  mkdir -p "dist/$kind"
  # shellcheck disable=SC2086 # They are several.
  blood build window $how --target "macos-$kind" -o "$PWD/dist/$kind/bloodcode-desktop"
  # shellcheck disable=SC2086
  blood build cli.main $how --target "macos-$kind" -o "$PWD/dist/$kind/bloodcode"
  codesign --force --sign - "dist/$kind/bloodcode"
done
for program in bloodcode bloodcode-desktop; do
  # shellcheck disable=SC2046 # They are names without spaces.
  lipo -create -output "$app/Contents/MacOS/$program" $(for kind in $kinds; do echo "dist/$kind/$program"; done)
done
# One that pack.sh made is taken as it is.
[ -d build/grammars ] || scripts/colors.sh "$([ "$kinds" = arm64 ] && echo this || echo both)"
cp -R build/grammars "$app/Contents/Resources/grammars"
rm -f "$app/Contents/Resources/grammars/made"
cp -R boxes/fonts "$app/Contents/Resources/fonts"
cp window/bundle/icon.icns README.md LICENSE THIRD-PARTY-NOTICES.md "$app/Contents/Resources/"
mv "$app/Contents/Resources/fonts/OFL.txt" "$app/Contents/Resources/LICENSE-OF-FONTS.txt"

# The oldest macOS that the compiler built for. awk reads to the end, or otool would fail on the closed pipe.
oldest=$(otool -l "dist/arm64/bloodcode-desktop" | awk '$1 == "minos" && !seen { print $2; seen = 1 }')
sed -e "s/VERSION/${version:?no version}/" -e "s/MINIMUM/${oldest:?no oldest macOS in the program}/" window/bundle/Info.plist > "$app/Contents/Info.plist"
plutil -lint "$app/Contents/Info.plist"

codesign --force --sign - "$app/Contents/MacOS/bloodcode"
codesign --force --sign - "$app"
codesign --verify --deep --strict "$app"
zip=dist/bloodcode-desktop-$version-macos_$([ "$kinds" = arm64 ] && echo arm64 || echo both).zip
rm -f "$zip"
ditto -c -k --keepParent "$app" "$zip"
ls -l "$zip"
