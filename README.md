# tidy-chats

`/tidy` for Claude Code: gives every open chat a short name and its own `/color`, in the background, without waiting for the chat you type it in.

If you run many Claude Code chats in Terminal tabs, they end up with long or meaningless names and the same grey prompt bar. Type `/tidy` in any of them, even while it is busy, and every open chat that has **no name** gets a short one, and every chat that has **no colour** gets one. Chats you already named or coloured are left exactly as they are.

## Install

At the prompt of a Claude Code terminal session:

```
/plugin install tidy-chats --marketplace udayanwalvekar/tidy-chats
```

Answer `y` to add the marketplace, then pick a scope (user scope = every chat). From a shell:

```
claude plugin install tidy-chats --marketplace udayanwalvekar/tidy-chats
```

## Use

Type `/tidy` and press Enter, in any chat, at any time. It runs at once, even mid-turn (it does not wait in the queue), and says nothing to the chat's Claude. A small note in the corner says what it is doing, and a second one says what it set when it is done.

- **Names** are a short form (about 18 characters) of the title Claude Code already gave the chat, e.g. "Refactor payment retry logic for checkout" becomes "Refactor payment". Names are kept unique across open chats.
- **Colours** are the eight `/color` choices, least-used first, random between equals, so open chats look different.

## How it works, and what it will not do

It types Claude Code's own `/rename` and `/color` into each chat's Terminal tab (both run instantly, even in a busy chat), then checks the chat saved the change. To stay out of your way it types only when:

- Claude is the program in front in that tab,
- the chat's input box is the bottom-most thing on screen and empty, on two reads a second apart (never over text you are typing, never into a question or a permission prompt),
- the chat still lacks the name or colour (if you set one meanwhile, yours stands).

A chat that is not ready is tried again every 15 seconds for 10 minutes, then reported as not done. A chat you set to `/color default` counts as coloured.

## Needs

- macOS and the built-in Terminal app (tabs are reached with AppleScript; iTerm, tmux, VS Code and the desktop app are left alone)
- Claude Code 2.1.337 or later
- `python3` (Homebrew or the Xcode command line tools)

The first run may ask macOS to let Terminal control Terminal; allow it.

## Files

- `hooks/register.ts` registers `/tidy`, starts the worker, shows the notes
- `worker/tidy-chats.py` finds the chats, plans, types and checks (`--dry-run` prints the plan and types nothing)
- `tests/test_tidy_chats.py` checks the safety rules: `python3 -I tests/test_tidy_chats.py`

## License

MIT
