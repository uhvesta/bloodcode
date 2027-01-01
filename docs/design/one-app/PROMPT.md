Implement Bloodcode's new desktop app, end to end, from an approved design.

Repository: https://github.com/uhvesta/bloodcode (written in Blood 0.0.25)
Branch with the spec: design/one-app
Spec: docs/design/one-app/README.md
Renders: docs/design/one-app/renders/dark and renders/light (36 screens each, 1440 × 900)

Before writing code:
1. Read the whole spec, then look at every render.
2. Read README.md, desktop/README.md, docs/intents.md and docs/rpc.md, and the files named in section 10 of the spec. The spec was read against main at 05ddd28; check what has changed since.
3. Create your own branch from the latest main and bring docs/design/one-app over from design/one-app.

Standing rules from the owner:
- This project is Bloodcode. Never work on cheaphand.
- Never rewrite or duplicate code that Bloodcode's own code or Blood's standard library already does well enough. Extend what is there. A ticket is today's intent grown, not a second kind of work.

How to work:
- Build the whole spec, in the order in section 12 unless you have a better one. Keep each step building and tested, and commit as you go.
- (P) in the spec is the designer's proposal: build it. "Open" is undecided: take the default given and list it in your final report.
- The renders are mock-ups with made-up data. Match their layout, wording and what they leave out, with real state. The patch in docs/design/one-app/reference is for reading values only; do not apply it.
- The chief of staff's right pane shows content in tabs beside "Now" (spec section 8, renders 35 and 36). Use the Markdown, diff and image drawing that the chat already has.
- Every rule on who may move a ticket is enforced in the server and shared through protocol.

Build and test:
  blood pkg fetch
  blood build cli.main -o build/bloodcode
  blood test desktop
  scripts/test.py            (--all before you finish)
  scripts/looks.py
  scripts/checklist.py
  BLOOD_CC=$PWD/scripts/cc blood build window --release -o build/bloodcode-desktop    (Linux, clang-19)
  scripts/mac-app.sh         (Apple silicon)
If blood or a system package is missing, say what you need before installing anything.

Never push or merge to main: a push there that passes the checks makes a release. Push only your branch, and open a pull request only if asked.

Done means: every acceptance check in section 13 passes, the checks above pass, and you have taken scene pictures of the new screens in dark and light and compared them with the renders. Report what is done, what is not, every open question with the default you took, and anything in the spec that turned out to be wrong.
