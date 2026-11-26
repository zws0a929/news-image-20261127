#!/usr/bin/env python3
"""Draw the front page for news-image-20261127.

Renders a 1024x1024 newspaper front page summarising the world news
of Friday, November 27, 2026, and saves it as entry.png next to this
script.  Uses Pillow (present in the build environment) with the
DejaVu / Liberation fonts shipped with the system.  No network access.

Run:  python3 draw_frontpage.py
"""

from __future__ import annotations

import hashlib
import os
import textwrap

from PIL import Image, ImageDraw, ImageFont

PAGE = 1024
MARGIN = 44
INK = (18, 18, 18)
PAPER = (250, 248, 240)
RULE = (18, 18, 18)
ACCENT = (158, 24, 24)
MUTED = (90, 86, 78)

SERIF_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf"
SANS_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def font(path: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(path, size)


def wrap(draw: ImageDraw.ImageDraw, text: str, fnt: ImageFont.FreeTypeFont,
         width: int) -> list[str]:
    """Greedy word wrap measured with the real font."""
    lines: list[str] = []
    for raw in text.split("\n"):
        line = ""
        for word in raw.split():
            trial = f"{line} {word}".strip()
            if draw.textlength(trial, font=fnt) <= width:
                line = trial
            else:
                if line:
                    lines.append(line)
                line = word
        if line:
            lines.append(line)
    return lines


def para(draw: ImageDraw.ImageDraw, x: int, y: int, text: str,
         fnt: ImageFont.FreeTypeFont, width: int, leading: int,
         color: tuple[int, int, int] = INK) -> int:
    """Draw wrapped text; return the y just below the last line."""
    for line in wrap(draw, text, fnt, width):
        draw.text((x, y), line, font=fnt, fill=color)
        y += leading
    return y


def headline_block(draw: ImageDraw.ImageDraw, x: int, y: int, width: int,
                   kicker: str, head: str, body: str,
                   head_size: int = 30, body_size: int = 20) -> int:
    """One story: red kicker, bold headline, two-to-three line body."""
    kicker_f = font(SANS_BOLD, 17)
    head_f = font(SERIF_BOLD, head_size)
    body_f = font(SANS, body_size)
    draw.text((x, y), kicker.upper(), font=kicker_f, fill=ACCENT)
    y += 24
    y = para(draw, x, y, head, head_f, width, head_size + 5)
    y += 3
    y = para(draw, x, y, body, body_f, width, body_size + 6)
    return y


def main() -> int:
    img = Image.new("RGB", (PAGE, PAGE), PAPER)
    draw = ImageDraw.Draw(img)
    content_w = PAGE - 2 * MARGIN

    # ---- masthead ----
    y = 24
    draw.text((MARGIN, y), "THE WORLD TODAY",
              font=font(SERIF_BOLD, 62), fill=INK)
    y += 76
    draw.text((MARGIN, y), "FRIDAY, NOVEMBER 27, 2026  •  THE DAY'S WORLD NEWS IN ONE PAGE",
              font=font(SANS_BOLD, 21), fill=ACCENT)
    y += 32
    draw.line([(MARGIN, y), (PAGE - MARGIN, y)], fill=RULE, width=4)
    y += 8
    draw.line([(MARGIN, y), (PAGE - MARGIN, y)], fill=RULE, width=1)
    y += 16

    # ---- lead story, full width ----
    y = headline_block(
        draw, MARGIN, y, content_w,
        "Britain  •  Migration",
        "UK net migration falls to 77,000, lowest since 1997",
        "Net migration plunged as tightened visa rules took hold — the "
        "lowest since 1997 outside the pandemic years.",
        head_size=31, body_size=20)
    y += 10
    draw.line([(MARGIN, y), (PAGE - MARGIN, y)], fill=RULE, width=1)
    y += 12

    # ---- six stories in two columns, three rows ----
    # Row heights are measured from the real wrapped text, so no story
    # can spill into the one below it.
    col_w = (content_w - 28) // 2
    row_top = y
    stories = [
        ("Europe  •  Ukraine",
         "EU split over $49bn loan to Kyiv",
         "EU leaders split over a $49bn loan for Ukraine; Trump "
         "urged Putin to end \"military aggression\" in Europe."),
        ("Europe  •  Central bank",
         "Ex-Spanish central bank chief to lead ECB",
         "The former Bank of Spain governor was named the next "
         "president of the European Central Bank."),
        ("Thailand  •  Blast",
         "Bangkok refinery explodes, residents flee",
         "A huge blast and fire at the Bangchak refinery sent smoke "
         "over Bangkok; several hurt, all units shut."),
        ("United States  •  Thanksgiving",
         "Storm floods US; Macy's parade delayed",
         "Rain, wind and floods swept the US on Thanksgiving; the "
         "Macy's parade was delayed for the first time in 100 years."),
        ("Space  •  Musk",
         "Musk: two SpaceX shares for every US child",
         "Musk pledged two SpaceX shares to every American child "
         "as SpaceX won approval for up to a million orbital "
         "data-centre satellites."),
        ("Africa  •  Health",
         "Congo Ebola cases pass 12,000",
         "Confirmed Ebola cases in the Democratic Republic of "
         "Congo topped 12,000 as the outbreak kept spreading."),
    ]

    def cell_height(kicker: str, head: str, body: str) -> int:
        """Height one story needs at the grid's font sizes."""
        h = 24
        h += len(wrap(draw, head, font(SERIF_BOLD, 24), col_w)) * 29
        h += 3
        h += len(wrap(draw, body, font(SANS, 17), col_w)) * 23
        return h

    for row in range(3):
        pair = stories[row * 2:(row + 1) * 2]
        row_h = max(cell_height(*s) for s in pair) + 10
        for col, (kicker, head, body) in enumerate(pair):
            x = MARGIN + col * (col_w + 28)
            if col == 1:
                draw.line([(x - 14, row_top), (x - 14, row_top + row_h - 14)],
                          fill=(190, 184, 172), width=1)
            headline_block(draw, x, row_top, col_w, kicker, head, body,
                           head_size=24, body_size=17)
        row_top += row_h
        if row < 2:
            draw.line([(MARGIN, row_top - 6), (PAGE - MARGIN, row_top - 6)],
                      fill=(190, 184, 172), width=1)
    y = row_top + 4

    # ---- also today strip ----
    draw.line([(MARGIN, y), (PAGE - MARGIN, y)], fill=RULE, width=2)
    y += 12
    draw.text((MARGIN, y), "ALSO TODAY", font=font(SANS_BOLD, 19), fill=ACCENT)
    y += 26
    briefs = (
        "Bangladesh lifts the garment minimum wage 36% after weeks "
        "of protests.  •  Kim Jong Un vows more nuclear weapons, "
        "spurning Trump.  •  A Gaza journalist killed in an Israeli "
        "strike wins the Rory Peck Award; a Hamas security official "
        "and his family die in another strike.  •  Hong Kong marks "
        "the deadly fire's anniversary with flowers and prayers.  •  "
        "The US plans new tariffs on 14 partners; Nvidia halts server "
        "shipments to four Southeast Asian states.  •  King tides batter "
        "California's coast.  •  Chess: Gukesh "
        "and Sindarov draw Game 2 in 20 moves."
    )
    y = para(draw, MARGIN, y, briefs, font(SANS, 18), content_w, 24)
    y += 10

    # ---- footer ----
    draw.line([(MARGIN, y), (PAGE - MARGIN, y)], fill=RULE, width=1)
    y += 10
    draw.text((MARGIN, y),
              "All events of Friday, November 27, 2026  •  Compiled from the day's reports",
              font=font(SANS, 16), fill=MUTED)
    y += 22
    print(f"layout bottom y={y} (page {PAGE})")
    assert y <= PAGE, "layout overflows the page"

    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "entry.png")
    img.save(out, format="PNG", optimize=True)
    data = open(out, "rb").read()
    print(f"wrote {out}: {len(data)} bytes, "
          f"sha256 {hashlib.sha256(data).hexdigest()}")
    assert len(data) <= 1024 * 1024, "entry.png over the 1 MiB cap"
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
