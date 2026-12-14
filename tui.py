"""The terminal-style app: a running transcript above one prompt.

Type a rule, an input to run, or a /command into the prompt. Clicks work on the
command menu, the step links, the rules list and the presets list, but every one
of those also works from the keyboard.
"""

import dataclasses
import json
from pathlib import Path

from rich.style import Style
from rich.text import Span, Text
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.theme import BUILTIN_THEMES
from textual.containers import Horizontal, VerticalScroll
from textual.widgets import Input, OptionList, Static
from textual.widgets.option_list import Option

from presets import (PRESETS, SAVED_FILE, checkPresetName, deletePreset, findPreset, loadSaved,
                     rulesOf, savePreset)
from rules import buildMachine, checkRules, formatRule, parseAlphabet, parseRule

HINT = "/ for commands · type a rule or an input · ← → step · ↑ earlier lines · ctrl+q quit"
BAD_NAME_MARKS = (",", "[", "]")
RULE_MARKS = (" ", ",", "->")

# name: (what to type after it, what it does, completed into the prompt when picked from the menu)
COMMANDS = {
    "/help": ("", "show the commands and keys", False),
    "/tapes": ("<k>", "set the number of tapes", True),
    "/alphabet": ("<symbols>", "set the input alphabet, like 0 1 +", True),
    "/start": ("<state>", "set the start state", True),
    "/final": ("<states>", "set the final states", True),
    "/rules": ("", "list the rules (click one to edit it)", False),
    "/delete": ("<n>", "delete rule n", True),
    "/clear": ("", "delete every rule", False),
    "/run": ("[input]", "run an input (nothing after it runs the empty string)", True),
    "/preset": ("[name]", "list, load, save or delete presets", False),
    "/theme": ("[name]", "list or switch colour themes", False),
    "/quit": ("", "leave the app", False),
}


COMMAND_PATTERN = r"(?<![\w/])/[a-z]+"
ROLES = ("muted", "state", "move", "command", "ok", "error", "accept", "reject", "head",
         "logo", "reel")

# Each theme gives every role a Rich style, and the screen's frame colours (css).
THEMES = {
    "terminal": {
        "about": "your terminal's own colours",
        "roles": {"muted": "bright_black", "state": "yellow", "move": "bright_magenta",
                  "command": "bright_cyan", "ok": "green", "error": "red",
                  "accept": "bold green", "reject": "bold red", "head": "bold reverse",
                  "logo": "bright_yellow", "reel": "bold white"},
        "css": {"mtm-muted": "ansi_bright_black", "mtm-frame": "ansi_bright_black",
                "mtm-accent": "ansi_bright_cyan"},
    },
    "claude": {
        "about": "Claude Code's colours: orange, amber, periwinkle and soft green",
        "roles": {"muted": "#999999", "state": "#ffc107", "move": "#fd5db1",
                  "command": "#b1b9f9", "ok": "#4eba65", "error": "#ff6b80",
                  "accept": "bold #4eba65", "reject": "bold #ff6b80", "head": "bold reverse",
                  "logo": "#d77757", "reel": "bold #ffffff"},
        "css": {"mtm-muted": "#999999", "mtm-frame": "#888888", "mtm-accent": "#b1b9f9"},
    },
    "mono": {
        "about": "no colour, just bold, italic and underline (good on a projector)",
        "roles": {"muted": "dim", "state": "bold", "move": "italic", "command": "underline",
                  "ok": "bold", "error": "bold", "accept": "bold", "reject": "bold underline",
                  "head": "bold reverse", "logo": "bold", "reel": "bold"},
        "css": {"mtm-muted": "ansi_bright_black", "mtm-frame": "ansi_bright_black",
                "mtm-accent": "ansi_default"},
    },
    "phosphor": {
        "about": "an old green-screen terminal, with amber for errors",
        "roles": {"muted": "#2f8f46", "state": "bold #b6ffbf", "move": "#7dff8f",
                  "command": "underline #5cff7a", "ok": "#33ff66", "error": "#ffb000",
                  "accept": "bold #33ff66", "reject": "bold #ffb000", "head": "bold reverse",
                  "logo": "#33ff66", "reel": "bold #d8ffd8"},
        "css": {"mtm-muted": "#2f8f46", "mtm-frame": "#2f8f46", "mtm-accent": "#5cff7a"},
        "foreground": "#33ff66",
    },
}
DEFAULT_THEME = "terminal"
SETTINGS_FILE = Path.home() / ".multitape-tm.json"  # your own choices, kept out of the project
_palette = THEMES[DEFAULT_THEME]["roles"]


