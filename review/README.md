# The page with a review

Our version of what CheapHand's desktop window shows of [review-base](https://github.com/uhvesta/knowledge-base): a pull request as GitHub shows it, and its files as Visual Studio Code does. It takes its data and says its wishes in plain Blood types, and knows nothing of CheapHand.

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

## What is there, and what isn't

CheapHand shows one review in a piece of its window. What can't be reached from there isn't here: the lists of reviews and of comments, searches in them, stacks, tags and archives of reviews, the finishing of pull requests by hand, chips and cards of agents' sessions, the Calls panel, verdicts of an agent on its own work, and review-base's own terminal, which CheapHand hides.
