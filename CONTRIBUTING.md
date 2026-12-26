# Contributing

## If you read an Indian language (no coding)

Open your language's file in [`skills/akshar/scripts/languages`](skills/akshar/scripts/languages). Each word has a list called `aksharas`: the units a reader would never want split across two boxes.

1. Check the spelling and the splits. Fix anything wrong.
2. Add two or three everyday words with joined letters.
3. Change `checked_by_native_reader` to `true`.

You can edit on GitHub with the pencil button; it opens a pull request for you. Say in it that you read the language.

| Language | File | Native check |
|---|---|---|
| Hindi | `hi.json` | wanted |
| Marathi | `mr.json` | wanted |
| Bengali | `bn.json` | wanted |
| Tamil | `ta.json` | wanted |
| Telugu | `te.json` | wanted |
| Kannada | `kn.json` | wanted |
| Malayalam | `ml.json` | wanted |
| Gujarati | `gu.json` | wanted |
| Punjabi | `pa.json` | wanted |
| Odia | `or.json` | wanted |

**New languages in the same scripts** (Assamese, Nepali, Konkani, Maithili, Dogri, Bodo, Sanskrit) need only a new JSON file. A new script, such as Urdu, Santali or Sinhala, also needs code. Open an issue first.

## If you code

- **Test another tool.** Add a case to `bench/bench.py` or `bench/bench.mjs`: PowerPoint, Excel, Go, Rust, Flutter, Android and Canva-style editors are all untested. Include the version and the picture.
- **Report a break.** The most useful bug report has the text, font, tool, version and image.
- **Add a scan rule** in `akshar.py`, with a test.

## Before a pull request

```bash
python -m unittest discover -s tests -v
node tests/akshar.test.mjs
```

Set `AKSHAR_FONTS` to a folder of Noto `.ttf` files to run the drawing tests too. Contributions are released under the [MIT License](LICENSE).
