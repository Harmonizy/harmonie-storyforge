"""khajee-friendly-spirits ep02: dusk yard set, reused; framing varies by zoom."""
import sys, os
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
DEFS = '''<defs><linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#6E79D6"/><stop offset=".5" stop-color="#F29BB8"/><stop offset="1" stop-color="#FFC48C"/></linearGradient>
<radialGradient id="glow"><stop offset="0" stop-color="#FFE9A8" stop-opacity=".9"/><stop offset="1" stop-color="#FFE9A8" stop-opacity="0"/></radialGradient>
<radialGradient id="mint"><stop offset="0" stop-color="#E8FFF4"/><stop offset="1" stop-color="#9FE3C6" stop-opacity="0"/></radialGradient></defs>'''
def svg(*p): return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 1920">{DEFS}{"".join(p)}</svg>'
def view(world, cx=540, cy=1000, z=1.0):
    for t in TOPS:
        assert 900 + (t - cy) * z >= 300, f"Khajee's head under the banner ({900 + (t - cy) * z:.0f})"
    TOPS.clear()
    # zoom the whole world around (cx, cy), keeping that point at (540, 900)
    return f'<g transform="translate({540-cx*z:.0f} {900-cy*z:.0f}) scale({z})">{world}</g>'
TOPS = []
def K(x, y, s=1.1, face="default", pose="down", chick=True, rot=0):
    TOPS.append(y - (130 if pose == "sit" else 0) - (880 if chick else 800) * s)
    c = "" if chick else ' data-chick="0"'
    r = f' rotate({rot})' if rot else ""
    return f'<use data-char="khajee" data-face="{face}" data-pose="{pose}"{c} transform="translate({x} {y}) scale({s}){r}"/>'
def windows(state):
    fill = {"lit": "#FFD98A", "dark": "#2C2A52", "blink": "#FFD98A"}[state]
    w = "".join(f'<rect x="{x}" y="{y}" width="110" height="130" rx="8" fill="{fill}" stroke="#4B3A5E" stroke-width="10"/>' for x, y in ((90, 760), (300, 760)))
    if state == "blink":
        w += '<g class="fx-flicker">' + "".join(f'<rect x="{x}" y="760" width="110" height="130" rx="8" fill="#2C2A52"/>' for x in (90, 300)) + '</g>'
    if state != "dark":
        w += '<circle cx="250" cy="830" r="260" fill="url(#glow)" opacity=".55"/>'
    return w
def house(state):
    return ('<path d="M-40 620 L250 430 L560 620z" fill="#B5503F"/><path d="M-20 600 L250 445 L530 600" stroke="#E7B65A" stroke-width="10" fill="none"/>'
            '<rect x="0" y="610" width="520" height="580" fill="#8C6A9E"/>'
            + "".join(f'<rect x="0" y="{630+i*56}" width="520" height="4" fill="#7A5A8C"/>' for i in range(10))
            + windows(state) + '<rect x="200" y="960" width="120" height="230" rx="6" fill="#4B3A5E"/>'
            '<rect x="-20" y="1150" width="560" height="40" fill="#6B4E7A"/>')
def spirit_house(x=870, y=1190, s=1.0):
    return (f'<g transform="translate({x} {y}) scale({s})"><rect x="-22" y="-300" width="44" height="300" fill="#F3EEE6"/>'
            '<rect x="-100" y="-330" width="200" height="34" fill="#E9E1D3"/><rect x="-74" y="-480" width="148" height="150" fill="#FFFFFF"/>'
            '<rect x="-26" y="-445" width="52" height="115" rx="26" fill="#6E79D6"/><path d="M-112 -480 L0 -590 L112 -480z" fill="#C0453A"/>'
            '<path d="M-84 -516 L0 -606 L84 -516" stroke="#E3B04B" stroke-width="9" fill="none"/>'
            '<g fill="#FF9A3C"><circle cx="-80" cy="-320" r="15"/><circle cx="-52" cy="-312" r="15"/><circle cx="52" cy="-312" r="15"/><circle cx="80" cy="-320" r="15"/></g></g>')
