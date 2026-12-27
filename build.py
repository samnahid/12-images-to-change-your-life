"""Builds the deck: writes deck/ (one HTML file per slide) and index.html (the whole deck in one file).

Run: python3 build.py
"""

import json
import math
import random
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
R = ROOT / "deck"
(R / "slides").mkdir(parents=True, exist_ok=True)
K = "#111"  # ink colour


def wave(p, start=True):
    """Smooth SVG path through the points p."""
    d = f"M{p[0][0]} {p[0][1]}" if start else f"L{p[0][0]} {p[0][1]}"
    for a, b in zip(p, p[1:]):
        m = (a[0] + b[0]) / 2
        d += f"C{m:.1f} {a[1]} {m:.1f} {b[1]} {b[0]} {b[1]}"
    return d


# Where each enlarged crop sits in its original image: x, y, enlargement
PLACES = {
    "5": (130, 130, 3),
    "6": (70, 220, 2.6),
    "7": (110, 110, 2.6),
    "8a": (30, 0, 2.4),
    "8b": (40, 320, 2.4),
    "10": (60, 90, 2.6),
    "10b": (60, 440, 2.4),
    "11": (110, 170, 3),
    "12": (80, 180, 2.6),
    "14": (70, 225, 2.6),
}


def place(k, c, dx=0, dy=0):
    """Move artwork c, traced on an enlarged crop, back to its spot in the drawing."""
    x, y, z = PLACES[k]
    return f'<g transform="translate({x+dx} {y+dy}) scale({1/z:.5f})">{c}</g>'


def path(d, f="none", s=K, w=3, x=""):
    """One SVG path: d = outline, f = fill, s = stroke colour, w = stroke width."""
    return f'<path d="{d}" fill="{f}" stroke="{s}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round" {x}/>'


# Entrance animations: each is a class in the CSS below, played when the slide
# arrives, or as do-<name> when the part's click comes.
MOVES = (
    "fade pop wipe down grow leap sink rise walk teeth unwipe splash plank roll write ink bloom rise2 slow trace trail"
).split()


class Slide:
    """One 1920x1080 slide. Positions are in the pixels of the original image;
    sc scales them up and (cx, cy) is the original point that lands in the middle."""

    def __init__(s, id, sc, cx, cy, bg, font, notes):
        sc = sc * (0.87 if id == "responsibility" else 0.9)
        s.id, s.sc, s.bg, s.font, s.notes = id, sc, bg, font, notes
        s.tx = 960 - cx * sc
        s.ty = 488 - cy * sc
        s.o = []

    def svg(s, c, box=None, label=None, cls="", i=None):
        """Add a drawing. cls is its entrance animation, i its place in the order."""
        if box:
            l, t = round(box[0] * s.sc + s.tx), round(box[1] * s.sc + s.ty)
            w, h = round((box[2] - box[0]) * s.sc), round((box[3] - box[1]) * s.sc)
        else:
            l, t, w, h = 0, 0, 1920, 1080
        a = f'aria-label="{label}"' if label else 'data-alt="decorative"'
        d = f";--i:{round(i*11)}" if i is not None else ""
        s.o.append(
            f'<svg class="art {cls}" {a} xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" style="left:{l}px;top:{t}px{d}"><g transform="translate({s.tx-l:.2f} {s.ty-t:.2f}) scale({s.sc})">{c}</g></svg>'
        )

    def t(s, x, y, txt, fs, tag="p", al="center", color=K, cls="", i=None, w=None, lh=1.2, x2="", font=None):
        """x = centre (or left edge) and y = centre of first line, original px"""
        n = txt.count("<br>") + 1
        f = max(24, round(fs * s.sc))
        L = lh * f
        W = round((w or 620) * s.sc)
        l = x * s.sc + s.tx - (W / 2 if al == "center" else 0)
        T = y * s.sc + s.ty - L / 2
        d = f";--i:{round(i*11)}" if i is not None else ""
        fo = f";font-family:{font}" if font else ""
        s.o.append(
            f'<{tag} class="tx {cls}" style="left:{l:.0f}px;top:{T:.0f}px;width:{W}px;font-size:{f}px;line-height:{lh};text-align:{al};color:{color}{fo}{d};{x2}">{txt}</{tag}>'
        )

    def bn(s, txt, i, color="#111"):
        """Add the Bangla line at the bottom."""
        s.o.append(
            f'<p class="tx bn fade" lang="bn" style="left:128px;top:966px;width:1664px;color:{color};--i:{round(i*11)}">{txt}</p>'
        )

    def stage(s, steps):
        """Hold parts of the slide back for clicks.

        steps has one list per click, naming parts by their place in s.o.
        A part keeps its entrance animation, and parts that share a click
        follow each other in their usual order. The rest arrive with the slide.
        """
        delay = lambda o: int((re.search(r"--i:(\d+)", o) or [0, 0])[1])
        for click, parts in enumerate(steps):
            first = min(delay(s.o[n]) for n in parts)
            for n in parts:
                tag, cls, rest = re.match(r'(<\w+ class=")([^"]*)(".*)', s.o[n], re.S).groups()
                moves = [c for c in cls.split() if c in MOVES] or ["fade"]
                kept = [c for c in cls.split() if c not in MOVES]
                cls = " ".join(kept + ["fragment"] + ["do-" + m for m in moves])
                rest = re.sub(r";?--i:\d+", "", rest, count=1)
                rest = re.sub(
                    r'style="(.*?);?"', rf'style="\1;--i:{max(0, delay(s.o[n]) - first)}"', rest, count=1
                )
                s.o[n] = f'{tag}{cls}" data-fragment-index="{click}{rest}'

    def save(s):
        """Write the slide as one HTML <section>."""
        (R / f"slides/{s.id}.html").write_text(
            f'<section id="{s.id}" lang="en" class="{s.font}" data-transition="fade" style="background:{s.bg}">\n'
            + "\n".join(s.o)
            + f"\n<aside>{s.notes}</aside>\n</section>\n"
        )


ALL = []


def new(*a):
    """Start a slide and add it to the deck."""
    s = Slide(*a)
    ALL.append(s)
    return s


def sm(vals, dur, kind, extra=""):
    return f'<animateTransform attributeName="transform" type="{kind}" values="{";".join(vals)}" dur="{dur}s" repeatCount="indefinite"/>'


def sway(c, x, y, a, dur, ph=0):
    """Rock artwork c by a degrees around the point (x, y), forever."""
    v = [f"{a*math.sin(ph+k*math.pi/8):.2f} {x} {y}" for k in range(17)]
    return f'<g>{sm(v,dur,"rotate")}{c}</g>'


def bob(c, dx, dy, dur, ph=0):
    """Drift artwork c back and forth by (dx, dy), forever."""
    v = [f"{dx*math.sin(ph+k*math.pi/8):.2f} {dy*math.sin(ph+k*math.pi/8):.2f}" for k in range(17)]
    return f'<g>{sm(v,dur,"translate")}{c}</g>'


def pulse(c, lo, dur):
    """Fade artwork c down to opacity lo and back, forever."""
    return f'<g>{c}<animate attributeName="opacity" values="1;{lo};1" dur="{dur}s" repeatCount="indefinite"/></g>'


def floaty(c, dx, dy, dur):
    """Move artwork c by (dx, dy) while it fades in and out, forever."""
    return f'<g>{sm(["0 0",f"{dx} {dy}"],dur,"translate")}{c}<animate attributeName="opacity" values="0;1;1;0" dur="{dur}s" repeatCount="indefinite"/></g>'


W = "#FFFFFF"
CR = "#A3A3A3"
N = json.loads((ROOT / "notes.json").read_text())

# 1 key ---------------------------------------------------------------
s = new("key", 2.05, 318, 362, W, "ozo", N[0])
c = [
    (131, 264),
    (153, 238),
    (173, 263),
    (196, 261),
    (220, 237),
    (246, 262),
    (268, 250),
    (292, 266),
    (320, 238),
    (338, 238),
    (367, 262),
    (388, 239),
    (408, 250),
    (425, 242),
    (457, 265),
    (477, 236),
    (503, 262),
]
d = wave(c)
s.svg(
    path(d + "L522 258L526 291L116 291L118 270Z", "#E1E1E1", "none", 0)
    + path("M114 207V291H522", s="#8C8C8C", w=1.8),
    label="A life chart whose line goes up and down again and again",
)
s.svg(path(d, s="#3B86D6", w=3.6), (120, 225, 515, 277), cls="wipe slow", i=3)
rd = wave([(x - 131, y - 264) for x, y in c])
back = wave([(x - 131, y - 264) for x, y in c[::-1]], False)
s.svg(
    f'<circle cx="131" cy="264" r="5.5" fill="#1F5FA8"><animateMotion path="{rd}{back}" dur="9s" repeatCount="indefinite"/></circle>',
    (110, 205, 525, 290),
    cls="fade",
    i=16,
)
te = [
    (283, 528),
    (293, 516),
    (311, 531),
    (327, 532),
    (338, 518),
    (357, 533),
    (374, 517),
    (390, 515),
    (404, 531),
    (420, 516),
    (438, 532),
    (453, 516),
    (463, 528),
    (475, 515),
    (489, 529),
]
key = (
    "M166 430C130 440 112 470 113 502C114 545 150 575 196 574C225 573 238 558 250 547C262 536 276 541 283 528"
)
s.svg(
    path(
        key
        + wave(te, False)
        + "L521 497L495 471H290C284 471 287 461 279 461C262 462 257 456 245 440C225 424 190 422 166 430Z",
        "#E1E1E1",
        "none",
        0,
    )
    + path("M166 430C130 440 112 470 113 502C113 513 115 522 119 531", s="#A6A6A6", w=1.8)
    + path(
        "M178 573C220 577 236 560 250 547C262 536 276 541 283 528M489 529L521 497L495 471H290C284 471 287 461 279 461C262 462 257 456 243 438M249 491H519",
        s="#A6A6A6",
        w=1.8,
    )
    + '<circle cx="143" cy="498" r="15.5" fill="#fff" stroke="#A6A6A6" stroke-width="1.8"/>',
    (105, 415, 530, 582),
    "A key cut with the same up-and-down line as its teeth",
    cls="pop",
    i=14,
)
s.svg(path(wave(te), s="#3B86D6", w=3.4), (275, 505, 497, 542), cls="teeth", i=18)
s.t(318, 164, "YOUR UPS &amp; DOWNS", 31, "h2", cls="sp fade", i=0)
s.t(318, 422, "WILL OPEN DOORS", 31, "h2", cls="sp fade", i=14)
s.t(114, 307, "LIFE", 16, al="left", color="#8A8A8A", w=80)
s.t(145, 558, "OZO.ART", 12.5, color="#8A8A8A", w=80, x2="transform:rotate(41deg)", cls="fade", i=16)
s.bn("জীবনের ওঠানামাই একদিন বন্ধ দরজা খুলে দেবে।", 26)

# 2 candles -----------------------------------------------------------
s = new("surviving", 2.55, 320, 376, W, "gbv", N[1])


def flame(x, t, b, w):
    h = b - t

    def f(t, w, b=b):
        h = b - t
        return f"M{x} {t}C{x+w*.25} {t+h*.3} {x+w} {t+h*.45} {x+w} {t+h*.72}C{x+w} {b-h*.05} {x+w*.5} {b} {x} {b}C{x-w*.5} {b} {x-w} {b-h*.05} {x-w} {t+h*.72}C{x-w} {t+h*.45} {x-w*.25} {t+h*.3} {x} {t}Z"

    return (
        path(f"M{x} {b-2}V429", w=2.4)
        + path(f(t, w), "#F8BE4C", w=2.2)
        + (
            path(f(t + h * 0.38, w * 0.55, b - 1.5), "#F2994A", "none", 0)
            + path(f(t + h * 0.62, w * 0.36, b - 1.5), "#FFF3D0", "none", 0)
            if h > 22
            else ""
        )
    )


