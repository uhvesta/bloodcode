#!/usr/bin/env python3
"""Lays out the source of the program that is installed: `bloodcode`, beside the Rust app's `cheaphand`.

usage: scripts/brand.py TO [VERSION]

The source here calls itself cheaphand, as the Rust app does, so that the tests and the scripts that
hold the two against each other can compare them word for word. What is released has a name, a folder
(~/.bloodcode), variables and a bundle of its own. This copies all that Git knows into the folder TO,
which must not be there yet, with those names changed, and VERSION in the place of the one here.

What stays as it is stands in STAYS, with the reason. It fails where one of those isn't there any
more, so that nobody goes by a list that is out of date.
"""

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Lines with a name that both programs have to know something by: the file, and what is in the line.
STAYS = [
    # What the runtime calls who made a session. Under another name the Rust app and Copilot CLI
    # would have ours in their lists, with the sub-agents and all.
    ("agent/elsewhere.blood", 'pub const OURS: str = "cheaphand"'),
    ("agent/runtime.blood", 'client_name: "cheaphand"'),
    # The folder of the Rust app, and who its sessions are of.
    ("agent/neighbour.blood", 'pub const BY: str = "cheaphand"'),
    ("agent/neighbour.blood", 'priv const THEIR_VAR: str = "CHEAPHAND_HOME"'),
    # Both keep keys in their folders, and either program runs what it is told to.
    ("agent/shell/places.blood", '".bloodcode", ".boto", ".cheaphand"'),
    ("agent/shell.blood", '"bloodcode", "bpython", "cheaphand"'),
    # A project's own folder, which is for both.
    ("agent/place.blood", '".claude/skills", ".cheaphand", ".github/agents"'),
    ("agent/kit.blood", 'std.path.join(base, ".cheaphand")'),
    ("agent/shell/places.blood", 'names.contains(".cheaphand")'),
    ("agent/shell/places.blood", 'n != ".cheaphand"'),
    ("agent/shell/edits.blood", '".bashrc", ".cheaphand", ".claude"'),
    ("agent/rules.blood", '".agents", ".claude", ".cheaphand", ".copilot"'),
    ("agent/rules.blood", 'eq_ignore_ascii_case(name, "cheaphand") || std.text.eq_ignore_ascii_case(name, "bloodcode")'),
    # A value in config.json, which is taken over from the Rust app.
    ("agent/settings.blood", 'default: "cheaphand", choices: "cheaphand|terminal"'),
    ("view/settings.blood", '[("cheaphand", "CheapHand\'s own")'),
    # What scripts of the user's go by.
    ("agent/settings.blood", 'It gets CHEAPHAND_EVENT'),
    ("agent/profile.blood", '"CHEAPHAND_TOOLS"'),
    ("term/notify.blood", '"CHEAPHAND_EVENT"'),
    ("term/notify.blood", '"CHEAPHAND_TITLE"'),
    ("term/notify.blood", '"CHEAPHAND_BODY"'),
    ("term/notify.blood", '"CHEAPHAND_SESSION"'),
    ("term/notify.blood", '"CHEAPHAND_CWD"'),
    ("term/notify.blood", '"CHEAPHAND_HOST"'),
    # Where a plugin that is taken over says that it came from.
    ("agent/install.blood", '".cheaphand-source"'),
]

# What is no name: the file, what is there, and what takes its place.
SETS = [
    ("agent/neighbour.blood", 'priv const FOLDER: str = ""', 'priv const FOLDER: str = ".cheaphand"'),
    # No release has the app for Linux.
    ("client/desktop.blood", '"It is at https://github.com/uhvesta/CheapHand/releases."', '"For this system you build it, as https://github.com/uhvesta/bloodcode says."'),
]

# A folder in a project, such as ".cheaphand/hooks", in the program and in what it tells.
OF_PROJECTS = re.compile(r'(?<![~\w/])\.cheaphand/|(?<=/repo/)\.cheaphand/')
KEPT = "\0"
# Files that aren't about the program that is installed, or that only the Rust app writes.
LEFT = ("docs/", ".github/", "README.md", "LICENSE", "THIRD-PARTY-NOTICES.md", "agent/carry/from_rust/", "scripts/brand.py")


def renamed(text: str) -> str:
    text = OF_PROJECTS.sub(KEPT, text)
    for was, now in (("CHEAPHAND_", "BLOODCODE_"), ("CheapHand", "Bloodcode"), ("Cheaphand", "Bloodcode"), ("cheaphand", "bloodcode")):
        text = text.replace(was, now)
    return text.replace(KEPT, ".cheaphand/")


def branded(name: str, text: str) -> str:
    stays = [s for file, s in STAYS if file == name]
    sets = [(was, now) for file, was, now in SETS if file == name]
    for s in stays + [was for was, _ in sets]:
        if s not in text:
            sys.exit(f"brand.py: {name} has no {s!r} any more. Is what it was for somewhere else now?")
    out = []
    for line in text.splitlines(keepends=True):
        for was, now in sets:
            if was in line:
                line = line.replace(was, now)
                break
        else:
            if not any(s in line for s in stays):
                line = renamed(line)
        out.append(line)
    return "".join(out)


def main() -> None:
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    to = Path(sys.argv[1]).absolute()
    to.mkdir(parents=True)
    names = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, check=True, capture_output=True, text=True).stdout
    for name in filter(None, names.split("\0")):
        raw = (ROOT / name).read_bytes()
        at = to / name
        at.parent.mkdir(parents=True, exist_ok=True)
        if not name.startswith(LEFT):
            try:
                raw = branded(name, raw.decode()).encode()
            except UnicodeDecodeError:
                pass
        if name == "protocol/protocol.blood" and len(sys.argv) == 3:
            text, n = re.subn(r'(?m)^pub const VERSION: str = ".*"$', f'pub const VERSION: str = "{sys.argv[2]}"', raw.decode())
            if n != 1:
                sys.exit("brand.py: protocol/protocol.blood doesn't say the version as it did.")
            raw = text.encode()
        at.write_bytes(raw)
        at.chmod((ROOT / name).stat().st_mode & 0o777)


main()
