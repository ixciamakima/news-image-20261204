#!/usr/bin/env python3
"""news-image-20261204 — Sum up 4 December's world news in one image.

A deterministic program (stdlib + Pillow only; no random, no clock, no
network) that draws a one-page 1024x1024 broadsheet for Friday
4 December 2026: 24 dated, sourced stories across 8 regions.

Legibility rule learned from the 20261203 edition: no story text below
20px anywhere, so the page still reads at 300px. The only smaller type
is the 16px source-credit footer, as specified in the build brief.

Usage:  python3 main.py
Writes: $MAKEFUN_OUTPUT_DIR/entry.png  (default /output/entry.png)
"""

import os

from PIL import Image, ImageDraw, ImageFont

# ---------------------------------------------------------------- canvas
W, H = 1024, 1024
MARGIN = 32
CW = W - 2 * MARGIN  # 960

BG = "#F7F3EA"     # paper
INK = "#141414"    # ink
RED = "#B91C1C"    # accent red
BLUE = "#1D4ED8"   # accent blue
FAINT = "#4A463C"  # footer grey-brown

REGULAR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def font(path, size):
    return ImageFont.truetype(path, size)


# ---------------------------------------------------------------- data
# Lead story (featured #1). Headline wraps to 2 lines at 40px in 640px;
# deck wraps to 2 lines at 24px across the full width.
LEAD = {
    "kicker": "LEAD · THE STRAIT OF HORMUZ",
    "headline": "Iran vows to break the US oil blockade",
    "deck": ("Tehran threatens the Strait of Hormuz as the US-Israeli war "
             "chokes its oil exports; Brent steadies near $93 a barrel."),
    "region": "Middle East",
    "chip": "BRENT $93.00",
}

# Featured stories #2-#7: 2 columns x 3 rows. Headlines wrap to max
# 2 lines at 28px bold in 472px; decks wrap to max 2 lines at 21px.
# Decks are kept short on purpose so two lines are enough.
FEATURED = [
    {
        "kicker": "USA · WASHINGTON",
        "headline": "Trump signs landmark permitting bill",
        "deck": ("The Affordability and Jobs Act: cheaper bills, and data "
                 "centers pay grid costs."),
        "region": "North America",
    },
    {
        "kicker": "UKRAINE · KYIV",
        "headline": "Russian strike hits Kyiv shopping mall",
        "deck": ("Four killed in Kyiv; Moscow claims 900+ drones downed; "
                 "Estonia shuts border."),
        "region": "Europe",
    },
    {
        "kicker": "CLIMATE · GENEVA",
        "headline": "Record El Niño to last until March",
        "deck": ("Strongest El Niño peaks Dec–Jan; November first "
                 "month 2°C above pre-industrial."),
        "region": "World",
    },
    {
        "kicker": "ASIA · BEIJING",
        "headline": "Kim ends state visit to China",
        "deck": ("Kim wraps talks with Xi; Trump and Xi set to meet at the "
                 "G20 on 14–15 December."),
        "region": "Asia",
    },
    {
        "kicker": "JUSTICE · THE HAGUE",
        "headline": "Ressa testifies at Duterte trial",
        "deck": ("Nobel laureate Ressa takes the stand on days 3–4 of "
                 "Duterte's trial."),
        "region": "Europe",
    },
    {
        "kicker": "ECONOMY · USA",
        "headline": "US jobless claims hit a 57-year low",
        "deck": ("Claims hit a near-57-year low; November report lands "
                 "today; Fed weighs a hike."),
        "region": "North America",
    },
]

# Featured story #8: the 2x3 grid holds six cells, so the seventh
# featured story runs as a full-width strip under the grid — same
# kicker / headline / deck treatment, nothing below 20px.
SPORT = {
    "kicker": "SPORT · ENGLAND",
    "headline": "Newcastle deepen Man Utd's woes",
    "deck": ("Barnes' brace seals a 2–1 win; Barça edge Atlético 2–1; "
             "Gukesh–Sindarov draw game 7."),
    "region": "Europe",
}

