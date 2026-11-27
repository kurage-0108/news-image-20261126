"""RGB canvas with anti-aliased drawing helpers and a small PNG encoder.

Standard library only: everything is plain Python lists and bytearrays, and the
output is deterministic (no randomness, no clock, no hash-ordered iteration).
"""
import math
import struct
import zlib


class Canvas:
    """A width x height RGB image stored as one bytearray (3 bytes per pixel)."""

    def __init__(self, width, height, color):
        self.w = width
        self.h = height
        self.px = bytearray(bytes(color) * (width * height))

    # ------------------------------------------------------------------ basics
    def fill_rect(self, x0, y0, x1, y1, color):
        """Opaque fill of the integer box [x0, x1) x [y0, y1)."""
        x0 = max(0, int(round(x0)))
        y0 = max(0, int(round(y0)))
        x1 = min(self.w, int(round(x1)))
        y1 = min(self.h, int(round(y1)))
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(color) * (x1 - x0)
        stride = self.w * 3
        n = len(row)
        for y in range(y0, y1):
            i = y * stride + x0 * 3
            self.px[i:i + n] = row

    def blend(self, x, y, color, a):
        """Blend one pixel towards color with coverage a (0..1)."""
        if a <= 0.0 or x < 0 or y < 0 or x >= self.w or y >= self.h:
            return
        i = (y * self.w + x) * 3
        px = self.px
        if a >= 0.998:
            px[i] = color[0]
            px[i + 1] = color[1]
            px[i + 2] = color[2]
            return
        b = 1.0 - a
        px[i] = int(px[i] * b + color[0] * a + 0.5)
        px[i + 1] = int(px[i + 1] * b + color[1] * a + 0.5)
        px[i + 2] = int(px[i + 2] * b + color[2] * a + 0.5)

    def blend_sparse(self, ox, oy, cells, color, alpha=1.0):
        """Blend a sparse coverage mask [(dx, dy, a), ...] placed at (ox, oy)."""
        W, H = self.w, self.h
        px = self.px
        r, g, bl = color
        for dx, dy, a in cells:
            x = ox + dx
            y = oy + dy
            if x < 0 or y < 0 or x >= W or y >= H:
                continue
            a *= alpha
            i = (y * W + x) * 3
            if a >= 0.998:
                px[i] = r
                px[i + 1] = g
                px[i + 2] = bl
            else:
                b = 1.0 - a
                px[i] = int(px[i] * b + r * a + 0.5)
                px[i + 1] = int(px[i + 1] * b + g * a + 0.5)
                px[i + 2] = int(px[i + 2] * b + bl * a + 0.5)

    # ------------------------------------------------------------ AA shapes
    def disc(self, cx, cy, r, color):
        """Anti-aliased filled circle."""
        x0 = int(math.floor(cx - r - 1))
        x1 = int(math.ceil(cx + r + 1))
        y0 = int(math.floor(cy - r - 1))
        y1 = int(math.ceil(cy + r + 1))
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                d = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
                a = r + 0.5 - d
                if a > 0.0:
                    self.blend(x, y, color, 1.0 if a > 1.0 else a)

    def ring(self, cx, cy, r, width, color):
        """Anti-aliased circle outline of the given stroke width."""
        hw = width / 2.0
        x0 = int(math.floor(cx - r - hw - 1))
        x1 = int(math.ceil(cx + r + hw + 1))
        y0 = int(math.floor(cy - r - hw - 1))
        y1 = int(math.ceil(cy + r + hw + 1))
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                d = abs(math.hypot(x + 0.5 - cx, y + 0.5 - cy) - r)
                a = hw + 0.5 - d
                if a > 0.0:
                    self.blend(x, y, color, 1.0 if a > 1.0 else a)

    def line(self, x1, y1, x2, y2, width, color):
        """Anti-aliased straight line with round ends."""
        cells = stroke_cells([[(x1, y1), (x2, y2)]], width / 2.0)
        self.blend_sparse(0, 0, cells, color)

    def polylines(self, lines, width, color):
        self.blend_sparse(0, 0, stroke_cells(lines, width / 2.0), color)

    def fill_polygons(self, polys, color, clip=None, sub=4):
        """Fill polygons (lists of (x, y) floats) with anti-aliased edges.

        Every polygon is first turned to the same orientation, so overlapping
        polygons merge (non-zero winding) instead of cancelling each other.
        """
        cx0, cy0, cx1, cy1 = clip if clip else (0, 0, self.w, self.h)
        cx0 = max(0, cx0)
        cy0 = max(0, cy0)
        cx1 = min(self.w, cx1)
        cy1 = min(self.h, cy1)
        width = cx1 - cx0
        if width <= 0 or cy1 <= cy0:
            return
        edges = []
        for poly in polys:
            if len(poly) < 3:
                continue
            area = 0.0
            n = len(poly)
            for k in range(n):
                xa, ya = poly[k]
                xb, yb = poly[(k + 1) % n]
                area += xa * yb - xb * ya
            pts = poly if area >= 0 else poly[::-1]
            for k in range(n):
                xa, ya = pts[k]
                xb, yb = pts[(k + 1) % n]
                if ya == yb:
                    continue
                wind = 1
                if ya > yb:
                    xa, ya, xb, yb = xb, yb, xa, ya
                    wind = -1
                edges.append((ya, yb, xa, (xb - xa) / (yb - ya), wind))
        edges.sort()
        ne = len(edges)
        nxt = 0
        active = []
        wsub = 1.0 / sub
        px = self.px
        stride = self.w * 3
        r, g, b = color
        for y in range(cy0, cy1):
            part = [0.0] * (width + 2)
            diff = [0.0] * (width + 2)
            touched = False
            for s in range(sub):
                sy = y + (s + 0.5) * wsub
                while nxt < ne and edges[nxt][0] <= sy:
                    active.append(edges[nxt])
                    nxt += 1
                active = [e for e in active if e[1] > sy]
                if not active:
                    continue
                xs = []
                for (ya, yb, xa, k, wnd) in active:
                    if ya <= sy:
                        xs.append((xa + (sy - ya) * k, wnd))
                xs.sort()
                acc = 0
                start = 0.0
                for xv, wnd in xs:
                    before = acc
                    acc += wnd
                    if before == 0 and acc != 0:
                        start = xv
                    elif before != 0 and acc == 0:
                        xl = start - cx0
                        xr = xv - cx0
                        if xr <= 0 or xl >= width:
                            continue
                        if xl < 0:
                            xl = 0.0
                        if xr > width:
                            xr = float(width)
                        il = int(xl)
                        ir = int(xr)
                        touched = True
                        if il == ir:
                            part[il] += (xr - xl) * wsub
                        else:
                            part[il] += (il + 1 - xl) * wsub
                            diff[il + 1] += wsub
                            diff[ir] -= wsub
                            part[ir] += (xr - ir) * wsub
            if not touched:
                continue
            run = 0.0
            base = y * stride + cx0 * 3
            for i in range(width):
                run += diff[i]
                a = run + part[i]
                if a <= 0.002:
                    continue
                j = base + i * 3
                if a >= 0.998:
                    px[j] = r
                    px[j + 1] = g
                    px[j + 2] = b
                else:
                    c = 1.0 - a
                    px[j] = int(px[j] * c + r * a + 0.5)
                    px[j + 1] = int(px[j + 1] * c + g * a + 0.5)
                    px[j + 2] = int(px[j + 2] * c + b * a + 0.5)

    # ------------------------------------------------------------------- PNG
    def png_bytes(self):
        """Encode as an 8-bit RGB PNG (filter type 0 on every row)."""
        stride = self.w * 3
        raw = bytearray()
        for y in range(self.h):
            raw.append(0)
            raw += self.px[y * stride:(y + 1) * stride]

        def chunk(tag, data):
            body = tag + data
            return (struct.pack('>I', len(data)) + body
                    + struct.pack('>I', zlib.crc32(body) & 0xFFFFFFFF))

        header = struct.pack('>IIBBBBB', self.w, self.h, 8, 2, 0, 0, 0)
        return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', header)
                + chunk(b'IDAT', zlib.compress(bytes(raw), 9))
                + chunk(b'IEND', b''))


