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


# ------------------------------------------------------------------ realistic close-ups (owner 2026-12-10)
# Zooming a small sprite only makes big blocks. A close-up is drawn natively large at zoom 1, so the face keeps
# real detail: shaded skin planes, eyes with lids and catch-lights, nose and lip shadow, hair strands.
SKINS = {"woman_ghost": ("white", "silver", "ash", "dusk"), "man": ("skin", "tan", "rust", "dkbrown"),
         "woman": ("skin", "blush", "tan", "rust"), "grandma": ("tan", "rust", "brown", "dkbrown")}


def _shade(nx, ny, light=(.6, -.5)):
    return nx * light[0] + ny * light[1]  # >0 lit side


def _ramp(l, x, y, v, cols):
    """Put a colour from a dark->light ramp at value v (0..1), dithering between neighbouring steps."""
    v = max(0.0, min(.999, v)) * (len(cols) - 1)
    k = int(v)
    l.dot(x, y, cols[min(k + 1, len(cols) - 1)] if dith(x, y, v - k) else cols[k])


def r_portrait(l, cx, cy, kind="man", expr="calm", rim="hot", hair="void", r=30, whisper=False):
    """Head-and-shoulders close-up drawn natively large (head radius r; 30 fills the upper frame). Rounded,
    dithered skin shading lit by a red rim from the upper right, a cool fill from the left; almond eyes with lids
    and catch-lights, nose and lip shadow, a real hair cap and, for women, long side curtains of hair.
    expr: calm, sad, fear, scream."""
    hi, mid, lo, deep = SKINS[kind]
    ramp = [deep, lo, mid, hi]
    ry = int(r * 1.3)
    neck_y = cy + ry - 4
    cloth = ["void", "night", "ash", "silver"] if kind == "woman_ghost" else ["void", "moss", "dkgreen", "green"] if kind == "man" else ["void", "plum", "violet", "lavender"]
    for yy in range(neck_y + 6, GH):
        d = yy - neck_y - 6
        w = int(r * .55 + min(d, 18) * 1.6 + max(0, d - 18) * .1)
        for xx in range(-w, w + 1):
            v = .35 + .45 * (xx / w) - .2 * (abs(xx) / w) ** 4
            _ramp(l, cx + xx, yy, v, cloth)
    for yy in range(neck_y - 6, neck_y + 10):
        for xx in range(-r // 3, r // 3 + 1):
            _ramp(l, cx + xx, yy, .25 + .3 * xx / r, ramp)
    if kind not in ("man", "grandma"):  # hair behind the head and shoulders
        for yy in range(cy - ry - 2, cy + ry + 34):
            w = int(r * 1.12 + max(0, yy - cy) * .1)
            for xx in range(-w, w + 1):
                strand = (xx * 3 + yy // 3) % 7 == 0
                l.dot(cx + xx, yy, mix(hair, rim, .25) if strand and xx > 0 else hair)
    for yy in range(-ry, ry + 1):  # face
        for xx in range(-r, r + 1):
            nx, ny = xx / r, yy / ry
            jaw = 1 - max(0, ny - .3) * .6
            d2 = (nx / jaw) ** 2 + ny ** 2
            if d2 > 1:
                continue
            v = .5 + .32 * nx - .18 * ny + .25 * (1 - d2)
            if d2 > .82 and nx > .25:
                l.dot(cx + xx, cy + yy, mix(hi, rim, .55))
                continue
            _ramp(l, cx + xx, cy + yy, v, ramp)
    ey = cy - ry // 8
    open_ = {"calm": 2, "sad": 2, "fear": 4, "scream": 5}[expr]
    w = r // 3
    for side in (-1, 1):
        ex = cx + side * (r // 2 - 1)
        l.line(ex - w // 2 - 1, ey - open_ - 3 - (expr == "sad") * side, ex + w // 2 + 1, ey - open_ - 3 + (expr == "sad") * side, deep)
        if kind == "woman_ghost":
            l.ellipse(ex, ey, w // 2 + 1, open_ + 2, "void"); l.dot(ex + 1, ey - 1, "hot"); l.dot(ex + 2, ey - 1, "hot")
            continue
        for xx in range(-w // 2, w // 2 + 1):  # almond eye
            hh = round(open_ * max(0.0, 1 - (2 * xx / w) ** 2) ** .5)
            for yy in range(-hh, hh + 1):
                l.dot(ex + xx, ey + yy, "white" if abs(xx) > 1 or abs(yy) > 1 else "white")
        l.ellipse(ex + side, ey, max(1, w // 4), max(1, open_), "dkbrown"); l.rect(ex + side - 1, ey - 1, 2, 2, "void")
        l.dot(ex + side - 1, ey - 1, "white")
        l.line(ex - w // 2, ey - open_ - 1, ex + w // 2, ey - open_ - 1, "void")
        l.line(ex - w // 2 + 1, ey + open_ + 1, ex + w // 2 - 1, ey + open_ + 1, lo)
    ny0 = ey + 3
    for k in range(r // 3):
        l.dot(cx - 2, ny0 + k, lo)
    l.rect(cx - 4, ny0 + r // 3, 8, 2, lo); l.rect(cx + 1, ny0 + r // 3 - 1, 2, 1, hi)
    my = cy + ry // 2
    if whisper:
        l.ellipse(cx, my + 1, r // 8, 2, "void")
    elif expr in ("fear", "scream"):
        hh = 3 if expr == "fear" else 8
        l.ellipse(cx, my + hh // 2, r // 6 + (expr == "scream") * 3, hh // 2 + 1, "void")
        l.rect(cx - r // 7, my - 1, 2 * (r // 7), 1, "dkred" if kind != "woman_ghost" else "ash")
    else:
        l.rect(cx - r // 5, my, 2 * (r // 5) + 1, 1, "dkred" if kind != "woman_ghost" else "ash")
        l.rect(cx - r // 6, my + 1, r // 3, 2, mix(lo, "blush", .3))
    for xx in range(-r - 2, r + 3):  # hair cap over the top of the head
        edge = (1 - (xx / (r + 2)) ** 2)
        if edge <= 0:
            continue
        top = cy - int(ry * edge ** .5) - 3
        bottom = cy - int(ry * (.42 if kind == "man" else .62 if kind == "grandma" else .5)) + int(4 * abs(xx) / r) + (xx * 7 % 5)
        for yy in range(top, bottom):
            strand = (xx * 2 + yy) % 6 == 0
            l.dot(cx + xx, yy, mix(hair, rim, .3) if strand and xx > 0 else hair)
    if kind == "grandma":  # bun, wrinkles at the eyes and mouth, sunken cheeks
        l.ellipse(cx + 2, cy - ry - 3, r // 3, r // 5, hair); l.ellipse(cx + 2, cy - ry - 4, r // 4, r // 7, mix(hair, rim, .2))
        for side in (-1, 1):
            ex = cx + side * (r // 2 - 1)
            for k in range(3):
                l.dot(ex + side * (r // 6 + 1), ey - 1 + k * 2, deep)
            l.line(cx + side * (r // 5 + 1), my - 6, cx + side * (r // 4 + 2), my + 2, deep)
            l.line(cx + side * (r // 2 + 2), ey + 6, cx + side * (r // 2 - 1), ey + 12, lo)
        l.line(cx - r // 3, cy - ry + r // 2, cx + r // 3, cy - ry + r // 2, lo)
    if kind == "woman_ghost":
        for k, sx in enumerate((-r // 3, r // 5)):
            for yy in range(cy - ry // 2, cy + ry // 2 + k * 5):
                l.dot(cx + sx + (yy // 7) % 2, yy, "void")


def r_scare(l, cx=90, cy=118, r=46):
    """Jumpscare face: the ghost lunging into the lens, filling the frame (use with cls 'fx-scare' and sfx 'scare')."""
    r_portrait(l, cx, cy, "woman_ghost", "scream", rim="hot", r=r)
    for yy in range(cy - 10, cy + 14):  # dark tear streaks under the sockets
        for side in (-1, 1):
            if dith(cx + side * r // 2, yy, .7):
                l.dot(cx + side * r // 2, yy, "night")


# ------------------------------------------------------------------ house interior (thai-ghosts ep03, กระสือ)
def r_room(l, floor=170, wall=("void", "night", "dkbrown", "night"), seed=6):
    """Old Thai wooden room, realistic: vertical teak planks with grain and seams, a floor of wide boards
    seen in perspective. Key props should sit between y 60 and floor + 20 (above the caption)."""
    r = random.Random(seed)
    for x in range(0, GW):
        plank = x // 9
        base = .25 + .2 * ((plank * 37) % 5) / 5
        for y in range(0, floor):
            v = base + .25 * (1 - y / floor) * 0 + (.08 if (x + y // 7 + plank) % 11 == 0 else 0)
            if x % 9 == 0:
                l.dot(x, y, "void")
            else:
                l.dot(x, y, wall[2] if dith(x, y, v) else wall[1])
    for y in range(floor, GH):
        t = (y - floor) / (GH - floor)
        for x in range(GW):
            seam = int((x - GW / 2) / (6 + 30 * t)) != int((x + 1 - GW / 2) / (6 + 30 * t))
            l.dot(x, y, "void" if seam else ("brown" if dith(x, y, .25 + .3 * t) else "dkbrown"))
    l.rect(0, floor - 2, GW, 2, "void")


def r_bed(l, x, y, w=96, net=True, thorns=False, sleeper=None, glow=False):
    """Low wooden bed with a mattress and pillow, a mosquito net hung above, optional thorny branches under it,
    optional sleeper ('grandma'), optional red glow under the net. (x, y) = centre of the bed's front edge."""
    l.rect(x - w // 2, y - 10, w, 12, "dkbrown"); l.rect(x - w // 2, y - 10, w, 2, "brown")
    for k in (-w // 2 + 2, w // 2 - 5):
        l.rect(x + k, y, 3, 10, "dkbrown")
    for xx in range(-w // 2 + 2, w // 2 - 1):  # mattress, dithered cloth
        for yy in range(y - 18, y - 10):
            l.dot(x + xx, yy, "silver" if dith(x + xx, yy, .5 + .4 * xx / w) else "ash")
    l.ellipse(x - w // 2 + 14, y - 20, 10, 4, "white"); l.ellipse(x - w // 2 + 14, y - 19, 10, 2, "silver")
    if sleeper == "grandma":
        k = max(1, round(w / 80))
        hx, hy = x - w // 2 + 14 * k, y - 18 - 7 * k
        l.ellipse(hx, hy, 5 * k, 5 * k, "tan"); l.ellipse(hx, hy - 4 * k, 5 * k, 3 * k, "silver", top_only=True)
        l.ellipse(hx + 2 * k, hy - 7 * k, 2 * k, 2 * k, "silver")
        l.rect(hx - 2 * k, hy, k + 1, 1, "dkbrown"); l.rect(hx + 2 * k, hy, k + 1, 1, "dkbrown")  # closed eyes
        for xx in range(-w // 2 + 20 * k, w // 2 - 6):  # blanket over the body
            hh = 6 * k + int(3 * k * math.sin((xx + w) / 9))
            for yy in range(y - 18 - hh, y - 16):
                l.dot(x + xx, yy, "violet" if dith(x + xx, yy, .4) else "plum")
    if net:
        for xx in range(-w // 2 - 4, w // 2 + 5):
            top = y - 86 + abs(xx) // 6
            for yy in range(top, y - 12):
                if (xx + yy) % 3 == 0 or yy == top:
                    l.dot(x + xx, yy, "mist", a=.22)
    if glow:
        halo(l, x + 8, y - 26, 26, "hot", a=.22)
    if thorns:
        r_thorns(l, x - w // 2 + 6, y + 8, w - 12, s=2 if w > 120 else 1)


def r_thorns(l, x, y, w, seed=3, s=1):
    """A line of thorny branches (ไม้หนาม): dark twigs with sharp pale spines."""
    r = random.Random(seed)
    for k in range(4):
        x0 = x + k * w // 4
        pts = [(x0, y), (x0 + w // 8, y - 3 * s), (x0 + w // 4, y + s)]
        for (a, b), (c, d) in zip(pts, pts[1:]):
            for t in range(s + 1):
                l.line(a, b + t, c, d + t, "brown" if t == 0 else "dkbrown")
        for _ in range(7 * s):
            sx = r.randrange(x0, x0 + w // 4); sy = y - 1 + r.randrange(-1, 2)
            l.line(sx, sy, sx + r.choice((-2, 2)) * s, sy - 3 * s, "tan")


def r_fridge(l, x, y, open_=True):
    """Old fridge with its door open, cold light falling out on an empty plate. (x, y) = bottom centre."""
    l.rect(x - 18, y - 70, 36, 70, "silver"); l.rect(x - 18, y - 70, 36, 2, "white"); l.rect(x + 14, y - 70, 4, 70, "ash")
    if open_:
        for yy in range(y - 66, y - 4):
            for xx in range(-15, 13):
                l.dot(x + xx, yy, "ice" if dith(x + xx, yy, .3 + (yy - y + 66) / 140) else "mist")
        for sy in (y - 48, y - 30):
            l.rect(x - 15, sy, 28, 1, "white")
        l.ellipse(x - 2, y - 32, 8, 2, "white"); l.ellipse(x - 2, y - 32, 5, 1, "silver")
        l.poly([(x - 18, y - 70), (x - 34, y - 64), (x - 34, y - 4), (x - 18, y)], "ash")  # door
        l.rect(x - 32, y - 40, 2, 10, "white")
        halo(l, x, y + 6, 30, "ice", a=.12)


def r_door(l, x, y, glow=True, s=1.0):
    """Closed bedroom door in a dark hallway, red light spilling from the gap underneath. (x, y) = bottom centre."""
    H, Wd = int(100 * s), int(26 * s)
    for yy in range(y - H, y):
        for xx in range(-Wd, Wd + 1):
            l.dot(x + xx, yy, "dkbrown" if dith(x + xx, yy, .3 + .2 * xx / Wd) else "night")
    l.rect(x - Wd - 2, y - H - 2, 2 * Wd + 4, 3, "void"); l.rect(x - Wd - 2, y - H - 2, 3, H + 2, "void"); l.rect(x + Wd, y - H - 2, 3, H + 2, "void")
    for py in (y - int(92 * s), y - int(52 * s)):
        l.rect(x - int(20 * s), py, int(40 * s), int(34 * s), mix("dkbrown", "void", .3)); l.rect(x - int(20 * s), py, int(40 * s), 1, "brown")
    l.rect(x + int(16 * s), y - int(52 * s), 4, 3, "gold")
    if glow:
        l.rect(x - Wd, y - 3, 2 * Wd, 3, "hot")
        for k in range(1, 30):
            w = Wd + k * 3
            l.rect(x - w, y + k, 2 * w, 1, "hot", a=max(0.03, .5 - k * .016))


def r_banana(l, x, y, s=1.0):
    """Banana plant: trunk and big drooping torn leaves, dark against the moonlit sky. (x, y) = foot."""
    h = int(60 * s)
    l.rect(x - 2, y - h, 5, h, "moss"); l.rect(x - 2, y - h, 2, h, "dkgreen")
    for a, ln in ((-150, 34), (-110, 30), (-60, 32), (-25, 34), (-85, 26)):
        for k in range(int(ln * s)):
            px = x + k * math.cos(math.radians(a)); py = y - h + k * math.sin(math.radians(a)) + k * k / 40
            for wd in range(-3, 4):
                if (k + wd) % 5:  # torn edges
                    l.dot(px, py + wd, "dkgreen" if wd < 0 else "moss")


def r_window_dawn(l, x, y, w=60, h=70):
    """Window with wooden shutters open on a grey-pink dawn."""
    l.rect(x - 3, y - 3, w + 6, h + 6, "void")
    dgrad(l, x, y, w, h, ["plum", "rust", "amber", "blush"])
    l.rect(x + w // 2 - 1, y, 2, h, "void"); l.rect(x, y + h // 2 - 1, w, 2, "void")
    halo(l, x + w // 2, y + h + 20, 30, "amber", a=.08)


def r_glass(l, x, y, full=False):
    l.rect(x - 4, y - 12, 9, 12, "mist", a=.5); l.rect(x - 4, y - 12, 1, 12, "white"); l.rect(x - 4, y - 1, 9, 1, "silver")
    if full:
        l.rect(x - 3, y - 8, 7, 7, "sky", a=.6)


def r_phone(l, x, y, w=70, h=120):
    """Phone held up close: dark bezel, the screen area is returned for the caller to paint a CCTV picture into."""
    l.rect(x - w // 2 - 3, y - 3, w + 6, h + 6, "void"); l.rect(x - w // 2 - 2, y - 2, w + 4, h + 4, "steel")
    l.rect(x - w // 2, y, w, h, "void")
    return (x - w // 2, y, w, h)


def r_cctv(l, box=(0, 0, GW, GH)):
    """CCTV look over a picture: scanlines, a soft vignette, a red recording dot in the corner (no text)."""
    x0, y0, w, h = box
    for yy in range(y0, y0 + h, 2):
        l.rect(x0, yy, w, 1, "void", a=.42)
    for k in range(6):
        l.rect(x0 + k, y0, 1, h, "void", a=.3 - k * .04); l.rect(x0 + w - 1 - k, y0, 1, h, "void", a=.3 - k * .04)
    l.ellipse(x0 + 12, y0 + 46 if y0 == 0 else y0 + 10, 3, 3, "hot")
    m = 6 if y0 else 40  # corner brackets (below the title banner on a full frame)
    for cx_, cy_, dx, dy in ((x0 + 6, y0 + m, 1, 1), (x0 + w - 7, y0 + m, -1, 1), (x0 + 6, y0 + h - 8 - (130 if not y0 else 0), 1, -1), (x0 + w - 7, y0 + h - 8 - (130 if not y0 else 0), -1, -1)):
        l.rect(min(cx_, cx_ + dx * 12), cy_, 12, 1, "white", a=.8); l.rect(cx_, min(cy_, cy_ + dy * 12), 1, 12, "white", a=.8)
