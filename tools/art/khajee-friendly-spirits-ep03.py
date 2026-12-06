"""khajee-friendly-spirits ep03: sunny morning yard, big mango tree with a nest; Nang Mai and Dad."""
import sys, os, importlib.util
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
_spec = importlib.util.spec_from_file_location("sw", os.path.join(os.path.dirname(__file__), "khajee-strange-worlds-ep01.py"))
DEFS = '''<defs><linearGradient id="day" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#6FBDF0"/><stop offset="1" stop-color="#D6F0FB"/></linearGradient>
<radialGradient id="glow"><stop offset="0" stop-color="#FFE0EC" stop-opacity=".95"/><stop offset="1" stop-color="#FFE0EC" stop-opacity="0"/></radialGradient></defs>'''
def svg(*p): return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 1920">{DEFS}{"".join(p)}</svg>'
TOPS = []
def view(w, cx=540, cy=1000, z=1.0):
    for t in TOPS:
        cy = min(cy, t + 600 / z)
    TOPS.clear()
    return f'<g transform="translate({540-cx*z:.0f} {900-cy*z:.0f}) scale({z})">{w}</g>'
def K(x, y, s=1.0, face="default", pose="down", chick=True):
    TOPS.append(y - (880 if chick else 800) * s)
    c = "" if chick else ' data-chick="0"'
    return f'<use data-char="khajee" data-face="{face}" data-pose="{pose}"{c} transform="translate({x} {y}) scale({s})"/>'
def dad(x, y, s=0.9, arms="down", face="smile", saw=True):
    skin = "#E8B98E"
    a = {"down": "M-118 -620 L-150 -420 M118 -620 L150 -420", "point": "M-118 -620 L-150 -420 M118 -620 L260 -760",
         "shrug": "M-118 -620 L-230 -560 M118 -620 L230 -560"}[arms]
    mouth = {"smile": '<path d="M-26 -778 q26 22 52 0" stroke="#7A3A2A" stroke-width="7" fill="none" stroke-linecap="round"/>',
             "laugh": '<path d="M-30 -790 Q0 -736 30 -790z" fill="#7A3A2A"/>', "o": '<ellipse cx="0" cy="-775" rx="14" ry="18" fill="#7A3A2A"/>'}[face]
    sw = '<g transform="translate(150 -640) rotate(-30)"><rect x="0" y="-18" width="200" height="36" rx="4" fill="#C9D3DC"/><rect x="-60" y="-24" width="70" height="48" rx="14" fill="#C0503F"/></g>' if saw else ""
    return (f'<g transform="translate({x} {y}) scale({s})"><ellipse cx="0" cy="6" rx="150" ry="22" fill="#000" opacity=".13"/><g class="fx-breathe">'
            f'<rect x="-70" y="-300" width="54" height="290" rx="22" fill="{skin}"/><rect x="16" y="-300" width="54" height="290" rx="22" fill="{skin}"/>'
            '<ellipse cx="-46" cy="-8" rx="48" ry="20" fill="#3A3A48"/><ellipse cx="46" cy="-8" rx="48" ry="20" fill="#3A3A48"/>'
            '<path d="M-110 -470 L-120 -290 H120 L110 -470z" fill="#2B3A67"/><path d="M-120 -700 Q0 -740 120 -700 L120 -460 H-120z" fill="#F28C6B"/>'
            f'<path d="{a}" stroke="#F28C6B" stroke-width="56" stroke-linecap="round" fill="none"/><path d="{a}" stroke="{skin}" stroke-width="40" stroke-linecap="round" fill="none" stroke-dasharray="0 140 400"/>{sw}'
            f'</g><rect x="-34" y="-760" width="68" height="70" fill="{skin}"/><path d="M-118 -850 Q-110 -990 0 -985 Q110 -990 118 -850 Q60 -900 0 -892 Q-60 -900 -118 -850z" fill="#1F1A22"/>'
            f'<circle cx="0" cy="-830" r="112" fill="{skin}"/><path d="M-112 -850 Q-100 -960 0 -955 Q100 -960 112 -850 Q50 -905 0 -900 Q-50 -905 -112 -850z" fill="#1F1A22"/>'
            '<g class="fx-blink"><circle cx="-40" cy="-830" r="11" fill="#1F1A22"/><circle cx="40" cy="-830" r="11" fill="#1F1A22"/></g>'
            f'{mouth}</g>')