def paint(role):
    """The current theme's style for a role, tagged with the role so it can be recoloured."""
    return Style.parse(_palette[role]) + Style(meta={"role": role})


def _repaint(style):
    if isinstance(style, Style) and "role" in style.meta:
        return paint(style.meta["role"])
    return style


def recolour(text):
    """The same text with every tagged piece in the current theme's colours."""
    new = text.copy()
    new.style = _repaint(text.style)
    new.spans = [Span(span.start, span.end, _repaint(span.style)) for span in text.spans]
    return new


def _usePalette(name):
    global _palette
    _palette = THEMES[name]["roles"]


def textualTheme(name):
    theme = THEMES[name]
    base = BUILTIN_THEMES["ansi-dark"]
    extra = {"foreground": theme["foreground"]} if "foreground" in theme else {}
    return dataclasses.replace(base, name=f"mtm-{name}",
                               variables={**base.variables, **theme["css"]}, **extra)


# The app's mascot: a cassette tape, two reels winding one tape back and forth.
LOGO = "▗▄▄▄▄▄▄▄▖\n▐ ◉═══◉ ▌\n▐▄▟███▙▄▌"


def logoText():
    text = Text()
    for char in LOGO:
        if char == "◉":
            text.append(char, style=paint("reel"))
        elif char == "═":
            text.append(char, style=paint("muted"))
        else:
            text.append(char, style=paint("logo"))
    return text


def plural(n, word):
    return f"{n} {word}" if n == 1 else f"{n} {word}s"


def symbolsText(text, symbols):
    text.append("[")
    for n, symbol in enumerate(symbols):
        if n:
            text.append(",")
        text.append(symbol, style=paint("muted") if symbol == "B" else None)
    text.append("]")


def ruleText(state, read, nextName, write, move):
    """A rule as rules.formatRule writes it, with states, moves and blanks coloured."""
    text = Text()
    text.append(state, style=paint("state"))
    text.append(", ")
    symbolsText(text, read)
    text.append(" -> ")
    text.append(nextName, style=paint("state"))
    text.append(", ")
    symbolsText(text, write)
    text.append(", [")
    for n, direction in enumerate(move):
        if n:
            text.append(",")
        text.append(direction, style=paint("move"))
    text.append("]")
    return text


class Link(Static):
    """Clickable text in the transcript. It can't take focus, so typing stays in the prompt."""

    def __init__(self, label, onClick, **kwargs):
        super().__init__(label, markup=False, **kwargs)
        self.label = label.plain if isinstance(label, Text) else label
        self.onClick = onClick

    def on_click(self, event):
        event.stop()
        self.onClick()


class Prompt(Input):
    """The one place you type. With the prompt empty, ← → Home End step through the last run."""

    BINDINGS = [
        Binding("up", "older", show=False),
        Binding("down", "newer", show=False),
        Binding("tab", "complete", show=False),
        Binding("escape", "dismiss", show=False),
    ]

    def action_cursor_left(self, select=False):
        if self.value:
            super().action_cursor_left(select)
        else:
            self.app.step("prev")

    def action_cursor_right(self, select=False):
        if self.value:
            super().action_cursor_right(select)
        else:
            self.app.step("next")

    def action_home(self, select=False):
        if self.value:
            super().action_home(select)
        else:
            self.app.step("first")

    def action_end(self, select=False):
        if self.value:
            super().action_end(select)
        else:
            self.app.step("last")

    def action_older(self):
        self.app.moveUp()

    def action_newer(self):
        self.app.moveDown()

    def action_complete(self):
        self.app.pickHighlighted()

    def action_dismiss(self):
        self.app.dismiss()


