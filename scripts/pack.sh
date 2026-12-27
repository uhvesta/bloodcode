#!/usr/bin/env bash
# Builds what a release has for some systems and packs it into dist/, by the name that is installed:
#
#   scripts/pack.sh VERSION linux    bloodcode for Linux on x86-64 and arm64, on Linux on x86-64.
#                                    For arm64 it takes gcc-aarch64-linux-gnu
#   scripts/pack.sh VERSION macos    bloodcode for both kinds of Mac, and Bloodcode.app for both, on
#                                    a Mac with Apple silicon
#
# Blood's compiler runs on these two systems alone, and builds for the other kind of each. The source
# is laid out in build/bloodcode, see scripts/brand.py. It publishes nothing.
set -euo pipefail
cd "$(dirname "$0")/.."
version=${1:?} what=${2:?}
dist=$PWD/dist source=$PWD/build/bloodcode
# Whatever processor there is: by itself it takes one with AVX2.
export BLOOD_CPU=generic
rm -rf "$source"
mkdir -p "$dist"
scripts/brand.py "$source" "$version"
toolchain=$(dirname "$(realpath "$(command -v blood)")")

# pack SYSTEM PROGRAM: the program with the papers that go with it.
pack() {
  local name=bloodcode-$version-$1
  rm -rf "${dist:?}/$name"
  mkdir -p "$dist/$name"
  install -m 755 "$2" "$dist/$name/bloodcode"
  papers "$dist/$name"
  tar -czf "$dist/$name.tar.gz" -C "$dist" "$name"
  ls -l "$dist/$name.tar.gz"
}

papers() {
  cp LICENSE THIRD-PARTY-NOTICES.md "$1/"
  cp review/LICENSE-APACHE "$1/LICENSE-APACHE.txt"
  # What is built has parts of Blood's own library in it.
  { cat "$toolchain/LICENSE"; echo; cat "$toolchain/THIRD-PARTY-NOTICES.md"; echo; cat "$toolchain/UNICODE-LICENSE.txt"; } > "$1/LICENSES-OF-BLOOD.txt"
}

build() { (cd "$source" && blood build "$@"); }

case $what in
  linux)
    build cli.main --release --target linux-x64 -o "$source/dist/x64"
    build cli.main --release --target linux-arm64 -o "$source/dist/arm64"
    pack linux_x86_64 "$source/dist/x64"
    pack linux_arm64 "$source/dist/arm64"
    ;;
  macos)
    (cd "$source" && scripts/mac-app.sh both)
    papers "$source/dist/Bloodcode.app/Contents/Resources"
    codesign --force --sign - "$source/dist/Bloodcode.app"
    codesign --verify --deep --strict "$source/dist/Bloodcode.app"
    pack macos_arm64 "$source/dist/arm64/bloodcode"
    pack macos_x86_64 "$source/dist/x64/bloodcode"
    rm -f "$dist/bloodcode-desktop-$version-macos.zip"
    ditto -c -k --keepParent "$source/dist/Bloodcode.app" "$dist/bloodcode-desktop-$version-macos.zip"
    ls -l "$dist/bloodcode-desktop-$version-macos.zip"
    ;;
  *) echo "There is no $what." >&2; exit 2 ;;
esac
