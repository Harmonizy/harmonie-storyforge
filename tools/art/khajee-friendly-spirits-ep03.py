"""khajee-friendly-spirits ep03: sunny morning yard, big mango tree with a nest; Nang Mai and Dad."""
import sys, os, importlib.util
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
_spec = importlib.util.spec_from_file_location("sw", os.path.join(os.path.dirname(__file__), "khajee-strange-worlds-ep01.py"))
DEFS = '''<defs><linearGradient id="day" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#6FBDF0"/><stop offset="1" stop-color="#D6F0FB"/></linearGradient>
<radialGradient id="glow"><stop offset="0" stop-color="#FFE0EC" stop-opacity=".95"/><stop offset="1" stop-color="#FFE0EC" stop-opacity="0"/></radialGradient></defs>'''
def svg(*p): return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 1920">{DEFS}{STYLE}{"".join(p)}</svg>'
TOPS = []
FEET = []
def view(w, cx=540, cy=1000, z=1.0, fit=True):
    # fit everyone between the banner (screen y 300) and the caption (feet at screen y 1190)
    if FEET and fit:
        top, feet = min(TOPS), max(FEET)
        z = min(z, 800 / (feet - top))
        cy = feet - 290 / z
    else:
        for t in TOPS: cy = min(cy, t + 500 / z)
    TOPS.clear(); FEET.clear()
    return f'<g transform="translate({540-cx*z:.0f} {900-cy*z:.0f}) scale({z})">{w}</g>'
STYLE = '<style>.alta{animation:altk 1.4s steps(1) infinite}.altb{animation:altk 1.4s steps(1) infinite;animation-delay:-.7s}@keyframes altk{0%{opacity:1}50%{opacity:0}}</style>'
def hollow(x, y, s=1.0): return f'<g transform="translate({x} {y}) scale({s})"><ellipse cx="0" cy="0" rx="120" ry="150" fill="#8B5A2B"/><ellipse cx="0" cy="10" rx="92" ry="122" fill="#3E2614"/></g>'
def NA(x, y, s, mood, aa, ab, float_=True):
    return f'<g class="alta">{nangmai(x, y, s, mood, aa, float_)}</g><g class="altb">{nangmai(x, y, s, mood, ab, float_)}</g>'
def KA(x, y, s, face, pa, pb, chick=True):
    """Khajee gesturing: two poses swapped every 0.7 s."""
    return f'<g class="alta">{K(x, y, s, face, pa, chick)}</g><g class="altb">{K(x, y, s, face, pb, chick)}</g>'
def K(x, y, s=1.0, face="default", pose="down", chick=True):
    TOPS.append(y - (880 if chick else 800) * s - 30); FEET.append(y + 20)
    c = "" if chick else ' data-chick="0"'
    return f'<use data-char="khajee" data-face="{face}" data-pose="{pose}"{c} transform="translate({x} {y}) scale({s})"/>'
def arms_svg(a, sleeve, skin):
    """Each arm 'M x y L x y [L x y]': sleeve on the upper 45%, skin forearm, a hand at the end."""
    import re
    out = ""
    for part in a.split("M")[1:]:
        pts = [tuple(map(float, q.split())) for q in re.split(r"L", part.strip())]
        (x0, y0), (x1, y1) = pts[0], pts[1]
        mx, my = x0 + (x1 - x0) * .45, y0 + (y1 - y0) * .45
        rest = " ".join(f"L{x:.0f} {y:.0f}" for x, y in pts[1:])
        out += (f'<path d="M{mx:.0f} {my:.0f} {rest}" stroke="{skin}" stroke-width="38" stroke-linecap="round" stroke-linejoin="round" fill="none"/>'
                f'<path d="M{x0:.0f} {y0:.0f} L{mx:.0f} {my:.0f}" stroke="{sleeve}" stroke-width="56" stroke-linecap="round"/>'
                f'<circle cx="{pts[-1][0]:.0f}" cy="{pts[-1][1]:.0f}" r="26" fill="{skin}"/>')
    return out
