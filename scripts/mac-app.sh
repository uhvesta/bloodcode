#!/usr/bin/env bash
# Builds dist/CheapHand.app on a Mac with Apple silicon, with the program `cheaphand` in it, and a
# .zip of it. It is signed ad hoc: Apple silicon runs nothing unsigned, but no developer that Apple
# knows vouches for it. It publishes nothing.
#
#   scripts/mac-app.sh
set -euo pipefail
cd "$(dirname "$0")/.."
[ "$(uname -sm)" = "Darwin arm64" ] || { echo "This takes a Mac with Apple silicon." >&2; exit 2; }

version=$(sed -n 's/^pub const VERSION: str = "\(.*\)"$/\1/p' protocol/protocol.blood)
app=$PWD/dist/CheapHand.app
rm -rf "$app"
mkdir -p "$app/Contents/MacOS" "$app/Contents/Resources"
blood build window --release -o "$app/Contents/MacOS/cheaphand-desktop"
blood build cli.main --release -o "$app/Contents/MacOS/cheaphand"
cp -R boxes/fonts "$app/Contents/Resources/fonts"
cp window/bundle/icon.icns README.md LICENSE THIRD-PARTY-NOTICES.md "$app/Contents/Resources/"
mv "$app/Contents/Resources/fonts/OFL.txt" "$app/Contents/Resources/LICENSE-OF-FONTS.txt"

# The oldest macOS that the compiler built for. awk reads to the end, or otool would fail on the closed pipe.
oldest=$(otool -l "$app/Contents/MacOS/cheaphand-desktop" | awk '$1 == "minos" && !seen { print $2; seen = 1 }')
sed -e "s/VERSION/${version:?no version}/" -e "s/MINIMUM/${oldest:?no oldest macOS in the program}/" window/bundle/Info.plist > "$app/Contents/Info.plist"
plutil -lint "$app/Contents/Info.plist"

codesign --force --sign - "$app/Contents/MacOS/cheaphand"
codesign --force --sign - "$app"
codesign --verify --deep --strict "$app"
zip=dist/cheaphand-desktop-$version-macos_arm64.zip
rm -f "$zip"
ditto -c -k --keepParent "$app" "$zip"
ls -l "$zip"
