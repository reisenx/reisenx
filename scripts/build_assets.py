# /// script
# requires-python = ">=3.13"
# dependencies = ["fonttools", "uharfbuzz", "pillow"]
# ///
"""Build README images: assets/banner.svg (text outlined) and the two experience cards.

Run from the repo root: uv run scripts/build_assets.py
Needs build/fonts/Manrope.ttf (Google Fonts, OFL).
"""

from io import BytesIO
from pathlib import Path

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
FONT = ROOT / "build/fonts/Manrope.ttf"
ASSETS = ROOT / "assets"

MAROON, BLUSH, WHITE = "#8B2332", "#F7E3E6", "#FFFFFF"


def instance(weight: int) -> tuple[TTFont, bytes]:
    font = instantiateVariableFont(TTFont(FONT), {"wght": weight})
    buf = BytesIO()
    font.save(buf)
    return font, buf.getvalue()


class Outliner:
    def __init__(self, weight: int):
        self.font, data = instance(weight)
        self.hbfont = hb.Font(hb.Face(data))
        self.upm = self.font["head"].unitsPerEm
        self.glyphs = self.font.getGlyphSet()
        self.order = self.font.getGlyphOrder()

    def _shape(self, text: str):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.hbfont, buf, {"kern": True})
        return buf.glyph_infos, buf.glyph_positions

    def width(self, text: str, size: float) -> float:
        _, pos = self._shape(text)
        return sum(p.x_advance for p in pos) * size / self.upm

    def path(self, text: str, x: float, y: float, size: float) -> str:
        infos, pos = self._shape(text)
        s = size / self.upm
        pen = SVGPathPen(self.glyphs, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
        cx = 0
        for info, p in zip(infos, pos):
            gx = x + (cx + p.x_offset) * s
            tpen = TransformPen(pen, (s, 0, 0, -s, gx, y - p.y_offset * s))
            self.glyphs[self.order[info.codepoint]].draw(tpen)
            cx += p.x_advance
        return pen.getCommands()


def svg(W: int, H: int, title: str, parts: list[str]) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
        f'viewBox="0 0 {W} {H}" role="img"><title>{title}</title>'
        f'<rect width="{W}" height="{H}" fill="{MAROON}"/>{"".join(parts)}</svg>\n'
    )


def lines(font: Outliner, fill: str, x: float, rows: list[tuple[str, float, float]], max_w: float) -> list[str]:
    out = []
    for text, y, size in rows:
        assert x + font.width(text, size) < max_w, f"{text!r} too wide"
        out.append(f'<path fill="{fill}" d="{font.path(text, x, y, size)}"/>')
    return out


def banner(bold: Outliner, medium: Outliner) -> str:
    # Tagline split over 3 lines at 54 units so it stays ~12px when the banner is 342px wide on phones.
    W, H, x = 1600, 650, 88
    parts = lines(bold, WHITE, x, [("Worralop", 200, 150), ("Srichainont", 350, 150)], W - 60)
    parts += lines(medium, BLUSH, x, [
        ("Computer Engineering @ Chulalongkorn", 450, 54),
        ("Ex-Agoda Software Engineer Intern · ML/AI", 520, 54),
        ("Computer Programming & Math Instructor", 590, 54),
    ], W - 60)
    return svg(W, H, "Worralop (Bloom) Srichainont", parts)


def course_card(bold: Outliner, medium: Outliner) -> str:
    W, H, x = 600, 430, 36
    parts = lines(bold, WHITE, x, [("2110101", 166, 124), ("Computer Programming", 240, 38)], W - 30)
    parts += lines(medium, BLUSH, x, [
        ("Python course notes in Thai for", 330, 27),
        ("every Chula Engineering freshman", 370, 27),
    ], W - 30)
    return svg(W, H, "2110101 Computer Programming course notes", parts)


def card(photo: str, out: str, role: str, org: str, focus_y: float) -> None:
    W, PH, SH = 600, 330, 100
    img = Image.open(ASSETS / photo).convert("RGB")
    # cover-crop to W x PH around a vertical focus point
    scale = max(W / img.width, PH / img.height)
    img = img.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS)
    top = min(max(round(img.height * focus_y - PH / 2), 0), img.height - PH)
    left = (img.width - W) // 2
    img = img.crop((left, top, left + W, top + PH))

    canvas = Image.new("RGB", (W, PH + SH), MAROON)
    canvas.paste(img, (0, 0))
    draw = ImageDraw.Draw(canvas)
    f_role = ImageFont.truetype(FONT, 27)
    f_role.set_variation_by_axes([700])
    f_org = ImageFont.truetype(FONT, 22)
    f_org.set_variation_by_axes([500])
    r_top, r_bot = f_role.getbbox("H")[1], f_role.getbbox("H")[3]
    o_top, o_bot = f_org.getbbox("H")[1], f_org.getbbox("H")[3]
    gap = 14
    block_h = (r_bot - r_top) + gap + (o_bot - o_top)
    top_margin = (SH - block_h) / 2 - 2
    y_role = round(PH + top_margin - r_top)
    y_org = round(PH + top_margin + (r_bot - r_top) + gap - o_top)
    draw.text((28, y_role), role, font=f_role, fill=WHITE)
    draw.text((28, y_org), org, font=f_org, fill=BLUSH)
    assert draw.textlength(role, font=f_role) < W - 56, f"{role!r} too wide"
    canvas.save(ASSETS / out, "JPEG", quality=82, optimize=True, progressive=True)


if __name__ == "__main__":
    bold, medium = Outliner(800), Outliner(500)
    (ASSETS / "banner.svg").write_text(banner(bold, medium), encoding="utf-8")
    (ASSETS / "card-2110101.svg").write_text(course_card(bold, medium), encoding="utf-8")
    card("agoda-intern.jpg", "card-agoda.jpg", "Backend Software Engineer Intern", "Agoda", 0.42)
    card("school-teaching.jpg", "card-singsamut.jpg", "Guest Math Instructor", "Singsamut School", 0.45)
    for f in ("banner.svg", "card-2110101.svg", "card-agoda.jpg", "card-singsamut.jpg"):
        print(f, (ASSETS / f).stat().st_size // 1024, "KB")