def mom(x, y, s=1.0, arms="down", face="smile"): return person(x, y, s, "#4A2E22", "#7FC6E8", "#2B3A67", "mom", arms, face) + f'<path d="M{x-80*s} {y-600*s} H{x+80*s} L{x+100*s} {y-250*s} H{x-100*s}z" fill="#24305E"/>'
def grandma(x, y, s=1.0, arms="down", face="smile"): return person(x, y, s, "#E9E6EF", "#C9B6E4", "#F3E6CC", "grandma", arms, face)
def kid(x, y, s=0.8): return person(x, y, s, "#2B2230", "#FF9F68", "#3E6FA8", "kid", "down", "open")
def uncle(x, y, s=1.0): return person(x, y, s, "#2B2230", "#3FA7A0", "#5A6B8C", "uncle", "serve", "smile")
def dad(x, y, s=0.9, arms="down", face="smile", saw=True, ground=True):
    skin = "#E8B98E"; TOPS.append(y - 990 * s - 30)
    if ground: FEET.append(y + 20)
    a = {"down": "M-118 -620 L-150 -420 M118 -620 L150 -420", "point": "M-118 -620 L-150 -420 M118 -620 L260 -760",
         "shrug": "M-118 -620 L-200 -520 L-260 -600 M118 -620 L200 -520 L260 -600", "reach": "M-118 -620 L-170 -460 L-120 -360 M118 -620 L240 -700 L330 -820"}[arms]
    mouth = {"smile": '<path d="M-26 -778 q26 22 52 0" stroke="#7A3A2A" stroke-width="7" fill="none" stroke-linecap="round"/>',
             "laugh": '<path d="M-30 -790 Q0 -736 30 -790z" fill="#7A3A2A"/>', "o": '<ellipse cx="0" cy="-775" rx="14" ry="18" fill="#7A3A2A"/>'}[face]
    sw = '<g transform="translate(150 -640) rotate(-30)"><path d="M0 -20 H220 V16 H0z" fill="#5E6B78"/><path d="M0 16 l10 14 l10 -14 l10 14 l10 -14 l10 14 l10 -14 l10 14 l10 -14 l10 14 l10 -14 l10 14 l10 -14 l10 14 l10 -14 l10 14 l10 -14 l10 14 l10 -14 l10 14 l10 -14 l10 14 l10 -14 z" fill="#5E6B78"/><rect x="-60" y="-24" width="70" height="48" rx="14" fill="#C0503F"/></g>' if saw else ""
    return (f'<g transform="translate({x} {y}) scale({s})"><ellipse cx="0" cy="6" rx="150" ry="22" fill="#000" opacity=".13"/><g class="fx-breathe">'
            f'<rect x="-76" y="-300" width="64" height="290" rx="26" fill="{skin}"/><rect x="12" y="-300" width="64" height="290" rx="26" fill="{skin}"/>'
            '<ellipse cx="-50" cy="-10" rx="58" ry="26" fill="#3A3A48"/><ellipse cx="50" cy="-10" rx="58" ry="26" fill="#3A3A48"/>'
            '<path d="M-110 -470 L-120 -290 H120 L110 -470z" fill="#2B3A67"/><path d="M-120 -700 Q0 -740 120 -700 L120 -460 H-120z" fill="#F28C6B"/>'
            + arms_svg(a, "#F28C6B", skin) + f'{sw}'
            f'</g><rect x="-34" y="-760" width="68" height="70" fill="{skin}"/><path d="M-118 -850 Q-110 -990 0 -985 Q110 -990 118 -850 Q60 -900 0 -892 Q-60 -900 -118 -850z" fill="#1F1A22"/>'
            f'<circle cx="0" cy="-830" r="112" fill="{skin}"/><path d="M-112 -850 Q-100 -960 0 -955 Q100 -960 112 -850 Q50 -905 0 -900 Q-50 -905 -112 -850z" fill="#1F1A22"/>'
            '<g class="fx-blink"><circle cx="-40" cy="-830" r="11" fill="#1F1A22"/><circle cx="40" cy="-830" r="11" fill="#1F1A22"/></g>'
            + {"laugh": '<path d="M-66 -880 q26 -18 52 0 M14 -880 q26 -18 52 0"', "o": '<path d="M-66 -870 q26 -26 52 -10 M14 -880 q26 -16 52 10"'}.get(face, '<path d="M-66 -872 h52 M14 -872 h52"') + ' stroke="#1F1A22" stroke-width="9" stroke-linecap="round" fill="none"/>'
            + f'{mouth}</g>')