def mango(chao_in=""):
    return ('<path d="M995 1190 L1010 760 L1050 760 L1070 1190z" fill="#7A4E34"/><path d="M1020 860 L940 780" stroke="#7A4E34" stroke-width="26"/>'
            '<g class="fx-sway"><g fill="#2D6E7E"><circle cx="1030" cy="640" r="170"/><circle cx="900" cy="700" r="120"/><circle cx="1100" cy="760" r="120"/></g>'
            '<g fill="#FF9F43"><ellipse cx="930" cy="760" rx="16" ry="24"/><ellipse cx="1060" cy="790" rx="16" ry="24"/></g></g>' + chao_in)
def marigolds(x=250, y=1250, s=1.0):
    fl = "".join(f'<circle cx="{dx}" cy="{dy}" r="30" fill="#FF8C1A"/><circle cx="{dx}" cy="{dy}" r="14" fill="#FFB347"/>' for dx, dy in ((-70, -60), (0, -90), (70, -60), (-35, -20), (40, -15)))
    return f'<g transform="translate({x} {y}) scale({s})"><ellipse cx="0" cy="10" rx="140" ry="20" fill="#000" opacity=".15"/><path d="M-120 0 Q0 -150 120 0z" fill="#3E7F73"/><g class="fx-sway">{fl}</g></g>'
def sky(): return ('<rect x="-900" y="-400" width="2900" height="1700" fill="#F7A9B0"/><rect x="-900" width="2900" height="1300" fill="url(#sky)"/><rect x="-900" y="1100" width="2900" height="200" fill="#FFC48C"/><circle cx="760" cy="520" r="80" fill="#FFE2B0" opacity=".9"/>'
                   '<g class="fx-drift" fill="#FFF1F5" opacity=".75"><ellipse cx="300" cy="380" rx="140" ry="34"/><ellipse cx="820" cy="320" rx="110" ry="28"/></g>')
def ground(): return ('<path d="M-900 1180 H2000 V2600 H-900z" fill="#E2B07E"/><path d="M-900 1180 H2000 V1215 H-900z" fill="#5FA89A"/>'
                      '<path d="M520 1920 L600 1190 H700 L860 1920z" fill="#F0CDA0"/>')
def fireflies(): return '<g class="fx-float" fill="#FFF3A8">' + "".join(f'<circle cx="{x}" cy="{y}" r="7"/>' for x, y in ((140,1060),(620,880),(760,1080),(980,980))) + '</g>'
CUT = '<style>.cutdark{opacity:0;animation:cutdark 1.1s steps(1) forwards}@keyframes cutdark{0%{opacity:0}100%{opacity:1}}</style>'
def world(state="lit", extra="", chao_tree="", sh=(680, 1190, 1.2)):
    if state == "cut":
        return (world("lit", "", chao_tree, sh) + '<g class="cutdark">' + windows("dark")
                + '<g opacity=".7"><rect x="-900" y="-400" width="2900" height="1600" fill="#1B1840"/></g>'
                + '<rect x="-900" y="1180" width="2900" height="1500" fill="#1B1840" opacity=".28"/></g>' + extra)
    veil = '<g opacity=".7"><rect x="-900" y="-400" width="2900" height="1600" fill="#1B1840" class="fx-flicker"/></g>' if state == "dark" else ""
    gdim = '<rect x="-900" y="1180" width="2900" height="1500" fill="#1B1840" opacity=".28"/>' if state == "dark" else ""
    glow = f'<circle cx="{sh[0]}" cy="{sh[1]-480*sh[2]}" r="{150*sh[2]:.0f}" fill="url(#glow)" class="fx-pulse"/>'
    return sky() + house(state) + glow + spirit_house(*sh) + mango() + veil + chao_tree + ground() + gdim + fireflies() + extra
