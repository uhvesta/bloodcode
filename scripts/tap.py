#!/usr/bin/env python3
"""Writes the Homebrew formula of bloodcode, the cask of its desktop app and its part of the tap's README.

usage: scripts/tap.py [--tag TAG] [--partial] [--no-downgrade] [--allow-same-version] VERSION FOLDER_OR_SUMS TAP [URL]

FOLDER_OR_SUMS is the folder with the release's archives, or its SHA256SUMS. TAP is a checkout of
uhvesta/homebrew-tap, or any folder. URL is where the archives are, and that of the release on
GitHub unless it is given: a file:// one tries them before there is a release. The README, where TAP has
one, gets a section on bloodcode if it has none yet, and is left alone otherwise. It publishes nothing.

With --partial, updates whichever component(s) are complete in FOLDER_OR_SUMS (the CLI formula when
all four tarballs are present, the desktop cask when the macOS zip is present, or both). With
--no-downgrade, each file is skipped if the tap already has the same or a newer version (or strictly
newer when --allow-same-version is set).
"""

import argparse
import hashlib
import re
import sys
from pathlib import Path

REPOSITORY = "https://github.com/uhvesta/bloodcode"
CLI_SYSTEMS = ("macos_arm64", "macos_x86_64", "linux_arm64", "linux_x86_64")
DESKTOP_VARIANTS = (
    ("bloodcode-desktop-{version}-macos.zip", "bloodcode-desktop-#{version}-macos.zip", ""),
    ("bloodcode-desktop-{version}-macos_both.zip", "bloodcode-desktop-#{version}-macos_both.zip", ""),
    (
        "bloodcode-desktop-{version}-macos_arm64.zip",
        "bloodcode-desktop-#{version}-macos_arm64.zip",
        "  depends_on arch: :arm64\n",
    ),
)

FORMULA = """\
class Bloodcode < Formula
  desc "Lean coding agent for the terminal, written in Blood"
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
    pkgshare.install "grammars"
    prefix.install "LICENSE-APACHE.txt", "LICENSES-OF-BLOOD.txt", "THIRD-PARTY-NOTICES.md"
    generate_completions_from_executable(bin/"bloodcode", "completions")
  end

  def caveats
    <<~EOS
      It keeps what it has in ~/.bloodcode. If you have the Rust app it was ported from, cheaphand,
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

  url "@CASK_URL@/@CASK_FILE@"
  name "Bloodcode"
  desc "Desktop app of the coding agent bloodcode, written in Blood"
  homepage "@HOME@"

@CASK_ARCH@  depends_on macos: :sequoia

  app "Bloodcode.app"

  # The app is signed by no developer that Apple knows, so macOS would refuse to open it from a
  # download until the quarantine mark comes off.
  postflight_steps do
    run "/usr/bin/xattr", args: ["-dr", "com.apple.quarantine", "{{appdir}}/Bloodcode.app"]
  end

  caveats <<~EOS
    It keeps what it has in ~/.bloodcode. If you have the Rust app it was ported from, cheaphand,
    the first start takes over its settings and its Copilot runtime, and changes nothing there.
    Otherwise it offers to fetch the runtime (about 250 MB).
  EOS
end
"""


README = """\
## bloodcode

[bloodcode](https://github.com/uhvesta/bloodcode) is a lean coding agent, written in [Blood](https://github.com/anomalyco/blood). It was ported from cheaphand and has versions, a command, an app and a folder of its own, `~/.bloodcode`.

- **`bloodcode`** (formula, macOS 15 or later and Linux): the program for the terminal.
- **`bloodcode-desktop`** (cask, macOS 15 or later): the desktop app, Bloodcode, for Apple silicon and Intel.

```sh
brew install uhvesta/tap/bloodcode                  # the terminal
brew install --cask uhvesta/tap/bloodcode-desktop   # the desktop app
```

If cheaphand is there, the first start takes over its settings and its Copilot runtime. Its sessions are listed too, and going on with one makes a copy. Nothing in `~/.cheaphand` is changed.

"""


def find_sum(place: Path, name: str) -> str | None:
    if place.is_dir():
        target = place / name
        if not target.is_file():
            return None
        return hashlib.sha256(target.read_bytes()).hexdigest()
    for line in place.read_text().splitlines():
        digest, _, file = line.partition(" ")
        if file.lstrip(" *") == name and re.fullmatch(r"[0-9a-fA-F]{64}", digest):
            return digest.lower()
    return None


def parse_version(text: str) -> tuple[int, int, int]:
    parts = text.split(".")
    return (int(parts[0]), int(parts[1]), int(parts[2]))


def existing_version(path: Path) -> str | None:
    if not path.is_file():
        return None
    match = re.search(r'^  version "(\d+\.\d+\.\d+)"$', path.read_text(), re.M)
    return match.group(1) if match else None


