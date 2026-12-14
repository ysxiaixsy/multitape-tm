"""Whole machines, typed the way the team types them at the defense.

NOT THE LESSON'S MACHINES: lesson 4.2 (slides 17-22) was not available when
these were written, so both machines below are our own. Replace them with the
lesson's binary addition and counter function once the slides are in hand,
checking each slide for the known errors first.
"""

import unittest

from rules import buildMachine, parseRule

# 3-tape binary addition. Tape 1 holds x+y. The machine copies x onto tape 2,
# runs to the end of y, then adds right to left, writing the sum on tape 3.
# c0 and c1 mean "carry 0" and "carry 1". Once a number runs out its head
# stays put: tape 1 keeps reading + and tape 2 keeps reading B.
ADDER = """
q0 0BB q0 00B RRS
q0 1BB q0 11B RRS
q0 +BB q1 +BB RLS
q1 00B q1 00B RSS
q1 01B q1 01B RSS
q1 0BB q1 0BB RSS
q1 10B q1 10B RSS
q1 11B q1 11B RSS
q1 1BB q1 1BB RSS
q1 B0B c0 B0B LSS
q1 B1B c0 B1B LSS
q1 BBB c0 BBB LSS
c0 00B c0 000 LLL
c0 01B c0 011 LLL
c0 10B c0 101 LLL
c0 11B c1 110 LLL
c0 0BB c0 0B0 LSL
c0 1BB c0 1B1 LSL
c0 +0B c0 +00 SLL
c0 +1B c0 +11 SLL
c0 +BB qf +BB SSS
c1 00B c0 001 LLL
c1 01B c1 010 LLL
c1 10B c1 100 LLL
c1 11B c1 111 LLL
c1 0BB c0 0B1 LSL
c1 1BB c1 1B0 LSL
c1 +0B c0 +01 SLL
c1 +1B c1 +10 SLL
c1 +BB qf +B1 SSL
"""

# Counter-machine cpy on 2 tapes: copy the unary number on tape 1 onto tape 2.
CPY = """
q0 1B q0 11 RR
q0 BB qf BB SS
"""


def machine(text, k, sigma, finals=("qf",)):
    rules = {}
    for line in text.strip().splitlines():
        state, read, nextName, write, move = parseRule(line, k)
        rules[(state, read)] = (nextName, write, move)
    return buildMachine(k, sigma, "q0", list(finals), rules)


class LessonMachinesTest(unittest.TestCase):
    def test_binary_addition(self):
        tm = machine(ADDER, 3, ["0", "1", "+"])
        cases = {"101+11": "1000", "11+1": "100", "1+1": "10", "0+0": "0", "110+110": "1100"}
        for w, total in cases.items():
            with self.subTest(w=w):
                self.assertTrue(tm.deltaHat(w), tm.haltReason)
                self.assertEqual(tm.tapeContents(2), total)
                self.assertEqual(tm.tapeContents(0), w)  # the input is left as it was

    def test_counter_function_cpy(self):
        tm = machine(CPY, 2, ["1"])
        for n in (0, 1, 3):
            with self.subTest(n=n):
                self.assertTrue(tm.deltaHat("1" * n), tm.haltReason)
                self.assertEqual(tm.tapeContents(1), "1" * n)


if __name__ == "__main__":
    unittest.main()
