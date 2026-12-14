# multitape-tm

A multitape Turing machine you type in and watch run, step by step.
CMSC 141 final project, section XII (Multitape TM).

## Setup

You need Python 3.10 or newer. From this folder:

```
py -m pip install -e .
```

This installs [Textual](https://textual.textualize.io/) (for the clickable app)
and adds the `mtm` command.

On Windows use `py`, not `python`: `python` may run a different Python (for
example MSYS2's) that has no pip.

## Start

| Command | What opens |
|---|---|
| `mtm` | The clickable app, full screen in the terminal |
| `mtm --plain` | Plain mode: simple typed prompts, no mouse needed |
| `py main.py` | The same as `mtm`, if the `mtm` command isn't found |

If Textual isn't installed, `mtm` says so and starts plain mode instead.
Mouse clicks work in Windows Terminal and the VS Code terminal. Quit the app
with Ctrl+Q.

## Typing a machine

Fill in the top row: the number of tapes, the input alphabet (symbols
separated by spaces; empty means `0 1`), the start state and the final states.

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

```
┌ Tapes [2]  Alphabet [0 1]  Start [q0]  Final [qf] ─────────────────────┐
├ Rules ─────────────────────────────┬ Run ─────────────────────────────┤
│  1  q0, [0,B] -> q0, [0,0], [R,R]  │ [0110            ]  (Run)        │
│  2  q0, [1,B] -> q0, [1,1], [R,R]  │ ACCEPT '0110': halted in final   │
│  3  q0, [B,B] -> qf, [B,B], [S,S]  │   state qf after 5 steps         │
│                                    │ tape 1: 0110                     │
│ [rule box                       ]  │ tape 2: 0110                     │
│ (Add) (Delete) (Clear all)         │ step 2 / 5    state q0           │
│ messages and errors show here      │ tape 1   B  B  0  1 [1] 0  B  B  │
│                                    │ tape 2   B  B  0  1 [B] B  B     │
│                                    │ (|<) (<) (>) (>|)                │
└────────────────────────────────────┴──────────────────────────────────┘
```

- **Add**, or Enter in the rule box, adds the rule. A bad rule stays in the box
  with the reason underneath, so you can fix it.
- **Click a rule** to load it back into the box, so you can edit and re-add it,
  or press **Delete** to remove it. **Clear all** needs two presses.
- **Run**, or Enter in the input box, runs the machine on the input. Leave
  the box empty to run the empty string.
- **|<  <  >  >|** walk through the run: to the start, one step back, one step
  forward, to the end. Each head's cell is highlighted.

Plain mode (`mtm --plain`) asks the same questions one at a time, then shows a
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
`setNext`, then builds the `MultiTapeTM`. `tui.py` (the app) and `plain.py`
(plain mode) are the two screens over it, and `main.py` picks one.

## Run the tests

```
py -m unittest discover -s tests -v
```

`tests/test_lesson_machines.py` runs whole machines: a 3-tape binary adder and
a unary copy. They are our own, not the lesson 4.2 versions.
