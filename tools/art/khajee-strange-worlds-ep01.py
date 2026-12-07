"""khajee-strange-worlds ep01: bright daytime storybook; word beads float above the speakers."""
import sys, os
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
DEFS = '''<defs><linearGradient id="day" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7CC6F2"/><stop offset="1" stop-color="#CDEBFA"/></linearGradient>
<radialGradient id="bead"><stop offset="0" stop-color="#FFFFFF"/><stop offset=".5" stop-color="#9EDBFF"/><stop offset="1" stop-color="#4FA8E8"/></radialGradient>
<radialGradient id="glow"><stop offset="0" stop-color="#FFF4C2" stop-opacity=".9"/><stop offset="1" stop-color="#FFF4C2" stop-opacity="0"/></radialGradient></defs>'''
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
def KA(x, y, s, face, pa, pb, chick=True, f2=None):
    """Khajee gesturing: two poses (and optionally two faces) swapped every 0.7 s."""
    return f'<g class="alta">{K(x, y, s, face, pa, chick)}</g><g class="altb">{K(x, y, s, f2 or face, pb, chick)}</g>'
def GA(x, y, s, arms, fa, fb, armsb=None):
    """Grandma alternating faces / arms."""
    return f'<g class="alta">{grandma(x, y, s, arms, fa)}</g><g class="altb">{grandma(x, y, s, armsb or arms, fb)}</g>'
def K(x, y, s=1.0, face="default", pose="down", chick=True):
    TOPS.append(y - (130 if pose == "sit" else 0) - (880 if chick else 800) * s - 120); FEET.append(y + 20)
    c = "" if chick else ' data-chick="0"'
    return f'<use data-char="khajee" data-face="{face}" data-pose="{pose}"{c} transform="translate({x} {y}) scale({s})"/>'
def beads(cx, y, n, popping=0, s=1.0):
    out = ""
    total = n + popping
    for i in range(total):
        x = cx + (i - (total - 1) / 2) * 66 * s
        if i < n:
            out += f'<circle cx="{x:.0f}" cy="{y}" r="{28*s:.0f}" fill="url(#bead)" stroke="#2F7FC0" stroke-width="3"/>'
        else:  # a bead bursting
            out += (f'<g class="fx-pulse"><circle cx="{x:.0f}" cy="{y}" r="{28*s:.0f}" fill="none" stroke="#9EDBFF" stroke-width="4" stroke-dasharray="6 8"/>'
                    f'<path d="M{x-30:.0f} {y-30} l12 12 M{x+30:.0f} {y-30} l-12 12 M{x:.0f} {y-40} v14" stroke="#FFFFFF" stroke-width="5" stroke-linecap="round"/></g>')
    return f'<g class="fx-float">{out}</g>'
def kbeads(x, y, s, n, popping=0, bs=1.0): return beads(x, int(y - 880 * s - 40), n, popping, bs)
def gbeads(x, y, s, n, bs=0.8, popping=0):
    TOPS.append(y - 1010 * s - 110)
    return beads(x, int(y - 1010 * s - 60), n, popping, bs)
