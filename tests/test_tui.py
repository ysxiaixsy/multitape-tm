import asyncio
import functools
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

HAVE_TEXTUAL = importlib.util.find_spec("textual") is not None

if HAVE_TEXTUAL:
    from textual.widgets import Input, Static

    from tui import Link, MultitapeApp

COPY_MACHINE = ["/tapes 2", "/final qf", "q0 0B q0 00 RR", "q0 1B q0 11 RR", "q0 BB qf BB SS"]


def withApp(test):
    """Run an async test inside a fresh app. (IsolatedAsyncioTestCase runs asyncio in
    debug mode, which makes every Textual test take seconds.)"""

    @functools.wraps(test)
    def wrapper(self):
        async def scenario():
            self.app = MultitapeApp(savedPath=self.savedPath, settingsPath=self.settingsPath)
            async with self.app.run_test(size=(120, 40)) as self.pilot:
                await self.pilot.pause()
                await test(self)

        with tempfile.TemporaryDirectory() as folder:
            self.savedPath = Path(folder) / "saved-presets.json"  # never the real files
            self.settingsPath = Path(folder) / "settings.json"
            asyncio.run(scenario())

    return wrapper


@unittest.skipUnless(HAVE_TEXTUAL, "Textual is not installed")
class AppTest(unittest.TestCase):
    @property
    def prompt(self):
        return self.app.query_one("#prompt", Input)

    async def type(self, text):
        self.prompt.value = text
        self.prompt.cursor_position = len(text)
        await self.pilot.pause()

    async def send(self, line):
        await self.type(line)
        await self.pilot.press("enter")
        await self.pilot.pause()

    async def sendAll(self, lines):
        for line in lines:
            await self.send(line)

    async def press(self, *keys):
        await self.pilot.press(*keys)
        await self.pilot.pause()

    async def clickLink(self, labelStart):
        link = next(link for link in self.app.query(Link) if link.label.startswith(labelStart))
        await self.pilot.click(link)
        await self.pilot.pause()

    def said(self):
        return "\n".join(str(w.content) for w in self.app.query_one("#transcript").query(Static))

    def shown(self, widgetId):
        return str(self.app.query_one(f"#{widgetId}", Static).content)

    # ---- rules ----------------------------------------------------------

    @withApp
    async def test_a_rule_before_tapes_asks_for_tapes(self):
        await self.send("q0 0B q0 00 RR")
        self.assertIn("set the number of tapes first", self.said())
        self.assertEqual(self.prompt.value, "q0 0B q0 00 RR")

    @withApp
    async def test_typing_a_rule_adds_it(self):
        await self.sendAll(["/tapes 2", "q0, [0,B] -> q0, [0,0], [R,R]"])
        self.assertEqual(len(self.app.rules), 1)
        self.assertIn("added rule 1  q0, [0,B] -> q0, [0,0], [R,R]", self.said())
        self.assertEqual(self.prompt.value, "")

    @withApp
    async def test_a_bad_rule_says_why_and_goes_back_in_the_prompt(self):
        await self.sendAll(["/tapes 2", "q0 0B q0 00 RX"])
        self.assertIn("move must be L, R or S, got 'X'", self.said())
        self.assertEqual(self.prompt.value, "q0 0B q0 00 RX")
        self.assertEqual(self.app.rules, {})

    @withApp
    async def test_retyping_a_rule_replaces_it(self):
        await self.sendAll(["/tapes 2", "q0 0B q0 00 RR", "q0 0B q0 00 RS"])
        self.assertEqual(len(self.app.rules), 1)
        self.assertIn("replaced rule 1  q0, [0,B] -> q0, [0,0], [R,S]", self.said())

    # ---- running and stepping -------------------------------------------

    @withApp
    async def test_a_word_runs_as_input(self):
        await self.sendAll(COPY_MACHINE + ["01"])
        self.assertIn("ACCEPT '01': halted in final state qf after 3 steps", self.said())
        self.assertIn("tape 2  01", self.said())
        self.assertEqual(self.app.totalSteps, 3)

    @withApp
    async def test_run_alone_runs_the_empty_string(self):
        await self.sendAll(COPY_MACHINE + ["/run"])
        self.assertIn("ACCEPT '': halted in final state qf after 1 steps", self.said())

    @withApp
    async def test_a_word_outside_the_alphabet_is_rejected_as_input(self):
        await self.sendAll(COPY_MACHINE + ["012"])
        self.assertIn("REJECT '012': '2' is not in the input alphabet", self.said())

    @withApp
    async def test_arrow_keys_step_when_the_prompt_is_empty(self):
        await self.sendAll(COPY_MACHINE + ["01"])
        await self.press("home")
        self.assertEqual(self.app.tm.steps, 0)
        await self.press("right")
        self.assertEqual(self.app.tm.steps, 1)
        await self.press("right")
        self.assertEqual(self.app.tm.steps, 2)
        await self.press("left")
        self.assertEqual(self.app.tm.steps, 1)
        self.assertIn("step 1/3", self.said())
        await self.press("end")
        self.assertEqual(self.app.tm.steps, 3)

    @withApp
    async def test_arrow_keys_edit_text_when_the_prompt_is_not_empty(self):
        await self.sendAll(COPY_MACHINE + ["01"])
        await self.type("abc")
        await self.press("left")
        self.assertEqual(self.app.tm.steps, 3)
        self.assertEqual(self.prompt.cursor_position, 2)

    @withApp
    async def test_step_links_can_be_clicked(self):
        await self.sendAll(COPY_MACHINE + ["01"])
        await self.clickLink("‹ first")
        await self.clickLink("next ›")
        self.assertEqual(self.app.tm.steps, 1)

    @withApp
    async def test_changing_the_machine_freezes_the_last_run(self):
        await self.sendAll(COPY_MACHINE + ["01", "q0 BB qf BB SR"])
        self.assertIsNone(self.app.tm)
        self.assertIn("the machine changed", self.said())
        self.assertFalse([link for link in self.app.query(Link) if link.label == "next ›"])
        await self.press("right")
        self.assertIn("run an input first", self.shown("hint"))

    @withApp
    async def test_changing_k_after_rules_blocks_the_run(self):
        await self.sendAll(COPY_MACHINE + ["/tapes 3", "01"])
        self.assertIn("rule 1 has 2 symbols, but there are 3 tapes", self.said())
        self.assertIsNone(self.app.tm)

    # ---- commands -------------------------------------------------------

    @withApp
    async def test_slash_opens_the_menu_and_enter_completes(self):
        await self.type("/ta")
        menu = self.app.query_one("#menu")
        self.assertTrue(menu.display)
        self.assertEqual(menu.get_option_at_index(0).id, "/tapes")
        await self.press("enter")
        self.assertEqual(self.prompt.value, "/tapes ")
        self.assertFalse(menu.display)

    @withApp
    async def test_clicking_a_menu_command_runs_it(self):
        await self.type("/he")
        await self.pilot.click("#menu", offset=(3, 0))
        await self.pilot.pause()
        self.assertIn("commands:", self.said())

    @withApp
    async def test_rules_lists_them_and_clicking_one_puts_it_in_the_prompt(self):
        await self.sendAll(COPY_MACHINE + ["/rules"])
        await self.clickLink("  2  q0, [1,B]")
        self.assertEqual(self.prompt.value, "q0, [1,B] -> q0, [1,1], [R,R]")

    @withApp
    async def test_delete_by_number(self):
        await self.sendAll(COPY_MACHINE + ["/delete 2"])
        self.assertEqual(len(self.app.rules), 2)
        self.assertNotIn(("q0", ("1", "B")), self.app.rules)
        self.assertIn("deleted rule 2  q0, [1,B] -> q0, [1,1], [R,R]", self.said())

    @withApp
    async def test_clear_asks_for_a_second_clear(self):
        await self.sendAll(COPY_MACHINE + ["/clear"])
        self.assertEqual(len(self.app.rules), 3)
        self.assertIn("type /clear again", self.said())
        await self.send("/clear")
        self.assertEqual(self.app.rules, {})

    @withApp
    async def test_bad_alphabet_says_why(self):
        await self.send("/alphabet 0 B")
        self.assertIn("B is the blank", self.said())
        self.assertEqual(self.app.sigma, ["0", "1"])

    @withApp
    async def test_unknown_command_says_so(self):
        await self.send("/frobnicate")
        self.assertIn("unknown command /frobnicate", self.said())

    @withApp
    async def test_up_arrow_recalls_earlier_lines(self):
        await self.sendAll(["/tapes 2", "q0 0B q0 00 RR"])
        await self.press("up")
        self.assertEqual(self.prompt.value, "q0 0B q0 00 RR")
        await self.press("up")
        self.assertEqual(self.prompt.value, "/tapes 2")
        await self.press("down")
        self.assertEqual(self.prompt.value, "q0 0B q0 00 RR")
        await self.press("down")
        self.assertEqual(self.prompt.value, "")

    # ---- presets --------------------------------------------------------

    @withApp
    async def test_preset_lists_and_loads(self):
        await self.send("/preset")
        self.assertIn("add-same", self.said())
        self.assertIn("add-any", self.said())
        await self.send("/preset add-same")
        self.assertEqual(self.app.k, 3)
        self.assertEqual(len(self.app.rules), 21)
        self.assertIn("21 rules", self.shown("status"))
        await self.send("101+011")
        self.assertIn("ACCEPT '101+011'", self.said())
        self.assertIn("tape 3  1000", self.said())

    @withApp
    async def test_clicking_a_preset_loads_it(self):
        await self.send("/preset")
        await self.clickLink("add-any")
        self.assertEqual(len(self.app.rules), 33)

    @withApp
    async def test_loading_a_preset_over_rules_asks_first(self):
        await self.sendAll(COPY_MACHINE + ["/preset add-any"])
        self.assertEqual(len(self.app.rules), 3)
        self.assertIn("type /preset add-any again", self.said())
        await self.send("/preset add-any")
        self.assertEqual(len(self.app.rules), 33)

    # ---- saved presets --------------------------------------------------

    def saved(self):
        return json.loads(self.savedPath.read_text(encoding="utf-8"))

    @withApp
    async def test_saving_the_machine_as_a_preset(self):
        await self.sendAll(COPY_MACHINE + ["01", "/preset save cpy copy tape 1 to tape 2"])
        preset = self.saved()["cpy"]
        self.assertEqual(preset["title"], "copy tape 1 to tape 2")
        self.assertEqual((preset["k"], preset["finals"], preset["sample"]), (2, ["qf"], "01"))
        self.assertEqual(preset["rules"][0], "q0, [0,B] -> q0, [0,0], [R,R]")
        self.assertIn("saved cpy", self.said())

    @withApp
    async def test_the_preset_list_shows_saved_ones_and_a_click_loads_one(self):
        await self.sendAll(COPY_MACHINE + ["/preset save cpy", "/clear", "/clear", "/preset"])
        self.assertIn("add-any", self.said())
        self.assertIn("saved", [link for link in self.app.query(Link)
                                if link.label.startswith("cpy")][0].label)
        await self.clickLink("cpy")
        self.assertEqual((len(self.app.rules), self.app.k), (3, 2))

    @withApp
    async def test_a_saved_preset_loads_by_name(self):
        await self.sendAll(COPY_MACHINE + ["/preset save cpy", "/clear", "/clear", "/tapes 5",
                                           "/preset cpy", "0110"])
        self.assertEqual(self.app.k, 2)
        self.assertIn("ACCEPT '0110'", self.said())

    @withApp
    async def test_saving_over_a_saved_preset_asks_first(self):
        await self.sendAll(COPY_MACHINE + ["/preset save cpy", "q1 0B q1 00 RR",
                                           "/preset save cpy"])
        self.assertIn("type /preset save cpy again", self.said())
        self.assertEqual(len(self.saved()["cpy"]["rules"]), 3)
        await self.send("/preset save cpy")
        self.assertEqual(len(self.saved()["cpy"]["rules"]), 4)

    @withApp
    async def test_deleting_a_saved_preset_asks_first(self):
        await self.sendAll(COPY_MACHINE + ["/preset save cpy", "/preset delete cpy"])
        self.assertIn("type /preset delete cpy again", self.said())
        self.assertIn("cpy", self.saved())
        await self.send("/preset delete cpy")
        self.assertEqual(self.saved(), {})
        self.assertIn("deleted cpy", self.said())

    @withApp
    async def test_built_in_presets_are_protected(self):
        await self.sendAll(COPY_MACHINE + ["/preset save add-any", "/preset delete add-any"])
        self.assertEqual(self.said().count("built in"), 2)
        self.assertFalse(self.savedPath.exists())

    @withApp
    async def test_saving_needs_a_good_name_and_some_rules(self):
        await self.send("/preset save cpy")
        self.assertIn("no rules to save", self.said())
        await self.sendAll(COPY_MACHINE + ["/preset save", "/preset save a,b"])
        self.assertIn("give the preset a name, like /preset save mult3", self.said())
        self.assertIn("letters, digits", self.said())
        self.assertFalse(self.savedPath.exists())

    @withApp
    async def test_a_broken_presets_file_says_so(self):
        self.savedPath.write_text("{oops", encoding="utf-8")
        await self.sendAll(COPY_MACHINE + ["/preset", "/preset save cpy"])
        self.assertIn("saved-presets.json", self.said())
        self.assertIn("add-any", self.said())
        self.assertEqual(self.savedPath.read_text(encoding="utf-8"), "{oops")

    # ---- colours --------------------------------------------------------

    def reply(self, phrase):
        """The last transcript entry whose text contains the phrase, as rich Text."""
        found = [w.content for w in self.app.query_one("#transcript").query(Static)
                 if phrase in str(w.content)]
        return found[-1]

    @staticmethod
    def coloured(text, style):
        return [text.plain[span.start:span.end] for span in text.spans if str(span.style) == style]

    @withApp
    async def test_state_names_moves_and_blanks_are_coloured_in_a_rule(self):
        await self.sendAll(["/tapes 2", "q0 0B q1 01 RS"])
        text = self.reply("added rule 1")
        self.assertEqual(self.coloured(text, "yellow"), ["q0", "q1"])
        self.assertEqual(self.coloured(text, "bright_magenta"), ["R", "S"])
        self.assertIn("B", self.coloured(text, "bright_black"))

    @withApp
    async def test_accept_is_green_and_reject_is_red(self):
        await self.sendAll(COPY_MACHINE + ["01"])
        self.assertEqual(self.coloured(self.reply("ACCEPT"), "bold green"), ["ACCEPT"])
        await self.send("/final qz")
        await self.send("01")
        text = self.reply("REJECT")
        self.assertEqual(self.coloured(text, "bold red"), ["REJECT"])
        self.assertEqual(self.coloured(text, "red"), ["●"])

    @withApp
    async def test_commands_named_in_replies_are_cyan(self):
        await self.send("q0 0B q0 00 RR")
        text = self.reply("set the number of tapes first")
        self.assertIn("/tapes", self.coloured(text, "bright_cyan"))
        self.assertIn("/preset", self.coloured(text, "bright_cyan"))

    @withApp
    async def test_tape_labels_are_grey_and_values_white_in_a_result(self):
        await self.sendAll(COPY_MACHINE + ["01"])
        text = self.reply("ACCEPT")
        self.assertIn("tape 2", self.coloured(text, "bright_black"))

    @withApp
    async def test_the_step_view_colours_the_state_and_greys_the_blanks(self):
        await self.sendAll(COPY_MACHINE + ["01"])
        await self.press("home")
        text = self.app.runView.content
        self.assertIn("q0", self.coloured(text, "yellow"))
        self.assertIn(" B ", self.coloured(text, "bright_black"))
        self.assertEqual(self.coloured(text, "bold reverse"), ["[0]", "[B]"])

    @withApp
    async def test_the_status_line_shows_state_names_in_yellow(self):
        await self.sendAll(["/start s", "/final t u"])
        text = self.app.query_one("#status", Static).content
        self.assertEqual(self.coloured(text, "yellow"), ["s", "t", "u"])

    @withApp
    async def test_only_the_app_name_is_bold_on_the_status_line(self):
        text = self.app.query_one("#status", Static).content
        self.assertEqual(str(text.style), "")
        self.assertEqual(self.coloured(text, "bold"), ["multitape-tm"])

    @withApp
    async def test_the_transcript_scrollbar_is_grey_not_blue(self):
        from textual.color import Color
        styles = self.app.query_one("#transcript").styles
        self.assertEqual(styles.scrollbar_color, Color.parse("ansi_bright_black"))

    # ---- header and logo ------------------------------------------------

    @withApp
    async def test_the_header_is_a_labelled_bar_set_off_by_a_line(self):
        header = self.app.query_one("#status", Static)
        self.assertEqual(header.styles.border_bottom[0], "solid")
        self.assertIn("machine", str(header.content))
        self.assertEqual(header.region.y, 0)

    @withApp
    async def test_the_welcome_box_shows_the_logo_beside_the_text(self):
        from tui import LOGO
        logo = self.app.query_one("#logo", Static)
        self.assertEqual(str(logo.content), LOGO)
        self.assertEqual(len(LOGO.splitlines()), 3)
        words = self.app.query_one("#welcome-text", Static)
        self.assertGreater(words.region.x, logo.region.right - 1)
        self.assertEqual(words.region.y, logo.region.y)

    # ---- themes ---------------------------------------------------------

    @withApp
    async def test_theme_lists_the_themes_and_marks_the_one_in_use(self):
        await self.send("/theme")
        for name in ("terminal", "claude", "mono", "phosphor"):
            self.assertIn(name, self.said())
        terminal = [link for link in self.app.query(Link) if link.label.startswith("terminal")]
        self.assertIn("in use", terminal[0].label)

    @withApp
    async def test_switching_theme_recolours_old_and_new_text(self):
        await self.sendAll(["/tapes 2", "q0 0B q1 01 RS"])
        self.assertEqual(self.coloured(self.reply("added rule 1"), "yellow"), ["q0", "q1"])
        await self.send("/theme claude")
        self.assertEqual(self.app.theme, "mtm-claude")
        self.assertEqual(self.coloured(self.reply("added rule 1"), "#ffc107"), ["q0", "q1"])
        await self.send("q1 1B q1 11 RR")
        self.assertIn("q1", self.coloured(self.reply("added rule 2"), "#ffc107"))
        status = self.app.query_one("#status", Static).content
        self.assertEqual(self.coloured(status, "#ffc107"), ["q0"])

    @withApp
    async def test_the_theme_is_remembered(self):
        await self.send("/theme mono")
        self.assertEqual(json.loads(self.settingsPath.read_text(encoding="utf-8")),
                         {"theme": "mono"})
        self.assertEqual(MultitapeApp(settingsPath=self.settingsPath).themeName, "mono")

    @withApp
    async def test_clicking_a_theme_switches_to_it(self):
        await self.send("/theme")
        await self.clickLink("phosphor")
        self.assertEqual(self.app.theme, "mtm-phosphor")

    @withApp
    async def test_an_unknown_theme_says_so(self):
        await self.send("/theme neon")
        self.assertIn("there is no theme called neon", self.said())
        self.assertEqual(self.app.theme, "mtm-terminal")

    def test_every_theme_paints_every_role(self):
        from tui import ROLES, THEMES
        for name, theme in THEMES.items():
            with self.subTest(theme=name):
                self.assertEqual(set(theme["roles"]), set(ROLES))

    # ---- mouse ----------------------------------------------------------

    @withApp
    async def test_clicks_keep_the_keyboard_in_the_prompt(self):
        await self.sendAll(COPY_MACHINE + ["01"])
        await self.pilot.click("#transcript")
        await self.pilot.click("#status")
        await self.clickLink("‹ prev")
        self.assertIs(self.app.focused, self.prompt)


if __name__ == "__main__":
    unittest.main()
