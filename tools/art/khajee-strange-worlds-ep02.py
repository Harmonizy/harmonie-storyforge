"""khajee-strange-worlds ep02: the angry-balloon world. Usage: python tools/art/khajee-strange-worlds-ep02.py OUTDIR"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *  # noqa: F401,F403

OUT = sys.argv[1]
UN = lambda x, y, s, arms, mood, **k: P(x, y, s, "uncle", arms, mood, **k)
drops = '<g class="fx-float" fill="#5EC8FF" stroke="#2F8FD6" stroke-width="4">' + "".join(f'<path d="M{x} {y} q-20 34 0 48 q20 -14 0 -48z"/>' for x, y in ((300, 420), (380, 360), (230, 340))) + '</g>'
S = {}
S[1] = view(village(head_balloon(760, 560, 62) + KM("shock", 540, 1320, 1.1)))
S[2] = view(village(noodle_cart(820, 1300) + UN(560, 1300, 0.85, "down", "angry") + anger(680, 470, 1.7) + head_balloon(850, 520, 165, cls="fx-breathe") + K(200, 1320, 0.75, "surprised", "cheer")))
S[3] = view(village(noodle_cart(700, 1300) + UN(420, 1300, 0.95, "point", "shout", talk=True) + anger(560, 420, 1.7) + head_balloon(180, 520, 140, cls="fx-breathe")), 480, 900, 1.0)
S[4] = view(village(noodle_cart(900, 1300) + UN(680, 1300, 0.85, "down", "angry") + anger(800, 470, 1.7) + head_balloon(900, 500, 175, cls="fx-shake") + drops + KM("explain", 300, 1320, 0.95)))
S[5] = view(village(noodle_cart(820, 1300) + K(400, 1320, 1.15, "happy", "cheer") + bowl(400, 900, 1.3)), 480, 800, 1.1, fit=False)
S[6] = view(village(noodle_cart(820, 1300) + UN(780, 1300, 0.8, "down", "surprised") + head_balloon(930, 620, 70, cls="fx-breathe") + KM("cheer", 360, 1320, 1.0) + bowl(250, 760, 0.9)))
S[7] = view(village(UN(540, 1300, 1.0, "heart", "laugh", arms_b="open") + head_balloon(760, 420, 50, heart=True) + sparkles(700, 440, "#FFFFFF")), 540, 900, 1.0)
S[8] = view(village(UN(780, 1300, 0.85, "give", "proud") + head_balloon(150, 520, 90, cls="fx-breathe") + K(330, 1320, 1.0, "worried", "down")))
S[9] = view(village(KM("explain", 540, 1320, 1.15) + head_balloon(800, 560, 40, heart=True)), 540, 800, 1.1, fit=False)
save(OUT, S)
