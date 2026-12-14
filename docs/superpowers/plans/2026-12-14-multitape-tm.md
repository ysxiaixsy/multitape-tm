# Multitape TM Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Two classes that act out any k-tape deterministic TM step by step, plus an `mtm` command that opens a clickable terminal app (with a plain prompt fallback) for typing a machine and running it.

**Architecture:** `multitape_tm.py` holds only `State` and `MultiTapeTM`. `rules.py` turns typed rules into States and a machine. `plain.py` and `tui.py` are two front ends over `rules.py`, and `main.py` picks one.

**Tech Stack:** Python 3.14 (`py`), standard library, Textual ≥ 8.2 (only in `tui.py`), setuptools for the `mtm` script, `unittest` (with `IsolatedAsyncioTestCase` and Textual's `run_test` pilot for the app).

**Spec:** `docs/superpowers/specs/2026-12-14-multitape-tm-design.md` (the Design section above, saved in Task 0).

## Global Constraints

- Every command uses `py`, never `python`. Tests: `py -m unittest discover -s tests -v` from the repo root.
- Spec names in camelCase, exactly: `State`, `name`, `next`, `delta`, `setNext`, `MultiTapeTM`, `sigma`, `q`, `f`, `tape`, `tapeHead`, `deltaHat`.
- `multitape_tm.py` has exactly two classes and no machine-specific logic. `rules.py` and `plain.py` use only the standard library. Only `tui.py` imports Textual.
- `BLANK = "B"`, `PAD = 2`, moves `L`/`R`/`S`, default sigma `["0","1"]`, default `maxSteps = 10000`.
- Exact `haltReason` strings:
  - `"halted in final state {name} after {n} steps"`
  - `"no rule for {name} reading [{a,b,c}], and {name} is not a final state"`
  - `"'{c}' is not in the input alphabet"`
  - `"stopped after {maxSteps} steps: the machine may be looping"`
  - `"the machine has errors"`
- Result line (both front ends): `ACCEPT '{w}': {haltReason}` or `REJECT '{w}': {haltReason}`, then `tape {i}: {tapeContents}` per tape.
- `configuration()` format: the line `step {n}  state {name}`, then one line per tape: `  tape {i}: ` + cells joined by single spaces, with the head's cell as `[c]`.
- Git: branch `simulator`. Per feature, commit `feat` then `test` then `docs`. Commit by path (`git commit -m "…" -- <paths>`) so the course PDF is never included. No Co-Authored-By trailer. Approving this plan is the go-ahead to commit on `simulator` and to run `py -m pip install -e .`. No push, PR or merge without a separate ask.

## Review Focus

1. A head moving left of the first cell, on any tape → the tape grows and there's no IndexError (Task 1: `test_moving_left_past_the_start_grows_the_tape`).
2. Empty input → every head starts on a blank (Task 1: `test_empty_input_starts_every_head_on_a_blank`; Task 5: Run with an empty box).
3. An input symbol outside sigma → REJECT with a reason, no crash (Task 1: `test_symbol_outside_sigma_is_rejected`).
4. Changing the number of tapes after rules exist → Run refuses with `rule {n} has {m} symbols, but there are {k} tapes`, no crash (Task 5: `test_changing_k_after_rules_blocks_the_run`).
5. Textual missing, or EOF/Ctrl+C in plain mode → plain mode starts / prints `Bye.`, no traceback (Task 4: `test_missing_textual_falls_back_to_plain`; Task 3: `test_end_of_input_exits_cleanly`).

## Prerequisite (Task 6 only)

Lesson 4.2 isn't in the repo. Before Task 6, JP drops the lesson 4.2 PDF/slides into the repo folder (it won't be committed) or pastes slides 17–22. If it isn't there by then, I write a 3-tape adder myself, say so, and label it in the test as not the lesson's.

---

### Task 0: Branch and save the design