# Also today: 16 items, 2 columns x 8 rows, one 20px line each.
# Items are worded to fit a 472px column at 20px (measured with PIL);
# every fact, name and number from the source list is kept.
ALSO = [
    ("Shutdown watch: Senate nears funding deal.", "North America"),
    ("Senate grills Nvidia chief on China chips.", "North America"),
    ("Six MPs defect as Israel coalition talks shift.", "Middle East"),
    ("UAE quits Sudan Quad over strategy split.", "Africa"),
    ("UN seeks $2.8bn for Horn of Africa hunger.", "Africa"),
    ("India passes women's reservation bills.", "Asia"),
    ("Magnitude 5.5 quake strikes Turkey's Çorum.", "Asia"),
    ("Feijóo's PP wins 132 seats in Spain.", "Europe"),
    ("Germany holds sanctions despite diesel deal", "Europe"),
    ("France tests M51.3 missile from Le Vigilant.", "Europe"),
    ("Riemann proof claim stirs $1m prize debate.", "World"),
    ("South Korea unveils EV plan: 2m cars a year.", "Asia"),
    ("Gold near $3,735 as Bitcoin sell-off bites.", "World"),
    ("Australia braces for 40°C heat in all states.", "Oceania"),
    ("Gaza floods hit 20,000 tents; MSF halts clinic", "Middle East"),
    ("Mercosur meets as EU pact nears signing.", "South America"),
]

SOURCES = ("Sources: Reuters · White House · WMO · Copernicus · Agence "
           "Europe · AP · IANS · The Munich Eye · Jagran Josh · "
           "TradingView — All stories dated 4 December 2026")

WARNINGS = []


# ---------------------------------------------------------------- helpers
def wrap(text, fnt, max_w, max_lines=None):
    """Greedy word wrap measured with PIL; optional max lines with an
    ellipsis on the last line. Returns (lines, was_truncated)."""
    words = text.split()
    lines = []
    cur = ""
    for word in words:
        trial = word if not cur else cur + " " + word
        if fnt.getlength(trial) <= max_w:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    truncated = False
    if max_lines is not None and len(lines) > max_lines:
        lines = lines[:max_lines]
        while lines and fnt.getlength(lines[-1] + " …") > max_w:
            if " " in lines[-1]:
                lines[-1] = lines[-1].rsplit(" ", 1)[0]
            else:
                lines[-1] = lines[-1][:-1]
        lines[-1] = lines[-1] + " …"
        truncated = True
    return lines, truncated


def draw_lines(d, lines, x, y, fnt, fill, lh):
    for line in lines:
        d.text((x, y), line, font=fnt, fill=fill)
        y += lh
    return y


def rule(d, x0, x1, y, fill=INK, width=2):
    d.line([(x0, y), (x1, y)], fill=fill, width=width)


# ---------------------------------------------------------------- drawing
def draw_header(d):
    mast = font(BOLD, 44)
    sub = font(REGULAR, 22)
    title = "THE WORLD TODAY"
    tw = mast.getlength(title)
    d.text(((W - tw) / 2, 6), title, font=mast, fill=INK)
    line1 = "FRIDAY, 4 DECEMBER 2026"
    line2 = " · 24 STORIES · 8 REGIONS"
    w1 = sub.getlength(line1)
    w2 = sub.getlength(line2)
    total = w1 + w2
    x = (W - total) / 2
    d.text((x, 54), line1, font=sub, fill=INK)
    d.text((x + w1, 54), line2, font=sub, fill=BLUE)
    rule(d, MARGIN, W - MARGIN, 82, width=3)


def draw_lead(d):
    y0 = 90
    kick = font(BOLD, 22)
    d.text((MARGIN, y0), LEAD["kicker"], font=kick, fill=RED)
    # Chip, top right of the lead panel.
    chip_f = font(BOLD, 20)
    chip_text = LEAD["chip"]
    cw = chip_f.getlength(chip_text) + 28
    ch = 40
    cx = W - MARGIN - cw
    cy = y0 - 2
    d.rounded_rectangle([cx, cy, cx + cw, cy + ch], radius=8, fill=RED)
    d.text((cx + 14, cy + 9), chip_text, font=chip_f, fill="#FFFFFF")
    # Headline: 40px bold, 2 lines, 640px wide (clear of the chip row
    # below the kicker).
    head_f = font(BOLD, 40)
    lines, trunc = wrap(LEAD["headline"], head_f, 640, max_lines=2)
    if trunc:
        WARNINGS.append("lead headline truncated")
    y = draw_lines(d, lines, MARGIN, y0 + 28, head_f, INK, 44)
    # Deck: 24px, 2 lines, full width.
    deck_f = font(REGULAR, 24)
    lines, trunc = wrap(LEAD["deck"], deck_f, CW, max_lines=2)
    if trunc:
        WARNINGS.append("lead deck truncated")
    draw_lines(d, lines, MARGIN, y + 8, deck_f, INK, 29)
    rule(d, MARGIN, W - MARGIN, 268)