class MultitapeApp(App):
    TITLE = "multitape-tm"
    BINDINGS = [
        Binding("ctrl+q", "quit", "Quit", priority=True),
        Binding("pageup", "scroll_transcript(-1)", show=False),
        Binding("pagedown", "scroll_transcript(1)", show=False),
    ]
    CSS = """
    Screen { color: $foreground; }
    #status { height: 2; padding: 0 1; color: $foreground;
              border-bottom: solid $mtm-frame; }
    #transcript { height: 1fr; padding: 0 1; scrollbar-size-vertical: 1;
                  scrollbar-color: $mtm-muted; scrollbar-color-hover: $foreground;
                  scrollbar-color-active: $foreground; scrollbar-background: ansi_default;
                  scrollbar-background-hover: ansi_default;
                  scrollbar-background-active: ansi_default; }
    #welcome { width: auto; height: auto; border: round $mtm-frame; padding: 0 1;
               margin: 1 0; }
    #logo { width: auto; margin-right: 2; }
    #welcome-text { width: auto; }
    .echo { margin-top: 1; color: $mtm-muted; }
    .note { padding-left: 2; color: $mtm-muted; }
    .machine { padding-left: 2; }
    .links { height: 1; padding-left: 4; }
    .links Link { width: auto; margin-right: 3; }
    .list { height: auto; padding-left: 4; }
    Link { color: $foreground; }
    Link:hover { text-style: underline; }
    #promptbox { height: 3; border: round $mtm-frame; padding: 0 1; }
    #caret { width: 2; color: $foreground; }
    #prompt { background: transparent; }
    #menu { display: none; height: auto; max-height: 12; border: none; padding: 0 2;
            background: transparent; }
    #menu > .option-list--option-highlighted { background: transparent; color: $mtm-accent;
                                               text-style: bold; }
    #hint { height: 1; padding: 0 2; color: $mtm-muted; }
    """

    def __init__(self, savedPath=SAVED_FILE, settingsPath=SETTINGS_FILE):
        super().__init__()
        self.savedPath = savedPath  # where /preset save writes
        self.settingsPath = Path(settingsPath)  # where /theme remembers your choice
        self.themeName = self._savedTheme()
        _usePalette(self.themeName)
        for name in THEMES:
            self.register_theme(textualTheme(name))
        self.k = None
        self.sigma = ["0", "1"]
        self.start = "q0"
        self.finals = []
        self.rules = {}  # (state, read) -> (next, write, move), in the order they were typed
        self.tm = None  # the last run's machine, while it still matches the rules
        self.lastInput = None  # the last input run, kept as a saved preset's sample
        self.totalSteps = 0
        self.history = []
        self.historyIndex = 0
        self.armed = None  # a /clear or /preset line waiting to be typed again
        self.runView = None
        self.stepLinks = None
        self._recalled = None

    def compose(self) -> ComposeResult:
        yield Static(id="status", markup=False)
        with VerticalScroll(id="transcript", can_focus=False):
            with Horizontal(id="welcome"):
                yield Static(logoText(), id="logo", markup=False)
                yield Static(self._welcome(), id="welcome-text", markup=False)
        with Horizontal(id="promptbox"):
            yield Static(">", id="caret")
            yield Prompt(placeholder="type a rule, an input to run, or / for commands",
                         id="prompt", compact=True)
        menu = OptionList(id="menu")
        menu.can_focus = False
        yield menu
        yield Static(HINT, id="hint", markup=False)

    def get_theme_variable_defaults(self):
        """The frame colours of the default theme, so the CSS can name them before mounting."""
        return dict(THEMES[DEFAULT_THEME]["css"])

    def on_mount(self):
        self.theme = f"mtm-{self.themeName}"
        self._showStatus()
        self.prompt.focus()

    @property
    def prompt(self):
        return self.query_one("#prompt", Prompt)

    @property
    def menu(self):
        return self.query_one("#menu", OptionList)

    # ---- the transcript -------------------------------------------------

    def _welcome(self):
        text = Text()
        text.append("multitape-tm", style="bold")
        text.append(": type a k-tape Turing machine, then run it step by step\n")
        text.append("/tapes 2 to start, or /preset for a ready-made machine\n", style=paint("muted"))
        text.append("/help lists everything", style=paint("muted"))
        text.highlight_regex(COMMAND_PATTERN, paint("command"))
        return text

    def _add(self, widget):
        transcript = self.query_one("#transcript", VerticalScroll)
        transcript.mount(widget)
        self.call_after_refresh(transcript.scroll_end, animate=False)
        return widget

    def _reply(self, head, details=(), good=True):
        """A reply: a green or red dot, the head line, then grey-marked detail lines."""
        text = Text()
        text.append("●", style=paint("ok" if good else "error"))
        text.append(" ")
        text.append_text(head if isinstance(head, Text) else Text(head))
        for n, line in enumerate(details):
            text.append("\n  " + ("⎿ " if n == 0 else "  "), style=paint("muted"))
            text.append_text(line if isinstance(line, Text) else Text(line))
        text.highlight_regex(COMMAND_PATTERN, paint("command"))
        return self._add(Static(text, markup=False))

    def _error(self, head, details=()):
        return self._reply(head, details, good=False)

    def _note(self, message):
        return self._add(Static(message, classes="note", markup=False))

    def _hint(self, message):
        self.query_one("#hint", Static).update(message)

    def _showStatus(self):
        """The header: multitape-tm  machine  3 tapes · alphabet 0 1 + · start q0 · ..."""
        text = Text()
        text.append("▐◉═◉▌ ", style=paint("logo"))
        text.append("multitape-tm", style="bold")
        text.append("   machine  ", style=paint("muted"))
        first = [True]

        def part(*pieces):
            if not first[0]:
                text.append(" · ", style=paint("muted"))
            first[0] = False
            for piece, style in pieces:
                text.append(piece, style=style)

        if self.k:
            part((str(self.k), None), (" tape" if self.k == 1 else " tapes", paint("muted")))
        else:
            part(("tapes not set", paint("muted")))
        part(("alphabet ", paint("muted")), (" ".join(self.sigma), None))
        part(("start ", paint("muted")), (self.start, paint("state")))
        finals = [("final", paint("muted"))]
        for name in self.finals:
            finals += [(" ", None), (name, paint("state"))]
        part(*(finals if self.finals else [("final none", paint("muted"))]))
        count = len(self.rules)
        part((str(count), None), (" rule" if count == 1 else " rules", paint("muted")))
        self.query_one("#status", Static).update(text)

    # ---- the prompt -----------------------------------------------------

    def on_input_changed(self, event):
        self._hint(HINT)
        if event.value == self._recalled:
            return  # a line brought back with ↑ doesn't open the menu
        self._recalled = None
        self._showMenu(event.value)

    def on_input_submitted(self, event):
        event.stop()
        if self.menu.display and self.menu.highlighted is not None:
            name = self.menu.get_option_at_index(self.menu.highlighted).id
            if event.value.strip() != name:
                self.pick(name)
                return
        self._setPrompt("")
        self.submit(event.value)

    def on_option_list_option_selected(self, event):
        event.stop()
        self.pick(event.option.id)

    def _setPrompt(self, value, recalled=False):
        self._recalled = value if recalled else None
        self.prompt.value = value
        self.prompt.cursor_position = len(value)
        self._showMenu("" if recalled else value)

    def _showMenu(self, value):
        menu = self.menu
        matches = []
        if value.startswith("/") and " " not in value:
            matches = [name for name in COMMANDS if name.startswith(value)]
        menu.clear_options()
        if matches:
            menu.add_options([Option(self._menuLine(name), id=name) for name in matches])
            menu.highlighted = 0
        menu.display = bool(matches)
        self.query_one("#hint", Static).display = not matches

    def _menuLine(self, name):
        argument, about, _ = COMMANDS[name]
        text = Text(f"{name} {argument}".ljust(22))
        text.append(about, style="dim")
        return text

    def pick(self, name):
        """A command picked from the menu: complete it if it needs a value, otherwise run it."""
        if COMMANDS[name][2]:
            self._setPrompt(name + " ")
        else:
            self._setPrompt("")
            self.submit(name)

    def pickHighlighted(self):
        if self.menu.display and self.menu.highlighted is not None:
            self.pick(self.menu.get_option_at_index(self.menu.highlighted).id)

    def moveUp(self):
        if self.menu.display:
            self.menu.action_cursor_up()
        elif self.historyIndex > 0:
            self.historyIndex -= 1
            self._setPrompt(self.history[self.historyIndex], recalled=True)

    def moveDown(self):
        if self.menu.display:
            self.menu.action_cursor_down()
        elif self.historyIndex < len(self.history) - 1:
            self.historyIndex += 1
            self._setPrompt(self.history[self.historyIndex], recalled=True)
        else:
            self.historyIndex = len(self.history)
            self._setPrompt("")

    def dismiss(self):
        if self.menu.display:
            self._showMenu("")
        else:
            self._setPrompt("")

    def action_scroll_transcript(self, direction):
        transcript = self.query_one("#transcript", VerticalScroll)
        if direction < 0:
            transcript.scroll_page_up()
        else:
            transcript.scroll_page_down()

    # ---- what a typed line does -----------------------------------------

    def submit(self, line):
        line = line.strip()
        if not line:
            return
        if not self.history or self.history[-1] != line:
            self.history.append(line)
        self.historyIndex = len(self.history)
        self._add(Static("> " + line, classes="echo", markup=False))
        armed, self.armed = self.armed, None
        try:
            if line.startswith("/"):
                self._command(line, armed)
            elif any(mark in line for mark in RULE_MARKS):
                self.addRule(line)
            else:
                self.runInput(line)
        except Exception as error:  # never let a mistake crash the app during the demo
            self._error(f"internal error: {error}")

    def _command(self, line, armed):
        name, _, argument = line.partition(" ")
        if name not in COMMANDS:
            self._error(f"unknown command {name}", ["/help lists the commands"])
            return
        getattr(self, "do" + name[1:].capitalize())(argument.strip(), armed)

    def _putBack(self, line):
        self._setPrompt(line)

    def _machineChanged(self):
        """The rules or settings changed: the last run no longer matches the machine."""
        self._showStatus()
        if self.tm is not None:
            self.tm = None
            self._dropStepLinks()
            self._note("the machine changed: run an input again to step through it")

    def _dropStepLinks(self):
        if self.stepLinks is not None:
            self.stepLinks.remove()
            self.stepLinks = None

    # ---- rules ----------------------------------------------------------

    def _needTapes(self, line=None):
        if self.k:
            return False
        self._error("set the number of tapes first, like /tapes 2",
                    ["or /preset loads a ready-made machine"])
        if line is not None:
            self._putBack(line)
        return True

    def addRule(self, line):
        if self._needTapes(line):
            return
        try:
            state, read, nextName, write, move = parseRule(line, self.k)
        except ValueError as error:
            self._error(str(error), ["fix the rule in the prompt and press Enter"])
            self._putBack(line)
            return
        key = (state, read)
        replaced = key in self.rules
        self.rules[key] = (nextName, write, move)
        number = list(self.rules).index(key) + 1
        verb = "replaced" if replaced else "added"
        self._reply(Text(f"{verb} rule {number}  ").append_text(
            ruleText(state, read, nextName, write, move)))
        self._machineChanged()

    def _ruleText(self, key):
        return formatRule(*key, *self.rules[key])

    def doHelp(self, argument, armed):
        lines = [f"{name} {argument}".ljust(22) + about
                 for name, (argument, about, _) in COMMANDS.items()]
        lines += [
            "/preset save <name> [description]".ljust(36) + "save this machine (saving again edits it)",
            "/preset delete <name>".ljust(36) + "delete a saved preset",
            "",
            "a line with spaces is a rule:  q0 0B q1 01 RS  or  q0, [0,B] -> q1, [0,1], [R,S]",
            "  (B is the blank; moves are L, R or S; retyping a rule's left side replaces it)",
            "any other line runs as an input:  101+11",
            "",
            "keys: ← → Home End step through the last run while the prompt is empty",
            "      ↑ ↓ earlier lines · Tab completes a command · PgUp PgDn scroll · Ctrl+Q quits",
        ]
        self._reply("commands:", lines)

    def doRules(self, argument, armed):
        if not self.rules:
            self._reply("no rules yet", ["type one, like q0 0B q1 01 RS"])
            return
        self._reply(f"{plural(len(self.rules), 'rule')} (click one to edit it in the prompt)")
        links = [Link(Text(f"{n:>3}  ", style=paint("muted")).append_text(ruleText(*key, *self.rules[key])),
                      self._editer(key))
                 for n, key in enumerate(self.rules, 1)]
        self._add(VerticalScroll(*links, classes="list", can_focus=False))

    def _editer(self, key):
        return lambda: self._setPrompt(self._ruleText(key)) if key in self.rules else None

    def doDelete(self, argument, armed):
        if not argument.isdigit():
            self._error("type the rule's number, like /delete 2", ["/rules shows the numbers"])
            return
        number = int(argument)
        if not 1 <= number <= len(self.rules):
            self._error(f"there is no rule {number}",
                        [f"there are {plural(len(self.rules), 'rule')}; /rules lists them"])
            return
        key = list(self.rules)[number - 1]
        text = ruleText(*key, *self.rules[key])
        del self.rules[key]
        self._reply(Text(f"deleted rule {number}  ").append_text(text))
        self._machineChanged()

    def doClear(self, argument, armed):
        if not self.rules:
            self._reply("there are no rules to delete")
            return
        if armed != "/clear":
            self.armed = "/clear"
            self._error(f"this deletes all {plural(len(self.rules), 'rule')}",
                        ["type /clear again to do it"])
            return
        self.rules = {}
        self._reply("all rules deleted")
        self._machineChanged()

    # ---- settings -------------------------------------------------------

    def doTapes(self, argument, armed):
        if not argument:
            self._reply(plural(self.k, "tape") if self.k else "tapes not set",
                        ["change it with /tapes 2"])
            return
        if not argument.isdigit() or int(argument) < 1:
            self._error("the number of tapes must be a whole number, 1 or more")
            return
        self.k = int(argument)
        self._reply(plural(self.k, "tape"))
        self._machineChanged()

    def doAlphabet(self, argument, armed):
        if not argument:
            self._reply("alphabet " + " ".join(self.sigma), ["change it with /alphabet 0 1 +"])
            return
        try:
            self.sigma = parseAlphabet(argument)
        except ValueError as error:
            self._error(str(error))
            return
        self._reply("alphabet " + " ".join(self.sigma))
        self._machineChanged()

    def _badName(self, name):
        return any(mark in name for mark in BAD_NAME_MARKS)

    def doStart(self, argument, armed):
        if not argument:
            self._reply("start " + self.start, ["change it with /start q0"])
            return
        if " " in argument or self._badName(argument):
            self._error("one start state with no spaces, commas or brackets, like /start q0")
            return
        self.start = argument
        self._reply("start " + self.start)
        self._machineChanged()

    def doFinal(self, argument, armed):
        if not argument:
            self._reply("final " + (" ".join(self.finals) or "none"),
                        ["change it with /final qf (several: /final q2 q3)"])
            return
        names = argument.split()
        if any(self._badName(name) for name in names):
            self._error("state names can't have commas or brackets")
            return
        self.finals = names
        self._reply("final " + " ".join(self.finals))
        self._machineChanged()

    def doQuit(self, argument, armed):
        self.exit()

    # ---- presets --------------------------------------------------------

    def doPreset(self, argument, armed):
        action, _, rest = argument.partition(" ")
        if not argument:
            self._listPresets()
        elif action == "save":
            self._savePreset(rest.strip(), armed)
        elif action == "delete":
            self._deletePreset(rest.strip(), armed)
        else:
            self._loadPreset(argument, armed)

    def _listPresets(self):
        problem = None
        try:
            saved = loadSaved(self.savedPath)
        except ValueError as error:
            saved, problem = {}, str(error)
        self._reply("presets (click one to load it)")
        links = [self._presetLink(name, preset, "built in") for name, preset in PRESETS.items()]
        links += [self._presetLink(name, preset, "saved") for name, preset in saved.items()]
        self._add(VerticalScroll(*links, classes="list", can_focus=False))
        if problem:
            self._error(problem)
        elif not saved:
            self._note("save your own with /preset save <name> [description]")

    def _presetLink(self, name, preset, kind):
        title = preset.get("title") or "(no description)"
        label = Text.assemble((name, paint("command")), "  ", title, (f"  {kind}", paint("muted")))
        return Link(label, lambda: self.submit(f"/preset {name}"))

    def _loadPreset(self, name, armed):
        try:
            preset = findPreset(name, self.savedPath)
        except ValueError as error:
            self._error(str(error))
            return
        if preset is None:
            self._error(f"there is no preset called {name}", ["/preset lists them"])
            return
        line = f"/preset {name}"
        if self.rules and armed != line:
            self.armed = line
            self._error(f"this replaces your {plural(len(self.rules), 'rule')}",
                        [f"type /preset {name} again to do it"])
            return
        try:
            rules = rulesOf(preset)
        except ValueError as error:
            self._error(f"{name} can't be loaded: {error}")
            return
        self.k, self.sigma = preset["k"], list(preset["sigma"])
        self.start, self.finals = preset["start"], list(preset["finals"])
        self.rules = rules
        details = [f"{plural(len(rules), 'rule')}, {plural(self.k, 'tape')}"]
        if preset.get("notes"):
            details.append(preset["notes"])
        if preset.get("sample") is not None:
            details.append(f"try: {preset['sample'] or '/run (the empty string)'}")
        self._reply(f"loaded {name}: {preset.get('title') or '(no description)'}", details)
        self._machineChanged()

    def _savePreset(self, rest, armed):
        name, _, title = rest.partition(" ")
        if not name:
            self._error("give the preset a name, like /preset save mult3",
                        ["a description can follow: /preset save mult3 multiply by 3"])
            return
        if not self.k or not self.rules:
            self._error("there are no rules to save yet")
            return
        try:
            checkPresetName(name)
            existing = loadSaved(self.savedPath)
        except ValueError as error:
            self._error(str(error))
            return
        line = f"/preset save {rest}"
        if name in existing and armed != line:
            self.armed = line
            self._error(f"{name} is already saved", [f"type {line} again to replace it"])
            return
        preset = {
            "title": title.strip() or existing.get(name, {}).get("title", ""),
            "k": self.k,
            "sigma": list(self.sigma),
            "start": self.start,
            "finals": list(self.finals),
            "rules": [self._ruleText(key) for key in self.rules],
            "sample": self.lastInput,
        }
        try:
            savePreset(name, preset, self.savedPath)
        except (ValueError, OSError) as error:
            self._error(f"couldn't save {name}: {error}")
            return
        self._reply(f"saved {name}", [
            f"{plural(len(self.rules), 'rule')}, {plural(self.k, 'tape')}, "
            f"in {Path(self.savedPath).name}",
            f"load it any time with /preset {name}",
        ])

    def _deletePreset(self, name, armed):
        if not name:
            self._error("give the name to delete, like /preset delete mult3")
            return
        if name in PRESETS:
            self._error(f"{name} is built in, so it can't be deleted")
            return
        try:
            saved = loadSaved(self.savedPath)
        except ValueError as error:
            self._error(str(error))
            return
        if name not in saved:
            self._error(f"there is no saved preset called {name}", ["/preset lists them"])
            return
        line = f"/preset delete {name}"
        if armed != line:
            self.armed = line
            self._error(f"this deletes the saved preset {name}", [f"type {line} again to do it"])
            return
        try:
            deletePreset(name, self.savedPath)
        except (ValueError, OSError) as error:
            self._error(f"couldn't delete {name}: {error}")
            return
        self._reply(f"deleted {name}")

    # ---- themes ---------------------------------------------------------

    def _savedTheme(self):
        try:
            name = json.loads(self.settingsPath.read_text(encoding="utf-8")).get("theme")
        except (OSError, ValueError, AttributeError):
            return DEFAULT_THEME
        return name if name in THEMES else DEFAULT_THEME

    def doTheme(self, argument, armed):
        if not argument:
            self._reply("themes (click one to use it)")
            links = []
            for name, theme in THEMES.items():
                label = Text.assemble((name, paint("command")), "  ", theme["about"])
                if name == self.themeName:
                    label.append("  in use", style=paint("muted"))
                links.append(Link(label, lambda name=name: self.submit(f"/theme {name}")))
            self._add(VerticalScroll(*links, classes="list", can_focus=False))
            return
        if argument not in THEMES:
            self._error(f"there is no theme called {argument}", ["/theme lists them"])
            return
        self.useTheme(argument)
        self._reply(f"theme {argument}: {THEMES[argument]['about']}")
        try:
            self.settingsPath.write_text(json.dumps({"theme": argument}) + "\n", encoding="utf-8")
        except OSError as error:
            self._error(f"couldn't remember the theme: {error}")

    def useTheme(self, name):
        """Switch themes and recolour everything already on screen."""
        self.themeName = name
        _usePalette(name)
        self.theme = f"mtm-{name}"
        for widget in self.query(Static):
            if isinstance(widget.content, Text):
                widget.update(recolour(widget.content))
        self._showStatus()

    # ---- running and stepping -------------------------------------------

    def doRun(self, argument, armed):
        self.runInput(argument)

    def runInput(self, w):
        if self._needTapes():
            return
        try:
            checkRules(self.rules, self.k)
        except ValueError as error:
            self._error(str(error), ["fix that rule, or change /tapes"])
            return
        tm = buildMachine(self.k, self.sigma, self.start, self.finals, self.rules)
        self._dropStepLinks()
        self.tm = None
        if not tm.load(w):
            self._error(Text.assemble(("REJECT", paint("reject")), f" '{w}': {tm.haltReason}"))
            return
        accepted = tm.deltaHat(w)
        head = Text.assemble(("ACCEPT", paint("accept")) if accepted else ("REJECT", paint("reject")),
                             f" '{w}': {tm.haltReason}")
        tapes = [Text.assemble((f"tape {i + 1}", paint("muted")), "  ",
                               tm.tapeContents(i) or (("(blank)", paint("muted"))))
                 for i in range(tm.k)]
        self._reply(head, tapes, good=accepted)
        self.tm, self.lastInput, self.totalSteps = tm, w, tm.steps
        self.runView = self._add(Static(classes="machine", markup=False))
        self.stepLinks = self._add(Horizontal(
            Link(Text("‹ first", style=paint("command")), lambda: self.step("first")),
            Link(Text("‹ prev", style=paint("command")), lambda: self.step("prev")),
            Link(Text("next ›", style=paint("command")), lambda: self.step("next")),
            Link(Text("last ›", style=paint("command")), lambda: self.step("last")),
            Static("or ← → Home End with the prompt empty", classes="note", markup=False),
            classes="links",
        ))
        self._showMachine()

    def step(self, where):
        """Walk the last run: the machine really steps again, it is not a recording."""
        tm = self.tm
        if tm is None:
            self._hint("run an input first, then ← → step through it")
            return
        try:
            if where == "first":
                tm.load(self.lastInput)
            elif where == "prev":
                target = max(tm.steps - 1, 0)
                tm.load(self.lastInput)
                for _ in range(target):
                    tm.step()
            elif where == "next":
                if tm.halted:
                    self._hint("the machine has halted: ← steps back, Home goes to the start")
                tm.step()
            else:
                tm.deltaHat(self.lastInput)
            if tm.steps == self.totalSteps and not tm.halted:
                tm.step()  # no rule fits here, so this only records why it halts
            self._showMachine()
        except Exception as error:
            self._error(f"internal error: {error}")

    def _showMachine(self):
        tm = self.tm
        text = Text()
        text.append(f"step {tm.steps}/{self.totalSteps}", style="bold")
        text.append(" · state ", style=paint("muted"))
        text.append(tm.state.name, style=paint("state"))
        if tm.halted:
            text.append(" · halted, ", style=paint("muted"))
            text.append(*(("accepted", paint("ok")) if tm.accepted else ("rejected", paint("error"))))
        for i in range(tm.k):
            text.append(f"\n  tape {i + 1}   ", style=paint("muted"))
            for j, symbol in enumerate(tm.tape[i]):
                if j == tm.tapeHead[i]:
                    text.append(f"[{symbol}]", style=paint("head"))
                else:
                    text.append(f" {symbol} ", style=paint("muted") if symbol == "B" else None)
        self.runView.update(text)