def stroke_cells(lines, hw, ox=0.0, oy=0.0):
    """Coverage of round-capped polylines of half-width hw, as sparse cells.

    Coverage of a pixel is approximated from the distance between its centre
    and the nearest stroke segment; overlapping strokes keep the maximum.
    """
    segs = []
    for pl in lines:
        if len(pl) == 1:
            pl = [pl[0], pl[0]]
        for k in range(len(pl) - 1):
            (x1, y1), (x2, y2) = pl[k], pl[k + 1]
            segs.append((x1 + ox, y1 + oy, x2 + ox, y2 + oy))
    cov = {}
    reach = hw + 1.0
    for (x1, y1, x2, y2) in segs:
        dx = x2 - x1
        dy = y2 - y1
        l2 = dx * dx + dy * dy
        bx0 = int(math.floor(min(x1, x2) - reach))
        bx1 = int(math.ceil(max(x1, x2) + reach))
        by0 = int(math.floor(min(y1, y2) - reach))
        by1 = int(math.ceil(max(y1, y2) + reach))
        for py in range(by0, by1 + 1):
            cy = py + 0.5
            for pxx in range(bx0, bx1 + 1):
                cx = pxx + 0.5
                if l2 > 0.0:
                    t = ((cx - x1) * dx + (cy - y1) * dy) / l2
                    if t < 0.0:
                        t = 0.0
                    elif t > 1.0:
                        t = 1.0
                    qx = x1 + t * dx - cx
                    qy = y1 + t * dy - cy
                else:
                    qx = x1 - cx
                    qy = y1 - cy
                a = hw + 0.5 - math.sqrt(qx * qx + qy * qy)
                if a > 0.0:
                    if a > 1.0:
                        a = 1.0
                    key = (pxx, py)
                    if a > cov.get(key, 0.0):
                        cov[key] = a
    return sorted((x, y, a) for (x, y), a in cov.items())
