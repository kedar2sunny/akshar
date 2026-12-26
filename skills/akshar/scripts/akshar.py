"""Check that Indian-language text survives images, PDFs, video and web pages.

  akshar.py lint    TEXT | --file F            find broken or mistyped text
  akshar.py split   TEXT                       split into whole letters (aksharas)
  akshar.py font    FONT [--lang hi]           can this font draw the language?
  akshar.py proof   TEXT --font F --out P.png  picture of right and wrong rendering
  akshar.py compare IMAGE --text T --font F    was this image drawn right or broken?
  akshar.py scan    PATH...                    find code that breaks Indian text

lint, split and scan need only Python. The rest need:
  pip install uharfbuzz freetype-py pillow numpy
Exit code: 0 fine, 1 problems found, 2 cannot tell or bad input.
"""
import argparse
import json
import re
import sys
import unicodedata as ud
from pathlib import Path

HERE = Path(__file__).resolve().parent
ZWJ, ZWNJ, DOTTED = "\u200d", "\u200c", "\u25cc"

# script: (block start, block end, virama, consonant ranges)
SCRIPTS = {
    "Devanagari": (0x900, 0x97F, 0x94D, ((0x915, 0x939), (0x958, 0x95F), (0x978, 0x97F))),
    "Bengali": (0x980, 0x9FF, 0x9CD, ((0x995, 0x9B9), (0x9DC, 0x9DF), (0x9F0, 0x9F1))),
    "Gurmukhi": (0xA00, 0xA7F, 0xA4D, ((0xA15, 0xA39), (0xA59, 0xA5E))),
    "Gujarati": (0xA80, 0xAFF, 0xACD, ((0xA95, 0xAB9), (0xAF9, 0xAF9))),
    "Odia": (0xB00, 0xB7F, 0xB4D, ((0xB15, 0xB39), (0xB5C, 0xB5F), (0xB71, 0xB71))),
    "Tamil": (0xB80, 0xBFF, 0xBCD, ((0xB95, 0xBB9),)),
    "Telugu": (0xC00, 0xC7F, 0xC4D, ((0xC15, 0xC39), (0xC58, 0xC5A))),
    "Kannada": (0xC80, 0xCFF, 0xCCD, ((0xC95, 0xCB9), (0xCDD, 0xCDE))),
    "Malayalam": (0xD00, 0xD7F, 0xD4D, ((0xD15, 0xD3A),)),
}
SHARED = {"\u0964", "\u0965"}  # danda and double danda serve every script


def script_of(ch):
    if ch in SHARED:
        return None
    c = ord(ch)
    return next((n for n, s in SCRIPTS.items() if s[0] <= c <= s[1]), None)


def is_consonant(ch):
    s = script_of(ch)
    return bool(s) and any(a <= ord(ch) <= b for a, b in SCRIPTS[s][3])


def is_virama(ch):
    s = script_of(ch)
    return bool(s) and ord(ch) == SCRIPTS[s][2]


def is_mark(ch):
    return ud.category(ch)[0] == "M"


# ---------------------------------------------------------------- split

def _extends(prev, ch):
    if is_mark(ch) or ch in (ZWJ, ZWNJ) or 0x1F3FB <= ord(ch) <= 0x1F3FF:
        return True
    if prev[-1] == ZWJ and not script_of(prev[0]):  # emoji sequences
        return True
    flag = [0x1F1E6 <= ord(c) <= 0x1F1FF for c in prev]
    return 0x1F1E6 <= ord(ch) <= 0x1F1FF and flag == [True]


def _joins(prev, rest):
    """True when prev ends in a virama that binds it to the next consonant."""
    core = prev.rstrip(ZWJ)
    if not core or not is_virama(core[-1]) or not is_consonant(rest[0]):
        return False
    if script_of(core[-1]) != script_of(rest[0]):
        return False
    if script_of(rest[0]) != "Tamil":
        return True
    # Tamil shows its virama; only ksha and shri are joined letters
    return (core == "க்" and rest[0] == "ஷ") or (core in ("ஸ்", "ஶ்") and rest[:2] == "ரீ")


def split(text):
    """Split text into units that must never be separated on screen."""
    out = []
    for i, ch in enumerate(text):
        if out and (_extends(out[-1], ch) or _joins(out[-1], text[i:])):
            out[-1] += ch
        else:
            out.append(ch)
    return out


# ---------------------------------------------------------------- lint