def should_write(path: Path, version: str, no_downgrade: bool, allow_same: bool) -> bool:
    if not no_downgrade:
        return True
    had = existing_version(path)
    if had is None:
        return True
    cur, new = parse_version(had), parse_version(version)
    if new < cur:
        print(f"{path}: already at {had} (> {version}); skipping")
        return False
    if new == cur and not allow_same:
        print(f"{path}: already at {had}; skipping")
        return False
    return True


def render(template: str, fills: dict[str, str]) -> str:
    text = template
    for key, value in fills.items():
        text = text.replace(f"@{key}@", value)
    return text


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("version", help="Semantic version (X.Y.Z)")
    parser.add_argument("place", type=Path, help="Folder with release archives or SHA256SUMS file")
    parser.add_argument("tap", type=Path, help="Checkout of uhvesta/homebrew-tap or target folder")
    parser.add_argument("url", nargs="?", default="", help="Override base URL for archives")
    parser.add_argument("--tag", default="", help="Release tag for download URLs (default: vVERSION)")
    parser.add_argument("--partial", action="store_true", help="Update CLI and/or desktop app based on available assets")
    parser.add_argument("--no-downgrade", action="store_true", help="Skip updating a file if the tap already has the same or a newer version")
    parser.add_argument("--allow-same-version", action="store_true", help="With --no-downgrade, allow rewriting a file at the same version")
    args = parser.parse_args()

    version = args.version
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        sys.exit(f"{version} is no version")

    tag = args.tag or f"v{version}"
    here = args.url.rstrip("/")
    release_base = f"{REPOSITORY}/releases/download/"
    formula_url = here or f"{release_base}{tag}"
    if here:
        cask_url = here
    elif tag.endswith(version):
        cask_url = f"{release_base}{tag[:-len(version)]}#{{version}}"
    else:
        cask_url = f"{release_base}{tag}"

    cli_sums = {system: find_sum(args.place, f"bloodcode-{version}-{system}.tar.gz") for system in CLI_SYSTEMS}
    missing_cli = [system for system, digest in cli_sums.items() if digest is None]

    desktop_sum = None
    cask_file = "bloodcode-desktop-#{version}-macos.zip"
    cask_arch = ""
    for pattern, template_name, arch_line in DESKTOP_VARIANTS:
        candidate = pattern.format(version=version)
        digest = find_sum(args.place, candidate)
        if digest is not None:
            desktop_sum = digest
            cask_file = template_name
            cask_arch = arch_line
            break

    if not args.partial:
        if desktop_sum is None:
            sys.exit(f"bloodcode-desktop-{version}-macos.zip isn't in {args.place}")
        if missing_cli:
            sys.exit(f"bloodcode-{version}-{missing_cli[0]}.tar.gz isn't in {args.place}")

    has_cli = not missing_cli
    has_desktop = desktop_sum is not None

    if args.partial and missing_cli and len(missing_cli) < len(CLI_SYSTEMS):
        print(f"warning: skipping Formula/bloodcode.rb; missing CLI archives: {', '.join(missing_cli)}", file=sys.stderr)

    if not has_cli and not has_desktop:
        print(f"No complete bloodcode CLI or desktop app archives found for {version} in {args.place}; nothing to update.")
        return

    fills = {
        "HOME": REPOSITORY,
        "VERSION": version,
        "URL": formula_url,
        "CASK_URL": cask_url,
        "CASK_FILE": cask_file,
        "CASK_ARCH": cask_arch,
    }
    if has_desktop:
        fills["app"] = desktop_sum
    if has_cli:
        fills.update({k: v for k, v in cli_sums.items() if v is not None})

    wrote_any = False
    if has_cli:
        formula_path = args.tap / "Formula/bloodcode.rb"
        if should_write(formula_path, version, args.no_downgrade, args.allow_same_version):
            formula_path.parent.mkdir(parents=True, exist_ok=True)
            formula_path.write_text(render(FORMULA, fills))
            print(f"{formula_path}: {version}")
            wrote_any = True

    if has_desktop:
        cask_path = args.tap / "Casks/bloodcode-desktop.rb"
        if should_write(cask_path, version, args.no_downgrade, args.allow_same_version):
            cask_path.parent.mkdir(parents=True, exist_ok=True)
            cask_path.write_text(render(CASK, fills))
            print(f"{cask_path}: {version}")
            wrote_any = True

    readme = args.tap / "README.md"
    if wrote_any and readme.exists() and "\n## bloodcode\n" not in (text := readme.read_text()):
        head, end, tail = text.partition("\n## License\n")
        readme.write_text(f"{head.rstrip()}\n\n{README.rstrip()}\n{end}{tail}")
        print(f"{readme}: a section on bloodcode")


if __name__ == "__main__":
    main()
