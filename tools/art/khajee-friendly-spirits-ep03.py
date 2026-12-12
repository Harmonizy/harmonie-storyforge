"""EP3 นางไม้หวงกิ่งมะม่วง: native pixel art (tools/art/pixel.py), one yard set reused, framing changes per scene."""
import sys
sys.path.insert(0, "tools/art")
from pixel import *

F = FLOOR + 20
OUT = "series/khajee-friendly-spirits/art/ep03"


def base(stick=False, ribbon=False, branch=True):
    bg, li = Layer(), Layer("fx-flicker")
    yard(bg, li)
    tree = prop(p_tree, 132, FLOOR + 14, branch, ribbon, stick)
    return [bg, tree, li]


def ladder():
    return prop(p_ladder, 100, FLOOR + 14, 80, 12)


def falling(xs):
    out = ""
    for i, x in enumerate(xs):
        out += group("fx-fall", prop(p_mango, x, F - 8 - (i % 2) * 6))
    return out


def garland_hand(x):
    return prop(p_garland, x + 11, F - 19, outline=False)


S = {}
# 1 dad on the ladder, mangoes drop around it, ขจี startled
S[1] = scene(*base(), ladder(), P(110, F - 54, "dad", "surprised", "open"), falling((92, 104, 120)),
             K(52, F, "surprised", "cheer", puifai_on=True))
# 2 ขจี offers a jasmine garland, the tiny spirit pops out of the hollow, pouting
S[2] = scene(*base(), K(104, F, "happy", "down", puifai_on=True), garland_hand(104), NM(138, F - 44, "angry"),
             zoom=2, focus=(120, F - 44))
# 3 Nang Mai: don't cut it (close-up)
S[3] = scene(*base(), NM(124, F - 50, "angry", talk=True), zoom=3, focus=(126, F - 70))
# 4 a faint chirp from the branch, Puifai is still on his beret
S[4] = scene(*base(), group("fx-pulse", prop(p_notes, 96, 92), prop(p_notes, 104, 84)), K(80, F, "worried", "think", puifai_on=True),
             zoom=2, focus=(90, F - 70))
# 5 dad, down from the ladder, points at the branch on the roof
S[5] = scene(*base(), P(56, F, "dad", "happy", "point"), K(106, F, "determined", "down", puifai_on=True),
             zoom=2, focus=(90, F - 40))
# 6 ขจี says a spirit is here; dad looks left and right and laughs, she floats unseen beside ขจี
S[6] = scene(*base(), P(54, F, "dad", "laugh", "hips", face_b="happy"), K(98, F, "happy", "point", puifai_on=True),
             NM(128, F - 36, "default"), zoom=2, focus=(92, F - 40))
# 7 three-colour cloth tied round the trunk, branch still heavy on the roof
S[7] = scene(*base(ribbon=True), K(108, F, "happy", "cheer", puifai_on=True), group("fx-shake", prop(p_spark, 70, 100, "glow")),
             zoom=2, focus=(110, F - 60))
# 8 Puifai hops down and up the ladder rungs to the branch, chirping back
S[8] = scene(*base(), ladder(), PF(108, F - 40, "flap", "cheer"), group("fx-pulse", prop(p_notes, 118, F - 66)),
             K(70, F, "surprised", "point"), zoom=2, focus=(100, F - 50))
# 9 dad parts the leaves: a nest with three tiny chicks, beaks open
S[9] = scene(*base(), prop(p_nest, 118, 104), group("fx-pulse", prop(p_heart, 132, 86)), zoom=3, focus=(118, 100))
# 10 Nang Mai, gentle now: the chicks can't fly yet
S[10] = scene(*base(), prop(p_nest, 108, 104, 3, False), NM(134, 110, "happy", talk=True), zoom=3, focus=(122, 104))
# 11 dad props the branch with a stick; a ripe mango drops right into ขจี's hands
S[11] = scene(*base(stick=True), P(60, F, "dad", "happy", "hold"), K(112, F, "happy", "cheer", puifai_on=True),
              group("fx-fall", prop(p_mango, 112, F - 50)), zoom=2, focus=(92, F - 50))
# 12 who names the three chicks? ขจี waves, the spirit smiles by the nest
S[12] = scene(*base(stick=True, ribbon=True), prop(p_nest, 104, 112, 3, False), NM(140, F - 40, "happy"),
              K(96, F, "happy", "wave", puifai_on=True), zoom=2, focus=(110, F - 70))
save(OUT, S)
