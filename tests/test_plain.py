import io
import unittest
from contextlib import redirect_stdout
from unittest import mock

import plain

# A 2-tape machine that copies tape 1 onto tape 2, then accepts.
COPY = ["2", "0 1", "q0", "qf", "q0 0B q0 00 RR", "q0 1B q0 11 RR", "q0 BB qf BB SS", ""]


def session(lines):
    """Run plain mode on the typed lines. Returns the transcript as a list of entries."""
    feed = iter(lines)
    transcript = []

    def ask(prompt):
        try:
            line = next(feed)
        except StopIteration:
            transcript.append(prompt)
            raise EOFError
        transcript.append(prompt + line)
        return line

    with redirect_stdout(io.StringIO()):  # the step-by-step trace goes to stdout
        plain.run(ask=ask, say=transcript.append)
    return transcript


def text(transcript):
    return "\n".join(transcript)


class PlainSessionTest(unittest.TestCase):
    def test_a_typed_machine_accepts_and_shows_the_final_tapes(self):
        out = text(session(COPY + ["r", "01"]))
        self.assertIn("ACCEPT '01': halted in final state qf after 3 steps", out)
        self.assertIn("tape 2: 01", out)

    def test_a_bad_rule_is_refused_and_asked_again(self):
        out = session(["2", "", "q0", "qf", "q0 0 q0", ""])
        self.assertEqual(sum(entry.startswith("rule 1> ") for entry in out), 2)
        self.assertIn("expected", text(out))

    def test_retyping_a_rule_replaces_it(self):
        out = text(session(["2", "", "q0", "qf", "q0 0B q0 00 RR", "q0 0B q0 00 RS", ""]))
        self.assertIn("replaced: q0, [0,B] -> q0, [0,0], [R,S]", out)

    def test_delete_removes_a_rule(self):
        out = session(COPY + ["d", "q0 1B", "t"])
        self.assertIn("deleted: q0, [1,B] -> q0, [1,1], [R,R]", text(out))
        lastTable = out[len(out) - 1 - out[::-1].index("> t"):]
        self.assertIn("q0, [0,B] -> q0, [0,0], [R,R]", text(lastTable))
        self.assertNotIn("q0, [1,B]", text(lastTable))

    def test_k_that_is_not_a_number_is_asked_again(self):
        out = session(["three", "2"])
        self.assertEqual(sum(entry.startswith("Number of tapes (k): ") for entry in out), 2)

    def test_B_cannot_be_an_input_symbol(self):
        out = session(["2", "0 B", "0 1"])
        self.assertIn("B is the blank", text(out))
        self.assertEqual(sum(entry.startswith("Input alphabet") for entry in out), 2)

    def test_dash_runs_the_empty_string(self):
        out = text(session(COPY + ["r", "-"]))
        self.assertIn("ACCEPT '': halted in final state qf after 1 steps", out)

    def test_end_of_input_exits_cleanly(self):
        out = session(["2", "0 1", "q0"])
        self.assertEqual(out[-1], "Bye.")

    def test_ctrl_c_at_a_prompt_exits_cleanly(self):
        said = []

        def ask(prompt):
            raise KeyboardInterrupt

        plain.run(ask=ask, say=said.append)
        self.assertEqual(said[-1], "Bye.")

    def test_ctrl_c_during_a_run_goes_back_to_the_input_prompt(self):
        machine = mock.Mock()
        machine.deltaHat.side_effect = KeyboardInterrupt
        with mock.patch.object(plain, "buildMachine", return_value=machine):
            out = session(COPY + ["r", "01", "10"])
        self.assertIn("stopped.", out)
        self.assertEqual(sum(entry.startswith("input> ") for entry in out), 3)


if __name__ == "__main__":
    unittest.main()