def dadhead(x, y, s=1.0, face="o"):
    mouth = {"o": '<ellipse cx="0" cy="40" rx="14" ry="18" fill="#7A3A2A"/>', "smile": '<path d="M-26 34 q26 22 52 0" stroke="#7A3A2A" stroke-width="7" fill="none"/>'}[face]
    return (f'<g transform="translate({x} {y}) scale({s})"><circle cx="0" cy="0" r="112" fill="#E8B98E"/><path d="M-112 -20 Q-100 -130 0 -125 Q100 -130 112 -20 Q50 -75 0 -70 Q-50 -75 -112 -20z" fill="#1F1A22"/>'
            f'<circle cx="-40" cy="0" r="14" fill="#fff"/><circle cx="40" cy="0" r="14" fill="#fff"/><circle cx="-40" cy="2" r="8" fill="#1F1A22"/><circle cx="40" cy="2" r="8" fill="#1F1A22"/>{mouth}</g>')
def nangmai(x, y, s=1.0, mood="pout", arms="cross"):
    mouth = {"pout": '<path d="M-10 26 q10 -8 20 0" stroke="#A04A5A" stroke-width="5" fill="none"/>', "smile": '<path d="M-14 20 q14 14 28 0" stroke="#A04A5A" stroke-width="5" fill="none"/>',
             "wink": '<path d="M-14 20 q14 14 28 0" stroke="#A04A5A" stroke-width="5" fill="none"/>'}[mood]
    eyes = ('<circle cx="-20" cy="0" r="7" fill="#2B2230"/><path d="M12 0 q8 -8 16 0" stroke="#2B2230" stroke-width="5" fill="none"/>' if mood == "wink"
            else '<g class="fx-blink"><circle cx="-20" cy="0" r="7" fill="#2B2230"/><circle cx="20" cy="0" r="7" fill="#2B2230"/></g>')
    a = {"cross": "M-46 70 L30 90 M46 70 L-30 96", "wave": "M-46 70 L-70 130 M46 70 L90 -10", "plead": "M-46 70 L-6 40 M46 70 L6 40"}[arms]
    return (f'<g transform="translate({x} {y}) scale({s})"><circle cx="0" cy="40" r="170" fill="url(#glow)" class="fx-pulse"/><g class="fx-float">'
            '<path d="M-60 60 Q0 40 60 60 L90 220 Q0 250 -90 220z" fill="#B7A6E8" opacity=".95"/><path d="M-50 70 L50 110" stroke="#F4CF73" stroke-width="12"/>'
            '<path d="M-54 -10 Q-60 -80 0 -80 Q60 -80 54 -10 L60 90 L-60 90z" fill="#2B2230"/><circle cx="0" cy="0" r="52" fill="#FFD9C7"/>'
            f'<circle cx="40" cy="-52" r="16" fill="#FFFFFF"/><circle cx="40" cy="-52" r="6" fill="#FFE07A"/>{eyes}'
            '<ellipse cx="-30" cy="16" rx="10" ry="6" fill="#F7A9B8"/><ellipse cx="30" cy="16" rx="10" ry="6" fill="#F7A9B8"/>'
            f'{mouth}<path d="{a}" stroke="#FFD9C7" stroke-width="18" stroke-linecap="round" fill="none"/></g></g>')
