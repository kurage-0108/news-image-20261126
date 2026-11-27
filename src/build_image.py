"""Lay out 'The World in One Page' for 26 November 2026 and encode it as PNG.

Everything is drawn from src/news.json with the stroke font (strokefont.py),
the hand-made coastlines (worldmap.py) and the canvas/PNG code (raster.py).
"""
import json
import math
import os

from raster import Canvas
from strokefont import Font
import worldmap

W = H = 1024
M = 14                       # outer margin

PAPER = (247, 243, 234)
INK = (24, 24, 28)
SOFT = (92, 92, 98)
RULE = (40, 40, 44)
RED = (176, 32, 36)
NAVY = (24, 40, 66)
LAND = (198, 188, 165)
WATER = (217, 229, 235)
GRID = (204, 218, 226)
WHITE = (255, 255, 255)
LIGHT = (214, 214, 220)

HERE = os.path.dirname(os.path.abspath(__file__))


def wt(cap, bold=False):
    """Stroke width for a capital height (bold or regular)."""
    return round(1.0 + cap * 0.13, 2) if bold else round(0.95 + cap * 0.052, 2)


def badge(cv, f, cx, cy, num, r=7.0, color=RED):
    cv.disc(cx, cy, r, color)
    cap = 7 if num < 100 else 6
    f.draw_centered(cv, cx + 0.2, cy + cap / 2.0, str(num), cap, wt(cap, True), WHITE)


# ---------------------------------------------------------------- masthead
def draw_masthead(cv, f, news, n_stories):
    cv.fill_rect(M, 10, W - M, 12, RULE)
    f.draw(cv, M, 27, 'ONE-DAY WORLD NEWS DIGEST', 8, wt(8, True), SOFT, track=1.2)
    f.draw_right(cv, W - M, 27, '%d STORIES · 5 REGIONS + SPORT' % n_stories,
                 8, wt(8, True), SOFT, track=1.2)
    f.draw_centered(cv, W / 2.0, 82, news['title'], 48, wt(48, True), INK, track=3)
    cv.fill_rect(M, 92, W - M, 121, NAVY)
    f.draw_centered(cv, W / 2.0, 115, '—  ' + news['date_line'] + '  —',
                    17, wt(17, True), WHITE, track=2)
    cv.fill_rect(M, 125, W - M, 126, RULE)
    return 126


# ------------------------------------------------------------------- leads
def draw_leads(cv, f, leads, top):
    colw = 318
    gap = (W - 2 * M - 3 * colw) / 2.0
    bottom = top
    for i, lead in enumerate(leads):
        x = M + i * (colw + gap)
        y = top + 8
        badge(cv, f, x + 7, y + 6, i + 1, r=7.5)
        f.draw(cv, x + 20, y + 10.5, lead['kicker'], 9, wt(9, True), RED, track=1.0)
        by = y + 38
        for ln in f.wrap(lead['headline'], 19, wt(19, True), colw):
            f.draw(cv, x, by, ln, 19, wt(19, True), INK)
            by += 25
        by += 2
        for ln in f.wrap(lead['summary'], 10, wt(10), colw):
            f.draw(cv, x, by, ln, 10, wt(10), INK)
            by += 14
        bottom = max(bottom, by - 6)
    for i in (1, 2):
        xs = M + i * (colw + gap) - gap / 2.0
        cv.fill_rect(xs, top + 8, xs + 1, bottom, LIGHT)
    cv.fill_rect(M, bottom + 6, W - M, bottom + 7, RULE)
    return bottom + 7


