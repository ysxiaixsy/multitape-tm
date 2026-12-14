"""The clickable terminal app that `mtm` opens.

Like plain mode, this is driver code: it reads what the team types, builds the
States with setNext (through rules.buildMachine), and asks the MultiTapeTM to
run. The step buttons call the machine's own load() and step(), so what the
screen shows is always the real machine.
"""

from rich.text import Text
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, HorizontalScroll, Vertical
from textual.widgets import Button, Footer, Header, Input, Label, OptionList, Static
from textual.widgets.option_list import Option

from rules import buildMachine, checkRules, formatRule, parseAlphabet, parseRule

BAD_NAME_MARKS = (" ", ",", "[", "]")


class MultitapeApp(App):
    TITLE = "Multitape TM"
    SUB_TITLE = "type a machine, run it, step through it"
    BINDINGS = [Binding("ctrl+q", "quit", "Quit", priority=True)]  # shown in the footer

    CSS = """
    #machine { height: 3; padding: 0 1; }
    #machine Label { width: auto; padding: 1 1 0 1; }
    #k { width: 10; }
    #sigma, #finals { width: 1fr; }
    #start { width: 16; }
    #panes { height: 1fr; }
    #left, #right { width: 1fr; border: round $primary; padding: 0 1; }
    #rules { height: 1fr; min-height: 4; }
    .row { height: 3; }
    .row Button { min-width: 7; margin-right: 1; }
    #rule, #input { width: 1fr; }
    #status { height: auto; color: $warning; }
    #result { height: auto; margin: 1 0; }
    #tapeview { height: 1fr; }
    #tapes { width: auto; }
    """

    def __init__(self):
        super().__init__()
        self.rules = {}  # (state, read) -> (next state, write, move), as rules.buildMachine takes
        self.tm = None
        self.totalSteps = 0
        self.lastInput = ""
        self._ruleKeys = []  # the rules in list order
        self._selectedKey = None
        self._clearArmed = False

    def compose(self) -> ComposeResult:
        yield Header()
        with Horizontal(id="machine"):
            yield Label("Tapes")
            yield Input(id="k", type="integer", placeholder="k")
            yield Label("Alphabet")
            yield Input(id="sigma", placeholder="0 1")
            yield Label("Start")
            yield Input("q0", id="start")
            yield Label("Final")
            yield Input(id="finals", placeholder="qf (space-separated)")
        with Horizontal(id="panes"):
            with Vertical(id="left"):
                yield OptionList(id="rules")
                yield Input(id="rule", placeholder="q0, [0,B,B] -> q1, [0,0,B], [R,R,S]   or   q0 0BB q1 00B RRS")
                with Horizontal(classes="row"):
                    yield Button("Add", id="add", variant="primary")
                    yield Button("Delete", id="delete")
                    yield Button("Clear all", id="clear", variant="error")
                yield Static("", id="status", markup=False)
            with Vertical(id="right"):
                with Horizontal(classes="row"):
                    yield Input(id="input", placeholder="input string (leave empty for the empty string)")
                    yield Button("Run", id="run", variant="success")
                yield Static("", id="result", markup=False)
                with HorizontalScroll(id="tapeview"):
                    yield Static("", id="tapes", markup=False)
                with Horizontal(classes="row"):
                    yield Button("|<", id="first")
                    yield Button("<", id="prev")
                    yield Button(">", id="next")
                    yield Button(">|", id="last")
        yield Footer()

    def on_mount(self):
        self.query_one("#left").border_title = "Rules  (blank is B, moves are L R S)"
        self.query_one("#right").border_title = "Run"
        self.query_one("#k", Input).focus()
        # A button ignores clicks while its press effect shows; turn the effect off so
        # quick clicks on > (one step each) are never dropped.
        for button in self.query(Button):
            button.active_effect_duration = 0

    # ---- events -------------------------------------------------------

    def on_button_pressed(self, event: Button.Pressed):
        action = event.button.id
        if action != "clear":
            self._clearArmed = False
        handlers = {
            "add": self.addRule, "delete": self.deleteRule, "clear": self.clearRules,
            "run": self.runInput, "first": self.toFirst, "prev": self.toPrevious,
            "next": self.toNext, "last": self.toLast,
        }
        self._safely(handlers[action])

    def on_input_submitted(self, event: Input.Submitted):
        if event.input.id == "rule":
            self._safely(self.addRule)
        elif event.input.id == "input":
            self._safely(self.runInput)

    def on_input_changed(self, event: Input.Changed):
        if event.input.id in ("k", "sigma", "start", "finals"):
            self._forgetRun()

    def on_option_list_option_selected(self, event: OptionList.OptionSelected):
        key = self._ruleKeys[event.option_index]
        self._selectedKey = key
        self.query_one("#rule", Input).value = formatRule(*key, *self.rules[key])
        self._say(f"rule {event.option_index + 1} selected: edit it and press Add, or press Delete")

    def _safely(self, handler):
        """Never let a mistake crash the app during the demo."""
        try:
            handler()
        except Exception as error:
            self._say(f"internal error: {error}")

    def _say(self, message):
        self.query_one("#status", Static).update(message)

    # ---- rules --------------------------------------------------------

    def _tapes(self):
        text = self.query_one("#k", Input).value.strip()
        if not text.isdigit() or int(text) < 1:
            raise ValueError("set the number of tapes first (a whole number, 1 or more)")
        return int(text)

    def addRule(self):
        box = self.query_one("#rule", Input)
        if not box.value.strip():
            self._say("type a rule first")
            return
        try:
            state, read, nextName, write, move = parseRule(box.value, self._tapes())
        except ValueError as error:
            self._say(str(error))
            return
        replaced = (state, read) in self.rules
        self.rules[(state, read)] = (nextName, write, move)
        self._say(f"{'replaced' if replaced else 'added'}: {formatRule(state, read, nextName, write, move)}")
        box.value = ""
        self._selectedKey = None
        self._showRules()

    def deleteRule(self):
        if self._selectedKey not in self.rules:
            self._say("click a rule in the list first, then press Delete")
            return
        removed = self.rules.pop(self._selectedKey)
        self._say(f"deleted: {formatRule(*self._selectedKey, *removed)}")
        self._selectedKey = None
        self._showRules()

    def clearRules(self):
        if not self._clearArmed:
            self._clearArmed = True
            self._say("press Clear all again to remove every rule")
            return
        self._clearArmed = False
        self.rules.clear()
        self._selectedKey = None
        self._showRules()
        self._say("all rules removed")

    def _showRules(self):
        self._forgetRun()
        self._ruleKeys = list(self.rules)
        ruleList = self.query_one("#rules", OptionList)
        ruleList.clear_options()
        ruleList.add_options(
            Option(Text(f"{n:>2}  {formatRule(*key, *self.rules[key])}"))
            for n, key in enumerate(self._ruleKeys, start=1)
        )

    # ---- running ------------------------------------------------------

    def runInput(self):
        w = self.query_one("#input", Input).value.strip()
        try:
            k = self._tapes()
            sigma = parseAlphabet(self.query_one("#sigma", Input).value)
            start = self.query_one("#start", Input).value.strip()
            if not start or any(mark in start for mark in BAD_NAME_MARKS):
                raise ValueError("type the start state's name (no spaces, commas or brackets)")
            finals = self.query_one("#finals", Input).value.split()
            checkRules(self.rules, k)
        except ValueError as error:
            self._say(str(error))
            return
        tm = buildMachine(k, sigma, start, finals, self.rules)
        accepted = tm.deltaHat(w)
        self.tm, self.lastInput, self.totalSteps = tm, w, tm.steps
        lines = [f"{'ACCEPT' if accepted else 'REJECT'} '{w}': {tm.haltReason}"]
        lines += [f"tape {i + 1}: {tm.tapeContents(i)}" for i in range(tm.k)]
        self.query_one("#result", Static).update("\n".join(lines))
        self._say("use |<  <  >  >| to walk through the run")
        self._showMachine()

    def _forgetRun(self):
        """The machine changed, so the last run no longer shows it: drop the run."""
        if self.tm is None:
            return
        self.tm = None
        self.query_one("#result", Static).update("the machine changed: press Run to run it again")
        self.query_one("#tapes", Static).update("")

    def _needRun(self):
        if self.tm is None:
            self._say("run an input first")
            return True
        return False

    def toFirst(self):
        if not self._needRun():
            self.tm.load(self.lastInput)
            self._showMachine()

    def toPrevious(self):
        if not self._needRun():
            target = max(self.tm.steps - 1, 0)
            self.tm.load(self.lastInput)
            for _ in range(target):
                self.tm.step()
            self._showMachine()

    def toNext(self):
        if not self._needRun():
            if not self.tm.step():
                self._say(f"halted: {self.tm.haltReason}")
            self._showMachine()

    def toLast(self):
        if not self._needRun():
            self.tm.deltaHat(self.lastInput)
            self._showMachine()

    def _showMachine(self):
        tm = self.tm
        text = Text()
        text.append(f"step {tm.steps} / {self.totalSteps}    state {tm.state.name}", style="bold")
        if tm.halted:
            text.append("    (halted)", style="italic")
        for i in range(tm.k):
            text.append(f"\ntape {i + 1}   ")
            for j, symbol in enumerate(tm.tape[i]):
                if j == tm.tapeHead[i]:
                    text.append(f"[{symbol}]", style="bold reverse")
                else:
                    text.append(f" {symbol} ")
        self.query_one("#tapes", Static).update(text)