s.svg(
    '<rect x="71" y="320" width="497.5" height="109.5" rx="10" fill="#fff" stroke="#111" stroke-width="2.4"/>'
    + "",
    label="A frame of twelve candles, one for each month. April, July and November almost go out, and December burns brightest",
)
for sx, q in zip(
    (207, 337, 497),
    [
        "M208 346C217 356 212 363 207 371C203 380 205 386 209 392",
        "M337 343C345 353 341 361 337 369C332 378 334 384 338 390",
        "M497 342C505 352 501 360 496 368C492 376 494 382 498 388",
    ],
):
    s.svg(floaty(path(q, s="#BDBDBD", w=2.2), 0, -9, 4.2), (sx - 14, 328, sx + 16, 396), cls="fade", i=14)
X = [89, 129, 170, 212, 252, 294, 336, 376, 417, 458, 499, 540]
F = [
    (378, 7.5),
    (374, 8),
    (384, 7),
    (403, 4),
    (390, 5.5),
    (378, 7.5),
    (397, 4.8),
    (384, 9),
    (389, 6.2),
    (375, 7.8),
    (398, 4.2),
    (350, 13),
]
for i, (x, (t, w)) in enumerate(zip(X, F)):
    if i == 11:
        s.svg(
            pulse(
                '<defs><radialGradient id="g"><stop offset="0.4" stop-color="#FFE9A8"/><stop offset="1" stop-color="#FFE9A8" stop-opacity="0"/></radialGradient></defs><ellipse cx="540" cy="387" rx="27" ry="42" fill="url(#g)"/>',
                0.45,
                2.4,
            )
            + sway(flame(x, t, 416, w), x, 429, 2, 2.1),
            (512, 342, 568, 430.7),
            cls="pop",
            i=17,
        )
    else:
        s.svg(
            sway(flame(x, t, 416, w), x, 429, 3.2, 1.5 + (i * 7 % 5) * 0.17, i),
            (x - 12, t - 4, x + 12, 430.7),
            cls="grow",
            i=2 + i * 1.2,
        )
