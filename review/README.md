# The page with a review

Our version of what Bloodcode's desktop window shows of [review-base](https://github.com/uhvesta/knowledge-base): a pull request as GitHub shows it, and its files as Visual Studio Code does. It takes its data and says its wishes in plain Blood types, and knows nothing of Bloodcode.

## Three packages

| Package | |
|---|---|
| `boxes` | Rows, columns and text laid out as GPUI lays them out (flexbox, the same widths of text, the same rules for breaking lines), hover, layers and scrolling. It gives a list of rectangles and texts to draw, and says what is under the pointer. It needs no window, so layout and clicks are tested as plain values. |
| `easel` | Draws that list into a view of Blood's `ui`. The only one that needs a C compiler and a graphics card. |
| `review` | The page itself: its state, what may happen to it, and its pages in `boxes`. |

`pictures` takes pictures of the pages without a display, to hold them against those of the Rust app: `pictures OUT_DIR [NAME..]`. On Linux it is built with `BLOOD_CC=$PWD/scripts/cc`.

Icons are the letters of a font, `boxes/fonts/Icons.otf`, which `scripts/icons.py` makes of the drawings in `boxes/icons`.

## State and drawing

As in the Rust app: `State` holds all there is to know, an `Action` is something that happened, and `reduce` changes the state and asks for work by a `Request`. Whoever embeds the page answers requests with further actions. The pages read the state and never change it.

A review has one state and one set of actions, and more than one look: `State.look`, which `.SetLook` changes at any time. A look only draws. What it draws otherwise than another it asks `s.look`, and what a comment is for (`aim`: the agent, or an ask chat) is the same in all.

## How to embed it

`review.Piece` is the page as one thing. Whoever embeds it

- makes it by `Piece.new(fonts, name, view, mac)`, gives it the colours of the app by `piece.page.skin = dress.skin()`, and says by `.Settings` whether definitions can be followed,
- tells it what happens by `piece.hear(..)`, which `easel.Easel.part` sends for the pointer and the keys, and by `piece.send(action)` for all else. A key for which `hear` says `false` is the app's own,
- does what it asks for: each `piece.asks()` is a `Request`, whose answer is an `Action`, and `piece.wishes` are for the clipboard,
- tells it the time by `piece.clock(ms)`, often while `piece.glows()`: a change that one went to is lit up for a moment. `piece.sight.still` is for who wants less to move,
- draws it by `piece.draw(w, h, now)` whenever `piece.stale` says so, and puts `piece.frame` on the window by `easel`,
- calls `piece.rested()` when `REST` milliseconds have gone by since `piece.hovers` last changed, for the card of a name,
- has its own keys for `piece.define(peek)`, `piece.send(.GoBack)` and `piece.close_peek()`: F12, Alt+F12, Alt+Left and Escape in Bloodcode.

The rows of a terminal are drawn by `boxes.Page.grid`, of cells that whoever reads the shell fills in.

## The pages

| | |
|---|---|
| `review.pull` | The pull request as GitHub shows it: `page` over `head`, `talk` (the conversation), `files` with `lines` (Files changed) and `defs` (a definition under its line). `list` keeps only those rows that show, and stays where it is while files above it are read. |
| `review.code` | The editor as Visual Studio Code shows it: `page` over `tree` (the folders), `panel` (the pull request), `sheet` (a file and its changes), `cards` (threads under a line), `bars`, `about` and `quick` (quick open). |
| `review.ycode` | The same review as ycode shows it, one whole file at a time: `page`, `nav` (its navigator, with the places that changed) and `talk` (the conversation). The code and the threads are those of `review.code`. |
| `review.markdown`, `review.diff`, `review.inline` | What both need: Markdown in blocks, diffs, and which words of a line changed. The colours of code come from `codes`. |

## What is there, and what isn't

Bloodcode shows one review in a piece of its window. What can't be reached from there isn't here: the lists of reviews and of comments, searches in them, stacks, tags and archives of reviews, the finishing of pull requests by hand, chips and cards of agents' sessions, the Calls panel, verdicts of an agent on its own work, and review-base's own terminal, which Bloodcode hides.
