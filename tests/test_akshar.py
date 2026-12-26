import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/akshar/scripts"))
import akshar as k  # noqa: E402

FONTS = os.environ.get("AKSHAR_FONTS")
NOTO = {"Odia": "Oriya"}


class Split(unittest.TestCase):
    def test_word_lists(self):
        for code, d in k.languages().items():
            for w in d["words"]:
                with self.subTest(code=code, word=w["text"]):
                    self.assertEqual(k.split(w["text"]), w["aksharas"])
                    self.assertEqual({k.script_of(c) for c in w["text"]} - {None}, {d["script"]})

    def test_other_text(self):
        self.assertEqual(k.split("ab 👨‍👩‍👧🇮🇳"), ["a", "b", " ", "👨‍👩‍👧", "🇮🇳"])

    def test_zwnj_keeps_letters_apart(self):
        self.assertEqual(len(k.split("क्\u200cष")), 2)


class Lint(unittest.TestCase):
    BAD = {"अाम": "full vowel", "कीा": "two vowel signs", "दु:ख": "visarga", "राम |": "danda", "ि क": "no letter",
           "हिন্দি": "mixes", "क्…": "cut in the middle", "१2": "two sets of digits", "हिन्\u200bदी": "invisible", "à¤¹à¤¿": "Latin-1"}

    def test_faults(self):
        for text, want in self.BAD.items():
            with self.subTest(text):
                self.assertIn(want, " ".join(m for _, m in k.lint(text)))

    def test_clean(self):
        for text in ["नमस्ते दुनिया। समय: 5:30", "ஆய்வு கௌ", "র\u200d্যাব অ্যাপ", "അവൻ", "Hello | world"]:
            with self.subTest(text):
                self.assertEqual(k.lint(text), [])
        for d in k.languages().values():
            for w in d["words"]:
                with self.subTest(w["text"]):
                    self.assertEqual(k.lint(w["text"]), [])


class Scan(unittest.TestCase):
    def test_traps(self):
        for line, ext in [("t.split('')", ".js"), ("a{letter-spacing: 2px}", ".css"), ("cv2.putText(i, t)", ".py"),
                          ("style={{letterSpacing: 4}}", ".tsx"), ("import { PDFDocument } from 'pdf-lib'", ".ts"),
                          ("c.drawString(1, 2, t, shaping=True)", ".py"), ("from fpdf import FPDF", ".py")]:
            with self.subTest(line):
                self.assertTrue(k.scan_source(line, ext))

    def test_quiet(self):
        for line, ext in [("t.split(' ')", ".js"), ("a{letter-spacing: 0}", ".css"), ("a{letter-spacing:0px;}", ".css"),
                          ("a{letter-spacing: normal}", ".css"), ("style={{letterSpacing: 0}}", ".tsx"),
                          ("c.drawString(1, 2, shapeStr(t, f, 9))", ".py"), ("t.split('')  // akshar: ok", ".js")]:
            with self.subTest(line):
                self.assertEqual(k.scan_source(line, ext), [])


@unittest.skipUnless(FONTS, "set AKSHAR_FONTS to a folder of Noto fonts")
class Drawing(unittest.TestCase):
    def test_right_and_broken(self):
        from PIL import Image, ImageDraw, ImageFont, features
        if not features.check("raqm"):
            self.skipTest("Pillow has no RAQM")
        with tempfile.TemporaryDirectory() as tmp:
            for code, d in k.languages().items():
                name = NOTO.get(d["script"], d["script"])
                font = str(next(Path(FONTS).rglob(f"NotoSans{name}*Regular.ttf")))
                self.assertEqual(k.check_font(font, code)[code], [])
                text = max((w["text"] for w in d["words"]), key=lambda t: sum(map(k.is_virama, t)) * 100 + len(t))
                for want, engine in (("right", ImageFont.Layout.RAQM), ("broken", ImageFont.Layout.BASIC)):
                    im = Image.new("RGB", (900, 200), (20, 30, 80))
                    ImageDraw.Draw(im).text((40, 40), text, font=ImageFont.truetype(font, 60, layout_engine=engine), fill="white")
                    im.save(f"{tmp}/x.png")
                    with self.subTest(code=code, text=text, want=want):
                        self.assertEqual(k.compare(f"{tmp}/x.png", text, font)[0], want)


if __name__ == "__main__":
    unittest.main()
