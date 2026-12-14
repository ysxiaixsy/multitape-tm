import io
import sys
import unittest
from contextlib import redirect_stdout
from unittest import mock

import main


class MainTest(unittest.TestCase):
    def test_plain_flag_runs_plain_mode(self):
        with mock.patch("plain.run") as plainRun:
            main.main(["--plain"])
        plainRun.assert_called_once_with()

    def test_missing_textual_falls_back_to_plain(self):
        out = io.StringIO()
        # A None entry in sys.modules makes `import tui` raise ImportError.
        with mock.patch.dict(sys.modules, {"tui": None}), mock.patch("plain.run") as plainRun, \
                redirect_stdout(out):
            main.main([])
        self.assertIn("Textual isn't installed, so starting plain mode.", out.getvalue())
        plainRun.assert_called_once_with()

    def test_the_app_opens_by_default(self):
        fakeTui = mock.Mock()
        with mock.patch.dict(sys.modules, {"tui": fakeTui}), mock.patch("plain.run") as plainRun:
            main.main([])
        fakeTui.MultitapeApp.return_value.run.assert_called_once_with()
        plainRun.assert_not_called()


if __name__ == "__main__":
    unittest.main()
