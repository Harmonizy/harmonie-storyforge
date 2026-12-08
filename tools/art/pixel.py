"""Native 16-bit pixel art (owner 2026-12-08: the old flat/chibi style is cancelled).

Everything is drawn on a 180x320 grid (one cell = 6x6 screen px in the 1080x1920 frame) and written as an SVG of
crisp rects, so render.mjs, the camera moves and the fx-* motion classes keep working. Each scene is a few layers:
a static background, an optional parallax layer (fx-drift), the light (fx-flicker) and sprites (fx-breathe, alta/altb).

Look: dark blues and shadows, one accent colour (red by default, neon blue for robot stories), one light source per
scene with a hard-edged shaft, side-on 2D game view. ขจี keeps every identity_lock colour.
"""
from __future__ import annotations

import math
import os

GW, GH, CELL = 180, 320, 6

# 32-colour palette (keys are short names used by the drawing code)
C = {
    "void": "#0B0E1F", "night": "#131A33", "navy": "#1B2547", "slate": "#26335E", "steel": "#33437A", "dusk": "#4A5C9A",
    "sky": "#5E78B8", "mist": "#7A96D0", "plum": "#2A2140", "violet": "#463764",
    "white": "#F4F0E6", "silver": "#B8B4C8", "ash": "#6E6A86",
    "glow": "#FFE9A8", "gold": "#FFC94A", "amber": "#F2943A", "rust": "#A85A2A",
    "skin": "#FFE4C9", "blush": "#F3ACA0", "tan": "#D98E6A",
    "hair": "#FFE5A0", "hair2": "#DDB66B", "dkgreen": "#354824", "green": "#597C36", "lime": "#86A64E",
    "moss": "#3C5428", "brown": "#705038", "dkbrown": "#3C2A20", "trim": "#F4CF73",
    "red": "#C8202E", "dkred": "#8E1020", "hot": "#FF4A4A", "neon": "#18B4E8", "dkneon": "#0E5A7A", "ice": "#7FF0FF",
}
ACCENTS = {"red": ("dkred", "red", "hot"), "neon": ("dkneon", "neon", "ice")}


class Layer:
    """A sparse grid of colour names; draw with the helpers, then svg() merges runs into rects."""

    def __init__(self, cls: str = "", opacity: float = 1.0):
        self.px: dict[tuple[int, int], str] = {}
        self.cls, self.opacity = cls, opacity

    def dot(self, x, y, c):
        x, y = int(round(x)), int(round(y))
        if -40 <= x < GW + 40 and -40 <= y < GH + 40:
            self.px[(x, y)] = c

    def rect(self, x, y, w, h, c):
        for j in range(int(round(h))):
            for i in range(int(round(w))):
                self.dot(x + i, y + j, c)

    def ellipse(self, cx, cy, rx, ry, c, top_only=False):
        for j in range(-int(ry), int(ry) + 1):
            if top_only and j > 0:
                break
            half = rx * math.sqrt(max(0.0, 1 - (j / (ry + 0.5)) ** 2))
            for i in range(-int(half), int(half) + 1):
                self.dot(cx + i, cy + j, c)

    def poly(self, pts, c):
        """Fill a polygon (scanline)."""
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
                if (y1 <= y < y2) or (y2 <= y < y1):
                    xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for a, b in zip(xs[::2], xs[1::2]):
                for x in range(int(math.ceil(a)), int(math.floor(b)) + 1):
                    self.dot(x, y, c)

    def line(self, x1, y1, x2, y2, c):
        n = int(max(abs(x2 - x1), abs(y2 - y1))) + 1
        for k in range(n):
            t = k / max(1, n - 1)
            self.dot(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, c)

    def outline(self, c="void"):
        """16-bit sprite outline: a dark cell on every empty side of the drawing."""
        filled = set(self.px)
        for (x, y) in list(filled):
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if (x + dx, y + dy) not in filled:
                    self.px[(x + dx, y + dy)] = c

    def svg(self) -> str:
        rows: dict[int, list[tuple[int, str]]] = {}
        for (x, y), c in self.px.items():
            rows.setdefault(y, []).append((x, c))
        out = []
        for y, cells in rows.items():
            cells.sort()
            start, prev, col = cells[0][0], cells[0][0], cells[0][1]
            for x, c in cells[1:] + [(10**6, None)]:
                if x == prev + 1 and c == col:
                    prev = x
                    continue
                out.append(f'<rect x="{start}" y="{y}" width="{prev - start + 1}" height="1" fill="{C[col]}"/>')
                start, prev, col = x, x, c
        attrs = (f' class="{self.cls}"' if self.cls else "") + (f' opacity="{self.opacity}"' if self.opacity < 1 else "")
        return f'<g{attrs}>{"".join(out)}</g>'


