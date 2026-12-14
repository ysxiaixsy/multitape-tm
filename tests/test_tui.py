import asyncio
import functools
import importlib.util
import unittest

HAVE_TEXTUAL = importlib.util.find_spec("textual") is not None

if HAVE_TEXTUAL:
    from textual.widgets import Input, OptionList, Static

    from tui import MultitapeApp

COPY_RULES = ["q0 0B q0 00 RR", "q0 1B q0 11 RR", "q0 BB qf BB SS"]


def withApp(test):
    """Run an async test inside a fresh app. (IsolatedAsyncioTestCase runs asyncio in
    debug mode, which makes every Textual test take seconds.)"""

    @functools.wraps(test)
    def wrapper(self):
        async def scenario():
            self.app = MultitapeApp()
            async with self.app.run_test(size=(140, 40)) as self.pilot:
                await test(self)

        asyncio.run(scenario())

    return wrapper


@unittest.skipUnless(HAVE_TEXTUAL, "Textual is not installed")
class AppTest(unittest.TestCase):

    def set(self, widgetId, value):
        self.app.query_one(f"#{widgetId}", Input).value = value

    def shown(self, widgetId):
        return str(self.app.query_one(f"#{widgetId}", Static).content)

    async def click(self, widgetId):
        await self.pilot.click(f"#{widgetId}")
        await self.pilot.pause(0.1)  # longer than a button's press effect, so the next click counts

    async def typeRule(self, rule):
        self.app.query_one("#rule", Input).focus()
        self.set("rule", rule)
        await self.pilot.press("enter")
        await self.pilot.pause()

    async def enterCopyMachine(self, k="2"):
        self.set("k", k)
        self.set("finals", "qf")
        for rule in COPY_RULES:
            await self.typeRule(rule)

    @withApp
    async def test_typing_a_rule_and_clicking_add_adds_it_to_the_list(self):
        self.set("k", "2")
        self.set("rule", "q0, [0,B] -> q0, [0,0], [R,R]")
        await self.click("add")
        self.assertEqual(len(self.app.rules), 1)
        self.assertEqual(self.app.query_one("#rules", OptionList).option_count, 1)
        self.assertEqual(self.app.query_one("#rule", Input).value, "")

    @withApp
    async def test_enter_in_the_rule_box_adds_the_rule(self):
        self.set("k", "2")
        await self.typeRule("q0 0B q0 00 RR")
        self.assertEqual(len(self.app.rules), 1)

    @withApp
    async def test_quick_clicks_on_a_step_button_each_count(self):
        await self.enterCopyMachine()
        self.set("input", "01")
        await self.click("run")
        await self.click("first")
        await self.pilot.click("#next")
        await self.pilot.click("#next")
        await self.pilot.pause()
        self.assertEqual(self.app.tm.steps, 2)

    @withApp
    async def test_a_bad_rule_shows_an_error_and_keeps_the_text(self):
        self.set("k", "2")
        await self.typeRule("q0 0B q0 00 RX")
        self.assertIn("L, R or S", self.shown("status"))
        self.assertEqual(self.app.query_one("#rule", Input).value, "q0 0B q0 00 RX")
        self.assertEqual(self.app.rules, {})

    @withApp
    async def test_retyping_a_rule_replaces_it(self):
        self.set("k", "2")
        await self.typeRule("q0 0B q0 00 RR")
        await self.typeRule("q0 0B q0 00 RS")
        self.assertEqual(len(self.app.rules), 1)
        self.assertIn("replaced: q0, [0,B] -> q0, [0,0], [R,S]", self.shown("status"))

    @withApp
    async def test_clicking_a_rule_loads_it_then_delete_removes_it(self):
        await self.enterCopyMachine()
        await self.pilot.click("#rules", offset=(4, 2))  # the second rule's line
        await self.pilot.pause()
        self.assertEqual(self.app.query_one("#rule", Input).value, "q0, [1,B] -> q0, [1,1], [R,R]")
        await self.click("delete")
        self.assertEqual(len(self.app.rules), 2)
        self.assertNotIn(("q0", ("1", "B")), self.app.rules)

    @withApp
    async def test_delete_without_a_selection_removes_nothing(self):
        await self.enterCopyMachine()
        await self.click("delete")
        self.assertEqual(len(self.app.rules), 3)
        self.assertIn("click a rule", self.shown("status"))

    @withApp
    async def test_clear_all_needs_two_presses(self):
        await self.enterCopyMachine()
        await self.click("clear")
        self.assertEqual(len(self.app.rules), 3)
        self.assertIn("press Clear all again to remove every rule", self.shown("status"))
        await self.click("clear")
        self.assertEqual(self.app.rules, {})

    @withApp
    async def test_run_shows_accept_and_final_tapes(self):
        await self.enterCopyMachine()
        self.set("input", "01")
        await self.click("run")
        result = self.shown("result")
        self.assertIn("ACCEPT '01': halted in final state qf after 3 steps", result)
        self.assertIn("tape 2: 01", result)
        self.assertEqual(self.app.totalSteps, 3)

    @withApp
    async def test_run_with_an_empty_box_runs_the_empty_string(self):
        await self.enterCopyMachine()
        await self.click("run")
        self.assertIn("ACCEPT '': halted in final state qf after 1 steps", self.shown("result"))

    @withApp
    async def test_step_buttons_walk_the_run(self):
        await self.enterCopyMachine()
        self.set("input", "01")
        await self.click("run")
        await self.click("first")
        self.assertEqual(self.app.tm.steps, 0)
        await self.click("next")
        self.assertEqual(self.app.tm.steps, 1)
        await self.click("next")
        self.assertEqual(self.app.tm.steps, 2)
        await self.click("prev")
        self.assertEqual(self.app.tm.steps, 1)
        self.assertIn("step 1 / 3", self.shown("tapes"))
        await self.click("last")
        self.assertEqual(self.app.tm.steps, 3)

    @withApp
    async def test_changing_k_after_rules_blocks_the_run(self):
        await self.enterCopyMachine()
        self.set("k", "3")
        await self.click("run")
        self.assertIn("rule 1 has 2 symbols, but there are 3 tapes", self.shown("status"))
        self.assertIsNone(self.app.tm)

    @withApp
    async def test_bad_alphabet_shows_an_error_instead_of_running(self):
        await self.enterCopyMachine()
        self.set("sigma", "0 B")
        await self.click("run")
        self.assertIn("B is the blank", self.shown("status"))
        self.assertIsNone(self.app.tm)

    @withApp
    async def test_the_footer_shows_how_to_quit(self):
        await self.pilot.pause()
        self.assertIn("Quit", [key.description for key in self.app.query("FooterKey")])

    @unittest.expectedFailure  # fixed in the next commit
    @withApp
    async def test_changing_a_rule_after_a_run_asks_for_a_new_run(self):
        await self.enterCopyMachine()
        self.set("input", "01")
        await self.click("run")
        await self.typeRule("q0 BB qf BB SR")
        self.assertIsNone(self.app.tm)
        self.assertIn("press Run", self.shown("result"))
        await self.click("next")
        self.assertIn("run an input first", self.shown("status"))

    @unittest.expectedFailure  # fixed in the next commit
    @withApp
    async def test_changing_the_final_states_after_a_run_asks_for_a_new_run(self):
        await self.enterCopyMachine()
        self.set("input", "01")
        await self.click("run")
        self.set("finals", "")
        await self.pilot.pause()
        self.assertIsNone(self.app.tm)
        self.assertIn("press Run", self.shown("result"))


if __name__ == "__main__":
    unittest.main()
