# Multitape TM simulator: design

## Context

CMSC 141 final project (UP Visayas, Sir Tej), task XII **Multitape TM**, team
JP + Yuan. Sources: the spec PDF in the repo root
(`cmsc-141-final-proj-general-instructions.pdf`, the doc's `141_project.pdf`)
and the handoff doc https://claude.ai/artifact/8vYRHdbyaL2m7tBRAcqFqU. The repo
has no code yet. Defense is the posted **2026-12-17** slot (the Dec 11 request
has passed).

At the defense the team gets a problem, solves it on paper, **types the
machine into the program**, runs it, and explains the program in plain words.
The instructor's extra rule: the program must *mimic* the machine (states,
tapes, heads, steps), not just compute the result.

## Design

### What the team sees

Type `mtm` and a full-screen, **clickable** terminal app opens, like `claude`
does. Mouse clicks work in Windows Terminal and the VS Code terminal.

```
┌ Multitape TM ───────────────────────────────────────────────────────────┐
│ Tapes [3]  Alphabet [0 1 +]  Start [q0]  Final [qf]                     │
├ Rules ──────────────────────────────────┬ Run ──────────────────────────┤
│ 1  q0, [0,B,B] -> q0, [0,0,B], [R,R,S]  │ Input [101+11    ]  (Run)     │
│ 2  q0, [1,B,B] -> q0, [1,1,B], [R,R,S]  │ ACCEPT '101+11': halted in    │
│ 3  q0, [+,B,B] -> q1, [+,B,B], [R,S,S]  │   final state qf after 14 steps│
│                                         │ step 4 / 14     state q1      │
│ rule [q1 1BB q1 1B1 RSR    ]  (Add)     │ tape 1  B B 1 0 1 [+] 1 1 B B │
│ (Delete)  (Clear all)                   │ tape 2  B B 1 0 [1] B B B B   │
│ move must be L, R or S, got 'X'         │ tape 3  B B [B] B B B B B B   │
│                                         │ (|<) (<) (>) (>|)             │
└─────────────────────────────────────────┴───────────────────────────────┘
```

- **Rules.** Type one rule per line in the rule box, in lesson notation
  `q0, [0,B,B] -> q1, [0,0,B], [R,R,S]` or compact `q0 0BB q1 00B RRS`. Press
  Enter or Add. A bad rule shows why and keeps the text so you can fix it.
  Retyping a rule with the same state and symbols read replaces the old one.
  Clicking a rule loads it into the box. Delete removes the selected rule.
  Clear all takes two presses.
- **Run.** Shows ACCEPT/REJECT, the reason and the final tape contents, so a
  computed answer such as a sum is visible.
- **Step buttons.** `|<` `<` `>` `>|` walk the run: `>` makes the machine take
  one real step. This is what the team clicks through while explaining.
- **Plain fallback.** `mtm --plain` runs the same machine through plain typed
  prompts (`rule 1> …`, `input> …`, a letter menu). It needs nothing beyond
  Python. If Textual isn't installed, `mtm` says so and starts plain mode
  itself.

### Code layout: the spec's two classes, everything else outside them

| File | Role |
|---|---|
| `multitape_tm.py` | `State`, `MultiTapeTM`: the general machine. Nothing machine-specific |
| `rules.py` | Reads a typed rule, writes it back as text, builds the States with `setNext` and constructs the `MultiTapeTM` |
| `plain.py` | Plain prompt session |
| `tui.py` | Clickable Textual app |
| `main.py` | `mtm` entry point: picks the app or plain mode |
| `pyproject.toml` | Declares Textual and the `mtm` command |

### Classes

- `State(name)`: `name`; `next` = dict from the k symbols read (tuple) to
  `(nextState, write tuple, move tuple)`; `delta(symbols)` returns
  `[(nextState, write, move)]` or `[]`; `setNext(read, nextState, write, move)`
  adds or replaces a rule.
- `MultiTapeTM(q, f, sigma=["0","1"], k=None, maxSteps=10000)`: `q`
  (deepcopied), `f`, `sigma`, `k` (taken from the rules if not given),
  `tape` (k lists), `tapeHead` (k positions), `state`, `steps`, `halted`,
  `accepted`, `haltReason`.
  - `load(w)` puts the input on tape 1 and resets the machine.
  - `step()` makes one move: read k symbols, write k, move each head.
  - `deltaHat(w, show=False) -> bool` = `load`, then `step` until the machine
    halts.
  - The app's step buttons call `load`/`step` directly, so the screen always
    shows the real machine, not a recording.

### Decisions

- **Interface:** clickable Textual app plus a plain prompt fallback (your
  pick). One rule per line in both.
- Python 3.14 via `py`. In your terminal, `python` resolves to an MSYS2
  Python with no pip, so every command uses `py`. Textual (8.2.8 on PyPI) is
  the only third-party package, and only `tui.py` uses it. `mtm` is installed
  with `py -m pip install -e .` into your Python 3.14.
- `tapeHead` = list of head positions. The spec's "current state" wording
  reads as a typo.
- Every head starts on the first input cell (index 2, after two blanks). Tape
  1 holds the input, and the other tapes start blank, the same length as
  tape 1.
- The blank symbol is `B` and can't be an input symbol. Symbols are single
  characters. State names have no spaces, commas or brackets.
- The start state is `q[0]`. **Halting:** when no rule fits, the machine
  stops and accepts only if the current state is in `f`. A step limit (10000)
  stops a looping machine with a message.
- Tapes grow on demand and always keep two blanks past the head at each end,
  so they look infinite and never hit an index error.
- `delta` returns the whole move `(p, [Y…], [D…])`, mirroring
  δ(q,[X…]) = (p,[Y…],[D…]), and the list wrapper keeps the spec's list
  shape. `setNext` takes `(read, nextState, write, move)` instead of the
  spec's dict. `show` on `deltaHat` prints each step (borrowed from
  `tableFilling(show)`).

### Approaches considered

How machines get in: **typed (chosen)**, a text file per machine, or a
Python driver per machine. Typing style: **one line per rule (chosen)** rather
than one prompt per field. Interface: **clickable terminal app + plain
fallback (chosen)**, app only (no backup at the defense), or plain prompts
only (nothing to install).

### Out of scope

Nondeterminism, other spec sections, machine files, preset machines, a
browser or window GUI.