WORD = re.compile(r"[^\s]+")


def lint(text):
    """Return (position, problem) pairs."""
    text = text.lstrip("\ufeff")
    probs = []

    def add(i, msg):
        probs.append((i, msg))

    for m in re.finditer("\ufffd+", text):
        add(m.start(), "replacement character: the text was damaged when it was read or saved")
    for m in re.finditer(r"(?:à[¤¥¦§¨©ª«¬\u00ad®¯°±²³´µ].?){2,}", text):
        add(m.start(), "UTF-8 read as Latin-1: open the file as UTF-8")
    for m in re.finditer(DOTTED, text):
        add(m.start(), "dotted circle typed into the text")

    def vowel_sign(c):
        return is_mark(c) and "VOWEL SIGN" in ud.name(c, "")

    nfc = ud.normalize("NFC", text)
    if nfc == text or len(nfc) != len(text):
        scan_text = nfc
    else:
        scan_text = text
    prev = ""
    for i, ch in enumerate(scan_text):
        if script_of(ch) and is_mark(ch):
            if not prev or not (script_of(prev) or prev in (ZWJ, ZWNJ, DOTTED, "\u00a0", "-")):
                add(i, f"{ud.name(ch)} has no letter to sit on")
            elif vowel_sign(ch) and vowel_sign(prev):
                add(i, "two vowel signs on one letter")
            elif vowel_sign(ch) and is_virama(prev):
                add(i, "vowel sign after a virama: one of them is a typing error")
            elif vowel_sign(ch) and "LETTER" in ud.name(prev, "") and not is_consonant(prev):
                full = ud.name(prev, "")
                if "LETTER" in full and ud.category(prev) == "Lo" and "SIGN" not in full:
                    add(i, "vowel sign on a full vowel: use the single letter instead, such as आ not अ + ा")
        prev = ch

    for m in WORD.finditer(scan_text):
        w, at = m[0], m.start()
        names = {s for s in map(script_of, w) if s}
        if not names:
            continue
        if len(names) > 1:
            add(at, f"{w!r} mixes {' and '.join(sorted(names))}")
        for x in re.finditer("[\u200b\u00ad\u2060\ufeff]", w):
            add(at + x.start(), "invisible character inside a word")
        for j, c in enumerate(w):
            if c in (ZWJ, ZWNJ):
                near = w[max(0, j - 1):j] + w[j + 1:j + 2]
                if not any(is_virama(n) for n in near):
                    add(at + j, "joiner character that has nothing to join")
        for x in re.finditer(":", w):
            j = x.start()
            if 0 < j < len(w) - 1 and script_of(w[j - 1]) in ("Devanagari", "Gujarati") and is_consonant(w[j + 1]):
                add(at + j, "colon used in place of visarga (ः)")
        x = re.search("(.)(\u2026|\\.\\.\\.)$", w)
        if x and is_virama(x[1]) and script_of(x[1]) not in ("Tamil", "Malayalam"):
            add(at, "text cut in the middle of a joined letter")
        for run in re.findall(r"\d[\d,.]*", w):
            if len({"ascii" if c.isascii() else script_of(c) for c in run if c.isdigit()}) > 1:
                add(at, f"{run!r} mixes two sets of digits")
    for m in re.finditer(r"(?<=\S)\s?\|(?=\s|$)", scan_text):
        if script_of(scan_text[m.start() - 1]) in ("Devanagari", "Bengali", "Gurmukhi", "Odia"):
            add(m.start(), "| used in place of the danda (।)")
    return sorted(set(probs))


# ---------------------------------------------------------------- drawing

def _need():
    try:
        import freetype
        import numpy
        import uharfbuzz
        from PIL import Image
    except ImportError as e:
        raise SystemExit(f"{e.name} is missing. Run: pip install uharfbuzz freetype-py pillow numpy")
    return uharfbuzz, freetype, numpy, Image


def load_font(path):
    hb = _need()[0]
    if not Path(path).is_file():
        raise SystemExit(f"No font at {path}")
    face = hb.Face(hb.Blob.from_file_path(str(path)))
    return hb.Font(face)


def shape(font, text):
    """Correct glyphs: (glyph id, x offset, y offset, advance)."""
    hb = _need()[0]
    buf = hb.Buffer()
    buf.add_str(text)
    buf.guess_segment_properties()
    hb.shape(font, buf)
    return [(i.codepoint, p.x_offset, p.y_offset, p.x_advance) for i, p in zip(buf.glyph_infos, buf.glyph_positions)]


