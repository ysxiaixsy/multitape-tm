import unittest

from presets import PRESETS, presetMachine


class AddSameTest(unittest.TestCase):
    def test_add_same_adds(self):
        tm = presetMachine("add-same")
        for w, total in {"101+011": "1000", "1+1": "10", "0+0": "0", "11+11": "110",
                         "1111+0001": "10000"}.items():
            with self.subTest(w=w):
                self.assertTrue(tm.deltaHat(w), tm.haltReason)
                self.assertEqual(tm.tapeContents(2), total)

    def test_add_same_rejects_bad_input(self):
        tm = presetMachine("add-same")
        for w in ("10+1", "1+10", "+", "1+", "+1", "11", "1+1+1"):
            with self.subTest(w=w):
                self.assertFalse(tm.deltaHat(w))


class AddAnyTest(unittest.TestCase):
    def test_add_any_adds(self):
        tm = presetMachine("add-any")
        for w, total in {"101+11": "1000", "1+111": "1000", "11+1": "100", "0+0": "0",
                         "110+110": "1100", "1+1": "10"}.items():
            with self.subTest(w=w):
                self.assertTrue(tm.deltaHat(w), tm.haltReason)
                self.assertEqual(tm.tapeContents(2), total)

    def test_add_any_rejects_bad_input(self):
        tm = presetMachine("add-any")
        for w in ("+1", "1+", "+", "11", "1+1+1"):
            with self.subTest(w=w):
                self.assertFalse(tm.deltaHat(w))


class PresetTableTest(unittest.TestCase):
    def test_rule_counts_and_samples(self):
        self.assertEqual(len(PRESETS["add-same"]["rules"]), 21)
        self.assertEqual(len(PRESETS["add-any"]["rules"]), 33)
        for name, preset in PRESETS.items():
            with self.subTest(name=name):
                self.assertTrue(presetMachine(name).deltaHat(preset["sample"]))


if __name__ == "__main__":
    unittest.main()
