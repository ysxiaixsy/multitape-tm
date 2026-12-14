"""A multitape Turing machine (CMSC 141 final project, section XII).

Two classes, named as the project spec lists them:

- State: one state of the machine, holding its row of the transition table.
- MultiTapeTM: the machine itself, with k tapes, k heads and a current state.

Nothing here knows about any particular machine. A specific machine, such as
binary addition, is only data: States built and wired together outside these
classes, then handed to MultiTapeTM.
"""

from copy import deepcopy

BLANK = "B"  # the blank symbol
PAD = 2  # blanks kept past the head at each end, so every tape looks infinite
MOVES = ("L", "R", "S")  # left, right, stay


class State:
    """One state and its row of the transition table.

    For a k-tape machine, one entry of the row reads k symbols (one under each
    head) and says where to go next, what k symbols to write and which way
    each head moves:

        delta(q, [X1..Xk]) = (p, [Y1..Yk], [D1..Dk])
    """

    def __init__(self, name):
        self.name = name
        # (X1..Xk) -> (next State, (Y1..Yk), (D1..Dk))
        self.next = {}

    def delta(self, symbols):
        """The move for these k symbols, as a one-item list, or [] if there is none."""
        rule = self.next.get(tuple(symbols))
        return [rule] if rule else []

    def setNext(self, read, nextState, write, move):
        """Add the rule for reading `read`, replacing any rule already there."""
        self.next[tuple(read)] = (nextState, tuple(write), tuple(m.upper() for m in move))


class MultiTapeTM:
    """A deterministic Turing machine with k tapes, each with its own head."""

    def __init__(self, q, f, sigma=("0", "1"), k=None, maxSteps=10000):
        self.q = deepcopy(q)  # the states; q[0] is the start state
        self.f = list(f)  # names of the final states
        self.sigma = list(sigma)  # input alphabet
        self.k = k if k is not None else self._tapesFromRules()
        self.maxSteps = maxSteps
        self.valid = self._checkRules()

        self.tape = [[] for _ in range(self.k)]
        self.tapeHead = [0] * self.k  # position of each head on its tape
        self.state = self.q[0]
        self.steps = 0
        self.halted = False
        self.accepted = False
        self.haltReason = ""

    def _tapesFromRules(self):
        for state in self.q:
            for read in state.next:
                return len(read)
        return 1

    def _checkRules(self):
        """Print an error for every rule that doesn't fit k tapes or uses a bad move."""
        valid = True
        for state in self._allStates():
            for read, (_, write, move) in state.next.items():
                if not len(read) == len(write) == len(move) == self.k:
                    print(f"Error: a rule of {state.name} reading {list(read)} does not have "
                          f"{self.k} symbols read, {self.k} written and {self.k} moves")
                    valid = False
                elif any(m not in MOVES for m in move):
                    print(f"Error: a rule of {state.name} reading {list(read)} has a move "
                          f"other than L, R or S")
                    valid = False
        return valid

    def _allStates(self):
        """Every state reachable from q, including ones only named in rules."""
        seen, todo = [], list(self.q)
        while todo:
            state = todo.pop()
            if any(state is s for s in seen):
                continue
            seen.append(state)
            todo.extend(nextState for nextState, _, _ in state.next.values())
        return seen

    def _halt(self, accepted, reason):
        self.halted = True
        self.accepted = accepted
        self.haltReason = reason
        return False

    def load(self, w):
        """Put the input on tape 1, blank the other tapes and reset to the start state."""
        self.tape = [[BLANK] * PAD + list(w) + [BLANK] * PAD]
        for _ in range(self.k - 1):
            self.tape.append([BLANK] * len(self.tape[0]))
        self.tapeHead = [PAD] * self.k  # every head starts on the first input cell
        self.state = self.q[0]
        self.steps = 0
        self.halted = False
        self.accepted = False
        self.haltReason = ""

        if not self.valid:
            return self._halt(False, "the machine has errors")
        for symbol in w:
            if symbol not in self.sigma:
                return self._halt(False, f"'{symbol}' is not in the input alphabet")
        return True

    def step(self):
        """Make one move. Returns False, and records why, once the machine halts."""
        if self.halted:
            return False

        # 1. Read the symbol under every head.
        read = tuple(self.tape[i][self.tapeHead[i]] for i in range(self.k))

        # 2. Look up the rule for those symbols in the current state's row.
        rules = self.state.delta(read)
        if not rules:
            name = self.state.name
            if name in self.f:
                return self._halt(True, f"halted in final state {name} after {self.steps} steps")
            return self._halt(False, f"no rule for {name} reading [{','.join(read)}], "
                                     f"and {name} is not a final state")
        if self.steps == self.maxSteps:
            return self._halt(False, f"stopped after {self.maxSteps} steps: "
                                     f"the machine may be looping")
        nextState, write, move = rules[0]

        # 3. On every tape: write the new symbol, then move that tape's head.
        for i in range(self.k):
            self.tape[i][self.tapeHead[i]] = write[i]
            if move[i] == "L":
                self.tapeHead[i] -= 1
            elif move[i] == "R":
                self.tapeHead[i] += 1
            self._keepBlanksAround(i)

        # 4. Go to the next state.
        self.state = nextState
        self.steps += 1
        return True

    def _keepBlanksAround(self, i):
        """Grow tape i so there are always PAD blanks past its head on each side."""
        if self.tapeHead[i] < PAD:
            self.tape[i][:0] = [BLANK] * (PAD - self.tapeHead[i])
            self.tapeHead[i] = PAD
        while len(self.tape[i]) - 1 - self.tapeHead[i] < PAD:
            self.tape[i].append(BLANK)

    def deltaHat(self, w, show=False):
        """Run the machine on w. True if it halts in a final state."""
        self.load(w)
        if show:
            print(self.configuration())
        while self.step():
            if show:
                print(self.configuration())
        return self.accepted

    def configuration(self):
        """The current step, state, and every tape with its head's cell in [brackets]."""
        lines = [f"step {self.steps}  state {self.state.name}"]
        for i in range(self.k):
            cells = [f"[{c}]" if j == self.tapeHead[i] else c for j, c in enumerate(self.tape[i])]
            lines.append(f"  tape {i + 1}: " + " ".join(cells))
        return "\n".join(lines)

    def tapeContents(self, i):
        """What is written on tape i (counting from 0), without the blanks at either end."""
        return "".join(self.tape[i]).strip(BLANK)