# ---- people (rounded storybook figures, feet at x,y)
def person(x, y, s, hair, top, bottom, kind="mom", arms="down", face="smile"):
    skin = "#F2C9A0"; TOPS.append(y - 1010 * s - 40); FEET.append(y + 20)
    hairs = {"mom": f'<circle cx="0" cy="-860" r="128" fill="{hair}"/><circle cx="0" cy="-1000" r="52" fill="{hair}"/>',
             "grandma": f'<path d="M-140 -860 Q-150 -1010 0 -1010 Q150 -1010 140 -860 L120 -800 L-120 -800z" fill="{hair}"/>',
             "kid": f'<path d="M-120 -830 Q-125 -965 0 -965 Q125 -965 120 -830 Q60 -880 0 -870 Q-60 -880 -120 -830z" fill="{hair}"/>',
             "uncle": f'<path d="M-125 -880 Q0 -1000 125 -880 L130 -860 H-130z" fill="#FFFFFF"/><rect x="0" y="-890" width="140" height="22" rx="10" fill="#FFFFFF"/>'}[kind]
    glasses = '<g fill="none" stroke="#6B5A7A" stroke-width="6"><circle cx="-44" cy="-830" r="28"/><circle cx="44" cy="-830" r="28"/><path d="M-16 -832 h32"/></g>' if kind == "grandma" else ""
    mouth = {"smile": '<path d="M-24 -778 q24 22 48 0" stroke="#9A4A3A" stroke-width="7" fill="none" stroke-linecap="round"/>',
             "closed": '<path d="M-22 -780 q22 14 44 0" stroke="#9A4A3A" stroke-width="7" fill="none" stroke-linecap="round"/>',
             "open": '<path d="M-26 -786 Q0 -744 26 -786z" fill="#9A4A3A"/>', "grin": '<path d="M-44 -790 Q0 -735 44 -790z" fill="#9A4A3A"/><path d="M-30 -786 h60" stroke="#FFFFFF" stroke-width="8"/>'}[face]
    a = {"down": "M-118 -620 L-150 -420 M118 -620 L150 -420",
         "serve": "M-118 -620 L-150 -420 M118 -620 L200 -500 L270 -580",
         "hug": "M-118 -620 L60 -560 M118 -620 L220 -540",
         "wave": "M-118 -620 L-150 -420 M118 -620 L200 -800",
         "open": "M-118 -620 L-220 -520 L-290 -610 M118 -620 L220 -520 L290 -610", "heart": "M-118 -620 L-150 -420 M118 -620 L120 -480 L20 -560", "lap": "M-118 -620 L-150 -480 L-60 -430 M118 -620 L150 -480 L60 -430", "give": "M-118 -620 L-150 -420 M118 -620 L190 -560 L250 -700", "hug2": "M-118 -620 L-150 -420 M118 -620 L220 -560 L300 -640"}[arms]
    legs = "" if kind == "sit" else ""
    return (f'<g transform="translate({x} {y}) scale({s})"><ellipse cx="0" cy="6" rx="150" ry="22" fill="#000" opacity=".13"/><g class="fx-breathe">'
            f'<rect x="-70" y="-260" width="50" height="250" rx="22" fill="{skin}"/><rect x="20" y="-260" width="50" height="250" rx="22" fill="{skin}"/>'
            f'<ellipse cx="-50" cy="-8" rx="46" ry="20" fill="#5A4636"/><ellipse cx="50" cy="-8" rx="46" ry="20" fill="#5A4636"/>'
            f'<path d="M-120 -420 L-150 -200 H150 L120 -420z" fill="{bottom}"/>'
            f'<path d="M-120 -660 Q0 -700 120 -660 L130 -400 H-130z" fill="{top}"/>'
            + arms_svg(a, top, skin) +
            f'</g><rect x="-34" y="-720" width="68" height="70" fill="{skin}"/>{hairs if kind != "uncle" else ""}'
            f'<circle cx="0" cy="-820" r="120" fill="{skin}"/>{hairs if kind == "uncle" else ""}'
            f'<g class="fx-blink"><circle cx="-44" cy="-830" r="20" fill="#2B2230"/><circle cx="44" cy="-830" r="20" fill="#2B2230"/><circle cx="-38" cy="-837" r="6" fill="#FFFFFF"/><circle cx="50" cy="-837" r="6" fill="#FFFFFF"/></g>{glasses}'
            f'<ellipse cx="-72" cy="-790" rx="20" ry="12" fill="#F3A39A" opacity=".8"/><ellipse cx="72" cy="-790" rx="20" ry="12" fill="#F3A39A" opacity=".8"/>{mouth}</g>')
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
def puifai(x, y, s=1.0, rot=0):
    return (f'<g transform="translate({x} {y}) rotate({rot}) scale({s})"><ellipse cx="0" cy="34" rx="40" ry="8" fill="#000" opacity=".15"/><g class="fx-shake">'
            '<ellipse cx="0" cy="0" rx="38" ry="32" fill="#F9D978"/><circle cx="10" cy="-26" r="24" fill="#F9D978"/><circle cx="18" cy="-30" r="5" fill="#3A2A1A"/>'
            '<path d="M30 -24 l16 5 l-16 6z" fill="#E9A14B"/><path d="M-20 -4 q-14 4 -8 16 q10 -2 14 -12z" fill="#EFC75E"/><path d="M-8 30 v10 M8 30 v10" stroke="#E9A14B" stroke-width="5"/></g></g>')
