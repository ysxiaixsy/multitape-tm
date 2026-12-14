"""Turning typed rules into a machine: the main work, done outside the classes.

A rule is typed on one line, either in the lesson's notation

    q0, [0,B,B] -> q1, [0,0,B], [R,R,S]

or in a compact form with the brackets and commas left out

    q0 0BB q1 00B RRS

Both mean: in state q0, reading 0, B, B on tapes 1, 2, 3, go to q1, write
0, 0, B and move the heads right, right and stay.
"""

from multitape_tm import BLANK, MOVES, MultiTapeTM, State


def _tokens(line):
    for mark in ("->", "[", "]", ","):
        line = line.replace(mark, " ")
    return line.split()


def _symbols(tokens, what):
    for symbol in tokens:
        if len(symbol) != 1:
            raise ValueError(f"each {what} symbol must be one character, got '{symbol}'")
    return tuple(tokens)


def parseRule(line, k):
    """Read one typed rule for a k-tape machine: (state, read, next state, write, move)."""
    t = _tokens(line)
    if len(t) == 3 * k + 2:
        state, read, nextName, write, move = t[0], t[1:1 + k], t[1 + k], t[2 + k:2 + 2 * k], t[2 + 2 * k:]
    elif len(t) == 5 and len(t[1]) == len(t[3]) == len(t[4]) == k:
        state, read, nextName, write, move = t[0], list(t[1]), t[2], list(t[3]), list(t[4])
    else:
        raise ValueError(f"expected: state, {k} symbols read, next state, "
                         f"{k} symbols written, {k} moves")
    move = [m.upper() for m in move]
    for m in move:
        if m not in MOVES:
            raise ValueError(f"move must be L, R or S, got '{m}'")
    return state, _symbols(read, "read"), nextName, _symbols(write, "written"), tuple(move)


def parseLeftSide(line, k):
    """Read just a state and the k symbols it reads, e.g. 'q0 0BB' or 'q0, [0,B,B]'."""
    t = _tokens(line)
    if len(t) == k + 1:
        return t[0], _symbols(t[1:], "read")
    if len(t) == 2 and len(t[1]) == k:
        return t[0], _symbols(list(t[1]), "read")
    raise ValueError(f"expected: state, then the {k} symbols it reads")


def formatRule(state, read, nextName, write, move):
    """Write a rule back in the lesson's notation."""
    return f"{state}, [{','.join(read)}] -> {nextName}, [{','.join(write)}], [{','.join(move)}]"


def parseAlphabet(text):
    """Read the input alphabet, symbols separated by spaces. Empty means 0 and 1."""
    symbols = text.split() or ["0", "1"]
    for symbol in symbols:
        if symbol == BLANK:
            raise ValueError(f"{BLANK} is the blank, so it can't be an input symbol")
        if len(symbol) != 1:
            raise ValueError(f"each input symbol must be one character, got '{symbol}'")
    return symbols


def checkRules(rules, k):
    """Make sure every rule still fits k tapes (k can change after rules are typed)."""
    for n, (_, read) in enumerate(rules, start=1):
        if len(read) != k:
            raise ValueError(f"rule {n} has {len(read)} symbols, but there are {k} tapes")


def buildMachine(k, sigma, start, finals, rules):
    """Create the States, wire them with setNext, and construct the MultiTapeTM.

    rules maps (state, read) to (next state, write, move).
    """
    states = {}

    def get(name):
        if name not in states:
            states[name] = State(name)
        return states[name]

    get(start)  # the start state goes first: MultiTapeTM starts in q[0]
    for (name, read), (nextName, write, move) in rules.items():
        get(name).setNext(read, get(nextName), write, move)
    for name in finals:
        get(name)
    return MultiTapeTM(list(states.values()), finals, sigma, k=k)
