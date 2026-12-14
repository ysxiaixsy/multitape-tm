import unittest

from rules import buildMachine, checkRules, formatRule, parseAlphabet, parseLeftSide, parseRule

COPY_RULE = ("q0", ("0", "B", "B"), "q1", ("0", "0", "B"), ("R", "R", "S"))


class ParseRuleTest(unittest.TestCase):
    def test_parseRule_reads_the_lesson_notation(self):
        self.assertEqual(parseRule("q0, [0,B,B] -> q1, [0,0,B], [R,R,S]", 3), COPY_RULE)

    def test_parseRule_reads_the_compact_form(self):
        self.assertEqual(parseRule("q0 0BB q1 00B RRS", 3), COPY_RULE)

    def test_parseRule_accepts_lowercase_moves(self):
        self.assertEqual(parseRule("q0 0BB q1 00B rrs", 3)[4], ("R", "R", "S"))

    def test_parseRule_rejects_the_wrong_symbol_count(self):
        with self.assertRaisesRegex(ValueError, "expected"):
            parseRule("q0 0B q1 00B RRS", 3)

    def test_parseRule_rejects_a_bad_move(self):
        with self.assertRaisesRegex(ValueError, "L, R or S"):
            parseRule("q0 0BB q1 00B RRX", 3)

    def test_parseRule_keeps_plus_and_equals_as_symbols(self):
        self.assertEqual(parseRule("q0 [+,=,B] -> q0 [+,=,B] [R,R,S]", 3)[1], ("+", "=", "B"))

    def test_parseRule_rejects_a_symbol_longer_than_one_character(self):
        with self.assertRaisesRegex(ValueError, "one character"):
            parseRule("q0, [10,B] -> q1, [0,0], [R,R]", 2)

    def test_parseLeftSide_reads_both_forms(self):
        self.assertEqual(parseLeftSide("q0 0BB", 3), ("q0", ("0", "B", "B")))
        self.assertEqual(parseLeftSide("q0, [0,B,B]", 3), ("q0", ("0", "B", "B")))

    def test_formatRule_round_trips(self):
        self.assertEqual(formatRule(*COPY_RULE), "q0, [0,B,B] -> q1, [0,0,B], [R,R,S]")
        self.assertEqual(parseRule(formatRule(*COPY_RULE), 3), COPY_RULE)


class AlphabetAndCheckTest(unittest.TestCase):
    def test_parseAlphabet_defaults_and_refuses_B(self):
        self.assertEqual(parseAlphabet(""), ["0", "1"])
        self.assertEqual(parseAlphabet(" 0 1 + "), ["0", "1", "+"])
        with self.assertRaisesRegex(ValueError, "B is the blank"):
            parseAlphabet("0 B")
        with self.assertRaisesRegex(ValueError, "one character"):
            parseAlphabet("0 10")

    def test_checkRules_reports_a_rule_with_the_wrong_k(self):
        rules = {("q0", ("0", "B")): ("q1", ("0", "0"), ("R", "R"))}
        checkRules(rules, 2)
        with self.assertRaisesRegex(ValueError, "rule 1 has 2 symbols, but there are 3 tapes"):
            checkRules(rules, 3)


class BuildMachineTest(unittest.TestCase):
    def test_buildMachine_puts_the_start_state_first_and_wires_the_rules(self):
        qf_rule = parseRule("qf 1 qf 1 R", 1)  # a rule out of qf, so qf is seen before q0
        rule = parseRule("q0 1 qf 1 R", 1)
        rules = {(qf_rule[0], qf_rule[1]): qf_rule[2:], (rule[0], rule[1]): rule[2:]}
        tm = buildMachine(1, ["1"], "q0", ["qf"], rules)
        self.assertEqual(tm.q[0].name, "q0")
        self.assertTrue(tm.deltaHat("1"))


if __name__ == "__main__":
    unittest.main()
