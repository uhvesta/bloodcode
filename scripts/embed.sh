#!/bin/sh
# Writes the texts of agent/profiles and agent/skills into agent/embedded.blood, since Blood can't take
# in a file when it compiles. Run it after changing one of them; a test says when somebody forgot.
set -e
cd "$(dirname "$0")/.."
one() {
    printf '\npub const %s: str = r#"' "$1"
    cat "$2"
    printf '"#\n'
}
{
    printf '/// Written by scripts/embed.sh from the files in agent/profiles and agent/skills.\nnamespace agent.embedded\n'
    for f in agent/profiles/*.md; do one "$(basename "$f" .md | tr a-z- A-Z_)" "$f"; done
    for f in agent/skills/*/SKILL.md; do one "$(basename "$(dirname "$f")" | tr a-z- A-Z_)_SKILL" "$f"; done
} > agent/embedded.blood
