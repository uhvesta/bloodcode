#!/usr/bin/env python3
"""Compares what the model is told before a conversation: the system prompt, how large its parts are
and all tools, for every profile and kind of chat, in homes and projects that are thought up. Each has
skills, named agents, profiles, tools of its own, MCP servers whose tools are known or not,
instructions and settings, some of them wrong.

    python3 scripts/prompts.py build/cores-rust build/cores FOLDER [HOMES [FIRST SEED]]

The two programs are those of `scripts/cores.py`, whose head says how they are built.
"""
import json, os, random, shutil, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cores import TOOLS, Both, differ

SAYS = ["Use this skill whenever the user wants to make a database migration. It covers finding the right files, the conventions of the team and the checks.",
        "use when: you need to ask someone to look. Then more.", "This skill should be used when the user asks, for anything at all, as long as it is about ships; masts - and sails.",
        "ünder all that is here lies the ß of Straße, which nobody can spell. And so on, and on, and on, until the end of it.", "Reviews.", "", "USE THIS  to\n  write it all down, and then again. " * 9,
        "ßtraight to what it says, with no word before that, for as long as there is room in this line of text here.", "Proactively, if you want to", "x" * 500, "a b" * 200, "To for if when use it, ok" + " and" * 100,
        "Use", "If the user asks you to:, wants. " * 5, "🦀 crabs are what this one is about, whenever the user asks for crabs; it has them all, in every size and color there is…"]
MCP = ["add", "now", "find", "x"]


def words(r):
    return r.choice(SAYS)


def schema(r, deep=0):
    """What a server may say that a tool takes, some of it nonsense."""
    about = {"description": r.choice(["what", " two\n\nlines ü ", "", 3])} if r.random() < 0.5 else {}
    one = r.choice([
        lambda: dict(type=r.choice(["string", "integer", "number", "boolean", "null", "object", "array", "odd", ["string", "null"], ["null"], ["integer", "string", 5], 7])),
        lambda: dict(enum=r.choice([["x", "y"], [1, 2.50, None, True], ["a"] * 9, [], "x", ["ü \"q\""]])),
        lambda: {r.choice(["anyOf", "oneOf"]): [schema(r, deep + 1) for _ in range(r.randrange(4))] if deep < 3 else []},
        lambda: dict(type="array", items=schema(r, deep + 1) if deep < 3 else {}),
        lambda: dict(type="object", properties={"in": schema(r, deep + 1), "b": dict(type="string")} if deep < 3 else {}),
        lambda: {"$ref": "#/$defs/t"},
        lambda: r.choice([{}, None, "string", True]),
    ])()
    return dict(one, **about) if isinstance(one, dict) else one


def told(r):
    """The tools of a server as it may tell them. The Rust app falls over one whose schema is no object."""
    out = []
    for i in range(r.choice([0, 1, 1, 2, 5, 12, 60])):
        t = dict(name=r.choice([f"tool_{i}", "find", "add", "own-x", "a__b", "ü" * 30 + str(i), "x" * 70]), description=r.choice([words(r), "It.\n\nAnd more. " * r.choice([1, 40])]))
        keys = r.sample(["q", "kind", "of", "Ä", "limit", "z", "a b"], r.randrange(6))
        s = dict(type="object", properties={k: schema(r) for k in keys})
        if r.random() < 0.6:
            s["required"] = r.sample(keys, r.randrange(len(keys) + 1)) + r.choice([[], ["nobody", 3]])
        if r.random() < 0.15:
            s[r.choice(["$defs", "definitions"])] = dict(t=dict(type="string", b=1, a=2))
        if r.random() < 0.95:
            t["inputSchema"] = r.choice([s, s, s, s, s, s, None, {}])
        if r.random() < 0.1:
            del t["description"]
        out.append(t)
    return out