def chao(x, y, s=1.0, mood="smile", hic=False, puff=1.0, glow=True, round_=False, rot=0):
    eyes = {"huge": '<circle cx="-30" cy="-24" r="30" fill="#fff" stroke="#1F2A30" stroke-width="4"/><circle cx="30" cy="-24" r="30" fill="#fff" stroke="#1F2A30" stroke-width="4"/><circle cx="-30" cy="-22" r="13" fill="#1F2A30"/><circle cx="30" cy="-22" r="13" fill="#1F2A30"/>', "big": '<circle cx="-28" cy="-22" r="20" fill="#fff"/><circle cx="28" cy="-22" r="20" fill="#fff"/><circle cx="-28" cy="-20" r="11" fill="#1F2A30"/><circle cx="28" cy="-20" r="11" fill="#1F2A30"/>',
            "laugh": '<path d="M-40 -20 q12 -14 24 0 M16 -20 q12 -14 24 0" stroke="#1F2A30" stroke-width="7" fill="none" stroke-linecap="round"/>'}.get(mood,
            '<circle cx="-26" cy="-20" r="9" fill="#1F2A30" class="fx-blink"/><circle cx="26" cy="-20" r="9" fill="#1F2A30" class="fx-blink"/>')
    mouth = {"smile": '<path d="M-16 18 q16 14 32 0" stroke="#2E5A4C" stroke-width="5" fill="none" stroke-linecap="round"/>',
             "laugh": '<path d="M-24 12 Q0 48 24 12z" fill="#2E5A4C"/>', "big": '<ellipse cx="0" cy="22" rx="12" ry="16" fill="#2E5A4C"/>',
             "huge": '<ellipse cx="0" cy="26" rx="16" ry="20" fill="#2E5A4C"/>', "hic": '<ellipse cx="0" cy="20" rx="9" ry="11" fill="#2E5A4C"/>', "puff": '<path d="M-10 20 h20" stroke="#2E5A4C" stroke-width="5"/>'}[mood]
    marks = ('<g class="fx-pulse" stroke="#FFFFFF" stroke-width="7" stroke-linecap="round"><path d="M100 -90 l30 -30 M115 -50 l40 -6 M96 -126 l6 -40"/></g>' if hic else "")
    g = '<circle cx="0" cy="0" r="170" fill="url(#mint)" class="fx-pulse"/>' if glow else ""
    return (f'<g transform="translate({x} {y}) rotate({rot}) scale({s})">{g}<g class="{"fx-shake" if hic else "fx-float"}"><g transform="scale({puff} {puff})">'
            + ('<circle cx="0" cy="0" r="95" fill="#CFF3E0" stroke="#8FD6B8" stroke-width="4"/><ellipse cx="-50" cy="12" rx="22" ry="16" fill="#F7A9B8"/><ellipse cx="50" cy="12" rx="22" ry="16" fill="#F7A9B8"/>' if round_ else '<path d="M-80 30 Q-80 -90 0 -90 Q80 -90 80 30 L80 90 Q60 70 40 90 Q20 70 0 90 Q-20 70 -40 90 Q-60 70 -80 90z" fill="#CFF3E0" stroke="#8FD6B8" stroke-width="4"/>') +
            '<ellipse cx="-92" cy="20" rx="20" ry="13" fill="#CFF3E0"/><ellipse cx="92" cy="20" rx="20" ry="13" fill="#CFF3E0"/>'
            '<path d="M-36 -86 L-36 -128 L-18 -106 L0 -136 L18 -106 L36 -128 L36 -86z" fill="#F4CF73"/>'
            f'{eyes}<ellipse cx="-46" cy="6" rx="14" ry="9" fill="#F7A9B8"/><ellipse cx="46" cy="6" rx="14" ry="9" fill="#F7A9B8"/>{mouth}</g>{marks}</g></g>')