def puifai(x, y, s=1.0, rot=0):
    return (f'<g transform="translate({x} {y}) rotate({rot}) scale({s})"><g class="fx-shake">'
            '<ellipse cx="0" cy="0" rx="38" ry="32" fill="#F9D978"/><circle cx="10" cy="-26" r="24" fill="#F9D978"/><circle cx="18" cy="-30" r="5" fill="#3A2A1A"/>'
            '<path d="M30 -24 l16 5 l-16 6z" fill="#E9A14B"/><path d="M-20 -4 q-14 4 -8 16 q10 -2 14 -12z" fill="#EFC75E"/><path d="M-8 30 v10 M8 30 v10" stroke="#E9A14B" stroke-width="5"/></g></g>')
def nest(x, y, s=1.0):
    birds = "".join(f'<g transform="translate({dx} -30)"><circle cx="0" cy="0" r="24" fill="#9C8F86"/><path d="M-10 -14 L0 -50 L10 -14z" fill="#FF9F43"/><circle cx="-8" cy="-6" r="4" fill="#2B2230"/></g>' for dx in (-44, 0, 44))
    return f'<g transform="translate({x} {y}) scale({s})">{birds}<ellipse cx="0" cy="0" rx="90" ry="34" fill="#8E603C"/><path d="M-80 -6 q80 30 160 0" stroke="#B07A50" stroke-width="8" fill="none"/></g>'
def chirps(x, y): return f'<g class="fx-pulse" fill="#FFFFFF" stroke="#4A6A8A" stroke-width="3"><path d="M{x} {y} q14 -24 28 0 q-14 10 -28 0z"/><path d="M{x+50} {y-40} q14 -24 28 0 q-14 10 -28 0z"/></g>'
def mango(x, y, ripe=False, falling=False):
    fl = f'<path d="M{x-14} {y-70} v-40 M{x+14} {y-60} v-36" stroke="#FFFFFF" stroke-width="6" stroke-linecap="round" opacity=".85"/>' if falling else ""
    return fl + f'<ellipse cx="{x}" cy="{y}" rx="26" ry="36" fill="{"#FFC233" if ripe else "#7CC24A"}" stroke="{"#E89A1A" if ripe else "#4E9A2E"}" stroke-width="4"/>'
def ladder(): return '<g stroke="#B07A50" stroke-width="16" stroke-linecap="round"><path d="M600 1180 L660 560 M700 1180 L760 560"/>' + "".join(f'<path d="M{604+i*0.1*60:.0f} {1120-i*60} h100"/>' for i in range(10)) + '</g>'
def cloth(): return '<g><rect x="190" y="900" width="140" height="22" fill="#FF6F91"/><rect x="190" y="922" width="140" height="22" fill="#FFD23F"/><rect x="190" y="944" width="140" height="22" fill="#3FA7FF"/><path d="M330 912 l40 50 l-20 6z" fill="#FF6F91" class="fx-sway"/></g>'
def world(extra="", sag=False, pole=False, cl=False, lad=False, nest_on=False):
    roof = '<path d="M560 560 L820 380 L1180 560z" fill="#D65A4A"/>' if not sag else '<path d="M560 560 L820 430 L1180 560z" fill="#D65A4A"/><path d="M760 470 l20 30 l-14 10 l16 24" stroke="#5A2A22" stroke-width="6" fill="none"/>'
    return ('<rect x="-900" y="-400" width="2900" height="1600" fill="url(#day)"/><g class="fx-drift" fill="#FFFFFF"><ellipse cx="760" cy="300" rx="120" ry="30"/></g>'
            + roof + '<rect x="600" y="560" width="560" height="620" fill="#F5D7A8"/><rect x="760" y="720" width="150" height="170" fill="#7CC6F2" stroke="#FFFFFF" stroke-width="12"/>'
            '<path d="M-900 1180 H2000 V2600 H-900z" fill="#8FCB7E"/><path d="M-900 1180 H2000 V1230 H-900z" fill="#7AB86A"/>'
            '<path d="M200 1180 L230 640 L320 640 L350 1180z" fill="#7A5236"/><ellipse cx="275" cy="950" rx="34" ry="50" fill="#3A2418"/>'
            + (cloth() if cl else "")
            + '<path d="M300 660 Q560 520 960 500" stroke="#7A5236" stroke-width="40" fill="none" stroke-linecap="round"/>'
            '<g class="fx-sway"><g fill="#2E8A6E"><circle cx="270" cy="460" r="250"/><circle cx="560" cy="470" r="130"/><circle cx="820" cy="450" r="120"/></g>'
            '<g fill="#3FA586"><circle cx="200" cy="380" r="120"/><circle cx="700" cy="440" r="80"/></g></g>'
            + (nest(760, 500, 0.9) if nest_on else "")
            + (ladder() if lad else "") + ('<path d="M900 1180 L900 505" stroke="#B07A50" stroke-width="26"/>' if pole else "") + extra)

