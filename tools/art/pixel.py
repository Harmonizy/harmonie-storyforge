"""Native 16-bit pixel art (owner 2026-12-08: the old flat/chibi style is cancelled).

Everything is drawn pixel by pixel on a 180x320 grid (one cell = 6x6 screen px in the 1080x1920 frame) with per-pixel
shading, translucent light and texture; each layer is embedded as a crisp PNG inside the scene SVG, so render.mjs, the camera moves and the fx-* motion classes keep working. Each scene is a few layers:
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
    "red": "#C8202E", "dkred": "#8E1020", "hot": "#FF4A4A", "lavender": "#B7A6E8", "neon": "#18B4E8", "dkneon": "#0E5A7A", "ice": "#7FF0FF",
}
ACCENTS = {"red": ("dkred", "red", "hot"), "neon": ("dkneon", "neon", "ice")}


import base64
import io
import random

LIGHT = [130, 80, "glow"]
NOIR = {"on": False, "shadow": "#0A0B16", "bg": .6, "prop": .25, "sprite": .08}


def noir(on=True):
    """House look from the owner's reference clip (2026-12-08): near-black indigo room, ONE red light with slatted
    stripes and a soft bloom, red rim light on the sprites. Call before drawing; sets keep their shapes but sink
    into shadow, and noir_light() supplies the light."""
    NOIR["on"] = on  # the scene's one light source (grid x, y, colour); sets update it, sprites shade from it


def rgb(c):
    if isinstance(c, tuple):
        return c[:3]
    h = C.get(c, c).lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mix(a, b, t):
    a, b = rgb(a), rgb(b)
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


class Layer:
    """A sparse grid of pixels (colour name or rgb, with alpha). svg() writes it as ONE crisp embedded PNG, so the
    art can use per-pixel shading, translucent light and texture instead of flat vector shapes."""

    def __init__(self, cls: str = "", opacity: float = 1.0):
        self.px: dict[tuple[int, int], tuple] = {}
        self.cls, self.opacity = cls, opacity
        self.role = None  # "sprite" / "prop" (noir darkens backgrounds most, sprites least)

    def dot(self, x, y, c, a=1.0):
        x, y = int(round(x)), int(round(y))
        if not (-40 <= x < GW + 40 and -40 <= y < GH + 40):
            return
        col = rgb(c)
        old = self.px.get((x, y))
        if a < 1 and old is not None:  # stack translucent strokes (light bands)
            a2 = old[3] + a * (1 - old[3])
            col = mix(old[:3], col, a / a2) if a2 else col
            a = a2
        self.px[(x, y)] = (*col, a)

    def rect(self, x, y, w, h, c, a=1.0):
        for j in range(int(round(h))):
            for i in range(int(round(w))):
                self.dot(x + i, y + j, c, a)

    def ellipse(self, cx, cy, rx, ry, c, top_only=False, a=1.0):
        for j in range(-int(ry), int(ry) + 1):
            if top_only and j > 0:
                break
            half = rx * math.sqrt(max(0.0, 1 - (j / (ry + 0.5)) ** 2))
            for i in range(-int(half), int(half) + 1):
                self.dot(cx + i, cy + j, c, a)

    def poly(self, pts, c, a=1.0):
        """Fill a polygon (scanline)."""
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
                if (y1 <= y < y2) or (y2 <= y < y1):
                    xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for p0, p1 in zip(xs[::2], xs[1::2]):
                for x in range(int(math.ceil(p0)), int(math.floor(p1)) + 1):
                    self.dot(x, y, c, a)

    def line(self, x1, y1, x2, y2, c, a=1.0):
        n = int(max(abs(x2 - x1), abs(y2 - y1))) + 1
        for k in range(n):
            t = k / max(1, n - 1)
            self.dot(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, c, a)

    def shade(self, light=None):
        """16-bit volume: a lit rim on the side facing the scene's light, two shadow bands on the far side."""
        lx, ly, lc = light or LIGHT
        solid = {p for p, v in self.px.items() if v[3] >= 1}
        if not solid:
            return
        cx = sum(p[0] for p in solid) / len(solid)
        cy = sum(p[1] for p in solid) / len(solid)
        dx, dy = lx - cx, ly - cy
        n = math.hypot(dx, dy) or 1
        sx, sy = round(dx / n), round(dy / n)
        if sx == sy == 0:
            sy = -1
        new = {}
        for (x, y) in solid:
            v = self.px[(x, y)][:3]
            if (x + sx, y + sy) not in solid:
                new[(x, y)] = mix(v, lc, .55 if NOIR["on"] else .38)
            elif (x - sx, y - sy) not in solid:
                new[(x, y)] = mix(v, "void", .42)
            elif (x - 2 * sx, y - 2 * sy) not in solid:
                new[(x, y)] = mix(v, "void", .22)
        for p, v in new.items():
            self.px[p] = (*v, 1.0)

    def outline(self, c="void", shade=True):
        """Shade from the light, then a selective outline: each edge cell is a deep shade of the colour it borders."""
        if shade:
            self.shade()
        filled = {p for p, v in self.px.items() if v[3] >= 1}
        add = {}
        for (x, y) in filled:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                q = (x + dx, y + dy)
                if q not in filled and q not in add:
                    add[q] = mix(self.px[(x, y)][:3], c, .78)
        for q, v in add.items():
            self.px[q] = (*v, 1.0)

    def shadow(self, x, y, w):
        """Soft contact shadow under feet (translucent, two bands)."""
        self.ellipse(x, y + 1, w, 2, "void", a=.28)
        self.ellipse(x, y + 1, w - 3, 1, "void", a=.25)

    def svg(self) -> str:
        if not self.px:
            return ""
        from PIL import Image
        xs = [p[0] for p in self.px]; ys = [p[1] for p in self.px]
        x0, y0 = min(xs), min(ys)
        im = Image.new("RGBA", (max(xs) - x0 + 1, max(ys) - y0 + 1))
        put = im.putpixel
        k = 0.0
        if NOIR["on"] and not any(c in self.cls for c in ("fx-flicker", "fx-pulse", "nolight")):
            k = NOIR.get(self.role or "bg", NOIR["bg"])
        for (x, y), (r, g, b, a) in self.px.items():
            if k:
                r, g, b = mix((r, g, b), NOIR["shadow"], k)
            put((x - x0, y - y0), (r, g, b, round(255 * a * self.opacity)))
        buf = io.BytesIO(); im.save(buf, "PNG", optimize=True)
        data = base64.b64encode(buf.getvalue()).decode()
        attrs = f' class="{self.cls}"' if self.cls else ""
        return (f'<g{attrs}><g transform="__T__"><image x="{x0}" y="{y0}" width="{im.width}" height="{im.height}" '
                f'style="image-rendering:pixelated" preserveAspectRatio="none" href="data:image/png;base64,{data}"/></g></g>')


# ------------------------------------------------------------------ light and atmosphere helpers
def beam(l: Layer, top, bottom, c="glow", bands=3, a=.11):
    """A hard-edged light shaft: top=(x0, x1, y), bottom=(x0, x1, y); nested bands make a brighter core."""
    (t0, t1, ty), (b0, b1, by) = top, bottom
    for k in range(bands):
        f = k / bands * .5
        l.poly([(t0 + (t1 - t0) * f, ty), (t1 - (t1 - t0) * f, ty), (b1 - (b1 - b0) * f, by), (b0 + (b1 - b0) * f, by)], c, a)


def halo(l: Layer, x, y, r, c="glow", bands=3, a=.14):
    for k in range(bands):
        rr = r * (1 - k / bands)
        l.ellipse(x, y, rr, rr, c, a=a)


def pool(l: Layer, x, y, rx, c="glow", a=.16):
    """Light pool on the floor under a source."""
    for k in range(3):
        l.ellipse(x, y, rx * (1 - k * .3), max(2, rx * .18 * (1 - k * .3)), c, a=a)


def vgrad(l: Layer, y0, y1, cols):
    """Vertical gradient in hard bands (no dithering) through a list of colours."""
    n = (len(cols) - 1) * 3
    h = (y1 - y0) / (n + 1)
    for k in range(n + 1):
        seg, t = divmod(k, 3)
        c = cols[-1] if seg >= len(cols) - 1 else mix(cols[seg], cols[seg + 1], t / 3)
        l.rect(0, y0 + round(k * h), GW, round((k + 1) * h) - round(k * h), c)


def stars(l: Layer, n=26, ymax=110, seed=3):
    r = random.Random(seed)
    for _ in range(n):
        x, y = r.randrange(GW), r.randrange(ymax)
        l.dot(x, y, "white" if r.random() < .4 else "silver")
        if r.random() < .15:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                l.dot(x + dx, y + dy, "dusk")


def planks(l: Layer, top=None, base="slate", seed=5):
    """Wooden floor in perspective-free side view: planks with varied tone, lit top edges and dark gaps."""
    top = FLOOR if top is None else top
    r = random.Random(seed)
    y, hgt = top, 5
    while y < GH:
        tone = mix(base, "void", r.choice((0, .08, .16)))
        l.rect(0, y, GW, hgt, tone)
        l.rect(0, y, GW, 1, mix(tone, "mist", .18))
        x = r.randrange(-30, 0)
        while x < GW:
            x += r.randrange(26, 50)
            l.rect(x, y, 1, hgt, mix(tone, "void", .45))
        y += hgt
        hgt = min(14, hgt + 1)


