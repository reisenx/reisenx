# /// script
# requires-python = ">=3.13"
# dependencies = ["fonttools", "uharfbuzz", "pillow"]
# ///
"""Build README images: banner, vector work cards, teaching cards, CTAs, skill/language chips, and Gmail icons.

Run from the repo root: uv run scripts/build_assets.py
Needs build/fonts/Manrope.ttf (Google Fonts, OFL).
"""

import base64
from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
FONT = ROOT / "build/fonts/Manrope.ttf"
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
LIGHT_TILE_BORDER = "#8C959F"
DARK_TILE_BORDER = "#30363D"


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


def patterned_maroon_svg(
    W: int, H: int, rx: int, title: str, parts: list[str], prefix: str
) -> str:
    defs = (
        f"<defs>"
        f'<linearGradient id="{prefix}-bg" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0%" stop-color="{MAROON}"/>'
        f'<stop offset="100%" stop-color="{MAROON_DARK}"/>'
        f"</linearGradient>"
        f'<pattern id="{prefix}-pat" width="36" height="36" patternUnits="userSpaceOnUse" patternTransform="rotate(-35)">'
        f'<line x1="0" y1="0" x2="0" y2="36" stroke="{STRIPE}" stroke-width="2" stroke-opacity="0.42"/>'
        f"</pattern>"
        f'<clipPath id="{prefix}-clip"><rect width="{W}" height="{H}" rx="{rx}"/></clipPath>'
        f"</defs>"
    )
    bg = (
        f'<g clip-path="url(#{prefix}-clip)">'
        f'<rect width="{W}" height="{H}" fill="url(#{prefix}-bg)"/>'
        f'<rect width="{W}" height="{H}" fill="url(#{prefix}-pat)"/>'
        f'{"".join(parts)}'
        f"</g>"
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
        f'viewBox="0 0 {W} {H}" role="img"><title>{escape(title)}</title>'
        f"{defs}{bg}</svg>\n"
    )


def lines(
    font: Outliner,
    fill: str,
    x: float,
    rows: list[tuple[str, float, float]],
    max_w: float,
) -> list[str]:
    out = []
    for text, y, size in rows:
        assert (
            x + font.width(text, size) < max_w
        ), f"{text!r} too wide ({x + font.width(text, size):.1f} >= {max_w})"
        out.append(f'<path fill="{fill}" d="{font.path(text, x, y, size)}"/>')
    return out


def banner(bold: Outliner, medium: Outliner) -> str:
    W, H, x = 1600, 680, 96
    parts = lines(
        bold, WHITE, x, [("Worralop", 191, 146), ("Srichainont", 336, 146)], W - 72
    )
    parts += lines(
        medium,
        BLUSH,
        x,
        [
            ("Computer Engineering @ Chulalongkorn", 438, 58),
            ("Ex-Agoda Software Engineer Intern · ML/AI", 510, 58),
            ("Computer Programming & Math Instructor", 582, 58),
        ],
        W - 72,
    )
    return patterned_maroon_svg(
        W, H, 24, "Worralop (Bloom) Srichainont", parts, "banner"
    )


