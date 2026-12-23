"""Draws frame.svg and frame-phone.svg: what fits in a single frame at 60 Hz. Every block is one of the thing.

uv run --with fonttools --with brotli --with uharfbuzz frame.py archivo-latin-standard-normal.woff2

hour.png is zerochart drawing an hour of BTC from 2026-12-22, 15:40 to 16:40 CET (1.79M order book changes):
  zc -P h.ppm -g 1568x200 -a 7200 -d 2295 BTCUSDT-2026-12-22.5.zq, cropped to 1568x200, 96 colours
zc's own work for that hour on a 1800x1000 chart (the book through every column, then the picture): 11.2 ms p50"""
import base64, io, sys
import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

FRAME = 1 / 60                          # seconds
TYPISTS = (12, 100)                     # 1200: zerotype takes 33 µs a key, a 300 wpm typist presses 25 a second
DAYS = (7, 51)                          # 357: zerobt does 30.9M bars a second, a day is 1440
CHARTS = 4                              # Depth pans at 240 fps
assert TYPISTS[0] * TYPISTS[1] == int(1 / 33e-6 / (300 * 5 / 60)) // 100 * 100 and DAYS[0] * DAYS[1] == int(30.9e6 * FRAME / 1440)

# One look with its own background. GitHub only knows one light and one dark picture, not a phone one of each.
COLORS = dict(screen="#0d1117", edge="#2b3440", ink="#e9edf1", soft="#9ba7b4", pane="#1f2833", down="#66727f",
              mark="#2ad4dc")           # zerobt's cyan
WIDE, TEXT, NARROW = (118, 680), (100, 420), (80, 500)      # Archivo: width, weight

# BTC on 2026-12-21, recorded with zerochart: open, high, low, close of 10 minutes
CANDLES = [
    (45110, 45166, 45014, 45044), (45044, 45060, 44932, 44984), (44984, 45042, 44954, 45008), (45008, 45111, 44996, 45111),
    (45111, 45183, 45017, 45167), (45166, 45367, 45091, 45130), (45130, 45201, 44876, 45192), (45192, 45256, 45006, 45023),
    (45022, 45083, 44859, 44873), (44873, 44916, 44673, 44775), (44775, 45093, 44750, 45075), (45075, 45232, 45014, 45151),
    (45151, 45327, 45119, 45194), (45194, 45213, 45035, 45038), (45038, 45136, 44912, 45090), (45090, 45262, 45090, 45246),
    (45246, 45256, 45119, 45185), (45185, 45253, 45130, 45214), (45214, 45234, 45126, 45178), (45178, 45216, 45070, 45175),
    (45175, 45227, 45115, 45161), (45161, 45430, 45138, 45386), (45386, 45480, 44965, 45240), (45240, 45270, 45112, 45145),
    (45145, 45179, 45039, 45054), (45054, 45082, 44944, 45023),
]

font = TTFont(sys.argv[1])
font.flavor = None
sfnt = io.BytesIO()
font.save(sfnt)
face = hb.Face(sfnt.getvalue())


def num(v):
    return f"{v:.2f}".rstrip("0").rstrip(".")


def text(s, x, y, size, style, color, anchor=0.0):
    """As outlines: a picture on GitHub can't load a font. anchor: 0 left, .5 middle, 1 right."""
    f = hb.Font(face)
    f.set_variations({"wdth": style[0], "wght": style[1]})
    buf = hb.Buffer()
    buf.add_str(s)
    buf.guess_segment_properties()
    hb.shape(f, buf)
    k = size / face.upem
    width = sum(p.x_advance for p in buf.glyph_positions) * k
    x -= width * anchor
    pen = SVGPathPen(None, ntos=num)
    for g, p in zip(buf.glyph_infos, buf.glyph_positions):
        f.draw_glyph_with_pen(g.codepoint, TransformPen(pen, (k, 0, 0, -k, x + p.x_offset * k, y)))
        x += p.x_advance * k
    return f'<path fill="{color}" d="{pen.getCommands()}"/>', width


def blocks(y, w, h, grid, c):
    """A dashed line for every row."""
    rows, cols = grid
    gap = 1.6 if w / cols > 6 else 1
    pitch, tall = (w + gap) / cols, (h + gap) / rows
    d = "".join(f"M0 {num(y + tall * i + (tall - gap) / 2)}h{w}" for i in range(rows))
    return f'<path stroke="{c["mark"]}" stroke-width="{num(tall - gap)}" stroke-dasharray="{pitch - gap:.4f} {gap}" d="{d}"/>'