# --------------------------------------------------------------------- map
def place_pins(view, pins, r):
    """Spread overlapping pins with small moves that keep their compass order.

    Every pin starts on its true spot. A pair that overlaps is pushed apart
    only along the line joining the two true spots (pins sharing one spot
    split west-east in story order), while a weak spring pulls each pin back
    home. So a pin lying north-west of another stays north-west of it, and a
    cluster spreads no further than it must. Nearby pins (true spots within
    three pin widths) also keep their north-south and west-east order.
    Returns [(num, tx, ty, px, py)].
    """
    gap = 2 * r + 2
    home = [view.xy(lon, lat) for _, lon, lat in pins]
    pos = [[x, y] for x, y in home]
    n = len(pins)
    pairs = []
    for i in range(n):
        for j in range(i + 1, n):
            hx = home[j][0] - home[i][0]
            hy = home[j][1] - home[i][1]
            hd = math.hypot(hx, hy)
            u = (hx / hd, hy / hd) if hd > 1e-6 else (1.0, 0.0)
            pairs.append((i, j, u, (hx, hy), hd < 3 * gap))
    xmin, xmax = view.x0 + r + 1, view.x1 - r - 1
    ymin, ymax = view.y0 + r + 1, view.y1 - r - 1
    for it in range(400):
        pull = 0.04 if it < 300 else 0.0
        for k in range(n):
            pos[k][0] += (home[k][0] - pos[k][0]) * pull
            pos[k][1] += (home[k][1] - pos[k][1]) * pull
        for i, j, (ux, uy), h, near in pairs:
            dx = pos[j][0] - pos[i][0]
            dy = pos[j][1] - pos[i][1]
            along = dx * ux + dy * uy
            across = dy * ux - dx * uy
            if abs(across) < gap:
                want = math.sqrt(gap * gap - across * across)
                if along < want:
                    shift = (want - along) / 2.0
                    pos[i][0] -= ux * shift
                    pos[i][1] -= uy * shift
                    pos[j][0] += ux * shift
                    pos[j][1] += uy * shift
            if near:
                for axis in (0, 1):
                    if abs(h[axis]) > 3.0:
                        s = 1.0 if h[axis] > 0 else -1.0
                        d = (pos[j][axis] - pos[i][axis]) * s
                        if d < 1.0:
                            shift = (1.0 - d) / 2.0
                            pos[i][axis] -= s * shift
                            pos[j][axis] += s * shift
        for p in pos:
            p[0] = min(max(p[0], xmin), xmax)
            p[1] = min(max(p[1], ymin), ymax)
    return [(num, home[k][0], home[k][1], pos[k][0], pos[k][1])
            for k, (num, _, _) in enumerate(pins)]


def draw_pins(cv, f, placed, r):
    for num, tx, ty, px, py in placed:
        if math.hypot(px - tx, py - ty) > 0.5:
            cv.line(tx, ty, px, py, 1.2, RED)
            cv.disc(tx, ty, 2.0, RED)
    for num, tx, ty, px, py in placed:
        cv.disc(px, py, r + 1.2, WHITE)
        badge(cv, f, px, py, num, r=r)


