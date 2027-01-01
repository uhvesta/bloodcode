#!/bin/sh
# Writes the texts of agent/profiles and agent/skills into agent/embedded.blood, since Blood can't take
# in a file when it compiles. It writes cli/commands.txt and docs/commands.md into
# testkit/commands_texts_tests.blood too, for the tests that read them. Run it after changing one of them.
#
#     scripts/embed.sh            writes the two modules
#     scripts/embed.sh --check    says if they are not what the files make, as when somebody forgot
set -e
cd "$(dirname "$0")/.."
one() {
    printf '\npub const %s: str = r#"' "$1"
    cat "$2"
    printf '"#\n'
}
all() {
    printf '/// Written by scripts/embed.sh from the files in agent/profiles and agent/skills.\nnamespace agent.embedded\n'
    for f in agent/profiles/*.md; do one "$(basename "$f" .md | tr a-z- A-Z_)" "$f"; done
    for f in agent/skills/*/SKILL.md; do one "$(basename "$(dirname "$f")" | tr a-z- A-Z_)_SKILL" "$f"; done
}
texts() {
    printf '/// Written by scripts/embed.sh from cli/commands.txt and docs/commands.md.\nnamespace testkit.commands.tests\n'
    one COMMANDS cli/commands.txt
    one DOCS docs/commands.md
}
if [ "$1" = --check ]; then
    all | cmp -s - agent/embedded.blood || { echo 'agent/embedded.blood is not what the files make: run scripts/embed.sh' >&2; exit 1; }
    texts | cmp -s - testkit/commands_texts_tests.blood || { echo 'testkit/commands_texts_tests.blood is not what the files make: run scripts/embed.sh' >&2; exit 1; }
else
    all > agent/embedded.blood
    texts > testkit/commands_texts_tests.blood
fi