def work_card_svg(
    semibold_or_bold: Outliner,
    medium: Outliner,
    photo: str,
    title: str,
    role: str,
    org: str,
    focus_y: float,
    prefix: str,
    linked: bool = False,
) -> str:
    W, PH, SH = 600, 330, 100
    H = PH + SH
    img = Image.open(ASSETS / photo).convert("RGB")
    tw, th = W * 2, PH * 2
    scale = max(tw / img.width, th / img.height)
    img = img.resize(
        (round(img.width * scale), round(img.height * scale)), Image.LANCZOS
    )
    top = min(max(round(img.height * focus_y - th / 2), 0), img.height - th)
    left = (img.width - tw) // 2
    img = img.crop((left, top, left + tw, top + th))

    buf = BytesIO()
    img.save(buf, "JPEG", quality=84, optimize=True)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")

    text_parts = lines(
        semibold_or_bold, WHITE, 28, [(role, PH + 43, 25)], W - (56 if linked else 28)
    )
    text_parts += lines(medium, BLUSH, 28, [(org, PH + 75, 19.5)], W - 28)
    if linked:
        text_parts.append(
            f'<g stroke="{BLUSH}" stroke-width="2.4" stroke-linecap="round" '
            f'stroke-linejoin="round" fill="none" opacity="0.88">'
            f'<path d="M557 357h13v13"/><path d="M556 371L570 357"/></g>'
        )

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
        f'viewBox="0 0 {W} {H}" role="img"><title>{escape(title)}</title>'
        f'<defs><clipPath id="{prefix}-clip"><rect width="{W}" height="{H}" rx="18"/></clipPath></defs>'
        f'<g clip-path="url(#{prefix}-clip)">'
        f'<image href="data:image/jpeg;base64,{b64}" x="0" y="0" width="{W}" height="{PH}" preserveAspectRatio="xMidYMid slice"/>'
        f'<rect x="0" y="{PH}" width="{W}" height="{SH}" fill="{MAROON}"/>'
        f'{"".join(text_parts)}'
        f"</g>"
        f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="17" fill="none" stroke="{MAROON}" stroke-width="2"/>'
        f"</svg>\n"
    )


def teaching_cards(
    bold: Outliner, semibold: Outliner, medium: Outliner
) -> tuple[str, str]:
    W, H, x = 600, 220, 32
    link_cue = (
        f'<g stroke="{BLUSH}" stroke-width="2.5" stroke-linecap="round" '
        f'stroke-linejoin="round" fill="none" opacity="0.85">'
        f'<path d="M554 43h14v14"/><path d="M554 57L568 43"/></g>'
    )
    p1 = lines(bold, WHITE, x, [("2110101 Computer Programming", 66, 31)], W - 64)
    p1 += lines(
        semibold,
        BLUSH,
        x,
        [("150,000+ views · Python · Chula's top study hub", 112, 20.5)],
        W - 28,
    )
    p1 += lines(
        medium,
        BLUSH,
        x,
        [
            ("Notes, problem lists, and exam solutions", 156, 18.5),
            ("for Chula engineering freshmen", 184, 18.5),
        ],
        W - 28,
    )
    p1.append(link_cue)
    s1 = patterned_maroon_svg(
        W, H, 18, "2110101 Computer Programming study repository", p1, "c2110101"
    )

    p2 = lines(bold, WHITE, x, [("Pixelmath & Chula TA", 66, 31)], W - 64)
    p2 += lines(
        semibold,
        BLUSH,
        x,
        [("4+ years experience · 1,000+ students", 112, 21.5)],
        W - 28,
    )
    p2 += lines(
        medium,
        BLUSH,
        x,
        [
            ("Math, Python, C++, and university", 156, 18.5),
            ("entrance exam preparation", 184, 18.5),
        ],
        W - 28,
    )
    p2.append(link_cue)
    s2 = patterned_maroon_svg(
        W, H, 18, "Pixelmath Education and Chula Engineering TA", p2, "cteach"
    )
    return s1, s2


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
) -> str:
    tw = font.width(label, font_size)
    W = round(tw + pad_x * 2)
    baseline = round(height * 0.66)
    d = font.path(label, pad_x, baseline, font_size)
    border = (
        f'<rect x="0.75" y="0.75" width="{W - 1.5}" height="{height - 1.5}" '
        f'rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="1.5"/>'
        if stroke
        else f'<rect width="{W}" height="{height}" rx="{rx}" fill="{fill}"/>'
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{height}" '
        f'viewBox="0 0 {W} {height}" role="img">'
        f"<title>{escape(title or label)}</title>"
        f'{border}<path fill="{text_fill}" d="{d}"/></svg>\n'
    )


