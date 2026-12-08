"""EP4 โลกที่ถอยหนึ่งก้าว เวลาย้อนหนึ่งนาที: noir pixel art (house look) on the night hill, a red moon, a big clock tower in every scene."""
import sys
sys.path.insert(0, "tools/art")
from pixel import *

noir()
F = FLOOR + 20
OUT = "series/khajee-strange-worlds/art/ep04"
TX, TH, TR = 124, 96, 16


def base(rewind=False):
    bg, junk = Layer(), Layer()
    hill(bg, junk)
    li = Layer("fx-flicker"); noir_light(li, 150, 46, "hot", spread=110, side=-1, slats=False)
    moon = Layer("nolight"); moon.ellipse(150, 46, 9, 9, mix("hot", "glow", .5))
    c = Layer("nolight"); corners(c)
    hand = clock_hand(TX, FLOOR + 6 - TH + TR + 4, TR, "fx-rewind nolight" if rewind else "nolight")
    return [bg, prop(p_clocktower, TX, FLOOR + 6, TH, TR), li, moon, hand, c]


def star(x, y, cls="fx-drift"):
    return group(cls, prop(p_star, x, y, 30, 2, outline=False, cls="nolight"))


S = {}
S[1] = scene(*base(True), K(92, F, "determined", "point", face_b="happy", cls="fx-bob", puifai_on=True), zoom=2, focus=(106, F - 72))
S[2] = scene(*base(), star(82, 128, "fx-drift"), K(84, F, "sad", "down", face_b="surprised", puifai_on=True),
             group("fx-shake", prop(p_spark, 96, F - 54, "white")), zoom=2, focus=(96, F - 70))
S[3] = scene(*base(True), star(60, 128, "fx-float"), walk(110, F, "determined", cls="fx-stroll-l", puifai_on=True))
S[4] = scene(*base(), star(80, 136, "fx-drift"), K(84, F, "worried", "down"), PF(98, F - 52, "flap", "cheer", cls="fx-bob"),
             zoom=3, focus=(90, F - 56))
S[5] = scene(*base(True), K(86, F, "surprised", "down", face_b="determined", puifai_on=True), star(70, 112, "fx-drift"),
             zoom=2, focus=(100, F - 84))
S[6] = scene(*base(), star(116, 124, "fx-drift"), K(80, F, "happy", "cheer", puifai_on=True), group("fx-pulse", prop(p_spark, 80, F - 70)),
             group("fx-float", prop(p_heart, 100, F - 90)), zoom=2, focus=(96, F - 64))
S[7] = scene(*base(True), K(70, F, "surprised", "down"), PF(104, F, "cheer", "flap", facing=-1, cls="fx-stroll-l"),
             zoom=2, focus=(96, F - 50))
S[8] = scene(*base(), K(80, F, "happy", "down", face_b="surprised"), PF(102, F - 52, "flap", "sleep", facing=-1, cls="fx-bob"),
             group("fx-shake", prop(p_spark, 78, F - 50, "white")), zoom=2, focus=(90, F - 56))
S[9] = scene(*base(), K(76, F, "happy", "wave", face_b="happy"), PF(104, F, "stand", "cheer", facing=-1),
             group("fx-pulse", prop(p_notes, 112, F - 26)), zoom=2, focus=(98, F - 50))
save(OUT, S)
