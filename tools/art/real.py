"""Realistic pixel art (owner 2026-12-10: "pixelart realistic"). Builds on pixel.py's Layer on the same 180x320 grid,
but with real proportions (adults ~7.5 heads tall), ordered-dither gradients, textured materials (wood grain, water,
foliage clusters, reeds), several shade bands per form and a moon/lamp light with soft falloff, like late-90s
adventure-game backgrounds rather than chibi sprites."""
import math
import random

from pixel import *  # noqa: F401,F403  (Layer, mix, rgb, GW, GH, FLOOR, LIGHT, halo, noir, corners, scene, save ...)

BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def dith(x, y, t):
    """True where an ordered 4x4 dither of strength t (0..1) puts the second colour."""
    return t * 16 > BAYER[y % 4][x % 4] + .5


def dgrad(l, x0, y0, w, h, cols, horizontal=False):
    """Gradient through cols with ordered dithering between neighbouring colours (no smooth blends: real pixel art)."""
    n = len(cols) - 1
    for yy in range(y0, y0 + h):
        for xx in range(x0, x0 + w):
            t = ((xx - x0) / max(1, w - 1)) if horizontal else ((yy - y0) / max(1, h - 1))
            f = t * n
            i = min(int(f), n - 1)
            l.dot(xx, yy, cols[i + 1] if dith(xx, yy, f - i) else cols[i])


def r_sky(l, top=("void", "night", "navy", "plum", "violet"), h=FLOOR - 30, stars_n=60, seed=5):
    dgrad(l, 0, 0, GW, h, list(top))
    r = random.Random(seed)
    for _ in range(stars_n):
        x, y = r.randrange(GW), r.randrange(h - 30)
        l.dot(x, y, "silver" if r.random() < .7 else "white")


def r_moon(l, x, y, rad=11, c="hot"):
    """A big low moon: soft dithered halo, shaded disc, crater spots."""
    for k in range(rad + 16, rad, -1):
        t = (rad + 16 - k) / 16
        for a in range(0, 360, 2):
            px, py = x + k * math.cos(math.radians(a)), y + k * math.sin(math.radians(a))
            if dith(int(px), int(py), t * .55):
                l.dot(px, py, mix(c, "void", .55))
    for yy in range(-rad, rad + 1):
        for xx in range(-rad, rad + 1):
            d = xx * xx + yy * yy
            if d <= rad * rad:
                shade = (xx + yy) / (2 * rad)  # lit from upper-left
                col = mix(c, "glow", .55) if shade < -.35 else mix(c, "glow", .3) if shade < .15 else c if shade < .5 else mix(c, "dkred", .4)
                l.dot(x + xx, y + yy, col)
    for cx, cy, cr in ((-3, -2, 2), (4, 3, 2), (1, 6, 1), (-5, 4, 1)):
        l.dot(x + cx, y + cy, mix(c, "dkred", .12)); l.dot(x + cx + 1, y + cy, mix(c, "glow", .2))


def r_treeline(l, y, seed=7, c="void"):
    """Far bank: banana leaves, a coconut palm or two and a stilt house roofline, as one dark mass."""
    r = random.Random(seed)
    x = 0
    while x < GW:
        h = r.randrange(10, 26)
        for k in range(-6, 7):
            top = y - h + abs(k) * r.choice((1, 2))
            l.rect(x + k, top, 1, y - top + 2, c)
        x += r.randrange(6, 12)
    for px in (36, 128):  # palms
        l.line(px, y, px + 4, y - 44, c); l.line(px + 1, y, px + 5, y - 44, c)
        for a in (-150, -120, -60, -30, -90, 160, 20):
            for k in range(14):
                l.dot(px + 4 + k * math.cos(math.radians(a)), y - 44 + k * math.sin(math.radians(a)) + k * k / 30, c)
    hx = 92  # stilt house with one warm window
    l.poly([(hx - 14, y - 22), (hx + 14, y - 22), (hx, y - 34)], c); l.rect(hx - 12, y - 22, 24, 12, c)
    for k in (-10, -2, 6, 10):
        l.rect(hx + k, y - 10, 1, 10, c)
    l.rect(hx - 3, y - 19, 4, 4, mix("amber", "void", .2)); l.dot(hx - 2, y - 18, "glow")


