# To try on a real Mac

The workflow `app` goes through the window on a runner of GitHub, by [scripts/mac/try.sh](../scripts/mac/try.sh): the Chief of Staff, a ticket from a draft to done, keys, the menu bar, the pointer, the clipboard, files that are let go of, dark and light, an input method, the full screen and a narrow window, a terminal, a review, `/app` and a start by the Finder. It takes the keyboard and the pointer, so it isn't for a Mac that somebody sits at: what the window does by itself is held by the scenes of `blood test desktop`, which open no window. A runner has one small screen, nobody's sign-in, no hands and no ears. What is left needs a person and a Mac, and about a quarter of an hour. Each step says what should happen; whatever else does is a fault.

Get the app with `brew install --cask uhvesta/tap/bloodcode-desktop`, or from the last run of [app](https://github.com/uhvesta/bloodcode/actions/workflows/app.yml).

## Sign-in

1. Start the app with nobody signed in (`gh auth logout`, and `/logout` where you signed in with `/login`). *A line says that no sign-in was found, and what to do.*
2. Type `/login` and Enter. *A code and a page to open show in the conversation. The page opens with a click, and after you typed the code there the app says who is signed in within some seconds. The button with the model lists your models.*
3. Send a message. *It is answered, and the list at the left names the chat.*

## Notices

1. In the settings (Cmd-,) set `notify` to `system`, send `sleep 10, then say done`, and go to another app. *The first time macOS asks whether the app may send notices. Allow it. When the turn is over, a notice comes with the name of the chat. No notice comes while the window is in front.*
2. Press on the notice while another chat is in view. *The window comes to the front with the chat that the notice is about.*
3. Send something that has to be asked for, such as `run touch x`, and go to another app. *A notice says that it waits for you.*

## The screen reader

1. Turn VoiceOver on (Cmd-F5) and go through the window with Ctrl-Option-Right. *It reads the buttons, chats, messages and the message box by their names, from the left to the right and down, and the frame that VoiceOver draws is around what it reads.*
2. At a button, press Ctrl-Option-Space. *It does what a click does.*
3. In the message box, type a word and go back with the arrow. *VoiceOver says the letters, and the one that the caret goes over.*

## Input methods

1. Add Japanese (Romaji) or Pinyin in the System Settings and type `kanji` or `nihao`. *What you type stands underlined in the box, the list of choices opens under the caret and not in a corner of the screen, and what you pick goes into the box once.*
2. Press Enter while it is underlined. *It takes the word, and doesn't send the message.*
3. Hold E down with a keyboard for English. *Nothing opens: the letter is written again and again. (The Rust app has it so too.)*
4. Press Ctrl-Cmd-Space and pick a face. *It goes into the box.*
5. Dictate a sentence (twice the key for it). *It goes into the box.*

## Screens

1. On a display with a high resolution, look at small text, the icons and the lines around boxes. *All are sharp, and lines are one point or half a point wide and not smeared.*
2. Drag the window to a display with another resolution, and back. *It is sharp on both, at the latest when you let go, and everything keeps its size.*
3. Leave the window on the second display, quit, and start the app. *It opens there. With that display unplugged it opens on the one that is left.*
4. Move the window from space to space, and make it fill the screen with the green button and with Ctrl-Cmd-F. *It is drawn all the time, also while it grows, and Esc in it does what it does otherwise.*

## The trackpad

1. Scroll a long conversation with two fingers, and let go with a swing. *It follows the fingers, goes on for a while and slows down, with no jumps. A touch stops it.*
2. Swipe sideways over a wide table or a line of code. *That moves alone, and the conversation stays where it is.*
3. Press on a name in a diff with Cmd held. *It goes to where the name is defined.*
4. Click with two fingers on a chat. *Its menu opens there.*

## Sleep and the network

1. Close the lid for a minute while an agent works, and open it. *The window shows how far it is, and goes on.*
2. Add another computer with `/machine NAME`, open a chat on it, and turn the network off and on. *Its line in the tree says that it is away, and it comes back by itself with all that was said meanwhile.*
