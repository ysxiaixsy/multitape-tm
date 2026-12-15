<div align="center">

```
▗▄▄▄▄▄▄▄▖
▐ ◉═══◉ ▌
▐▄▟███▙▄▌
```

# multitape-tm

**Type in a k-tape Turing machine, run it, and watch every head move, one step at a time.**

A terminal app in the style of a chat, with a plain-prompt mode as backup.
CMSC 141 final project, section XII (Multitape TM).

</div>

![The app after loading the binary adder, running 101+11 and stepping to step 5 of 11](docs/images/app.svg)

## Contents

- [Quick start](#quick-start)
- [Setup](#setup)
- [Typing a machine](#typing-a-machine)
- [The app](#the-app)
- [Themes](#themes)
- [Presets](#presets)
- [Plain mode](#plain-mode)
- [What the result means](#what-the-result-means)
- [How it works, in plain words](#how-it-works-in-plain-words)
- [Project layout](#project-layout)
- [Run the tests](#run-the-tests)
- [License](#license)

## Quick start

```
py -m pip install -e .
mtm
```

Then, in the app:

```
/preset add-any      load the binary adder (3 tapes, 33 rules)
101+11               run it: ACCEPT, and tape 3 holds the sum 1000
                     press Home, then → to step through it head by head
```

To type your own machine, start with `/tapes 2`, then type one rule per line.
`/help` lists everything.

## Setup

You need Python 3.10 or newer. From this folder:

```
py -m pip install -e .
```

This installs [Textual](https://textual.textualize.io/) (for the app) and adds
the `mtm` command.

On Windows use `py`, not `python`: `python` may run a different Python (for
example MSYS2's) that has no pip.

## Start

| Command | What opens |
|---|---|
| `mtm` | The app: a transcript with one prompt, full screen in the terminal |
| `mtm --plain` | Plain mode: simple typed prompts, no mouse needed |
| `py main.py` | The same as `mtm`, if the `mtm` command isn't found |

If Textual isn't installed, `mtm` says so and starts plain mode instead.
Mouse clicks work in Windows Terminal and the VS Code terminal. Quit the app
with Ctrl+Q.

## Typing a machine

First set the machine up with commands: `/tapes 3`, `/alphabet 0 1 +`
(symbols separated by spaces; it starts as `0 1`), `/start q0` (it starts as
`q0`) and `/final qf`. Or load a [preset](#presets).

Then type one rule per line. Each rule is one transition
δ(q, [X1..Xk]) = (p, [Y1..Yk], [D1..Dk]), in either form:

```
q0, [0,B,B] -> q1, [0,0,B], [R,R,S]
q0 0BB q1 00B RRS
```

Both mean: in state `q0`, reading `0`, `B`, `B` on tapes 1, 2, 3, go to `q1`,
write `0`, `0`, `B`, and move the heads right, right, and stay.

- `B` is the blank. Moves are `L` (left), `R` (right) and `S` (stay), in either case.
- Every symbol is one character. State names have no spaces, commas or brackets.
- Typing a rule for a state and symbols that already have one replaces it.

## The app

The app looks like a chat in the terminal: what you type and the replies
scroll up, and you always type into the prompt box at the bottom.

```
 ▐◉═◉▌ multitape-tm   machine  3 tapes · alphabet 0 1 + · start q0 · final qf · 33 rules
───────────────────────────────────────────────────────────────────────────────

 > 101+11
 ● ACCEPT '101+11': halted in final state qf after 11 steps
   ⎿ tape 1  101+11
     tape 2  101
     tape 3  1000
   step 4/11 · state qy
     tape 1    B  B  1  0  1  + [1] 1  B  B
     tape 2    B  B  1  0 [1] B  B  B  B  B
     tape 3    B  B [B] B  B  B  B  B  B  B
     ‹ first   ‹ prev   next ›   last ›     or ← → Home End with the prompt empty

╭──────────────────────────────────────────────────────────────────────────╮
│ > _                                                                      │
╰──────────────────────────────────────────────────────────────────────────╯
  / for commands · type a rule or an input · ← → step · ↑ earlier lines · ctrl+q quit
```

The header at the top stays put while the transcript scrolls. It shows the
machine you have now: tapes, alphabet, start and final states, and how many
rules. The welcome box shows the app's logo, a cassette tape: two reels
winding a tape back and forth.

What you type decides what happens:

- **A line with spaces, commas or `->` is a rule.** It is added, or it replaces
  the rule with the same state and symbols read. A bad rule says why and stays
  in the prompt so you can fix it.
- **Any other line is an input** and runs right away. `/run` alone runs the
  empty string.
- **A line starting with `/` is a command.** Typing `/` opens a menu of
  commands under the prompt. ↑ ↓ move through it, and Enter or Tab picks one.

| Command | What it does |
|---|---|
| `/help` | Lists the commands and keys |
| `/tapes 3` | Sets the number of tapes |
| `/alphabet 0 1 +` | Sets the input alphabet |
| `/start q0` | Sets the start state |
| `/final qf` | Sets the final states (several: `/final q2 q3`) |
| `/rules` | Lists the rules with their numbers |
| `/delete 2` | Deletes rule 2 |
| `/clear` | Deletes every rule (type it twice) |
| `/run 101+11` | Runs an input; `/run` alone runs the empty string |
| `/preset` | Lists the presets; `/preset add-any` loads one |
| `/theme` | Lists the colour themes; `/theme claude` switches to one |
| `/quit` | Leaves the app (so does Ctrl+Q) |

After a run, with the prompt empty, **← and →** step the machine back and
forward, and **Home** and **End** jump to the start and the end. Each head's
cell is highlighted. **↑ and ↓** bring back earlier lines, and **PgUp and
PgDn** scroll the transcript.

The mouse is optional: you can click a command in the menu, click
`‹ first ‹ prev next › last ›`, click a rule in `/rules` to put it back in
the prompt for editing, and click a preset in `/preset` to load it. Clicks
never take the keyboard away from the prompt.

Changing a rule or a setting after a run freezes that run, because it no
longer matches the machine. Run the input again to step through it.

Colours help you read the transcript:

- A green `●` means it worked, and a red `●` means an error. ACCEPT is green
  and REJECT is red.
- State names are yellow, moves (`L R S`) are magenta, and the blank `B` is grey.
- Commands named in a reply, and the things you can click, are cyan.
- Your own lines, labels and hints are grey.

### Themes

`/theme` lists the colour themes. Click one, or type `/theme <name>`, to
switch. Everything already on screen is recoloured, and the app remembers your
choice next time (in `.multitape-tm.json` in your home folder, not in the
project).

| Theme | Looks like |
|---|---|
| `terminal` | Your terminal's own colours (the default, described above) |
| `claude` | Claude Code's colours: orange logo, amber states, periwinkle commands, soft green and red |
| `mono` | No colour, just bold, italic and underline: good on a projector |
| `phosphor` | An old green-screen terminal, with amber for errors |

## Presets

`/preset` lists the presets, both the built-in ones and the ones you saved.
Click one, or type `/preset <name>`, to load it, then type an input such as
`101+11`.

### Built-in presets

| Preset | What it does | Rules |
|---|---|---|
| `add-same` | Binary addition when both numbers have the same number of bits (`101+011`) | 21 |
| `add-any` | Binary addition for any lengths (`101+11`) | 33 |

Both take `x+y` on tape 1, with each number at least 1 bit. They copy x
onto tape 2, run to the end of y, then add right to left and write the sum on
tape 3. `add-same` rejects numbers of different lengths. Both reject a
missing number (`1+`), no `+` and two `+`.

Loading a preset replaces your rules. If you have rules, type the
`/preset` line twice. A loaded preset's rules are ordinary rules, so you can
edit them.

### Your own presets

| Command | What it does |
|---|---|
| `/preset save mult3 multiply by 3` | Saves the current machine as `mult3`, with a description |
| `/preset mult3` | Loads it |
| `/preset delete mult3` | Deletes it (type it twice) |

- **What's saved:** the tapes, alphabet, start, final states and rules. The
  last input you ran becomes its "try:" sample.
- **Editing:** load the preset, change it, then save it under the same name.
  Saving over a saved preset asks you to type the line twice.
- **The built-in presets** can't be overwritten or deleted. To change one,
  save your edited version under a new name.
- **Names** use letters, digits, `-` and `_`.
- **Where they're kept:** `saved-presets.json` in the project folder. Commit it
  to share your presets with your teammate through GitHub. Rules are stored as
  the lines you'd type, so the file is easy to read. If the file is damaged,
  the app says so and won't save over it.

## Plain mode

Plain mode (`mtm --plain`) is the backup: it needs nothing but Python and no
mouse. It asks for the machine one question at a time, then shows a
menu: `r` run, `a` add/replace rules, `d` delete a rule, `t` table, `s` steps
on/off, `n` new machine, `q` quit. At `input>`, type `-` for the empty string.

## What the result means

- `ACCEPT`: no rule fits, and the machine is in a final state.
- `REJECT`: no rule fits and the state isn't final, or an input symbol isn't
  in the alphabet.
- `stopped after 10000 steps: the machine may be looping`: the machine was
  still running after 10,000 steps, which counts as a reject.

The tape lines under the result show what is left on each tape, so a machine
that computes something (like a sum) shows its answer.

## How it works, in plain words

The code follows the classes the project spec lists:

- **`State`** (`multitape_tm.py`) is one state: one row of the transition
  table on paper. `setNext` fills in an entry of the row. `delta` looks up the
  entry for the symbols the heads are reading.
- **`MultiTapeTM`** (`multitape_tm.py`) is the machine: its states (`q`), its
  final states (`f`), its alphabet (`sigma`), and `k` tapes (`tape`), each
  with its own head (`tapeHead`).

One **step** of the machine:

1. Read the symbol under every head.
2. Look up the rule for those symbols in the current state's row.
3. If there is none, stop: accept if the state is final, reject if not.
4. Otherwise write a new symbol on every tape, move each head on its own
   (left, right or stay), and go to the next state.

**`deltaHat`** puts the input on tape 1 (the other tapes start blank) and
repeats the step until the machine stops. The tapes grow when a head walks
off either end, so they act infinite.

Everything that belongs to one particular machine happens outside the classes.
`rules.py` reads the rules you type, makes the `State`s and wires them with
`setNext`, then builds the `MultiTapeTM`. `presets.py` holds the built-in
preset machines as the same typed rule lines, and saves and loads your own.
`tui.py` (the app) and `plain.py` (plain mode) are the two screens over it, and
`main.py` picks one.

Stepping in the app is the real machine stepping again, not a replay of a
recording: → calls `step()` once, and ← loads the input and steps one fewer
time.

## Project layout

```
multitape_tm.py      State and MultiTapeTM: the machine itself, nothing machine-specific
rules.py             reads typed rules, builds the States and the machine
presets.py           built-in presets, and saving/loading your own
tui.py               the app (Textual)
plain.py             plain mode (standard library only)
main.py              the mtm command: picks the app or plain mode
saved-presets.json   your saved presets (created when you save one)
tests/               unittest suite
docs/                design notes, plans and the README screenshot
LICENSE              MIT
```

## Run the tests

```
py -m unittest discover -s tests -v
```

`tests/test_lesson_machines.py` runs whole machines: a 3-tape binary adder and
a unary copy. They are our own, not the lesson 4.2 versions.
`tests/test_presets.py` checks both preset adders' sums and the inputs they
reject, and saving, loading and deleting your own presets. The tests use a
temporary file, never your `saved-presets.json`.

## License

MIT. See [LICENSE](LICENSE). © 2026 Joseph Patrick Salomeo and Yuan Miguel Birondo.