def r_water(l, y0, moon_x=None, c=("night", "navy", "night", "void"), seed=3):
    """River: dithered depth bands, broken horizontal ripples, and the moon's reflection as a column of dashes."""
    dgrad(l, 0, y0, GW, GH - y0, list(c))
    r = random.Random(seed)
    for yy in range(y0 + 1, GH, 2):
        for _ in range(4):
            w = r.randrange(3, 10 + (yy - y0) // 10)
            l.rect(r.randrange(GW), yy, w, 1, mix("slate", "mist", .15), a=.7)
    if moon_x is not None:
        for yy in range(y0 + 1, GH, 2):
            w = 3 + (yy - y0) // 6
            off = r.randrange(-3, 4)
            if r.random() < .8:
                l.rect(moon_x - w // 2 + off, yy, w, 1, "hot", a=.55 if yy < y0 + 40 else .35)


def r_reeds(l, x0, x1, y, seed=4, c=("moss", "dkgreen", "void")):
    r = random.Random(seed)
    for x in range(x0, x1, 2):
        h = r.randrange(12, 34)
        lean = r.choice((-1, 0, 0, 1))
        for k in range(h):
            l.dot(x + lean * k // 10, y - k, c[0] if k > h * .6 else c[1])
        if r.random() < .3:
            l.rect(x + lean * h // 10, y - h - 3, 2, 4, "brown")


def r_boat(l, x, y, ribbon=True, lantern=False, low=0, crack=False):
    """Long-tail boat, realistic: planked hull with grain, shaded curve, high upswept bow post, engine on a pole."""
    y += low
    L = 70
    for i in range(L):  # hull with a rocker (bottom curve) and shading bands
        xx = x - L // 2 + i
        t = i / L
        top = y - 10 - int(14 * max(0, t - .82) / .18) ** 1  # bow rises
        bot = y + int(2 * math.sin(math.pi * t))
        for yy in range(top, bot + 1):
            band = (yy - top) / max(1, bot - top)
            col = "tan" if band < .15 else "brown" if band < .55 else "dkbrown"
            if (yy - top) % 4 == 3:
                col = mix(col, "void", .35)  # plank seams
            if dith(xx, yy, .12) and band > .2:
                col = mix(col, "void", .2)  # grain
            l.dot(xx, yy, col)
    l.line(x + L // 2 - 1, y - 24, x + L // 2 + 4, y - 34, "dkbrown"); l.line(x + L // 2, y - 24, x + L // 2 + 5, y - 34, "tan")
    l.rect(x - L // 2 - 2, y - 11, L - 6, 1, "glow", a=.5)  # gunwale catching the light
    l.rect(x - L // 2 - 10, y - 22, 9, 8, "steel"); l.rect(x - L // 2 - 9, y - 21, 7, 2, "silver"); l.rect(x - L // 2 - 4, y - 14, 2, 4, "void")
    l.line(x - L // 2 - 6, y - 14, x - L // 2 - 26, y + 4, "silver")
    if ribbon:
        bx, by = x + L // 2 + 4, y - 32
        for i, c in enumerate(("red", "gold", "green")):
            for k in range(9):
                l.dot(bx + i - (k % 3 == 1), by + 2 + k, c)
        l.rect(bx - 1, by, 4, 2, "red")
    if lantern:
        l.rect(x - L // 2 + 2, y - 20, 4, 7, "dkbrown"); l.rect(x - L // 2 + 3, y - 19, 2, 4, "glow")
        halo(l, x - L // 2 + 4, y - 17, 8, "glow", a=.12)
    if crack:
        l.line(x - 4, y - 8, x, y - 1, "void"); l.line(x, y - 1, x + 3, y + 1, "void")
    for k in range(-L // 2 - 4, L // 2 + 4, 3):  # waterline foam
        l.dot(x + k, y + 3, mix("mist", "navy", .4))


def r_woman_ghost(l, x, y, sit=False):
    """แม่ย่านาง, realistic: a slender woman ~62 cells tall (head 8), centre-parted black hair to the waist, pale
    face with dark eye hollows, a white sabai (shoulder sash) with the three-colour ribbon, legs fading into mist.
    (x, y) = where her feet would be."""
    H = 46 if sit else 62
    hy = y - H + 5                      # head centre
    halo(l, x, hy + 16, 20, "mist", a=.12)
    # hair behind
    for yy in range(hy - 5, hy + 24):
        w = 5 + (yy - hy) // 8
        l.rect(x - w, yy, 2 * w + 1, 1, "void" if dith(x, yy, .1) else mix("void", "night", .5))
    # face
    for yy in range(-4, 5):
        hw = 3 if abs(yy) < 3 else 2
        for xx in range(-hw, hw + 1):
            l.dot(x + xx, hy + yy, "white" if xx < 1 else "silver")
    l.rect(x - 2, hy - 1, 1, 1, "void"); l.rect(x + 1, hy - 1, 1, 1, "void")   # eyes
    l.dot(x - 2, hy, "ash"); l.dot(x + 1, hy, "ash")                          # hollows
    l.rect(x - 1, hy + 2, 2, 1, mix("hot", "white", .5))                      # lips
    l.rect(x - 4, hy - 5, 8, 2, "void"); l.dot(x, hy - 4, "night")            # parting
    # neck, shoulders, body in white cloth, narrow waist, long skirt fading
    l.rect(x - 1, hy + 5, 2, 2, "silver")
    body_top = hy + 7
    for yy in range(body_top, y):
        t = (yy - body_top) / max(1, y - body_top)
        hw = 4 if t < .08 else 3 if t < .35 else int(3 + t * 4)
        a = 1 - max(0, t - .55) / .45
        for xx in range(-hw, hw + 1):
            col = "white" if xx < -hw // 3 else "silver" if xx < hw // 2 else "ash"
            if a > 0 and (a >= 1 or dith(x + xx, yy, a)):
                l.dot(x + xx, yy, col, a=.92)
    for i, c in enumerate(("red", "gold", "green")):     # sabai sash across the chest
        l.line(x - 4, body_top + 2 + i, x + 4, body_top + 6 + i, c)
    for side in (-1, 1):                                  # arms hanging, thin
        l.line(x + side * 4, body_top + 1, x + side * 5, body_top + 18, "silver")
        l.dot(x + side * 5, body_top + 19, "white")
    if sit:
        l.rect(x - 9, y - 2, 18, 2, "silver", a=.7)


def r_rider(l, x, y, face="worried"):
    """Adult delivery rider, realistic proportions (~60 cells), side three-quarter view, full-face helmet, jacket."""
    H = 60
    hy = y - H + 6
    for yy in range(-6, 6):
        hw = 6 if abs(yy) < 4 else 4
        l.rect(x - hw, hy + yy, 2 * hw, 1, "void" if yy < -3 or hw < 6 else "night")
    l.rect(x - 1, hy - 2, 6, 5, mix("slate", "mist", .3)); l.rect(x, hy - 1, 3, 1, "mist")   # visor reflection
    l.rect(x - 4, hy + 6, 8, 2, "tan")                                                       # chin/neck
    for yy in range(hy + 8, hy + 30):   # jacket
        hw = 6 if yy < hy + 12 else 5
        for xx in range(-hw, hw + 1):
            l.dot(x + xx, yy, "green" if xx < -2 else "dkgreen" if xx < 3 else mix("dkgreen", "void", .4))
    l.rect(x - 6, hy + 18, 12, 1, "glow", a=.6)  # reflective stripe
    for side, lx in ((-1, x - 3), (1, x + 2)):   # legs in dark trousers
        l.rect(lx, hy + 30, 3, y - hy - 33, "slate"); l.rect(lx, hy + 30, 1, y - hy - 33, "steel")
        l.rect(lx - 1, y - 3, 5, 3, "void")
    l.line(x + 5, hy + 10, x + 8, hy + 24, "dkgreen"); l.rect(x + 7, hy + 24, 2, 2, "tan")