def unshaped(font, text):
    """What a renderer without text shaping draws: one glyph per code point."""
    return [(g, 0, 0, font.get_glyph_h_advance(g)) for g in (font.get_nominal_glyph(ord(c)) or 0 for c in text)]


def draw(path, glyphs, upem, size=96):
    """Greyscale array of the glyph run, dark ink = 255, cropped to the ink."""
    _, ft, np, _ = _need()
    face = ft.Face(str(path))
    face.set_pixel_sizes(0, size)
    k = size / upem
    width = int(sum(g[3] for g in glyphs) * k) + 4 * size
    canvas = np.zeros((size * 4, width), np.uint8)
    x = size
    for gid, dx, dy, adv in glyphs:
        face.load_glyph(gid, ft.FT_LOAD_RENDER | ft.FT_LOAD_NO_HINTING)
        s = face.glyph
        bm = s.bitmap
        if bm.width:
            a = np.array(bm.buffer, np.uint8).reshape(bm.rows, bm.pitch)[:, :bm.width]
            left, top = round(x + dx * k) + s.bitmap_left, round(size * 2.5 - dy * k) - s.bitmap_top
            y0, x0 = max(top, 0), max(left, 0)
            part = canvas[y0:top + bm.rows, x0:left + bm.width]
            np.maximum(part, a[y0 - top:y0 - top + part.shape[0], x0 - left:x0 - left + part.shape[1]], out=part)
        x += adv * k
    return crop(canvas)


def crop(a, level=60):
    np = _need()[2]
    ys, xs = np.where(a > level)
    if not len(ys):
        return a[:0, :0]
    return a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]


# ---------------------------------------------------------------- font

def languages():
    return {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted((HERE / "languages").glob("*.json"))}


def check_text_in_font(font, text):
    """Return a problem string, or None when the font can draw the text."""
    glyphs = shape(font, text)
    if any(g[0] == 0 for g in glyphs):
        missing = sorted({c for c in text if not c.isspace() and c not in (ZWJ, ZWNJ) and not font.get_nominal_glyph(ord(c))})
        return f"no glyph for {' '.join(missing)}" if missing else "empty box"
    circle = font.get_nominal_glyph(ord(DOTTED))
    if circle and DOTTED not in text and any(g[0] == circle for g in glyphs):
        return "a dotted circle appears: the text or the font is wrong"
    pairs = [i for i in range(1, len(text) - 1) if is_virama(text[i]) and is_consonant(text[i - 1]) and is_consonant(text[i + 1])]
    if pairs and script_of(text[pairs[0]]) != "Tamil" and [g[0] for g in glyphs] == [g[0] for g in unshaped(font, text)]:
        return "has the letters but no joining rules"
    return None


def check_font(path, lang=None):
    """Return {language code: [problems]}. Without lang, only languages the font has letters for."""
    font, res = load_font(path), {}
    for code, d in languages().items():
        words = [w["text"] for w in d["words"]]
        if lang and code != lang:
            continue
        first = next(c for c in words[0] if is_consonant(c))
        if not lang and not font.get_nominal_glyph(ord(first)):
            continue
        bad = [(w, check_text_in_font(font, w)) for w in words]
        res[code] = [f"{w}: {p}" for w, p in bad if p]
        if not font.get_nominal_glyph(0x20B9):
            res[code].append("₹: no rupee sign, so prices need a second font")
    return res


# ---------------------------------------------------------------- compare

def _ink(image, box=None):
    _, _, np, Image = _need()
    im = Image.open(image)
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA")
        base = Image.new("RGBA", im.size, "white")
        base.alpha_composite(im)
        im = base
    im = im.convert("RGB")
    if box:
        im = im.crop(box)
    a = np.asarray(im).astype(np.int16)
    edge = np.concatenate([a[0], a[-1], a[:, 0], a[:, -1]])
    diff = np.abs(a - np.median(edge, axis=0)).max(axis=2)
    top = diff.max()
    return crop((diff * 255.0 / top).astype(np.uint8) if top > 40 else np.zeros(diff.shape, np.uint8))


