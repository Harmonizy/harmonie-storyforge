"""khajee-strange-worlds ep03: lies make flowers grow on your head. Usage: python tools/art/khajee-strange-worlds-ep03.py OUTDIR"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *  # noqa: F401,F403

OUT = sys.argv[1]
HOUSE = lambda extra: room(extra, wall="#B98A62")
GM = lambda x, y, s, arms, mood, **k: P(x, y, s, "grandma", arms, mood, **k)
S = {}
S[1] = view(village(K(540, 1320, 1.1, "surprised", "cheer") + flower(430, 470, 2.2)))
S[2] = view(village(P(720, 1300, 0.8, "kid", "belly", "laugh") + flower(720, 520, 2.2) + KM("laugh", 330, 1320, 1.0)))
S[3] = view(HOUSE(vase(660, 1250, broken=True, s=2.0) + KM("worry", 380, 1320, 1.1)))
S[4] = view(HOUSE(GM(780, 1300, 0.9, "point", "speak", talk=True) + K(360, 1320, 1.0, "worried", "down") + flower(290, 480, 1.4)))
S[5] = view(HOUSE(vase(680, 1250, broken=True, s=1.8) + KM("sorry", 400, 1320, 1.1)))
S[6] = view(HOUSE(GM(700, 1300, 0.95, "open", "happy", talk=True) + flower(620, 380, 1.8) + flower(700, 340, 2.0) + flower(780, 380, 1.8) + K(300, 1320, 0.95, "sad", "wai")))
S[7] = view(HOUSE(GM(600, 1300, 1.0, "lap", "happy") + flower(540, 320, 1.1, cls="fx-sway") + flower(600, 290, 1.2, cls="fx-sway") + flower(660, 320, 1.1, cls="fx-sway")), 600, 560, 1.4, fit=False)
S[8] = view(HOUSE(vase(560, 1180, s=1.5) + flower(520, 860, 1.6, cls="fx-sway") + flower(560, 840, 1.7, cls="fx-sway") + flower(600, 860, 1.6, cls="fx-sway") + GM(820, 1300, 0.9, "belly", "laugh", arms_b="open") + K(290, 1320, 0.95, "worried", "wai") + flower(240, 480, 1.8)))
S[9] = view(village(KM("explain", 540, 1320, 1.15) + flower(680, 560, 1.4, cls="fx-sway")), 540, 820, 1.1, fit=False)
save(OUT, S)
