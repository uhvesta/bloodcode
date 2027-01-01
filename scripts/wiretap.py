#!/usr/bin/env python3
"""Stands between bloodcode and the Copilot runtime, and writes down what goes each way, and when.

    export BLOODCODE_TEST_RUNTIME=scripts/wiretap.py WIRETAP_RUNTIME=...the real one WIRETAP_LOGS=FOLDER

Each runtime gets a file of its own in that folder: a line for each piece, `>` for what it was told
and `<` for what it said, with the time in milliseconds.
"""
import os, subprocess, sys, threading, time

def name():
    """What scripts/tape.py calls the session, where the test says so."""
    try:
        with open(os.path.join(os.environ["BLOODCODE_HOME"], "tape")) as f:
            return f.read() + "-"
    except (KeyError, OSError):
        return ""


log = open(os.path.join(os.environ["WIRETAP_LOGS"], f"{name()}{time.time():.3f}-{os.getpid()}"), "w", buffering=1)
real = subprocess.Popen([os.environ["WIRETAP_RUNTIME"], *sys.argv[1:]], stdin=subprocess.PIPE, stdout=subprocess.PIPE)


def carry(mark, read, write):
    while piece := os.read(read, 1 << 20):
        text = piece.decode("utf-8", "replace").replace("\r\n", "\n").replace("\n", "\\n")
        log.write(f"{time.time() * 1000:.1f} {mark} {text}\n")
        while piece:
            piece = piece[os.write(write, piece):]


def tell():
    try:
        carry(">", 0, real.stdin.fileno())
    except OSError:
        pass
    real.stdin.close()


threading.Thread(target=tell, daemon=True).start()
carry("<", real.stdout.fileno(), 1)
sys.exit(real.wait())