def puifai(x, y, s=1.0, mood="happy", flip=False, rot=0):
    eye = '<path d="M14 -34 l10 6 l-10 4" stroke="#3A2A1A" stroke-width="4" fill="none"/>' if mood == "sneeze" else '<circle cx="18" cy="-30" r="5" fill="#3A2A1A" class="fx-blink"/>'
    burst = ('<g stroke="#FFFFFF" stroke-width="7" stroke-linecap="round" class="fx-pulse"><path d="M62 -40 l80 -30 M62 -24 l90 10 M58 -56 l46 -64 M60 -8 l70 40"/></g>'
             '<g fill="#FF8C1A" class="fx-float"><circle cx="110" cy="-80" r="10"/><circle cx="140" cy="-30" r="8"/><circle cx="90" cy="-120" r="7"/></g>') if mood == "sneeze" else ""
    sx = -s if flip else s
    if mood == "scrunch":
        eye = '<path d="M10 -34 l12 4 M10 -26 l12 -4" stroke="#3A2A1A" stroke-width="4"/>'
        burst = '<g fill="#FFFFFF" opacity=".9" class="fx-pulse"><circle cx="58" cy="-20" r="8"/><circle cx="74" cy="-34" r="6"/><circle cx="70" cy="-8" r="5"/></g>'
    return (f'<g transform="translate({x} {y}) rotate({rot}) scale({sx} {s})"><ellipse cx="0" cy="34" rx="40" ry="8" fill="#000" opacity=".15"/><g class="fx-breathe">'
            '<ellipse cx="0" cy="0" rx="38" ry="32" fill="#F9D978"/><circle cx="10" cy="-26" r="24" fill="#F9D978"/>'
            f'{eye}<path d="M30 -24 l16 5 l-16 6z" fill="#E9A14B"/><path d="M-20 -4 q-14 4 -8 16 q10 -2 14 -12z" fill="#EFC75E"/>'
            '<path d="M-8 30 v10 M8 30 v10" stroke="#E9A14B" stroke-width="5"/></g>' + burst + '</g>')
def dust(x, y): return f'<g fill="#F6E3C8" class="fx-pulse"><circle cx="{x-170}" cy="{y}" r="34"/><circle cx="{x-215}" cy="{y-30}" r="22"/><circle cx="{x+190}" cy="{y}" r="34"/><circle cx="{x+235}" cy="{y-30}" r="22"/></g>'
def shout(x, y): return f'<g transform="translate({x} {y})"><g class="fx-shake" stroke="#FFFFFF" stroke-width="10" stroke-linecap="round"><path d="M0 0 l60 -40 M10 30 l80 0 M0 60 l60 40"/></g></g>'
def nod(x, y): return f'<g stroke="#FFFFFF" stroke-width="7" fill="none" stroke-linecap="round" opacity=".9"><path d="M{x-60} {y} q-20 40 0 80 M{x+60} {y} q20 40 0 80"/></g>'
def falllines(x, y): return f'<g stroke="#FFFFFF" stroke-width="6" opacity=".8" stroke-linecap="round"><path d="M{x-40} {y-160} v-70 M{x} {y-180} v-90 M{x+40} {y-160} v-70"/></g>'

def pot(x, y): return (f'<g transform="translate({x} {y})"><path d="M-70 0 L-55 -150 H55 L70 0z" fill="#3E6FA8"/><rect x="-62" y="-170" width="124" height="26" rx="8" fill="#5B8BC4"/>'
    '<path d="M0 -170 V-300 M0 -230 L-50 -280 M0 -250 L50 -300" stroke="#3E7F73" stroke-width="10"/>'
    '<g class="fx-sway">' + "".join(f'<circle cx="{dx}" cy="{dy}" r="30" fill="#FF8C1A"/><circle cx="{dx}" cy="{dy}" r="13" fill="#FFB347"/>' for dx, dy in ((0,-310),(-55,-285),(55,-305))) + '</g></g>')
