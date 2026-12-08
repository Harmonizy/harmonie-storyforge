"""EP4 โลกที่ถอยหนึ่งก้าว เวลาย้อนหนึ่งนาที: native pixel art on the night hill, the clock tower in every scene."""
import sys
sys.path.insert(0, "tools/art")
from pixel import *

F = FLOOR + 20
OUT = "series/khajee-strange-worlds/art/ep04"
TX = 136


def base(rewind=False):
    bg, li = Layer(), Layer("fx-flicker")
    hill(bg, li)
    out = [bg, prop(p_clocktower, TX, FLOOR + 6, 70), li]
    out.append(clock_hand(TX, FLOOR + 6 - 70 + 14, 7, "fx-rewind" if rewind else "fx-pulse"))
    return out


def star(x, y, cls="fx-drift"):
    return group(cls, prop(p_star, x, y, outline=False))


S = {}
S[1] = scene(*base(True), walk(80, F, "surprised", cls="fx-stroll-l", puifai_on=True), zoom=2, focus=(110, F - 60))
S[2] = scene(*base(), K(80, F, "determined", "point", puifai_on=True), star(40, 40, "fx-pulse"))
S[3] = scene(*base(), star(70, 60, "fx-fall"), K(84, F, "sad", "down", face_b="surprised", puifai_on=True),
             group("fx-shake", prop(p_spark, 96, F - 54, "white")), zoom=2, focus=(100, F - 70))
S[4] = scene(*base(True), star(80, 40, "fx-float"), walk(90, F, "determined", cls="fx-stroll-l", puifai_on=True),
             zoom=2, focus=(110, F - 70))
S[5] = scene(*base(), star(60, 60, "fx-fall"), K(88, F, "worried", "down"), PF(90, F - 36, "flap", "cheer", cls="fx-bob"),
             zoom=3, focus=(92, F - 60))
S[6] = scene(*base(), star(70, 56, "fx-fall"), K(86, F, "surprised", "down", puifai_on=True), zoom=2, focus=(104, F - 70))
S[7] = scene(*base(), K(86, F, "happy", "cheer", puifai_on=True), group("fx-pulse", prop(p_spark, 86, F - 70)),
             group("fx-float", prop(p_heart, 110, F - 90)), zoom=2, focus=(100, F - 64))
S[8] = scene(*base(True), K(76, F, "surprised", "down"), PF(110, F, "flap", "peck", facing=-1, cls="fx-stroll-l"),
             group("fx-pulse", prop(p_anger, 118, F - 24)), zoom=2, focus=(100, F - 50))
S[9] = scene(*base(), K(80, F, "happy", "wave", face_b="happy"), PF(112, F, "stand", "peck", facing=-1),
             group("fx-pulse", prop(p_anger, 118, F - 22)), zoom=2, focus=(100, F - 50))
save(OUT, S)
