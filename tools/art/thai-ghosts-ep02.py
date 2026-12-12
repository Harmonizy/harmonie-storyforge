"""thai-ghosts EP2 เรือที่ไม่เคยจม (แม่ย่านาง): noir pixel river at night, an old long-tail boat, the spirit as a pale glow."""
import sys
sys.path.insert(0, "tools/art")
from pixel import *

noir()
OUT = "series/thai-ghosts/art/ep02"
W = FLOOR + 6  # waterline


def base(rain=False, bank=False, pier=True, dawn=False):
    bg, junk = Layer(), Layer()
    river(bg, junk, pier=pier, bank=bank, rain=rain, dawn=dawn)
    out = [bg]
    if not dawn:
        li = Layer("fx-flicker"); noir_light(li, 150, 150, "hot", spread=40, length=50, side=0, slats=False)
        moon = Layer("nolight"); moon.ellipse(150, 150, 8, 8, mix("hot", "glow", .4))
        out += [li, moon]
    c = Layer("nolight"); corners(c)
    return out + [c]


def boat(x, cls="fx-bob", **k):
    return group(cls, prop(p_boat, x, W, **k))


def glow(draw, *a, cls="fx-pulse"):
    return group(cls, prop(draw, *a, outline=False, cls="nolight"))


S = {}
S[1] = scene(*base(), boat(92, crack=True), glow(p_bilge, 92, W, 3, cls="fx-pulse"), zoom=2, focus=(96, W - 16))
S[2] = scene(*base(), boat(80), glow(p_spirit, 122, W - 52), zoom=3, focus=(116, W - 34))
S[3] = scene(*base(), boat(80, garland=True), glow(p_spirit, 98, W - 50, cls="fx-float"), zoom=3, focus=(108, W - 32))
S[4] = scene(*base(rain=True), boat(104, ribbon=True), glow(p_lantern, 26, W - 18, 2, cls="fx-sway"), zoom=2, focus=(76, W - 20))
S[5] = scene(*base(), boat(126, ribbon=False), group("fx-float", prop(p_ribbon, 70, W - 4, 2)),
             group("fx-pulse", prop(p_spark, 70, W + 14, "ice")), zoom=2, focus=(92, W - 14))
S[6] = scene(*base(pier=False), boat(90, ribbon=False, low=4, crack=True), glow(p_bilge, 90, W + 4, 5, cls="fx-pulse"), zoom=2, focus=(90, W - 14))
S[7] = scene(*base(pier=False), boat(90, ribbon=False, low=3), glow(p_bilge, 90, W + 3, 3), glow(p_hands, 80, W - 14, cls="fx-bob"),
             glow(p_spirit, 74, W - 44, cls="fx-float"), zoom=3, focus=(80, W - 26))
S[8] = scene(*base(pier=False), group("fx-stroll", prop(p_boat, 70, W, ribbon=False, lantern=True), prop(p_wake, 40, W, outline=False),
             prop(p_spark, 32, W - 22, "hot", outline=False, cls="nolight")), zoom=2, focus=(70, W - 16))
S[9] = scene(*base(pier=False, bank=True), glow(p_spirit, 146, FLOOR - 34, True, cls="fx-breathe"),
             glow(p_lantern, 84, W - 6, 1, cls="fx-flicker"), zoom=2, focus=(116, W - 26))
S[10] = scene(*base(pier=False), boat(90, cls="fx-sway", ribbon=False, low=10, lantern=True), glow(p_bilge, 90, W + 10, 6, cls="fx-pulse"),
              zoom=2, focus=(90, W - 8))
S[11] = scene(*base(pier=False, dawn=True), glow(p_lantern, 92, W + 2, 2, cls="fx-bob"), prop(p_wake, 120, W + 10, outline=False),
              zoom=2, focus=(92, W - 12))
S[12] = scene(*base(pier=False, bank=True), prop(p_branch, 104, FLOOR - 30), glow(p_ribbon, 132, FLOOR - 36, 2, cls="fx-sway"),
              zoom=2, focus=(124, FLOOR - 26))
save(OUT, S)
