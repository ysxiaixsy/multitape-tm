# Terminal-style App and Presets Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the paned app with a Claude Code-style transcript and prompt, and add two binary-addition presets.

**Architecture:** `presets.py` holds the preset machines as typed rule lines. `tui.py` is rewritten: a status line, a scrolling transcript of entries, a prompt (an `Input` subclass that hands its arrow keys to the app when empty), a command menu (an `OptionList` that can't take focus), and a hint line. Runs reuse `MultiTapeTM.load/step/deltaHat`.

**Tech Stack:** Python 3.14 via `py`, Textual 8.2 (`ansi-dark` theme), `unittest`.

**Spec:** `docs/superpowers/specs/2026-12-14-terminal-style-app-design.md`

## Global Constraints

- Every Global Constraint of `2026-12-14-multitape-tm.md` still holds: `py` only; the spec names; two classes in `multitape_tm.py`; only `tui.py` imports Textual; the exact `haltReason` strings; the result line `ACCEPT '{w}': {haltReason}`; commit by path; feat → test → docs.
- Branch: keep working on `simulator` (not merged yet).
- App tests run through the `withApp` helper (`asyncio.run`), never `IsolatedAsyncioTestCase`.
- No app widget may take focus except the prompt.

## Review Focus

1. A click on the transcript, a link or the menu → focus stays in the prompt, so typing still works (`test_clicks_keep_the_keyboard_in_the_prompt`).
2. ← → Home End while the prompt has text → they move the cursor, not the machine (`test_arrow_keys_edit_text_when_the_prompt_is_not_empty`).
3. Rules or settings changed after a run → stepping stops and asks for a new run (`test_changing_the_machine_freezes_the_last_run`).
4. A preset loaded over typed rules → asks first (`test_loading_a_preset_over_rules_asks_first`).
5. An input with symbols outside the alphabet → REJECT with a reason, not a rule error (`test_a_word_outside_the_alphabet_is_rejected_as_input`).

---

### Task 1: Presets

**Files:** Create `presets.py`, `tests/test_presets.py`

**Interfaces — Produces:**
- `PRESETS: dict[str, dict]` keyed `"add-same"` and `"add-any"`, each with `title`, `k`, `sigma`, `start`, `finals`, `rules` (list of rule lines) and `sample`.
- `presetRules(name) -> dict` (the parsed rules dict for `buildMachine`).
- `presetMachine(name) -> MultiTapeTM`.

- [ ] Tests:
  - `test_add_same_adds`: `101+011`→`1000`, `1+1`→`10`, `0+0`→`0`, `11+11`→`110`, `1111+0001`→`10000`
  - `test_add_same_rejects_bad_input`: `10+1`, `1+10`, `+`, `1+`, `+1`, `11`, `1+1+1`
  - `test_add_any_adds`: `101+11`→`1000`, `1+111`→`1000`, `11+1`→`100`, `0+0`→`0`, `110+110`→`1100`, `1+1`→`10`
  - `test_add_any_rejects_bad_input`: `+1`, `1+`, `+`, `11`, `1+1+1`
  - `test_rule_counts_and_samples`: 21 and 33 rules, and each sample is accepted
- [ ] RED, then implement with the rule tables from the spec, then GREEN. Commit `feat: add binary addition presets for same and any lengths`, then `test: cover both addition presets' sums and rejections`.

### Task 2: Terminal-style app

**Files:** Rewrite `tui.py`, `tests/test_tui.py`

**Interfaces:**
- Consumes `rules.*`, `presets.*` and the `MultiTapeTM` members.
- Produces `MultitapeApp` with attributes `k`, `sigma`, `start`, `finals`, `rules`, `tm`, `lastInput`, `totalSteps`, `history`.
- Methods: `submit(line)`, `step(where)`, where `where` is one of `first`/`prev`/`next`/`last`.
- Widget ids: `#status`, `#transcript`, `#prompt`, `#menu`, `#hint`. Each `Link` widget's text is its label.

- [ ] Tests (`withApp`; helpers `send(line)` and `said()` for the transcript text):
  - `test_a_rule_before_tapes_asks_for_tapes`
  - `test_typing_a_rule_adds_it`
  - `test_a_bad_rule_says_why_and_goes_back_in_the_prompt`
  - `test_retyping_a_rule_replaces_it`
  - `test_a_word_runs_as_input`: the copy machine with `01` → `ACCEPT '01': halted in final state qf after 3 steps` and `tape 2  01`
  - `test_run_alone_runs_the_empty_string`
  - `test_a_word_outside_the_alphabet_is_rejected_as_input`
  - `test_arrow_keys_step_when_the_prompt_is_empty`: Home → 0, → → 1, → → 2, ← → 1, End → 3
  - `test_arrow_keys_edit_text_when_the_prompt_is_not_empty`
  - `test_step_links_can_be_clicked`
  - `test_slash_opens_the_menu_and_enter_completes`: `/ta` → the menu shows `/tapes`, and Enter → prompt `/tapes `
  - `test_clicking_a_menu_command_runs_it`
  - `test_rules_lists_them_and_clicking_one_puts_it_in_the_prompt`
  - `test_delete_by_number`
  - `test_clear_asks_for_a_second_clear`
  - `test_changing_the_machine_freezes_the_last_run`
  - `test_changing_k_after_rules_blocks_the_run`
  - `test_bad_alphabet_says_why`
  - `test_preset_lists_and_loads`
  - `test_loading_a_preset_over_rules_asks_first`
  - `test_up_arrow_recalls_earlier_lines`
  - `test_unknown_command_says_so`
  - `test_clicks_keep_the_keyboard_in_the_prompt`
- [ ] RED, then implement, then GREEN. Render a screenshot and check it. Commit `feat: redesign the app as a terminal-style transcript with one prompt`, then `test: cover the terminal-style app's prompt, commands, stepping and presets`.

### Task 3: README

- [ ] Rewrite "The app" in `README.md` for the prompt, the commands and the keys, and add the presets. Commit `docs: explain the terminal-style app and the presets`.

## Verification

- `py -m unittest discover -s tests -v` passes in full.
- Rendered screenshot: there are no panes or buttons. The transcript, prompt box and hint line match the spec sketch.
- `mtm --plain` is unchanged.
