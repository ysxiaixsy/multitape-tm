# Colours and saved presets: design

## Why

After trying the terminal-style app, JP found the text hard to read: nearly
everything is white or the theme's blue. He likes the green `●`. He also wants
to list presets, and to create, edit and delete his own, not just load the two
built-in adders.

## Colours

The terminal's own palette is used, picked so each kind of text looks different
in Windows Terminal's default scheme. Its plain cyan and magenta are dark, so the
bright versions are used.

| Text | Colour |
|---|---|
| `●` on success, and ACCEPT | green |
| `●` on errors, and REJECT | red |
| Your own line (`> 101+11`) | grey |
| Detail lines (`⎿ tape 3  1000`) | grey label, white value |
| State names in rules, the status line and the step view | yellow |
| Moves (`L R S`) in rules | bright magenta |
| The blank `B` on tapes and in rules | grey |
| Head cell in the step view | white block (reverse) |
| Commands named in replies (`/tapes 2`) | bright cyan |
| Links (step links, presets) | bright cyan, underlined on hover |
| Status line | grey labels, white values |
| Command menu | highlighted command in bold bright cyan, descriptions in grey |

## Saved presets

- **List:** `/preset` lists the built-in presets and the saved ones, each marked
  and clickable.
- **Load:** `/preset <name>` loads either kind, asking for the line again if
  there are rules, as before.
- **Save:** `/preset save <name> [description]` saves the current machine:
  tapes, alphabet, start, final, the rules and the description. The last input
  run becomes its sample. It needs a number of tapes and at least one rule.
- **Edit:** load a preset, change it, then save it under the same name.
  Saving over a saved preset asks for the same line again.
- **Delete:** `/preset delete <name>` deletes a saved preset, after asking for
  the same line again.
- **Built-ins:** `add-same` and `add-any` can't be overwritten or deleted.
- **Names:** letters, digits, `-` and `_`. The names `save` and `delete` are
  reserved.
- **Storage:** `saved-presets.json` in the project folder, next to the code, so
  it goes to GitHub and Yuan gets it by pulling. Each rule is stored as the
  lesson-notation line, as typed rules show. If the file can't be read, the app
  says so and refuses to save, so the file is never overwritten.
- **Plain mode:** unchanged.

## Approaches

Storage: the project folder (chosen, shared through git), or each laptop's home
folder (private, but Yuan wouldn't get them). JP didn't answer, so this is my
call.