def dadhead(x, y, s=1.0, face="o"):
    mouth = {"o": '<ellipse cx="0" cy="40" rx="14" ry="18" fill="#7A3A2A"/>', "smile": '<path d="M-26 34 q26 22 52 0" stroke="#7A3A2A" stroke-width="7" fill="none"/>'}[face]
    return (f'<g transform="translate({x} {y}) scale({s})"><circle cx="0" cy="0" r="112" fill="#E8B98E"/><path d="M-112 -20 Q-100 -130 0 -125 Q100 -130 112 -20 Q50 -75 0 -70 Q-50 -75 -112 -20z" fill="#1F1A22"/>'
            f'<circle cx="-40" cy="0" r="14" fill="#fff"/><circle cx="40" cy="0" r="14" fill="#fff"/><circle cx="-40" cy="2" r="8" fill="#1F1A22"/><circle cx="40" cy="2" r="8" fill="#1F1A22"/>{mouth}</g>')
def nangmai(x, y, s=1.0, mood="pout", arms="cross", float_=True):
    TOPS.append(y - 120 * s)
    mouth = {"pout": '<path d="M-10 26 q10 -8 20 0" stroke="#A04A5A" stroke-width="5" fill="none"/>', "smile": '<path d="M-14 20 q14 14 28 0" stroke="#A04A5A" stroke-width="5" fill="none"/>',
             "wink": '<path d="M-14 20 q14 14 28 0" stroke="#A04A5A" stroke-width="5" fill="none"/>'}[mood]
    eyes = ('<circle cx="-20" cy="0" r="7" fill="#2B2230"/><path d="M12 0 q8 -8 16 0" stroke="#2B2230" stroke-width="5" fill="none"/>' if mood == "wink"
            else '<g class="fx-blink"><circle cx="-20" cy="0" r="7" fill="#2B2230"/><circle cx="20" cy="0" r="7" fill="#2B2230"/></g>')
    a = {"cross": "M-46 70 L30 90 M46 70 L-30 96", "wave": "M-46 70 L-70 130 M46 70 L90 -10", "plead": "M-46 70 L-6 40 M46 70 L6 40", "wag": "M-46 70 L-30 130 M46 70 L90 20 L100 -40", "guard": "M-46 70 L-110 60 L-150 20 M46 70 L110 60 L150 20"}[arms]
    return (f'<g transform="translate({x} {y}) scale({s})"><circle cx="0" cy="40" r="170" fill="url(#glow)" class="fx-pulse"/><g class="{'fx-float' if float_ else 'fx-breathe'}">'
            '<path d="M-60 60 Q0 40 60 60 L90 220 Q0 250 -90 220z" fill="#B7A6E8" opacity=".95"/><path d="M-50 70 L50 110" stroke="#F4CF73" stroke-width="12"/>'
            '<path d="M-54 -10 Q-60 -80 0 -80 Q60 -80 54 -10 L60 90 L-60 90z" fill="#2B2230"/><circle cx="0" cy="0" r="52" fill="#FFD9C7"/>'
            f'<circle cx="40" cy="-52" r="16" fill="#FFFFFF"/><circle cx="40" cy="-52" r="6" fill="#FFE07A"/>{eyes}'
            '<ellipse cx="-30" cy="16" rx="10" ry="6" fill="#F7A9B8"/><ellipse cx="30" cy="16" rx="10" ry="6" fill="#F7A9B8"/>'
            f'{mouth}<path d="{a}" stroke="#B7A6E8" stroke-width="32" stroke-linecap="round" stroke-linejoin="round" fill="none"/><path d="{a}" stroke="#FFD9C7" stroke-width="20" stroke-linecap="round" stroke-linejoin="round" fill="none" stroke-dasharray="0 60 300"/></g></g>')
def garland(x, y): return f'<g transform="translate({x} {y})"><path d="M0 -20 v20" stroke="#E84A5F" stroke-width="6"/>' + "".join(f'<circle cx="{40*__import__("math").sin(a/8*6.283):.0f}" cy="{30+40*(1-__import__("math").cos(a/8*6.283))/2*2:.0f}" r="13" fill="#FFFFFF" stroke="#D8E8D0" stroke-width="3"/>' for a in range(8)) + '<circle cx="0" cy="110" r="14" fill="#E84A5F"/></g>'
def puifai(x, y, s=1.0, rot=0):
    return (f'<g transform="translate({x} {y}) rotate({rot}) scale({s})"><g class="fx-shake">'
            '<ellipse cx="0" cy="0" rx="38" ry="32" fill="#F9D978"/><circle cx="10" cy="-26" r="24" fill="#F9D978"/><circle cx="18" cy="-30" r="5" fill="#3A2A1A"/>'
            '<path d="M30 -24 l16 5 l-16 6z" fill="#E9A14B"/><path d="M-20 -4 q-14 4 -8 16 q10 -2 14 -12z" fill="#EFC75E"/><path d="M-8 30 v10 M8 30 v10" stroke="#E9A14B" stroke-width="5"/></g></g>')
