import json
import tempfile
import unittest
from pathlib import Path

from presets import (PRESETS, deletePreset, findPreset, loadSaved, presetMachine, rulesOf,
                     savePreset)

COPY = {
    "title": "copy tape 1 to tape 2",
    "k": 2,
    "sigma": ["0", "1"],
    "start": "q0",
    "finals": ["qf"],
    "rules": ["q0, [0,B] -> q0, [0,0], [R,R]", "q0, [1,B] -> q0, [1,1], [R,R]",
              "q0, [B,B] -> qf, [B,B], [S,S]"],
    "sample": "01",
}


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


class SavedPresetsTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "saved-presets.json"

    def test_a_missing_file_means_no_saved_presets(self):
        self.assertEqual(loadSaved(self.path), {})

    def test_a_saved_preset_is_written_as_readable_rule_lines(self):
        savePreset("cpy", COPY, self.path)
        self.assertEqual(json.loads(self.path.read_text(encoding="utf-8")), {"cpy": COPY})
        self.assertEqual(loadSaved(self.path), {"cpy": COPY})

    def test_a_saved_preset_runs(self):
        savePreset("cpy", COPY, self.path)
        tm = presetMachine("cpy", self.path)
        self.assertTrue(tm.deltaHat("0110"))
        self.assertEqual(tm.tapeContents(1), "0110")

    def test_findPreset_finds_built_in_and_saved_ones(self):
        savePreset("cpy", COPY, self.path)
        self.assertIs(findPreset("add-any", self.path), PRESETS["add-any"])
        self.assertEqual(findPreset("cpy", self.path), COPY)
        self.assertIsNone(findPreset("nope", self.path))

    def test_saving_again_replaces_it(self):
        savePreset("cpy", COPY, self.path)
        savePreset("cpy", dict(COPY, title="new"), self.path)
        self.assertEqual(loadSaved(self.path)["cpy"]["title"], "new")

    def test_deleting_a_saved_preset(self):
        savePreset("cpy", COPY, self.path)
        deletePreset("cpy", self.path)
        self.assertEqual(loadSaved(self.path), {})

    def test_built_in_presets_cannot_be_saved_over_or_deleted(self):
        with self.assertRaisesRegex(ValueError, "built in"):
            savePreset("add-any", COPY, self.path)
        with self.assertRaisesRegex(ValueError, "built in"):
            deletePreset("add-same", self.path)

    def test_deleting_a_preset_that_does_not_exist_says_so(self):
        with self.assertRaisesRegex(ValueError, "no saved preset called nope"):
            deletePreset("nope", self.path)

    def test_names_are_letters_digits_dashes_and_underscores(self):
        for name in ("a,b", "a b", "", "save", "delete", "x/y"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                savePreset(name, COPY, self.path)
        savePreset("My_add-2", COPY, self.path)

    def test_a_broken_file_says_so_and_is_never_overwritten(self):
        self.path.write_text("{not json", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "saved-presets.json"):
            loadSaved(self.path)
        with self.assertRaises(ValueError):
            savePreset("cpy", COPY, self.path)
        self.assertEqual(self.path.read_text(encoding="utf-8"), "{not json")

    def test_rulesOf_reports_a_bad_rule_in_a_saved_preset(self):
        with self.assertRaisesRegex(ValueError, "rule 2"):
            rulesOf(dict(COPY, rules=["q0 0B q0 00 RR", "q0 1B q0 11 RX"]))


if __name__ == "__main__":
    unittest.main()