def draw_featured(d):
    col_w = 472
    xs = [MARGIN, MARGIN + col_w + 16]
    ys = [276, 412, 548]
    kick_f = font(BOLD, 20)
    head_f = font(BOLD, 28)
    deck_f = font(REGULAR, 21)
    for i, story in enumerate(FEATURED):
        x = xs[i % 2]
        y = ys[i // 2]
        d.text((x, y), story["kicker"], font=kick_f, fill=RED)
        lines, trunc = wrap(story["headline"], head_f, col_w, max_lines=2)
        if trunc:
            WARNINGS.append("featured headline truncated: %s" % story["headline"])
        y2 = draw_lines(d, lines, x, y + 24, head_f, INK, 30)
        lines, trunc = wrap(story["deck"], deck_f, col_w, max_lines=2)
        if trunc:
            WARNINGS.append("featured deck truncated: %s" % story["deck"])
        draw_lines(d, lines, x, y + 86, deck_f, INK, 23)


def draw_sport_strip(d):
    y0 = 692
    kick_f = font(BOLD, 20)
    head_f = font(BOLD, 28)
    deck_f = font(REGULAR, 21)
    kx = MARGIN
    d.text((kx, y0 + 4), SPORT["kicker"], font=kick_f, fill=RED)
    hx = kx + kick_f.getlength(SPORT["kicker"]) + 16
    d.text((hx, y0), SPORT["headline"], font=head_f, fill=INK)
    lines, trunc = wrap(SPORT["deck"], deck_f, CW, max_lines=1)
    if trunc:
        WARNINGS.append("sport deck truncated")
    draw_lines(d, lines, MARGIN, y0 + 34, deck_f, INK, 23)
    rule(d, MARGIN, W - MARGIN, 752)


def draw_also(d):
    y0 = 760
    head_f = font(BOLD, 22)
    d.text((MARGIN, y0), "ALSO TODAY", font=head_f, fill=RED)
    item_f = font(REGULAR, 20)
    col_w = 472
    xs = [MARGIN, MARGIN + col_w + 16]
    y = y0 + 30
    for i, (text, _region) in enumerate(ALSO):
        x = xs[i // 8]
        row = i % 8
        item = "• " + text
        if item_f.getlength(item) > col_w:
            WARNINGS.append("also item too wide (%dpx): %s"
                            % (item_f.getlength(item), text))
        d.text((x, y + row * 22), item, font=item_f, fill=INK)


def draw_footer(d):
    foot_f = font(REGULAR, 16)
    rule(d, MARGIN, W - MARGIN, 968)
    lines, trunc = wrap(SOURCES, foot_f, CW, max_lines=2)
    if trunc:
        WARNINGS.append("footer truncated")
    draw_lines(d, lines, MARGIN, 974, foot_f, FAINT, 18)


def main():
    stories = 1 + len(FEATURED) + 1 + len(ALSO)
    regions = {LEAD["region"]}
    regions.update(s["region"] for s in FEATURED)
    regions.add(SPORT["region"])
    regions.update(r for _t, r in ALSO)
    assert stories == 24, "story count %d != 24" % stories
    assert len(regions) == 8, "region count %d != 8" % len(regions)

    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    draw_header(d)
    draw_lead(d)
    draw_featured(d)
    draw_sport_strip(d)
    draw_also(d)
    draw_footer(d)

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    img.save(path, "PNG")
    print("WROTE %s" % path)
    print("STORIES %d REGIONS %d" % (stories, len(regions)))
    for w in WARNINGS:
        print("WARNING %s" % w)
    if not WARNINGS:
        print("NO WARNINGS")


if __name__ == "__main__":
    main()
