"""thai-ghosts EP1 ไฟท้ายกลางทุ่ง (โขมด): noir pixel rice fields at night, a red moon, a lone floating red tail light."""
import sys
sys.path.insert(0, "tools/art")
from pixel import *

noir()
F = FLOOR + 20
OUT = "series/thai-ghosts/art/ep01"
RY = FLOOR + 14  # wheels on the dike road (around x 60-90)


def base(dawn=False, lit=True):
    bg, junk = Layer(), Layer()
    paddy(bg, junk, dawn=dawn)
    out = [bg]
    if lit and not dawn:
        li = Layer("fx-flicker"); noir_light(li, 36, 46, "hot", spread=44, side=1, slats=False)
        moon = Layer("nolight"); moon.ellipse(36, 46, 8, 8, mix("hot", "glow", .4))
        out += [li, moon]
    c = Layer("nolight"); corners(c)
    return out + [c]


def ghost(x, y, s=1, cls="fx-pulse"):
    return group("fx-float", group(cls, prop(p_taillight, x, y, s, outline=False, cls="nolight")))


def ride(x, face="default", head=True, cls="", sunk=0, y=RY):
    """Ton on his scooter: body behind, scooter in front so it hides his legs."""
    return group(cls, P(x - 4, y + 3, "rider", face, "hold"), prop(p_scooter, x, y, 1, head, True, True, sunk))


def water(y):  # muddy water over legs / wheels
    l = Layer(); l.rect(0, y, GW, GH - y, mix("navy", "rust", .25), .85); l.rect(0, y, GW, 1, mix("slate", "mist", .4))
    return l


S = {}
S[1] = scene(*base(), ghost(110, 150, 3))
S[2] = scene(*base(), ride(76, "default", cls="fx-bob"), zoom=2, focus=(80, F - 22))
S[3] = scene(*base(), P(84, F, "rider", "worried", "hold"), prop(p_phone, 98, F - 26, True, cls="nolight"),
             zoom=3, focus=(90, F - 44))
S[4] = scene(*base(), group("fx-flicker", ride(76, "worried", head=True)), prop(p_phone, 98, F - 30, False), zoom=2, focus=(84, F - 22))
S[5] = scene(*base(), ride(68, "surprised"), ghost(124, FLOOR - 8, 2), zoom=2, focus=(96, F - 24))
S[6] = scene(*base(), ride(60, "determined", cls="fx-stroll"), ghost(118, FLOOR - 8, 2, "fx-stroll"))
S[7] = scene(*base(), ride(80, "worried", y=F + 24, sunk=6, cls="fx-shake"), group("fx-pulse", prop(p_spark, 60, F + 10, "white")),
             ghost(134, F - 10, 2), zoom=2, focus=(96, F + 4))
S[8] = scene(*base(), prop(p_scooter, 66, F + 34, 1, False, True, True, 10), P(96, F + 34, "rider", "worried", "down"), water(F + 22),
             ghost(130, F - 10, 2), zoom=2, focus=(100, F + 2))
S[9] = scene(*base(), P(84, F + 34, "rider", "surprised", "down"), water(F + 22), ghost(112, F - 4, 3),
             zoom=3, focus=(96, F - 6))
S[10] = scene(*base(), group("fx-shake", P(86, F + 34, "rider", "surprised", "point")), water(F + 22), ghost(126, F - 10, 2),
              zoom=2, focus=(100, F + 2))
dark = Layer("nolight"); dark.rect(0, 0, GW, GH, "void", .55)
S[11] = scene(*base(lit=False), prop(p_scooter, 80, F + 34, 1, False, False, True, 10), water(F + 22), dark,
              group("fx-flicker", prop(p_spark, 98, F - 4, "glow", outline=False, cls="nolight")), zoom=2, focus=(90, F + 4))
S[12] = scene(*base(), group("fx-drift", prop(p_spark, 30, 120, "mist")), prop(p_scooter, 90, RY - 2, 1, False, False, True),
              zoom=2, focus=(90, F - 30))
S[13] = scene(*base(), prop(p_scooter, 90, RY - 2, 1, False, False, True), ghost(70, RY - 15, 1, "fx-flicker"),
              zoom=3, focus=(80, F - 20))
S[14] = scene(*base(), ghost(96, 160, 2), ghost(132, 154, 2))
save(OUT, S)
