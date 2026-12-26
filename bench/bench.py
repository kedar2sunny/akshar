"""Draw the same Hindi line with each tool and let akshar.py judge the picture.

python bench/bench.py FONT.ttf        (pip install -r bench/requirements.txt)
node bench/bench.mjs FONT.ttf OUTDIR  (npm i jspdf pdfkit pdf-lib @pdf-lib/fontkit satori @resvg/resvg-js @napi-rs/canvas regenerator-runtime)

PDFs need pdftoppm. Tools that are not installed are skipped.
"""
import shutil
import subprocess
import sys
import tempfile
from importlib.metadata import version
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills/akshar/scripts"))
import akshar  # noqa: E402

T, W, H = "हिन्दी क्षत्रिय विद्यार्थी", 900, 110
CASES = []


def case(name, pkg=None):
    def deco(fn):
        CASES.append((name, pkg, fn))
        return fn
    return deco


def pillow(font, out, engine):
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new("RGB", (W, H), "white")
    ImageDraw.Draw(im).text((20, 10), T, font=ImageFont.truetype(font, 56, layout_engine=getattr(ImageFont.Layout, engine)), fill="black")
    im.save(out)


case("Pillow, RAQM layout", "pillow")(lambda f, o: pillow(f, o, "RAQM"))
case("Pillow, BASIC layout", "pillow")(lambda f, o: pillow(f, o, "BASIC"))


def reportlab(font, out, how):
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont, shapeStr
    from reportlab.pdfgen.canvas import Canvas
    from reportlab.platypus import Paragraph
    pdfmetrics.registerFont(TTFont("D", font))
    c = Canvas(str(out), pagesize=(W, H))
    c.setFont("D", 56)
    if how.startswith("para"):
        style = ParagraphStyle("s", fontName="D", fontSize=56, leading=70, **({"shaping": 1} if how == "para+" else {}))
        q = Paragraph(T, style)
        q.wrapOn(c, W - 40, H)
        q.drawOn(c, 20, 20)
    else:
        c.drawString(20, 40, shapeStr(T, "D", 56) if how == "shapeStr" else T, **({"shaping": True} if how == "flag" else {}))
    c.save()


for _n, _h in (("drawString", ""), ("drawString, shaping=True, no rlbidi", "flag"), ("drawString with shapeStr()", "shapeStr"),
               ("Paragraph", "para"), ("Paragraph, shaping=1", "para+")):
    case("ReportLab " + _n, "reportlab")(lambda f, o, h=_h: reportlab(f, o, h))


def fpdf(font, out, shaping, cell):
    from fpdf import FPDF
    d = FPDF(unit="pt", format=(H, W), orientation="L")
    d.set_auto_page_break(False)
    d.add_page()
    d.add_font("D", fname=font)
    d.set_font("D", size=56)
    if shaping:
        d.set_text_shaping(True)
    if cell:
        d.set_xy(20, 10)
        d.cell(text=T)
    else:
        d.text(20, 70, T)
    d.output(str(out))


case("fpdf2 cell()", "fpdf2")(lambda f, o: fpdf(f, o, 0, 1))
case("fpdf2 cell(), shaping on", "fpdf2")(lambda f, o: fpdf(f, o, 1, 1))
case("fpdf2 text(), shaping on", "fpdf2")(lambda f, o: fpdf(f, o, 1, 0))


def mpl(font, out):
    import matplotlib
    matplotlib.use("agg")
    import matplotlib.pyplot as plt
    from matplotlib.font_manager import FontProperties
    fig = plt.figure(figsize=(9, 1.1), dpi=100)
    fig.text(.02, .35, T, fontproperties=FontProperties(fname=font), fontsize=40)
    fig.savefig(out)


case("Matplotlib", "matplotlib")(mpl)


@case("OpenCV putText", "opencv-python-headless")
def _(font, out):
    import cv2
    import numpy as np
    im = np.full((H, W, 3), 255, "uint8")
    cv2.putText(im, T, (20, 70), 0, 1.6, (0, 0, 0), 3)
    cv2.imwrite(str(out), im)


def svg(font, out):
    from fontTools.ttLib import TTFont
    fam = TTFont(font)["name"].getBestFamilyName()
    p = Path(out).with_suffix(".svg")
    p.write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}"><rect width="100%" height="100%" fill="white"/>'
                 f'<text x="20" y="70" font-family="{fam}" font-size="56">{T}</text></svg>', encoding="utf-8")
    return p


@case("CairoSVG", "cairosvg")
def _(font, out):
    import cairosvg
    cairosvg.svg2png(url=str(svg(font, out)), write_to=str(out))


@case("rsvg-convert", None)
def _(font, out):
    subprocess.run(["rsvg-convert", svg(font, out), "-o", out], check=True)


@case("ImageMagick label:", None)
def _(font, out):
    subprocess.run([shutil.which("magick") or "convert", "-font", font, "-pointsize", "56", "label:" + T, out], check=True)


@case("FFmpeg drawtext", None)
def _(font, out):
    txt = Path(out).with_suffix(".txt")
    txt.write_text(T, encoding="utf-8")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=white:s={W}x{H}", "-vf",
                    f"drawtext=fontfile={font}:textfile={txt}:fontsize=56:x=20:y=20", "-frames:v", "1", out], check=True)


@case("WeasyPrint", "weasyprint")
def _(font, out):
    import weasyprint
    from weasyprint.text.fonts import FontConfiguration
    fc = FontConfiguration()
    css = weasyprint.CSS(string=f"@font-face{{font-family:D;src:url({Path(font).as_uri()})}}@page{{size:{W}px {H}px;margin:0 20px}}body{{font:56px D;margin:0}}", font_config=fc)
    weasyprint.HTML(string=T).write_pdf(str(out), stylesheets=[css], font_config=fc)


def judge(name, made, font):
    img = made
    if made.suffix == ".pdf":
        img = made.with_name(made.stem + "_pdf.png")
        subprocess.run(["pdftoppm", "-r", "72", "-png", "-singlefile", made, img.with_suffix("")], check=True)
    v, r, b = akshar.compare(img, T, font)
    print(f"| {name} | {v} | {r:.2f} | {b:.2f} |")


def main():
    font = str(Path(sys.argv[1]).resolve())
    print("| Tool | Verdict | Match with right | Match with broken |\n|---|---|---|---|")
    with tempfile.TemporaryDirectory() as d:
        for i, (name, pkg, fn) in enumerate(CASES):
            made = Path(d) / f"{i}.{'pdf' if name.split()[0] in ('ReportLab', 'fpdf2', 'WeasyPrint') else 'png'}"
            try:
                label = name if not pkg else f"{name} ({version(pkg)})"
                fn(font, made)
                judge(label, made, font)
            except Exception as e:  # a missing tool should not stop the table
                print(f"| {name} | skipped: {type(e).__name__} | | |")
        if shutil.which("node"):
            subprocess.run(["node", str(ROOT / "bench/bench.mjs"), font, d], check=False)
            for f in sorted(Path(d).glob("js_*")):
                judge(f.stem[3:].replace("_", " "), f, font)


if __name__ == "__main__":
    main()
