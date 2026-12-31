---
name: intent
description: Make a short page of what was found out in an intent chat, for the agent that builds it.
disable-model-invocation: true
---
The user thinks that the two of you know enough. Write down what this conversation has established, as a page for the agent that builds it. That agent has heard none of this, so the page has to stand by itself.

It is plain Markdown, and nothing has to stand in it. Be declarative on outcome, never on process: begin with what will be true that isn't now and why, in a sentence or two. After that comes only what this one needs, under headings of your choice. These often help:

- `## Done when`: a concrete, verifiable definition of done — what somebody notices once it is there, a point for each that can be ticked, as `- [ ] ...`. Another agent tries them one by one.
- `## Leave alone`: what mustn't change, what was decided against, and standing do-not-do guardrails (including learned constraints from adaptive memory such as fixing root causes systemically instead of hardcoding test values or adding fragile workarounds).
- `## Found`: the facts that the builder would otherwise have to find out again, and the files to begin with. Name code as path:line.
- `## Open`: what nobody has settled yet, and what depends on it. It holds nothing back: the builder asks when it gets there.

- Write only what the user said or agreed to, and what you saw in the code or by trying it. What you only suppose is open.
- Leave out a heading that has nothing to say. Never write "None" or "Not known yet".
- Use as few words as it takes, under 200 in all.
- Say what anybody can see by using it. That tests pass, that code is there or that a pull request has landed tells nobody that something is different. If the user only said how, as in "land this PR", ask what they would notice once it is there, and write no page before they say.
- Say how to build it only where that was decided here.
- If there is a page already, bring it up to date. Keep its form and the words that still hold, above all those that the user wrote, change what has changed, and take out what is settled or no longer true.
- Don't look further now. Only make sure that a path you name is right.
- If it isn't clear yet what is wanted, write no page. Say in a sentence what is missing.
- Where the page has a block of code, open and close the whole of it with four backticks.

Before the page, say in a sentence what is still open or what you changed. Don't repeat the rest.