def nest(x, y, s=1.0):
    TOPS.append(y - 90 * s)
    birds = "".join(f'<g transform="translate({dx} -30)"><g class="fx-float"><circle cx="0" cy="0" r="24" fill="#FFE08A"/><path d="M-10 -14 L0 -50 L10 -14z" fill="#FF9F43"/><circle cx="-8" cy="-6" r="4" fill="#2B2230"/></g></g>' for dx in (-44, 0, 44))
    return f'<g transform="translate({x} {y}) scale({s})">{birds}<ellipse cx="0" cy="0" rx="90" ry="34" fill="#8E603C"/><path d="M-80 -6 q80 30 160 0" stroke="#B07A50" stroke-width="8" fill="none"/></g>'
def chirps(x, y): return f'<g class="fx-pulse" fill="#FFFFFF" stroke="#4A6A8A" stroke-width="3"><path d="M{x} {y} q14 -24 28 0 q-14 10 -28 0z"/><path d="M{x+50} {y-40} q14 -24 28 0 q-14 10 -28 0z"/></g>'
def mango(x, y, ripe=False, falling=False):
    fl = f'<path d="M{x-14} {y-70} v-40 M{x+14} {y-60} v-36" stroke="#FFFFFF" stroke-width="6" stroke-linecap="round" opacity=".85"/>' if falling else ""
    return (fl + f'<ellipse cx="{x}" cy="{y}" rx="26" ry="36" fill="{"#FFC233" if ripe else "#7CC24A"}" stroke="{"#E89A1A" if ripe else "#4E9A2E"}" stroke-width="4"/>'
            + (f'<ellipse cx="{x+8}" cy="{y+12}" rx="12" ry="16" fill="#FF8A3D" opacity=".6"/>' if ripe else "")
            + f'<path d="M{x} {y-36} v-12" stroke="#6B4A2A" stroke-width="5"/><path d="M{x} {y-46} q22 -16 34 4 q-20 8 -34 -4z" fill="#3E9F5A"/>')
def ladder(): return '<g stroke="#B07A50" stroke-width="16" stroke-linecap="round"><path d="M600 1180 L660 560 M700 1180 L760 560"/>' + "".join(f'<path d="M{604+i*0.1*60:.0f} {1120-i*60} h100"/>' for i in range(10)) + '</g>'
def cloth(): return ('<g transform="translate(275 1050) scale(1.35) translate(-275 -1050)">' + '<path d="M206 990 Q275 1010 344 990 V1030 Q275 1050 206 1030z" fill="#FF6F91"/><path d="M204 1030 Q275 1050 346 1030 V1070 Q275 1090 204 1070z" fill="#FFD23F"/>'
                     '<path d="M202 1070 Q275 1090 348 1070 V1110 Q275 1130 202 1110z" fill="#3FA7FF"/><circle cx="345" cy="1050" r="22" fill="#FF6F91"/>'
                     '<g class="fx-sway"><path d="M350 1050 l70 110 l-36 14z" fill="#FF6F91"/><path d="M352 1056 l30 130 l-34 4z" fill="#3FA7FF"/></g></g>')
def world(extra="", sag=False, pole=False, cl=False, lad=False, nest_on=False):
    roof = '<path d="M560 560 L820 380 L1180 560z" fill="#D65A4A"/>' if not sag else '<path d="M560 560 L820 430 L1180 560z" fill="#D65A4A"/><path d="M760 470 l20 30 l-14 10 l16 24" stroke="#5A2A22" stroke-width="6" fill="none"/>'
    return ('<rect x="-900" y="-400" width="2900" height="1600" fill="url(#day)"/><g class="fx-drift" fill="#FFFFFF"><ellipse cx="760" cy="300" rx="120" ry="30"/></g>'
            + roof + '<rect x="600" y="560" width="560" height="620" fill="#F5D7A8"/><rect x="760" y="720" width="150" height="170" fill="#7CC6F2" stroke="#FFFFFF" stroke-width="12"/>'
            '<path d="M-900 1180 H2000 V2600 H-900z" fill="#F0D3A0"/><path d="M-900 1180 H2000 V1230 H-900z" fill="#DDB57E"/>'
            '<path d="M200 1180 L230 640 L320 640 L350 1180z" fill="#7A5236"/><ellipse cx="275" cy="950" rx="34" ry="50" fill="#3A2418"/>'
            + (cloth() if cl else "")
            + '<path d="M300 660 Q560 520 960 500" stroke="#7A5236" stroke-width="40" fill="none" stroke-linecap="round"/>'
            '<g class="fx-sway"><g fill="#3E9FA6"><circle cx="270" cy="460" r="250"/><circle cx="560" cy="470" r="130"/><circle cx="820" cy="450" r="120"/></g>'
            '<g fill="#7FCFC4"><circle cx="200" cy="380" r="120"/><circle cx="700" cy="440" r="80"/></g></g>'
            + (nest(780, 525, nest_on if nest_on is not True else 1.1) if nest_on else "")
            + (ladder() if lad else "") + ('<path d="M820 1180 L820 530" stroke="#B07A50" stroke-width="50"/><path d="M770 530 h100" stroke="#8E603C" stroke-width="24" stroke-linecap="round"/>' if pole else "") + extra)

