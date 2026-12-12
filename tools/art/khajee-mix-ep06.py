"""EP6 ตีสองได้ยินเสียงในครัว ที่แท้คือพ่อ: noir pixel art (house look), one night kitchen, the open fridge is the one red light."""
import sys
sys.path.insert(0, "tools/art")
from pixel import *

noir()
F = FLOOR + 20
OUT = "series/khajee-mix/art/ep06"


def base(open_=True, mom=False):
    bg, junk = Layer(), Layer()
    kitchen(bg, junk, fridge_open=open_)
    out = [bg]
    if open_:
        glow = Layer("nolight"); glow.rect(121, FLOOR - 93, 34, 90, mix("glow", "hot", .45))
        for sy in (FLOOR - 70, FLOOR - 45, FLOOR - 22):
            glow.rect(121, sy, 34, 2, "hot")
        li = Layer("fx-flicker"); noir_light(li, 136, FLOOR - 60, "hot", spread=90, side=-1)
        out += [glow, li]
    else:  # before the fridge opens: only a thin red line under its door
        li = Layer("fx-pulse"); li.rect(121, FLOOR + 10, 34, 2, "hot", .7); halo(li, 138, FLOOR + 10, 14, "hot", a=.18)
        out.append(li)
    if mom:  # mom's shadow coming down the stairs on the left
        keep = LIGHT[:]; hall = Layer("nolight"); noir_light(hall, 22, 40, "hot", spread=40, slats=False); LIGHT[:] = keep
        m = Layer("fx-pulse"); silhouette(m, 26, F - 30, "mom", rim="hot"); out += [hall, m]
    c = Layer("nolight"); corners(c); out.append(c)
    return out


def bowl(x, y, cls="fx-pulse"):
    return group(cls, prop(p_noodles, x, y))


S = {}
S[1] = scene(*base(False), group("fx-pulse", prop(p_notes, 124, 150, cls="nolight"), prop(p_notes, 138, 136, cls="nolight")),
             group("fx-shake", prop(p_spark, 132, 164, "white", cls="nolight")),
             K(88, F, "surprised", "cheer", face_b="worried", cls="fx-bob", puifai_on=True), zoom=2, focus=(108, F - 52))
S[2] = scene(*base(False), walk(72, F, "worried", cls="fx-stroll", puifai_on=True))
S[3] = scene(*base(), prop(silhouette, 120, F, "dad", "hot", outline=False, cls="nolight"), K(76, F, "worried", "think", puifai_on=True),
             zoom=2, focus=(100, F - 44))
S[4] = scene(*base(), P(100, F, "dad", "surprised", "hold"), bowl(100, F - 40), zoom=3, focus=(104, F - 52))
S[5] = scene(*base(), K(56, F, "determined", "point", puifai_on=True), P(102, F, "dad", "worried", "hold"), bowl(102, F - 40),
             zoom=2, focus=(82, F - 44))
S[6] = scene(*base(), P(104, F, "dad", "happy", "hold", talk=True), bowl(104, F - 40), K(58, F, "surprised", "down"),
             zoom=2, focus=(84, F - 48))
S[7] = scene(*base(), K(62, F, "happy", "think", puifai_on=True), P(104, F, "dad", "happy", "hold"), bowl(92, F - 44),
             group("fx-float", prop(p_heart, 70, F - 82, cls="nolight")), zoom=2, focus=(84, F - 50))
S[8] = scene(*base(), K(80, F, "worried", "think", face_b="determined", cls="fx-breathe", puifai_on=True),
             group("fx-float", prop(p_bubble, 104, F - 70, cls="nolight"), prop(p_noodles, 104, F - 66, cls="nolight")), zoom=2, focus=(92, F - 56))
S[9] = scene(*base(mom=True), group("fx-pulse", prop(p_notes, 30, 120), prop(p_notes, 40, 108)),
             K(60, F, "surprised", "cheer", cls="fx-shake", puifai_on=True), P(94, F, "dad", "worried", "hold", cls="fx-shake"),
             bowl(94, F - 40), zoom=2, focus=(52, F - 56))
# dad hides the bowl behind his back: the bowl is drawn first, half hidden behind him
S[10] = scene(*base(), bowl(132, F - 34, ""), K(70, F, "happy", "wave", puifai_on=True), P(120, F, "dad", "laugh", "hips"),
              zoom=2, focus=(96, F - 48))
save(OUT, S)
