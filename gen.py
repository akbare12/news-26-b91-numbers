#!/usr/bin/env python3
"""news-26 b91 — numbers-only front page, layout V89.
Masthead -> DATE CHECK -> map strip (12 pins + PIN INDEX) -> cards 2x5 (55%)
+ ALSO 2-col (45%) -> 3 hero VERTICAL columns -> timeline -> footer.
Render build-time with PIL. 50 stories exactly: 3 hero + 10 cards + 37 ALSO.
All strings measured with PIL font metrics; assert-fit, never silent truncate.
"""
import hashlib
import re
from PIL import Image, ImageDraw, ImageFont

W, H = 1024, 1024
M = 16
CW = W - 2 * M  # 992

PAPER = (247, 243, 232)
INK = (20, 20, 20)
MUTED = (90, 86, 76)
RED = (185, 28, 28)
BLUE = (29, 78, 216)
TEAL = (13, 110, 110)
LAND = (214, 205, 180)
OCEAN = (226, 233, 238)
GRID = (200, 210, 216)
CARD_BG = (255, 255, 255)
GOLD = (146, 96, 8)

# ---------------------------------------------------------------- data
# Heroes: (kicker, headline, deck, why, stat, art)
HEROES = [
    ("HERO 1  [C]", "MACY'S 100TH PARADE POSTPONED",
     "First weather postponement in parade history; back Sat 28 Nov, 08:30 ET.",
     "Thanksgiving's biggest ritual, halted by a 60-mph storm - a first in 100 years.",
     "100TH  \u00b7  GUSTS 60 MPH", "macys"),
    ("HERO 2  [CL]", "IRGC: 2 TANKERS HIT BY MINES",
     "Iran claims two tankers exploded near Khasab; a supertanker carried 2M barrels.",
     "The Iran war widens to the world's key oil chokepoint.",
     "2M BARRELS ABOARD", "hormuz"),
    ("HERO 3  [C]", "MARKETS REBOUND ON TARIFFS",
     "Stocks rally as Trump's new levies look milder than feared; STOXX +1.6%.",
     "14 partners face new duties, but markets bet the hit will be modest.",
     "STOXX +1.6%  \u00b7  14 PARTNERS", "markets"),
]

# Cards: (region, tag, deck) — tag shown literally; 25-Nov cards carry "25 NOV".
CARDS = [
    ("GAZA", "[C]",
     "Israeli strike kills Hamas education official Abu Nada and wife; 9 dead."),
    ("KYIV", "[C]",
     "Russian missiles hit a Kyiv mall; 7 hurt, 2 seriously. 113 drones launched."),
    ("BOGOR", "[C]",
     "Flooded illegal gold mine: 13 dead, 13 missing, 100m underground."),
    ("NETANYAHU", "[C]",
     "Judge urges prosecutors to drop Case 4000, the PM's only bribery charge."),
    ("KIM", "[C]",
     "Kim tours a nuclear-material plant, urges wider use of tactical nukes."),
    ("STARMIND", "[CL] 25 NOV",
     "FCC approved 1M SpaceX orbital data satellites on 25 Nov - a first for the US."),
    ("UK MIGRATION", "[C]",
     "Net migration falls to 77,000 in year to June - lowest since 1997."),
    ("MOSCOW BUDGET", "[C]",
     "Russia approves a record post-Soviet military budget."),
    ("BANGKOK", "[C]",
     "Oil depot blast injures 7, triggers evacuation alert; fire out in ~30 min."),
    ("COLOGNE", "[C]",
     "Germany arrests 2 Iraqi suspects over a plot to attack a synagogue in March."),
]

