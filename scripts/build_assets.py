# /// script
# requires-python = ">=3.13"
# dependencies = ["fonttools", "uharfbuzz", "pillow"]
# ///
"""Build README images: banner, cards, hero CTAs, skill/language chips, and Gmail icon.

Run from the repo root: uv run scripts/build_assets.py
Needs build/fonts/Manrope.ttf (Google Fonts, OFL) and Windows LeelaUIb.ttf for Thai pill.
"""

from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
FONT = ROOT / "build/fonts/Manrope.ttf"
THAI_FONT = Path(r"C:\Windows\Fonts\LeelaUIb.ttf")
ASSETS = ROOT / "assets"
BADGES = ASSETS / "badges"

MAROON = "#8B2332"
MAROON_DARK = "#6E1926"
STRIPE = "#7C1E2B"
BLUSH = "#F7E3E6"
BLUSH_SURFACE = "#FBF3F4"
BLUSH_BORDER = "#D9B8BC"
DARK_SURFACE = "#161B22"
DARK_BORDER = "#4A2B31"
ROSE_DARK = "#F08A98"
WHITE = "#FFFFFF"
GMAIL_RED = "#EA4335"


def instance(weight: int) -> tuple[TTFont, bytes]:
    font = instantiateVariableFont(TTFont(FONT), {"wght": weight})
    buf = BytesIO()
    font.save(buf)
    return font, buf.getvalue()


class Outliner:
    def __init__(self, weight: int | None = None, font_path: Path | None = None):
        if font_path is not None:
            data = font_path.read_bytes()
            self.font = TTFont(BytesIO(data))
        else:
            assert weight is not None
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


def patterned_maroon_svg(
    W: int, H: int, rx: int, title: str, parts: list[str], prefix: str
) -> str:
    defs = (
        f'<defs>'
        f'<linearGradient id="{prefix}-bg" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0%" stop-color="{MAROON}"/>'
        f'<stop offset="100%" stop-color="{MAROON_DARK}"/>'
        f'</linearGradient>'
        f'<pattern id="{prefix}-pat" width="36" height="36" patternUnits="userSpaceOnUse" patternTransform="rotate(-35)">'
        f'<line x1="0" y1="0" x2="0" y2="36" stroke="{STRIPE}" stroke-width="2" stroke-opacity="0.42"/>'
        f'</pattern>'
        f'<clipPath id="{prefix}-clip"><rect width="{W}" height="{H}" rx="{rx}"/></clipPath>'
        f'</defs>'
    )
    bg = (
        f'<g clip-path="url(#{prefix}-clip)">'
        f'<rect width="{W}" height="{H}" fill="url(#{prefix}-bg)"/>'
        f'<rect width="{W}" height="{H}" fill="url(#{prefix}-pat)"/>'
        f'{"".join(parts)}'
        f'</g>'
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
        f'viewBox="0 0 {W} {H}" role="img"><title>{escape(title)}</title>'
        f'{defs}{bg}</svg>\n'
    )


def lines(font: Outliner, fill: str, x: float, rows: list[tuple[str, float, float]], max_w: float) -> list[str]:
    out = []
    for text, y, size in rows:
        assert x + font.width(text, size) < max_w, f"{text!r} too wide ({x + font.width(text, size):.1f} >= {max_w})"
        out.append(f'<path fill="{fill}" d="{font.path(text, x, y, size)}"/>')
    return out


def banner(bold: Outliner, medium: Outliner) -> str:
    # Tagline at 60 units stays ~11.6px when the banner scales down to GitHub's 308px mobile column.
    W, H, x = 1600, 580, 84
    parts = lines(bold, WHITE, x, [("Worralop", 170, 142), ("Srichainont", 304, 142)], W - 64)
    parts += lines(medium, BLUSH, x, [
        ("Computer Engineering @ Chulalongkorn", 392, 60),
        ("Ex-Agoda Software Engineer Intern · ML/AI", 462, 60),
        ("Computer Programming & Math Instructor", 532, 60),
    ], W - 64)
    return patterned_maroon_svg(W, H, 24, "Worralop (Bloom) Srichainont", parts, "banner")


def teaching_cards(bold: Outliner, semibold: Outliner, medium: Outliner) -> tuple[str, str]:
    W, H, x = 600, 220, 32
    p1 = lines(bold, WHITE, x, [("2110101 Computer Programming", 66, 32)], W - 28)
    p1 += lines(semibold, BLUSH, x, [("69 stars · Python · Thai study hub", 112, 22)], W - 28)
    p1 += lines(medium, BLUSH, x, [
        ("Notes, problem lists, and exam solutions", 156, 18.5),
        ("for Chula engineering freshmen", 184, 18.5),
    ], W - 28)
    s1 = patterned_maroon_svg(W, H, 18, "2110101 Computer Programming study repository", p1, "c2110101")

    p2 = lines(bold, WHITE, x, [("Pixelmath & Chula TA", 66, 32)], W - 28)
    p2 += lines(semibold, BLUSH, x, [("4+ years · 1,000+ students · 62h+ online", 112, 22)], W - 28)
    p2 += lines(medium, BLUSH, x, [
        ("Math, Python, C++, and university", 156, 18.5),
        ("entrance exam preparation", 184, 18.5),
    ], W - 28)
    s2 = patterned_maroon_svg(W, H, 18, "Pixelmath Education and Chula Engineering TA", p2, "cteach")
    return s1, s2