HOUR = base64.b64encode(open("hour.png", "rb").read()).decode()


def heatmap(y, w, h, c):
    return f'<image x="0" y="{num(y)}" width="{num(w)}" height="{num(h)}" preserveAspectRatio="none" href="data:image/png;base64,{HOUR}"/>'


def charts(y, w, h, c):
    gap = w / 60
    one = (w + gap) / CHARTS
    n = len(CANDLES) - CHARTS + 1                           # each is panned one candle further
    pitch = (one - gap - 8) / n
    top, low = max(k[1] for k in CANDLES), min(k[2] for k in CANDLES)
    at = lambda px: y + 5 + (top - px) / (top - low) * (h - 10)
    panes, body, wick = "", {"mark": "", "down": ""}, {"mark": "", "down": ""}
    for i in range(CHARTS):
        panes += f"M{num(i * one)} {y}h{num(one - gap)}v{h}H{num(i * one)}z"
        for j, (o, hi, lo, cl) in enumerate(CANDLES[i:i + n]):
            x, which = i * one + 4 + pitch * j, "mark" if cl >= o else "down"
            a, b = at(max(o, cl)), at(min(o, cl))
            body[which] += f"M{num(x + pitch * .15)} {num(a)}h{num(pitch * .7)}v{num(max(b - a, .8))}h{num(-pitch * .7)}z"
            wick[which] += f"M{num(x + pitch / 2)} {num(at(hi))}V{num(at(lo))}"
    candles = "".join(f'<path stroke="{c[k]}" stroke-width="{num(pitch * .14)}" d="{wick[k]}"/><path fill="{c[k]}" d="{body[k]}"/>'
                      for k in body)
    return f'<path fill="{c["pane"]}" d="{panes}"/>{candles}'


def draw(full, pad, phone):
    c, w = COLORS, full - 2 * pad
    label, lw = text("a single frame", w / 2, 17, 19, WIDE, c["ink"], 0.5)
    a, b = (w - lw) / 2 - 14, (w + lw) / 2 + 14
    out = [f'<path stroke="{c["ink"]}" stroke-width="1.5" fill="none" d="M.75 1V21M{w - .75} 1V21'
           f'M1 11H{num(a)}M{num(b)} 11H{w - 1}"/>'
           f'<path fill="{c["ink"]}" d="M1 11l10-3.5v7zM{w - 1} 11l-10-3.5v7z"/>', label]
    y = 68
    for name, does, each, h, lane in (
            ("zerochart", "draws an hour of Bitcoin's order book", "1.8M changes in 11 ms", round(w * 200 / 1568),
             lambda y, h: heatmap(y, w, h, c)),
            ("zerotype", "could keep up with 1,000 world-record typists", "a block is one at 300 wpm", 48,
             lambda y, h: blocks(y, w, h, TYPISTS, c)),
            ("zerobt", "backtests almost a year of 1-minute BTC bars", "a block is a day", 52, lambda y, h: blocks(y, w, h, DAYS, c)),
            ("Depth", "draws a chart with 1M candles, 4 times", "240 fps", 60, lambda y, h: charts(y, w, h, c))):
        p, nw = text(name, 0, y, 20, WIDE, c["ink"])
        out += [p, text(each, w, y, 15, NARROW, c["soft"], 1)[0]]
        if phone:
            y += 24
        out += [text(does, 0 if phone else nw + 10, y, 16.5, TEXT, c["soft"])[0], lane(y + 14, h)]
        y += h + 54
    tall = y - 40 + 2 * pad
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{full}" height="{tall}" viewBox="0 0 {full} {tall}">'
            f'<rect x=".5" y=".5" width="{full - 1}" height="{tall - 1}" rx="8" fill="{c["screen"]}" stroke="{c["edge"]}"/>'
            f'<g transform="translate({pad} {pad})">{"".join(out)}</g></svg>\n')


for name, full, pad in (("frame", 840, 28), ("frame-phone", 400, 18)):
    with open(name + ".svg", "w") as f:
        f.write(draw(full, pad, name != "frame"))
