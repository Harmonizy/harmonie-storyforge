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
    out.append(clock_hand(TX, FLOOR + 6 - 70 + 14, 10, "fx-rewind" if rewind else "fx-pulse"))
    return out


def star(x, y, cls="fx-drift"):
    return group(cls, prop(p_star, x, y, outline=False))


S = {}
S[1] = scene(*base(True), walk(122, F, "surprised", cls="fx-stroll-l", puifai_on=True), zoom=2, focus=(108, F - 60))
S[2] = scene(*base(), star(70, 122, "fx-drift"), K(84, F, "sad", "down", face_b="surprised", puifai_on=True),
             group("fx-shake", prop(p_spark, 96, F - 54, "white")), zoom=2, focus=(100, F - 70))
S[3] = scene(*base(True), star(80, 122, "fx-float"), walk(124, F, "determined", cls="fx-stroll-l", puifai_on=True),
             zoom=2, focus=(108, F - 70))
S[4] = scene(*base(), star(70, 142, "fx-drift"), K(88, F, "worried", "down"), PF(90, F - 36, "flap", "cheer", cls="fx-bob"),
             zoom=3, focus=(92, F - 60))
S[5] = scene(*base(True), K(86, F, "surprised", "down", face_b="determined", puifai_on=True), star(70, 120, "fx-drift"), zoom=2, focus=(104, F - 70))
S[6] = scene(*base(), star(122, 120, "fx-drift"), K(86, F, "happy", "cheer", puifai_on=True), group("fx-pulse", prop(p_spark, 86, F - 70)),
             group("fx-float", prop(p_heart, 110, F - 90)), zoom=2, focus=(100, F - 64))
S[7] = scene(*base(True), K(76, F, "surprised", "down"), PF(110, F, "cheer", "flap", facing=-1, cls="fx-stroll-l"),
             zoom=2, focus=(100, F - 50))
S[8] = scene(*base(), K(86, F, "happy", "down", face_b="surprised"), PF(100, F - 44, "flap", "sleep", facing=-1, cls="fx-bob"),
             group("fx-shake", prop(p_spark, 84, F - 50, "white")), zoom=3, focus=(90, F - 56))
S[9] = scene(*base(), K(80, F, "happy", "wave", face_b="happy"), PF(112, F, "stand", "cheer", facing=-1),
             group("fx-pulse", prop(p_notes, 118, F - 26)), zoom=2, focus=(100, F - 50))
save(OUT, S)