def card(photo: str, out: str, role: str, org: str, focus_y: float) -> None:
    W, PH, SH = 600, 330, 100
    img = Image.open(ASSETS / photo).convert("RGB")
    scale = max(W / img.width, PH / img.height)
    img = img.resize((round(img.width * scale), round(img.height * scale)), Image.LANCZOS)
    top = min(max(round(img.height * focus_y - PH / 2), 0), img.height - PH)
    left = (img.width - W) // 2
    img = img.crop((left, top, left + W, top + PH))

    canvas = Image.new("RGB", (W, PH + SH), MAROON)
    canvas.paste(img, (0, 0))
    draw = ImageDraw.Draw(canvas)
    draw.rectangle([0, 0, W - 1, PH + SH - 1], outline=MAROON, width=2)

    f_role = ImageFont.truetype(FONT, 26)
    f_role.set_variation_by_axes([700])
    f_org = ImageFont.truetype(FONT, 20)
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
    assert draw.textlength(org, font=f_org) < W - 56, f"{org!r} too wide"
    canvas.save(ASSETS / out, "JPEG", quality=82, optimize=True, progressive=True)


def pill_svg(
    label: str,
    font: Outliner,
    *,
    height: int,
    rx: int,
    font_size: float,
    pad_x: int,
    fill: str,
    stroke: str | None,
    text_fill: str,
    title: str | None = None,
    down_arrow: bool = False,
) -> str:
    tw = font.width(label, font_size)
    arrow_w = 14 if down_arrow else 0
    W = round(tw + pad_x * 2 + arrow_w)
    # Approximate optical baseline from font ascender for Manrope / Leelawadee
    baseline = round(height * 0.66)
    d = font.path(label, pad_x, baseline, font_size)
    border = (
        f'<rect x="0.75" y="0.75" width="{W - 1.5}" height="{height - 1.5}" '
        f'rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>'
        if stroke
        else f'<rect width="{W}" height="{height}" rx="{rx}" fill="{fill}"/>'
    )
    arrow = ""
    if down_arrow:
        ax = round(pad_x + tw + 6)
        ay = round(height / 2 - 4)
        arrow = (
            f'<path d="M{ax + 4} {ay}v7m-3-3l3 3 3-3" fill="none" '
            f'stroke="{text_fill}" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"/>'
        )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{height}" '
        f'viewBox="0 0 {W} {height}" role="img">'
        f'<title>{escape(title or label)}</title>'
        f'{border}<path fill="{text_fill}" d="{d}"/>{arrow}</svg>\n'
    )


def build_ctas(bold: Outliner, semibold: Outliner, thai: Outliner | None) -> None:
    (ASSETS / "cta-resume.svg").write_text(
        pill_svg(
            "Resume (PDF)", bold,
            height=38, rx=10, font_size=15, pad_x=18,
            fill=MAROON, stroke=None, text_fill=WHITE,
        ),
        encoding="utf-8",
    )
    for slug, label in [("linkedin", "LinkedIn"), ("email", "Email")]:
        (ASSETS / f"cta-{slug}-light.svg").write_text(
            pill_svg(
                label, semibold,
                height=38, rx=10, font_size=15, pad_x=16,
                fill=BLUSH_SURFACE, stroke=MAROON, text_fill=MAROON,
            ),
            encoding="utf-8",
        )
        (ASSETS / f"cta-{slug}-dark.svg").write_text(
            pill_svg(
                label, semibold,
                height=38, rx=10, font_size=15, pad_x=16,
                fill=DARK_SURFACE, stroke=ROSE_DARK, text_fill=ROSE_DARK,
            ),
            encoding="utf-8",
        )

    thai_font = thai or semibold
    thai_label = "ภาษาไทย" if thai else "Thai Version"
    thai_fs = 15.5 if thai else 15
    (ASSETS / "cta-thai-light.svg").write_text(
        pill_svg(
            thai_label, thai_font,
            height=38, rx=10, font_size=thai_fs, pad_x=16,
            fill=BLUSH_SURFACE, stroke=MAROON, text_fill=MAROON,
            title="Jump to Thai version", down_arrow=True,
        ),
        encoding="utf-8",
    )
    (ASSETS / "cta-thai-dark.svg").write_text(
        pill_svg(
            thai_label, thai_font,
            height=38, rx=10, font_size=thai_fs, pad_x=16,
            fill=DARK_SURFACE, stroke=ROSE_DARK, text_fill=ROSE_DARK,
            title="Jump to Thai version", down_arrow=True,
        ),
        encoding="utf-8",
    )


