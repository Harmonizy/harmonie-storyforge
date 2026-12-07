"""khajee-mix standalone clips. Usage: python tools/art/khajee-mix.py EP OUTDIR (EP = 1 or 2)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cast import chibi

EP, OUT = int(sys.argv[1]), sys.argv[2]
os.makedirs(OUT, exist_ok=True)
STYLE = '<style>.alta{animation:altk 1.4s steps(1) infinite}.altb{animation:altk 1.4s steps(1) infinite;animation-delay:-.7s}@keyframes altk{0%{opacity:1}50%{opacity:0}}</style>'
DEFS = '''<defs><linearGradient id="night" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1B2456"/><stop offset="1" stop-color="#4B4F9E"/></linearGradient>
<radialGradient id="blue"><stop offset="0" stop-color="#FFFFFF"/><stop offset=".35" stop-color="#8FE3FF"/><stop offset="1" stop-color="#3FA9F5" stop-opacity="0"/></radialGradient>
<radialGradient id="warm"><stop offset="0" stop-color="#FFE9A8" stop-opacity=".95"/><stop offset="1" stop-color="#FFE9A8" stop-opacity="0"/></radialGradient></defs>'''
TOPS, FEET = [], []


def svg(*p): return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 1920">{DEFS}{STYLE}{"".join(p)}</svg>'


def view(w, cx=540, cy=1000, z=1.0, fit=True):
    """Fit everyone between the banner (screen y 340) and the caption (feet at screen y 1190)."""
    if FEET and fit:
        top, feet = min(TOPS), max(FEET)
        z = min(z, 800 / (feet - top))
        cy = feet - 290 / z
    TOPS.clear(); FEET.clear()
    return f'<g transform="translate({540-cx*z:.0f} {900-cy*z:.0f}) scale({z})">{w}</g>'


def K(x, y, s=1.0, face="default", pose="down", chick=True):
    TOPS.append(y - (880 if chick else 800) * s - 120); FEET.append(y + 20)
    c = "" if chick else ' data-chick="0"'
    return f'<use data-char="khajee" data-face="{face}" data-pose="{pose}"{c} transform="translate({x} {y}) scale({s})"/>'


def KA(x, y, s, face, pa, pb, f2=None):
    return f'<g class="alta">{K(x, y, s, face, pa)}</g><g class="altb">{K(x, y, s, f2 or face, pb)}</g>'


def P(*a, **k): return chibi(*a, tops=TOPS, feet=FEET, **k)


# ---------- episode 1: the blue UFO (night hill) ----------
def stars():
    pts = [(120, 300), (300, 180), (520, 260), (760, 150), (950, 320), (200, 520), (860, 560), (620, 430), (420, 600), (1000, 700)]
    return '<g class="fx-flicker" fill="#FFF6C9">' + "".join(f'<path d="M{x} {y-16} l5 11 l11 5 l-11 5 l-5 11 l-5 -11 l-11 -5 l11 -5z"/>' for x, y in pts) + '</g>'


def hill(extra=""):
    return ('<rect x="-900" y="-600" width="2900" height="1800" fill="url(#night)"/>' + stars()
            + '<circle cx="880" cy="420" r="70" fill="#FFF3C4"/><circle cx="905" cy="405" r="62" fill="#3A4386"/>'
            + '<g class="fx-drift" fill="#6A6FB8" opacity=".7"><ellipse cx="300" cy="700" rx="160" ry="30"/></g>'
            + '<path d="M-900 1190 Q100 1080 540 1150 Q1000 1220 2000 1120 V2600 H-900z" fill="#8E7CC3"/>'
            + '<path d="M-900 1300 Q300 1240 2000 1290 V2600 H-900z" fill="#7A68B4"/>' + extra)


def bush(x, y): return f'<g fill="#3C3F86"><circle cx="{x-70}" cy="{y-50}" r="70"/><circle cx="{x}" cy="{y-80}" r="90"/><circle cx="{x+80}" cy="{y-45}" r="70"/></g>'


def scope(x, y): return (f'<g stroke="#2B2230" stroke-width="10" stroke-linecap="round"><path d="M{x} {y} l-50 -230 M{x} {y} l50 -230 M{x} {y} v-230"/></g>'
                         f'<g transform="translate({x} {y-250}) rotate(-35)"><rect x="-110" y="-32" width="230" height="64" rx="22" fill="#FF8C5A" stroke="#C9653D" stroke-width="6"/><rect x="110" y="-42" width="40" height="84" rx="10" fill="#FFD27A"/></g>')


def orb(x, y, r=90): return f'<g class="fx-float"><circle cx="{x}" cy="{y}" r="{r*2.2:.0f}" fill="url(#blue)" class="fx-pulse"/><circle cx="{x}" cy="{y}" r="{r*0.45:.0f}" fill="#E8FAFF"/></g>'


def balloon(x, y, sx, sy):
    return (f'<path d="M{x} {y+95} Q{(x+sx)/2-40} {(y+sy)/2} {sx} {sy}" stroke="#FFFFFF" stroke-width="5" fill="none"/>'
            f'<g class="fx-float"><circle cx="{x}" cy="{y}" r="190" fill="url(#blue)" class="fx-pulse"/><ellipse cx="{x}" cy="{y}" rx="80" ry="95" fill="#5EC8FF" stroke="#2F8FD6" stroke-width="6"/>'
            f'<ellipse cx="{x-28}" cy="{y-36}" rx="18" ry="28" fill="#FFFFFF" opacity=".8"/><path d="M{x-12} {y+95} h24 l-12 16z" fill="#2F8FD6"/></g>')


def snack(x, y): return f'<g transform="translate({x} {y}) rotate(-10)"><path d="M-55 -70 H55 L45 70 H-45z" fill="#FF5E8A" stroke="#C93D66" stroke-width="6"/><circle cx="0" cy="0" r="26" fill="#FFE07A"/></g>'


# ---------- episode 2: nail clippers at night (bedroom) ----------
def room(extra="", dark=False):
    wall = "#3B3F7E" if not dark else "#262A5C"
    return (f'<rect x="-900" y="-600" width="2900" height="1800" fill="{wall}"/>'
            '<rect x="700" y="420" width="260" height="300" rx="16" fill="#1B2456" stroke="#F2E2C4" stroke-width="16"/><circle cx="860" cy="500" r="40" fill="#FFF3C4"/>'
            '<path d="M690 410 Q740 560 700 740 L660 740 Q690 560 650 410z" fill="#E98AA8"/>'
            '<circle cx="250" cy="520" r="70" fill="#FFF8EA" stroke="#C9A97A" stroke-width="10"/><path d="M250 520 V475 M250 520 L280 540" stroke="#2B2230" stroke-width="8" stroke-linecap="round"/>'
            '<rect x="-900" y="1180" width="2900" height="1400" fill="#B07A55"/><path d="M-900 1180 H2000" stroke="#8C5C3E" stroke-width="10"/>'
            + extra)


def lamp(x, y): return f'<circle cx="{x}" cy="{y-170}" r="230" fill="url(#warm)" class="fx-pulse"/><rect x="{x-12}" y="{y-150}" width="24" height="150" fill="#8C5C3E"/><path d="M{x-70} {y-150} L{x-45} {y-230} H{x+45} L{x+70} {y-150}z" fill="#FFC76B"/><rect x="{x-60}" y="{y}" width="120" height="20" rx="8" fill="#8C5C3E"/>'


def bed(x, y): return (f'<rect x="{x-330}" y="{y-200}" width="660" height="200" rx="30" fill="#F2A65A" stroke="#C97E3A" stroke-width="8"/>'
                       f'<rect x="{x-330}" y="{y-330}" width="60" height="330" rx="20" fill="#8C5C3E"/><ellipse cx="{x-200}" cy="{y-215}" rx="90" ry="45" fill="#FFFFFF"/>')


def clippers(x, y): return f'<g transform="translate({x} {y}) rotate(-20)"><rect x="-60" y="-16" width="120" height="32" rx="14" fill="#C9D3E8" stroke="#6E7A99" stroke-width="5"/><rect x="-60" y="-34" width="110" height="16" rx="8" fill="#AEB9D6"/></g>'


def beam(x, y, tx, ty): return f'<path d="M{x} {y} L{tx-160} {ty} L{tx+160} {ty}z" fill="#FFE9A8" opacity=".55" class="fx-flicker"/>'


def zz(x, y): return f'<g class="fx-float" fill="#FFFFFF" font-size="0"><path d="M{x} {y} h40 l-40 40 h40" stroke="#FFFFFF" stroke-width="7" fill="none"/><path d="M{x+50} {y-60} h28 l-28 28 h28" stroke="#FFFFFF" stroke-width="6" fill="none"/></g>'


def lampbubble(x, y): return (f'<g class="fx-float"><ellipse cx="{x}" cy="{y}" rx="190" ry="150" fill="#FFF8EA" stroke="#C9A97A" stroke-width="8"/><circle cx="{x-150}" cy="{y+170}" r="22" fill="#FFF8EA"/>'
                              f'<circle cx="{x}" cy="{y-10}" r="110" fill="url(#warm)"/><path d="M{x-40} {y+60} h80 l-15 -60 h-50z" fill="#B07A55"/><path d="M{x} {y-50} q-22 30 0 50 q22 -20 0 -50z" fill="#FF9F43"/></g>')


S = {}
if EP == 1:
    S[1] = view(hill(scope(720, 1300) + KA(420, 1300, 1.05, "determined", "point", "down")), 540, 1000, 1.0)
    S[2] = view(hill(bush(760, 1230) + orb(760, 900, 80) + KA(330, 1320, 1.0, "surprised", "point", "cheer")), 540, 1000, 1.0)
    S[3] = view(hill(scope(700, 1330) + K(420, 1330, 1.25, "worried", "think")), 480, 860, 1.25, fit=False)
    S[4] = view(hill(bush(880, 1230) + orb(760, 760, 110) + KA(360, 1320, 1.05, "worried", "down", "think")), 540, 1000, 1.0)
    S[5] = view(hill(orb(540, 560, 150) + K(540, 1330, 1.15, "surprised", "cheer")), 540, 840, 1.15, fit=False)
    S[6] = view(hill(P(820, 1310, 0.7, "kid", "reach", "surprised", arms_b="wave") + K(420, 1320, 1.0, "happy", "point") + balloon(600, 640, 600, 900)), 600, 1000, 1.0)
    S[7] = view(hill(balloon(860, 560, 840, 900) + P(840, 1310, 0.7, "kid", "wave", "laugh", arms_b="down") + KA(420, 1320, 1.05, "happy", "cheer", "down") + snack(560, 1000)), 600, 1000, 1.0)
else:
    S[1] = view(room(lamp(160, 1180) + bed(760, 1290) + K(430, 1320, 1.15, "default", "think") + clippers(600, 1000)), 480, 880, 1.15, fit=False)
    S[2] = view(room(bed(800, 1290) + P(320, 1300, 0.9, "mom", "point", "speak", talk=True) + K(760, 1320, 0.95, "worried", "down")), 540, 1000, 1.0)
    S[3] = view(room(lamp(160, 1180) + bed(760, 1290) + K(450, 1320, 1.2, "determined", "think", chick=False) + clippers(620, 980) + '<g class="fx-shake"><path d="M400 330 q20 -30 40 0" stroke="#FFE08A" stroke-width="10" fill="none"/></g>'), 480, 860, 1.2, fit=False)
    S[4] = view(room(bed(560, 1290) + K(560, 1350, 1.0, "worried", "sit") + zz(760, 640), dark=True), 540, 1000, 1.0)
    S[5] = view(room('<g class="fx-shake"><path d="M760 720 Q800 520 830 600 Q860 520 900 720z" fill="#121638"/></g>' + bed(460, 1290) + K(420, 1330, 1.15, "surprised", "cheer"), dark=True), 560, 900, 1.15, fit=False)
    S[6] = view(room(beam(700, 900, 380, 1300) + P(780, 1300, 0.9, "mom", "hold", "laugh") + '<rect x="770" y="860" width="40" height="90" rx="10" fill="#6E7A99"/>' + K(380, 1320, 1.0, "sad", "wai"), dark=True), 560, 1000, 1.0)
    S[7] = view(room(bed(620, 1290) + lampbubble(560, 560) + P(820, 1300, 0.85, "mom", "open", "speak", talk=True) + K(360, 1320, 0.95, "surprised", "think")), 580, 1000, 1.0)
    S[8] = view(room(lamp(140, 1180) + bed(560, 1290) + KA(500, 1320, 1.0, "happy", "cheer", "down") + P(860, 1300, 0.85, "mom", "hold", "laugh", arms_b="heart")), 560, 1000, 1.0)
for n, b in S.items():
    open(f"{OUT}/scene{n}.svg", "w").write(svg(b))
print(len(S), "scenes")
