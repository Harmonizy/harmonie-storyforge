"""EP6 ตีสองได้ยินเสียงในครัว ที่แท้คือพ่อ: native pixel art, one night-kitchen set, the fridge is the light."""
import sys
sys.path.insert(0, "tools/art")
from pixel import *

F = FLOOR + 20
OUT = "series/khajee-mix/art/ep06"


def base(open_=True):
    bg, li = Layer(), Layer("fx-flicker")
    kitchen(bg, li, fridge_open=open_)
    return [bg, li]


def bowl(x, y, cls="fx-pulse"):
    return group(cls, prop(p_noodles, x, y))


S = {}
S[1] = scene(*base(False), group("fx-pulse", prop(p_notes, 128, 120), prop(p_notes, 140, 108)),
             K(70, F, "surprised", "cheer", face_b="worried", cls="fx-bob", puifai_on=True), zoom=2, focus=(96, F - 50))
S[2] = scene(*base(False), walk(60, F, "worried", cls="fx-stroll", puifai_on=True), zoom=2, focus=(50, F - 50))
S[3] = scene(*base(), prop(silhouette, 118, F, outline=False), K(62, F, "worried", "think", puifai_on=True),
             zoom=2, focus=(92, F - 40))
S[4] = scene(*base(), P(112, F, "dad", "surprised", "hold"), bowl(112, F - 30), zoom=3, focus=(112, F - 55))
S[5] = scene(*base(), K(62, F, "determined", "point", puifai_on=True), P(116, F, "dad", "worried", "hold"), bowl(116, F - 40),
             zoom=2, focus=(90, F - 44))
S[6] = scene(*base(), P(108, F, "dad", "happy", "hold", talk=True), bowl(108, F - 40), K(60, F, "surprised", "down"),
             zoom=2, focus=(92, F - 48))
S[7] = scene(*base(), K(74, F, "happy", "think", puifai_on=True), P(118, F, "dad", "happy", "hold"), bowl(110, F - 44),
             group("fx-float", prop(p_heart, 82, F - 82)), zoom=2, focus=(96, F - 50))
S[8] = scene(*base(), K(90, F, "worried", "think", face_b="determined", puifai_on=True), zoom=3, focus=(90, F - 58))
S[9] = scene(*base(), group("fx-pulse", prop(p_notes, 14, 120), prop(p_notes, 24, 110)),
             K(70, F, "surprised", "cheer", cls="fx-shake", puifai_on=True), P(118, F, "dad", "worried", "hold", cls="fx-shake"), bowl(118, F - 40))
S[10] = scene(*base(), K(72, F, "happy", "wave", puifai_on=True), P(120, F, "dad", "laugh", "hips"), zoom=2, focus=(96, F - 48))
save(OUT, S)