def flowers(x, y, s=1.0):
    return (f'<g transform="translate({x} {y}) scale({s})"><path d="M0 0 L-20 -90 M0 0 L0 -100 M0 0 L22 -88" stroke="#3E8F6E" stroke-width="7"/>'
            '<g fill="#FF8FB8"><circle cx="-22" cy="-100" r="22"/><circle cx="0" cy="-114" r="24"/><circle cx="24" cy="-98" r="22"/></g>'
            '<g fill="#FFE07A"><circle cx="-22" cy="-100" r="8"/><circle cx="0" cy="-114" r="9"/><circle cx="24" cy="-98" r="8"/></g>'
            '<path d="M-24 -10 L0 20 L24 -10z" fill="#FFFFFF"/></g>')
# ---- sets (horizon y 1180)
def room():
    return ('<rect x="-900" y="-400" width="2900" height="1600" fill="#C8B8EE"/>'
            '<rect x="620" y="420" width="320" height="380" rx="16" fill="url(#day)" stroke="#FFFFFF" stroke-width="18"/><path d="M780 420 V800 M620 610 H940" stroke="#FFFFFF" stroke-width="12"/>'
            '<g class="fx-drift" fill="#FFFFFF" opacity=".9"><ellipse cx="720" cy="520" rx="60" ry="18"/></g>'
            '<path d="M-900 1180 H2000 V2600 H-900z" fill="#D9A06E"/>' + "".join(f'<path d="M{-400+i*160} 2600 L{200+i*60} 1180" stroke="#C08A5C" stroke-width="5"/>' for i in range(12))
            + '<rect x="40" y="980" width="440" height="200" rx="30" fill="#FFFFFF"/><rect x="40" y="1040" width="440" height="140" rx="20" fill="#FF8C7A"/><rect x="40" y="900" width="60" height="280" rx="16" fill="#B07A50"/>')
def kitchen():
    return ('<rect x="-900" y="-400" width="2900" height="1600" fill="#FFD3B5"/>'
            + "".join(f'<rect x="{-900+i*90}" y="900" width="86" height="86" fill="#FFFFFF" opacity=".55"/>' for i in range(32))
            + '<rect x="600" y="420" width="380" height="260" rx="14" fill="#7FD1C8"/><path d="M-900 1180 H2000 V2600 H-900z" fill="#9E7BB5"/>'
            '<rect x="300" y="1000" width="480" height="40" rx="12" fill="#B07A50"/><rect x="330" y="1040" width="30" height="140" fill="#8E603C"/><rect x="720" y="1040" width="30" height="140" fill="#8E603C"/>'
            '<g><path d="M380 1000 Q420 940 460 1000z" fill="#FFFFFF"/><path d="M600 1000 Q640 940 680 1000z" fill="#FFFFFF"/></g>')
def lane(h=1180):
    return (f'<rect x="-900" y="-400" width="2900" height="{h+400}" fill="url(#day)"/><g class="fx-drift" fill="#FFFFFF"><ellipse cx="240" cy="420" rx="120" ry="32"/><ellipse cx="840" cy="360" rx="90" ry="26"/></g>'
            f'<g><path d="M-60 {h-420} L120 {h-560} L300 {h-420}z" fill="#E86A5A"/><rect x="-40" y="{h-420}" width="320" height="420" fill="#F6C28B"/><rect x="40" y="{h-330}" width="90" height="100" fill="#7CC6F2" stroke="#FFFFFF" stroke-width="10"/></g>'
            f'<g><path d="M780 {h-460} L960 {h-600} L1140 {h-460}z" fill="#5A7FC8"/><rect x="800" y="{h-460}" width="320" height="460" fill="#F7E3B5"/></g>'
            f'<g fill="#3FA7A0"><circle cx="560" cy="{h-80}" r="90"/><circle cx="660" cy="{h-60}" r="70"/></g>'
            f'<path d="M-900 {h} H2000 V2600 H-900z" fill="#F0D19A"/>')
