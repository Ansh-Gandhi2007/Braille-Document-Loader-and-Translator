# NVDA Nemeth Editor

An experimental NVDA add-on for entering raw six-dot Nemeth braille in a text box,
converting the supported notation to LaTeX, and copying the result to the clipboard.
No external service or Python package is required at runtime.

## Use

1. Install `dist/nemethEditor-0.1.0.nvda-addon` through NVDA's add-on installation flow and restart NVDA.
2. Press **NVDA + Alt + Equals**. The input box receives focus.
3. Enter Nemeth using the braille display's typing keys, or paste Unicode braille.
   The add-on captures unmodified six-dot typing gestures only while this box has
   focus, before NVDA's language input table translates them. Other controls and
   applications continue receiving normal braille input. Dot seven/eight commands
   and space-with-dots chords keep their usual functions.
4. Press **Control + Enter**, or activate **Convert and copy**.
5. Read the LaTeX result, then paste it into your destination application.
6. Press **Escape** to close. The opening shortcut brings an existing editor forward.

The BRF checkbox is for pasted ASCII braille, not ordinary print math. In BRF mode
raw display capture is disabled; input goes through NVDA's normal input table.
Use Unicode mode for direct braille-display entry. A display that sends ordinary
keyboard characters rather than NVDA braille typing gestures cannot be captured as
raw cells by this prototype.

Conversion occurs on request, not on every cell: incomplete notation is common
while typing. Success replaces the clipboard. Invalid or unsupported input leaves
the clipboard unchanged and reports an error. Clipboard failure leaves the result
available in the result box. LaTeX is copied without math delimiters.

## Translation scope

Enter one expression or equality, without UEB Nemeth opening/closing indicators.
This prototype interprets the cells as Nemeth; it does not translate literary
braille or ordinary print into Nemeth. Supported notation:

- Digits, with an optional numeric indicator; decimals with digits on both sides.
- Unprefixed lowercase Latin letters, used as individual variables.
- Addition (dots 346), subtraction (dots 36), multiplication (dots 4 then 16).
- Equality (dots 46 then 13), parentheses (dots 12356 and 23456).
- Simple fractions: start dots 1456, separator dots 34, end dots 3456.

For an ASCII braille smoke test, select BRF and enter `#2+3 .K 5`.
Expected LaTeX source: `2 + 3 = 5`.

Uppercase indicators, Greek letters, powers, subscripts, roots, matrices, mixed
numbers, complex fraction rules and implicit multiplication are unsupported.
Do not rely on this as a complete Nemeth back-translator. Unknown cells and
invalid grammar are rejected, but some valid unsupported Nemeth can share cells
with this restricted grammar. Review the result before using it.

## Project folders

- `addon/manifest.ini`: NVDA add-on metadata.
- `addon/globalPlugins/nemethEditor/__init__.py`: shortcut, editor, raw input and clipboard integration.
- `addon/globalPlugins/nemethEditor/translator.py`: independent Nemeth parser.
- `tests/`: translation tests and NVDA/wx boundary tests using stubs.
- `tools/build.py`: builds the installable archive.
- `tools/test_with_nvda_runtime.ps1`: optional test runner using installed x64 NVDA Python 3.13 in a separate process.
- `.github/workflows/test.yml`: automated testing and downloadable build artifact.
- `dist/`: generated packages, excluded from Git.

## Develop and test

With Python 3.11 or later:

```powershell
python -m unittest discover -s tests -v
python -m compileall -q addon tools
python tools/build.py
```

If only an x64 NVDA installation with Python 3.13 is available:

```powershell
pwsh -NoProfile -File tools/test_with_nvda_runtime.ps1
```

The fallback compiles a temporary Windows runtime launcher using the installed
.NET Framework compiler. It does not inject code into or restart running NVDA.

Automated checks cannot establish physical display compatibility or screen-reader
usability. Before treating a release as tested, perform these manual checks in NVDA:

1. Install the archive and confirm the shortcut opens one editor with input focus.
2. Enter Nemeth through your display, inspect the actual cell sequence, and convert.
3. Confirm copied LaTeX by pasting into a separate editor.
4. Try invalid notation and confirm the previous clipboard contents remain intact.
5. Test cursor movement, selection, backspace, Tab, Shift+Tab and display commands.
6. Switch applications and confirm ordinary braille input is unaffected.
7. Close/reopen the editor, reload plugins, and verify that capture stops on close.
8. Check speech, braille output, clipboard-busy handling and input-help behavior.

The manifest compatibility range is provisional until these manual checks pass.

## References

- [NVDA developer guide](https://download.nvaccess.org/releases/2026.2/documentation/developerGuide.html)
- [NVDA input gesture extension point](https://github.com/nvaccess/nvda/blob/master/source/inputCore.py)
- [Liblouis Nemeth cell definitions](https://github.com/liblouis/liblouis/blob/master/tables/nemethdefs.cti)