def arc(x1, y1, x2, y2): return f'<path d="M{x1} {y1} Q{(x1+x2)/2} {min(y1,y2)-160} {x2} {y2}" stroke="#FFFFFF" stroke-width="8" stroke-dasharray="4 22" stroke-linecap="round" fill="none" opacity=".9"/>'
def branch(): return '<path d="M840 870 Q960 840 1080 860" stroke="#7A4E34" stroke-width="22" stroke-linecap="round" fill="none"/>'
def hicburst(x, y, s=1.0): return f'<g transform="translate({x} {y}) scale({s})"><g class="fx-shake" stroke="#FFFFFF" stroke-width="11" stroke-linecap="round"><path d="M-60 -40 l-40 -40 M0 -60 v-60 M60 -40 l40 -40 M80 10 h60 M-80 10 h-60"/></g></g>'
S = {}
S[1] = CUT + view(world("cut", hicburst(690, 640, 1.7) + marigolds(180, 1260) + K(380, 1430, 1.0, "surprised", "point")), 560, 930, 1.0)
S[2] = view(world("lit", marigolds(660, 1210, 1.6) + K(360, 1430, 1.05, "happy", "wai", chick=False) + puifai(360-70*1.05, 1430-838*1.05, 1.3, "scrunch", flip=True)), 470, 960, 1.3)
S[3] = view(world("lit", chao(680, 930, 1.35, "hic", hic=True) + K(300, 1430, 1.0, "surprised", "down")), 540, 1000, 1.0)
S[4] = view(world("dark", '<ellipse cx="380" cy="1200" rx="160" ry="26" fill="#CFF3E0" opacity=".35"/>' + chao(380, 960, 1.0, "hic", hic=True)), 380, 960, 1.9)
S[5] = view(world("lit", chao(330, 960, 1.3, "smile", rot=12) + nod(330, 760) + K(690, 1430, 1.0, "determined", "cheer") + shout(560, 820)), 540, 1040, 1.0)
S[6] = view(world("lit", chao(330, 920, 1.4, "huge", hic=True) + K(600, 1560, 1.0, "surprised", "sit") + dust(640, 1440)), 540, 1060, 1.0)
S[7] = view(world("dark", K(560, 1480, 1.0, "worried", "think"), '<g fill="#3F8FA0"><circle cx="840" cy="640" r="60"/><circle cx="1080" cy="600" r="70"/></g><g fill="#FF9F43"><ellipse cx="850" cy="700" rx="18" ry="26"/><ellipse cx="1060" cy="680" rx="18" ry="26"/><ellipse cx="990" cy="560" rx="16" ry="24"/></g>' + chao(960, 720, 1.4, "puff", round_=True) + branch() + '<path d="M820 600 Q860 560 900 590" stroke="#7A4E34" stroke-width="16" stroke-linecap="round" fill="none"/>'), 760, 960, 1.0)
S[8] = view(world("dark", marigolds(300, 1300, 1.4) + arc(700, 690, 330, 1120) + puifai(330, 1180, 1.7, rot=40) + K(720, 1480, 1.0, "surprised", "down", chick=False)), 520, 1080, 1.05)
S[9] = view(world("dark", marigolds(260, 1320, 1.4) + puifai(260, 1170, 1.8, "sneeze") + chao(900, 880, 1.05, "huge", rot=-35) + falllines(900, 880)
               + K(620, 1490, 0.95, "surprised", "down", chick=False)), 540, 1060, 1.0)
S[10] = view(world("lit", chao(600, 960, 1.15, "laugh") + puifai(780, 1110, 1.3)), 620, 1000, 1.6)
S[11] = view(world("dark", chao(300, 940, 1.3, "laugh") + hicburst(700, 600, 0.9) + K(700, 1440, 1.05, "happy", "cheer")), 540, 1040, 1.0)
S[12] = view(world("lit", marigolds(170, 1290) + chao(330, 940, 1.3, "smile") + K(730, 1430, 1.05, "happy", "wave")), 540, 1040, 1.0)
for n, body in S.items():
    open(f"{OUT}/scene{n}.svg", "w").write(svg(body))
print(len(S), "scenes")