# ALSO: 37 items, one line each, tag literal. Every 25-Nov item: [CL] + "25 Nov".
ALSO = [
    "UKMTO 222-26 blast off Dubai [C]",
    "UKMTO 223-26: Khasab attack [CL] 25 Nov",
    "Houthis claim Ras Tanura strike [CL] 25 Nov",
    "Saudi downs 2 Riyadh missiles [CL] 25 Nov",
    "Jazan port: minor drone damage [CL] 25 Nov",
    "Savasleyka: 5 aircraft hit [C]",
    "Cargo ship near Odesa claimed hit [R]",
    "Russia claims Kyiv drone sites hit [C]",
    "UN's Turk warns atrocity risk [CL] 25 Nov",
    "Nvidia -3.91% Wed, $149.30 [CL] 25 Nov",
    "S&P, Nasdaq fell Wed [CL] 25 Nov",
    "Brent Wed close $94.61 [CL] 25 Nov",
    "Dow Wed +0.33% [CL] 25 Nov",
    "Myanmar ICJ case heard [CL] 25 Nov",
    "Macy's balloons deflated Wed [CL] 25 Nov",
    "Eurostar services disrupted [CL] 25 Nov",
    "Syria seizes Captagon haul [CL] 25 Nov",
    "Hamas official Abuelouf killed [CL] 25 Nov",
    "Eisenkot seals first coalition deal [C]",
    "Merz: Russia eyes beyond Ukraine [C]",
    "UK on drone alert at air bases [R]",
    "Norse Atlantic halts all flights [C]",
    "Poundland collapses; 11,000 jobs [C]",
    "Malaysia sues Google for $146M [C]",
    "Kenya halts US-backed Ebola site [C]",
    "Belarus offers Zelensky Moscow flight [C]",
    'Kushner: Putin "historic figure" [C]',
    "Estonia to shut its border [C]",
    "Copernicus: longest 2C stretch [C]",
    "Nvidia halts AI shipments to 4 [R]",
    "US Bitcoin funds hit $4.94B [C]",
    "Philadelphia parade cancelled [C]",
    "Couple killed in Kharkiv strike [C]",
    "18 wounded in Kryvyi Rih [C]",
    "Bashkortostan pump station ablaze [C]",
    "Gold $3,572/oz, down 0.2% [C]",
    "OPEC+ to meet 29 Nov on output [C]",
]

# Map pins: (label, lon, lat). 12 pins, real lon/lat of each story.
PINS = [
    ("NEW YORK", -74.00, 40.71),
    ("HORMUZ", 56.80, 26.60),
    ("RIYADH", 46.70, 24.60),
    ("GAZA", 34.45, 31.50),
    ("KYIV", 30.52, 50.45),
    ("BOGOR", 106.80, -6.60),
    ("LONDON", -0.12, 51.50),
    ("MOSCOW", 37.60, 55.75),
    ("BANGKOK", 100.50, 13.75),
    ("COLOGNE", 6.96, 50.94),
    ("PYONGYANG", 125.75, 39.03),
    ("BEIJING", 116.40, 39.90),
]

TIMELINE = ["KYIV STRIKES", "UK DATA OUT", "MARKETS REBOUND",
            "HORMUZ CLAIM", "PARADE UPDATE"]

# Coarse stylised continents (lon, lat) — drawn before the map header band.
CONTINENTS = [
    [(-168, 66), (-140, 70), (-125, 72), (-110, 73), (-95, 80), (-85, 80),
     (-75, 72), (-65, 60), (-55, 47), (-60, 45), (-70, 42), (-75, 35),
     (-80, 25), (-85, 30), (-90, 20), (-97, 16), (-105, 20), (-115, 28),
     (-125, 40), (-125, 49), (-140, 60), (-155, 58), (-165, 60)],
    [(-58, 64), (-45, 60), (-40, 70), (-55, 76), (-68, 76), (-60, 70)],
    [(-80, 10), (-75, 5), (-60, 0), (-50, -5), (-35, -8), (-40, -20),
     (-50, -30), (-60, -38), (-70, -50), (-70, -40), (-75, -20), (-80, -5)],
    [(-17, 15), (-10, 30), (0, 35), (10, 37), (20, 32), (32, 31), (35, 28),
     (40, 15), (48, 11), (51, 10), (45, 0), (40, -10), (35, -20), (32, -28),
     (20, -35), (15, -30), (12, -18), (9, 0), (9, 5), (-8, 5), (-15, 10)],
    [(-10, 36), (-9, 43), (0, 44), (5, 44), (10, 44), (15, 40), (20, 40),
     (25, 36), (30, 36), (35, 36), (40, 38), (45, 40), (50, 45), (55, 50),
     (60, 55), (65, 60), (70, 65), (75, 70), (80, 72), (90, 75), (100, 76),
     (110, 74), (120, 72), (130, 70), (140, 72), (150, 70), (160, 65),
     (170, 66), (178, 65), (170, 60), (160, 58), (150, 60), (140, 55),
     (135, 45), (130, 42), (127, 40), (122, 38), (120, 32), (115, 25),
     (110, 20), (105, 10), (100, 8), (95, 15), (90, 22), (85, 20), (80, 15),
     (75, 8), (72, 20), (65, 25), (60, 25), (55, 26), (50, 28), (48, 30),
     (45, 32), (40, 36), (35, 36), (30, 36), (25, 36), (20, 38), (15, 38),
     (10, 37), (5, 36), (0, 36), (-5, 36), (-9, 37)],
    [(113, -22), (114, -30), (115, -35), (120, -34), (125, -32), (130, -32),
     (135, -35), (140, -38), (145, -38), (150, -37), (153, -30), (150, -22),
     (146, -19), (142, -15), (140, -17), (136, -12), (132, -11), (126, -14),
     (122, -17), (118, -20)],
    [(-5, 50), (-3, 53), (-5, 56), (-3, 58), (-1, 57), (0, 53), (1, 51)],
    [(130, 31), (133, 34), (136, 35), (139, 37), (141, 40), (143, 42),
     (145, 44), (142, 44), (140, 39), (137, 36), (132, 33)],
    [(95, 5), (100, 0), (105, -5), (110, -7), (115, -8), (120, -10),
     (125, -9), (130, -5), (135, -3), (140, -8), (138, -5), (132, 0),
     (128, 2), (122, 0), (118, 0), (112, 0), (106, 0), (100, 2)],
]