def scene(*layers: Layer, zoom: int = 1, focus: tuple[int, int] = (90, 160)) -> str:
    """Compose layers. zoom 2 or 3 is a game-style close-up: every cell grows the same (12 or 18 px), centred on
    `focus` (a grid point, e.g. ขจี's face), so pixels stay uniform within the frame."""
    body = "".join(l.svg() for l in layers if l.px)
    k = CELL * zoom
    fx, fy = focus
    tx, ty = 540 - fx * k, 760 - fy * k  # focus lands at screen (540, 760), above the caption
    if zoom == 1:
        tx, ty = 0, 0
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 1920" shape-rendering="crispEdges">'
            f'<rect width="1080" height="1920" fill="{C["void"]}"/><g transform="translate({tx} {ty}) scale({k})">{body}</g></svg>')


def save(out: str, scenes: dict[int, str]):
    os.makedirs(out, exist_ok=True)
    for n, s in scenes.items():
        open(f"{out}/scene{n}.svg", "w").write(s)
    print(len(scenes), "scenes")


# ------------------------------------------------------------------ sets
FLOOR = 200  # horizon / floor line on the grid (screen y 1200), above the caption


def room(bg: Layer, light: Layer, accent="red", src="window", lx=130):
    """Side-on night room: navy brick wall, plank floor, accent skirting, ONE light source with a hard shaft."""
    dk, ac, hi = ACCENTS[accent]
    bg.rect(0, 0, GW, FLOOR, "night")
    for row in range(0, FLOOR, 8):
        off = 0 if (row // 8) % 2 == 0 else 8
        for x in range(-off, GW, 16):
            if (x * 3 + row) % 7 in (0, 3):
                bg.rect(x + 1, row + 1, 14, 6, "navy")
    bg.rect(0, FLOOR - 6, GW, 3, ac)
    bg.rect(0, FLOOR - 3, GW, 1, dk)
    bg.rect(0, FLOOR, GW, GH - FLOOR, "slate")
    for k in range(FLOOR + 6, GH, 9):
        bg.rect(0, k, GW, 1, "navy")
    if src == "window":
        bg.rect(lx - 20, 60, 40, 46, "dkbrown")
        bg.rect(lx - 17, 63, 34, 40, "mist")
        bg.rect(lx - 1, 63, 2, 40, "dkbrown")
        bg.rect(lx - 17, 82, 34, 2, "dkbrown")
        bg.ellipse(lx + 8, 72, 5, 5, "white")
        light.poly([(lx - 17, 106), (lx + 17, 106), (lx - 30, FLOOR + 40), (lx - 95, FLOOR + 40)], "mist")
    else:  # hanging lamp
        bg.rect(lx, 0, 1, 50, "dkbrown")
        bg.poly([(lx - 12, 62), (lx + 13, 62), (lx + 7, 50), (lx - 6, 50)], "gold")
        light.poly([(lx - 10, 62), (lx + 11, 62), (lx + 45, FLOOR + 40), (lx - 44, FLOOR + 40)], "glow")


def dust(layer: Layer, x=80, y=120):
    for dx, dy in ((-14, -8), (6, -20), (18, 4), (-4, 12), (12, 26), (-20, 22)):
        layer.dot(x + dx, y + dy, "glow")


def bed(l: Layer, x, y=FLOOR + 22, accent="red"):
    l.rect(x - 34, y - 14, 68, 14, ACCENTS[accent][1])
    l.rect(x - 34, y - 16, 68, 3, ACCENTS[accent][0])
    l.rect(x - 38, y - 26, 6, 30, "dkbrown")
    l.rect(x + 32, y - 20, 6, 24, "dkbrown")
    l.ellipse(x - 22, y - 18, 8, 3, "white")


# ------------------------------------------------------------------ ขจี (side-on 16-bit sprite, about 64 cells tall)
FACES = ("default", "happy", "surprised", "sad", "worried", "determined")
POSES = ("down", "cheer", "wave", "point", "think")


def khajee(l: Layer, x, y, face="default", pose="down", chick=True, blink=False, talk=False):
    """ขจี with feet at (x, y) on the grid. Identity lock: blond hair + ahoge, green eyes, forest-green beret and
    capelet with gold trim, red bow, clover pin, ivory shirt and socks, moss shorts, brown bag strap and shoes,
    Puifai the yellow chick on the beret."""
    # shoes, socks, shorts
    l.rect(x - 8, y - 3, 6, 3, "brown"); l.rect(x + 2, y - 3, 6, 3, "brown")
    l.rect(x - 7, y - 10, 4, 7, "white"); l.rect(x + 3, y - 10, 4, 7, "white")
    l.rect(x - 8, y - 17, 16, 7, "moss")
    # shirt and capelet
    l.rect(x - 7, y - 30, 14, 14, "white")
    l.poly([(x - 11, y - 24), (x + 11, y - 24), (x + 8, y - 33), (x - 8, y - 33)], "green")
    l.rect(x - 11, y - 24, 22, 1, "trim")
    l.rect(x - 2, y - 26, 2, 2, "trim")
    l.rect(x + 5, y - 29, 2, 2, "lime")  # clover pin
    l.rect(x - 3, y - 34, 6, 3, "red"); l.dot(x, y - 33, "dkred")  # bow
    l.line(x - 8, y - 32, x + 7, y - 18, "brown"); l.rect(x + 6, y - 20, 5, 5, "brown")  # bag strap + bag
    # arms (skin hands, green sleeves)
    arms = {"down": [((-10, -30), (-11, -19)), ((10, -30), (11, -19))],
            "cheer": [((-10, -31), (-15, -44)), ((10, -31), (15, -44))],
            "wave": [((-10, -30), (-11, -19)), ((10, -31), (16, -45))],
            "point": [((-10, -30), (-11, -19)), ((10, -29), (22, -30))],
            "think": [((-10, -30), (-11, -19)), ((10, -30), (4, -38))]}[pose]
    for (sx, sy), (hx, hy) in arms:
        l.line(x + sx, y + sy, x + hx, y + hy, "green"); l.line(x + sx + (1 if sx < 0 else -1), y + sy, x + hx + (1 if sx < 0 else -1), y + hy, "green")
        l.rect(x + hx - 1, y + hy - 1, 3, 3, "skin")
    # head
    hy = y - 46
    l.ellipse(x, hy, 13, 12, "skin")
    l.ellipse(x, hy - 3, 14, 10, "hair", top_only=True)
    l.rect(x - 12, hy - 5, 24, 3, "hair")  # fringe band with a few strands
    for i, d in ((-10, 2), (-6, 3), (-1, 2), (3, 3), (8, 2)):
        l.rect(x + i, hy - 2, 2, d, "hair")
    l.rect(x - 14, hy - 4, 3, 13, "hair"); l.rect(x + 11, hy - 4, 3, 13, "hair")
    l.rect(x - 14, hy + 5, 3, 4, "hair2"); l.rect(x + 11, hy + 5, 3, 4, "hair2")
    l.rect(x - 10, hy - 8, 6, 1, "white")  # shine
    l.line(x + 1, hy - 13, x + 4, hy - 19, "hair"); l.line(x + 4, hy - 19, x + 7, hy - 18, "hair")  # ahoge
    # beret with gold trim, tilted
    l.ellipse(x - 3, hy - 12, 12, 4, "green"); l.rect(x - 13, hy - 9, 20, 1, "trim"); l.dot(x - 3, hy - 16, "dkgreen")
    if chick:  # Puifai
        l.ellipse(x + 8, hy - 17, 4, 3, "gold"); l.ellipse(x + 10, hy - 21, 3, 3, "gold")
        l.dot(x + 11, hy - 22, "void"); l.rect(x + 13, hy - 21, 2, 1, "amber")
    # face
    ey = hy + 2
    if blink or face == "happy":
        for ex in (x - 6, x + 3):
            l.rect(ex, ey + 1, 4, 1, "dkgreen"); l.dot(ex, ey + 2, "dkgreen"); l.dot(ex + 3, ey + 2, "dkgreen")
    else:
        big = 1 if face == "surprised" else 0
        for ex in (x - 6, x + 3):
            l.rect(ex, ey - big, 3, 4 + big, "green"); l.rect(ex, ey - big, 3, 1, "dkgreen"); l.dot(ex, ey + 1, "white")
    brows = {"worried": ((-6, -3, -3, -4), (3, -4, 6, -3)), "sad": ((-6, -3, -3, -4), (3, -4, 6, -3)),
             "determined": ((-6, -4, -3, -3), (3, -3, 6, -4)), "surprised": ((-6, -5, -3, -5), (3, -5, 6, -5))}
    for bx1, by1, bx2, by2 in brows.get(face, ()):
        l.line(x + bx1, ey + by1, x + bx2, ey + by2, "hair2")
    l.rect(x - 9, ey + 4, 2, 1, "blush"); l.rect(x + 7, ey + 4, 2, 1, "blush")
    my = ey + 7
    mouth = {"happy": [(-2, 0), (-1, 1), (0, 1), (1, 1), (2, 0)], "surprised": [(-1, 0), (0, 0), (-1, 1), (0, 1)],
             "sad": [(-2, 1), (-1, 0), (0, 0), (1, 0), (2, 1)], "worried": [(-2, 1), (-1, 0), (0, 1), (1, 0), (2, 1)]}
    pts = mouth.get(face, [(-1, 0), (0, 0), (1, 0)])
    if talk:
        pts = [(-1, 0), (0, 0), (1, 0), (-1, 1), (0, 1), (1, 1)]
    for mx, mmy in pts:
        l.dot(x + mx, my + mmy, "dkred")
    l.outline("void")
    l.rect(x - 10, y + 2, 20, 1, "navy")  # shadow