def build_badges(semibold: Outliner, bold: Outliner) -> None:
    BADGES.mkdir(parents=True, exist_ok=True)
    skills = [
        ("python", "Python"),
        ("cpp", "C++"),
        ("java", "Java"),
        ("kotlin", "Kotlin"),
        ("typescript", "TypeScript"),
        ("sql", "SQL"),
        ("pytorch", "PyTorch"),
        ("scikit-learn", "scikit-learn"),
        ("pandas", "Pandas"),
        ("numpy", "NumPy"),
        ("catboost", "CatBoost"),
        ("react", "React"),
        ("nextjs", "Next.js"),
        ("nodejs", "Node.js"),
        ("graphql", "GraphQL"),
        ("postgresql", "PostgreSQL"),
        ("dotnet", ".NET"),
        ("git", "Git"),
        ("docker", "Docker"),
        ("kubernetes", "Kubernetes"),
        ("starrocks", "StarRocks"),
        ("playwright", "Playwright"),
    ]
    for slug, label in skills:
        (BADGES / f"skill-{slug}-light.svg").write_text(
            pill_svg(
                label, semibold,
                height=30, rx=8, font_size=13.5, pad_x=12,
                fill=BLUSH_SURFACE, stroke=BLUSH_BORDER, text_fill=MAROON,
            ),
            encoding="utf-8",
        )
        (BADGES / f"skill-{slug}-dark.svg").write_text(
            pill_svg(
                label, semibold,
                height=30, rx=8, font_size=13.5, pad_x=12,
                fill=DARK_SURFACE, stroke=DARK_BORDER, text_fill=ROSE_DARK,
            ),
            encoding="utf-8",
        )

    for slug, label in [
        ("lang-thai-native", "Thai · Native"),
        ("lang-english-ielts", "English · IELTS 7.5"),
    ]:
        (BADGES / f"{slug}.svg").write_text(
            pill_svg(
                label, bold,
                height=30, rx=8, font_size=13.5, pad_x=13,
                fill=MAROON, stroke=None, text_fill=WHITE,
            ),
            encoding="utf-8",
        )

    for slug, label in [
        ("lang-japanese-n5", "Japanese · JLPT N5"),
        ("lang-german-a1", "German · Goethe A1"),
    ]:
        (BADGES / f"{slug}-light.svg").write_text(
            pill_svg(
                label, semibold,
                height=30, rx=8, font_size=13.5, pad_x=12,
                fill=BLUSH_SURFACE, stroke=BLUSH_BORDER, text_fill=MAROON,
            ),
            encoding="utf-8",
        )
        (BADGES / f"{slug}-dark.svg").write_text(
            pill_svg(
                label, semibold,
                height=30, rx=8, font_size=13.5, pad_x=12,
                fill=DARK_SURFACE, stroke=DARK_BORDER, text_fill=ROSE_DARK,
            ),
            encoding="utf-8",
        )


def icon_gmail() -> str:
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256" viewBox="0 0 256 256" role="img">\n'
        '  <title>Email (Gmail)</title>\n'
        f'  <rect width="256" height="256" rx="60" fill="{GMAIL_RED}"/>\n'
        '  <path fill="#FFFFFF" transform="translate(46,66) scale(1.86)" '
        'd="M6 66h14V32L0 17v43c0 3.32 2.68 6 6 6zm62 0h14c3.32 0 6-2.68 6-6V17L68 32v34z'
        'M68 6v26l20-15V9c0-7.42-8.47-11.65-14.4-7.2L68 6z'
        'M20 32V6l24 18 24-18v26L44 50 20 32z'
        'M0 9v8l20 15V6l-5.6-4.2C8.47-2.65 0 1.58 0 9z"/>\n'
        '</svg>\n'
    )


if __name__ == "__main__":
    bold = Outliner(800)
    semibold = Outliner(600)
    medium = Outliner(500)
    thai = Outliner(font_path=THAI_FONT) if THAI_FONT.exists() else None

    (ASSETS / "banner.svg").write_text(banner(bold, medium), encoding="utf-8")
    c2110, cteacht = teaching_cards(bold, semibold, medium)
    (ASSETS / "card-2110101.svg").write_text(c2110, encoding="utf-8")
    (ASSETS / "card-teaching.svg").write_text(cteacht, encoding="utf-8")
    card("agoda-intern.jpg", "card-agoda.jpg", "Backend Software Engineer Intern", "Agoda · Tax Core · May to Sep 2026", 0.42)
    card("school-teaching.jpg", "card-singsamut.jpg", "Guest Math Instructor", "Singsamut School · Dec 2026", 0.45)
    build_ctas(bold, semibold, thai)
    build_badges(semibold, bold)
    (ASSETS / "icon-gmail.svg").write_text(icon_gmail(), encoding="utf-8")

    for f in ("banner.svg", "card-2110101.svg", "card-teaching.svg", "card-agoda.jpg", "card-singsamut.jpg", "icon-gmail.svg"):
        print(f, (ASSETS / f).stat().st_size // 1024, "KB")
    print("CTAs:", len(list(ASSETS.glob("cta-*.svg"))), "Badges:", len(list(BADGES.glob("*.svg"))))