def _score(ink, ref):
    """Overlap from 0 to 1 after matching size, marked down when proportions differ."""
    _, _, np, Image = _need()
    if not ink.size or not ref.size:
        return 0.0
    size = (max(8, round(64 * ref.shape[1] / ref.shape[0])), 64)
    a, b = (np.asarray(Image.fromarray(x).resize(size, Image.BOX)).astype(float) / 255 for x in (ink, ref))
    ra, rb = ink.shape[1] / ink.shape[0], ref.shape[1] / ref.shape[0]
    return float(np.minimum(a, b).sum() / max(np.maximum(a, b).sum(), 1e-6) * min(ra / rb, rb / ra))


def compare(image, text, fontfile, box=None):
    """Return (verdict, right score, broken score). verdict: right, broken or unclear."""
    font = load_font(fontfile)
    good, bad = shape(font, text), unshaped(font, text)
    if [g[0] for g in good] == [g[0] for g in bad]:
        return "unclear", 0.0, 0.0
    ink = _ink(image, box)
    r, b = (_score(ink, draw(fontfile, g, font.face.upem)) for g in (good, bad))
    if max(r, b) < 0.55 or abs(r - b) < 0.1:
        return "unclear", r, b
    return ("right" if r > b else "broken"), r, b


def proof(text, fontfile, out):
    _, _, np, Image = _need()
    from PIL import ImageDraw, ImageFont
    font, rows = load_font(fontfile), []
    label = ImageFont.load_default(20)
    for line in [t for t in text.splitlines() if t.strip()]:
        for name, fn, colour in (("RIGHT", shape, (20, 120, 60)), ("BROKEN", unshaped, (190, 30, 30))):
            rows.append((name, draw(fontfile, fn(font, line), font.face.upem, 64), colour))
    if not rows:
        raise SystemExit("No text given")
    w = max(r[1].shape[1] for r in rows) + 160
    h = sum(r[1].shape[0] + 34 for r in rows) + 20
    im, y = Image.new("RGB", (w, h), "white"), 20
    d = ImageDraw.Draw(im)
    for name, a, colour in rows:
        d.text((16, y + a.shape[0] / 2 - 12), name, font=label, fill=colour)
        im.paste((20, 20, 20), (130, y), Image.fromarray(a))
        y += a.shape[0] + 34
    im.save(out)


# ---------------------------------------------------------------- scan

PY, WEB = {".py", ".ipynb"}, {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".html", ".vue", ".svelte"}
STYLE = WEB | {".css", ".scss", ".less"}
RULES = [
    (PY, r"Layout\.BASIC|LAYOUT_BASIC", "Pillow basic layout breaks joined letters. Use ImageFont.Layout.RAQM"),
    (PY, r"cv2\.putText", "OpenCV putText draws ? for Indian text. Draw it with Pillow"),
    (PY, r"import cairosvg|from cairosvg", "CairoSVG breaks joined letters. Use rsvg-convert or a browser"),
    (PY, r"\.draw(?:Right|Centred)?String\((?!.*shapeStr)", "ReportLab drawString breaks joined letters, even with shaping=True when rlbidi is absent. See references/tools.md"),
    (PY, r"ParagraphStyle\((?!.*shaping)", "ReportLab paragraphs need shaping=1 in the style"),
    (WEB, r"\.split\(\s*(?:''|\"\"|``)\s*\)", "split('') tears letters apart. Use aksharas() from akshar.mjs"),
    (WEB, r"\.(?:slice|substring|substr)\(\s*0\s*,", "cutting by index can stop inside a letter. Use truncate() from akshar.mjs"),
    (WEB, r"SplitText|splitting\(|SplitType", "text splitters must work by word, or by akshara, never by character"),
    (WEB, r"""(?:from|import|require)\W+jspdf""", "jsPDF breaks joined letters. Use PDFKit or print from a browser"),
    (WEB, r"""(?:from|import|require)\W+pdf-lib\b""", "pdf-lib misplaces vowel signs. Use PDFKit or print from a browser"),
    (WEB, r"""(?:from|import|require)\W+@resvg/resvg-js""", "resvg-js overlaps letters in SVG <text>. Convert text to paths first (Satori does)"),
    (STYLE, r"letter-?[sS]pacing\s*:(?!\s*['\"]?(?:0[a-z%]*|normal|inherit)['\"]?\s*(?:[;,}'\"]|$))", "letter spacing breaks the headline and joins. Use 0 for Indian text"),
    (STYLE, r"word-break\s*:\s*break-all|wordBreak\s*:\s*['\"]break-all", "break-all can cut a word anywhere. Use overflow-wrap: break-word"),
    (PY | STYLE | {".sh", ".md"}, r"(?i)kruti ?dev|\bshusha\b|\bbamini\b|chanakya ?(?:font|ttf)|\bdevlys\b", "old non-Unicode font: convert the text to Unicode first"),
]
SKIP = {"node_modules", ".git", "dist", "build", "venv", ".venv", "__pycache__", "site-packages"}


