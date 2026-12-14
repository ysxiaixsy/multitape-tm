"""The `mtm` command: opens the clickable app, or plain mode with --plain."""

import sys

import plain


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if "--plain" in args:
        plain.run()
        return
    try:
        import tui
    except ImportError:
        print("Textual isn't installed, so starting plain mode. "
              "To get the app: py -m pip install textual")
        plain.run()
        return
    tui.MultitapeApp().run()


if __name__ == "__main__":
    main()