def bricks(l: Layer, y0=0, y1=None, base="navy", mortar="night", seed=7):
    y1 = FLOOR if y1 is None else y1
    r = random.Random(seed)
    l.rect(0, y0, GW, y1 - y0, mortar)
    for row in range(y0, y1, 8):
        off = 0 if ((row - y0) // 8) % 2 == 0 else 8
        for x in range(-off, GW, 16):
            tone = mix(base, r.choice(("void", "steel", base)), r.choice((0, .12, .22)))
            l.rect(x + 1, row + 1, 14, 6, tone)
            l.rect(x + 1, row + 1, 14, 1, mix(tone, "dusk", .35))
            l.rect(x + 1, row + 6, 14, 1, mix(tone, "void", .3))


def vignette(l: Layer):
    for k, a in ((0, .3), (6, .18), (12, .1)):
        l.rect(k, 0, 6, GH, "void", a); l.rect(GW - 6 - k, 0, 6, GH, "void", a)


def scene(*layers, zoom: int = 1, focus: tuple[int, int] = (90, 160)) -> str:
    """Compose layers. zoom 2 or 3 is a game-style close-up: every cell grows the same (12 or 18 px), centred on
    `focus` (a grid point, e.g. ขจี's face), so pixels stay uniform within the frame."""
    v = Layer(); vignette(v)
    body = "".join(l if isinstance(l, str) else l.svg() for l in (*layers, v) if isinstance(l, str) or l.px)
    k = CELL * zoom
    fx, fy = focus
    tx, ty = 540 - fx * k, 760 - fy * k  # focus lands at screen (540, 760), above the caption
    if zoom == 1:
        tx, ty = 0, 0
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 1920" shape-rendering="crispEdges">'
            f'<rect width="1080" height="1920" fill="{C["void"]}"/>{body.replace("__T__", f"translate({tx} {ty}) scale({k})")}</svg>')


def save(out: str, scenes: dict[int, str]):
    os.makedirs(out, exist_ok=True)
    for n, s in scenes.items():
        open(f"{out}/scene{n}.svg", "w").write(s)
    print(len(scenes), "scenes")


def write_palettes(folder="render"):
    """render's pixel filter snaps every frame to a palette: build it from C plus the lit/shadow mixes the art
    uses (up to 256 colours, 16x16 PNG), so shading and translucent light survive the snap."""
    from PIL import Image
    cols = []
    for name in C:
        for c in (rgb(name), mix(name, "glow", .3), mix(name, "void", .22), mix(name, "void", .42),
                  mix(name, NOIR["shadow"], .5), mix(name, "hot", .38), mix(name, NOIR["shadow"], .22)):
            if c not in cols:
                cols.append(c)
    cols = cols[:256]
    im = Image.new("RGB", (16, 16))
    im.putdata([cols[i % len(cols)] for i in range(256)])
    for acc in ACCENTS:
        im.save(f"{folder}/palette-{acc}.png")
    return len(cols)


# ------------------------------------------------------------------ sets
FLOOR = 200  # horizon / floor line on the grid (screen y 1200), above the caption


def room(bg: Layer, light: Layer, accent="red", src="window", lx=130):
    """Side-on night room: textured brick wall, plank floor, accent skirting, ONE light source with a hard shaft."""
    dk, ac, hi = ACCENTS[accent]
    bricks(bg)
    bg.rect(0, FLOOR - 6, GW, 3, ac); bg.rect(0, FLOOR - 6, GW, 1, hi); bg.rect(0, FLOOR - 3, GW, 3, dk)
    planks(bg)
    if src == "window":
        LIGHT[:] = [lx, 80, "mist"]
        bg.rect(lx - 21, 59, 42, 48, "dkbrown"); vgrad_box(bg, lx - 17, 63, 34, 40, ("night", "steel", "sky"))
        bg.rect(lx - 1, 63, 2, 40, "dkbrown"); bg.rect(lx - 17, 82, 34, 2, "dkbrown")
        bg.ellipse(lx + 8, 72, 4, 4, "white"); bg.rect(lx - 23, 106, 46, 3, "brown")
        beam(light, (lx - 17, lx + 17, 106), (lx - 100, lx - 30, FLOOR + 40), "mist", a=.1)
        pool(light, lx - 64, FLOOR + 30, 40, "mist")
    else:  # hanging lamp
        LIGHT[:] = [lx, 58, "glow"]
        bg.rect(lx, 0, 1, 50, "dkbrown")
        bg.poly([(lx - 12, 62), (lx + 13, 62), (lx + 7, 50), (lx - 6, 50)], "gold"); bg.rect(lx - 12, 60, 26, 2, "amber")
        bg.rect(lx - 3, 62, 7, 2, "white")
        halo(light, lx, 58, 26)
        beam(light, (lx - 10, lx + 11, 63), (lx - 46, lx + 47, FLOOR + 40), "glow")
        pool(light, lx, FLOOR + 36, 46)


def vgrad_box(l: Layer, x, y, w, h, cols):
    t = Layer(); vgrad(t, 0, h, cols)
    for (i, j), v in t.px.items():
        if i < w:
            l.dot(x + i, y + j, v[:3])


def dust(layer: Layer, x=None, y=None):
    """Floating motes inside the light shaft (put the layer on fx-drift)."""
    x = LIGHT[0] if x is None else x
    y = LIGHT[1] + 50 if y is None else y
    for dx, dy in ((-14, -8), (6, -20), (18, 4), (-4, 12), (12, 26), (-20, 22), (2, 40), (-26, 44)):
        layer.dot(x + dx, y + dy, "glow", .8)


def bed(l: Layer, x, y=FLOOR + 22, accent="red"):
    l.rect(x - 34, y - 14, 68, 14, ACCENTS[accent][1])
    l.rect(x - 34, y - 16, 68, 3, ACCENTS[accent][0])
    l.rect(x - 38, y - 26, 6, 30, "dkbrown")
    l.rect(x + 32, y - 20, 6, 24, "dkbrown")
    l.ellipse(x - 22, y - 18, 8, 3, "white")


# ------------------------------------------------------------------ ขจี (side-on 16-bit sprite, about 64 cells tall)
FACES = ("default", "happy", "surprised", "sad", "worried", "determined")
POSES = ("down", "cheer", "wave", "point", "think", "walk")


def khajee(l: Layer, x, y, face="default", pose="down", chick=False, blink=False, talk=False, step=None, facing=0):
    """ขจี with feet at (x, y) on the grid. Identity lock: blond hair + ahoge, green eyes, forest-green beret and
    capelet with gold trim, red bow, clover pin, ivory shirt and socks, moss shorts, brown bag strap and shoes,
    Puifai is her own sprite now (owner 2026-12-08): draw her with puifai(), on the beret with
    puifai(l, *beret_top(x, y)) or anywhere else."""
    # shoes, socks, shorts
    # step = walk-cycle frame 0..3 (0: left foot up, 1: passing, 2: right foot up, 3: passing; body rises on 1 and 3)
    fy = y
    lift = (3 if step == 0 else 0, 3 if step == 2 else 0)
    if step in (1, 3):
        y -= 1
    if step is not None and facing:  # side walk: legs scissor front/back
        f = facing
        feet = {0: (6, -5), 1: (1, -1), 2: (-5, 6), 3: (-1, 1)}[step]
        up = {1: (0, 2), 3: (2, 0)}.get(step, (0, 0))
        legs = sorted(zip(feet, up), key=lambda d: d[0])  # the back leg first, darker, the front one over it
        for (dx, u), sock, shoe in zip(legs, (mix("white", "ash", .45), "white"), ("dkbrown", "brown")):
            ax = x - 2 + dx * f
            for t in range(4):
                l.line(x - 2 + t, y - 10, ax + t, fy - 3 - u, sock)
            l.rect(ax - (1 if f < 0 else 0), fy - 3 - u, 5, 3, shoe)
    else:
        for (sx, kx), u in zip(((-8, -7), (2, 3)), lift):
            l.rect(x + sx, fy - 3 - u, 6, 3, "brown")
            l.rect(x + kx, y - 10, 4, fy - 3 - u - (y - 10), "white")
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
            "think": [((-10, -30), (-11, -19)), ((10, -30), (4, -38))],
            "walk": {0: [((-10, -30), (-12 + 2 * facing, -25)), ((10, -30), (12 + 2 * facing, -18))],
                     2: [((-10, -30), (-12 + 2 * facing, -18)), ((10, -30), (12 + 2 * facing, -25))]}
            .get(step, [((-10, -30), (-11, -19)), ((10, -30), (11, -19))])}[pose]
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
    ah = -1 if facing < 0 else 1  # ahoge points back when walking
    l.line(x + ah, hy - 13, x + 4 * ah * (-1 if facing else 1), hy - 19, "hair"); l.line(x + 4 * ah * (-1 if facing else 1), hy - 19, x + 7 * ah * (-1 if facing else 1), hy - 18, "hair")  # ahoge
    # beret with gold trim, tilted
    l.ellipse(x - 3, hy - 12, 12, 4, "green"); l.rect(x - 13, hy - 9, 20, 1, "trim"); l.dot(x - 3, hy - 16, "dkgreen")
    # face
    fx = x + 2 * facing  # face turns toward the walking direction
    ey = hy + 2
    if blink or face == "happy":
        for ex in (fx - 6, fx + 3):
            l.rect(ex, ey + 1, 4, 1, "dkgreen"); l.dot(ex, ey + 2, "dkgreen"); l.dot(ex + 3, ey + 2, "dkgreen")
    else:
        big = 1 if face == "surprised" else 0
        for ex in (fx - 6, fx + 3):
            l.rect(ex, ey - big, 3, 4 + big, "green"); l.rect(ex, ey - big, 3, 1, "dkgreen"); l.dot(ex, ey + 1, "white")
    brows = {"worried": ((-6, -3, -3, -4), (3, -4, 6, -3)), "sad": ((-6, -3, -3, -4), (3, -4, 6, -3)),
             "determined": ((-6, -4, -3, -3), (3, -3, 6, -4)), "surprised": ((-6, -5, -3, -5), (3, -5, 6, -5))}
    for bx1, by1, bx2, by2 in brows.get(face, ()):
        l.line(fx + bx1, ey + by1, fx + bx2, ey + by2, "hair2")
    l.rect(fx - 9, ey + 4, 2, 1, "blush"); l.rect(fx + 7, ey + 4, 2, 1, "blush")
    my = ey + 7
    mouth = {"happy": [(-2, 0), (-1, 1), (0, 1), (1, 1), (2, 0)], "surprised": [(-1, 0), (0, 0), (-1, 1), (0, 1)],
             "sad": [(-2, 1), (-1, 0), (0, 0), (1, 0), (2, 1)], "worried": [(-2, 1), (-1, 0), (0, 1), (1, 0), (2, 1)]}
    pts = mouth.get(face, [(-1, 0), (0, 0), (1, 0)])
    if talk:
        pts = [(-1, 0), (0, 0), (1, 0), (-1, 1), (0, 1), (1, 1)]
    for mx, mmy in pts:
        l.dot(fx + mx, my + mmy, "dkred")
    l.outline("void")
    l.shadow(x, fy, 11)


