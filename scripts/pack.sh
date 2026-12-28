#!/usr/bin/env bash
# Builds what a release has for some systems and packs it into dist/:
#
#   scripts/pack.sh VERSION linux    bloodcode for Linux on x86-64 and arm64, on Linux on x86-64.
#                                    For arm64 it takes gcc-aarch64-linux-gnu
#                                    with its headers in /usr/include, as release.yml has them
#   scripts/pack.sh VERSION macos    bloodcode for both kinds of Mac, and Bloodcode.app for both, on
#                                    a Mac with Apple silicon
#
# Blood's compiler runs on these two systems alone, and builds for the other kind of each. The source
# is laid out in build/bloodcode, with VERSION in it. It publishes nothing.
set -euo pipefail
cd "$(dirname "$0")/.."
version=${1:?} what=${2:?}
dist=$PWD/dist source=$PWD/build/bloodcode
# Whatever processor there is: by itself it takes one with AVX2.
export BLOOD_CPU=generic
rm -rf "$source"
mkdir -p "$dist" "$source"
git ls-files -z | COPYFILE_DISABLE=1 tar --null -T - -cf - | tar -xf - -C "$source"
says='pub const VERSION: str = '
sed "s/^$says\".*\"\$/$says\"$version\"/" protocol/protocol.blood > "$source/protocol/protocol.blood"
if [ "$(grep "^$says" "$source/protocol/protocol.blood")" != "$says\"$version\"" ]; then
  echo "pack: protocol/protocol.blood doesn't say the version as it did." >&2
  exit 1
fi
toolchain=$(dirname "$(realpath "$(command -v blood)")")

scripts/colors.sh both

# pack SYSTEM PROGRAM GRAMMARS: the program with the grammars and papers that go with it.
pack() {
  local name=bloodcode-$version-$1
  rm -rf "${dist:?}/$name"
  mkdir -p "$dist/$name"
  install -m 755 "$2" "$dist/$name/bloodcode"
  cp -R "$3" "$dist/$name/grammars"
  rm -f "$dist/$name/grammars/made"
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
    pack linux_x86_64 "$source/dist/x64" build/grammars
    pack linux_arm64 "$source/dist/arm64" build/grammars-arm64
    ;;
  macos)
    mkdir -p "$source/build"
    cp -R build/grammars "$source/build/grammars"
    (cd "$source" && scripts/mac-app.sh both)
    papers "$source/dist/Bloodcode.app/Contents/Resources"
    codesign --force --sign - "$source/dist/Bloodcode.app"
    codesign --verify --deep --strict "$source/dist/Bloodcode.app"
    for kind in arm64 x86_64; do
      cp -R build/grammars "$source/dist/grammars-$kind"
      for one in "$source/dist/grammars-$kind"/*.dylib; do
        lipo -thin $kind "$one" -output "$one.thin"
        mv "$one.thin" "$one"
        codesign --force --sign - "$one"
      done
    done
    pack macos_arm64 "$source/dist/arm64/bloodcode" "$source/dist/grammars-arm64"
    pack macos_x86_64 "$source/dist/x64/bloodcode" "$source/dist/grammars-x86_64"
    rm -f "$dist/bloodcode-desktop-$version-macos.zip"
    ditto -c -k --keepParent "$source/dist/Bloodcode.app" "$dist/bloodcode-desktop-$version-macos.zip"
    ls -l "$dist/bloodcode-desktop-$version-macos.zip"
    ;;
  *) echo "There is no $what." >&2; exit 2 ;;
esac
