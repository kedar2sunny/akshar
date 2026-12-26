# Akshar

**A Claude skill that stops Hindi and other Indian-language text from breaking in images, PDFs, videos and web pages.**

![The same words drawn right and broken](media/right-vs-broken.png)

Ask an AI assistant for a Hindi poster, invoice or caption and the letters often fall apart, with no error message. The cause is the tool it picked, and most people who can't read the script never notice. Akshar makes Claude pick a tool that works, then check the finished picture.

## What we found

One Hindi line, drawn with common tools at their December 2026 versions and judged by the checker in this repo:

| Broken | Right |
|---|---|
| jsPDF, pdf-lib, CairoSVG, resvg-js `<text>` | Chrome, PDFKit, Satori, WeasyPrint |
| ReportLab and fpdf2 on default settings | ReportLab and fpdf2 with the right call |
| Pillow BASIC, OpenCV `putText`, ImageMagick `label:` | Pillow RAQM, Matplotlib 3.11, FFmpeg |

ReportLab's `drawString(shaping=True)` still draws broken text, silently, if the `rlbidi` package is missing. Full table and working code: [tools.md](skills/akshar/references/tools.md).

## Install

In Claude Code:

```text
/plugin marketplace add kedar2sunny/akshar
/plugin install akshar@akshar
```

Or copy `skills/akshar` into `~/.claude/skills/`. Then ask as usual: *"Make a Diwali sale poster in Hindi"*, or *"Why are the matras wrong in this PDF?"*

## Use it without Claude

```bash
cd skills/akshar/scripts
pip install uharfbuzz freetype-py pillow numpy      # only for font, proof and compare

python akshar.py compare poster.png --text "हिन्दी विद्यार्थी" --font NotoSansDevanagari-Regular.ttf
# BROKEN  match with right rendering 0.19, with broken rendering 0.88

python akshar.py scan my-project/                   # code that will break Indian text
python akshar.py lint "दु:ख की बात"                  # typing and encoding faults
python akshar.py font SomeFont.ttf --lang ta        # can this font draw Tamil?
python akshar.py split "क्षत्रिय"                     # क्ष | त्रि | य
```

[`akshar.mjs`](skills/akshar/scripts/akshar.mjs) is a small JavaScript file with no dependencies, for captions and text animation. It keeps Kannada, Punjabi and Tamil joined letters whole, which `Intl.Segmenter` does not.

## Languages

Hindi, Marathi, Bengali, Tamil, Telugu, Kannada, Malayalam, Gujarati, Punjabi and Odia.

**Native readers wanted.** The word lists were machine-written and no native reader has checked them yet. Checking your language takes about ten minutes and needs no coding: see [CONTRIBUTING.md](CONTRIBUTING.md).

## Limits

- `compare` judges one line at a time and needs the exact font file. In our test of 660 images it was never wrong, but it answered "unclear" for 247 of them, mostly short words with few joined letters. Those images were made with Pillow, so expect other results on photos or busy backgrounds.
- `lint` finds broken text, not spelling or grammar mistakes.
- Urdu, Assamese, Nepali, Konkani, Santali and others are not covered yet.

## License

[MIT](LICENSE)