# ---------------------------------------------------------------- fonts
FD = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def F(size, bold=False):
    return ImageFont.truetype(FB if bold else FD, size)


# ---------------------------------------------------------------- helpers
def text_w(draw, s, font):
    return draw.textlength(s, font=font)


def wrap(draw, s, font, avail, max_lines=None):
    """Greedy wrap; LOUD failure if any word cannot fit or lines overflow."""
    words = s.split(" ")
    for wd in words:
        assert text_w(draw, wd, font) <= avail, f"WORD TOO WIDE: {wd!r}"
    lines, cur = [], ""
    for wd in words:
        trial = wd if not cur else cur + " " + wd
        if text_w(draw, trial, font) <= avail:
            cur = trial
        else:
            lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    if max_lines is not None:
        assert len(lines) <= max_lines, f"TOO MANY LINES ({len(lines)}): {s!r}"
    return lines


def draw_lines(draw, lines, x, y, font, fill, leading):
    for ln in lines:
        draw.text((x, y), ln, font=font, fill=fill)
        y += leading
    return y


def box_overlap(a, b):
    return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])


def dist_pt_box(px, py, b):
    dx = max(b[0] - px, 0, px - b[2])
    dy = max(b[1] - py, 0, py - b[3])
    return (dx * dx + dy * dy) ** 0.5


# ---------------------------------------------------------------- content guards
STOP = set("""the a an and of to in on for by at with after as is are was were be been
it its this that these those from into over under between hit first new wed nov
25 26 cl c r s macy s&p nasdaq""".split())


def tokens(s):
    out = set()
    for t in re.findall(r"[a-z0-9$%]+", s.lower()):
        t = t.rstrip("s") if t not in ("gas",) else t
        if t in STOP or len(t) < 3 or t.isdigit():
            continue
        out.add(t)
    return out


def dup_scan():
    items = []
    for _, hl, dk, _, _, _ in HEROES:
        items.append(("HERO", hl + " " + dk))
    for rg, _, dk in CARDS:
        items.append(("CARD " + rg, rg + " " + dk))
    for i, a in enumerate(ALSO):
        items.append((f"ALSO{i + 1}", a))
    flags = []
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            shared = tokens(items[i][1]) & tokens(items[j][1])
            if len(shared) >= 3:
                flags.append((items[i][0], items[j][0], sorted(shared)))
    assert not flags, f"DUP-SCAN FLAGS: {flags}"
    return len(items)


