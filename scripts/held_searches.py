#!/usr/bin/env python3
"""Writes agent/shell/searches_held_tests.blood: what the shell lines of searches_tests.blood make
their projects of, as it is on the disk. Run it after a change of a setup there. With --check it says
whether the file is still what would be written, but for the times that git notes in its index."""

import os, re, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FROM = os.path.join(ROOT, "agent/shell/searches_tests.blood")
TO = os.path.join(ROOT, "agent/shell/searches_held_tests.blood")

LITERAL = re.compile(r'r(#*)"(.*?)"\1|"((?:\\.|[^"\\])*)"|//[^\n]*', re.S)


def literals(code):
    """The texts written in this code, in their order."""
    for m in LITERAL.finditer(code):
        if m.group(2) is not None:
            yield m.group(2)
        elif m.group(3) is not None:
            simple = {"n": "\n", "t": "\t", "r": "\r", "0": "\0"}
            yield re.sub(r"\\(.)|\$\$", lambda e: "$" if e.group(1) is None else simple.get(e.group(1), e.group(1)), m.group(3))


def body(source, name):
    start = source.index(f"priv fn {name}()")
    return source[source.index("{\n", start) : source.index("\n}\n", start)]


def setups(source):
    """Every setup that a test makes a project with."""
    out = [""]
    for name in ["showing", "leaving_out", "told"]:
        for line in literals(body(source, name)):
            if " => " in line:
                out.append(line.split(" => ", 1)[0])
    for more in re.findall(r'more: (r##".*?"##)', body(source, "all_day"), re.S):
        out.append(next(literals(more)) + "\ngit add -A; git commit -qm two --allow-empty")
    return list(dict.fromkeys(out))


def made(setup, more):
    """The folder where the lines run, and all that is in the user's folder then."""
    with tempfile.TemporaryDirectory() as t:
        home = os.path.realpath(t)
        env = {"HOME": home, "PATH": os.environ["PATH"], "GIT_CONFIG_NOSYSTEM": "1", "GIT_AUTHOR_DATE": "2027-01-01T00:00:00Z", "GIT_COMMITTER_DATE": "2027-01-01T00:00:00Z"}
        said = subprocess.run(["bash", "-c", f'exec 2>said-wrong; {setup}{more}\necho "MADE $PWD"'], cwd=home, env=env, capture_output=True, text=True).stdout
        if "MADE " not in said:
            sys.exit(f"a setup failed: {more}\n{open(os.path.join(home, 'said-wrong')).read()}")
        at = os.path.relpath(said.rsplit("MADE ", 1)[1].strip(), home)
        entries = {}
        for folder, folders, files in os.walk(home):
            for name in folders + files:
                full = os.path.join(folder, name)
                path = os.path.relpath(full, home)
                parts = path.split("/")
                # The check reads no object, no log and no sample.
                if path == "said-wrong" or name.endswith(".sample") or (".git" in parts or "modules" in parts) and ("logs" in parts or "objects" in parts and parts[-1] != "objects"):
                    continue
                assert "\t" not in path and "\n" not in path, path
                mode = oct(os.lstat(full).st_mode & 0o777)[2:]
                if os.path.islink(full):
                    entries[path] = ("l", mode, os.readlink(full).replace(home, "/w/h").encode().hex())
                elif os.path.isdir(full):
                    entries[path] = ("d", mode, "")
                else:
                    with open(full, "rb") as f:
                        entries[path] = ("f", mode, f.read().replace(home.encode(), b"/w/h").hex())
        return at, entries


def text(entries, paths):
    return "".join(f"{entries[p][0]}\t{entries[p][1]}\t{p}\t{entries[p][2]}\n" for p in paths)


def quoted(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\t", "\\t").replace("\r", "\\r").replace("$", "$$") + '"'


def written():
    with open(FROM) as f:
        source = f.read()
    setup = re.search(r'const SETUP: str = (r##".*?"##)', source, re.S).group(1)
    setup = next(literals(setup))
    _, base = made(setup, "")
    arms = []
    for more in setups(source):
        at, now = made(setup, more)
        changed = []
        for path in sorted(now):
            # Only git changes what an index holds. The times in it differ with each run.
            if path.split("/")[-1] == "index" and path in base and "git " not in more:
                continue
            if base.get(path) != now[path]:
                changed.append(path)
        gone = "".join(f"x\t\t{p}\t\n" for p in sorted(base) if p not in now)
        arms.append(f"        {quoted(more)} => ({quoted(at)}, {quoted(gone + text(now, changed))})\n")
    return f"""/// Written by scripts/held_searches.py from the setups in searches_tests.blood. Not to be edited.
namespace agent.shell.tests

/// The user's folder as the setup of the tests leaves it: a line for each that is there, with its
/// kind, who may do what with it, its path and its bytes in hex.
const MADE: str = {quoted(text(base, sorted(base)))}

/// Where the lines of a setup run, and what it leaves otherwise than [[MADE]]. An `x` is one that
/// it takes away.
priv fn made_by(more: str) -> (str, str) {{
    match more {{
{"".join(arms)}        _ => {{
            assert more == "run scripts/held_searches.py"
            ("", "")
        }}
    }}
}}
"""


def steady(s):
    """Without what differs with each run: what an index holds, and the name of its shared part."""
    s = re.sub(r"sharedindex\.[0-9a-f]+", "sharedindex", s)
    return re.sub(r"(index\w*(\.\w+)?\\t)[0-9a-f]+", r"\1", s)


if __name__ == "__main__":
    out = written()
    if "--check" in sys.argv:
        with open(TO) as f:
            if steady(f.read()) != steady(out):
                sys.exit(f"{TO} is out of date")
    else:
        with open(TO, "w") as f:
            f.write(out)
