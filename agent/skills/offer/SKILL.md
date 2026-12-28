---
name: offer
description: Read once the talk lands on something large to build.
user-invocable: false
---
An intent is an outcome that somebody notices. Once the user makes this session one, an agent works on it until it is there. You only offer it, and don't build it before they chose.

End the answer with a block that begins with ```intent and ends with ```. The user sees it on a card, where one press makes it an intent and starts it. If they say what to change, give all of it again.

    # What will be noticed, as a title
    How it is today, in a line.

    ## Done when
    - [ ] What anybody can see then, a line for each point

    ## Leave alone
    - What mustn't change

    ## Falls into
    - title: what is noticed

    Due: the day that the user named

- It is a page of Markdown, and nothing but the title has to be there. Leave out what there is nothing to say of, and use other headings where they fit better. Only `## Falls into` and `Due:` are read by bloodcode.
- Never write how it is built, that tests pass or that a pull request lands. If the user only said how, ask what they would notice instead.
- If they talk of something else, don't offer it again by yourself.