def beret_top(x, y):
    """Where Puifai sits when she rides on ขจี's beret (ขจี's feet at x, y)."""
    return x - 2, y - 61


# ------------------------------------------------------------------ Puifai (her own sprite, owner 2026-12-08)
def puifai(l: Layer, x, y, pose="stand", facing=1, blink=False):
    """Puifai the fluffy yellow chick, feet at (x, y), about 14 cells tall. Poses: stand, flap, sleep, peck, cheer."""
    f = facing
    if pose == "sleep":
        l.ellipse(x, y - 5, 7, 5, "gold"); l.ellipse(x - 2 * f, y - 7, 3, 2, "glow")
        l.rect(x + 2 * f - (1 if f < 0 else 0), y - 7, 3, 1, "dkbrown")
        l.outline("void"); return
    by = y - 6
    l.ellipse(x, by, 7, 5, "gold"); l.ellipse(x - 2 * f, by + 1, 4, 3, "glow")  # body + fluffy belly
    hx, hy = x + 3 * f, by - 7 - (2 if pose == "cheer" else 0)
    l.ellipse(hx, hy, 5, 5, "gold"); l.dot(hx - 2 * f, hy - 6, "gold"); l.dot(hx - 1 * f, hy - 7, "gold")  # head + tuft
    if blink:
        l.rect(hx + 1 * f - (1 if f < 0 else 0), hy - 1, 2, 1, "void")
    else:
        l.rect(hx + 1 * f - (1 if f < 0 else 0), hy - 2, 2, 2, "void"); l.dot(hx + 1 * f, hy - 2, "white")
    l.rect(hx + 5 * f - (2 if f < 0 else 0), hy, 3, 2, "amber")  # beak
    if pose == "peck":
        l.rect(hx + 5 * f - (2 if f < 0 else 0), hy + 2, 3, 1, "amber")
    l.dot(hx + 3 * f, hy + 2, "blush")
    wing = {"flap": [(-6, -9), (-8, -11), (-9, -12)], "cheer": [(-6, -9), (-7, -12), (-6, -14)]}.get(pose)
    if wing:
        for wx, wy in wing:
            l.rect(x + wx * f - (2 if f > 0 else 0), y + wy, 3, 2, "gold")
    else:
        l.ellipse(x - 2 * f, by, 3, 2, "hair2")
    l.rect(x - 2, y - 1, 1, 1, "amber"); l.rect(x + 1, y - 1, 1, 1, "amber")  # feet
    l.outline("void")


# ------------------------------------------------------------------ cast (16-bit sprites, outlined)
OUTFITS = {  # hair, hair style, top, bottom, skin, height (cells)
    "mom":     ("dkbrown", "bob",   "hot",    "sky",   "skin", 70),
    "grandma": ("silver",  "bun",   "violet", "white", "tan",  66),
    "dad":     ("void",    "short", "amber",  "slate", "tan",  74),
    "kid":     ("brown",   "short", "amber",  "neon",  "skin", 54),
    "uncle":   ("dkbrown", "cap",   "white",  "sky",   "tan",  72),
    "rider":   ("void",    "helmet", "dkgreen", "slate", "tan", 74),
}
ARMS = {"down": [((-1, -0.62), (-1.1, -0.42)), ((1, -0.62), (1.1, -0.42))],
        "wave": [((-1, -0.62), (-1.1, -0.42)), ((1, -0.63), (1.5, -0.86))],
        "point": [((-1, -0.62), (-1.1, -0.42)), ((1, -0.6), (2.2, -0.62))],
        "open": [((-1, -0.62), (-1.9, -0.55)), ((1, -0.62), (1.9, -0.55))],
        "hold": [((-1, -0.62), (-0.3, -0.5)), ((1, -0.62), (0.3, -0.5))],
        "hips": [((-1, -0.62), (-1.5, -0.5)), ((1, -0.62), (1.5, -0.5))],
        "cheer": [((-1, -0.63), (-1.4, -0.88)), ((1, -0.63), (1.4, -0.88))],
        "heart": [((-1, -0.62), (-0.2, -0.56)), ((1, -0.62), (0.2, -0.56))]}


def person(l: Layer, x, y, kind="mom", face="happy", pose="down", talk=False, blink=False, ghost=False):
    """A cast member (mom, grandma, dad, kid, uncle), feet at (x, y). Faces: happy, laugh, surprised, worried,
    angry, sad, default. Poses: down, wave, point, open, hold, hips, cheer, heart. ghost=True: pale and floating."""
    hair, style, top, bottom, skin, h = OUTFITS[kind]
    if ghost:
        top, bottom, skin = "silver", "mist", "white"
        y -= 6
    w = max(7, round(h * 0.12))  # half body width
    if not ghost:
        l.rect(x - w + 1, y - 3, w - 2, 3, "dkbrown"); l.rect(x + 2, y - 3, w - 2, 3, "dkbrown")  # shoes
    legs = round(h * 0.2)
    skirt = kind in ("grandma", "mom") or ghost
    if skirt:
        l.poly([(x - w - 2, y - 3), (x + w + 2, y - 3), (x + w, y - 3 - legs - 8), (x - w, y - 3 - legs - 8)], bottom)
    else:
        l.rect(x - w + 1, y - 3 - legs, w - 2, legs, bottom); l.rect(x + 2, y - 3 - legs, w - 2, legs, bottom)
        l.rect(x - w, y - 3 - legs - 4, 2 * w, 5, bottom)
    ty = y - 3 - legs - 4
    tb = round(h * 0.26)
    l.rect(x - w, ty - tb, 2 * w, tb, top)
    if kind == "uncle":
        l.rect(x - w + 2, ty - tb + 4, 2 * w - 4, tb - 2, "blush")  # apron
    if kind == "grandma":
        for k in range(3):
            l.dot(x, ty - tb + 4 + k * 5, "white")
    for (sx, sy), (hx, hy) in ARMS[pose]:
        ax, ay = x + sx * w, y + sy * h
        bx, by = x + hx * w, y + hy * h
        l.line(ax, ay, bx, by, top); l.line(ax + (1 if sx < 0 else -1), ay, bx + (1 if sx < 0 else -1), by, top)
        l.rect(bx - 1, by - 1, 3, 3, skin)
    # head
    r = round(h * 0.16)
    hy = ty - tb - r + 2
    l.rect(x - 2, ty - tb - 2, 4, 3, skin)
    l.ellipse(x, hy, r, r, skin)
    if style == "bob":
        l.ellipse(x, hy - 2, r + 2, r, hair, top_only=True); l.rect(x - r - 2, hy - 2, 4, r + 2, hair); l.rect(x + r - 1, hy - 2, 4, r + 2, hair)
        l.rect(x - r, hy - r + 1, 2 * r, 3, hair)
    elif style == "bun":
        l.ellipse(x, hy - 2, r + 2, r, hair, top_only=True); l.rect(x - r - 2, hy - 2, 3, 6, hair); l.rect(x + r, hy - 2, 3, 6, hair)
        l.ellipse(x, hy - r - 2, 5, 4, hair)
        l.rect(x - 7, hy, 6, 4, "void"); l.rect(x + 2, hy, 6, 4, "void"); l.rect(x - 6, hy + 1, 4, 2, "mist"); l.rect(x + 3, hy + 1, 4, 2, "mist")  # glasses
    elif style == "cap":
        l.ellipse(x, hy - 4, r + 1, r - 2, "white", top_only=True); l.rect(x, hy - 5, r + 6, 2, "white"); l.rect(x - r, hy - 4, 2 * r, 1, "sky")
    elif style == "helmet":  # open-face helmet with a visor strip
        l.ellipse(x, hy - 2, r + 3, r + 1, "void", top_only=True); l.rect(x - r - 3, hy - 2, 4, r, "void"); l.rect(x + r, hy - 2, 4, r, "void")
        l.rect(x - r, hy - r, 2 * r, 2, "steel"); l.dot(x + r - 2, hy - r + 3, "silver")
    else:  # short
        l.ellipse(x, hy - 3, r + 1, r - 1, hair, top_only=True); l.rect(x - r - 1, hy - 3, 2, 5, hair); l.rect(x + r, hy - 3, 2, 5, hair)
    ey = hy + 1
    if style != "bun":
        if blink or face == "laugh":
            for ex in (x - 5, x + 3):
                l.rect(ex, ey + 1, 3, 1, "void")
        else:
            big = 1 if face == "surprised" else 0
            for ex in (x - 5, x + 3):
                l.rect(ex, ey - big, 2, 3 + big, "void"); l.dot(ex, ey - big, "white")
    brows = {"angry": ((-6, -3, -3, -1), (3, -1, 6, -3)), "worried": ((-6, -1, -3, -3), (3, -3, 6, -1)),
             "sad": ((-6, -1, -3, -3), (3, -3, 6, -1))}
    for bx1, by1, bx2, by2 in brows.get(face, ()):
        l.line(x + bx1, ey + by1, x + bx2, ey + by2, "void" if hair != "void" else "dkbrown")
    l.rect(x - 7, ey + 4, 2, 1, "blush"); l.rect(x + 6, ey + 4, 2, 1, "blush")
    my = ey + 6
    m = {"happy": [(-2, 0), (-1, 1), (0, 1), (1, 1), (2, 0)], "laugh": [(-2, 0), (-1, 0), (0, 0), (1, 0), (2, 0), (-1, 1), (0, 1), (1, 1)],
         "surprised": [(0, 0), (0, 1), (1, 0), (1, 1)], "sad": [(-2, 1), (-1, 0), (0, 0), (1, 0), (2, 1)],
         "worried": [(-2, 1), (-1, 0), (0, 1), (1, 0), (2, 1)], "angry": [(-2, 1), (-1, 0), (0, 0), (1, 0), (2, 1)]}.get(face, [(-1, 0), (0, 0), (1, 0)])
    if talk:
        m = [(-1, 0), (0, 0), (1, 0), (-1, 1), (0, 1), (1, 1)]
    for mx, mmy in m:
        l.dot(x + mx, my + mmy, "dkred")
    l.outline("void" if not ghost else "dusk")
    if not ghost:
        l.shadow(x, y, w + 2)