for k, (x, m) in enumerate(zip(X, "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split())):
    s.t(x, 444, m, 17, color="#7A7A7A", w=40, cls="fade", i=2 + k * 1.2)
s.t(319, 233, "It’s okay if your biggest achievement<br>this year", 25.5, "h2")
s.t(321, 519, "was simply surviving.", 25.5, "h2", cls="fade", i=20)
s.bn("এ বছর শুধু টিকে থাকাটাই যদি সবচেয়ে বড় অর্জন হয়, তাতেও ক্ষতি নেই।", 24)
s.t(79, 337, "GROWTHBYVISUALS", 13.5, al="left", color=CR, w=150)

# 3 rules --------------------------------------------------------------
s = new("three-rules", 1.72, 388, 348, W, "gbv", N[2])
D = 100
cols = [
    ("Love", "Action", "#F6D976", "#FBE9A6", "#E3BF55", K),
    ("Trust", "Proof", "#5CB9AA", "#86CFC4", "#48A093", "#111"),
    ("Sorry", "Change", "#6C5DD0", "#9489E0", "#5646B4", "#fff"),
]
base = []
WR = []
SW = []
for r, (a, b, cc, lt, dk, tc) in enumerate(cols):
    dy = r * 166.5
    sw = f'<ellipse cx="185" cy="402" rx="88" ry="8" fill="#E9E9E9"/>'
    wr = path(
        f"M188 375C195 420 220 442 250 442C305 440 330 366 378 366C430 366 460 409 560 409C660 409 {700+D} 396 {760+D*2} 402C{830+D*2} 410 {850+D*3} 436 {890+D*3} 435C{960+D*3} 433 {980+D*3} 412 {1050+D*3} 402",
        w=4.5,
    )
    sq = (
        f'<g transform="translate({D*3} 0)"><rect x="910" y="118" width="316" height="298" rx="20" fill="#E3E3E3"/><rect x="902" y="111" width="313" height="293" rx="20" fill="{cc}" stroke="#111" stroke-width="7"/>'
        + path("M922 375V145Q922 128 940 128H1178Q1196 128 1196 145V375", s=dk, w=3)
        + path("M908 382H1209V388Q1209 400 1195 400H920Q908 400 908 388Z", dk, "none", 0)
        + f'<rect x="1014" y="157" width="89" height="152" rx="14" fill="#fff" stroke="#111" stroke-width="6"/><rect x="1026" y="169" width="65" height="61" rx="9" fill="#fff" stroke="#111" stroke-width="5"/><rect x="1026" y="230" width="65" height="67" rx="9" fill="{lt if r else cc}" stroke="#111" stroke-width="5"/>'
        + "".join(
            f'<circle cx="{x}" cy="232" r="9" fill="{lt}" stroke="#111" stroke-width="3.5"/>'
            + path(f"M{x-6} 227L{x+6} 238", w=3.5)
            for x in (937, 1179)
        )
        + "</g>"
    )
    base.append(place("5", sw, 0, dy))
    WR.append(place("5", wr, 0, dy))
    SW.append(place("5", sq, 0, dy))
s.svg(
    path("M369 123C430 117 490 122 549 116C520 123 430 122 374 125", "#E8705C", "#E8705C", 4),
    (362, 110, 556, 130),
    cls="wipe",
    i=3,
)
for r, name in enumerate(("Love", "Trust", "Sorry")):
    s.svg(base[r], label=f"A light bulb called {name}, wired to a wall switch")
for r in range(3):
    q = 6 + r * 13
    dy = r * 166.5
    s.svg(WR[r], (186, 245 + dy, 590, 283 + dy), cls="unwipe", i=q + 3)
    s.svg(
        SW[r],
        (525, 160 + dy, 645, 275 + dy),
        ["Action switch", "Proof switch", "Change switch"][r],
        cls="pop",
        i=q,
    )
for r, (a, b, cc, lt, dk, tc) in enumerate(cols):
    dy = r * 166.5
    q = 6 + r * 13

    def bulb(f, sh):
        return place(
            "5",
            path(
                "M136 290C132 255 73 235 73 180C73 125 120 83 185 83C250 83 298 125 298 180C298 235 238 255 234 290Z",
                f,
                w=6,
            )
            + path("M272 140C290 180 270 215 245 245", s=sh, w=9, x='opacity=".55"')
            + path("M168 288C164 262 166 250 176 246L182 241L187 252L194 247C203 258 204 270 201 288", w=3.5)
            + '<path d="M158 350H212L200 376H170Z" fill="#222" stroke="#111" stroke-width="4"/><rect x="142" y="308" width="86" height="28" fill="#BDBDBD" stroke="#111" stroke-width="5"/><rect x="134" y="290" width="102" height="21" rx="7" fill="#DCDCDC" stroke="#111" stroke-width="5"/><rect x="134" y="332" width="102" height="21" rx="7" fill="#DCDCDC" stroke="#111" stroke-width="5"/>',
            0,
            dy,
        )

    s.svg(bulb("#F1F1F1", "#D5D5D5"), (150, 152 + dy, 234, 258 + dy))
    s.svg(
        pulse(
            f'<defs><radialGradient id="h{r}"><stop offset="0.55" stop-color="{lt}"/><stop offset="1" stop-color="{lt}" stop-opacity="0"/></radialGradient></defs><circle cx="191" cy="{194+dy}" r="62" fill="url(#h{r})"/>',
            0.5,
            2.8,
        )
        + bulb(lt, cc),
        (128, 131 + dy, 254, 258 + dy),
        cls="fade",
        i=q + 10,
    )
    s.t(191, 189 + dy, a, 18.5, w=74)
    s.t(340 + D / 2, 208 + dy, "needs", 18.5, w=80, cls="fade", i=q + 4)
    s.t(483 + D, 246 + dy, b, 19.5, color=tc, w=100, cls="fade", i=q + 1)
s.t(388, 97, "Live by 3 simple rules", 41, "h2")
s.t(483 + D, 314, "GROWTHBYVISUALS", 14.2, color=CR, w=150)
s.bn("ভালোবাসায় চাই কাজ, বিশ্বাসে চাই প্রমাণ, আর সরি বললে চাই পরিবর্তন।", 44)

# 4 fish ----------------------------------------------------------------
s = new("new-water", 2.0, 336, 336, W, "gbv", N[3])
WI = "M118 503C85 540 53 585 53 640C53 770 170 854 295 854C420 854 538 770 538 640C538 585 505 535 470 497C430 510 410 485 370 497C330 512 320 495 270 498C220 508 200 488 160 498Z"


def bowl(n, w1, w2, sand, sd, pl, top, stream):
    c = f'<path d="M430 885H470C530 882 590 888 625 893C580 903 500 906 425 906Z" fill="#D2D2D2"/>'
    c += path(
        "M168 840C158 868 154 880 162 890C200 910 390 910 428 890C436 880 432 860 424 840Z", "#DFEAEA", w=5
    )
    c += path(
        "M158 418V435C120 470 28 540 28 640C28 780 150 865 295 865C440 865 562 780 562 640C562 540 470 470 434 435V418Z",
        "#F4FBFB",
        w=5,
    )
    c += path(
        "M130 492C160 478 200 490 240 480C300 468 330 488 380 480C420 476 440 490 465 492L470 500L120 500Z",
        top,
        w=4.5,
    )
    c += f'<clipPath id="c{n}"><path d="{WI}"/></clipPath><g clip-path="url(#c{n})"><rect x="40" y="480" width="510" height="390" fill="{w1}"/>'
    c += path(
        "M60 760C90 735 110 738 140 730L190 748C220 740 230 755 260 742C300 735 350 745 390 748C430 742 460 752 540 744V870H50Z",
        sand,
        w=5,
    )
    c += f'<rect x="392" y="480" width="170" height="390" fill="{w2}" opacity=".28"/></g>' + path(WI, w=5)
    c += (
        path(
            "M105 757C130 750 140 765 165 765C185 768 180 785 205 785C230 780 240 795 262 788C280 796 290 780 298 786M322 782C350 778 370 786 400 782M440 780L485 776",
            w=4.5,
        )
        + pl
    )
    c += "".join(
        f'<ellipse cx="{x}" cy="{y}" rx="{q}" ry="10" fill="{sd}" stroke="#111" stroke-width="4.5"/>'
        for x, y, q in [
            (155, 742, 15),
            (180, 745, 14),
            (196, 754, 13),
            (416, 772, 16),
            (452, 764, 15),
            (440, 752, 11),
        ]
    )
    c += path(
        "M137 395C137 365 200 349 296 349C392 349 455 365 455 395C455 425 392 440 296 440C200 440 137 425 137 395Z",
        "#F4FBFB",
        w=5,
    )
    c += path("M172 384C205 420 385 420 422 384M203 400C250 380 340 380 390 400", w=4.5) + stream
    return c


dead = "".join(
    path(q, "#8F8E74", w=4.5)
    for q in [
        "M135 735C130 715 128 705 120 706L104 722C104 695 115 680 130 684C145 692 152 715 156 735Z",
        "M150 735C158 700 135 665 142 645L175 636L180 624L199 628L188 668L172 655C165 690 172 710 172 735Z",
        "M170 735C168 700 185 676 205 677C225 680 234 695 233 708C215 700 200 700 195 712C188 722 185 730 185 738Z",
        "M430 750C436 730 435 720 425 716L406 735C402 712 415 704 432 706L442 694L447 750Z",
        "M448 755C452 720 452 690 475 672C500 662 512 680 511 704C495 692 482 695 478 708C468 720 470 740 468 755Z",
    ]
)


def weed(p):
    return path(p, "#4FA897", w=4.5)


live = "".join(
    sway(weed(q), x, 750, 3.5, 4.2, x / 60)
    for x, q in zip(
        (130, 143, 160, 420, 436),
        [
            "M122 718C105 700 78 690 77 668C78 650 100 650 104 668C106 685 125 690 130 705L138 735H122Z",
            "M134 735C130 700 112 680 112 650C105 620 108 600 125 600C142 602 145 615 140 632C152 650 140 665 146 690L150 735Z",
            "M150 735C158 710 152 690 154 672C158 654 180 654 181 672C178 690 170 700 168 735Z",
            "M412 750C414 730 402 715 394 695C392 670 412 664 418 684C420 700 424 720 428 750Z",
            "M428 750C432 720 420 690 430 670C424 640 428 616 448 614C470 616 470 640 462 652C466 680 445 690 448 712C444 730 448 740 444 752Z",
        ],
    )
)
drop = (
    lambda x, y, a, k=1: f'<g transform="translate({x} {y}) rotate({a}) scale({k})">'
    + path("M0 -26C6 -8 17 -2 15 12C12 26 -12 26 -15 12C-17 -2 -4 -8 0 -26Z", "#C6D3DB", w=4.5 / k)
    + "</g>"
)
stream = (
    path("M262 492C275 470 268 440 276 412L306 412C300 440 298 470 296 492Z", "#BCCAD4", w=5)
    + path(
        "M137 408C160 432 220 440 296 440C372 440 432 432 455 408C440 412 420 400 422 384C385 420 205 420 172 384C172 400 150 412 137 408Z",
        "#F4FBFB",
        "none",
        0,
    )
    + path("M137 395C137 425 200 440 296 440C392 440 455 425 455 395M172 384C205 420 385 420 422 384", w=5)
    + path(
        "M284 411C290 360 305 300 330 270C350 255 370 268 367 290C360 330 335 370 320 411Z", "#BCCAD4", w=5
    )
    + path("M228 491C260 498 300 490 336 494", w=4.5)
    + '<ellipse cx="238" cy="460" rx="12" ry="14" fill="#DDE7EC" stroke="#111" stroke-width="4.5" transform="rotate(30 238 460)"/>'
)
s.svg(
    place("6", bowl(1, "#C3CEDB", "#A9B7D0", "#A89786", "#9C8877", dead, "#B4C2D2", "")),
    label="A murky grey fishbowl",
)
s.svg(place("6", stream))
s.svg(
    place(
        "6",
        '<g transform="translate(724 0)">'
        + bowl(2, "#A5DDFC", "#6FC4FA", "#B0772B", "#A2622A", live, "#D5EFFB", "")
        + "".join(
            floaty(f'<ellipse cx="{x}" cy="{y}" rx="{r}" ry="{r*.85}" fill="#fff"/>', 4, -62, d)
            for x, y, r, d in [
                (218, 576, 11, 4.6),
                (229, 606, 7, 3.7),
                (225, 634, 6, 4.1),
                (225, 654, 4, 3.3),
            ]
        )
        + "</g>",
    ),
    label="A clean blue fishbowl",
)
s.svg(
    place(
        "6",
        drop(217, 346, 38) + drop(275, 266, 38, 0.85) + drop(345, 205, 25, 0.62) + drop(434, 306, -42, 1.05),
    ),
    (140, 288, 252, 365),
    cls="splash",
    i=9,
)
s.svg(
    place(
        "6",
        "<g>"
        + sm([f"0 {-9*math.sin(k*math.pi/8):.1f}" for k in range(17)], 3.2, "translate")
        + sway(
            path(
                "M500 100C470 95 440 80 415 80C430 110 445 128 470 130C455 155 448 200 460 205C480 200 500 160 516 130Z",
                "#FBD97C",
                w=5,
            ),
            508,
            114,
            7,
            0.9,
        )
        + path("M535 125C530 140 535 150 542 150C550 148 552 138 556 128Z", "#FBD97C", w=5)
        + path(
            "M500 118C498 100 512 98 522 92C545 80 540 45 555 27L608 38C640 60 640 85 636 100C610 130 560 132 530 128C515 130 502 128 500 118Z",
            "#FB8A12",
            w=5,
        )
        + path("M605 40C635 25 672 32 676 58C676 80 655 92 638 98C615 85 603 62 605 40Z", "#FBD97C", w=5)
        + '<circle cx="631" cy="57" r="4.5" fill="#111"/>'
        + path("M536 90C550 72 570 60 592 56", s="#FFE08A", w=5)
        + path(
            "M600 98C590 125 590 150 604 153C622 152 624 125 618 100C614 94 604 94 600 98Z", "#FBD97C", w=5
        )
        + "</g>",
    ),
    (220, 216, 338, 308),
    "A goldfish leaping out of the murky bowl towards the clean one",
    cls="leap",
    i=6,
)
s.t(337, 114, "You cannot heal in the same<br>environment that made you sick.", 28.5, "h2", lh=1.17)
s.t(451, 183, "GROWTHBYVISUALS", 16.5, color=CR, w=180)
s.bn("যে পরিবেশ আপনাকে অসুস্থ করেছে, সেখানে থেকে সুস্থ হওয়া যায় না।", 18)

# 5 let go ----------------------------------------------------------------
s = new("let-go", 1.5882, 336.5, 340, "#62AFFE", "heavy", N[4])
NV = "#1F4A6E"
s.svg(
    bob(
        '<path d="M-500 -80H1200V165C1100 178 1010 160 945 160C860 150 780 178 680 173C540 168 430 134 310 134C200 134 100 156 0 160C-90 164 -180 178 -270 160C-350 146 -430 160 -500 166Z" fill="#C5E3FF"/>',
        22,
        2,
        7,
    ),
    label="Under the surface of the sea",
)
stone = path(
    "M185 628C240 632 300 605 345 632L358 665C395 700 380 735 345 760C335 790 325 830 300 842L250 858L240 878C205 880 185 855 160 838L120 826C95 790 70 750 47 712C50 675 80 660 100 632C125 620 155 628 185 628Z",
    "#577589",
    NV,
    8,
)
rope = path("M188 625C178 670 210 690 206 730C202 780 170 840 238 872", s=NV, w=8)
dots = lambda x, ys: "".join(path(f"M{x} {a}V{b}", s=NV, w=9) for a, b in ys)
s.svg(
    sway(
        place(
            "7",
            path(
                "M275 457C268 490 235 485 222 512C185 545 200 570 200 590C200 605 190 612 188 625", s=NV, w=8
            )
            + stone
            + rope
            + path(
                "M118 240L145 238C150 270 142 300 140 332L118 330C125 300 115 270 118 240Z", "#13BCC8", NV, 7
            )
            + path(
                "M190 380C200 360 196 340 200 322C206 316 216 320 217 330C216 360 212 385 206 400Z",
                "#13BCC8",
                NV,
                7,
            )
            + path(
                "M64 240L88 236C100 300 130 350 192 382L215 400L200 440L222 512L208 516C200 480 190 450 172 440C110 420 85 370 88 330C82 300 74 270 64 240Z",
                "#13BCC8",
                NV,
                7,
            )
            + path(
                "M62 246C62 230 75 214 88 214C94 222 84 240 78 248ZM114 252C112 236 130 230 146 234C150 244 130 254 114 252Z",
                "#D9EAF5",
                NV,
                6,
            )
            + f'<circle cx="221" cy="423" r="29" fill="#D6E8FF" stroke="{NV}" stroke-width="8"/><circle cx="219" cy="516" r="10" fill="#D9EAF5" stroke="{NV}" stroke-width="7"/>',
        ),
        195,
        205,
        2.6,
        4.5,
    )
    + place(
        "7",
        floaty(
            f'<circle cx="257" cy="296" r="9" fill="none" stroke="{NV}" stroke-width="7"/><circle cx="246" cy="347" r="7" fill="none" stroke="{NV}" stroke-width="6"/><circle cx="232" cy="378" r="4" fill="{NV}"/>',
            6,
            -60,
            2.8,
        )
        + floaty(
            dots(56, [(134, 140), (164, 167), (200, 200), (221, 221)])
            + dots(219, [(182, 182), (206, 212), (237, 240), (272, 272), (294, 294)]),
            0,
            -22,
            2.4,
        ),
    ),
    (108, 125, 275, 462),
    "A diver holding a rope tied to a heavy rock is dragged down head first",
    cls="sink",
    i=2,
)
s.svg(
    (
        place(
            "7",
            rope + stone + rope + path("M210 628C180 600 225 560 215 520C205 490 195 480 197 452", s=NV, w=8),
            289,
            168,
        )
        if 0
        else bob(
            place(
                "7",
                rope
                + stone
                + rope
                + path("M210 628C180 600 225 560 215 520C205 490 195 480 197 452", s=NV, w=8),
                289,
                168,
            ),
            1,
            5,
            5,
        )
    ),
    (405, 430, 555, 635),
    "The same rock sinks away alone",
    cls="sink slow",
    i=17,
)
s.svg(
    bob(
        place(
            "7",
            path("M965 230L985 285L1000 290L996 302L978 300C965 280 955 260 950 240Z", "#13BCC8", NV, 7)
            + path(
                "M880 118C910 122 940 125 970 130C988 150 984 200 965 235C955 260 950 285 945 312L928 306C930 270 940 220 942 180C920 195 895 196 885 194L883 182C905 178 925 165 938 146C915 134 895 134 878 132Z",
                "#13BCC8",
                NV,
                7,
            )
            + path(
                "M846 124C850 114 866 114 878 118V132C864 134 848 132 846 124ZM864 190C868 180 878 180 888 182L886 196C876 200 864 198 864 190ZM916 334C918 318 930 306 944 312C944 324 930 334 916 334ZM980 300C985 290 996 286 1002 292C1002 302 992 308 980 304Z",
                "#D9EAF5",
                NV,
                6,
            )
            + dots(819, [(146, 146), (162, 182), (207, 207)])
            + dots(854, [(211, 211), (235, 236)])
            + dots(920, [(280, 280), (355, 364), (387, 387), (430, 430), (458, 474), (507, 510)])
            + dots(1004, [(200, 203), (226, 232), (325, 341), (374, 378)])
            + path(
                "M848 142L868 144M890 206L918 200M992 152L994 176M984 234L990 256M956 296L952 322", s=NV, w=6
            )
            + '<path d="M868 108C890 116 900 96 912 112C925 120 940 112 960 122C985 116 1000 128 1028 126L1028 144C1000 140 980 142 960 134C930 130 900 126 868 118Z" fill="#fff"/>'
            + "".join(
                f'<circle cx="{x}" cy="{y}" r="{r}" fill="#8EC6FA" stroke="#fff" stroke-width="3"/>'
                for x, y, r in [(907, 72, 9), (1012, 90, 9), (884, 86, 6), (1040, 104, 6), (860, 90, 5)]
            )
            + '<circle cx="959" cy="91" r="32" fill="#fff" stroke="#2B3338" stroke-width="8"/>',
        ),
        0,
        3.5,
        2.6,
    ),
    (420, 120, 520, 314),
    "After letting go, the person floats up and breathes at the surface",
    cls="rise",
    i=13,
)
s.t(195, 473, "SOMETIMES...", 29.5, "h2", i=8, cls="halo fade", color="#2B2F33", w=260)
s.t(
    478,
    335,
    "...IT’S BETTER<br>TO LET GO",
    29.5,
    "h2",
    i=20,
    cls="halo fade",
    color="#2B2F33",
    w=280,
    lh=1.05,
)
s.t(
    590,
    164,
    "milanicreative.art",
    17,
    color=NV,
    w=170,
    x2="transform:rotate(3deg);font-weight:500",
    font="'Gaegu', cursive",
)
s.bn("কখনো কখনো ছেড়ে দেওয়াই ভালো।", 28, "#0E2A44")

# 6 responsibility -----------------------------------------------------------
s = new("responsibility", 1.5882, 330, 340, "#FEFEEC", "brush", N[5])
wc = (
    lambda n, b, q: f'<filter id="{n}" x="-10%" y="-10%" width="120%" height="120%"><feTurbulence type="fractalNoise" baseFrequency=".018" numOctaves="4" seed="{q}"/><feDisplacementMap in="SourceGraphic" scale="26" xChannelSelector="R" yChannelSelector="G"/><feGaussianBlur stdDeviation="{b}"/></filter>'
)
s.svg(
    "<defs>"
    + wc("a", 1.6, 3)
    + '</defs><g filter="url(#a)"><path d="M40 -80H560V90C480 160 420 230 330 250C230 270 90 280 60 245C35 200 40 60 40 -80Z" fill="#ECEAD6"/><path d="M60 150C130 120 230 160 330 150C400 150 470 100 540 110C480 180 400 215 300 225C200 240 90 250 62 230Z" fill="#E3E1CB" opacity=".7"/><path d="M40 -80H330C260 20 150 30 120 90C100 140 90 200 60 220C35 180 40 60 40 -80Z" fill="#C9C7B4" opacity=".6"/><path d="M400 -80H545C540 15 450 20 400 -80Z" fill="#DAD8C6" opacity=".7"/><path d="M470 235C510 225 530 190 540 165C545 200 520 240 480 250Z" fill="#D3D1BE"/></g>',
    label="A grey watercolour wash",
)
s.svg(
    "<defs>"
    + wc("b", 1.2, 8)
    + '</defs><g filter="url(#b)"><path d="M125 268H425V290C380 308 170 312 135 300Z" fill="#BDEFA2"/></g>'
)
s.svg(
    "<defs>"
    + wc("d", 1.2, 8)
    + '</defs><g filter="url(#d)"><path d="M60 480C90 445 150 470 220 465C330 455 430 500 560 450C640 420 640 520 625 600C610 660 520 660 440 655H90C55 620 50 540 60 480Z" fill="#F6CBE4"/><path d="M62 480C90 450 118 500 115 560C120 610 110 640 85 645C60 600 52 540 62 480Z" fill="#EFB0D3" opacity=".7"/><path d="M330 545C400 520 470 560 560 530C590 560 560 600 500 590C430 600 360 600 330 545Z" fill="#F0B6D8" opacity=".6"/><path d="M100 655C180 640 380 645 420 662V690H95Z" fill="#8FDB84"/></g>',
    label="A pink watercolour wash",
)
grass = lambda x0, x1, y, h, q: "".join(
    path(
        f"M{x:.0f} {y+random.uniform(-3,3):.1f}l{random.uniform(-4,5):.1f} {h*random.uniform(.7,1.1):.1f}",
        w=1.3,
    )
    for x in range(x0, x1, q)
)
random.seed(5)


def daisy(cx, cy, face):
    return (
        "".join(
            f'<g transform="translate({cx} {cy}) rotate({a+random.uniform(-6,6):.0f})">'
            + path(f"M-2 -7C-7 -18 -4 -{25+random.uniform(-2,3):.0f} 0 -26C5 -25 6 -16 2 -7Z", "#fff", w=1.3)
            + "</g>"
            for a in range(0, 360, 33)
        )
        + f'<circle cx="{cx}" cy="{cy}" r="8.5" fill="#F7C531" stroke="#111" stroke-width="1.1"/>'
        + face
    )


top = place(
    "8a",
    path("M335 545L312 630C400 690 640 690 737 652L718 545Z", "#C9A15F", "none", 0)
    + path("M335 560L318 630L400 660L420 590Z", "#D99C4A", "none", 0, 'opacity=".55"')
    + path("M335 545L312 632M718 545L737 652", w=3.4)
    + path(
        "M336 540C340 505 440 492 545 493C640 495 718 520 718 545C715 570 600 578 500 573C400 568 335 560 336 540Z",
        "#D9B77C",
        w=3.4,
    )
    + path(
        "M380 540C385 515 460 500 540 500C620 502 668 520 668 538C665 560 560 566 480 562C420 560 380 555 380 540M412 535C420 512 500 504 560 508C620 514 640 535 620 543C580 556 470 556 430 548C410 544 408 540 412 535M572 528C560 520 550 516 520 514C495 512 490 525 510 528C530 532 550 530 572 528",
        w=3,
    )
    + path(
        "M543 594C545 610 560 612 563 596M632 594C634 612 648 610 650 596M586 641C590 624 612 624 615 641",
        w=3.4,
    ),
)
s.svg(
    top + grass(122, 418, 276, 14, 9),
    (115, 195, 425, 305),
    "A cut-down tree stump with a sad face",
    cls="fade",
    i=1,
)
s.svg(
    sway(
        path("M376 214C378 240 376 262 372 283", w=1.6)
        + path(
            "M375 256C365 246 362 254 365 259C370 264 375 260 375 256ZM376 257C382 246 392 250 388 256C384 262 378 262 376 257Z",
            "#5E9A54",
            w=1.3,
        )
        + daisy(
            373,
            208,
            '<g fill="#111"><circle cx="370" cy="206" r="1.1"/><circle cx="376" cy="205" r="1.1"/></g>'
            + path("M370 212Q373 209 376 211", w=1.1),
        ),
        372,
        283,
        4,
        3.4,
    ),
    (335, 172, 412, 288),
    "A daisy",
    cls="grow",
    i=3,
)
s.svg(
    place(
        "8a",
        path(
            "M262 285C235 240 235 160 250 120C275 70 420 48 600 42C780 42 1000 75 1165 122C1215 140 1215 180 1208 230C1200 300 1185 345 1160 347C1110 348 1060 345 1025 345C1010 380 985 425 930 418C965 405 995 370 997 326C780 310 500 285 325 290C290 288 275 290 262 285Z",
            "#FEFEF6",
            w=3.6,
        ),
    ),
    (125, 12, 545, 180),
    "Speech bubble of the daisy",
    cls="pop",
    i=7,
)
s.svg(
    place(
        "8a",
        path(
            "M155 388C200 380 250 382 290 395C305 400 302 440 298 480L270 488C272 505 285 520 302 521C280 527 262 515 262 489C220 492 180 490 152 484C143 450 143 415 155 388Z",
            "#FEFEF6",
            w=3.6,
        ),
    ),
    (86, 156, 160, 221),
    "Speech bubble of the stump",
    cls="pop",
    i=12,
)
random.seed(11)


def leaf(x, y, a, L=26, col="#7CC46B"):
    return (
        f'<g transform="translate({x} {y}) rotate({a})">'
        + path(
            f"M0 0C-{L*.36:.0f} -{L*.35:.0f} -{L*.3:.0f} -{L*.85:.0f} 0 -{L}C{L*.32:.0f} -{L*.8:.0f} {L*.34:.0f} -{L*.3:.0f} 0 0Z",
            col,
            w=1.4,
        )
        + "</g>"
    )


cl = ["#7CC46B", "#58B58A", "#9CCB3F", "#6FBF73"]
lv = ""
for x, y, a in [
    (172, 385, -25),
    (176, 384, 8),
    (168, 388, -70),
    (180, 384, 45),
    (160, 372, -15),
    (210, 365, 20),
    (222, 362, 50),
    (205, 372, -40),
    (214, 356, -10),
    (230, 358, 75),
    (302, 362, 5),
    (306, 362, 50),
    (300, 366, -50),
    (312, 372, 95),
    (140, 410, -15),
    (148, 418, 40),
    (135, 420, -60),
    (150, 436, 70),
    (118, 440, -60),
    (112, 434, -85),
    (124, 446, -140),
    (130, 450, 160),
    (180, 440, -30),
    (190, 446, -70),
    (214, 424, 15),
    (238, 430, -40),
    (246, 436, 30),
    (282, 412, 60),
    (278, 418, 95),
    (272, 404, -55),
    (312, 436, 20),
    (318, 438, 55),
    (306, 442, -15),
    (322, 442, 90),
    (268, 452, -10),
    (274, 456, 50),
    (212, 470, -20),
    (222, 476, -50),
    (196, 464, 200),
    (290, 392, 70),
    (286, 398, -60),
]:
    lv += sway(
        leaf(x, y, a, random.uniform(21, 29), random.choice(cl)),
        x,
        y,
        7,
        random.uniform(2.6, 4),
        random.uniform(0, 6),
    )
s.svg(
    "<defs>"
    + wc("e", 1.2, 4)
    + '</defs><g filter="url(#e)"><path d="M100 395C130 372 155 400 190 392C215 380 200 350 240 344C270 338 300 350 322 340C345 350 338 380 330 400C345 420 325 445 300 440C280 435 270 450 245 442C215 445 210 480 185 490C150 500 125 490 112 470C90 450 95 420 100 395Z" fill="#CDE77C"/><path d="M185 385C205 370 235 380 250 400C245 425 210 430 195 415Z" fill="#A9D44E" opacity=".8"/><path d="M285 395C310 380 330 395 326 420C310 435 288 425 285 395Z" fill="#8FD29B" opacity=".7"/><path d="M170 350C190 340 210 352 200 372C185 380 168 370 170 350Z" fill="#8FD8B4" opacity=".7"/><path d="M125 480C140 470 170 478 175 490C160 502 135 500 125 480Z" fill="#A9D44E" opacity=".7"/><path d="M100 395C130 380 150 400 145 440C140 480 110 470 98 450Z" fill="#93C93D"/></g>'
    + place(
        "8b",
        path(
            "M438 655L440 440C420 400 370 360 300 345C260 338 220 335 205 320L215 290C290 295 350 310 440 355C400 290 340 210 312 150L340 145L372 185L420 110L440 95L445 110L385 190C410 230 440 270 480 310L520 310C550 240 590 180 625 110L645 112C620 190 570 260 545 330C580 330 630 305 670 285L680 295C620 330 540 380 525 440L522 655Z",
            "#F2C4A2",
            "none",
            0,
        )
        + path(
            "M438 655L440 440C420 400 370 360 300 345C260 338 220 335 205 325M215 290C290 295 350 310 452 348C400 290 340 210 312 150M372 185L340 145M372 185L425 110M385 190L445 110M385 190C410 230 440 270 480 310L520 322M524 300C550 240 590 180 625 110M645 112C620 190 575 260 545 340L600 318L670 285M680 295C620 330 540 380 525 440L522 655M270 300L235 200M487 300L485 190",
            w=3.4,
        )
        + path(
            "M473 387C476 402 490 402 492 388M512 385C514 400 528 400 529 386M486 418C490 436 508 436 510 417",
            w=3.4,
        ),
    )
    + lv,
    (85, 322, 350, 600),
    "A new tree with a calm, smiling face growing out of the same stump",
    cls="grow slow",
    i=17,
)
s.svg(
    place(
        "8b",
        path("M290 660L275 800C400 830 600 830 705 790L678 670Z", "#8A6336", "none", 0)
        + path("M300 690L290 790L420 810L440 700Z", "#6E4B25", "none", 0, 'opacity=".45"')
        + path("M290 655L275 800M676 668C685 720 690 760 706 792", w=3.4)
        + path(
            "M480 625C360 625 290 635 290 658C300 680 400 690 490 688C600 688 676 680 676 660C670 635 600 625 480 625Z",
            "#A5794A",
            w=3.4,
        )
        + path(
            "M437 640C380 642 335 648 332 656C350 668 420 668 480 668C560 668 612 664 614 655C610 646 570 642 523 642M437 655H540",
            w=3,
        ),
    )
    + grass(110, 460, 652, 15, 9),
    (100, 575, 470, 680),
    "The stump in fresh grass",
    cls="fade",
    i=14,
)
s.svg(
    sway(
        path("M393 612C392 635 386 650 383 668", w=1.6)
        + path("M385 655C376 644 372 650 376 656ZM387 652C392 640 402 642 398 650Z", "#5E9A54", w=1.3)
        + daisy(
            388,
            594,
            '<g fill="#111"><circle cx="385" cy="592" r="1.1"/><circle cx="391" cy="592" r="1.1"/></g>'
            + path("M384.500 596Q388 600 391.500 596", w=1.1),
        ),
        383,
        668,
        4,
        3.1,
    ),
    (350, 560, 428, 672),
    "A smiling daisy",
    cls="grow",
    i=20,
)
s.o[-1], s.o[-2], s.o[-3] = s.o[-1], s.o[-3], s.o[-2]
s.svg(
    place(
        "8b",
        path(
            "M750 160C755 90 780 72 830 70C960 65 1100 65 1230 73C1290 85 1305 110 1303 160L1295 325C1340 345 1355 360 1353 400C1345 460 1320 480 1260 478C1080 470 900 463 712 465C708 500 680 525 640 522C625 515 615 500 616 490C650 510 685 500 688 466L645 460C630 430 625 380 640 345C660 335 700 335 745 332C748 270 745 220 750 160Z",
            "#FEFEF6",
            w=3.6,
        ),
    ),
    (290, 342, 610, 545),
    "Speech bubble of the tree",
    cls="pop",
    i=27,
)
s.svg(
    place(
        "8b",
        path(
            "M968 605C1010 600 1080 602 1120 610C1128 640 1122 690 1112 722C1070 738 1010 738 968 728L960 690C950 692 938 690 928 685C942 682 955 672 960 655Z",
            "#FEFEF6",
            w=3.6,
        ),
    ),
    (420, 565, 515, 632),
    "Speech bubble of the daisy",
    cls="pop",
    i=34,
)
s.t(341, 51, "WHAT HAPPENED To <i>you</i>", 28, "h2", w=420, x2="transform:rotate(3deg)", cls="fade", i=8)
s.t(331, 92, "WASN’T <i>your</i> FAuLT.", 37, "h2", w=420, x2="transform:rotate(4deg)", cls="fade", i=9)
s.t(123, 184, "NO.", 25, w=60, cls="fade", i=13)
s.t(460, 373, "BuT HOW I", 28, "h2", w=260, cls="fade", i=28)
s.t(466, 411, "DEAL WITH IT", 28, "h2", w=260, cls="fade", i=29)
s.t(455, 448, "<u>IS</u> <i>my</i>", 28, "h2", w=260, cls="fade", i=30)
s.t(450, 486, "RESPONSIBILITy.", 29.5, "h2", w=300, cls="fade", i=31)
s.t(469, 595, "NICE<br>JOB.", 17.5, w=70, lh=1.1, cls="fade", i=35)
s.svg(
    '<path d="M411 641L537 645L535 667L409 663Z" fill="#FBF1E2" stroke="#D9CDBB" stroke-width=".8"/>',
    (405, 637, 541, 671),
)
s.t(473, 654, "@ReveLaTorI", 16, w=130)
s.bn("যা ঘটেছে তাতে আমার দোষ নেই, তবে সেটা সামলানোর দায়িত্ব আমার।", 38)

# 7 try ------------------------------------------------------------------------
s = new("try", 2.5, 338, 338, W, "mono", N[6])
s.svg(
    path("M180 372H188C222 372 198 262 240 261M188 372C222 372 200 482 240 483", w=1.9),
    (177, 257, 243, 487),
    "If you branches into two paths: try, and don’t try",
    cls="wipe",
    i=3,
)
s.svg(
    path("M317 259H322C352 259 326 194 362 194M322 259C352 259 328 322 362 323", w=1.9),
    (314, 190, 365, 327),
    "Try branches into two results",
    cls="wipe",
    i=13,
)
s.svg(
    path("M340 482.500H373", w=1.9), (337, 479, 376, 486), "Don’t try leads to one result", cls="wipe", i=26
)
F = 20.2
s.t(86, 370, "If you", F, "h2", al="left", w=110, cls="fade", i=0)
s.t(263, 257, "try", F, "h2", al="left", w=60, cls="fade", i=10)
s.t(391, 178, "either you<br>succeed", F, al="left", w=160, lh=1.42, cls="rise2", i=20)
s.t(391, 311, "or you<br>learn", F, al="left", w=160, lh=1.42, cls="rise2", i=23)
s.t(264, 467, "don’t<br>try", F, "h2", al="left", w=80, lh=1.42, cls="fade", i=11)
s.t(396, 467, "you wonder “what<br>if” forever", F, al="left", w=230, lh=1.42, cls="rise2", i=33)
s.bn("চেষ্টা করলে হয় সফল হবেন, নয়তো শিখবেন। না করলে সারাজীবন ভাববেন, “যদি করতাম!”", 39)

# 8 bridge ----------------------------------------------------------------------
s = new("ugly-action", 1.56, 324, 357, W, "gbv", N[7])
cliff = path(
    "M24 210L185 197L350 206L380 219L403 303L300 396L282 490L205 553L148 605L52 641Z", "#D3D3D3", "none", 0
) + path(
    "M24 210L185 197L350 206L380 219L403 303L300 396L282 490L205 553L148 605L52 641M24 263L130 272L290 257L380 219M137 273C135 310 138 340 148 354C190 358 225 350 258 334L290 257M148 354C165 400 168 440 155 466L92 514L36 490M130 486L205 553M214 350L288 444M403 303C330 295 260 320 246 386",
    w=5,
)
C2 = lambda dy: place("10", cliff, 0, dy) + place(
    "10", f'<g transform="translate(1372 0) scale(-1 1)">{cliff}</g>', 0, dy
)
wood = "#CF9650"
pl = [
    (385, 193, 215),
    (442, 226, 252),
    (511, 229, 257),
    (578, 268, 298),
    (647, 257, 287),
    (714, 273, 302),
    (785, 251, 281),
    (855, 245, 275),
    (924, 207, 234),
    (992, 202, 229),
]
BR = [path(f"M{a[0]} {a[1]}L{b[0]} {b[1]}V{b[2]}L{a[0]} {a[2]}Z", wood, w=7) for a, b in zip(pl, pl[1:])]
s.svg(C2(0), label="Two cliffs with a gap between them")
s.svg(place("10", path("M382 124C560 200 800 200 985 124", w=5)), (200, 130, 445, 170), cls="wipe", i=4)
for k, ((a, b), q) in enumerate(zip(zip(pl, pl[1:]), BR)):
    s.svg(
        place("10", q),
        (
            60 + a[0] / 2.6 - 3,
            90 + min(a[1], b[1]) / 2.6 - 3,
            60 + b[0] / 2.6 + 3,
            90 + max(a[2], b[2]) / 2.6 + 3,
        ),
        cls="plank",
        i=6 + k * 2,
    )
s.svg(
    place(
        "10",
        path("M355 76H372L384 212L370 214Z", "#B87A5E", w=6)
        + path("M1002 52L1018 55L992 205L978 203Z", "#B87A5E", w=6),
    ),
    (190, 100, 460, 175),
    "A crooked but complete rope bridge",
    cls="fade",
    i=2,
)
s.svg(
    place(
        "10",
        path(
            "M945 158C938 175 944 185 936 200L930 201M962 156C972 170 966 185 970 199L978 200M962 110C975 118 982 112 990 114",
            w=4,
        )
        + path("M939 98C939 82 964 82 964 98V148C964 162 939 162 939 148Z", "#5CB9AA", w=4)
        + path("M940 118C955 126 970 126 988 122", w=4)
        + '<circle cx="959" cy="63" r="15" fill="#fff" stroke="#111" stroke-width="5"/>',
    ),
    (414, 105, 444, 170),
    "A person who has crossed it",
    cls="walk",
    i=24,
)
feet = [
    (400, 193),
    (470, 222),
    (545, 245),
    (612, 264),
    (680, 262),
    (748, 264),
    (818, 249),
    (890, 226),
    (953, 200),
]
WALK = "".join(
    f"{round(100*k/8)}% {{ opacity: {0 if k==0 else 1}; transform: translate({(x-953)/2.6*s.sc:.0f}px, {(y-200)/2.6*s.sc:.0f}px); }} "
    for k, (x, y) in enumerate(feet)
)
arch = lambda x: 0
s.svg(
    place(
        "10b",
        path("M268 378C340 290 440 190 610 163", w=6)
        + path("M378 162V262M444 162V217M516 162V186M323 272V312", w=6),
    ),
    (165, 505, 320, 602),
    cls="wipe",
    i=22,
)
s.svg(C2(330.5), label="The same two cliffs again")
s.o[-1], s.o[-2] = s.o[-2], s.o[-1]
s.svg(place("10b", path("M322 145L352 134V162Z", wood, w=5)), (190, 492, 210, 510), cls="plank", i=12)
for k in range(6):
    s.svg(
        place(
            "10b",
            f'<rect x="{355+k*57}" y="134" width="55" height="28" rx="4" fill="{wood}" stroke="#111" stroke-width="7"/>',
        ),
        (60 + (355 + k * 57) / 2.4 - 2, 493, 60 + (410 + k * 57) / 2.4 + 2, 510),
        cls="plank",
        i=13 + k * 2,
    )
s.svg(
    place(
        "10b",
        path(
            "M697 134V71H328C300 72 300 38 320 38C336 40 334 60 320 56M355 71V134M470 71V134M585 71V134", w=7
        ),
    ),
    (184, 452, 354, 500),
    "A beautiful bridge left half built",
    cls="wipe",
    i=25,
)
s.svg(
    place(
        "10b",
        path("M108 118L98 154L88 157M124 118L136 148L146 149", w=4)
        + path("M124 152L162 172V181", w=4)
        + sway(path("M130 152L188 170L193 161", w=4), 130, 152, 5, 1.1)
        + path("M109 114C112 108 120 108 124 116L134 146C136 158 118 160 115 150Z", "#E07A66", w=4)
        + sway(
            '<circle cx="115" cy="98" r="11" fill="#fff" stroke="#111" stroke-width="4.5"/>', 117, 112, 9, 3.4
        ),
    ),
    (92, 472, 144, 518),
    "A person sitting and waiting beside the gap",
    cls="fade",
    i=30,
)
s.t(324, 66, "Ugly action..", 29, "h2")
s.t(323, 412, "..beats unfinished perfection", 29, "h2", cls="fade", i=10)
s.t(324, 239, "GROWTHBYVISUALS", 17.5, color=CR, w=200)
s.bn("অগোছালো কাজও অসমাপ্ত নিখুঁত কাজের চেয়ে ভালো।", 44)

# 9 pencil -------------------------------------------------------------------------
s = new("start-now", 2.75, 322, 334, W, "ozo", N[8])
pen = (
    path("M72 566C60 560 40 562 34 578C26 590 28 610 32 622C40 636 58 634 72 634Z", "#EE7089", w=4.5)
    + path("M52 576L56 584M44 600L50 602M56 614L52 622", w=5)
    + path("M122 565H470L522 588L512 610L476 634H122Z", "#FBDc8E", w=4.5)
    + path("M122 587H470L462 600L470 613H122Z", "#F5C35A", "none", 0)
    + path(
        "M470 563C466 572 480 580 466 588C480 596 480 604 466 612C480 620 468 628 474 636L520 610L526 590Z",
        "#F3CDB9",
        w=4.5,
    )
    + path("M122 587H466M122 613H466", w=4)
    + path("M122 565H472M122 635H474", w=5)
    + path("M524 588C535 586 548 596 551 606L516 609Z", "#777", w=4.5)
    + path("M484 586L496 584M482 606L498 602M506 596L510 600", w=5)
    + path(
        "M74 562C68 585 68 615 74 638C90 642 110 640 124 636C130 610 130 585 122 562C105 558 90 558 74 562Z",
        "#333",
        w=4.5,
    )
    + path(
        "M84 564C78 590 80 615 84 636M96 562C90 590 92 615 96 638M108 562C104 590 104 615 110 636",
        s="#CFCFCF",
        w=2.5,
    )
    + path("M218 566L232 574L238 566M408 566L424 576M175 626L192 632M366 632L380 622", w=6)
)
s.svg(place("11", pen), (115, 350, 298, 388), "A worn pencil lying unused", cls="roll", i=2)
s.svg(
    path("M389 383C420 384 456 382 456 372C456 362 412 372 412 361C414 350 445 353 463 350", w=1.9),
    (386, 345, 466, 387),
    "A line the pencil has started to draw",
    cls="ink",
    i=14,
)
s.svg(
    f'<g transform="translate(461 351) rotate(107) translate(-293.500 -372)">{place("11",pen)}</g>',
    (452, 178, 528, 355),
    "The same worn pencil, standing up and writing",
    cls="write",
    i=14,
)
WRITE = "".join(
    f"{p}% {{ transform: translate({x*s.sc:.0f}px, {y*s.sc:.0f}px); }} "
    for p, x, y in [
        (0, -74, 33),
        (22, -10, 30),
        (34, -7, 22),
        (48, -20, 16),
        (62, -51, 11),
        (74, -42, 3),
        (100, 0, 0),
    ]
)
s.t(207, 416, "“I NEED<br>BETTER<br>TOOLS”", 21.5, "h2", cls="sp fade", i=5, w=190, lh=1.2)
s.t(455, 416, "“I’LL START<br>WITH WHAT<br>I HAVE”", 21.5, "h2", cls="sp fade", i=18, w=220, lh=1.2)
s.bn("“আরও ভালো জিনিস লাগবে” না বলে বলুন, “যা আছে তা দিয়েই শুরু করব”।", 36)

# 10 single line ----------------------------------------------------------------------
s = new("single-line", 1.5882, 340, 335, "#F23A58", "marker", N[9])
Y = "#FCF3B4"
box = (
    lambda d: f'<g transform="translate({d} 0)">'
    + path("M17 48L72 27L580 24L636 46L635 625L25 629Z", "#fff", w=4.5)
    + path("M17 48L72 27L580 24L636 46C400 52 200 46 17 48Z", "#CFCFCF", w=4.5)
    + "</g>"
)
man = path(
    "M320 240C300 240 288 255 288 278C278 280 278 298 290 300C296 308 296 318 293 328C265 340 255 380 255 410C256 435 264 455 273 463L279 463C282 500 284 540 283 570L286 770C275 768 266 772 268 785C275 795 282 808 298 808C310 806 314 795 314 780L332 585L343 775C340 795 345 818 362 818C375 818 385 800 391 790C392 780 380 774 371 778L381 560L384 468C394 455 397 430 396 405C394 365 380 335 345 325C342 315 344 308 350 302C360 298 360 282 352 278C352 255 342 240 320 240Z",
    Y,
    w=4,
) + path("M277 372C279 410 280 440 279 465M371 372C374 400 382 440 384 468M313 576L354 574", w=4)
kn0 = (
    path("M1040 612L1016 685L994 684C988 692 996 697 1006 697C1015 706 1030 710 1037 700L1088 622Z", Y, w=4)
    + path(
        "M1082 620C1062 660 1060 705 1075 716L1108 735L1112 780L1120 784L1126 778L1133 782L1142 775L1138 712L1118 690L1178 610L1140 600Z",
        Y,
        w=4,
    )
    + path("M1122 690L1097 686M1138 712C1130 698 1110 698 1108 714", w=4)
)
arm = (
    path("M898 516L945 542L932 570L880 541Z", Y, w=4)
    + path("M895 515C885 500 865 505 867 520C858 530 865 546 882 541C895 535 900 525 895 515Z", Y, w=4)
    + path("M880 512L889 493L897 496L888 517Z", "#fff", w=3.5)
)
kn = (
    path(
        "M1050 422C1075 418 1090 430 1105 448C1140 490 1180 550 1180 600C1178 622 1168 630 1150 632C1080 630 1020 612 978 595C984 640 990 680 988 722L930 712C918 705 922 690 932 684L952 690C945 650 932 600 932 565C932 540 948 530 962 527L1000 452C975 440 972 410 974 395C978 370 1000 362 1015 364C1045 368 1058 395 1056 420Z",
        Y,
        w=4,
    )
    + path("M1030 511L1017 528C1040 530 1050 536 1068 543C1050 538 1036 526 1030 511Z", "#fff", w=3.5)
    + path(
        "M1000 452C1010 440 1020 433 1032 431M1048 488L1016 528M962 527C1000 524 1040 530 1068 543M994 410C1006 408 1012 420 1006 431",
        w=4,
    )
)
s.svg(place("12", box(0) + man), label="A person only stands in front of a blank white block")
s.svg(place("12", box(693)), label="Another blank white block")
s.svg(
    place(
        "12",
        path("M769 540C785 540 780 552 800 554C812 560 825 548 838 552C850 554 862 548 866 538", w=6)
        + path("M796 509C805 512 808 502 814 506C818 510 822 510 826 510", w=5),
    ),
    (373, 370, 415, 398),
    "The first drawn lines",
    cls="wipe slow",
    i=6,
)
s.svg(place("12", sway(arm, 940, 556, 4, 1.6)), (405, 362, 450, 408), cls="fade", i=0)
s.svg(place("12", kn0 + kn), (425, 315, 540, 485), "A person kneeling to draw", cls="fade", i=0)
s.t(341, 84, "a person who draws a single line", 35, "h2", w=660, cls="wide wipe", i=1)
s.t(341, 569, "is more likely to draw another line", 35, "h2", w=660, cls="wide wipe", i=16)
s.bn("যে একটা দাগ টানে, তার আরেকটা দাগ টানার সম্ভাবনা বেশি।", 25)

# 11 circles ----------------------------------------------------------------------------
s = new("attempts", 1.53, 341, 344, W, "gbv", N[10])
random.seed(21)
stops = [
    (0, (222, 104, 80)),
    (3, (229, 137, 118)),
    (5.4, (240, 184, 166)),
    (6, (203, 203, 203)),
    (7, (203, 203, 203)),
    (8, (178, 216, 220)),
    (10, (134, 196, 198)),
    (13, (78, 168, 168)),
]


def col(r):
    for (a, p), (b, q) in zip(stops, stops[1:]):
        if a <= r <= b:
            k = (r - a) / (b - a)
            return "#%02X%02X%02X" % tuple(round(x + (y - x) * k) for x, y in zip(p, q))


c = ""
for r in range(14):
    c = ""
    am = max(0, (1 - r / 11)) ** 1.3
    w = 2.9 - 1.4 * r / 6 if r < 6 else (1.6 if r < 9 else 1.6 + (r - 8) * 0.3)
    for k in range(12):
        cx, cy = 125 + 39.4 * k, 96 + 37.7 * r
        n = 9
        ph = random.uniform(0, 6.28)
        gap = 0
        if random.random() < am * 1.05 and r < 9:
            gap = random.uniform(0.25, 2.2 if r < 1 else 1.1) * (0.35 + am)
        n = 12
        A = [(random.uniform(1, 4.2) * am / (m - 1) ** 0.6, random.uniform(0, 6.28), m) for m in (2, 3, 4)]
        rad = [13.6 + sum(a * math.cos(m * 6.28 * i / n + p) for a, p, m in A) for i in range(n)]
        if gap:
            pts = [
                (
                    cx + rad[i] * math.cos(ph + (6.28 - gap) * i / (n - 1)),
                    cy + rad[i] * math.sin(ph + (6.28 - gap) * i / (n - 1)),
                )
                for i in range(n)
            ]
            E = [pts[0]] + pts + [pts[-1]]
            seg = range(1, n)
        else:
            pts = [
                (cx + rad[i] * math.cos(ph + 6.2832 * i / n), cy + rad[i] * math.sin(ph + 6.2832 * i / n))
                for i in range(n)
            ]
            E = [pts[-1]] + pts + pts[:2]
            seg = range(1, n + 1)
        d = f"M{E[1][0]:.1f} {E[1][1]:.1f}"
        for i in seg:
            a, b, e, f = E[i - 1], E[i], E[i + 1], E[i + 2] if i + 2 < len(E) else E[i + 1]
            d += f"C{b[0]+(e[0]-a[0])/6:.1f} {b[1]+(e[1]-a[1])/6:.1f} {e[0]-(f[0]-b[0])/6:.1f} {e[1]-(f[1]-b[1])/6:.1f} {e[0]:.1f} {e[1]:.1f}"
        c += f'<path d="{d}" stroke="{col(r)}" stroke-width="{w:.1f}"/>'
    s.svg(
        f'<g fill="none" stroke-linecap="round">{c}</g>',
        (104, 74 + 37.7 * r, 582, 118 + 37.7 * r),
        "Row %d of 14: %s circles"
        % (r + 1, "broken, uneven red" if r < 4 else "wobbly pale" if r < 9 else "nearly perfect teal"),
        cls="wipe slow",
        i=3 + r * 2.2,
    )
s.t(356, 43, "Nobody is good at the start", 28.5, "h2")
s.t(360, 643, "Nobody is bad after 1000 attempts", 28.5, "h2", cls="fade", i=40)
s.bn("শুরুতে কেউ ভালো থাকে না, ১০০০ বার চেষ্টার পর কেউ খারাপ থাকে না।", 44)
s.t(86, 355, "GROWTHBYVISUALS", 16.3, color=CR, w=150, x2="transform:rotate(-90deg)")

# 12 grow ---------------------------------------------------------------------------------
s = new("how-you-grow", 2.2, 330, 338, W, "gbv", N[11])
soil = lambda x: path(
    f"M{x} 535C{x} 520 {x+12} 517 {x+38} 518C{x+45} 508 {x+68} 508 {x+75} 514C{x+90} 498 {x+125} 498 {x+135} 508C{x+150} 502 {x+160} 505 {x+167} 510L{x+222} 510C{x+235} 498 {x+255} 502 {x+262} 510C{x+280} 505 {x+290} 512 {x+296} 516C{x+322} 514 {x+332} 522 {x+332} 536V664C{x+332} 676 {x+326} 682 {x+314} 682H{x+18}C{x+6} 682 {x} 676 {x} 664Z",
    "#4A210F",
    w=6,
)
seed = lambda x, y, w=1: path(
    f"M{x-38} {y+6}C{x-34} {y-14} {x-5} {y-18} {x+22} {y-16}C{x+42} {y-15} {x+38} {y+2} {x+22} {y+10}C{x} {y+22} {x-42} {y+22} {x-38} {y+6}Z",
    "#B97D33",
    w=5,
) + path(f"M{x-30} {y+12}C{x-10} {y+12} {x+10} {y+8} {x+28} {y}", s="#8A5720", w=5)
R1 = "M187 572L193 590L182 604M193 590L202 608M193 586L170 594L156 601M205 568L216 584L212 606M216 584L230 590L246 588M230 590L232 607M225 587L240 598"
R2 = "M657 570L640 592L600 598M640 592L614 602M648 582L628 592M676 566L672 588L655 610L656 634M672 588L684 612M665 598L634 612M690 566L706 590L712 610M706 590L730 604M700 582L722 574L740 562M722 574L738 578M672 606L686 630"
R3 = "M1112 560L1085 580L1030 572M1085 580L1050 594L1014 596M1050 594L1025 600M1100 572L1070 604L1025 626M1070 604L1066 625M1130 565L1110 600L1090 625L1060 660M1110 600L1078 612M1090 625L1100 655M1150 565L1125 610L1138 664M1125 610L1112 632M1160 565L1165 590L1145 610L1165 655M1165 590L1180 600M1172 556L1205 575L1212 610L1200 640L1188 666M1212 610L1235 635L1255 664M1212 628L1225 655M1205 575L1240 585L1275 605M1235 635L1250 630"
roots = lambda d, w: path(d, s="#F0D9BE", w=w)
for x in (37, 513, 982):
    s.svg(place("14", soil(x)), label="A block of soil")
for i, (d, w, b, dl) in enumerate(
    [(R1, 3, (125, 440, 170, 462), 2), (R2, 3, (298, 438, 358, 472), 12), (R3, 3.2, (455, 435, 565, 484), 24)]
):
    s.svg(
        place("14", roots(d, w)),
        b,
        ["Short roots under theory", "Longer roots under practice", "Deep, wide roots under mistakes"][i],
        cls="down",
        i=dl,
    )


def lf(d, v):
    x, y = d[1:].split("C")[0].split()
    return sway(path(d, "#62BDB0", w=5) + path(v, s="#C9EEE8", w=3.5), x, y, 4, 3.6, float(x) / 40)


s.svg(
    place(
        "14",
        path("M214 530C235 510 248 490 250 466L260 462C260 490 245 515 226 536Z", "#F6F3E4", w=4.5)
        + path("M201 475C205 455 235 448 258 458C262 472 220 488 201 475Z", "#62BDB0", w=5),
    ),
    (144, 395, 175, 433),
    "A tiny sprout",
    cls="grow",
    i=6,
)
s.svg(
    place(
        "14",
        path("M685 530C690 480 696 440 705 405H720C712 440 706 490 704 530Z", "#F6F3E4", w=5)
        + lf("M714 405C660 412 648 380 642 342C680 345 712 365 714 405Z", "M664 362C675 380 690 385 702 398")
        + lf("M714 405C715 360 750 338 798 340C785 380 760 410 714 405Z", "M728 396C745 380 760 378 772 356"),
    ),
    (314, 352, 380, 432),
    "A small seedling with two leaves",
    cls="grow slow",
    i=16,
)
pet = "M0 4C-8 -14 -34 -40 -46 -70C-52 -92 -30 -100 -12 -84C-6 -104 24 -118 34 -92C38 -60 12 -24 0 4Z"


def fl(x, y, k, a):
    q = lambda f, s, w: "".join(
        f'<g transform="rotate({a+i*72})">' + path(pet, f, s, w) + "</g>" for i in range(5)
    )
    return (
        f'<g transform="translate({x} {y}) scale({k})">'
        + q("#6F60CF", K, 7.5 / k)
        + q("#6F60CF", "none", 0)
        + '<g stroke="#4B3BA8" stroke-width="4" stroke-linecap="round">'
        + "".join(
            f'<path d="M0 0L{(26+12*(i%2))*math.cos(i*.449):.0f} {(26+12*(i%2))*math.sin(i*.449):.0f}"/>'
            for i in range(14)
        )
        + '</g><circle r="15" fill="#4B3BA8"/></g>'
    )


s.svg(
    place(
        "14",
        path("M1172 430C1165 405 1155 385 1148 370", w=9)
        + path("M1172 430C1165 405 1155 385 1148 370", s="#F6F3E4", w=3)
        + lf(
            "M1192 300C1130 305 1105 260 1098 206C1150 212 1195 240 1192 300Z",
            "M1125 240C1140 262 1160 262 1176 282",
        )
        + lf(
            "M1207 305C1205 240 1260 205 1329 211C1300 260 1270 305 1207 305Z",
            "M1226 290C1245 270 1265 268 1282 240",
        )
        + lf(
            "M1190 418C1200 360 1240 330 1294 323C1290 370 1250 425 1190 418Z",
            "M1212 402C1228 385 1245 385 1256 362",
        )
        + lf(
            "M1168 454C1120 455 1098 420 1093 385C1135 390 1165 415 1168 454Z",
            "M1115 408C1125 425 1140 425 1150 438",
        )
        + path("M1155 528C1165 460 1190 330 1194 200H1207C1208 330 1190 440 1176 528Z", "#F6F3E4", w=5),
    ),
    (484, 285, 586, 430),
    "A tall plant",
    cls="grow slow",
    i=28,
)
s.svg(
    place("14", sway(fl(1140, 341, 0.41, 20), 1140, 341, 9, 4)),
    (488, 336, 530, 376),
    "A small purple flower",
    cls="bloom",
    i=42,
)
s.svg(
    place("14", sway(fl(1207, 122, 0.93, 8), 1207, 122, 7, 5)),
    (488, 226, 580, 318),
    "A big purple flower",
    cls="bloom",
    i=39,
)
for x, y in ((188, 549), (680, 543), (1148, 541)):
    s.svg(place("14", seed(x, y)))
for x, l, i in [(147, "From theory", 0), (331, "From practice", 10), (511, "From mistakes", 22)]:
    s.t(x, 523, l, 23, "h3", w=180, cls="fade", i=i)
s.t(342, 160, "HOW MUCH YOU GROW", 38, "h2")
s.t(249, 200, "GROWTHBYVISUALS", 18.2, color="#A3A3A3", w=200)
s.bn("থিওরি থেকে একটু, প্র্যাকটিস থেকে আরও, আর ভুল থেকে সবচেয়ে বেশি বেড়ে ওঠা।", 46)


# cover ----------------------------------------------------------------
def art(id):
    """Every drawing on a slide, as (left, top, svg content)."""
    q = next(q for q in ALL if q.id == id)
    r = []
    for o in q.o:
        m = re.match(r'<svg [^>]*?style="left:(-?\d+)px;top:(-?\d+)px[^>]*>(.*)</svg>', o, re.S)
        if m:
            r.append((int(m[1]), int(m[2]), m[3]))
    return r


def grp(a, ix):
    """Join the drawings numbered ix from art() into one group."""
    return "".join(f'<g transform="translate({a[i][0]} {a[i][1]})">{a[i][2]}</g>' for i in ix)


CV = new(
    "cover",
    1,
    0,
    0,
    W,
    "gbv",
    "আসসালামু আলাইকুম। এই ১২টা ছবির প্রতিটায় জীবনের একটা করে সহজ কথা আছে। চারপাশের ছোট ছবিগুলো দেখে আন্দাজ করুন তো, কোনটা কী বলতে চায়? চলুন, একটা একটা করে দেখি।",
)
ALL.insert(0, ALL.pop())
CV.sc, CV.tx, CV.ty = 1, 0, 0


def icon(c, box, cx, cy, w, h, label, i, cls="pop"):
    """Put artwork c, cropped to box, on the cover at (cx, cy) within w by h."""
    bw, bh = box[2] - box[0], box[3] - box[1]
    k = min(w / bw, h / bh)
    W2, H2 = bw * k, bh * k
    CV.svg(
        f'<g transform="translate({cx-W2/2:.1f} {cy-H2/2:.1f}) scale({k:.4f}) translate({-box[0]} {-box[1]})">{c}</g>',
        (cx - W2 / 2 - 8, cy - H2 / 2 - 8, cx + W2 / 2 + 8, cy + H2 / 2 + 8),
        label,
        cls,
        i,
    )


a = art("key")
icon(grp(a, (3, 4)), (570, 588, 1350, 892), 215, 165, 290, 150, "A key", 6)
a = art("surviving")
icon(grp(a, (15,)), (1403, 412, 1528, 614), 590, 165, 150, 215, "A bright candle", 7.5)
a = art("three-rules")
icon(grp(a, (10, 11)), (560, 154, 752, 350), 960, 165, 210, 210, "A glowing light bulb", 9)
a = art("new-water")
icon(grp(a, (4,)), (751, 272, 963, 438), 1325, 165, 225, 180, "A leaping goldfish", 10.5)
a = art("let-go")
icon(grp(a, (1,)), (633, 181, 872, 663), 1712, 178, 190, 250, "A diver tied to a heavy rock", 12)
a = art("responsibility")
icon(
    grp(a, (8,))
    + f'<g><defs><clipPath id="stump"><rect x="640" y="806" width="345" height="150"/></clipPath></defs><g clip-path="url(#stump)">{grp(a,(7,))}</g></g>'
    + grp(a, (8,)),
    (621, 463, 990, 958),
    205,
    540,
    220,
    285,
    "A new tree growing from a stump",
    13.5,
)
icon(
    path("M14 150H34C84 150 34 74 96 74H104M34 150C84 150 34 232 96 232H104", w=6)
    + path("M104 74H112C140 74 116 34 150 34M112 74C140 74 116 114 150 114", w=6)
    + path("M166 34L178 48L202 16", s="#48A093", w=9)
    + path(
        "M164 98C174 92 184 94 190 100C196 94 206 92 216 98V130C206 124 196 126 190 132C184 126 174 124 164 130Z",
        "#F6D976",
        w=4.5,
    )
    + path("M190 100V132", w=4)
    + path("M124 218C124 196 158 196 158 217C158 232 141 232 141 247", s="#E0553F", w=8)
    + '<circle cx="141" cy="262" r="5.5" fill="#E0553F"/>',
    (8, 10, 222, 270),
    1715,
    550,
    200,
    240,
    "A line that branches into paths",
    15,
)
a = art("ugly-action")
icon(
    grp(a, range(0, 13)),
    (592, 120, 1328, 480),
    232,
    905,
    370,
    230,
    "A person who crossed a crooked bridge",
    16.5,
)
a = art("single-line")
icon(grp(a, (2, 3, 4)), (1005, 457, 1247, 705), 600, 912, 220, 215, "A person drawing a first line", 18)
rows = art("attempts")
c = ""
for n, r in enumerate((0, 3, 6, 10, 13)):
    g = re.sub(r"((?:<path[^>]*/>\s*){4})(?:<path[^>]*/>\s*)*", r"\1", rows[r][2], count=1)
    c += f'<g transform="translate({rows[r][0]} {rows[0][1]+n*52})">{g}</g>'
icon(c, (634, 116, 858, 385), 1330, 925, 170, 190, "Broken circles turning into perfect ones", 19.5)
a = art("how-you-grow")
icon(
    grp(a, (2, 5, 8, 13, 9, 10)),
    (1195, 262, 1465, 792),
    1712,
    885,
    170,
    285,
    "A flower in full bloom",
    21,
)
CV.t(960, 382, "12 images to", 150, "h1", cls="fade", i=0, w=1200, lh=1.1)
CV.t(960, 535, "change your life", 150, "h1", cls="fade", i=0, w=1200, lh=1.1)
wp = [
    (x, y + 12)
    for x, y in [
        (505, 690),
        (560, 650),
        (615, 686),
        (690, 682),
        (752, 646),
        (822, 690),
        (900, 660),
        (966, 692),
        (1050, 648),
        (1110, 648),
        (1180, 688),
        (1236, 654),
        (1290, 672),
        (1352, 644),
        (1415, 684),
    ]
]
CV.svg(
    path(wave(wp), s="#3B86D6", w=9),
    (495, 645, 1425, 716),
    "A line of ups and downs under the title",
    "trace",
    24,
)
pk = 0.82
a = art("start-now")
q = next(q for q in ALL if q.id == "start-now")
tipx, tipy = 461 * q.sc + q.tx, 351 * q.sc + q.ty
CV.svg(
    f'<g transform="translate(1418 694) scale({pk}) translate({-tipx:.1f} {-tipy:.1f})">{grp(a,(2,))}</g>',
    (1408, 330, 1572, 704),
    "A pencil that has just drawn the line",
    "trail",
    24,
)
TR = [p for n, p in enumerate(wp) if n not in (12,)]
TRAIL = " ".join(
    f"{(x-505)/910*100:.0f}% {{ opacity: {0 if x==505 else 1}; transform: translate({x-1415:.0f}px, {y-696:.0f}px); }}"
    for x, y in TR
)
CV.o.append(
    '<p class="tx bn fade" lang="bn" style="left:460px;top:738px;width:1000px;color:#111;--i:470">১২টা ছবি, যা জীবন বদলে দিতে পারে</p>'
)
CV.o.append(
    '<p class="tx fade" style="left:710px;top:856px;width:500px;font-size:32px;line-height:1.2;text-align:center;color:#6B6B6B;--i:490">slides by</p>'
)
CV.o.append(
    '<p class="tx fade" style="left:710px;top:892px;width:500px;font-size:60px;line-height:1.2;text-align:center;color:#1F5FA8;--i:490">shamim.website</p>'
)
for q in ALL:
    if q.id != "cover":
        q.o.append(
            f'<p class="tx by" style="left:1472px;top:36px;width:400px;color:{"#111" if q.id in ("let-go","single-line") else "#6B6B6B"}">slides by shamim.website</p>'
        )

# What each click brings, in the order a speaker would say it
STEPS = {
    "cover": [[13, 14], [15, 16, 17]],
    "key": [[0, 7], [1, 2], [3, 6, 8], [4], [9]],
    "surviving": [
        [4, 5, 6, 16, 17, 18],
        [1, 7, 8, 9, 19, 20, 21],
        [2, 10, 11, 12, 22, 23, 24],
        [3, 13, 14, 25, 26],
        [15, 27],
        [29],
        [30],
    ],
    "three-rules": [
        [1, 10, 12],
        [4, 5, 11, 13, 14],
        [2, 15, 17],
        [6, 7, 16, 18, 19],
        [3, 20, 22],
        [8, 9, 21, 23, 24],
        [27],
    ],
    "new-water": [[0], [1, 3, 4], [2], [7]],
    "let-go": [[1], [4], [2, 3], [5], [7]],
    "responsibility": [[5, 12, 13], [6, 14], [2, 7, 8, 9], [10, 15, 16, 17, 18], [11, 19], [22]],
    "try": [[0, 4, 7], [1, 5], [6], [2, 8], [9]],
    "ugly-action": [[1, *range(2, 11), 11], [12], [13, 25], [*range(14, 23)], [23], [27]],
    "start-now": [[3], [1, 2], [4], [5]],
    "single-line": [[0], [1, 3, 4], [2], [6], [7]],
    "attempts": [[0, 1, 2, 3], [4, 5, 6, 7, 8], [9, 10, 11, 12, 13], [15], [16]],
    "how-you-grow": [[0, 3, 6, 11, 14], [1, 4, 7, 12, 15], [2, 5, 8, 9, 10, 13, 16], [19]],
}
for q in ALL:
    q.stage(STEPS[q.id])
for q in ALL:
    q.save()
_f = R / "slides/three-rules.html"
_f.write_text(re.sub(r'(top:712px;--i:\d+)"', r'\1;border-radius:4px"', _f.read_text()))
css = """/* 12 images to change your life: shared look */
section { padding: 0; color: #111; }
.art { position: absolute; }
.tx { position: absolute; margin: 0; white-space: nowrap; font-weight: 400; }
.gbv .tx { font-family: 'Patrick Hand', 'Comic Sans MS', cursive; }
.ozo .tx { font-family: 'Grandstander', 'Trebuchet MS', sans-serif; font-weight: 500; }
.heavy .tx { font-family: 'Grandstander', 'Trebuchet MS', sans-serif; font-weight: 800; }
.brush .tx { font-family: 'Mansalva', 'Comic Sans MS', cursive; text-shadow: 1px 0 0 #111, 0 1px 0 #111; }
.mono .tx { font-family: 'Source Code Pro', 'Courier New', monospace; font-weight: 500; }
.marker .tx { font-family: 'Gaegu', 'Comic Sans MS', cursive; font-weight: 700; text-shadow: 1px 0 0 #111, -1px 0 0 #111, 0 1px 0 #111, 0 -1px 0 #111, 2px 1px 0 #111; }
.sp { letter-spacing: 3px; }
.wide { letter-spacing: 0px; word-spacing: 10px; }
.halo { text-shadow: 6px 0 0 #fff, -6px 0 0 #fff, 0 6px 0 #fff, 0 -6px 0 #fff, 4px 4px 0 #fff, -4px 4px 0 #fff, 4px -4px 0 #fff, -4px -4px 0 #fff; }

.tx.bn { font-family: 'Atma', 'Hind Siliguri', 'Nirmala UI', sans-serif; font-weight: 500; font-size: 50px; line-height: 1.5; text-align: center; text-shadow: none; letter-spacing: 0px; }

section .tx.by { font-family: 'Patrick Hand', 'Comic Sans MS', cursive; font-weight: 400; font-size: 30px; line-height: 1.2; text-align: right; text-shadow: none; letter-spacing: 0px; }

/* one-shot motion when a slide arrives; the plain rule is the finished look */
.fade { animation: fade 350ms cubic-bezier(0.23,1,0.32,1) both; animation-delay: calc(var(--i) * 10ms); }
.pop { animation: pop 500ms cubic-bezier(0.23,1,0.32,1) both; animation-delay: calc(var(--i) * 10ms); }
.wipe { animation: wipe 800ms cubic-bezier(0.77,0,0.175,1) both; animation-delay: calc(var(--i) * 10ms); }
.down { animation: down 1000ms cubic-bezier(0.77,0,0.175,1) both; animation-delay: calc(var(--i) * 10ms); }
.grow { animation: grow 800ms cubic-bezier(0.77,0,0.175,1) both; animation-delay: calc(var(--i) * 10ms); }
.leap { animation: leap 800ms cubic-bezier(0.23,1,0.32,1) both; animation-delay: calc(var(--i) * 10ms); }
.sink { animation: sink 900ms cubic-bezier(0.77,0,0.175,1) both; animation-delay: calc(var(--i) * 10ms); }
.rise { animation: rise 900ms cubic-bezier(0.23,1,0.32,1) both; animation-delay: calc(var(--i) * 10ms); }
.walk { animation: walk 800ms cubic-bezier(0.77,0,0.175,1) both; animation-delay: calc(var(--i) * 10ms); }
.teeth { animation: teeth 1100ms cubic-bezier(0.77,0,0.175,1) both; animation-delay: calc(var(--i) * 10ms); }
.unwipe { animation: unwipe 700ms cubic-bezier(0.77,0,0.175,1) both; animation-delay: calc(var(--i) * 10ms); }
.splash { animation: splash 600ms cubic-bezier(0.23,1,0.32,1) both; animation-delay: calc(var(--i) * 10ms); }
.plank { animation: plank 420ms cubic-bezier(0.23,1,0.32,1) both; animation-delay: calc(var(--i) * 10ms); }
.roll { animation: roll 800ms cubic-bezier(0.23,1,0.32,1) both; animation-delay: calc(var(--i) * 10ms); }
.write { animation: write 2200ms linear both; animation-delay: calc(var(--i) * 10ms); }
.ink { animation: grow 2200ms linear both; animation-delay: calc(var(--i) * 10ms); }
.bloom { animation: bloom 900ms cubic-bezier(0.23,1,0.32,1) both; animation-delay: calc(var(--i) * 10ms); }
.rise2 { animation: rise2 500ms cubic-bezier(0.23,1,0.32,1) both; animation-delay: calc(var(--i) * 10ms); }
.slow { animation-duration: 1400ms; }
.trace { animation: trace 2200ms linear both; animation-delay: calc(var(--i) * 10ms); }
.trail { animation: trail 2200ms linear both; animation-delay: calc(var(--i) * 10ms); }
@keyframes trace { from { clip-path: inset(0% 100% 0% 0%); } to { clip-path: inset(0% 0% 0% 0%); } }
@keyframes trail { TRAIL_FRAMES }
@keyframes teeth { from { opacity: 0; transform: translate(-60px, -500px); } to { opacity: 1; transform: translate(0px, 0px); } }
@keyframes unwipe { from { opacity: 0; clip-path: inset(0% 0% 0% 100%); } to { opacity: 1; clip-path: inset(0% 0% 0% 0%); } }
@keyframes splash { from { opacity: 0; transform: translate(0px, 90px) scale(0.6); } to { opacity: 1; transform: translate(0px, 0px) scale(1); } }
@keyframes plank { from { opacity: 0; transform: translate(0px, -90px); } to { opacity: 1; transform: translate(0px, 0px); } }
@keyframes roll { from { opacity: 0; transform: translate(-160px, 0px); } to { opacity: 1; transform: translate(0px, 0px); } }
@keyframes bloom { from { opacity: 0; transform: rotate(-60deg) scale(0.4); } to { opacity: 1; transform: rotate(0deg) scale(1); } }
@keyframes rise2 { from { opacity: 0; transform: translate(-30px, 0px); } to { opacity: 1; transform: translate(0px, 0px); } }
@keyframes write { WRITE_FRAMES }
@keyframes fade { from { opacity: 0; } to { opacity: 1; } }
@keyframes pop { from { opacity: 0; transform: scale(0.92); } to { opacity: 1; transform: scale(1); } }
@keyframes wipe { from { opacity: 0; clip-path: inset(0% 100% 0% 0%); } to { opacity: 1; clip-path: inset(0% 0% 0% 0%); } }
@keyframes down { from { opacity: 0; clip-path: inset(0% 0% 100% 0%); } to { opacity: 1; clip-path: inset(0% 0% 0% 0%); } }
@keyframes grow { from { opacity: 0; clip-path: inset(100% 0% 0% 0%); } to { opacity: 1; clip-path: inset(0% 0% 0% 0%); } }
@keyframes leap { from { opacity: 0; transform: translate(-130px, 210px) rotate(-35deg); } to { opacity: 1; transform: translate(0px, 0px) rotate(0deg); } }
@keyframes sink { from { opacity: 0; transform: translate(0px, -140px); } to { opacity: 1; transform: translate(0px, 0px); } }
@keyframes rise { from { opacity: 0; transform: translate(0px, 120px); } to { opacity: 1; transform: translate(0px, 0px); } }
@keyframes walk { from { opacity: 0; transform: translate(-60px, 6px); } to { opacity: 1; transform: translate(0px, 0px); } }
"""
css = (
    css.replace("TRAIL_FRAMES", TRAIL)
    .replace("WRITE_FRAMES", WRITE)
    .replace(
        "@keyframes walk { from { opacity: 0; transform: translate(-60px, 6px); } to { opacity: 1; transform: translate(0px, 0px); } }",
        "@keyframes walk { " + WALK + "}",
    )
    .replace(
        ".walk { animation: walk 800ms cubic-bezier(0.77,0,0.175,1)", ".walk { animation: walk 2800ms linear"
    )
)
# The same animations again for parts that wait for a click
css += "\n/* parts that wait for a click */\n.fragment { opacity: 0; }\n.fragment.visible { opacity: 1; }\n"
for m in MOVES:
    css += (
        re.search(rf"^\.{m} \{{.*$", css, re.M)[0].replace(f".{m} ", f".fragment.visible.do-{m} ", 1) + "\n"
    )
(R / "deck.css").write_text(css)
g = lambda n, w="": {
    "family": n,
    "href": "https://fonts.googleapis.com/css2?family=" + n.replace(" ", "+") + w + "&display=swap",
}
ids = [q.id for q in ALL]
json.dump(
    {
        "v": 5,
        "createdOnFiles": {"v": 1, "at": "2026-12-27T07:43:09Z"},
        "lists": "css",
        "format": {"v": 1, "shared": ["project/deck.css"]},
        "title": "12 images to change your life",
        "order": ids,
        "cover": ids[0],
        "sections": {
            "s0": {"description": "Cover", "start": "cover"},
            "s1": {"description": "Hard times shape you, and letting go helps you heal", "start": "key"},
            "s2": {"description": "Start before you are ready and keep going", "start": "try"},
        },
        "faces": {
            "patrick-hand": g("Patrick Hand"),
            "grandstander": g("Grandstander", ":wght@400..800"),
            "mansalva": g("Mansalva"),
            "source-code-pro": g("Source Code Pro", ":wght@400;500"),
            "gaegu": g("Gaegu", ":wght@400;700"),
            "atma": g("Atma", ":wght@400;500;600"),
        },
        "designSystems": [],
    },
    open(R / "deck.json", "w"),
    indent=1,
    ensure_ascii=False,
)
fonts = "".join(
    f'<link rel="stylesheet" href="{f["href"].replace("&","&amp;")}">\n'
    for f in json.loads((R / "deck.json").read_text())["faces"].values()
)
templates = "".join(
    f'<template data-slide="{i}">\n{(R/"slides"/(i+".html")).read_text()}</template>\n' for i in ids
)
page = (
    (ROOT / "player.html")
    .read_text()
    .replace("<!-- FONTS -->", fonts)
    .replace("/* DECK CSS */", css)
    .replace("<!-- SLIDES -->", templates)
)
(ROOT / "index.html").write_text(page)
print(f"Built {len(ids)} slides into index.html ({len(page)//1024} KB)")
