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
    GM = lambda x, y, s, arms, mood, **k: ghost(P(x, y, s, "grandma", arms, mood, **k), x, y - 500 * s)
    S[1] = view(shop(sparkles(930, 760, "#FFFFFF") + glow(930, 800, 220), front=KM("shock", 380, 1320, 1.05) + counter(380, 640)))
    S[2] = view(shop("", front=GM(860, 1250, 0.85, "wave", "happy", arms_b="down") + KM("scared", 330, 1320, 1.0) + counter(330, 560)))
    S[3] = view(shop("", front=KM("listen", 300, 1320, 1.0) + counter(540, 900) + GM(760, 1280, 0.9, "point", "speak", arms_b="hold", talk=True) + bun(560, 1010, 1.6)))
    S[4] = view(shop("", front=K(540, 1320, 1.15, "worried", "cheer", chick=False) + counter(540, 900) + '<g class="fx-float">' + leaf(430, 990, -40, 1.5) + leaf(540, 975, 10, 1.5) + leaf(650, 990, 50, 1.5) + '</g>'), 540, 880, 1.1, fit=False)
    S[5] = view(shop(counter(820, 420) + bun(640, 1010, 1.4), front=KA(420, 1320, 1.0, "happy", "point", "wave") + GM(880, 1290, 0.85, "reach", "happy", arms_b="heart")))
    S[6] = view(shop(sparkles(780, 700, "#FFFFFF") + sparkles(820, 980, "#B9E6FF"), front=KM("wave", 300, 1320, 0.95) + counter(300, 520) + f'<g opacity=".55">{GM(780, 1280, 0.9, "wave", "laugh", arms_b="heart")}</g>'))
    S[7] = view(shop("", night=False, front=KM("shock", 540, 1320, 1.1) + counter(540, 900) + coin(420, 1010, 60) + coin(540, 995, 60) + coin(660, 1010, 60)), 540, 900, 0.95, fit=False)
    S[8] = view(shop(glow(930, 760, 200) + counter(220, 420) + bun(220, 1010, 1.4), front=KM("wave", 620, 1320, 1.0)))
elif EP == 4:  # swallowed a watermelon seed
    seedx = '<ellipse cx="740" cy="540" rx="34" ry="50" fill="#2B2230"/><path d="M640 440 L840 640 M840 440 L640 640" stroke="#E5383B" stroke-width="16" stroke-linecap="round"/>'
    S[1] = view(yard(KM("shock", 420, 1320, 1.1) + melon_slice(620, 880, 2.0, -15)))
    S[2] = view(yard(thought(720, 520, melon(720, 540, 70)) + K(380, 1320, 1.05, "worried", "think")))
    S[3] = view(yard('<path d="M520 180 Q620 260 680 420" stroke="#3E8E5A" stroke-width="10" fill="none"/>' + melon(690, 520, 95) + chick(690, 400, 1.0, "fx-float") + KM("worry", 380, 1320, 1.0, chick=False)))
    S[4] = view(yard(umbrella(500, 1120, 1.4) + KA(450, 1320, 1.05, "determined", "think", "down") + glass(760, 1180) + glass(760, 1180) + '<path d="M690 1000 l60 30 M700 960 l60 10" stroke="#FFFFFF" stroke-width="8"/>'))
    S[5] = view(yard(thought(740, 540, seedx) + KM("explain", 360, 1320, 1.0)))
    S[6] = view(yard(sprout_pot(760, 1300, 1.3) + K(400, 1320, 1.1, "surprised", "point")))
    S[7] = view(yard(sprout_pot(720, 1300, 1.2) + chick(560, 1290, 1.5) + KM("laugh", 300, 1320, 1.0, chick=False)))
elif EP == 5:  # mom's "just a sec", timed
    S[1] = view(street(K(420, 1320, 1.1, "determined", "point") + hand_clock(660, 820, 1, 2.0)))
    S[2] = view(street(stall(780, 1300) + P(450, 1300, 0.9, "mom", "point", "speak", talk=True)))
    S[3] = view(street(stall(820, 1300) + K(420, 1320, 1.1, "sad", "down") + zz(560, 300) + hand_clock(640, 960, 2, 1.8)), 480, 860, 1.1, fit=False)
    S[4] = view(street(stall(820, 1300) + '<g class="fx-shake">' + K(420, 1450, 1.05, "worried", "sit") + '</g>'))
    S[5] = view(street(stall(860, 1300) + P(600, 1300, 0.85, "mom", "open", "laugh", arms_b="shrug") + P(860, 1300, 0.85, "grandma", "open", "speak", talk=True) + KM("sad", 230, 1320, 0.8)))
    S[6] = view(street(KM("shock", 480, 1320, 1.1) + snack(300, 1000) + '<path d="M290 1070 q-10 40 6 70 M320 1070 q8 30 -4 60" stroke="#FF5E8A" stroke-width="12" fill="none"/>' + hand_clock(720, 740, 8, 2.2), sky="night"))
    S[7] = view(room(bed(800, 1290) + P(420, 1300, 0.95, "mom", "point", "speak", talk=True)))
    S[8] = view(room(bed(800, 1290) + KA(480, 1320, 1.2, "happy", "wave", "wai")), 500, 860, 1.2, fit=False)
    S[9] = view(room(bed(860, 1290) + P(700, 1300, 0.9, "mom", "hold", "proud") + hand_clock(700, 820, 0, 1.8) + KM("worry", 330, 1320, 0.95)))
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