def scan_source(text, suffix):
    out = []
    for n, line in enumerate(text.splitlines(), 1):
        if len(line) > 2000 or "akshar: ok" in line:
            continue
        out += [(n, msg) for exts, rx, msg in RULES if suffix in exts and re.search(rx, line)]
    if suffix in PY and re.search(r"from fpdf|import fpdf", text):
        if "set_text_shaping" not in text:
            out.append((1, "fpdf2 breaks joined letters until you call pdf.set_text_shaping(True)"))
        out += [(n, "fpdf2 text() ignores shaping. Use cell() or multi_cell()")
                for n, line in enumerate(text.splitlines(), 1) if re.search(r"\bpdf\.text\(", line)]
    return sorted(set(out))


def scan(paths):
    exts, found = set().union(*(r[0] for r in RULES)), []
    for p in map(Path, paths):
        files = [p] if p.is_file() else [f for f in sorted(p.rglob("*")) if f.is_file() and not SKIP & set(f.relative_to(p).parts)]
        for f in files:
            if f.suffix.lower() in exts:
                found += [(f, n, m) for n, m in scan_source(f.read_text(encoding="utf-8", errors="replace"), f.suffix.lower())]
    return found


# ---------------------------------------------------------------- command line

def main(argv=None):
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("lint", "split", "proof"):
        c = sub.add_parser(name)
        c.add_argument("text", nargs="?")
        c.add_argument("--file")
        if name == "proof":
            c.add_argument("--font", required=True)
            c.add_argument("--out", required=True)
    c = sub.add_parser("font")
    c.add_argument("font")
    c.add_argument("--lang")
    c = sub.add_parser("compare")
    c.add_argument("image")
    c.add_argument("--text", required=True)
    c.add_argument("--font", required=True)
    c.add_argument("--box", help="left,top,right,bottom in pixels, around that one line of text")
    c = sub.add_parser("scan")
    c.add_argument("paths", nargs="+")
    a = p.parse_args(argv)

    if a.cmd in ("lint", "split", "proof"):
        if (a.text is None) == (a.file is None):
            p.error("give either TEXT or --file")
        text = a.text if a.file is None else Path(a.file).read_text(encoding="utf-8", errors="replace")
    if a.cmd == "lint":
        probs = lint(text)
        for i, m in probs:
            print(f"line {text.count(chr(10), 0, i) + 1}, near {text[max(0, i - 8):i + 8]!r}: {m}")
        print(f"{len(probs)} problem(s)" if probs else "Text is clean")
        return bool(probs)
    if a.cmd == "split":
        print(" | ".join(split(text)))
        return 0
    if a.cmd == "proof":
        proof(text, a.font, a.out)
        print(f"Saved {a.out}")
        return 0
    if a.cmd == "font":
        if a.lang and a.lang not in languages():
            p.error(f"no word list for {a.lang}. Known: {', '.join(languages())}")
        res = check_font(a.font, a.lang)
        if not res:
            print("This font has no Indian-language letters")
            return 1
        for code, bad in res.items():
            print(f"{'FAIL' if bad else 'ok  '} {code} {languages()[code]['name']}")
            for b in bad:
                print(f"     {b}")
        return any(res.values())
    if a.cmd == "compare":
        box = tuple(int(v) for v in a.box.split(",")) if a.box else None
        verdict, r, b = compare(a.image, a.text, a.font, box)
        print(f"{verdict.upper()}  match with right rendering {r:.2f}, with broken rendering {b:.2f}")
        if verdict == "unclear":
            print("Look at the image yourself. Check the text, font and box, and that it is one line.")
        return {"right": 0, "broken": 1, "unclear": 2}[verdict]
    found = scan(a.paths)
    for f, n, m in found:
        print(f"{f}:{n}: {m}")
    print(f"{len(found)} place(s) to check" if found else "Nothing found")
    return bool(found)


if __name__ == "__main__":
    sys.exit(int(main()))
