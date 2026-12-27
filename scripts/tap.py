#!/usr/bin/env python3
"""Writes the Homebrew formula of bloodcode, the cask of its desktop app and its part of the tap's README.

usage: scripts/tap.py VERSION FOLDER_OR_SUMS TAP [URL]

FOLDER_OR_SUMS is the folder with the release's archives, or its SHA256SUMS. TAP is a checkout of
uhvesta/homebrew-tap, or any folder. URL is where the archives are, and that of the release on
GitHub unless it is given: a file:// one tries them before there is a release. The README, where TAP has
one, gets a section on bloodcode if it has none yet, and is left alone otherwise. It publishes nothing.
"""

import hashlib
import re
import sys
from pathlib import Path

REPOSITORY = "https://github.com/uhvesta/bloodcode"

FORMULA = """\
class Bloodcode < Formula
  desc "Blood version of the cheaphand coding agent for the terminal"
  homepage "@HOME@"
  version "@VERSION@"
  license "MIT"

  on_macos do
    depends_on macos: :sequoia

    on_arm do
      url "@URL@/bloodcode-@VERSION@-macos_arm64.tar.gz"
      sha256 "@macos_arm64@"
    end

    on_intel do
      url "@URL@/bloodcode-@VERSION@-macos_x86_64.tar.gz"
      sha256 "@macos_x86_64@"
    end
  end

  on_linux do
    on_arm do
      url "@URL@/bloodcode-@VERSION@-linux_arm64.tar.gz"
      sha256 "@linux_arm64@"
    end

    on_intel do
      url "@URL@/bloodcode-@VERSION@-linux_x86_64.tar.gz"
      sha256 "@linux_x86_64@"
    end
  end

  def install
    bin.install "bloodcode"
    prefix.install "LICENSE-APACHE.txt", "LICENSES-OF-BLOOD.txt", "THIRD-PARTY-NOTICES.md"
    generate_completions_from_executable(bin/"bloodcode", "completions")
  end

  def caveats
    <<~EOS
      It keeps what it has in ~/.bloodcode, beside the Rust app's ~/.cheaphand. If you have that one,
      the first start takes over its settings and its Copilot runtime, and changes nothing there.
      Otherwise it offers to fetch the runtime (about 250 MB).
      After an upgrade, run:
        bloodcode setup
    EOS
  end

  test do
    assert_match "bloodcode #{version}", shell_output("#{bin}/bloodcode --version")
  end
end
"""

CASK = """\
cask "bloodcode-desktop" do
  version "@VERSION@"
  sha256 "@app@"

  url "@CASK_URL@/bloodcode-desktop-#{version}-macos.zip"
  name "Bloodcode"
  desc "Desktop app of bloodcode, the Blood version of cheaphand"
  homepage "@HOME@"

  depends_on macos: :sequoia

  app "Bloodcode.app"

  # The app is signed by no developer that Apple knows, so macOS would refuse to open it from a
  # download until the quarantine mark comes off.
  postflight_steps do
    run "/usr/bin/xattr", args: ["-dr", "com.apple.quarantine", "{{appdir}}/Bloodcode.app"]
  end

  caveats <<~EOS
    It keeps what it has in ~/.bloodcode, beside the Rust app's ~/.cheaphand. If you have that one,
    the first start takes over its settings and its Copilot runtime, and changes nothing there.
    Otherwise it offers to fetch the runtime (about 250 MB).
  EOS
end
"""


README = """\
## bloodcode

[bloodcode](https://github.com/uhvesta/bloodcode) is cheaphand written again in [Blood](https://github.com/anomalyco/blood). It has versions of its own, and lives beside cheaphand: another command, another app and a folder of its own, `~/.bloodcode`.

- **`bloodcode`** (formula, macOS 15 or later and Linux): the program for the terminal.
- **`bloodcode-desktop`** (cask, macOS 15 or later): the desktop app, Bloodcode, for Apple silicon and Intel.

```sh
brew install uhvesta/tap/bloodcode                  # the terminal
brew install --cask uhvesta/tap/bloodcode-desktop   # the desktop app
```

If cheaphand is there, the first start takes over its settings and its Copilot runtime. Its sessions are listed too, and going on with one makes a copy. Nothing in `~/.cheaphand` is changed.

"""


def sum_of(place: Path, name: str) -> str:
    if place.is_dir():
        return hashlib.sha256((place / name).read_bytes()).hexdigest()
    for line in place.read_text().splitlines():
        digest, _, file = line.partition(" ")
        if file.lstrip(" *") == name:
            return digest
    sys.exit(f"{name} isn't in {place}")


def main() -> None:
    if len(sys.argv) not in (4, 5):
        sys.exit(__doc__)
    version, place, tap = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        sys.exit(f"{version} is no version")
    release = f"{REPOSITORY}/releases/download/v"
    here = sys.argv[4].rstrip("/") if len(sys.argv) == 5 else ""
    fills = {
        "HOME": REPOSITORY,
        "VERSION": version,
        "URL": here or release + version,
        "CASK_URL": here or release + "#{version}",
        "app": sum_of(place, f"bloodcode-desktop-{version}-macos.zip"),
    }
    for system in ("macos_arm64", "macos_x86_64", "linux_arm64", "linux_x86_64"):
        fills[system] = sum_of(place, f"bloodcode-{version}-{system}.tar.gz")
    for file, text in (
        ("Formula/bloodcode.rb", FORMULA),
        ("Casks/bloodcode-desktop.rb", CASK),
    ):
        for key, value in fills.items():
            text = text.replace(f"@{key}@", value)
        (tap / file).parent.mkdir(parents=True, exist_ok=True)
        (tap / file).write_text(text)
        print(f"{tap / file}: {version}")
    readme = tap / "README.md"
    if readme.exists() and "\n## bloodcode\n" not in (text := readme.read_text()):
        head, end, tail = text.partition("\n## License\n")
        readme.write_text(f"{head.rstrip()}\n\n{README.rstrip()}\n{end}{tail}")
        print(f"{readme}: a section on bloodcode")


main()
