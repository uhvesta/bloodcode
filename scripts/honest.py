#!/usr/bin/env python3
"""Holds all our recordings to the real Copilot runtime: what scripts/tape.py --check and
scripts/commands.py --check say, with the tests of both running at once.

    scripts/honest.py

$BLOODCODE_TEST_RUNTIME names the runtime.
"""
import concurrent.futures, pathlib, sys, tempfile
import commands, tape


def main():
    with tempfile.TemporaryDirectory() as temp:
        folder = pathlib.Path(temp)
        # Each in a build slot of its own, as one run of `blood test` takes one package after the other.
        # They share the seats, so that no more runtimes are at work than for one of them.
        runs = [
            ([str(scenes.relative_to(tape.HERE)) for scenes, _ in tape.SUITES], 'tape', tape.tapped(folder)),
            ([commands.REAL], 'commands', commands.recorded(folder / 'record')),
        ]
        with concurrent.futures.ThreadPoolExecutor() as pool:
            list(pool.map(lambda run: tape.tests(folder, *run), runs))
        # Both are looked at, whatever the first says.
        good = [tape.checked(folder, tape.SUITES), commands.checked(commands.read(folder / 'record'))]
    sys.exit(0 if all(good) else 1)


if __name__ == '__main__':
    main()
