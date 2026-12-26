---
name: akshar
description: Stops Hindi and other Indian-language text from breaking in anything Claude makes. Use whenever Hindi, Marathi, Bengali, Tamil, Telugu, Kannada, Malayalam, Gujarati, Punjabi or Odia text goes into an image, poster, social card, thumbnail, PDF, invoice, certificate, chart, Word file, video caption, subtitle, text animation or web page, or when someone says the matras are wrong, letters are split, joined letters fall apart, or boxes, question marks or dotted circles appear. Picks a tool that draws the script correctly, splits text safely for captions and animation, checks fonts, and verifies the finished image.
---

# Akshar

Indian scripts need *text shaping*: vowel signs move, and consonants join into new letters. Many common tools skip that step, so हिन्दी comes out as हनि्दी with no error. Never assume it worked. Check the output.

`A=scripts/akshar.py` below. `lint`, `split` and `scan` need only Python. The others need `pip install uharfbuzz freetype-py pillow numpy`.

## Workflow

1. **Check the words.** `python $A lint --file copy.txt`. It finds stray vowel signs, mixed scripts, damaged encoding and similar faults. It is not a spell checker. Show the person any fix that changes their wording.
2. **Pick a tool that shapes text** from the table. Read [tools.md](references/tools.md) for the exact call.
3. **Check the font.** `python $A font Font.ttf --lang hi`. Noto Sans covers every script here and is free. Set the font explicitly; do not rely on fallback.
4. **Make it.** For captions, typewriter effects, per-letter animation or truncation, read [motion-and-web.md](references/motion-and-web.md) and use `scripts/akshar.mjs`, or `split()` in `akshar.py`.
5. **Verify the finished file**, not the code. Render PDFs to PNG first (`pdftoppm -r 150 -png`), then for one line of text:

   ```bash
   python $A compare out.png --text "हिन्दी विद्यार्थी" --font Font.ttf --box 40,60,700,150
   ```

   `RIGHT` passes. `BROKEN` means change the tool. `UNCLEAR` means look: make a reference with `python $A proof "TEXT" --font Font.ttf --out ref.png`, open both images and compare them letter by letter. Use the same font file and weight as the output, and test a line that has joined letters.

In an existing project, start with `python $A scan .` to find code that will break Indian text.

## Which tool

| Making | Use | Avoid |
|---|---|---|
| Image or social card | Browser screenshot, Pillow with RAQM, Satori | Pillow BASIC, OpenCV `putText`, ImageMagick `label:`, CairoSVG |
| PDF | Browser print, WeasyPrint, PDFKit | jsPDF, pdf-lib, ReportLab and fpdf2 on default settings |
| Chart | Matplotlib 3.11 | Older Matplotlib, unless `compare` passes |
| Video captions | FFmpeg `drawtext` or `subtitles`, Remotion | Anything that places one character at a time |
| Word file | python-docx with complex-script size and font set | `run.font.size` alone |

## Rules

- Never split, slice, reverse or animate Indian text by character. Work by word, or by akshara.
- Keep `letter-spacing` at 0. It cuts the headline and separates joins.
- Give lines more room than Latin text, because marks sit above and below. Start near 1.5 and look.
- Do not use italics or all-caps styling for emphasis. Use weight or colour.
- Do not let an image model draw the words. Generate the picture without text and add the text with a tool above.
- Do not claim the wording is correct because it renders correctly. Suggest a native reader for anything printed or published.
