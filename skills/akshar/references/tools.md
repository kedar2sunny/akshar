# Tools, tested

Each tool drew हिन्दी क्षत्रिय विद्यार्थी in Noto Sans Devanagari, and `akshar.py compare` judged the picture. Tested December 2026 on Linux. Rerun with `bench/bench.py` in the repository. Versions change, so always check your own output.

| Tool | Result |
|---|---|
| Pillow 13.0.0, RAQM layout | Right |
| Pillow 13.0.0, BASIC layout | Broken |
| Matplotlib 3.11.2, PNG and PDF | Right |
| OpenCV 5.1.0 `putText` | Question marks |
| ReportLab 5.2.0 `drawString` | Broken |
| ReportLab 5.2.0 `drawString(shaping=True)` without `rlbidi` | Broken, no warning |
| ReportLab 5.2.0 `drawString(shapeStr(...))` | Right |
| ReportLab 5.2.0 `Paragraph` | Broken |
| ReportLab 5.2.0 `Paragraph`, style `shaping=1` | Right |
| fpdf2 2.9.0 `cell()` | Broken |
| fpdf2 2.9.0 `cell()` after `set_text_shaping(True)` | Right |
| fpdf2 2.9.0 `text()` after `set_text_shaping(True)` | Broken |
| WeasyPrint 70.0 | Right |
| CairoSVG 2.9.1 | Broken |
| rsvg-convert | Right |
| ImageMagick 6 `label:` (build without RAQM) | Broken |
| FFmpeg 6.1 `drawtext` and `subtitles` | Right |
| Chrome | Right |
| PDFKit 0.21.0 | Right |
| Satori 0.67.1 | Right |
| @napi-rs/canvas 1.2.1 | Right |
| jsPDF 4.2.1 | Broken |
| pdf-lib 1.17.1 with @pdf-lib/fontkit | Vowel signs misplaced, gaps between letters |
| @resvg/resvg-js 2.6.2, SVG `<text>` | Letters overlap |

## Calls that work

**Pillow.** Stop if RAQM is missing, because Pillow falls back quietly.

```python
from PIL import ImageFont, features
assert features.check("raqm"), "This Pillow cannot shape Indian text"
font = ImageFont.truetype("NotoSansDevanagari-Regular.ttf", 56, layout_engine=ImageFont.Layout.RAQM)
```

Draw whole lines with one `text()` call. Measure with `font.getlength(line)`, never by adding up characters.

**ReportLab.** Needs `pip install uharfbuzz`.

```python
from reportlab.pdfbase.ttfonts import TTFont, shapeStr
pdfmetrics.registerFont(TTFont("Deva", "NotoSansDevanagari-Regular.ttf"))
canvas.drawString(20, 40, shapeStr(text, "Deva", 14))
style = ParagraphStyle("hi", fontName="Deva", fontSize=14, leading=21, shaping=1)
```

**fpdf2.** Needs `pip install uharfbuzz`. Use `cell()` or `multi_cell()`, not `text()`.

```python
pdf.add_font("Deva", fname="NotoSansDevanagari-Regular.ttf")
pdf.set_font("Deva", size=14)
pdf.set_text_shaping(True)
```

**FFmpeg.** Put the text in a UTF-8 file; it avoids quoting trouble. The build needs `--enable-libharfbuzz`.

```bash
ffmpeg -i in.mp4 -vf "drawtext=fontfile=NotoSansDevanagari-Regular.ttf:textfile=line.txt:fontsize=64:x=(w-tw)/2:y=h-200" out.mp4
```

**python-docx.** Word keeps a separate size and font for complex scripts, and `run.font.size` does not set them. Without this the letters are correct but tiny, or in the wrong font.

```python
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt

def style_indic(run, font, pt, lang="hi-IN"):
    run.font.size, run.font.name = Pt(pt), font
    props = run._r.get_or_add_rPr()
    props.rFonts.set(qn("w:cs"), font)
    for tag, attr, value in (("w:szCs", "w:val", str(int(pt * 2))), ("w:lang", "w:bidi", lang)):
        el = OxmlElement(tag)
        el.set(qn(attr), value)
        props.append(el)
```

## Copying text out of a PDF

A PDF can look right and still copy as scrambled text. If people will search, copy or use a screen reader on it, run `pdftotext out.pdf -` and compare it with the source. Browser output is usually the safest place to start.

## Fonts

Noto Sans has a family for each script (Devanagari, Bengali, Tamil, Telugu, Kannada, Malayalam, Gujarati, Gurmukhi, Oriya). They are on Google Fonts, and on npm as `@expo-google-fonts/noto-sans-devanagari` and similar, as `.ttf` files. Fonts named Kruti Dev, DevLys, Shusha, Chanakya or Bamini use old encodings: text typed for them must be converted to Unicode first.