def bridge():
    return ('<rect x="-900" y="-400" width="2900" height="1600" fill="url(#day)"/><g class="fx-drift" fill="#FFFFFF"><ellipse cx="300" cy="400" rx="130" ry="34"/></g>'
            '<g fill="#3FA7A0"><circle cx="80" cy="980" r="140"/><circle cx="1250" cy="960" r="150"/></g>'
            '<path d="M-900 1060 H2000 V2600 H-900z" fill="#6BBEF0"/><g class="fx-drift" stroke="#CDEBFA" stroke-width="8" stroke-linecap="round"><path d="M100 1500 h120 M600 1600 h160 M300 1750 h120"/></g>'
            '<path d="M-100 1180 H1180 V1260 H-100z" fill="#B07A50"/>' + "".join(f'<rect x="{-60+i*130}" y="1040" width="22" height="150" fill="#8E603C"/>' for i in range(10))
            + '<rect x="-100" y="1030" width="1300" height="22" rx="8" fill="#8E603C"/>')
def porch():
    return ('<rect x="-900" y="-400" width="2900" height="1600" fill="url(#day)"/>'
            '<path d="M-700 520 L540 200 L1780 520z" fill="#8FB3E8"/><rect x="-600" y="520" width="2280" height="660" fill="#F7CAD3"/>'
            + "".join(f'<rect x="-600" y="{540+i*60}" width="2280" height="4" fill="#EAA9B8"/>' for i in range(11))
            + '<rect x="680" y="640" width="200" height="220" rx="10" fill="#7CC6F2" stroke="#FFFFFF" stroke-width="12"/>'
            '<g class="fx-sway"><path d="M200 520 v80" stroke="#7A5A3A" stroke-width="4"/><circle cx="200" cy="630" r="30" fill="#FFD27A"/></g>'
            '<path d="M-900 1180 H2000 V2600 H-900z" fill="#E4BE92"/><rect x="60" y="1040" width="420" height="40" rx="10" fill="#8E603C"/><rect x="80" y="1080" width="24" height="100" fill="#6E4A2C"/><rect x="436" y="1080" width="24" height="100" fill="#6E4A2C"/>'
            '<rect x="960" y="760" width="190" height="420" rx="8" fill="#8E5A3C"/><circle cx="1120" cy="980" r="12" fill="#F4CF73"/>'
            '<path d="M560 1180 l-30 -110 h120 l-30 110z" fill="#E07A5F"/><g class="fx-sway"><g fill="#3E8F6E"><ellipse cx="560" cy="1040" rx="40" ry="70"/><ellipse cx="610" cy="1030" rx="36" ry="80"/></g></g>'
            '<path d="M250 1040 l-20 -60 h80 l-20 60z" fill="#7CC6F2"/><g fill="#FF8FB8"><circle cx="250" cy="960" r="18"/><circle cx="280" cy="950" r="18"/></g>')
def cart(x, y):
    return (f'<g transform="translate({x} {y})"><rect x="-150" y="-300" width="300" height="220" rx="20" fill="#7FD1C8"/><rect x="-150" y="-250" width="300" height="40" fill="#FFFFFF"/>'
            '<circle cx="-90" cy="-60" r="50" fill="#5A4636"/><circle cx="90" cy="-60" r="50" fill="#5A4636"/><path d="M0 -300 V-560" stroke="#8E603C" stroke-width="12"/>'
            '<g class="fx-sway"><path d="M-220 -540 Q0 -680 220 -540z" fill="#FF8C7A"/></g>'
            '<g transform="translate(-60 -330)"><path d="M-16 0 L0 50 L16 0z" fill="#E7B04B"/><circle cx="0" cy="-10" r="22" fill="#FF8FB8"/></g></g>')
