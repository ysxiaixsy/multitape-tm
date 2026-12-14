# Terminal-style app and presets: design

## Why

JP tried the first app (`mtm`). It works, but with panes, buttons and boxes
it looks too much like a GUI. He wants it to feel like Claude Code in a
terminal: a running transcript and one prompt. Mouse clicks should still work
but shouldn't be the main way to use it. He also asked for **presets**: binary
addition where both numbers have the same length, and where the lengths
differ but each number has at least 1 bit.

## What he sees

```
 multitape-tm · 3 tapes · alphabet 0 1 + · start q0 · final qf · 33 rules

 > /preset add-any
 ● loaded add-any: binary addition, any lengths (each at least 1 bit) · 33 rules
   ⎿ try: 101+11

 > 101+11
 ● ACCEPT '101+11': halted in final state qf after 11 steps
   ⎿ tape 1  101+11
     tape 2  101
     tape 3  1000
   step 11/11 · state qf · halted
     tape 1   B B 1 0 1 + 1 1 [B] B
     ...
   ‹ first   ‹ prev   next ›   last ›

╭────────────────────────────────────────────────────────────────╮
│ > _                                                            │
╰────────────────────────────────────────────────────────────────╯
  / for commands · type a rule or an input · ← → step · ↑ history · ctrl+q quit
```

- **Layout.** There are no panes and no buttons. A one-line status shows the
  machine's settings, the transcript scrolls above, and one prompt box with a
  hint line sits at the bottom. It uses the terminal's own colours (Textual's
  `ansi-dark` theme). Textual can't run inline on Windows, so the app still
  takes the full screen while it runs.
- **What a typed line does.** A line starting with `/` is a command. A line
  with spaces, commas or `->` is a rule, in the same two forms as before.
  Anything else is an input string and runs right away. `/run` alone runs the
  empty string.
- **Command menu.** Typing `/` opens a menu of matching commands under the
  prompt. ↑ and ↓ move through it. Enter or Tab picks one: a command that
  needs a value is completed into the prompt, and any other command runs.
  Clicking a menu item does the same.
- **Commands.**
  - `/help`, `/tapes <k>`, `/alphabet <symbols>`, `/start <state>`,
    `/final <states>`
  - `/rules`: click a rule to put it in the prompt for editing
  - `/delete <n>`, `/clear` (asks for a second `/clear`)
  - `/run [input]`, `/preset [name]`, `/quit`
- **Stepping.** A run shows the result line (same text as plain mode), the
  final tapes, and a step view of the machine.
  - With the prompt empty, ← and → step back and forward, and Home and End
    jump to the start and the end.
  - The underlined `‹ first ‹ prev next › last ›` can be clicked.
  - The step view of the latest run updates in place.
  - When the rules or settings change, that run freezes with a note to run
    again, and stepping stops until the next run.
- **Errors.** A bad rule or command shows the reason, and a bad rule goes
  back into the prompt so it can be fixed.
- **History.** With the command menu closed, ↑ and ↓ bring back earlier lines.
- **Mouse.** Clicks never take the keyboard away from the prompt. The
  transcript and menu can't hold focus. The mouse wheel scrolls the
  transcript.

## Presets

Both presets put `x+y` on tape 1, copy x to tape 2 and write the sum on
tape 3, the same layout as the adder in the tests. Lesson 4.2's adder wasn't
available, so its layout may differ. JP didn't say whether the presets must
match it.

| Name | Machine | Rules | Rejects |
|---|---|---|---|
| `add-same` | binary addition, both numbers the same length, each at least 1 bit | 21 | unequal lengths (`10+1`), an empty number (`+1`, `1+`, `+`), no `+` (`11`), two `+` |
| `add-any` | binary addition, any lengths, each at least 1 bit | 33 | an empty number, no `+`, two `+` |

- **Loading.** `/preset` lists the presets, and each one can be clicked to
  load it. `/preset <name>` loads one directly.
- **What loading does.** It sets tapes, alphabet, start, final and the rules,
  and suggests a sample input.
- **Protecting typed rules.** If rules already exist, the first
  `/preset <name>` asks for the same line again before replacing them.
- **Loaded rules are ordinary rules**, so a preset can be the starting point
  for a similar defense problem.

## Approaches considered

- **Textual, restyled as a transcript (chosen).** Clicks work everywhere, and
  only `tui.py` changes.
- **A prompt_toolkit inline REPL.** It's truly inline, but the mouse works
  only in the menu, it's a full rewrite, and it adds a new library.
- **Polish plain mode only.** It has no mouse.

## Unchanged

`multitape_tm.py`, `rules.py`, `plain.py` and `main.py`. Plain mode stays the
backup. `mtm` still opens the app.
