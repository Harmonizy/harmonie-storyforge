"""khajee-mix standalone clips, built from the shared kit. Usage: python tools/art/khajee-mix.py EP OUTDIR"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *  # noqa: F401,F403

EP, OUT = int(sys.argv[1]), sys.argv[2]
S = {}
if EP == 1:  # the blue UFO
    S[1] = view(hill(scope(720, 1300) + KM("determined", 420, 1300, 1.05)))
    S[2] = view(hill(bush(760, 1230) + orb(760, 900, 80) + KM("shock", 330, 1320)))
    S[3] = view(hill('<g class="fx-approach">' + orb(760, 760, 110) + '</g>' + KM("worry", 360, 1320, 1.05, chick=False)))
    S[4] = view(hill(orb(540, 560, 150) + shock_lines(540, 760) + K(540, 1330, 1.15, "surprised", "cheer", chick=False)), 540, 840, 1.15, fit=False)
    S[5] = view(hill(K(420, 1320, 1.0, "surprised", "point") + balloon(620, 640, 600, 900) + '<rect x="575" y="760" width="60" height="44" rx="6" fill="#FFF8EA" stroke="#C9A97A" stroke-width="5"/>'))
    S[6] = view(hill(thought(540, 600, '<rect x="440" y="520" width="200" height="150" rx="10" fill="#FFFFFF"/><circle cx="540" cy="590" r="40" fill="#8FE36B"/>') + P(820, 1310, 0.7, "kid", "wave", "happy", arms_b="down") + K(380, 1320, 1.0, "happy", "think")))
    S[7] = view(yard(balloon(860, 560, 840, 900) + P(820, 1310, 0.75, "kid", "wave", "laugh", arms_b="open") + KM("laugh", 420, 1320, 1.05), sky="night"))
elif EP == 3:  # 3 a.m. shop, the ghost grandma pays in leaves
    GM = lambda x, y, s, arms, mood, **k: ghost(P(x, y, s, "grandma", arms, mood, **k))
    S[1] = view(shop(sparkles(930, 760, "#FFFFFF"), front=K(380, 1320, 1.05, "surprised", "cheer") + counter(380, 640)))
    S[2] = view(shop("", front=GM(860, 1250, 0.85, "wave", "happy") + KM("scared", 330, 1320, 1.0) + counter(330, 560)))
    S[3] = view(shop("", front=K(300, 1320, 1.0, "default", "down") + counter(540, 900) + GM(760, 1280, 0.9, "point", "speak", talk=True) + bun(560, 1020)))
    S[4] = view(shop("", front=K(540, 1320, 1.2, "worried", "cheer", chick=False) + counter(540, 900) + '<g class="fx-float">' + leaf(460, 860, -30) + leaf(550, 820, 10) + leaf(640, 870, 40) + '</g>'), 540, 760, 1.2, fit=False)
    S[5] = view(shop("", front=K(330, 1320, 1.0, "happy", "point") + counter(540, 900) + bun(560, 1020) + GM(780, 1280, 0.9, "heart", "happy", arms_b="open")))
    S[6] = view(shop(sparkles(780, 700, "#FFFFFF"), front=K(300, 1320, 0.95, "surprised", "down") + counter(300, 520) + f'<g opacity=".5">{GM(780, 1280, 0.9, "wave", "laugh")}</g>'))
    S[7] = view(shop("", night=False, front=KM("shock", 540, 1320, 1.15) + counter(540, 900) + coin(420, 1010, 58) + coin(540, 995, 58) + coin(660, 1010, 58)), 540, 780, 1.1, fit=False)
    S[8] = view(shop(glow(930, 760, 200), front=KM("wave", 380, 1320, 1.05) + counter(380, 640) + bun(500, 1020)))
else:  # cutting nails at night
    S[1] = view(room(lamp(160, 1180) + bed(760, 1290) + K(430, 1320, 1.15, "default", "think") + clippers(600, 1000, 1.6)), 480, 880, 1.15, fit=False)
    S[2] = view(room(bed(800, 1290) + P(320, 1300, 0.9, "mom", "point", "speak", talk=True) + K(760, 1320, 0.95, "worried", "down")))
    S[3] = view(room(lamp(160, 1180) + bed(760, 1290) + K(450, 1320, 1.2, "determined", "think", chick=False) + clippers(620, 980, 1.6)), 480, 860, 1.2, fit=False)
    S[4] = view(room(bed(560, 1290) + KM("sleepy", 560, 1350) + zz(760, 640), dark=True))
    S[5] = view(room('<g class="fx-shake"><path d="M740 720 Q790 470 830 560 Q870 470 920 720z" fill="#121638"/></g>' + bed(460, 1290) + KM("scared", 420, 1330, 1.15), dark=True), 560, 900, 1.15, fit=False)
    S[6] = view(room(beam(760, 880, 380, 1300) + P(780, 1300, 0.9, "mom", "hold", "laugh") + K(380, 1320, 1.0, "sad", "wai"), dark=True))
    S[7] = view(room(bed(620, 1290) + thought(560, 560, oil_lamp(560, 560)) + P(820, 1300, 0.85, "mom", "open", "speak", talk=True) + KM("listen", 360, 1320, 0.95)), 580, 1000, 1.0)
    S[8] = view(room(lamp(140, 1180) + bed(560, 1290) + KM("laugh", 500, 1320) + P(860, 1300, 0.85, "mom", "hold", "laugh", arms_b="heart")))
save(OUT, S)
