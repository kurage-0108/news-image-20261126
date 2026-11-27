"""Text measuring, wrapping and drawing with the stroke font from glyphs.py.

Sizes are given as the capital height in pixels; the weight is the stroke
width in pixels. Glyph masks are rendered once per (character, size, weight,
sub-pixel phase) and cached, so long texts stay fast in pure Python.
"""
import math
import unicodedata

from glyphs import GLYPHS, MARKS
from raster import stroke_cells

_SUBST = {
    '‘': "'", '’': "'", '“': '"', '”': '"',
    ' ': ' ', ' ': ' ', '…': '...', '−': '-',
    '‑': '-', '‐': '-', '▸': '>', '•': '·',
}

PHASES = 3          # sub-pixel horizontal positions per glyph
GAMMA = 0.82        # <1 darkens partial coverage so small text stays solid


def normalize(text):
    out = []
    for ch in text:
        out.append(_SUBST.get(ch, ch))
    return ''.join(out)


def _compose(ch):
    """(advance, strokes) for ch, building accented letters from their parts."""
    if ch in GLYPHS:
        return GLYPHS[ch]
    parts = unicodedata.normalize('NFD', ch)
    base, marks = parts[0], parts[1:]
    if base in GLYPHS and marks:
        upper = base.isupper()
        if base == 'i':
            base = 'ı'
        adv, strokes = GLYPHS[base]
        top = -2.7 if upper else 0.6
        extra = []
        for m in marks:
            maker = MARKS.get(m)
            if maker:
                extra += maker(adv / 2.0, top)
        return adv, strokes + extra
    return GLYPHS['?']


class Font:
    def __init__(self):
        self._defs = {}
        self._masks = {}

    def _def(self, ch):
        d = self._defs.get(ch)
        if d is None:
            d = _compose(ch)
            self._defs[ch] = d
        return d

    def advance(self, ch, cap, weight):
        return self._def(ch)[0] * cap / 10.0 + weight * 0.32 + cap * 0.025

    def width(self, text, cap, weight, track=0.0):
        text = normalize(text)
        if not text:
            return 0.0
        total = 0.0
        for ch in text:
            total += self.advance(ch, cap, weight) + track
        return total - track

    def _mask(self, ch, cap, weight, phase):
        key = (ch, cap, weight, phase)
        cells = self._masks.get(key)
        if cells is None:
            strokes = self._def(ch)[1]
            s = cap / 10.0
            dx = phase / float(PHASES) + weight * 0.16
            lines = [[(dx + x * s, 0.5 + y * s) for (x, y) in pl] for pl in strokes]
            raw = stroke_cells(lines, weight / 2.0)
            cells = [(x, y, a ** GAMMA) for (x, y, a) in raw]
            self._masks[key] = cells
        return cells

    def draw(self, canvas, x, baseline, text, cap, weight, color, track=0.0):
        """Draw text with its baseline at y=baseline; returns the end x."""
        text = normalize(text)
        top = int(math.floor(baseline - cap + 0.5))
        pen = float(x)
        for ch in text:
            adv = self.advance(ch, cap, weight)
            if ch != ' ':
                ix = int(math.floor(pen))
                phase = int((pen - ix) * PHASES)
                if phase >= PHASES:
                    phase = PHASES - 1
                canvas.blend_sparse(ix, top, self._mask(ch, cap, weight, phase), color)
            pen += adv + track
        return pen

    def draw_centered(self, canvas, cx, baseline, text, cap, weight, color, track=0.0):
        w = self.width(text, cap, weight, track)
        return self.draw(canvas, cx - w / 2.0, baseline, text, cap, weight, color, track)

    def draw_right(self, canvas, rx, baseline, text, cap, weight, color, track=0.0):
        w = self.width(text, cap, weight, track)
        return self.draw(canvas, rx - w, baseline, text, cap, weight, color, track)

    def wrap(self, text, cap, weight, maxw, track=0.0):
        """Greedy word wrap; returns a list of lines."""
        words = normalize(text).split()
        lines = []
        cur = ''
        for w in words:
            trial = w if not cur else cur + ' ' + w
            if not cur or self.width(trial, cap, weight, track) <= maxw:
                cur = trial
            else:
                lines.append(cur)
                cur = w
        if cur:
            lines.append(cur)
        return lines

    def wrap_runs(self, runs, maxw, first_indent=0.0):
        """Wrap mixed-style text.

        runs: [(text, style)], style = (cap, weight, color). Returns lines, each
        a list of (x_offset, word, style). The first line may start indented.
        """
        tokens = []
        for text, style in runs:
            for w in normalize(text).split():
                tokens.append((w, style))
        lines = []
        cur = []
        x = first_indent
        for w, st in tokens:
            cap, weight, _ = st
            ww = self.width(w, cap, weight)
            space = self.advance(' ', cap, weight) if cur else 0.0
            if cur and x + space + ww > maxw:
                lines.append(cur)
                cur = []
                x = 0.0
                space = 0.0
            cur.append((x + space, w, st))
            x += space + ww
        if cur:
            lines.append(cur)
        return lines

    def draw_runs_line(self, canvas, x, baseline, line):
        for off, word, (cap, weight, color) in line:
            self.draw(canvas, x + off, baseline, word, cap, weight, color)
