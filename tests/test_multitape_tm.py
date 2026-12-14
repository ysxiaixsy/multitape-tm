import io
import unittest
from contextlib import redirect_stdout

from multitape_tm import MultiTapeTM, State


def build(rules, finals, sigma=("0", "1"), k=None, maxSteps=10000):
    """Make States in first-seen order from (state, read, next, write, move) strings."""
    states = {}

    def get(name):
        if name not in states:
            states[name] = State(name)
        return states[name]

    for state, read, nxt, write, move in rules:
        get(state).setNext(read, get(nxt), write, move)
    if not states:
        get("q0")
    return MultiTapeTM(list(states.values()), finals, sigma, k=k, maxSteps=maxSteps)


def tapeLines(tm):
    return tm.configuration().splitlines()[1:]


STEP_RULE = [("q0", "0BB", "q1", "XYZ", "LRS")]


class StateTest(unittest.TestCase):
    def test_delta_returns_the_rule_for_the_symbols_read(self):
        q0, q1 = State("q0"), State("q1")
        q0.setNext("0B", q1, "01", "RS")
        self.assertEqual(q0.delta(("0", "B")), [(q1, ("0", "1"), ("R", "S"))])

    def test_delta_returns_empty_list_when_no_rule_fits(self):
        q0 = State("q0")
        q0.setNext("0B", q0, "0B", "RS")
        self.assertEqual(q0.delta(("1", "B")), [])

    def test_setNext_replaces_an_existing_rule(self):
        q0, q1, q2 = State("q0"), State("q1"), State("q2")
        q0.setNext("0", q1, "0", "R")
        q0.setNext("0", q2, "1", "l")
        self.assertEqual(q0.delta(("0",)), [(q2, ("1",), ("L",))])


class MultiTapeTMTest(unittest.TestCase):
    def test_input_goes_on_tape_1_and_other_tapes_start_blank(self):
        tm = build([], [], k=2)
        tm.deltaHat("101")
        self.assertEqual(tapeLines(tm), ["  tape 1: B B [1] 0 1 B B", "  tape 2: B B [B] B B B B"])

    def test_one_step_writes_and_moves_each_tape_independently(self):
        tm = build(STEP_RULE, ["q1"], sigma=["0"], k=3)
        self.assertTrue(tm.deltaHat("0"))
        self.assertEqual(
            tapeLines(tm),
            ["  tape 1: B B [B] X B B", "  tape 2: B B Y [B] B B", "  tape 3: B B [Z] B B"],
        )

    def test_accepts_when_it_halts_in_a_final_state(self):
        tm = build(STEP_RULE, ["q1"], sigma=["0"], k=3)
        tm.deltaHat("0")
        self.assertEqual(tm.haltReason, "halted in final state q1 after 1 steps")

    def test_rejects_when_it_halts_in_a_non_final_state(self):
        tm = build(STEP_RULE, [], sigma=["0"], k=3)
        self.assertFalse(tm.deltaHat("0"))
        self.assertEqual(tm.haltReason, "no rule for q1 reading [B,B,Z], and q1 is not a final state")

    def test_step_makes_exactly_one_move(self):
        tm = build(STEP_RULE, ["q1"], sigma=["0"], k=3)
        self.assertTrue(tm.load("0"))
        self.assertTrue(tm.step())
        self.assertEqual(tm.steps, 1)
        self.assertEqual(tm.state.name, "q1")
        self.assertFalse(tm.step())
        self.assertTrue(tm.halted)
        self.assertEqual(tm.steps, 1)

    def test_load_resets_the_machine(self):
        tm = build(STEP_RULE, ["q1"], sigma=["0"], k=3)
        tm.deltaHat("0")
        tm.load("0")
        self.assertEqual(tm.steps, 0)
        self.assertFalse(tm.halted)
        self.assertEqual(tm.state.name, "q0")
        self.assertEqual(tapeLines(tm)[0], "  tape 1: B B [0] B B")

    def test_moving_left_past_the_start_grows_the_tape(self):
        rules = [("q0", "B", "q1", "B", "L"), ("q1", "B", "q2", "B", "L"), ("q2", "B", "q3", "B", "L")]
        tm = build(rules, ["q3"], k=1)
        self.assertTrue(tm.deltaHat(""))
        self.assertEqual(tm.tapeHead[0], 2)
        self.assertEqual(tm.tape[0][:2], ["B", "B"])

    def test_empty_input_starts_every_head_on_a_blank(self):
        tm = build([], [], k=2)
        tm.deltaHat("")
        lines = tapeLines(tm)
        self.assertTrue(lines[0].startswith("  tape 1: B B [B]"))
        self.assertTrue(lines[1].startswith("  tape 2: B B [B]"))

    def test_symbol_outside_sigma_is_rejected(self):
        tm = build([("q0", "0", "q0", "0", "R")], ["q0"], k=1)
        self.assertFalse(tm.deltaHat("012"))
        self.assertEqual(tm.haltReason, "'2' is not in the input alphabet")

    def test_looping_machine_stops_at_the_step_limit(self):
        tm = build([("q0", "B", "q0", "B", "S")], ["q0"], k=1, maxSteps=50)
        self.assertFalse(tm.deltaHat(""))
        self.assertEqual(tm.steps, 50)
        self.assertEqual(tm.haltReason, "stopped after 50 steps: the machine may be looping")

    def test_k_is_taken_from_the_rules(self):
        tm = build([("q0", "0B", "q0", "0B", "RS")], [])
        self.assertEqual(tm.k, 2)

    def test_rule_with_wrong_symbol_count_is_reported(self):
        out = io.StringIO()
        with redirect_stdout(out):
            tm = build([("q0", "0B", "q1", "0B", "RS")], ["q1"], k=3)
        self.assertIn("Error", out.getvalue())
        self.assertFalse(tm.valid)
        self.assertFalse(tm.deltaHat("0"))
        self.assertEqual(tm.haltReason, "the machine has errors")

    def test_show_prints_every_step(self):
        rules = [("q0", "0B", "q0", "00", "RR"), ("q0", "BB", "q1", "BB", "SS")]
        tm = build(rules, ["q1"], k=2)
        out = io.StringIO()
        with redirect_stdout(out):
            tm.deltaHat("00", show=True)
        stepLines = [line for line in out.getvalue().splitlines() if line.startswith("step ")]
        self.assertEqual(len(stepLines), tm.steps + 1)

    def test_constructor_copies_the_states(self):
        q0, q1 = State("q0"), State("q1")
        q0.setNext("0", q1, "0", "R")
        tm = MultiTapeTM([q0, q1], ["q1"], ["0"])
        q0.setNext("0", q0, "0", "R")
        self.assertTrue(tm.deltaHat("0"))

    def test_tapeContents_strips_blanks(self):
        tm = build(STEP_RULE, ["q1"], sigma=["0"], k=3)
        tm.deltaHat("0")
        self.assertEqual(tm.tapeContents(1), "Y")


if __name__ == "__main__":
    unittest.main()