def popsicle(x, y): return f'<g transform="translate({x} {y})"><rect x="-22" y="-80" width="44" height="70" rx="18" fill="#FF8FB8"/><rect x="-5" y="-12" width="10" height="34" fill="#E7C08A"/></g>'
def beadstream(x1, y1, x2, y2):
    pts = [(x1 + (x2 - x1) * t / 9, y1 + (y2 - y1) * t / 9 - 110 * (1 - (2 * t / 9 - 1) ** 2)) for t in range(10)]
    return '<g class="fx-float">' + "".join(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="70" fill="url(#glow)"/>' for x, y in pts) + "".join(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="50" fill="url(#bead)" stroke="#2F7FC0" stroke-width="3"/>' for x, y in pts) + '</g>'
def bowl(x, y): return f'<g transform="translate({x} {y})"><path d="M-60 0 Q0 70 60 0z" fill="#FFFFFF" stroke="#7FC6E8" stroke-width="6"/><path d="M-56 0 Q0 -40 56 0z" fill="#FFFDF5"/></g>'
def sparkles(x, y): return f'<g class="fx-pulse" fill="#FFE07A">' + "".join(f'<path d="M{x+dx} {y+dy-20} l6 14 l14 6 l-14 6 l-6 14 l-6 -14 l-14 -6 l14 -6z"/>' for dx, dy in ((-160,-40),(150,-80),(-90,-170),(110,40),(0,-220))) + '</g>'
def sandcake(x, y): return (f'<g fill="#FFB347"><circle cx="{x-40}" cy="{y-178}" r="10"/><circle cx="{x}" cy="{y-178}" r="10"/><circle cx="{x+40}" cy="{y-178}" r="10"/></g><g stroke="#C2185B" stroke-width="14" fill="#FFC2D4" stroke-linecap="round" stroke-linejoin="round"><path d="M{x-120} {y} h240 v-70 h-240z M{x-80} {y-70} v-60 h160 v60 M{x-40} {y-130} v-40 M{x} {y-130} v-40 M{x+40} {y-130} v-40"/></g>'
    f'<g fill="#FF9F43"><ellipse cx="{x-40}" cy="{y-182}" rx="9" ry="14"/><ellipse cx="{x}" cy="{y-182}" rx="9" ry="14"/><ellipse cx="{x+40}" cy="{y-182}" rx="9" ry="14"/></g>')

