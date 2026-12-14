"""Plain mode: type a machine at simple prompts and run it. Needs only Python.

This is the backup for the clickable app (`mtm --plain`).
"""

from rules import buildMachine, formatRule, parseAlphabet, parseLeftSide, parseRule

RULE_HELP = """Type one rule per line, then an empty line:
  q0, [0,B,B] -> q1, [0,0,B], [R,R,S]     or     q0 0BB q1 00B RRS
  Blank is B. Moves are L, R, S."""

MENU = "[r] run  [a] add/replace rules  [d] delete a rule  [t] table  [s] steps on/off  [n] new machine  [q] quit"

BAD_NAME_MARKS = (" ", ",", "[", "]")


def run(ask=input, say=print):
    """The whole session. Ctrl+C or end of input at any prompt ends it cleanly."""
    try:
        _session(ask, say)
    except (EOFError, KeyboardInterrupt):
        pass
    say("Bye.")


def _session(ask, say):
    say("Multitape Turing machine (plain mode)")
    machine = _newMachine(ask, say)
    show = True
    while True:
        say(MENU)
        command = ask("> ").strip().lower()
        if command == "r":
            _runInputs(ask, say, machine, show)
        elif command == "a":
            say(RULE_HELP)
            _enterRules(ask, say, machine)
        elif command == "d":
            _deleteRule(ask, say, machine)
        elif command == "t":
            _showTable(say, machine)
        elif command == "s":
            show = not show
            say(f"steps {'on' if show else 'off'}")
        elif command == "n":
            machine = _newMachine(ask, say)
        elif command == "q":
            return
        else:
            say("type one of r, a, d, t, s, n, q")


def _newMachine(ask, say):
    machine = {"k": _askTapes(ask, say), "sigma": _askAlphabet(ask, say)}
    machine["start"] = _askStart(ask, say)
    machine["finals"] = ask("Final states, separated by spaces: ").split()
    machine["rules"] = {}
    say(RULE_HELP)
    _enterRules(ask, say, machine)
    _showTable(say, machine)
    return machine


def _askTapes(ask, say):
    while True:
        answer = ask("Number of tapes (k): ").strip()
        if answer.isdigit() and int(answer) >= 1:
            return int(answer)
        say("  the number of tapes must be a whole number, 1 or more")


def _askAlphabet(ask, say):
    while True:
        try:
            return parseAlphabet(ask("Input alphabet, separated by spaces [0 1]: "))
        except ValueError as error:
            say(f"  {error}")


def _askStart(ask, say):
    while True:
        name = ask("Start state: ").strip()
        if name and not any(mark in name for mark in BAD_NAME_MARKS):
            return name
        say("  a state name can't be empty or contain spaces, commas or brackets")


def _enterRules(ask, say, machine):
    rules, k = machine["rules"], machine["k"]
    while True:
        line = ask(f"rule {len(rules) + 1}> ").strip()
        if not line:
            return
        try:
            state, read, nextName, write, move = parseRule(line, k)
        except ValueError as error:
            say(f"  {error}")
            continue
        if (state, read) in rules:
            say(f"replaced: {formatRule(state, read, nextName, write, move)}")
        rules[(state, read)] = (nextName, write, move)


def _deleteRule(ask, say, machine):
    line = ask("delete> ").strip()
    if not line:
        return
    try:
        key = parseLeftSide(line, machine["k"])
    except ValueError as error:
        say(f"  {error}")
        return
    if key not in machine["rules"]:
        say("  there is no rule for that state and those symbols")
        return
    say(f"deleted: {formatRule(*key, *machine['rules'].pop(key))}")


def _showTable(say, machine):
    if not machine["rules"]:
        say("(no rules yet)")
    for n, ((state, read), rest) in enumerate(machine["rules"].items(), start=1):
        say(f"{n:>3}  {formatRule(state, read, *rest)}")


def _runInputs(ask, say, machine, show):
    while True:
        w = ask("input> ").strip()
        if not w:
            return
        if w == "-":
            w = ""
        try:
            tm = buildMachine(machine["k"], machine["sigma"], machine["start"],
                              machine["finals"], machine["rules"])
            accepted = tm.deltaHat(w, show=show)
        except KeyboardInterrupt:
            say("stopped.")
            continue
        except Exception as error:  # never crash the demo
            say(f"internal error: {error}")
            return
        say(f"{'ACCEPT' if accepted else 'REJECT'} '{w}': {tm.haltReason}")
        for i in range(tm.k):
            say(f"  tape {i + 1}: {tm.tapeContents(i)}")