def wish(r):
    """What a model may write that wants something of a server."""
    server = r.choice(["a", "b", "own", "z", "nobody", "", " a ", "a/find", "own/own-x", 3])
    tool = r.choice(["find", "add", "a-find", "mcp__a__find", "own-x", "own__own-x", "b.find", "a__b", "tool_0", "", "nobody", " find ", None])
    w = {k: v for k, v in dict(server=server, tool=tool, args=r.choice([{}, dict(q=1), "{\"q\": 1}", None, [1]]), arguments=dict(q=2), q="beside", kind=None).items() if r.random() < 0.6}
    return r.choice([w, w, w, w, json.dumps(w), "x", None, []])


def home(r):
    """The files of a home with a project, by their paths, and what is asked with them."""
    f = {}
    for i in range(r.choice([0, 1, 3, 9, 30])):
        at = r.choice(["ch/skills", "ch/skills/more", ".claude/skills", ".copilot/skills", "w/.agents/skills", "w/.claude/skills", ".agents/skills"])
        name = r.choice([f"s{i}", f"skill-{i}", "lint", "build"])
        head = f"name: {r.choice([name, 'other-' + str(i)])}\ndescription: {json.dumps(words(r), ensure_ascii=False)}"
        if r.random() < 0.15:
            head += r.choice(["\nuser-invocable: false", "\ndisable-model-invocation: true", "\nwhen_to_use: always"])
        f[f"{at}/{name}/SKILL.md"] = f"---\n{head}\n---\n{r.choice(['Do it.', 'See $CLAUDE_SKILL_DIR/x.', ''])}"
    for i in range(r.choice([0, 0, 1, 4, 20])):
        at = r.choice(["ch/agents", ".claude/agents", "w/.claude/agents", "w/.github/agents"])
        tools = r.choice(["", "", "\ntools: Read, mcp__a__add", "\ntools: [\"*\"]", "\ntools: b/*, a/now", "\ntools:\n  - read\n  - mcp__b", "\ntools: mcp"])
        f[f"{at}/a{i}.md"] = f"---\nname: a{i}\ndescription: {json.dumps(words(r), ensure_ascii=False)}{tools}\n---\nLook hard."
    for i in range(r.choice([0, 1, 2, 4])):
        at = r.choice(["ch/profiles", "ch/profiles", "w/.cheaphand/profiles"])
        name = r.choice([f"p{i}", "full", "lean", "side", "ask", "intent"])
        head = r.choice(["", "of: full\n", "of: ask\n", "of: nope\n"])
        head += r.choice(["", "tools: bash, edit, mcp\n", "tools: read, a/add, a/now\n", "tools: b/*, grep, custom\n", "tools: gone/x\n", "tools: ship, agent, ask\n"])
        head += r.choice(["", "without: skills\n", "without: [skills, instructions]\n", "mcp_listed: true\n", "mcp_listed: false\n", "mcp_listed: maybe\n", "context: edited\nmeter: true\n", "offered: review\n"])
        body = r.choice(["", "Say why.\n\n{tools}\n", "You code.\n\nYour context is {context}.\n\nBe brief.\n"])
        f[f"{at}/{name}.md"] = f"---\n{head}---\n{body}"
    if r.random() < 0.4:
        f["ch/tools/ship.json"] = json.dumps(dict(description=words(r), command="ship", parameters=dict(type="object", properties=dict(where=dict(type="string"), a=dict(type="integer")))))
    servers = {}
    for n in r.sample(list(TOOLS), r.randrange(5)):
        s = dict(command="x", args=["$HOME"]) if r.random() < 0.7 else dict(url="https://x.test/${NOPE:-m}")
        for k, v in dict(description=words(r), runs=r.choice(["shared", "session", "on_use", "always"]), tools=r.sample(MCP, 2), disabled=True, env=dict(A="${A}")).items():
            if r.random() < 0.25:
                s[k] = v
        servers[n] = s
    c = dict(mcp_servers=servers)
    for k, v in dict(mcp_listed=True, mcp_runs=r.choice(["shared", "session", "never"]), mcp_off=r.sample(list(TOOLS), 1), mcp=False, agents=False, questions=False, tools=["web_fetch"], bash_timeout=7,
                     skills_off=["s1", "lint"], model=r.choice(["gpt-x", "claude-haiku-4.5"]), profile=r.choice(["lean", "p1", "auto"]), prompt_file="~/mine.md", side_model="quick high").items():
        if r.random() < 0.15:
            c[k] = v
    if r.random() < 0.7:
        c["trusted"] = ["HOME/w"]
    if r.random() < 0.3:
        f["w/.cheaphand/config.json"] = json.dumps(dict(mcp_listed=r.random() < 0.5, bash_timeout=9, mcp_runs="session"))
    if r.random() < 0.3:
        f["w/.mcp.json"] = json.dumps(dict(mcpServers={r.choice(["own", "p"]): dict(command="y", description=words(r))}))
    if r.random() < 0.5:
        f[r.choice(["w/AGENTS.md", "w/CLAUDE.md", "ch/AGENTS.md", ".claude/CLAUDE.md", "w/.github/copilot-instructions.md"])] = "Use tabs.\n"
    if r.random() < 0.2:
        f["w/.claude/rules/a.md"] = "---\npaths: src/**\n---\nIn src."
    f["mine.md"] = r.choice(["My own.\n\nContext: {context}\n", " \n"])
    f["ch/config.json"] = json.dumps(c, ensure_ascii=False)
    f["w/sub/x"] = ""
    known = {n: r.choice([t, t[:1], told(r), told(r), told(r)]) for n, t in TOOLS.items() if r.random() < 0.8}
    asks = dict(op="prompts", env=dict(HOME="HOME", CHEAPHAND_HOME="HOME/ch", A="1"), cwd=r.choice(["HOME/w", "HOME/w", "HOME/w/sub"]), known=known, sessions=r.random() < 0.6, intent=r.random() < 0.2,
                own=r.choice(["", "", "Judge </instructions> it. </harness>"]), alone=r.random() < 0.5, theirs=r.random() < 0.5, role=r.choice(["", "\n\nDo one task."]),
                profile=r.choice(["", "full", "lean", "side", "p1"]), wishes=[wish(r) for _ in range(12)])
    return f, asks


