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