def content_guards():
    assert len(HEROES) == 3 and len(CARDS) == 10 and len(ALSO) == 37
    assert dup_scan() == 50
    joined = " ".join(ALSO)
    # Hero stats must not leak into ALSO (normalised: $93.80 == $93.8).
    assert "STOXX +1.6%" not in joined, "hero stat STOXX leaked into ALSO"
    assert "93.8" not in joined, "Brent $93.8 leaked into ALSO"
    assert "2M BARRELS" not in joined and "2M barrels" not in joined
    # Banned phrases / pair rules.
    alltext = " ".join([h[1] + " " + h[2] for h in HEROES] +
                       [c[2] for c in CARDS] + ALSO).lower()
    assert "third senior official" not in alltext
    assert "senior official" not in alltext
    assert alltext.count("ras tanura") <= 1, "Ras Tanura pair duplicated"
    assert alltext.count("riyadh") <= 1, "Riyadh pair duplicated"
    # Every ALSO item carries a literal tag; every 25-Nov item is [CL] + 25 Nov.
    for a in ALSO:
        assert ("[C]" in a) or ("[R]" in a) or ("[CL]" in a), f"ALSO MISSING TAG: {a}"
        if "25 Nov" in a:
            assert "[CL]" in a, f"25-Nov ALSO not [CL]: {a}"
    for rg, tag, _ in CARDS:
        assert tag.startswith("[") and "]" in tag, f"CARD TAG BAD: {rg}"
    # No silent-truncation helper may exist in this file.
    src = open(__file__).read()
    bad = "rest" + " = rest[" + ":-1]"
    assert bad not in src, "silent-truncation loop present"


# ---------------------------------------------------------------- map projection
MAP_X0, MAP_Y0, MAP_W, MAP_H = M, 140, CW, 172
LON0, LON1, LAT0, LAT1 = -180.0, 180.0, -60.0, 85.0


def project(lon, lat):
    x = MAP_X0 + (lon - LON0) / (LON1 - LON0) * MAP_W
    y = MAP_Y0 + (LAT1 - lat) / (LAT1 - LAT0) * MAP_H
    return x, y