S = {}
S[1] = view(room() + KA(560, 1430, 1.05, "surprised", "cheer", "down", f2="worried") + kbeads(560, 1430, 1.05, 10, bs=1.0), 560, 900, 1.15)
S[2] = view(room() + '<g transform="translate(180 640)"><rect x="-90" y="-110" width="180" height="200" rx="10" fill="#FFFFFF"/><rect x="-90" y="-110" width="180" height="50" rx="10" fill="#E84A5F"/><circle cx="0" cy="20" r="44" fill="none" stroke="#E84A5F" stroke-width="10"/><path d="M-14 20 q14 -24 28 0 q-14 24 -28 0z" fill="#FF8FB8"/></g>' + K(520, 1440, 1.1, "happy", "point") + flowers(520+214*1.1, 1440-402*1.1+60, 1.9) + kbeads(520, 1440, 1.1, 10, bs=0.9), 470, 900, 1.25)
S[3] = view(kitchen() + '<rect x="420" y="1060" width="360" height="30" rx="10" fill="#C98B5A"/><rect x="450" y="1090" width="24" height="200" fill="#A86E44"/><rect x="726" y="1090" width="24" height="200" fill="#A86E44"/>' + mom(820, 1400, 0.85, "serve", "open") + K(420, 1440, 1.0, "surprised", "think") + '<g transform="translate(600 1060) scale(1.7) translate(-600 -1060)">' + bowl(600, 1060) + '</g>' + '<g class="fx-drift" stroke="#FFFFFF" stroke-width="6" fill="none" opacity=".8"><path d="M540 960 q-15 -25 0 -50 M580 960 q15 -25 0 -50"/></g>' + kbeads(440, 1440, 1.0, 5, 5, bs=1.35), 600, 1000, 1.3)
S[4] = view(bridge() + puifai(880, 990, 1.9, rot=70) + '<g stroke="#FFFFFF" stroke-width="7" stroke-linecap="round"><path d="M820 930 l-30 -30 M870 900 l-10 -40 M950 930 l30 -30"/><path d="M900 1060 v120" stroke-dasharray="6 18"/></g>' + KA(600, 1240, 1.05, "surprised", "point", "cheer", chick=False, f2="worried") + kbeads(600, 1240, 1.05, 4, 1, bs=1.1), 640, 1000, 0.85)
S[5] = view(lane(1000) + '<g transform="translate(580 1240) scale(2.0) translate(-580 -1240)">' + sandcake(580, 1240) + "</g>" + kid(880, 1240, 0.75) + beads(880, 1240 - 1010 * 0.75 + 0, 10, 0, 0.7) + '<g class="fx-sway"><path d="M455 905 L540 1130" stroke="#8E603C" stroke-width="10" stroke-linecap="round"/></g>' + KA(300, 1250, 0.95, "determined", "point", "down") + kbeads(300, 1250, 0.95, 4, bs=1.1), 560, 900, 1.0)
S[6] = view(lane() + cart(860, 1240) + uncle(660, 1250, 0.9) + '<g class="fx-float"><g transform="translate(900 720) scale(2) translate(-900 -720)">' + popsicle(900, 720) + "</g></g>" + KA(260, 1440, 1.05, "happy", "wai", "down") + kbeads(260, 1440, 1.05, 4, bs=1.1), 540, 1020, 1.0)
S[7] = view(porch() + grandma(280, 1380, 0.85, "lap", "smile") + gbeads(280, 1380, 0.85, 10, 0.6) + KA(700, 1420, 1.0, "happy", "down", "wave") + kbeads(700, 1420, 1.0, 4, bs=1.1), 540, 1000, 1.0)
S[8] = view(porch() + GA(320, 1380, 0.9, "heart", "grin", "smile") + gbeads(320, 1380, 0.9, 10, 0.75) + KA(720, 1420, 1.0, "surprised", "think", "down", f2="worried") + kbeads(720, 1420, 1.0, 4, bs=1.1), 520, 820, 1.3, fit=False)
S[9] = view(porch() + grandma(330, 1400, 0.85, "give", "open") + gbeads(330, 1400, 0.85, 10, 0.6) + KA(730, 1420, 1.05, "determined", "point", "point", f2="happy") + flowers(730+214*1.05-40, 1420-402*1.05+60, 1.6) + kbeads(730, 1420, 1.05, 1, 3, bs=1.1), 540, 1040, 1.0)
TOPS.append(240); S[10] = view(porch() + GA(330, 1430, 0.9, "heart", "open", "grin", "wave") + flowers(330-150*0.9, 1430-420*0.9+40, 1.8) + KA(720, 1440, 1.05, "surprised", "down", "cheer", f2="happy") + '<circle cx="525" cy="470" r="260" fill="url(#glow)" class="fx-pulse"/>' + beadstream(330, 470, 720, 450) + kbeads(720, 1440, 1.05, 1, bs=1.2) + sparkles(530, 440), 530, 1040, 1.0)
S[11] = view(porch() + grandma(300, 1420, 0.85, "down", "smile") + flowers(300-150*0.85, 1420-420*0.85+40, 1.3) + KA(740, 1440, 1.05, "happy", "think", "down") + f'<circle cx="740" cy="{1440-924-40}" r="80" fill="url(#glow)" class="fx-pulse"/>' + kbeads(740, 1440, 1.05, 1, bs=1.8), 530, 950, 1.0)
for n, b in S.items():
    open(f"{OUT}/scene{n}.svg", "w").write(svg(b))
print(len(S), "scenes")