def draw_maps(cv, f, located, top):
    head = top + 13
    world = worldmap.View(M, top + 18, M + 600, top + 18 + 199, -170, 180, 72, -44)
    inset = worldmap.View(W - M - 386, top + 18, W - M, top + 18 + 199, -14, 72, 60, 15.5)
    f.draw(cv, M, head, 'WHERE IT HAPPENED', 9, wt(9, True), INK, track=1.2)
    f.draw(cv, M + 140, head, 'numbered pins mark story locations', 9, wt(9), SOFT)
    f.draw(cv, inset.x0, head, 'EUROPE, MIDDLE EAST & NORTH AFRICA', 9, wt(9, True), INK,
           track=1.2)
    worldmap.draw(cv, world, LAND, WATER, GRID)
    worldmap.draw(cv, inset, LAND, WATER, GRID)
    # outline of the inset area on the world map
    x0, y0 = world.xy(inset.lon0, inset.lat_top)
    x1, y1 = world.xy(inset.lon1, inset.lat_bot)
    cv.polylines([[(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]], 1.0, SOFT)
    for v in (world, inset):
        cv.polylines([[(v.x0, v.y0), (v.x1, v.y0), (v.x1, v.y1), (v.x0, v.y1),
                       (v.x0, v.y0)]], 1.0, RULE)
    r = 7.0
    in_inset = [(n, lo, la) for (n, lo, la) in located if inset.contains(lo, la)]
    in_world = [(n, lo, la) for (n, lo, la) in located if not inset.contains(lo, la)]
    draw_pins(cv, f, place_pins(world, in_world, r), r)
    draw_pins(cv, f, place_pins(inset, in_inset, r), r)
    return int(max(world.y1, inset.y1)) + 1


# ------------------------------------------------------------------ briefs
BR_CAP = 9
BR_LH = 13
BR_GAP = 5
TEXT_IND = 18


def brief_block(f, num, item, width):
    runs = [(item['kicker'], (BR_CAP, wt(BR_CAP, True), RED)),
            (item['text'], (BR_CAP, wt(BR_CAP), INK))]
    lines = f.wrap_runs(runs, width - TEXT_IND)
    return {'kind': 'item', 'num': num, 'lines': lines,
            'h': len(lines) * BR_LH + BR_GAP}


def flow(blocks, ncols, maxh):
    """Balanced column flow; a header always travels with the next block."""
    total = sum(b['h'] for b in blocks)
    target = total / ncols
    while True:
        cols = [[]]
        y = 0.0
        for i, b in enumerate(blocks):
            need = b['h'] + (blocks[i + 1]['h'] if b['kind'] == 'head' and i + 1 < len(blocks) else 0)
            if cols[-1] and y + need > target + 0.01 and len(cols) < ncols:
                cols.append([])
                y = 0.0
            cols[-1].append((y, b))
            y += b['h']
        heights = [sum(b['h'] for _, b in c) for c in cols]
        if max(heights) <= target + 0.01 or target >= maxh:
            return cols, max(heights)
        target += 2.0


def draw_briefs(cv, f, news, first_num, top, bottom):
    ncols = 4
    gap = 16
    colw = (W - 2 * M - (ncols - 1) * gap) / float(ncols)
    blocks = []
    num = first_num
    groups = [(s['name'], s['items']) for s in news['sections']]
    groups.append(('SPORT', news['sport']))
    for name, items in groups:
        blocks.append({'kind': 'head', 'name': name, 'h': 22})
        for item in items:
            blocks.append(brief_block(f, num, item, colw))
            num += 1
    cols, used = flow(blocks, ncols, bottom - top)
    for ci, col in enumerate(cols):
        x = M + ci * (colw + gap)
        for y0, b in col:
            y = top + y0
            if b['kind'] == 'head':
                color = RED if b['name'] == 'SPORT' else INK
                cv.fill_rect(x, y, x + colw, y + 15, color)
                f.draw(cv, x + 5, y + 11.5, b['name'], 9, wt(9, True), WHITE, track=1.5)
                continue
            base = y + BR_CAP + 1
            badge(cv, f, x + 7, base - BR_CAP / 2.0, b['num'])
            for k, line in enumerate(b['lines']):
                f.draw_runs_line(cv, x + TEXT_IND, base + k * BR_LH, line)
    for ci in range(1, len(cols)):
        xs = M + ci * (colw + gap) - gap / 2.0
        cv.fill_rect(xs, top, xs + 1, top + used - BR_GAP, LIGHT)
    return top + used, used > bottom - top


# ------------------------------------------------------------ ticker/footer
def draw_ticker(cv, f, numbers, y):
    cv.fill_rect(M, y, W - M, y + 20, INK)
    cv.fill_rect(M, y, M + 96, y + 20, RED)
    f.draw(cv, M + 7, y + 14, 'IN NUMBERS', 9, wt(9, True), WHITE, track=1.2)
    x = M + 106
    limit = W - M - 6
    for i, (val, label) in enumerate(numbers):
        need = (f.width(val, 9, wt(9, True)) + 5 + f.width(label, 9, wt(9))
                + (16 if i else 0))
        if x + need > limit:
            break
        if i:
            f.draw(cv, x + 4, y + 14, '·', 9, wt(9, True), LIGHT)
            x += 16
        x = f.draw(cv, x, y + 14, val, 9, wt(9, True), WHITE) + 5
        x = f.draw(cv, x, y + 14, label, 9, wt(9), LIGHT)


def draw_footer(cv, f, lines, y):
    for text in lines:
        for ln in f.wrap(text, 8, wt(8), W - 2 * M):
            f.draw(cv, M, y, ln, 8, wt(8), SOFT)
            y += 12


# -------------------------------------------------------------------- main
def render(out_path):
    with open(os.path.join(HERE, 'news.json'), encoding='utf-8') as fh:
        news = json.load(fh)
    cv = Canvas(W, H, PAPER)
    f = Font()
    n_brief = sum(len(s['items']) for s in news['sections'])
    n_stories = len(news['leads']) + n_brief + len(news['sport'])

    y = draw_masthead(cv, f, news, n_stories)
    y = draw_leads(cv, f, news['leads'], y)

    located = []
    for i, lead in enumerate(news['leads']):
        located.append((i + 1, lead['lon'], lead['lat']))
    num = len(news['leads']) + 1
    for s in news['sections']:
        for item in s['items']:
            if 'lat' in item:
                located.append((num, item['lon'], item['lat']))
            num += 1
    y = draw_maps(cv, f, located, y + 4)

    ticker_y = H - 62
    _, overflow = draw_briefs(cv, f, news, len(news['leads']) + 1, y + 12, ticker_y - 8)
    draw_ticker(cv, f, news['numbers'], ticker_y)
    draw_footer(cv, f, news['footer'], ticker_y + 33)

    data = cv.png_bytes()
    with open(out_path, 'wb') as fh:
        fh.write(data)
    return {'bytes': len(data), 'stories': n_stories, 'overflow': overflow}
