#!/usr/bin/env python3
"""
Build 1200x630 Open Graph images from post front matter.

    python3 scripts/make_ogp.py              # every post + default card + icon
    python3 scripts/make_ogp.py --only slug  # a single post

Output: public/og/{slug}.png, public/ogp-default.png, public/apple-touch-icon.png
Fonts: assets/fonts/InstrumentSerif-Regular.ttf, InstrumentSans-*.ttf,
GeistMono-Regular.ttf (run scripts/fetch_fonts.sh on a fresh clone).
"""
from __future__ import annotations

import sys
from pathlib import Path

import yaml
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "src" / "content" / "blog"
PUBLIC = ROOT / "public"
FONT_DIR = ROOT / "assets" / "fonts"

W, H = 1200, 630
PAD = 76

PAPER = (246, 243, 236)
INK = (21, 20, 15)
MUTED = (111, 106, 93)
RULE = (219, 213, 201)
ACCENT = (27, 90, 69)
WARM = (163, 85, 29)

SECTION_LABELS = {
    "agents": "AGENT PRACTICE",
    "security": "SUPPLY CHAIN",
    "harness": "HARNESS",
    "tooling": "TOOLING",
    "notes": "ANALYSIS",
}


def serif(size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONT_DIR / "InstrumentSerif-Regular.ttf"), size)


def sans(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    name = "InstrumentSans-Bold.ttf" if bold else "InstrumentSans-Regular.ttf"
    return ImageFont.truetype(str(FONT_DIR / name), size)


def mono(size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONT_DIR / "GeistMono-Regular.ttf"), size)


def tracked(draw: ImageDraw.ImageDraw, xy: tuple[int, int], text: str, f, fill, spacing: float) -> int:
    """Draw uppercase text with letter spacing; returns the end x."""
    x, y = xy
    for ch in text:
        draw.text((x, y), ch, font=f, fill=fill)
        x += f.getlength(ch) + spacing
    return int(x)


def wrap(text: str, f: ImageFont.FreeTypeFont, max_width: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        trial = f"{current} {word}".strip()
        if f.getlength(trial) <= max_width or not current:
            current = trial
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def fit_title(title: str, max_width: int, max_lines: int = 3) -> tuple[list[str], ImageFont.FreeTypeFont]:
    for size in range(92, 45, -2):
        f = serif(size)
        lines = wrap(title, f, max_width)
        if len(lines) <= max_lines and all(f.getlength(line) <= max_width for line in lines):
            return lines, f
    f = serif(46)
    return wrap(title, f, max_width)[:max_lines], f


def base_canvas() -> tuple[Image.Image, ImageDraw.ImageDraw]:
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 16, H], fill=ACCENT)

    tracked(d, (PAD, PAD), "APPLIED AGENTS", mono(19), INK, 3.4)
    d.line([PAD, PAD + 42, W - PAD, PAD + 42], fill=RULE, width=1)
    return img, d


def footer(d: ImageDraw.ImageDraw, section: str, date_label: str) -> None:
    y = H - PAD
    d.line([PAD, y - 34, W - PAD, y - 34], fill=RULE, width=1)
    label = SECTION_LABELS.get(section, section.upper())
    if label:
        tracked(d, (PAD, y - 20), label, mono(16), ACCENT, 2.6)
    d.text((W - PAD, y - 22), date_label, font=mono(16), fill=MUTED, anchor="ra")


def make_ogp(title: str, section: str, date_label: str, out: Path) -> None:
    img, d = base_canvas()
    max_width = W - PAD * 2 - 10
    lines, f = fit_title(title, max_width)
    line_h = int(f.size * 1.06)
    total = line_h * len(lines)
    y = (H - total) // 2 - 6
    for line in lines:
        d.text((PAD, y), line, font=f, fill=INK)
        y += line_h
    footer(d, section, date_label)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, optimize=True)
    print(f"  -> {out.relative_to(ROOT)}")


def make_default() -> None:
    img, d = base_canvas()
    lines = ["Agents are only as good", "as the harness around them."]
    f = serif(78)
    y = 214
    for line in lines:
        d.text((PAD, y), line, font=f, fill=INK)
        y += int(f.size * 1.08)
    d.text((PAD, y + 18), "Instruction files, tool supply chains, and the review step in between.",
           font=sans(28), fill=MUTED)
    footer(d, "", "applied-agents.vercel.app")
    img.save(PUBLIC / "ogp-default.png", optimize=True)
    print("  -> public/ogp-default.png")


def make_icon() -> None:
    size = 180
    img = Image.new("RGB", (size, size), INK)
    d = ImageDraw.Draw(img)
    d.text((size // 2, size // 2 - 4), "AA", font=serif(72), fill=PAPER, anchor="mm")
    img.save(PUBLIC / "apple-touch-icon.png", optimize=True)
    print("  -> public/apple-touch-icon.png")


def parse_frontmatter(path: Path) -> dict:
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    return yaml.safe_load(text[3:end]) or {}


def main() -> int:
    only = None
    if "--only" in sys.argv:
        only = sys.argv[sys.argv.index("--only") + 1]

    if not FONT_DIR.exists():
        print(f"Fonts missing: {FONT_DIR}", file=sys.stderr)
        return 1

    make_default()
    make_icon()

    for path in sorted(CONTENT.glob("*.md")):
        if only and path.stem != only:
            continue
        data = parse_frontmatter(path)
        if data.get("draft") is True:
            continue
        pub = data.get("pubDate")
        date_label = str(pub)[:10].replace("-", ".") if pub else ""
        make_ogp(
            str(data.get("title", path.stem)),
            str(data.get("category", "")),
            date_label,
            PUBLIC / "og" / f"{path.stem}.png",
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