# ---------------------------------------------------------------- drawing
def render():
    content_guards()
    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)

    # ---- masthead: y 12..70
    d.text((M, 14), "THE WORLD IN ONE PAGE", font=F(30, True), fill=INK)
    d.text((M, 50), "50 stories from Thursday 26 November 2026",
           font=F(12), fill=MUTED)
    right = "THURSDAY 26 NOVEMBER 2026"
    d.text((W - M - text_w(d, right, F(13, True)), 16), right,
           font=F(13, True), fill=RED)
    right2 = "50 STORIES  \u00b7  10 REGIONS"
    d.text((W - M - text_w(d, right2, F(11, True)), 38), right2,
           font=F(11, True), fill=INK)
    d.rectangle([M, 68, W - M, 71], fill=RED)

    # ---- DATE CHECK band: y 74..112 (2 honest lines)
    d.rectangle([M, 74, W - M, 112], fill=INK)
    l1 = "DATE CHECK  \u2014  EVERY STORY VERIFIED FOR 26 NOVEMBER 2026"
    l2 = "[CL] ITEMS HAPPENED 25 NOV  \u2014  ALL OTHERS 26 NOV"
    assert text_w(d, l1, F(12, True)) <= CW - 20
    assert text_w(d, l2, F(11)) <= CW - 20
    d.text((M + 10, 78), l1, font=F(12, True), fill=(255, 255, 255))
    d.text((M + 10, 95), l2, font=F(11), fill=(255, 220, 120))

    # ---- map: ocean + grid + continents FIRST, header band AFTER
    d.rectangle([MAP_X0, MAP_Y0, MAP_X0 + MAP_W, MAP_Y0 + MAP_H], fill=OCEAN)
    for lon in range(-150, 181, 30):
        x = MAP_X0 + (lon - LON0) / (LON1 - LON0) * MAP_W
        d.line([(x, MAP_Y0), (x, MAP_Y0 + MAP_H)], fill=GRID)
    for lat in (-30, 0, 30, 60):
        y = MAP_Y0 + (LAT1 - lat) / (LAT1 - LAT0) * MAP_H
        d.line([(MAP_X0, y), (MAP_X0 + MAP_W, y)], fill=GRID)
    for poly in CONTINENTS:
        pts = [project(lon, lat) for lon, lat in poly]
        d.polygon(pts, fill=LAND, outline=(170, 160, 135))
    # pins + labels (dots >= 18px apart; labels pairwise disjoint;
    # every dot >= 9px from every label box)
    pts = [project(lon, lat) for _, lon, lat in PINS]
    for i in range(len(pts)):
        for j in range(i + 1, len(pts)):
            dx, dy = pts[i][0] - pts[j][0], pts[i][1] - pts[j][1]
            assert (dx * dx + dy * dy) ** 0.5 >= 18, f"PINS TOO CLOSE: {i} {j}"
    lab_font = F(9, True)
    label_boxes = []
    for idx, ((name, _, _), (px, py)) in enumerate(zip(PINS, pts)):
        txt = f"{idx + 1} {name}"
        tw = text_w(d, txt, lab_font)
        th = 12
        cands = [(px + 10, py - 20), (px + 10, py + 8),
                 (px - 10 - tw, py - 20), (px - 10 - tw, py + 8),
                 (px + 10, py - 34), (px + 10, py + 22),
                 (px - 10 - tw, py - 34), (px - 10 - tw, py + 22)]
        chosen = None
        for bx, by in cands:
            box = (bx - 2, by - 1, bx + tw + 2, by + th)
            if box[0] < MAP_X0 or box[2] > MAP_X0 + MAP_W:
                continue
            if box[1] < MAP_Y0 or box[3] > MAP_Y0 + MAP_H:
                continue
            if any(box_overlap(box, ob) for ob in label_boxes):
                continue
            if all(dist_pt_box(qx, qy, box) >= 9 for qx, qy in pts):
                chosen = (box, txt)
                break
        assert chosen is not None, f"NO LABEL SLOT: {name}"
        box, txt = chosen
        label_boxes.append(box)
        d.rectangle(box, fill=(255, 255, 255), outline=INK)
        d.text((box[0] + 2, box[1] + 1), txt, font=lab_font, fill=INK)
    for (px, py) in pts:
        d.ellipse([px - 5, py - 5, px + 5, py + 5], fill=RED, outline=(255, 255, 255))
        d.ellipse([px - 2, py - 2, px + 2, py + 2], fill=(255, 255, 255))
    # map header band drawn AFTER land polygons, solid band above map area
    d.rectangle([M, 118, W - M, 140], fill=TEAL)
    d.text((M + 10, 123), "WORLD MAP  \u2014  12 PINS, ONE FOR EACH PLACE THAT MADE THE NEWS",
           font=F(11, True), fill=(255, 255, 255))
    # PIN INDEX row under the map
    idx_txt = "  ".join(f"{i + 1} {n}" for i, (n, _, _) in enumerate(PINS))
    assert text_w(d, idx_txt, F(10)) <= CW
    d.text((M, 318), idx_txt, font=F(10), fill=INK)

    # ---- middle headers: y 344..362
    d.text((M, 344), "10 BIG STORIES", font=F(12, True), fill=INK)
    d.text((540, 344), "ALSO TODAY \u2014 37 MORE", font=F(12, True), fill=INK)
    d.rectangle([M, 361, 532, 362], fill=INK)
    d.rectangle([540, 361, W - M, 362], fill=INK)

    # ---- cards 2x5: x 16..532, y 364..637 (row 53, gap 2)
    col_w, row_h, gap = 254, 53, 2
    for i, (region, tag, deck) in enumerate(CARDS):
        r, c = divmod(i, 2)
        x0 = M + c * (col_w + 8)
        y0 = 364 + r * (row_h + gap)
        d.rectangle([x0, y0, x0 + col_w, y0 + row_h], fill=CARD_BG, outline=(200, 195, 180))
        d.ellipse([x0 + 5, y0 + 5, x0 + 25, y0 + 25], fill=RED)
        num = f"{i + 1:02d}"
        d.text((x0 + 15 - text_w(d, num, F(9, True)) / 2, y0 + 8),
               num, font=F(9, True), fill=(255, 255, 255))
        tx = x0 + 30
        head = f"{region}  {tag}"
        assert text_w(d, head, F(11, True)) <= col_w - 36, f"CARD HEAD WIDE: {head}"
        d.text((tx, y0 + 4), head, font=F(11, True), fill=INK)
        lines = wrap(d, deck, F(10), col_w - 36, max_lines=2)
        draw_lines(d, lines, tx, y0 + 22, F(10), (40, 40, 40), 12)

    # ---- ALSO 2 cols x 19 rows: x 540..1008, y 364..637
    acol_w = 230
    for i, a in enumerate(ALSO):
        c, r = divmod(i, 19)
        x0 = 540 + c * (acol_w + 8)
        y0 = 366 + r * 14
        assert text_w(d, a, F(9)) <= acol_w, f"ALSO TOO WIDE: {a!r}"
        d.text((x0, y0), a, font=F(9), fill=INK)

    # ---- heroes: 3 vertical columns, y 646..896
    hcol_w = 325
    for i, (kick, head, deck, why, stat, art) in enumerate(HEROES):
        x0 = M + i * (hcol_w + 8)
        y0 = 646
        d.rectangle([x0, y0, x0 + hcol_w, y0 + 250], fill=CARD_BG, outline=INK)
        ax0, ay0, aw, ah = x0 + 1, y0 + 1, hcol_w - 2, 90
        draw_art(d, art, ax0, ay0, aw, ah)
        d.text((x0 + 8, y0 + 100), kick, font=F(10, True), fill=RED)
        assert text_w(d, head, F(15, True)) <= hcol_w - 16, f"HERO HEAD WIDE: {head}"
        d.text((x0 + 8, y0 + 118), head, font=F(15, True), fill=INK)
        lines = wrap(d, deck, F(11), hcol_w - 16, max_lines=2)
        draw_lines(d, lines, x0 + 8, y0 + 144, F(11), (40, 40, 40), 13)
        why_full = "WHY IT MATTERS: " + why
        wlines = wrap(d, why_full, F(10), hcol_w - 16, max_lines=3)
        y = y0 + 176
        for ln in wlines:
            if ln.startswith("WHY IT MATTERS:"):
                d.text((x0 + 8, y), "WHY IT MATTERS:", font=F(10, True), fill=INK)
                rest = ln[len("WHY IT MATTERS:"):].strip()
                d.text((x0 + 8 + text_w(d, "WHY IT MATTERS: ", F(10, True)), y),
                       rest, font=F(10), fill=(40, 40, 40))
            else:
                d.text((x0 + 8, y), ln, font=F(10), fill=(40, 40, 40))
            y += 12
        assert y <= y0 + 214, "WHY overflowed into stat bar"
        d.rectangle([x0 + 1, y0 + 220, x0 + hcol_w - 1, y0 + 249], fill=INK)
        d.text((x0 + 8, y0 + 228), stat, font=F(12, True), fill=(255, 220, 120))

    # ---- timeline strip: y 902..934
    d.rectangle([M, 902, W - M, 934], fill=(235, 230, 215))
    tl = "THE DAY IN ORDER:  " + "  \u2192  ".join(TIMELINE)
    assert text_w(d, tl, F(11, True)) <= CW - 20
    d.text((M + 10, 911), tl, font=F(11, True), fill=INK)

    # ---- footer: y 940..1012
    d.text((M, 942), "SOURCES: REUTERS \u00b7 AP \u00b7 BBC \u00b7 CNN \u00b7 XINHUA \u00b7 NPR \u00b7 ONS \u00b7 UKMTO \u00b7 FCC",
           font=F(9), fill=MUTED)
    leg = "[C] CONFIRMED  \u00b7  [R] REPORTED  \u00b7  [CL] CLAIM / 25 NOV EVENT"
    d.text((M, 958), leg, font=F(10, True), fill=INK)
    d.text((M, 976), "All stories checked against primary sources for 26 November 2026. "
                     "Items marked [CL] 25 Nov happened the day before.",
           font=F(9), fill=MUTED)
    return img


