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

from rules import buildMachine, parseRule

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
        "sample": "101+11",
    },
}


def presetRules(name):
    """The preset's rules, parsed, as rules.buildMachine takes them."""
    preset = PRESETS[name]
    rules = {}
    for line in preset["rules"]:
        state, read, nextName, write, move = parseRule(line, preset["k"])
        rules[(state, read)] = (nextName, write, move)
    return rules


def presetMachine(name):
    preset = PRESETS[name]
    return buildMachine(preset["k"], preset["sigma"], preset["start"], preset["finals"],
                        presetRules(name))