def build_ctas(bold: Outliner, semibold: Outliner) -> None:
    (ASSETS / "cta-resume.svg").write_text(
        pill_svg(
            "Resume (PDF)",
            bold,
            height=36,
            rx=18,
            font_size=14,
            pad_x=14,
            fill=MAROON,
            stroke=None,
            text_fill=WHITE,
        ),
        encoding="utf-8",
    )
    for slug, label in [("linkedin", "LinkedIn"), ("email", "Email")]:
        (ASSETS / f"cta-{slug}-light.svg").write_text(
            pill_svg(
                label,
                semibold,
                height=36,
                rx=18,
                font_size=14,
                pad_x=13,
                fill=BLUSH_SURFACE,
                stroke=MAROON,
                text_fill=MAROON,
            ),
            encoding="utf-8",
        )
        (ASSETS / f"cta-{slug}-dark.svg").write_text(
            pill_svg(
                label,
                semibold,
                height=36,
                rx=18,
                font_size=14,
                pad_x=13,
                fill=DARK_SURFACE,
                stroke=ROSE_DARK,
                text_fill=ROSE_DARK,
            ),
            encoding="utf-8",
        )


def build_badges(semibold: Outliner, bold: Outliner) -> None:
    BADGES.mkdir(parents=True, exist_ok=True)
    emphasized_skills = [
        ("python", "Python"),
        ("cpp", "C++"),
        ("numpy", "NumPy"),
        ("pandas", "Pandas"),
        ("scikit-learn", "scikit-learn"),
        ("git", "Git"),
    ]
    for slug, label in emphasized_skills:
        (BADGES / f"skill-{slug}.svg").write_text(
            pill_svg(
                label,
                bold,
                height=30,
                rx=8,
                font_size=13.5,
                pad_x=13,
                fill=MAROON,
                stroke=None,
                text_fill=WHITE,
            ),
            encoding="utf-8",
        )

    secondary_skills = [
        ("java", "Java"),
        ("kotlin", "Kotlin"),
        ("typescript", "TypeScript"),
        ("sql", "SQL"),
        ("pytorch", "PyTorch"),
        ("catboost", "CatBoost"),
        ("react", "React"),
        ("nextjs", "Next.js"),
        ("nodejs", "Node.js"),
        ("graphql", "GraphQL"),
        ("postgresql", "PostgreSQL"),
        ("dotnet", ".NET"),
        ("docker", "Docker"),
        ("kubernetes", "Kubernetes"),
        ("starrocks", "StarRocks"),
        ("playwright", "Playwright"),
    ]
    for slug, label in secondary_skills:
        (BADGES / f"skill-{slug}-light.svg").write_text(
            pill_svg(
                label,
                semibold,
                height=30,
                rx=8,
                font_size=13.5,
                pad_x=12,
                fill=BLUSH_SURFACE,
                stroke=BLUSH_BORDER,
                text_fill=MAROON,
            ),
            encoding="utf-8",
        )
        (BADGES / f"skill-{slug}-dark.svg").write_text(
            pill_svg(
                label,
                semibold,
                height=30,
                rx=8,
                font_size=13.5,
                pad_x=12,
                fill=DARK_SURFACE,
                stroke=DARK_BORDER,
                text_fill=ROSE_DARK,
            ),
            encoding="utf-8",
        )

    for slug, label in [
        ("lang-thai-native", "Thai · Native"),
        ("lang-english-ielts", "English · IELTS 7.5"),
    ]:
        (BADGES / f"{slug}.svg").write_text(
            pill_svg(
                label,
                bold,
                height=30,
                rx=8,
                font_size=13.5,
                pad_x=13,
                fill=MAROON,
                stroke=None,
                text_fill=WHITE,
            ),
            encoding="utf-8",
        )

    for slug, label in [
        ("lang-japanese-n5", "Japanese · JLPT N5"),
        ("lang-german-a1", "German · Goethe A1"),
    ]:
        (BADGES / f"{slug}-light.svg").write_text(
            pill_svg(
                label,
                semibold,
                height=30,
                rx=8,
                font_size=13.5,
                pad_x=12,
                fill=BLUSH_SURFACE,
                stroke=BLUSH_BORDER,
                text_fill=MAROON,
            ),
            encoding="utf-8",
        )
        (BADGES / f"{slug}-dark.svg").write_text(
            pill_svg(
                label,
                semibold,
                height=30,
                rx=8,
                font_size=13.5,
                pad_x=12,
                fill=DARK_SURFACE,
                stroke=DARK_BORDER,
                text_fill=ROSE_DARK,
            ),
            encoding="utf-8",
        )