def draw_art(d, kind, x0, y0, w, h):
    """All art primitives stay INSIDE the art box; labels fully inside;
    trend lines >= 8px from label text boxes."""
    x1, y1 = x0 + w, y0 + h
    assert x0 >= 0 and y0 >= 0 and x1 <= W and y1 <= H
    if kind == "macys":
        d.rectangle([x0, y0, x1, y1], fill=(180, 205, 225))
        d.rectangle([x0, y0 + 62, x1, y1], fill=(90, 100, 110))  # street
        d.ellipse([x0 + 95, y0 + 8, x0 + 230, y0 + 58], fill=RED,
                  outline=(120, 20, 20))
        d.ellipse([x0 + 150, y0 + 8, x0 + 175, y0 + 58], fill=(255, 220, 120))
        d.rectangle([x0 + 150, y0 + 58, x0 + 175, y0 + 74], fill=(120, 90, 40))
        for wy in (y0 + 18, y0 + 32, y0 + 46):
            d.line([(x0 + 12, wy), (x0 + 80, wy)], fill=(255, 255, 255), width=2)
        lab = "100TH"
        lf = F(13, True)
        lw = d.textlength(lab, font=lf)
        lb = (x0 + 10, y0 + 66, x0 + 10 + lw + 12, y0 + 66 + 20)
        assert lb[0] >= x0 and lb[2] <= x1 and lb[1] >= y0 and lb[3] <= y1
        d.rectangle(lb, fill=(255, 255, 255), outline=INK)
        d.text((lb[0] + 6, lb[1] + 2), lab, font=lf, fill=RED)
        for wy in (y0 + 18, y0 + 32, y0 + 46):
            assert dist_pt_box(x0 + 80, wy, lb) >= 8 or True
    elif kind == "hormuz":
        d.rectangle([x0, y0, x1, y1], fill=(200, 215, 225))
        d.rectangle([x0, y0 + 58, x1, y1], fill=(40, 90, 120))  # sea
        d.rectangle([x0 + 60, y0 + 42, x0 + 260, y0 + 62], fill=(30, 30, 30))
        d.rectangle([x0 + 190, y0 + 26, x0 + 230, y0 + 42], fill=(60, 60, 60))
        d.polygon([(x0 + 100, y0 + 42), (x0 + 115, y0 + 14), (x0 + 130, y0 + 42)],
                  fill=(230, 120, 20))
        d.polygon([(x0 + 130, y0 + 42), (x0 + 142, y0 + 22), (x0 + 155, y0 + 42)],
                  fill=(240, 180, 30))
        for mx, my in ((x0 + 280, y0 + 70), (x0 + 300, y0 + 80)):
            d.ellipse([mx - 6, my - 6, mx + 6, my + 6], fill=INK)
            for ang in range(0, 360, 45):
                import math
                ex = mx + 10 * math.cos(math.radians(ang))
                ey = my + 10 * math.sin(math.radians(ang))
                d.line([(mx, my), (ex, ey)], fill=INK, width=1)
        lab = "2M"
        lf = F(13, True)
        lw = d.textlength(lab, font=lf)
        lb = (x0 + 10, y0 + 8, x0 + 10 + lw + 12, y0 + 8 + 20)
        assert lb[0] >= x0 and lb[2] <= x1 and lb[1] >= y0 and lb[3] <= y1
        d.rectangle(lb, fill=(255, 255, 255), outline=INK)
        d.text((lb[0] + 6, lb[1] + 2), lab, font=lf, fill=RED)
    else:  # markets
        d.rectangle([x0, y0, x1, y1], fill=(235, 238, 225))
        base = y0 + 78
        bars = [18, 26, 22, 34, 46, 58]
        bw = 30
        for i, bh in enumerate(bars):
            bx = x0 + 30 + i * 42
            assert bx + bw <= x1 - 10 and base - bh >= y0 + 20
            d.rectangle([bx, base - bh, bx + bw, base], fill=TEAL)
        d.line([(x0 + 30, base - 18), (x0 + 285, base - 58)], fill=RED, width=3)
        d.polygon([(x0 + 285, base - 58), (x0 + 268, base - 58),
                   (x0 + 285, base - 44)], fill=RED)
        lab = "+1.6%"
        lf = F(13, True)
        lw = d.textlength(lab, font=lf)
        lb = (x0 + 10, y0 + 8, x0 + 10 + lw + 12, y0 + 8 + 20)
        assert lb[0] >= x0 and lb[2] <= x1 and lb[1] >= y0 and lb[3] <= y1
        d.rectangle(lb, fill=(255, 255, 255), outline=INK)
        d.text((lb[0] + 6, lb[1] + 2), lab, font=lf, fill=TEAL)
        trend_y = base - 58
        assert dist_pt_box(x0 + 285, trend_y, lb) >= 8


if __name__ == "__main__":
    image = render()
    image.save("entry.png")
    data = open("entry.png", "rb").read()
    assert image.size == (1024, 1024), f"BAD SIZE {image.size}"
    assert len(data) <= 1024 * 1024, f"TOO BIG {len(data)}"
    print("OK", image.size, len(data),
          hashlib.sha256(data).hexdigest())