# ------------------------------------------------------------------ motion helpers (two-frame sprites)
def group(cls: str, *parts) -> str:
    return f'<g class="{cls}">' + "".join(p if isinstance(p, str) else p.svg() for p in parts) + "</g>"


def anim(draw, a: dict, b: dict | None = None, cls: str = "") -> str:
    """Two sprite frames swapping every 0.7 s (alta/altb). draw(layer, **kw); b defaults to a with blink=True."""
    la, lb = Layer("alta"), Layer("altb")
    la.role = lb.role = "sprite"
    draw(la, **a)
    draw(lb, **(b if b is not None else {**a, "blink": True}))
    return group(cls, la, lb) if cls else la.svg() + lb.svg()


def K(x, y, face="default", pose="down", face_b=None, pose_b=None, cls="", talk=False, puifai_on=False):
    """ขจี in one line: two frames (blink, or a second face/pose), optional motion class, optional Puifai on the beret."""
    a = {"x": x, "y": y, "face": face, "pose": pose, "talk": talk}
    b = None if face_b is None and pose_b is None else {**a, "face": face_b or face, "pose": pose_b or pose, "talk": False}
    out = anim(khajee, a, b, cls)
    if puifai_on:
        px, py = beret_top(x, y)
        out += anim(puifai, {"x": px, "y": py})
    return out


def walk(x, y, face="happy", cls="fx-stroll", puifai_on=False, talk=False, facing=None):
    """ขจี walking: a 4-frame cycle (wf0..wf3, 0.6 s, two steps) inside a group that carries the move across the
    set. cls: fx-stroll (left to right, 80 cells in 7 s), fx-stroll-l (right to left), or "" to walk on the spot."""
    if facing is None:
        facing = {"fx-stroll": 1, "fx-stroll-l": -1}.get(cls, 0)
    out = ""
    for k in range(4):
        l = Layer(f"wf{k}"); l.role = "sprite"
        khajee(l, x, y, face, "walk", talk=talk and k % 2 == 0, step=k, facing=facing)
        out += l.svg()
        if puifai_on:
            pl = Layer(f"wf{k}"); pl.role = "sprite"
            puifai(pl, *beret_top(x, y - (1 if k % 2 else 0)), pose="flap" if k % 2 else "stand", facing=facing or 1)
            out += pl.svg()
    return group(cls, out) if cls else out


def PF(x, y, pose="stand", pose_b=None, facing=1, cls="fx-hop"):
    """Puifai in one line."""
    return anim(puifai, {"x": x, "y": y, "pose": pose, "facing": facing}, {"x": x, "y": y, "pose": pose_b or pose, "facing": facing, "blink": pose_b is None}, cls)


def P(x, y, kind="mom", face="happy", pose="down", face_b=None, pose_b=None, talk=False, ghost=False, cls=""):
    """A cast member in one line (talk=True alternates an open mouth)."""
    a = {"x": x, "y": y, "kind": kind, "face": face, "pose": pose, "ghost": ghost, "talk": talk}
    b = {**a, "face": face_b or face, "pose": pose_b or pose, "talk": False, "blink": face_b is None and pose_b is None and not talk}
    return anim(person, a, b, cls or ("fx-float" if ghost else ""))


# ------------------------------------------------------------------ more sets (each fills bg + one light source)
def sky(bg: Layer, time="night", moon=(148, 40)):
    cols = {"night": ("void", "night", "navy", "slate"), "dusk": ("plum", "violet", "rust", "amber"),
            "day": ("sky", "mist", "mist", "white")}[time]
    vgrad(bg, 0, FLOOR, cols)
    if time == "night":
        stars(bg)
        mx, my = moon
        halo(bg, mx, my, 20, "mist", a=.1)
        bg.ellipse(mx, my, 9, 9, "white"); bg.ellipse(mx + 3, my - 1, 3, 2, "silver"); bg.dot(mx - 3, my + 3, "silver")


def ground(bg: Layer, c="slate", line="navy", seed=2):
    r = random.Random(seed)
    bg.rect(0, FLOOR, GW, GH - FLOOR, c)
    bg.rect(0, FLOOR, GW, 2, mix(c, "mist", .2))
    for k in range(FLOOR + 8, GH, 10):
        bg.rect(0, k, GW, 1, line)
    for _ in range(60):  # pebbles / grit
        x, y = r.randrange(GW), r.randrange(FLOOR + 3, GH)
        bg.dot(x, y, mix(c, "void" if r.random() < .6 else "mist", .3))


