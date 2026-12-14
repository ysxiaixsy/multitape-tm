"""Ready-made machines, written as the rule lines you would type.

Both adders take x+y on tape 1 (x and y in binary, each at least 1 bit),
copy x onto tape 2, run to the end of y, then add right to left and write
the sum on tape 3.

States:
  q0  x must start with a bit          qx  copy the rest of x onto tape 2
  qy  y must start with a bit          q1  run to the end of y
  c0  adding, carry 0                  c1  adding, carry 1
  qf  final
"""

import json
import re
from pathlib import Path

from rules import buildMachine, parseRule

# Presets you save go here, next to the code, so they travel with the project in git.
SAVED_FILE = Path(__file__).with_name("saved-presets.json")
NAME_PATTERN = re.compile(r"[A-Za-z0-9_-]+")
RESERVED_NAMES = ("save", "delete")

_COPY_X = [
    "q0 0BB qx 00B RRS",
    "q0 1BB qx 11B RRS",
    "qx 0BB qx 00B RRS",
    "qx 1BB qx 11B RRS",
]

# Run to the end of y. Tape 2 waits on the last bit of x.
_TO_END_OF_Y = [
    "q1 00B q1 00B RSS",
    "q1 01B q1 01B RSS",
    "q1 10B q1 10B RSS",
    "q1 11B q1 11B RSS",
    "q1 B0B c0 B0B LSS",
    "q1 B1B c0 B1B LSS",
]

# Add one bit of x and one bit of y with the carry, right to left.
_ADD_BITS = [
    "c0 00B c0 000 LLL",
    "c0 01B c0 011 LLL",
    "c0 10B c0 101 LLL",
    "c0 11B c1 110 LLL",
    "c1 00B c0 001 LLL",
    "c1 01B c1 010 LLL",
    "c1 10B c1 100 LLL",
    "c1 11B c1 111 LLL",
]

# Both numbers used up (tape 1 back on +, tape 2 on the blank before x).
_FINISH = [
    "c0 +BB qf +BB SSS",
    "c1 +BB qf +B1 SSL",
]

# Only for different lengths: one number is used up, the other isn't.
# The used-up side's head stays put and counts as 0.
_ONE_SIDE_LEFT = [
    "c0 0BB c0 0B0 LSL",
    "c0 1BB c0 1B1 LSL",
    "c0 +0B c0 +00 SLL",
    "c0 +1B c0 +11 SLL",
    "c1 0BB c0 0B1 LSL",
    "c1 1BB c1 1B0 LSL",
    "c1 +0B c0 +01 SLL",
    "c1 +1B c1 +10 SLL",
]

PRESETS = {
    "add-same": {
        "title": "binary addition, both numbers the same length (each at least 1 bit)",
        "k": 3,
        "sigma": ["0", "1", "+"],
        "start": "q0",
        "finals": ["qf"],
        # Same length: when y ends, x ends too, so no rule ever sees one side used up
        # and unequal lengths are rejected. A y with no bits is caught the same way.
        "rules": _COPY_X + ["qx +BB q1 +BB RLS"] + _TO_END_OF_Y + _ADD_BITS + _FINISH,
        "notes": "x+y on tape 1, x copied to tape 2, the sum written on tape 3",
        "sample": "101+011",
    },
    "add-any": {
        "title": "binary addition, any lengths (each at least 1 bit)",
        "k": 3,
        "sigma": ["0", "1", "+"],
        "start": "q0",
        "finals": ["qf"],
        "rules": _COPY_X + [
            "qx +BB qy +BB RLS",
            "qy 00B q1 00B RSS",
            "qy 01B q1 01B RSS",
            "qy 10B q1 10B RSS",
            "qy 11B q1 11B RSS",
        ] + _TO_END_OF_Y + _ADD_BITS + _ONE_SIDE_LEFT + _FINISH,
        "notes": "x+y on tape 1, x copied to tape 2, the sum written on tape 3",
        "sample": "101+11",
    },
}


def rulesOf(preset):
    """A preset's rule lines, parsed, as rules.buildMachine takes them."""
    rules = {}
    for n, line in enumerate(preset["rules"], 1):
        try:
            state, read, nextName, write, move = parseRule(line, preset["k"])
        except ValueError as error:
            raise ValueError(f"rule {n} of the preset: {error}") from None
        rules[(state, read)] = (nextName, write, move)
    return rules


def presetRules(name, path=SAVED_FILE):
    return rulesOf(findPreset(name, path))


def presetMachine(name, path=SAVED_FILE):
    preset = findPreset(name, path)
    return buildMachine(preset["k"], preset["sigma"], preset["start"], preset["finals"],
                        rulesOf(preset))


def loadSaved(path=SAVED_FILE):
    """The saved presets by name; none if the file doesn't exist yet."""
    path = Path(path)
    if not path.exists():
        return {}
    try:
        saved = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(saved, dict):
            raise ValueError("it should hold presets by name")
    except (ValueError, OSError) as error:
        raise ValueError(f"{path.name} can't be read ({error}), so it is left as it is") from None
    return saved


def findPreset(name, path=SAVED_FILE):
    """A built-in or saved preset, or None. Built-in names come first."""
    if name in PRESETS:
        return PRESETS[name]
    return loadSaved(path).get(name)


def checkPresetName(name):
    if name in PRESETS:
        raise ValueError(f"{name} is built in, so it can't be changed; save under another name")
    if not NAME_PATTERN.fullmatch(name) or name in RESERVED_NAMES:
        raise ValueError("a preset name is letters, digits, - and _ "
                         "(and not save or delete), like mult3")


def savePreset(name, preset, path=SAVED_FILE):
    """Save (or replace) a preset. Refuses to touch a file it can't read."""
    checkPresetName(name)
    saved = loadSaved(path)
    saved[name] = preset
    _write(saved, path)


def deletePreset(name, path=SAVED_FILE):
    if name in PRESETS:
        raise ValueError(f"{name} is built in, so it can't be deleted")
    saved = loadSaved(path)
    if name not in saved:
        raise ValueError(f"there is no saved preset called {name}")
    del saved[name]
    _write(saved, path)


def _write(saved, path):
    Path(path).write_text(json.dumps(saved, indent=2, ensure_ascii=False) + "\n",
                          encoding="utf-8")