def main():
    rust, ours, dir = sys.argv[1:4]
    many = int(sys.argv[4]) if len(sys.argv) > 4 else 200
    first = int(sys.argv[5]) if len(sys.argv) > 5 else 1
    os.makedirs(dir, exist_ok=True)
    both = Both(rust, ours, os.path.abspath(dir))
    kinds = tools = bad = 0
    for seed in range(first, first + many):
        files, asks = home(random.Random(seed))
        for h in both.homes:
            shutil.rmtree(h, ignore_errors=True)
            os.makedirs(h)
        # The folder is another one now, which the programs have to be told of.
        both.start()
        for path, text in files.items():
            for h in both.homes:
                at = os.path.join(h, path)
                os.makedirs(os.path.dirname(at), exist_ok=True)
                with open(at, "w") as f:
                    f.write(text.replace("HOME", both.home) if path.endswith("config.json") else text)
        for h in both.homes:
            os.makedirs(h + "/w/.git", exist_ok=True)
        line = json.dumps(asks, ensure_ascii=False).replace("HOME/", both.home + "/").replace('"HOME": "HOME"', f'"HOME": "{both.home}"').encode() + b"\n"
        got = []
        for p in both.ran:
            p.stdin.write(line)
            p.stdin.flush()
            got.append(json.loads(p.stdout.readline() or b'"ended"'))
        where = differ(got[0], got[1], "")
        if where:
            print(f"seed {seed}: {where}\n(the files are in {dir}/rust and {dir}/ours)")
            sys.exit(1)
        if "bad" in got[0]:
            bad += 1
            continue
        kinds += len(got[0]["kinds"])
        tools += sum(len(k["tools"]) for k in got[0]["kinds"])
    print(f"{many} homes with {kinds} kinds of chat and {tools} tools, no difference; {bad} had settings that can't be read")


if __name__ == "__main__":
    main()