def house(bg: Layer, x, w, h, wall="brown", roof="dkred", lit=True):
    """Thai wooden house: plank wall, peaked roof with eaves, a glowing window."""
    top = FLOOR - h
    for i in range(0, w, 4):
        bg.rect(x + i, top, 4, h, mix(wall, "void", .12 if (i // 4) % 2 else 0))
        bg.rect(x + i, top, 1, h, mix(wall, "void", .4))
    bg.rect(x, top, w, 2, mix(wall, "void", .5))
    bg.poly([(x - 6, top), (x + w + 6, top), (x + w // 2, top - w // 2)], roof)
    bg.line(x - 6, top, x + w // 2, top - w // 2, mix(roof, "glow", .3))
    bg.rect(x - 6, top, w + 12, 2, mix(roof, "void", .4))
    wx = x + w // 2 - 8
    bg.rect(wx - 1, top + 11, 18, 18, "dkbrown")
    bg.rect(wx, top + 12, 16, 16, "gold" if lit else "night")
    if lit:
        bg.rect(wx, top + 12, 16, 5, "glow"); bg.rect(wx + 7, top + 12, 2, 16, "dkbrown"); bg.rect(wx, top + 19, 16, 1, "dkbrown")


def lane(bg: Layer, light: Layer, time="night", accent="red", lx=120):
    """Thai village lane: wooden houses, a lamp post as the one light source, packed-earth road."""
    sky(bg, time)
    bg.poly([(0, FLOOR - 40), (40, FLOOR - 58), (90, FLOOR - 44), (140, FLOOR - 62), (GW, FLOOR - 46), (GW, FLOOR), (0, FLOOR)],
            mix("navy", "void", .3) if time != "day" else "mist")  # far tree line
    house(bg, -10, 56, 70, "rust", ACCENTS[accent][0]); house(bg, 118, 66, 82, "brown", "violet")
    ground(bg, "tan" if time == "day" else "steel", "rust" if time == "day" else "slate")
    bg.rect(lx, FLOOR - 90, 3, 92, "dkbrown"); bg.rect(lx + 2, FLOOR - 90, 1, 92, "brown")
    bg.rect(lx - 6, FLOOR - 95, 15, 3, "dkbrown"); bg.rect(lx - 4, FLOOR - 92, 11, 4, "glow")
    if time != "day":
        LIGHT[:] = [lx + 1, FLOOR - 90, "glow"]
        halo(light, lx + 1, FLOOR - 90, 18)
        beam(light, (lx - 4, lx + 7, FLOOR - 88), (lx - 40, lx + 44, FLOOR + 34))
        pool(light, lx + 2, FLOOR + 30, 44)
    else:
        LIGHT[:] = [150, -40, "white"]


def shop(bg: Layer, light: Layer, accent="red", night=True):
    """Small 24-hour shop at night: shelves of colourful packs, glass door, ceiling tube light."""
    LIGHT[:] = [70, 10, "white"]
    vgrad(bg, 0, FLOOR, ("night", "navy", "slate"))
    r = random.Random(4)
    packs = ("hot", "neon", "gold", "lime", "amber", "ice", "red", "silver", "blush", "sky", "trim", "violet")
    for sy in (70, 110, 150):
        bg.rect(2, sy, 108, 4, "dusk"); bg.rect(2, sy, 108, 1, "mist"); bg.rect(2, sy + 3, 108, 1, "void")
        x = 5
        while x < 104:
            c = r.choice(packs); w = r.choice((5, 6, 7)); hh = r.choice((9, 11, 13))
            bg.rect(x, sy - hh, w, hh, c); bg.rect(x, sy - hh, 1, hh, mix(c, "white", .35)); bg.rect(x + w - 1, sy - hh, 1, hh, mix(c, "void", .35))
            bg.rect(x + 1, sy - hh + 3, w - 2, 2, "white")
            x += w + 1
    bg.rect(122, 48, 54, 152, "dusk"); vgrad_box(bg, 126, 52, 46, 148, ("void", "night", "navy") if night else ("mist", "sky", "mist"))
    bg.line(134, 60, 120 + 46, 120, mix("mist", "void", .5)); bg.rect(126, 120, 2, 14, "silver")
    bg.rect(36, 6, 68, 4, "white"); bg.rect(36, 10, 68, 1, "silver")
    halo(light, 70, 8, 30, "white", a=.08)
    beam(light, (36, 104, 11), (4, 136, FLOOR + 36), "white", a=.07)
    bg.rect(0, FLOOR - 4, GW, 3, ACCENTS[accent][1]); bg.rect(0, FLOOR - 4, GW, 1, ACCENTS[accent][2])
    bg.rect(0, FLOOR, GW, GH - FLOOR, "silver")
    for i in range(0, GW, 12):  # tiles with a shine
        for j in range(FLOOR, GH, 12):
            bg.rect(i, j, 1, 12, "ash"); bg.rect(i, j, 12, 1, "ash")
            if (i // 12 + j // 12) % 3 == 0:
                bg.dot(i + 3, j + 3, "white")


def counter(l: Layer, x=60, w=80):
    """Shop counter (front layer: draw it after a sprite standing behind it)."""
    l.rect(x - w // 2, FLOOR - 26, w, 30, "steel"); l.rect(x - w // 2 - 2, FLOOR - 29, w + 4, 4, "white")
    for k in range(x - w // 2 + 6, x + w // 2 - 4, 14):
        l.rect(k, FLOOR - 20, 10, 18, "slate")
    l.outline("void")


def market(bg: Layer, light: Layer, accent="red"):
    """Night market: stalls with striped awnings, goods, and a string of warm bulbs (the light)."""
    sky(bg, "night", moon=(30, 30))
    bg.poly([(0, FLOOR - 70), (30, FLOOR - 92), (70, FLOOR - 80), (110, FLOOR - 98), (150, FLOOR - 84), (GW, FLOOR - 96), (GW, FLOOR), (0, FLOOR)],
            mix("navy", "void", .35))  # rooftops behind
    LIGHT[:] = [90, 60, "glow"]
    goods = (("hot", "red"), ("gold", "amber"), ("lime", "green"), ("ice", "neon"))
    for sx, c in ((2, ACCENTS[accent][1]), (62, "neon"), (122, "amber")):
        bg.rect(sx, FLOOR - 50, 56, 50, "brown")
        for k in range(0, 56, 4):
            bg.rect(sx + k, FLOOR - 50, 1, 50, "dkbrown")
        bg.rect(sx + 2, FLOOR - 30, 52, 4, "dkbrown"); bg.rect(sx + 2, FLOOR - 30, 52, 1, "tan")
        for i, (g1, g2) in enumerate(goods):  # baskets of fruit
            gx = sx + 8 + i * 13
            bg.ellipse(gx, FLOOR - 34, 5, 3, g1); bg.dot(gx - 2, FLOOR - 36, "white"); bg.ellipse(gx, FLOOR - 33, 5, 1, g2)
        for k in range(0, 56, 8):
            bg.rect(sx + k, FLOOR - 62, 4, 10, c); bg.rect(sx + k + 4, FLOOR - 62, 4, 10, "white")
            bg.rect(sx + k, FLOOR - 52, 4, 2, mix(c, "void", .4)); bg.rect(sx + k + 4, FLOOR - 52, 4, 2, "silver")
    bg.line(0, 56, GW, 62, "dkbrown")
    for k in range(6, GW, 16):
        yy = 56 + round(6 * k / GW) + 2
        bg.rect(k - 1, yy, 3, 3, "glow"); bg.dot(k, yy - 1, "dkbrown")
        halo(light, k, yy + 1, 7, a=.12)
    pool(light, 90, FLOOR + 30, 80, a=.1)
    ground(bg, "steel", "slate")


def hill(bg: Layer, light: Layer):
    """Night hilltop: stars, big moon (the light), layered lavender hills and grass."""
    sky(bg, "night", moon=(150, 46))
    LIGHT[:] = [150, 46, "mist"]
    bg.poly([(0, FLOOR - 50), (50, FLOOR - 70), (100, FLOOR - 54), (150, FLOOR - 76), (GW, FLOOR - 60), (GW, FLOOR), (0, FLOOR)], "plum")
    bg.poly([(0, FLOOR - 20), (60, FLOOR - 36), (120, FLOOR - 24), (GW, FLOOR - 40), (GW, FLOOR), (0, FLOOR)], "violet")
    bg.line(60, FLOOR - 36, 120, FLOOR - 24, mix("violet", "mist", .3)); bg.line(120, FLOOR - 24, GW, FLOOR - 40, mix("violet", "mist", .3))
    ground(bg, "plum", "violet")
    r = random.Random(9)
    for _ in range(28):  # grass tufts
        x, y = r.randrange(GW), r.randrange(FLOOR, GH)
        bg.line(x, y, x + r.choice((-1, 0, 1)), y - 1, mix("plum", "violet", .6))
    beam(light, (140, 160, 50), (40, 110, FLOOR + 34), "mist", a=.08)


# ------------------------------------------------------------------ props (each returns its own outlined Layer)
def prop(draw, *a, cls="", outline=True, **k) -> Layer:
    l = Layer(cls)
    l.role = "prop"
    draw(l, *a, **k)
    if outline:
        l.outline("void")
    return l


def p_lamp(l, x, y=FLOOR + 10):
    l.rect(x - 1, y - 40, 3, 40, "dkbrown"); l.poly([(x - 9, y - 40), (x + 10, y - 40), (x + 6, y - 50), (x - 5, y - 50)], "gold"); l.rect(x - 6, y, 13, 2, "dkbrown")


def p_clock(l, x, y, h=0):
    l.ellipse(x, y, 8, 8, "white"); l.line(x, y, x, y - 6, "void"); a = h * math.pi / 6; l.line(x, y, x + 4 * math.sin(a), y - 4 * math.cos(a), "void")


def p_bowl(l, x, y):
    l.poly([(x - 9, y), (x + 9, y), (x + 6, y + 6), (x - 6, y + 6)], "white"); l.rect(x - 8, y - 1, 16, 1, "gold"); l.line(x + 2, y - 8, x + 4, y, "brown")


def p_cart(l, x, y=FLOOR + 14):
    l.rect(x - 24, y - 30, 48, 22, "neon"); l.rect(x - 26, y - 33, 52, 4, "white"); l.rect(x + 4, y - 44, 16, 11, "silver")
    l.ellipse(x - 14, y - 6, 5, 5, "void"); l.ellipse(x + 14, y - 6, 5, 5, "void")


def p_vase(l, x, y, broken=False):
    if broken:
        l.poly([(x - 12, y), (x - 8, y - 6), (x - 5, y)], "sky"); l.poly([(x - 1, y), (x + 1, y - 8), (x + 4, y)], "sky"); l.poly([(x + 7, y), (x + 12, y - 4), (x + 13, y)], "sky")
    else:
        l.poly([(x - 4, y - 22), (x + 4, y - 22), (x + 3, y - 17), (x + 7, y - 10), (x + 5, y), (x - 5, y), (x - 7, y - 10), (x - 3, y - 17)], "sky"); l.rect(x - 6, y - 10, 12, 1, "white")


def p_flower(l, x, y, c="hot"):
    l.rect(x, y - 6, 1, 6, "green")
    for dx, dy in ((0, -9), (-2, -7), (2, -7), (-1, -5), (1, -5)):
        l.rect(x + dx - 1, y + dy - 1, 2, 2, c)
    l.dot(x, y - 7, "gold")


def p_coin(l, x, y):
    l.ellipse(x, y, 4, 4, "gold"); l.rect(x - 1, y - 2, 2, 4, "amber")


def p_leaf(l, x, y):
    l.poly([(x, y - 4), (x + 3, y), (x, y + 4), (x - 3, y)], "amber"); l.line(x, y - 3, x, y + 3, "rust")


def p_bun(l, x, y):
    l.ellipse(x, y, 7, 4, "amber"); l.ellipse(x, y - 1, 3, 1, "gold")


def p_umbrella(l, x, y, c="neon"):
    l.rect(x, y - 30, 1, 30, "dkbrown"); l.ellipse(x, y - 30, 20, 9, c, top_only=True)


def p_glass(l, x, y, full=True):
    l.rect(x - 3, y - 9, 7, 9, "white"); l.rect(x - 2, y - 6, 5, 6, "neon" if full else "white")


def p_melon(l, x, y, r=10):
    l.ellipse(x, y, r + 2, r, "green")
    for k in (-r // 2, 0, r // 2):
        l.rect(x + k, y - r + 1, 1, 2 * r - 1, "lime")


def p_slice(l, x, y):
    l.poly([(x - 10, y), (x + 10, y), (x, y + 9)], "hot"); l.rect(x - 10, y - 1, 21, 2, "green"); l.dot(x - 3, y + 2, "void"); l.dot(x + 3, y + 3, "void")


def p_sprout(l, x, y=FLOOR + 12):
    l.poly([(x - 8, y - 10), (x + 8, y - 10), (x + 6, y), (x - 6, y)], "rust"); l.rect(x - 9, y - 12, 18, 2, "amber")
    l.rect(x, y - 20, 1, 8, "green"); l.rect(x - 4, y - 21, 4, 2, "lime"); l.rect(x + 1, y - 23, 4, 2, "lime")


def p_balloon(l, x, y, r=6, c="red"):
    l.ellipse(x, y, r, r + 1, c); l.dot(x - r // 2, y - r // 2, "white"); l.line(x, y + r + 1, x, y + r + 10, "white")


def p_heart(l, x, y, c="hot"):
    for dx, dy in ((-2, -1), (-1, -2), (1, -2), (2, -1), (-2, 0), (-1, 0), (0, 0), (1, 0), (2, 0), (-1, 1), (0, 1), (1, 1), (0, 2), (0, -1), (-1, -1), (1, -1)):
        l.dot(x + dx, y + dy, c)


def p_bubble(l, x, y, w=36, h=26):
    """Thought bubble (draw the thought inside it on another layer)."""
    l.ellipse(x, y, w // 2, h // 2, "white"); l.ellipse(x - w // 2 + 2, y + h // 2 + 3, 2, 2, "white"); l.ellipse(x - w // 2 - 2, y + h // 2 + 7, 1, 1, "white")


def p_anger(l, x, y):
    for dx, dy in ((-3, -1), (-1, -3), (1, -3), (3, -1), (3, 1), (1, 3), (-1, 3), (-3, 1)):
        l.dot(x + dx, y + dy, "red")


def p_zz(l, x, y):
    for k, (zx, zy, s) in enumerate(((x, y, 4), (x + 6, y - 8, 3))):
        l.rect(zx, zy, s, 1, "white"); l.line(zx + s - 1, zy, zx, zy + s - 1, "white"); l.rect(zx, zy + s - 1, s, 1, "white")


def p_spark(l, x, y, c="glow"):
    for dx, dy in ((-10, -6), (9, -10), (-5, -14), (7, 3), (0, -18)):
        l.dot(x + dx, y + dy, c); l.dot(x + dx - 1, y + dy, c); l.dot(x + dx + 1, y + dy, c); l.dot(x + dx, y + dy - 1, c); l.dot(x + dx, y + dy + 1, c)


def p_notes(l, x, y):
    l.rect(x, y, 2, 2, "white"); l.rect(x + 1, y - 6, 1, 6, "white"); l.rect(x + 2, y - 6, 3, 1, "white")


def p_orb(l, x, y):
    l.ellipse(x, y, 5, 5, "ice"); l.dot(x - 2, y - 2, "white")


# ------------------------------------------------------------------ yard + garden props (khajee-friendly-spirits)
def yard(bg: Layer, light: Layer, time="morning"):
    """Thai wooden house front yard in early-morning light: house on the left, packed-earth yard, low sun on the right."""
    cols = {"morning": ("navy", "dusk", "sky", "mist", "blush"), "night": ("void", "night", "navy", "slate")}[time]
    vgrad(bg, 0, FLOOR, cols)
    if time == "night":
        stars(bg)
    r = random.Random(11)
    for cx, cy in ((40, 40), (120, 26), (160, 60)):  # soft clouds
        for k in range(4):
            bg.ellipse(cx + k * 6 - 9, cy + (k % 2), 7, 3, mix("mist", "white", .4))
    bg.poly([(0, FLOOR - 30), (50, FLOOR - 44), (110, FLOOR - 34), (GW, FLOOR - 48), (GW, FLOOR), (0, FLOOR)], mix("dusk", "navy", .4))
    house(bg, -16, 74, 92, "rust", "dkred")
    bg.rect(-16, FLOOR - 14, 74, 14, "dkbrown")  # raised floor posts
    for k in range(-12, 58, 10):
        bg.rect(k, FLOOR - 14, 3, 14, "brown")
    ground(bg, "tan", "rust", seed=6)
    for _ in range(30):
        x, y = r.randrange(GW), r.randrange(FLOOR + 2, GH)
        bg.line(x, y, x + r.choice((-1, 1)), y - 2, "moss")
    if time == "morning":
        LIGHT[:] = [176, 30, "glow"]
        halo(light, 176, 30, 26, a=.12)
        beam(light, (150, 180, 20), (60, 150, FLOOR + 40), "glow", a=.07)
    else:
        LIGHT[:] = [150, 40, "mist"]


def p_tree(l, x=132, y=FLOOR + 14, branch=True, ribbon=False, prop_stick=False):
    """Big old mango tree with a hollow; `branch` reaches left over the house roof."""
    l.rect(x - 7, y - 110, 14, 110, "brown")
    for k in range(-6, 7, 4):
        l.rect(x + k, y - 108, 1, 104, "dkbrown")
    l.poly([(x - 12, y), (x + 12, y), (x + 7, y - 8), (x - 7, y - 8)], "brown")  # roots
    l.ellipse(x, y - 52, 4, 6, "void"); l.ellipse(x, y - 54, 3, 3, mix("void", "dkbrown", .4))  # hollow
    if ribbon:
        for k, c in enumerate(("hot", "gold", "neon")):
            l.rect(x - 8, y - 34 + k * 3, 16, 3, c)
        l.rect(x + 7, y - 31, 3, 9, "hot")
    if branch:
        l.poly([(x - 4, y - 92), (x - 2, y - 84), (x - 70, y - 104), (x - 72, y - 110)], "brown")
        for bx in range(x - 70, x - 4, 9):
            l.ellipse(bx, y - 112 + (bx - x) // 8, 9, 6, "dkgreen")
    for cx, cy, rx, ry in ((x, y - 128, 34, 22), (x - 20, y - 118, 20, 14), (x + 22, y - 116, 20, 14), (x + 4, y - 146, 22, 12)):
        l.ellipse(cx, cy, rx, ry, "dkgreen")
        l.ellipse(cx - 4, cy - 4, rx - 10, ry - 7, "moss")
    for mx, my in ((x - 14, y - 106), (x + 16, y - 104), (x - 40, y - 100), (x + 2, y - 112)):
        p_mango(l, mx, my)
    if prop_stick:
        l.line(x - 44, y, x - 44, y - 99, "dkbrown"); l.line(x - 43, y, x - 43, y - 99, "rust")


def p_mango(l, x, y, ripe=True):
    l.ellipse(x, y, 3, 4, "gold" if ripe else "lime"); l.dot(x - 1, y - 2, "glow"); l.dot(x, y - 5, "dkgreen")


def p_ladder(l, x, y=FLOOR + 14, h=80, lean=10):
    for side in (0, 10):
        l.line(x + side, y, x + side + lean, y - h, "amber")
    for k in range(8, h, 10):
        t = k / h
        l.line(x + lean * t, y - k, x + 10 + lean * t, y - k, "rust")


def p_garland(l, x, y):
    """Jasmine garland (phuang malai) hanging from a hand at (x, y)."""
    for k in range(9):
        l.dot(x - 3 + (k % 2), y + k, "white"); l.dot(x + 3 - (k % 2), y + k, "white")
    l.rect(x - 2, y + 9, 5, 3, "hot"); l.rect(x - 1, y + 12, 3, 4, "gold")


def p_nest(l, x, y, chicks=3, open_beaks=True):
    l.ellipse(x, y, 13, 5, "dkbrown")
    for k in range(-12, 13, 3):
        l.dot(x + k, y - 3, "brown"); l.dot(x + k + 1, y + 2, "rust")
    for i in range(chicks):
        cx = x - 7 + i * 7
        l.ellipse(cx, y - 6, 3, 3, mix("gold", "silver", .4)); l.dot(cx - 1, y - 7, "void")
        if open_beaks:
            l.poly([(cx + 1, y - 10), (cx + 3, y - 14), (cx + 5, y - 10)], "hot"); l.line(cx + 2, y - 10, cx + 4, y - 10, "amber")


def nangmai(l: Layer, x, y, face="happy", talk=False, blink=False):
    """Nang Mai, a doll-sized glowing tree spirit (about 32 cells): peach skin, long dark hair with a jasmine flower,
    lavender sabai dress with a gold sash. y is the hem; she floats (add cls fx-float)."""
    hy = y - 25
    # long hair behind (rounded crown, falling past the shoulders)
    l.ellipse(x, hy, 7, 7, "void"); l.poly([(x - 7, hy), (x + 7, hy), (x + 6, hy + 13), (x - 6, hy + 13)], "void")
    l.rect(x - 5, hy - 6, 3, 1, mix("void", "dusk", .6))  # hair shine
    # dress: flared skirt, sabai over one shoulder, gold sash
    l.poly([(x - 8, y), (x + 8, y), (x + 4, y - 12), (x - 4, y - 12)], "lavender")
    l.line(x - 7, y - 1, x + 7, y - 1, "gold")
    l.rect(x - 4, y - 18, 9, 6, "lavender"); l.line(x - 4, y - 18, x + 4, y - 12, "silver")
    l.rect(x - 4, y - 13, 9, 2, "gold")
    l.line(x - 5, y - 17, x - 8, y - 11, "blush"); l.line(x + 5, y - 17, x + 8, y - 11, "blush")  # arms
    l.rect(x - 1, y - 20, 3, 2, "blush")  # neck
    l.ellipse(x, hy + 1, 5, 5, "blush")
    l.ellipse(x, hy - 3, 6, 3, "void", top_only=True); l.rect(x - 5, hy - 3, 11, 2, "void")  # fringe
    l.rect(x + 4, hy - 5, 3, 3, "white"); l.dot(x + 5, hy - 4, "gold")  # jasmine
    ey = hy + 1
    if blink or face == "happy":
        l.line(x - 3, ey, x - 2, ey - 1, "void"); l.line(x + 2, ey - 1, x + 3, ey, "void")
    else:
        l.rect(x - 3, ey - 1, 2, 2, "void"); l.rect(x + 2, ey - 1, 2, 2, "void")
    if face == "angry":
        l.line(x - 4, ey - 3, x - 2, ey - 2, "void"); l.line(x + 2, ey - 2, x + 4, ey - 3, "void")
        l.rect(x - 1, ey + 3, 3, 1, "dkred")  # pout
    else:
        l.dot(x - 1, ey + 3, "dkred"); l.dot(x, ey + 3 + (1 if talk else 0), "dkred"); l.dot(x + 1, ey + 3, "dkred")
    l.dot(x - 4, ey + 2, "hot"); l.dot(x + 4, ey + 2, "hot")
    l.outline("violet")


def NM(x, y, face="happy", talk=False, cls="fx-float", glow=True):
    """Nang Mai in one line, with her own soft glow."""
    out = ""
    if glow:
        g = Layer("fx-pulse"); halo(g, x, y - 16, 22, "glow", a=.12); out += g.svg()
    a = {"x": x, "y": y, "face": face, "talk": talk}
    return out + anim(nangmai, a, {**a, "talk": False, "blink": not talk}, cls)


# ------------------------------------------------------------------ night kitchen (khajee-mix ep06)
def kitchen(bg: Layer, light: Layer, accent="red", fridge_open=True, fx=136):
    """Night kitchen: dim brick wall, plank floor, a counter with a stove, the open fridge as the one cold light."""
    dk, ac, hi = ACCENTS[accent]
    bricks(bg, base="night", mortar="void")
    bg.rect(0, FLOOR - 6, GW, 3, ac); bg.rect(0, FLOOR - 3, GW, 3, dk)
    planks(bg, base="steel")
    bg.rect(4, FLOOR - 34, 70, 34, "dkbrown"); bg.rect(2, FLOOR - 37, 74, 4, "ash"); bg.rect(2, FLOOR - 37, 74, 1, "silver")
    for k in (14, 40):
        bg.rect(k, FLOOR - 28, 20, 22, "brown"); bg.dot(k + 17, FLOOR - 18, "trim")
    bg.rect(50, FLOOR - 41, 16, 4, "void"); bg.ellipse(58, FLOOR - 42, 5, 1, "ash")  # stove
    bg.rect(40, 100, 36, 4, "dkbrown"); bg.rect(44, 104, 28, 2, "glow")  # warm under-cabinet night light
    halo(light, 58, 106, 22, "amber", a=.1); beam(light, (44, 72, 106), (30, 86, FLOOR - 37), "amber", a=.08)
    for k in range(6):  # staircase on the far left
        bg.rect(-4, FLOOR - 12 - k * 14, 24 - k * 2, 3, "brown"); bg.rect(-4, FLOOR - 9 - k * 14, 24 - k * 2, 11, "dkbrown")
    bg.rect(8, 70, 50, 26, "dkbrown"); bg.rect(10, 72, 46, 22, "brown")  # wall cupboard
    bg.rect(32, 72, 1, 22, "dkbrown")
    bg.rect(fx - 18, FLOOR - 96, 40, 96, "silver"); bg.rect(fx - 18, FLOOR - 96, 40, 2, "white")
    bg.rect(fx - 18, FLOOR - 60, 40, 1, "ash")
    if fridge_open:
        LIGHT[:] = [fx, FLOOR - 70, "ice"]
        bg.rect(fx - 15, FLOOR - 93, 34, 90, "glow"); bg.rect(fx - 15, FLOOR - 93, 34, 90, "white", .5)
        for sy in (FLOOR - 70, FLOOR - 45, FLOOR - 22):
            bg.rect(fx - 15, sy, 34, 2, "silver")
        for x0, y0, c in ((fx - 10, FLOOR - 78, "hot"), (fx + 4, FLOOR - 80, "lime"), (fx - 6, FLOOR - 54, "amber"), (fx + 8, FLOOR - 32, "neon")):
            bg.rect(x0, y0, 6, 8, c)
        bg.poly([(fx - 18, FLOOR - 96), (fx - 30, FLOOR - 104), (fx - 30, FLOOR + 6), (fx - 18, FLOOR)], "ash")  # door
        halo(light, fx, FLOOR - 50, 40, "ice", a=.08)
        beam(light, (fx - 16, fx + 18, FLOOR - 92), (fx - 120, fx - 10, FLOOR + 50), "ice", a=.08)
        pool(light, fx - 50, FLOOR + 30, 50, "ice", a=.12)
    else:
        LIGHT[:] = [fx, FLOOR - 70, "dusk"]
        bg.rect(fx + 16, FLOOR - 80, 2, 14, "ash")


def p_noodles(l, x, y, steam=True):
    """Bowl of instant noodles (hold it at a hand: y is the rim)."""
    l.poly([(x - 8, y), (x + 8, y), (x + 5, y + 6), (x - 5, y + 6)], "hot"); l.rect(x - 8, y, 16, 1, "white")
    for k in range(-6, 7, 2):
        l.dot(x + k, y - 1, "gold")
    l.line(x + 3, y - 7, x + 6, y, "brown")
    if steam:
        for k, (dx, dy) in enumerate(((-3, -4), (-2, -7), (-3, -10), (1, -5), (2, -8))):
            l.dot(x + dx, y + dy, "white", .6)


def silhouette(l: Layer, x, y, kind="dad", rim=None):
    """The mystery figure before the reveal: a cast member drawn all in shadow, with two glinting eyes.
    rim="hot" edges it in light so it reads against a dark wall."""
    t = Layer(); person(t, x, y, kind, "default", "hold")
    solid = {p_ for p_, v in t.px.items() if v[3] >= 1}
    for p_ in solid:
        edge = rim and any((p_[0] + dx, p_[1] + dy) not in solid for dx, dy in ((1, 0), (-1, 0), (0, -1)))
        l.dot(*p_, rim if edge else mix("void", "night", .3))
    hx, hy = x, y - 3 - round(OUTFITS[kind][5] * .2) - 4 - round(OUTFITS[kind][5] * .26) - round(OUTFITS[kind][5] * .16) + 3
    l.dot(hx - 4, hy, "white"); l.dot(hx + 4, hy, "white")


# ------------------------------------------------------------------ rewind kitchen props (khajee-strange-worlds ep04)
def p_wallclock(l, x, y, r=14):
    """Big wall clock face; pair it with clock_hand() on its own layer (fx-rewind spins it backwards)."""
    l.ellipse(x, y, r + 2, r + 2, "dkbrown"); l.ellipse(x, y, r, r, "white")
    for k in range(12):
        a = k * math.pi / 6
        l.dot(x + (r - 2) * math.sin(a), y - (r - 2) * math.cos(a), "ash")
    l.rect(x - 1, y - 1, 3, 3, "void")


def clock_hand(x, y, r=14, cls="fx-rewind"):
    """The minute hand drawn from the centre up, so fx-rewind turns it round the centre."""
    l = Layer(cls)
    w = 2 if r >= 14 else 1
    l.rect(x - (w - 1) // 2, y - r + 3, w, r - 3, "dkred"); l.rect(x - 1, y - 1, 3, 2, "dkred", .01)
    return l


def p_oven(l, x, y=FLOOR + 14, smoke=False):
    l.rect(x - 18, y - 34, 36, 34, "ash"); l.rect(x - 18, y - 34, 36, 2, "silver")
    l.rect(x - 14, y - 26, 28, 18, "void"); l.rect(x - 12, y - 24, 24, 14, "rust" if not smoke else "dkbrown")
    for k in (-10, -4, 2, 8):
        l.ellipse(x + k + 1, y - 38, 2, 1, "dkbrown")
    if smoke:
        for k, (dx, dy, r) in enumerate(((-6, -44, 5), (2, -52, 6), (-4, -62, 7), (6, -70, 6))):
            l.ellipse(x + dx, y + dy, r, r - 1, "ash", a=.85)


def p_tray(l, x, y, burnt=False):
    """Tray of khanom khai (little egg cakes) held at hand height."""
    l.rect(x - 12, y, 24, 2, "silver")
    for k in (-8, -2, 4):
        l.ellipse(x + k + 1, y - 2, 3, 2, "void" if burnt else "gold")
        if not burnt:
            l.dot(x + k, y - 3, "glow")


def p_egg(l, x, y):
    l.ellipse(x, y, 4, 5, "white"); l.dot(x - 1, y - 2, "silver")


def p_egg_cracked(l, x, y):
    l.ellipse(x, y + 2, 4, 3, "white"); l.line(x - 4, y, x - 2, y - 2, "white"); l.line(x + 4, y, x + 2, y - 2, "white")


def p_clocktower(l, x, y=FLOOR + 6, h=70, r=10):
    """Clock tower on the hill (put clock_hand(x, y - h + r + 4, r) on top of it); r is the clock face radius."""
    w = max(9, r + 3)
    l.rect(x - w, y - h, 2 * w, h, "violet"); l.rect(x - w, y - h, 2, h, mix("violet", "mist", .3))
    l.poly([(x - w - 3, y - h), (x + w + 3, y - h), (x, y - h - 14 - r // 2)], "dkred")
    for k in range(y - h + 2 * r + 12, y, 10):
        l.rect(x - 2, k, 4, 5, "night")
    p_wallclock(l, x, y - h + r + 4, r)


def p_star(l, x, y, trail=34, s=1):
    """Big shooting star with a thick fading trail toward the upper left (s=2 doubles it for phone size)."""
    for k in range(trail * s):
        a = max(.1, 1 - k / (trail * s))
        for w in range(-s, s + 1):
            l.dot(x - k, y - k // 2 + w, "glow", a * (1 if abs(w) < s else .6))
    halo(l, x, y, 7 * s, "glow", a=.2)
    l.rect(x - 2 * s, y - 2 * s, 4 * s + 1, 4 * s + 1, "white")
    for dx, dy in ((4, 0), (-4, 0), (0, 4), (0, -4)):
        l.rect(x + dx * s - (s - 1), y + dy * s - (s - 1), 2 * s - 1, 2 * s - 1, "glow")


def noir_light(l: Layer, x, y, c="hot", spread=70, length=None, slats=True, side=0):
    """The noir key light: a red bloom at the source (x, y) and a hard-edged shaft that falls to the floor in
    horizontal slat stripes (light through blinds); side -1/1 throws it left/right, 0 straight down."""
    LIGHT[:] = [x, y, c]
    length = (FLOOR + 40 - y) if length is None else length
    for k, a in ((26, .1), (16, .14), (8, .2)):
        l.ellipse(x, y, k, k, c, a=a)
    l.ellipse(x, y, 3, 3, "glow")
    by = y + length
    cx = x + side * spread
    for yy in range(int(y + 4), int(by)):
        t = (yy - y) / max(1, length)
        if slats and (yy // 3) % 3 == 0:
            continue
        half = 4 + t * spread * .5
        mid = x + (cx - x) * t
        for xx in range(int(mid - half), int(mid + half) + 1):
            l.dot(xx, yy, c, .26 if abs(xx - mid) < half * .55 else .13)
    for k in range(5):  # striped pool on the floor
        l.rect(cx - spread * .5, FLOOR + 22 + k * 6, spread, 2, c, .24)


def corners(l: Layer):
    """Pitch-black upper corners like the reference."""
    for k in range(40):
        w = max(0, 40 - k)
        l.rect(0, k, w, 1, NOIR["shadow"], .55); l.rect(GW - w, k, w, 1, NOIR["shadow"], .55)


# ------------------------------------------------------------------ rice-field night (thai-ghosts ep01, โขมด)
def paddy(bg: Layer, light: Layer, road=True, dawn=False):
    """Flat rice fields at night: low tree line, a raised dirt road on the left, flooded paddies with rice rows and
    reflections. dawn=True: grey-blue mist instead of night."""
    vgrad(bg, 0, FLOOR - 20, ("plum", "dusk", "slate", "mist") if dawn else ("void", "night", "navy"))
    if not dawn:
        stars(bg)
    bg.poly([(0, FLOOR - 30), (30, FLOOR - 40), (55, FLOOR - 34), (90, FLOOR - 44), (130, FLOOR - 33), (GW, FLOOR - 42), (GW, FLOOR - 18), (0, FLOOR - 18)],
            mix("navy", "void", .4))  # far tree line
    vgrad_box(bg, 0, FLOOR - 18, GW, GH - FLOOR + 18, ("night", "navy", "slate") if not dawn else ("slate", "dusk", "slate"))  # water
    r = random.Random(11)
    for row in range(FLOOR - 14, GH, 7):  # rice rows, sparser far away
        for x in range(r.randrange(4), GW, 5 if row > FLOOR else 7):
            bg.line(x, row, x + r.choice((-1, 0, 1)), row - 3, mix("dkgreen", "void", .3)); bg.dot(x, row - 3, "green")
    for y in range(FLOOR - 10, GH, 9):  # ripples
        bg.rect(r.randrange(GW), y, r.randrange(4, 12), 1, mix("slate", "mist", .3))
    if road:  # raised dirt road / dike crossing the field
        bg.poly([(0, FLOOR + 6), (GW, FLOOR - 4), (GW, FLOOR + 4), (0, FLOOR + 22)], "rust")
        bg.line(0, FLOOR + 6, GW, FLOOR - 4, mix("rust", "tan", .4))
        bg.poly([(0, FLOOR + 22), (GW, FLOOR + 4), (GW, FLOOR + 6), (0, FLOOR + 25)], "dkbrown")
    LIGHT[:] = [40, 60, "hot"]


def p_scooter(l, x, y=FLOOR + 20, facing=1, head=True, tail=True, box=True, sunk=0):
    """Delivery scooter seen side-on, wheels on y (sunk lifts the mud line to hide the wheels)."""
    f = facing
    for wx in (x - 14 * f, x + 14 * f):
        l.ellipse(wx, y - 5, 5, 5, "void"); l.ellipse(wx, y - 5, 2, 2, "steel")
    l.poly([(x - 18 * f, y - 9), (x + 8 * f, y - 9), (x + 12 * f, y - 16), (x - 16 * f, y - 16)], "slate")  # body
    l.rect(min(x - 16 * f, x - 2 * f), y - 19, 14, 3, "void")  # seat
    l.line(x + 11 * f, y - 16, x + 15 * f, y - 30, "steel"); l.rect(x + 12 * f - 3, y - 31, 7, 2, "void")  # stem + bars
    if head:
        l.rect(x + 16 * f - (2 if f > 0 else 0), y - 26, 3, 3, "glow")
    if tail:
        l.rect(x - 19 * f - (1 if f > 0 else 1), y - 15, 2, 2, "hot")
    if box:
        bx = x - 20 * f if f > 0 else x + 6
        l.rect(bx, y - 33, 14, 13, "hot"); l.rect(bx, y - 33, 14, 2, mix("hot", "white", .3)); l.rect(bx + 3, y - 28, 8, 3, "white")
    if sunk:
        l.rect(x - 24, y - sunk, 48, sunk, mix("navy", "rust", .25), .85); l.rect(x - 24, y - sunk, 48, 1, mix("slate", "mist", .4))


def p_taillight(l, x, y, s=1):
    """The ghost light: a lone red tail-light lens with a glowing core (draw on a nolight/pulse layer)."""
    halo(l, x, y, 12 * s, "hot", a=.24)
    l.rect(x - 3 * s - 1, y - 2 * s - 1, 6 * s + 2, 4 * s + 2, "void")
    l.rect(x - 3 * s, y - 2 * s, 6 * s, 4 * s, "red"); l.rect(x - 2 * s, y - 1 * s, 4 * s, 2 * s, "hot")
    l.rect(x - s, y - s, max(1, s), max(1, s), "glow"); l.dot(x - 1, y - 1, "white")
    for k in range(1, 4):  # reflection on the water below
        l.rect(x - 2 * s + k % 2, y + 8 * s + k * 3, 4 * s - 1, 1, mix("hot", "navy", .3 + k * .15))


def p_phone(l, x, y, on=True):
    """Phone in a hand: chat bubbles as plain shapes (no text) or a dead black screen."""
    l.rect(x - 7, y - 12, 14, 24, "void"); l.rect(x - 6, y - 11, 12, 22, "ice" if on else "night")
    if on:
        for i, (bx, w, c) in enumerate(((-5, 8, "white"), (-1, 6, "lime"), (-5, 9, "white"), (-2, 7, "lime"))):
            l.rect(x + bx, y - 9 + i * 5, w, 3, c)
    l.rect(x - 9, y + 6, 4, 6, "tan"); l.rect(x + 6, y + 4, 4, 7, "tan")


# ------------------------------------------------------------------ river at night (thai-ghosts ep02, แม่ย่านาง)
def river(bg: Layer, light: Layer, pier=True, bank=False, rain=False, dawn=False):
    """Wide dark river: far bank tree line, black water with ripples, an optional wooden pier on the left, an
    optional muddy bank with reeds on the right, optional rain streaks."""
    vgrad(bg, 0, FLOOR - 30, ("plum", "rust", "amber", "blush") if dawn else ("void", "night", "navy"))
    if not dawn:
        stars(bg)
    bg.poly([(0, FLOOR - 40), (40, FLOOR - 50), (80, FLOOR - 42), (120, FLOOR - 54), (GW, FLOOR - 44), (GW, FLOOR - 30), (0, FLOOR - 30)],
            mix("navy", "void", .45))
    vgrad_box(bg, 0, FLOOR - 30, GW, GH - FLOOR + 30, ("rust", "plum", "dusk") if dawn else ("night", "navy", "night"))
    r = random.Random(21)
    for y in range(FLOOR - 26, GH, 5):
        for _ in range(3):
            bg.rect(r.randrange(GW), y, r.randrange(5, 16), 1, mix("slate", "mist", .25))
    if pier:
        bg.rect(0, FLOOR - 6, 58, 4, "brown"); bg.rect(0, FLOOR - 6, 58, 1, "tan")
        for px in (4, 26, 50):
            bg.rect(px, FLOOR - 6, 3, 40, "dkbrown")
    if bank:
        bg.poly([(110, GH), (126, FLOOR + 4), (GW, FLOOR - 6), (GW, GH)], mix("rust", "void", .35))
        for k in range(130, GW, 4):
            bg.line(k, FLOOR - 2 - (k % 7), k + 1, FLOOR - 20 - (k * 7) % 11, "dkgreen")
    if rain:
        for _ in range(70):
            x, y = r.randrange(GW), r.randrange(GH)
            bg.line(x, y, x - 1, y + 4, mix("slate", "mist", .5))
    LIGHT[:] = [40, 50, "hot"]


def p_boat(l, x, y=FLOOR + 6, ribbon=True, garland=False, low=0, lantern=False, crack=False):
    """Old long-tail boat side-on, bow (curved up) to the right, waterline at y; low sinks it."""
    y += low
    l.poly([(x - 30, y - 16), (x + 22, y - 16), (x + 36, y - 36), (x + 34, y - 12), (x + 22, y), (x - 26, y)], "brown")
    l.rect(x - 30, y - 17, 54, 3, "tan"); l.line(x + 22, y - 16, x + 36, y - 36, "tan"); l.line(x + 23, y - 16, x + 37, y - 36, "tan")
    l.rect(x - 28, y - 8, 52, 1, "dkbrown")
    for k in range(x - 24, x + 20, 7):
        l.rect(k, y - 13, 1, 12, "dkbrown")
    l.rect(x - 38, y - 26, 10, 11, "steel"); l.rect(x - 37, y - 25, 8, 2, "silver")
    l.line(x - 34, y - 15, x - 46, y + 6, "silver")  # engine + long tail shaft
    if crack:
        l.line(x - 6, y - 10, x - 2, y - 3, "void"); l.line(x - 2, y - 3, x + 1, y - 1, "void")
    if ribbon:
        for i, c in enumerate(("red", "gold", "green")):
            l.line(x + 33, y - 32 + i, x + 40, y - 26 + i * 3, c); l.line(x + 33, y - 32 + i, x + 38, y - 22 + i * 4, c)
    if garland:
        for k in range(6):
            l.dot(x + 32 + k % 2, y - 30 + k * 2, "white")
    if lantern:
        l.rect(x - 26, y - 28, 5, 8, "dkbrown"); l.rect(x - 25, y - 27, 3, 6, "glow")
    if low:
        l.rect(x - 50, y - 3, 92, 4, mix("navy", "slate", .5), .85)


def p_ribbon(l, x, y, s=1):
    """The three-colour cloth: a knot with two folded tails (floating or hanging from a branch)."""
    l.rect(x - s, y - s, 3 * s, 3 * s, "red")
    for i, c in enumerate(("red", "gold", "green")):
        for k in range(8):
            off = (1 if (k // 2) % 2 else 0) * s
            l.rect(x - 4 * s + i * s - off, y + 2 * s + k * s, s, s, c)
            l.rect(x + 3 * s + i * s + off, y + 2 * s + k * s, s, s, c)


def p_lantern(l, x, y, s=1):
    l.rect(x - 2 * s, y - 7 * s, 5 * s, 1 * s, "void"); l.rect(x - 3 * s, y - 6 * s, 7 * s, 9 * s, "dkbrown")
    l.rect(x - 2 * s, y - 5 * s, 5 * s, 7 * s, "glow"); l.rect(x - s, y - 3 * s, 2 * s, 3 * s, "white")


def p_spirit(l, x, y, sit=False):
    """แม่ย่านาง: a pale woman's ghost with long black hair and a body that tapers into mist (y = head centre)."""
    halo(l, x, y + 8, 16, "mist", a=.18)
    l.ellipse(x, y, 5, 6, "white")                                    # face
    l.ellipse(x, y - 3, 7, 5, "void", top_only=True)                  # hair top
    l.rect(x - 7, y - 3, 3, 22 if not sit else 16, "void"); l.rect(x + 5, y - 3, 3, 22 if not sit else 16, "void")
    l.dot(x - 2, y, "night"); l.dot(x + 2, y, "night"); l.dot(x, y + 3, mix("hot", "white", .4))
    bot = y + (26 if not sit else 16)
    l.poly([(x - 6, y + 6), (x + 6, y + 6), (x + 3, bot), (x - 1, bot + 6), (x - 4, bot)], "silver")  # dress tapering to a wisp
    l.rect(x - 5, y + 7, 10, 2, "red"); l.rect(x - 5, y + 9, 10, 1, "gold"); l.rect(x - 5, y + 10, 10, 1, "green")  # her ribbon as a sash
    if sit:
        l.rect(x - 10, bot - 2, 20, 3, "silver")


def p_hands(l, x, y):
    """Two pale ghost hands cupping water, with splashes."""
    for dx in (-5, 5):
        l.ellipse(x + dx, y, 4, 3, "white", a=.75)
    for k, (sx, sy) in enumerate(((-10, -8), (0, -12), (10, -8))):
        l.dot(x + sx, y + sy, "ice"); l.dot(x + sx + 1, y + sy + 2, "ice")


def p_branch(l, x, y):
    l.line(x, y, x + 30, y - 6, "dkbrown"); l.line(x + 12, y - 2, x + 18, y - 10, "dkbrown"); l.line(x, y + 1, x + 30, y - 5, "brown")


def p_bilge(l, x, y, h=4):
    """Water inside the hull of p_boat(x, y) plus a jet through the crack."""
    l.rect(x - 26, y - 14 + (6 - h), 48, h, "sky", a=.7); l.rect(x - 26, y - 14 + (6 - h), 48, 1, "ice")
    for k in range(4):
        l.dot(x - 4 - k, y - 6 - k * 2, "ice")


def p_wake(l, x, y):
    for k in range(5):
        l.rect(x - 10 - k * 8, y + 1 + k % 2, 6, 1, "mist")
        l.rect(x - 14 - k * 9, y + 4, 4, 1, mix("mist", "navy", .4))