- [ ] `git switch -c simulator`
- [ ] Save the Design section as `docs/superpowers/specs/2026-12-14-multitape-tm-design.md`, and the implementation plan as `docs/superpowers/plans/2026-12-14-multitape-tm.md`.
- [ ] `git add -- <both>`, then `git commit -m "docs: add the multitape TM simulator design and plan" -- <both>`

### Task 1: The machine classes

**Files:** Create `multitape_tm.py`, `tests/test_multitape_tm.py`

**Interfaces — Produces:**
- `BLANK = "B"`, `PAD = 2`
- `State(name: str)`; `.name`; `.next: dict[tuple[str,...], tuple[State, tuple[str,...], tuple[str,...]]]`
- `State.delta(symbols) -> list[tuple[State, tuple, tuple]]` (`[]` when there's no rule)
- `State.setNext(read, nextState, write, move) -> None`. Each sequence becomes a tuple, and moves are uppercased.
- `MultiTapeTM(q, f, sigma=("0","1"), k=None, maxSteps=10000)`; attributes `q, f, sigma, k, maxSteps, valid, tape, tapeHead, state, steps, halted, accepted, haltReason`
- `load(w: str) -> bool`: False (halted, with a reason) if the machine is invalid or a symbol isn't in sigma
- `step() -> bool`: True if a move was made. When no rule fits it sets `halted`, `accepted` and `haltReason`. When `steps == maxSteps` and a rule still fits, it halts with the loop reason.
- `deltaHat(w: str, show: bool=False) -> bool`
- `configuration() -> str`; `tapeContents(i: int) -> str` (0-based tape, joined, with blanks stripped at both ends)

- [ ] **Step 1: Write the failing tests.** Use a helper `build(rules, finals, sigma=("0","1"), k=None, maxSteps=10000)`, where `rules` is a list of `(state, read, next, write, move)` strings, creating the States in first-seen order.
  - `test_delta_returns_the_rule_for_the_symbols_read`: `q0.setNext("0B", q1, "01", "RS")` → `q0.delta(("0","B")) == [(q1, ("0","1"), ("R","S"))]`
  - `test_delta_returns_empty_list_when_no_rule_fits`
  - `test_setNext_replaces_an_existing_rule`
  - `test_input_goes_on_tape_1_and_other_tapes_start_blank`: k=2, no rules, `deltaHat("101")` → the tape lines of `configuration()` are `["  tape 1: B B [1] 0 1 B B", "  tape 2: B B [B] B B B B"]`
  - `test_one_step_writes_and_moves_each_tape_independently`: k=3, sigma `["0"]`, rule `("q0","0BB","q1","XYZ","LRS")`, finals `["q1"]` → `deltaHat("0")` is True, and the tape lines are `["  tape 1: B B [B] X B B", "  tape 2: B B Y [B] B B", "  tape 3: B B [Z] B B"]`
  - `test_accepts_when_it_halts_in_a_final_state`: `haltReason == "halted in final state q1 after 1 steps"`
  - `test_rejects_when_it_halts_in_a_non_final_state`: the same machine with finals `[]` → False, `haltReason == "no rule for q1 reading [B,B,Z], and q1 is not a final state"`
  - `test_step_makes_exactly_one_move`: after `load("0")`, `step()` is True, `steps == 1`, `state.name == "q1"`; then `step()` is False and `halted` is True
  - `test_load_resets_the_machine`: run, then `load` again → `steps == 0`, `halted` is False, tape 1 is back to the input
  - `test_moving_left_past_the_start_grows_the_tape`: k=1, three `L` moves on `""` → no exception, `tapeHead[0] == 2`, `tape[0][:2] == ["B","B"]`
  - `test_empty_input_starts_every_head_on_a_blank`
  - `test_symbol_outside_sigma_is_rejected`: `deltaHat("012")` False, `haltReason == "'2' is not in the input alphabet"`
  - `test_looping_machine_stops_at_the_step_limit`: `("q0","B","q0","B","S")`, `maxSteps=50` → False, `steps == 50`, the loop reason
  - `test_k_is_taken_from_the_rules`
  - `test_rule_with_wrong_symbol_count_is_reported`: k=3 with a 2-symbol rule → stdout contains `Error`, `valid` is False, `deltaHat("0")` is False with `"the machine has errors"`
  - `test_show_prints_every_step`: the number of `step ` lines equals `steps + 1`
  - `test_constructor_copies_the_states`
  - `test_tapeContents_strips_blanks`: after the step test, `tapeContents(1) == "Y"`
- [ ] **Step 2:** `py -m unittest tests.test_multitape_tm -v`. Expected: ERROR importing `multitape_tm`.
- [ ] **Step 3: Implement.**
  - The constructor deepcopies `q`, infers `k` from the first rule (default 1), checks each rule's lengths and moves, prints `Error: …` for each bad one, and sets `valid`.
  - `load` places tape 1 as `[B]*PAD + list(w) + [B]*PAD`, with the other tapes all blank at the same length, and sets every head to `PAD`.
  - After each move, pad each tape:
    ```python
    if head < PAD: tape[:0] = [BLANK] * (PAD - head); head = PAD
    while len(tape) - 1 - head < PAD: tape.append(BLANK)
    ```
  - `deltaHat`: `load`. If `show`, print the configuration. Then `while step():` print it again if `show`. Return `accepted`.
- [ ] **Step 4:** `py -m unittest tests.test_multitape_tm -v`. Expected: all PASS.
- [ ] **Step 5:** Commit `feat: add a multitape TM that runs any machine step by step on k tapes` (`multitape_tm.py`), then `test: cover tape loading, independent head moves, halting and the step limit` (`tests/test_multitape_tm.py`).

### Task 2: Reading typed rules and building the machine

**Files:** Create `rules.py`, `tests/test_rules.py`

**Interfaces:**
- Consumes: Task 1's `State`, `MultiTapeTM`.
- Produces:
  - `parseRule(line: str, k: int) -> tuple[str, tuple[str,...], str, tuple[str,...], tuple[str,...]]`. Raises `ValueError(message)`.
  - `parseLeftSide(line: str, k: int) -> tuple[str, tuple[str,...]]`
  - `formatRule(state, read, nextName, write, move) -> str` → `"q0, [0,B,B] -> q1, [0,0,B], [R,R,S]"`
  - `parseAlphabet(text: str) -> list[str]`: empty means `["0","1"]`. Raises `ValueError` containing `B is the blank` or `one character`.
  - `checkRules(rules, k) -> None`: raises `ValueError("rule {n} has {m} symbols, but there are {k} tapes")`
  - `buildMachine(k, sigma, start, finals, rules: dict[tuple[str, tuple], tuple[str, tuple, tuple]]) -> MultiTapeTM`: the start State first, then the others in first-seen order, one `setNext` per rule.
- Parsing: replace `->`, `[`, `]` and `,` with spaces, then split. `3k+2` tokens means the spaced form; 5 tokens with tokens 1, 3 and 4 of length k means the compact form; otherwise `ValueError` containing `expected`. Each symbol must be one char. Moves are uppercased and must be in LRS, otherwise the error contains `L, R or S`. Never strip `+`, `=` or other symbols.

- [ ] **Step 1: Write the failing tests:**
  - `test_parseRule_reads_the_lesson_notation`: `parseRule("q0, [0,B,B] -> q1, [0,0,B], [R,R,S]", 3) == ("q0", ("0","B","B"), "q1", ("0","0","B"), ("R","R","S"))`
  - `test_parseRule_reads_the_compact_form`: `"q0 0BB q1 00B RRS"` gives the same
  - `test_parseRule_accepts_lowercase_moves`
  - `test_parseRule_rejects_the_wrong_symbol_count` (`expected`)
  - `test_parseRule_rejects_a_bad_move` (`L, R or S`)
  - `test_parseRule_keeps_plus_and_equals_as_symbols`
  - `test_parseLeftSide_reads_both_forms`
  - `test_formatRule_round_trips`
  - `test_parseAlphabet_defaults_and_refuses_B`
  - `test_checkRules_reports_a_rule_with_the_wrong_k`
  - `test_buildMachine_puts_the_start_state_first_and_wires_the_rules`: `q0 1 qf 1 R`, finals `["qf"]` → `q[0].name == "q0"`, `deltaHat("1")` is True
- [ ] **Step 2:** `py -m unittest tests.test_rules -v`. Expected: ERROR importing `rules`.
- [ ] **Step 3:** Implement `rules.py`.
- [ ] **Step 4:** `py -m unittest discover -s tests -v`. Expected: all PASS.
- [ ] **Step 5:** Commit `feat: read typed rules in lesson or compact notation and build the machine` (`rules.py`), then `test: cover rule parsing, alphabet checks and machine building` (`tests/test_rules.py`).

### Task 3: Plain prompt session (the fallback)

**Files:** Create `plain.py`, `tests/test_plain.py`

**Interfaces:** Consumes `rules.*` and Task 1's members. Produces `run(ask=input, say=print) -> None`.

Fixed strings:
- Prompts:
  - `"Number of tapes (k): "` (re-asked unless it's an int ≥ 1)
  - `"Input alphabet, separated by spaces [0 1]: "` (re-asked on a `parseAlphabet` error)
  - `"Start state: "`
  - `"Final states, separated by spaces: "`
  - `"rule {n}> "` (an empty line finishes, and n only advances on an accepted rule)
  - the menu prompt `"> "`, with `[r] run  [a] add/replace rules  [d] delete a rule  [t] table  [s] steps on/off  [n] new machine  [q] quit`
  - `"input> "` (empty goes back, `-` runs the empty string)
  - `"delete> "`
- Messages:
  - A replaced rule prints `replaced: {formatRule}`.
  - Exit prints `Bye.`
  - `EOFError`/`KeyboardInterrupt` at a prompt → `Bye.` and return.
  - `KeyboardInterrupt` during a run → `stopped.`
  - Any other exception during a run → `internal error: {e}`, back to the menu.
- Show-steps starts on. The machine is rebuilt before every run.

- [ ] **Step 1: Write the failing tests** with a helper `session(lines) -> str`. It feeds the lines through `ask`, raises `EOFError` when they run out, and records each prompt in the transcript.
  - `test_a_typed_machine_accepts_and_shows_the_final_tapes`: k=2 copy machine (`q0 0B q0 00 RR`, `q0 1B q0 11 RR`, `q0 BB qf BB SS`, finals `qf`), then `r`, `01` → `ACCEPT '01': halted in final state qf after 3 steps` and `tape 2: 01`
  - `test_a_bad_rule_is_refused_and_asked_again`: `rule 1> ` appears twice
  - `test_retyping_a_rule_replaces_it`
  - `test_delete_removes_a_rule`
  - `test_k_that_is_not_a_number_is_asked_again`
  - `test_B_cannot_be_an_input_symbol`
  - `test_dash_runs_the_empty_string`
  - `test_end_of_input_exits_cleanly`
  - `test_ctrl_c_at_a_prompt_exits_cleanly`
- [ ] **Step 2:** `py -m unittest tests.test_plain -v`. Expected: ERROR.
- [ ] **Step 3:** Implement `run`.
- [ ] **Step 4:** `py -m unittest discover -s tests -v`. Expected: all PASS.
- [ ] **Step 5:** Commit `feat: add a plain typed-prompt mode for entering and running a machine` (`plain.py`), then `test: cover the plain prompt session, rule fixes and clean exits` (`tests/test_plain.py`).

### Task 4: The `mtm` command

**Files:** Create `pyproject.toml`, `main.py`, `tests/test_main.py`

**Interfaces:** Produces `main(argv: list[str] | None = None) -> None`.
- `--plain` → `plain.run()`.
- Otherwise `import tui` and call `tui.MultitapeApp().run()`. On `ImportError` it prints `Textual isn't installed, so starting plain mode. To get the app: py -m pip install textual`, then runs `plain.run()`.

`pyproject.toml`:
- `[build-system]`: setuptools ≥ 69
- `[project]`: `name = "multitape-tm"`, `version = "0.1.0"`, `requires-python = ">=3.10"`, `dependencies = ["textual>=8.2"]`
- `[project.scripts]`: `mtm = "main:main"`
- `[tool.setuptools]`: `py-modules = ["multitape_tm", "rules", "plain", "tui", "main"]`

- [ ] **Step 1: Tests** (patch `plain.run` and `builtins.__import__` / `sys.modules`):
  - `test_plain_flag_runs_plain_mode`
  - `test_missing_textual_falls_back_to_plain` (the message is printed and `plain.run` is called)
- [ ] **Step 2:** Run them. Expected: ERROR. **Step 3:** Implement. **Step 4:** `py -m unittest discover -s tests -v`. Expected: PASS.
- [ ] **Step 5:** `py -m pip install -e .`, then `where.exe mtm`. Expected: a path under `Python314\Scripts`. If it isn't on PATH, say so; the README then gives `py main.py` as the way in.
- [ ] **Step 6:** Commit `feat: add the mtm command that opens the app or plain mode` (`pyproject.toml`, `main.py`), then `test: cover mtm's plain flag and fallback` (`tests/test_main.py`).

### Task 5: The clickable app

**Files:** Create `tui.py`, `tests/test_tui.py` (`unittest.skipUnless` Textual is importable)

**Interfaces:**
- Consumes `rules.*`, `load`, `step`, `deltaHat`, `tape`, `tapeHead`, `state`, `steps`, `haltReason`, `tapeContents`.
- Produces `class MultitapeApp(textual.app.App)`, with attributes `rules: dict` (same shape as `buildMachine`), `tm: MultiTapeTM | None`, `totalSteps: int`, `lastInput: str`.
- Widget ids:
  - Inputs: `#k`, `#sigma`, `#start`, `#finals`, `#rule`, `#input`
  - `DataTable` `#rules`
  - Buttons: `#add`, `#delete`, `#clear`, `#run`, `#first`, `#prev`, `#next`, `#last`
  - `Static`s: `#status`, `#result`, `#tapes`

Behavior:
- **Adding rules.** Enter in `#rule` or `#add`: `parseRule` with the current k. On an error, `#status` shows it and `#rule` keeps its text. Otherwise the rule is added or replaced (`#status`: `replaced: …` when it replaced one), the table refreshes and `#rule` clears.
- **Selecting rules.** Clicking a row puts its `formatRule` text in `#rule` and selects it. `#delete` removes the selected rule. `#clear`'s first press shows `press Clear all again to remove every rule`, and the second clears.
- **Running.** `#run` or Enter in `#input` (an empty box means the empty string):
  1. Validate k, `parseAlphabet`, start and `checkRules`, with errors shown in `#status`.
  2. `buildMachine`, then `deltaHat(w)`.
  3. `#result` gets the result line and final tapes, and `totalSteps = tm.steps`.
  4. The view shows the final configuration.
- **Step buttons.**
  - `#first` → `tm.load(w)`
  - `#prev` → `load`, then `step()` × (current − 1)
  - `#next` → `step()` if not halted
  - `#last` → `deltaHat(w)`
  - `#tapes` shows `step {n} / {totalSteps}  state {name}` and one row per tape, with the head cell in reverse video. It's built with `rich.text.Text`, not markup, so symbols like `[` can't break it, and it scrolls horizontally for long tapes.
- **Keys.** `ctrl+q` quits (the Textual default). A footer shows the bindings.

- [ ] **Step 1: Write the failing tests** (`IsolatedAsyncioTestCase`, `async with MultitapeApp().run_test(size=(120, 40)) as pilot`, setting the Input values, then `pilot.click("#id")` / `pilot.press("enter")`):
  - `test_typing_a_rule_adds_it_to_the_table`: `len(app.rules) == 1`, and the table has 1 row
  - `test_a_bad_rule_shows_an_error_and_keeps_the_text`
  - `test_retyping_a_rule_replaces_it`
  - `test_selecting_a_rule_then_delete_removes_it`
  - `test_clear_all_needs_two_presses`
  - `test_run_shows_accept_and_final_tapes`: k=2 copy machine, input `01` → `#result` contains `ACCEPT '01': halted in final state qf after 3 steps` and `tape 2: 01`
  - `test_step_buttons_walk_the_run`: after Run, `#first` → `tm.steps == 0`; `#next` → 1; `#next` → 2; `#prev` → 1; `#last` → 3
  - `test_changing_k_after_rules_blocks_the_run`: `#status` contains `rule 1 has 2 symbols, but there are 3 tapes`, and `tm` is still None
  - `test_bad_alphabet_shows_an_error_instead_of_running`
- [ ] **Step 2:** `py -m unittest tests.test_tui -v`. Expected: ERROR importing `tui`.
- [ ] **Step 3:** Implement `tui.py`: a header row of Inputs, a left pane (rules table, rule box, buttons, status) and a right pane (input row, result, tapes, step buttons).
- [ ] **Step 4:** `py -m unittest discover -s tests -v`. Expected: all PASS.
- [ ] **Step 5:** Manual check: run `mtm` in Windows Terminal, type the k=2 copy machine with the keyboard and mouse, run `0110`, and click through the steps. Take a screenshot and show it to JP.
- [ ] **Step 6:** Commit `feat: add a clickable terminal app for typing, running and stepping through a machine` (`tui.py`), then `test: cover the app's rule editing, runs and step buttons` (`tests/test_tui.py`).

### Task 6: Lesson 4.2 machines as tests

**Files:** Create `tests/test_lesson_machines.py` (rules as lesson-notation strings through `parseRule` and `buildMachine`)

- [ ] Transcribe the 3-tape binary addition (slides 17–19) and one counter function (inc or cpy, slides 20–22) in the lesson's input layout.
- [ ] `test_binary_addition`: (5,3)→`1000`, (3,1)→`100` (final carry), (1,1)→`10`, (0,0)→`0`, (6,6)→`1100`, each read from the tape the lesson writes the sum on. `test_counter_function`: three inputs with the slide's expected outputs.
- [ ] `py -m unittest discover -s tests -v`. If a lesson machine fails, check its `show=True` trace against the slide first. The lesson 4.2 multitape, clr, inc and jz examples have known errors. If the slide is wrong, fix the rule in the test with a comment saying why, and only then debug the program. Expected: all PASS.
- [ ] Commit `test: run the lesson 4.2 adder and counter machines`.

### Task 7: README for running and defending

**Files:** Create `README.md`

- [ ] Sections:
  - **Setup**: `py -m pip install -e .`
  - **Start**: `mtm` / `mtm --plain`, or `py main.py` if `mtm` isn't on PATH
  - **Typing a machine**: both rule forms, blank `B`, moves, the empty input
  - **The screen**: what each pane and button does
  - **What the result means**
  - **How it works, in plain words**:
    - `State` is one row of the paper table.
    - `MultiTapeTM` is the tapes, the heads and the current state.
    - One `step`: read the symbol under every head, look up the rule in the current state's row, stop if there's none (accept if final), otherwise write k symbols, move each head on its own, and go to the next state. `deltaHat` loads the input and steps until it halts.
  - **Run the tests**
- [ ] Commit `docs: explain setup, the app and how one step works` (`README.md`).

## Verification

- `py -m unittest discover -s tests -v` passes after every commit.
- `mtm` opens the app in Windows Terminal:
  - Type the lesson adder by mouse and keyboard and run `101+11`: tape 3 shows `1000`, and the step buttons walk all the steps.
  - A looping machine (`q0 B q0 B S`) reports `stopped after 10000 steps…`.
  - A bad rule shows its error.
- `mtm --plain` runs the same adder. `py main.py` with the MSYS2 `python` (no Textual) falls back to plain mode.
- Team rehearsal (not mine): time typing the adder from paper, and have both partners explain the README's "how it works" without the code.

## Execution

Native, in this session: eight linked tasks on a three-day deadline. Then you decide on push or PR.