S = {}
falling = "".join(mango(x, y, falling=True) for x, y in ((560, 1050), (760, 1000), (640, 900))) + "".join(mango(x, 1180) for x in (540, 610, 800))
S[1] = view(world(falling + dad(860, 1260, 0.8, "shrug", "o") + K(300, 1460, 1.0, "surprised", "down"), lad=True), 540, 1000, 1.0)
S[2] = view(world(nangmai(275, 900, 0.9, "pout") + K(560, 1450, 1.05, "default", "wai")), 460, 1000, 1.05)
S[3] = view(world(nangmai(275, 900, 1.0, "pout")), 300, 820, 1.9)
S[4] = view(world(chirps(820, 420) + K(560, 1450, 1.05, "surprised", "think")), 600, 900, 1.0)
S[5] = view(world(dad(380, 1400, 0.75, "down", "smile") + K(720, 1450, 1.05, "determined", "down")), 560, 1050, 1.0)
S[6] = view(world(dad(480, 1300, 0.8, "shrug", "laugh", saw=False) + nangmai(640, 560, 0.75, "smile", "wave") + K(820, 1460, 0.95, "determined", "point")), 560, 1000, 1.0)
S[7] = view(world(dad(820, 1350, 0.78, "point", "o", saw=False) + K(420, 1450, 1.0, "happy", "down"), sag=True, cl=True), 560, 1020, 1.0)
S[8] = view(world('<path d="M500 760 Q600 640 700 760" stroke="#FFFFFF" stroke-width="8" stroke-dasharray="4 20" stroke-linecap="round" fill="none"/>' + puifai(705, 760, 1.5) + K(420, 1460, 1.0, "surprised", "point", chick=False), cl=True, lad=True), 560, 1000, 1.0)
S[9] = view(world(puifai(870, 470, 1.0) + dadhead(640, 560, 0.9, "o"), cl=True, lad=True, nest_on=True), 760, 500, 2.0)
S[10] = view(world(nangmai(620, 400, 0.9, "smile", "plead") + chirps(760, 420), cl=True, nest_on=True), 700, 520, 1.6)
S[11] = view(world(dad(560, 1300, 0.78, "down", "smile", saw=False) + nangmai(880, 330, 0.7, "wink", "wave") + mango(330+0, 900, ripe=True, falling=True)
               + '<path d="M260 980 Q200 900 250 860" stroke="#FFFFFF" stroke-width="6" stroke-dasharray="4 16" fill="none"/>' + K(300, 1460, 1.0, "happy", "cheer"), cl=True, pole=True, nest_on=True), 540, 1000, 1.0)
S[12] = view(world(nangmai(760, 330, 0.7, "smile", "wave") + K(520, 1450, 1.1, "happy", "point") + mango(520+214*1.1, 1450-402*1.1, ripe=True), cl=True, pole=True, nest_on=True), 540, 1030, 1.0)
for n, b in S.items():
    open(f"{OUT}/scene{n}.svg", "w").write(svg(b))
print(len(S), "scenes")