def icon_gmail_4color(fill: str, stroke: str) -> str:
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="256" height="256" viewBox="0 0 256 256" role="img">\n'
        "  <title>Email (Gmail)</title>\n"
        f'  <rect x="4" y="4" width="248" height="248" rx="58" fill="{fill}" stroke="{stroke}" stroke-width="8"/>\n'
        '  <g transform="translate(44,65) scale(1.91)">\n'
        '    <path fill="#4285F4" d="M6 66h14V32L0 17v43c0 3.32 2.68 6 6 6z"/>\n'
        '    <path fill="#34A853" d="M68 66h14c3.32 0 6-2.68 6-6V17L68 32v34z"/>\n'
        '    <path fill="#FBBC04" d="M68 6v26l20-15V9c0-7.42-8.47-11.65-14.4-7.2L68 6z"/>\n'
        '    <path fill="#EA4335" d="M20 32V6l24 18 24-18v26L44 50 20 32z"/>\n'
        '    <path fill="#C5221F" d="M0 9v8l20 15V6l-5.6-4.2C8.47-2.65 0 1.58 0 9z"/>\n'
        "  </g>\n"
        "</svg>\n"
    )


if __name__ == "__main__":
    bold = Outliner(800)
    card_bold = Outliner(700)
    semibold = Outliner(600)
    medium = Outliner(500)

    (ASSETS / "banner.svg").write_text(banner(bold, medium), encoding="utf-8")
    (ASSETS / "card-agoda.svg").write_text(
        work_card_svg(
            card_bold,
            medium,
            "agoda-intern.jpg",
            "Backend Software Engineer Intern at Agoda",
            "Backend Software Engineer Intern",
            "Agoda · Tax Core · May to Sep 2026",
            0.42,
            "agoda",
            linked=True,
        ),
        encoding="utf-8",
    )
    (ASSETS / "card-singsamut.svg").write_text(
        work_card_svg(
            card_bold,
            medium,
            "school-teaching.jpg",
            "Guest Math Instructor at Singsamut School",
            "Guest Math Instructor",
            "Singsamut School · Dec 2026",
            0.45,
            "singsamut",
            linked=False,
        ),
        encoding="utf-8",
    )
    c2110, cteacht = teaching_cards(bold, semibold, medium)
    (ASSETS / "card-2110101.svg").write_text(c2110, encoding="utf-8")
    (ASSETS / "card-teaching.svg").write_text(cteacht, encoding="utf-8")
    build_ctas(bold, semibold)
    build_badges(semibold, bold)
    (ASSETS / "icon-gmail-light.svg").write_text(
        icon_gmail_4color(WHITE, LIGHT_TILE_BORDER), encoding="utf-8"
    )
    (ASSETS / "icon-gmail-dark.svg").write_text(
        icon_gmail_4color(DARK_SURFACE, DARK_TILE_BORDER), encoding="utf-8"
    )

    for f in (
        "banner.svg",
        "card-agoda.svg",
        "card-singsamut.svg",
        "card-2110101.svg",
        "card-teaching.svg",
        "icon-gmail-light.svg",
        "icon-gmail-dark.svg",
    ):
        print(f, (ASSETS / f).stat().st_size // 1024, "KB")
    print(
        "CTAs:",
        len(list(ASSETS.glob("cta-*.svg"))),
        "Badges:",
        len(list(BADGES.glob("*.svg"))),
    )