S = {}
falling = '<g class="fx-shake">' + "".join(f'<g transform="translate({x} {y}) scale(2.0) translate({-x} {-y})">' + mango(x, y, ripe=True, falling=True) + '</g>' for x, y in ((560, 1050), (760, 1000), (640, 900))) + "</g>" + "".join(mango(x, 1180) for x in (540, 610, 800))
S[1] = view(world(falling + dad(860, 1260, 0.8, "shrug", "o") + KA(300, 1460, 1.0, "surprised", "down", "cheer"), lad=True), 540, 1000, 1.0)
S[2] = view(world(hollow(275, 1000, 1.3) + NA(275, 880, 1.4, "pout", "cross", "wag") + K(600, 1450, 1.05, "default", "wai") + garland(600, 1450-330*1.05)), 440, 800, 1.15, fit=False)
S[3] = view(world(hollow(275, 1000, 1.3) + NA(275, 880, 1.15, "pout", "wag", "cross")), 300, 900, 1.5, fit=False)
S[4] = view(world('<g transform="translate(760 600) scale(2.2) translate(-760 -600)">' + chirps(760, 600) + "</g>" + KA(460, 1450, 1.05, "surprised", "think", "point")), 600, 900, 1.0)
S[5] = view(world(dad(330, 1400, 0.75, "point", "o", saw=False) + KA(780, 1450, 1.05, "worried", "down", "think"), sag=True), 650, 806, 1.3, fit=False)
S[6] = view(world(nangmai(250, 760, 0.9, "smile", "wave") + dad(500, 1320, 0.8, "shrug", "laugh", saw=False) + KA(900, 1440, 0.95, "surprised", "point", "down")), 560, 1000, 1.0)
S[7] = view(world(dad(760, 1350, 0.72, "point", "o", saw=False) + KA(110, 1450, 1.0, "happy", "point", "cheer"), sag=True, cl=True), 420, 1000, 1.0)
S[8] = view(world('<path d="M430 580 Q560 520 660 840" stroke="#FFFFFF" stroke-width="8" stroke-dasharray="4 20" stroke-linecap="round" fill="none"/>' + puifai(670, 850, 1.8) + chirps(720, 760) + KA(420, 1460, 1.0, "surprised", "point", "cheer", chick=False), cl=True, lad=True), 560, 1000, 1.0)
S[9] = view(world(dad(620, 920, 0.55, "reach", "o", saw=False, ground=False) , cl=True, lad=True, nest_on=2.0), 760, 600, 1.5, fit=False)
S[10] = view(world(nangmai(580, 420, 1.2, "smile", "guard", float_=False) + chirps(950, 380), cl=True, nest_on=1.8), 720, 620, 1.25, fit=False)
w = world(dad(600, 1320, 0.78, "point", "smile", saw=False) + nangmai(560, 380, 0.7, "wink", "wave") + K(300, 1460, 1.0, "happy", "wai") + '<g transform="translate(300 1190) scale(1.9) translate(-300 -1190)">' + mango(300, 1190, ripe=True) + '</g>', cl=True, pole=True, nest_on=True); S[11] = view(w, 560, 960, 1.1, fit=False)
w = world(nangmai(760, 330, 0.7, "smile", "wave") + KA(520, 1450, 1.1, "happy", "point", "wave") + '<g transform="translate(755 1008) scale(1.8) translate(-755 -1008)">' + mango(755, 1008, ripe=True) + '</g>', cl=True, pole=True, nest_on=True); S[12] = view(w, 560, 1000, 1.1)
for n, b in S.items():
    open(f"{OUT}/scene{n}.svg", "w").write(svg(b))
print(len(S), "scenes")
