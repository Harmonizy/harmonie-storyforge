"""Reusable art kit for every StoryForge clip: framing, ขจี's ready-made animated moves, sets and props.

    from kit import *            # svg, view, K, KM, P, MOVES, sets and props
    S[1] = view(room() + KM("explain", 420, 1320) + clock(250, 520))

Add new props, sets and moves HERE (not in an episode script) so the next clip can reuse them.
Animation classes (`fx-*`, `alta`/`altb`) are defined in render/render.mjs, so scenes need no <style>.
Cast (mom, dad, grandma, kid, uncle) comes from cast.py through P().
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cast import chibi  # noqa: E402

DEFS = '''<defs><linearGradient id="night" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#1B2456"/><stop offset="1" stop-color="#4B4F9E"/></linearGradient>
<linearGradient id="day" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7CC6F2"/><stop offset="1" stop-color="#CDEBFA"/></linearGradient>
<linearGradient id="dusk" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#5B3F8C"/><stop offset=".6" stop-color="#E9738A"/><stop offset="1" stop-color="#FFB86B"/></linearGradient>
<radialGradient id="blue"><stop offset="0" stop-color="#FFFFFF"/><stop offset=".35" stop-color="#8FE3FF"/><stop offset="1" stop-color="#3FA9F5" stop-opacity="0"/></radialGradient>
<radialGradient id="warm"><stop offset="0" stop-color="#FFE9A8" stop-opacity=".95"/><stop offset="1" stop-color="#FFE9A8" stop-opacity="0"/></radialGradient>
<radialGradient id="eerie"><stop offset="0" stop-color="#B8FFD9" stop-opacity=".9"/><stop offset="1" stop-color="#5FD6A0" stop-opacity="0"/></radialGradient></defs>'''
TOPS, FEET = [], []


def svg(*parts): return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 1920">{DEFS}{"".join(parts)}</svg>'


def view(w, cx=540, cy=1000, z=1.0, fit=True):
    """Frame a scene. fit=True zooms so every placed figure sits between the banner and the caption
    (feet at screen y 1190); fit=False is a manual close-up centred on (cx, cy) at zoom z."""
    if FEET and fit:
        top, feet = min(TOPS), max(FEET)
        z = min(z, 800 / (feet - top))
        cy = feet - 290 / z
    TOPS.clear(); FEET.clear()
    return f'<g transform="translate({540-cx*z:.0f} {900-cy*z:.0f}) scale({z})">{w}</g>'


def K(x, y, s=1.0, face="default", pose="down", chick=True):
    """ขจี, feet at (x, y). Faces: default happy surprised sad worried determined.
    Poses: down cheer wave point think wai sit."""
    TOPS.append(y - (130 if pose == "sit" else 0) - (880 if chick else 800) * s - 120); FEET.append(y + 20)
    c = "" if chick else ' data-chick="0"'
    return f'<use data-char="khajee" data-face="{face}" data-pose="{pose}"{c} transform="translate({x} {y}) scale({s})"/>'


def KA(x, y, s, face, pa, pb, chick=True, f2=None):
    """ขจี swapping between two poses (and faces) every 0.7 s."""
    return f'<g class="alta">{K(x, y, s, face, pa, chick)}</g><g class="altb">{K(x, y, s, f2 or face, pb, chick)}</g>'


# Ready-made animated moves: (face A, pose A, face B, pose B, wrapper fx class or "")
MOVES = {
    "explain":   ("default", "point", "happy", "think", ""),
    "excited":   ("happy", "cheer", "happy", "down", "fx-hop"),
    "cheer":     ("happy", "cheer", "happy", "wave", ""),
    "wave":      ("happy", "wave", "happy", "down", ""),
    "scared":    ("surprised", "cheer", "worried", "down", "fx-shake"),
    "shock":     ("surprised", "cheer", "surprised", "down", ""),
    "worry":     ("worried", "think", "worried", "down", ""),
    "think":     ("default", "think", "determined", "think", ""),
    "listen":    ("default", "down", "surprised", "think", ""),
    "sad":       ("sad", "down", "sad", "wai", ""),
    "sorry":     ("worried", "wai", "sad", "wai", ""),
    "determined": ("determined", "point", "determined", "down", ""),
    "laugh":     ("happy", "cheer", "happy", "wai", "fx-hop"),
    "walk":      ("happy", "down", "happy", "wave", "fx-walk"),
    "sneak":     ("worried", "think", "determined", "down", "fx-walk"),
    "sleepy":    ("sad", "sit", "default", "sit", ""),
}


def KM(move, x, y, s=1.0, chick=True):
    """ขจี doing a ready-made move from MOVES."""
    fa, pa, fb, pb, fx = MOVES[move]
    body = KA(x, y, s, fa, pa, pb, chick, fb)
    return f'<g class="{fx}">{body}</g>' if fx else body


def P(*a, **k):
    """A cast member from cast.py (kinds: mom dad grandma kid uncle), framed like ขจี."""
    return chibi(*a, tops=TOPS, feet=FEET, **k)


# ---------------- sets (each draws sky/wall + floor with a horizon near y 1180) ----------------
def stars():
    pts = [(120, 300), (300, 180), (520, 260), (760, 150), (950, 320), (200, 520), (860, 560), (620, 430), (420, 600), (1000, 700)]
    return '<g class="fx-flicker" fill="#FFF6C9">' + "".join(f'<path d="M{x} {y-16} l5 11 l11 5 l-11 5 l-5 11 l-5 -11 l-11 -5 l11 -5z"/>' for x, y in pts) + '</g>'


def moon(x=880, y=420): return f'<circle cx="{x}" cy="{y}" r="70" fill="#FFF3C4"/><circle cx="{x+25}" cy="{y-15}" r="62" fill="#3A4386"/>'


def hill(extra=""):
    """Night hilltop: indigo sky, stars, moon, lavender hills."""
    return ('<rect x="-900" y="-600" width="2900" height="1800" fill="url(#night)"/>' + stars() + moon()
            + '<g class="fx-drift" fill="#6A6FB8" opacity=".7"><ellipse cx="300" cy="700" rx="160" ry="30"/></g>'
            + '<path d="M-900 1190 Q100 1080 540 1150 Q1000 1220 2000 1120 V2600 H-900z" fill="#8E7CC3"/>'
            + '<path d="M-900 1300 Q300 1240 2000 1290 V2600 H-900z" fill="#7A68B4"/>' + extra)


def room(extra="", dark=False, wall=None):
    """Bedroom: wall, night window with moon, wall clock, wooden floor."""
    wall = wall or ("#3B3F7E" if not dark else "#262A5C")
    return (f'<rect x="-900" y="-600" width="2900" height="1800" fill="{wall}"/>'
            '<rect x="700" y="420" width="260" height="300" rx="16" fill="#1B2456" stroke="#F2E2C4" stroke-width="16"/><circle cx="860" cy="500" r="40" fill="#FFF3C4"/>'
            '<path d="M690 410 Q740 560 700 740 L660 740 Q690 560 650 410z" fill="#E98AA8"/>'
            + clock(250, 520) +
            '<rect x="-900" y="1180" width="2900" height="1400" fill="#B07A55"/><path d="M-900 1180 H2000" stroke="#8C5C3E" stroke-width="10"/>'
            + extra)


def yard(extra="", sky="day"):
    """Thai house yard: sky, house wall with window, sandy ground."""
    return (f'<rect x="-900" y="-600" width="2900" height="1800" fill="url(#{sky})"/><g class="fx-drift" fill="#FFFFFF"><ellipse cx="760" cy="300" rx="120" ry="30"/></g>'
            '<path d="M560 560 L820 380 L1180 560z" fill="#D65A4A"/><rect x="600" y="560" width="560" height="620" fill="#F5D7A8"/>'
            '<rect x="760" y="720" width="150" height="170" fill="#7CC6F2" stroke="#FFFFFF" stroke-width="12"/>'
            '<rect x="-900" y="1180" width="2900" height="1400" fill="#F0D3A0"/>' + extra)


def street(extra="", sky="dusk"):
    """Soi at dusk: shophouses, lamp post, road."""
    return (f'<rect x="-900" y="-600" width="2900" height="1800" fill="url(#{sky})"/>'
            '<rect x="-200" y="620" width="420" height="560" fill="#6C5B9E"/><rect x="240" y="560" width="380" height="620" fill="#4F8FA8"/><rect x="640" y="640" width="520" height="540" fill="#C46F8A"/>'
            '<g fill="#FFE29A" class="fx-flicker"><rect x="-120" y="720" width="90" height="90"/><rect x="320" y="680" width="90" height="90"/><rect x="760" y="760" width="90" height="90"/></g>'
            '<rect x="-900" y="1180" width="2900" height="1400" fill="#5A5470"/><path d="M-900 1300 H2000" stroke="#F2E2C4" stroke-width="10" stroke-dasharray="60 50"/>' + extra)


# ---------------- props ----------------
def glow(x, y, r=260, kind="warm"): return f'<circle cx="{x}" cy="{y}" r="{r}" fill="url(#{kind})" class="fx-pulse"/>'


def clock(x, y, h=0): return (f'<circle cx="{x}" cy="{y}" r="70" fill="#FFF8EA" stroke="#C9A97A" stroke-width="10"/>'
                              f'<path d="M{x} {y} V{y-45}" stroke="#2B2230" stroke-width="8" stroke-linecap="round"/>'
                              f'<path d="M{x} {y} L{x+30} {y+20}" stroke="#2B2230" stroke-width="8" stroke-linecap="round" transform="rotate({h*30} {x} {y})"/>')


def bush(x, y, c="#3C3F86"): return f'<g fill="{c}"><circle cx="{x-70}" cy="{y-50}" r="70"/><circle cx="{x}" cy="{y-80}" r="90"/><circle cx="{x+80}" cy="{y-45}" r="70"/></g>'


def lamp(x, y): return glow(x, y - 170, 230) + f'<rect x="{x-12}" y="{y-150}" width="24" height="150" fill="#8C5C3E"/><path d="M{x-70} {y-150} L{x-45} {y-230} H{x+45} L{x+70} {y-150}z" fill="#FFC76B"/><rect x="{x-60}" y="{y}" width="120" height="20" rx="8" fill="#8C5C3E"/>'


def bed(x, y): return (f'<rect x="{x-330}" y="{y-200}" width="660" height="200" rx="30" fill="#F2A65A" stroke="#C97E3A" stroke-width="8"/>'
                       f'<rect x="{x-330}" y="{y-330}" width="60" height="330" rx="20" fill="#8C5C3E"/><ellipse cx="{x-200}" cy="{y-215}" rx="90" ry="45" fill="#FFFFFF"/>')


def orb(x, y, r=90, kind="blue"): return f'<g class="fx-float">{glow(x, y, r*2.2, kind)}<circle cx="{x}" cy="{y}" r="{r*0.45:.0f}" fill="#E8FAFF"/></g>'


def balloon(x, y, sx, sy):
    return (f'<path d="M{x} {y+95} Q{(x+sx)/2-40} {(y+sy)/2} {sx} {sy}" stroke="#FFFFFF" stroke-width="5" fill="none"/>'
            f'<g class="fx-float">{glow(x, y, 190, "blue")}<ellipse cx="{x}" cy="{y}" rx="80" ry="95" fill="#5EC8FF" stroke="#2F8FD6" stroke-width="6"/>'
            f'<ellipse cx="{x-28}" cy="{y-36}" rx="18" ry="28" fill="#FFFFFF" opacity=".8"/><path d="M{x-12} {y+95} h24 l-12 16z" fill="#2F8FD6"/></g>')


def snack(x, y): return f'<g transform="translate({x} {y}) rotate(-10)"><path d="M-55 -70 H55 L45 70 H-45z" fill="#FF5E8A" stroke="#C93D66" stroke-width="6"/><circle cx="0" cy="0" r="26" fill="#FFE07A"/></g>'


def scope(x, y): return (f'<g stroke="#2B2230" stroke-width="10" stroke-linecap="round"><path d="M{x} {y} l-50 -230 M{x} {y} l50 -230 M{x} {y} v-230"/></g>'
                         f'<g transform="translate({x} {y-250}) rotate(-35)"><rect x="-110" y="-32" width="230" height="64" rx="22" fill="#FF8C5A" stroke="#C9653D" stroke-width="6"/><rect x="110" y="-42" width="40" height="84" rx="10" fill="#FFD27A"/></g>')


def clippers(x, y, s=1.0): return f'<g transform="translate({x} {y}) rotate(-20) scale({s})"><rect x="-60" y="-16" width="120" height="32" rx="14" fill="#C9D3E8" stroke="#6E7A99" stroke-width="5"/><rect x="-60" y="-34" width="110" height="16" rx="8" fill="#AEB9D6"/></g>'


def beam(x, y, tx, ty): return f'<path d="M{x} {y} L{tx-160} {ty} L{tx+160} {ty}z" fill="#FFE9A8" opacity=".55" class="fx-flicker"/>'


def zz(x, y): return f'<g class="fx-float"><path d="M{x} {y} h40 l-40 40 h40" stroke="#FFFFFF" stroke-width="7" fill="none"/><path d="M{x+50} {y-60} h28 l-28 28 h28" stroke="#FFFFFF" stroke-width="6" fill="none"/></g>'


def sparkles(x, y, c="#FFE07A"): return f'<g class="fx-pulse" fill="{c}">' + "".join(f'<path d="M{x+dx} {y+dy-20} l6 14 l14 6 l-14 6 l-6 14 l-6 -14 l-14 -6 l14 -6z"/>' for dx, dy in ((-160, -40), (150, -80), (-90, -170), (110, 40), (0, -220))) + '</g>'


def shock_lines(x, y): return f'<g class="fx-shake" stroke="#FFFFFF" stroke-width="9" stroke-linecap="round"><path d="M{x-90} {y} l-40 -30 M{x+90} {y} l40 -30 M{x} {y-90} v-50"/></g>'


def notes(x, y, c="#FFFFFF"): return f'<g class="fx-float" fill="{c}"><circle cx="{x}" cy="{y}" r="16"/><path d="M{x+14} {y} V{y-70} l40 14 v20 l-30 -10 V{y}" /><circle cx="{x+80}" cy="{y-40}" r="14"/><path d="M{x+92} {y-40} V{y-100}" stroke="{c}" stroke-width="7"/></g>'


def thought(x, y, inner=""): return (f'<g class="fx-float"><ellipse cx="{x}" cy="{y}" rx="190" ry="150" fill="#FFF8EA" stroke="#C9A97A" stroke-width="8"/>'
                                     f'<circle cx="{x-150}" cy="{y+170}" r="22" fill="#FFF8EA"/>{inner}</g>')


def oil_lamp(x, y): return glow(x, y - 10, 110) + f'<path d="M{x-40} {y+60} h80 l-15 -60 h-50z" fill="#B07A55"/><path d="M{x} {y-50} q-22 30 0 50 q22 -20 0 -50z" fill="#FF9F43"/>'


def falling(svg_piece): return f'<g class="fx-fall">{svg_piece}</g>'


def chick(x, y, s=1.0, cls="fx-hop"):
    """Puifai on her own (when she leaves the beret): a small yellow chick that hops."""
    return (f'<g class="{cls}"><g transform="translate({x} {y}) scale({s})"><ellipse cx="0" cy="0" rx="42" ry="36" fill="#FFE08A" stroke="#E0B54A" stroke-width="5"/>'
            '<circle cx="18" cy="-30" r="26" fill="#FFE08A" stroke="#E0B54A" stroke-width="5"/><circle cx="26" cy="-34" r="5" fill="#2B2230"/>'
            '<path d="M42 -28 l18 6 l-18 6z" fill="#FF9F43"/><path d="M-20 -4 q-20 -10 -30 8" stroke="#E0B54A" stroke-width="6" fill="none"/></g></g>')


def village(extra=""):
    """Daylight Thai village lane: sky blue, wooden houses, a canal bridge, sandy lane (storybook, no green/yellow)."""
    return ('<rect x="-900" y="-600" width="2900" height="1800" fill="url(#day)"/><g class="fx-drift" fill="#FFFFFF"><ellipse cx="300" cy="320" rx="140" ry="34"/><ellipse cx="860" cy="250" rx="110" ry="28"/></g>'
            '<path d="M-120 700 L120 540 L360 700z" fill="#E8735F"/><rect x="-80" y="700" width="400" height="480" fill="#B9825A"/><rect x="40" y="820" width="130" height="150" fill="#7CC6F2" stroke="#F5E6CC" stroke-width="10"/>'
            '<path d="M700 660 L960 500 L1220 660z" fill="#8E7CC3"/><rect x="740" y="660" width="440" height="520" fill="#C99A6E"/><rect x="820" y="780" width="130" height="150" fill="#7CC6F2" stroke="#F5E6CC" stroke-width="10"/>'
            '<rect x="-900" y="1180" width="2900" height="1400" fill="#F0D3A0"/><path d="M-900 1500 Q540 1460 2000 1500 V2600 H-900z" fill="#7FCBD9"/>' + extra)


def broom(x, y, s=1.0):
    """A Thai grass broom held at (x, y) (top of the handle)."""
    return (f'<g transform="translate({x} {y}) rotate(18) scale({s})"><rect x="-10" y="0" width="20" height="300" rx="8" fill="#8C5C3E"/>'
            '<path d="M-70 420 Q-40 290 -14 290 H14 Q40 290 70 420z" fill="#E3B867" stroke="#B88A3E" stroke-width="6"/></g>')


def coin(x, y, r=46): return f'<g class="fx-pulse"><circle cx="{x}" cy="{y}" r="{r}" fill="#FFC94A" stroke="#C9922E" stroke-width="7"/><circle cx="{x}" cy="{y}" r="{r*0.6:.0f}" fill="none" stroke="#C9922E" stroke-width="5"/></g>'


def head_balloon(x, y, r=60, c="#FF5A5A", heart=False, cls="fx-float"):
    """A mood balloon floating over a head at (x, y) = balloon centre; r sets its size."""
    if heart:
        body = f'<path d="M{x} {y+r} C{x-r*1.6} {y-r*0.2} {x-r*0.7} {y-r*1.3} {x} {y-r*0.45} C{x+r*0.7} {y-r*1.3} {x+r*1.6} {y-r*0.2} {x} {y+r}z" fill="#FF8FB8" stroke="#D9578A" stroke-width="6"/>'
    else:
        body = (f'<ellipse cx="{x}" cy="{y}" rx="{r}" ry="{r*1.15:.0f}" fill="{c}" stroke="#B83A3A" stroke-width="6"/>'
                f'<ellipse cx="{x-r*0.35:.0f}" cy="{y-r*0.45:.0f}" rx="{r*0.2:.0f}" ry="{r*0.32:.0f}" fill="#FFFFFF" opacity=".7"/>')
    return f'<path d="M{x} {y+r*1.15:.0f} v{max(60, r*0.8):.0f}" stroke="#FFFFFF" stroke-width="4"/><g class="{cls}">{body}</g>'


def noodle_cart(x, y):
    """Street noodle cart, wheels on the ground at y; a steaming soup pot on top."""
    return (f'<rect x="{x-230}" y="{y-330}" width="460" height="250" rx="16" fill="#4FA3C7" stroke="#2E6F8E" stroke-width="8"/>'
            f'<rect x="{x-250}" y="{y-360}" width="500" height="40" rx="10" fill="#F2E2C4"/>'
            f'<circle cx="{x-150}" cy="{y-50}" r="50" fill="#3A3346"/><circle cx="{x+150}" cy="{y-50}" r="50" fill="#3A3346"/>'
            f'<rect x="{x+40}" y="{y-470}" width="160" height="110" rx="12" fill="#B9BFD0" stroke="#6E7A99" stroke-width="6"/>'
            f'<g class="fx-drift" stroke="#FFFFFF" stroke-width="8" fill="none" opacity=".8"><path d="M{x+90} {y-490} q-20 -40 0 -80"/><path d="M{x+150} {y-490} q-20 -40 0 -80"/></g>')


def bowl(x, y, s=1.0):
    """Noodle bowl with steam, centred at (x, y)."""
    return (f'<g transform="translate({x} {y}) scale({s})"><path d="M-90 -10 H90 Q80 80 0 80 Q-80 80 -90 -10z" fill="#FFFFFF" stroke="#4FA3C7" stroke-width="7"/>'
            '<path d="M-80 -10 Q0 -40 80 -10" fill="#F2B45A"/><path d="M-30 -60 l20 50 M10 -70 l10 60" stroke="#8C5C3E" stroke-width="7"/>'
            '<g class="fx-drift" stroke="#FFFFFF" stroke-width="6" fill="none"><path d="M-40 -40 q-14 -30 0 -60"/><path d="M40 -40 q-14 -30 0 -60"/></g></g>')


def flip_v(piece, x, y):
    """Turn a placed piece upside down around (x, y) (e.g. ขจี tumbling in bed)."""
    return f'<g transform="rotate(180 {x} {y})">{piece}</g>'


def shop(extra="", night=True, front=""):
    """Small 24-hour shop: glass door with the sky outside, colourful shelves, tiled floor.
    `front` is drawn last (e.g. counter()) so it can hide legs behind the counter."""
    out = "#1E2A66" if night else "#9ED8F5"
    shelves = "".join(f'<rect x="-260" y="{y}" width="900" height="22" fill="#9A7BC9"/>' + "".join(
        f'<rect x="{-240+i*68}" y="{y-80}" width="52" height="80" rx="8" fill="{c}"/>' for i, c in enumerate(("#FF8FB8", "#5EC8FF", "#FF9F43", "#B9A3E3", "#7FCBD9", "#FF5E8A", "#FFC94A", "#8E7CC3") * 2) if i < 13)
        for y in (560, 760, 960))
    return (f'<rect x="-900" y="-600" width="2900" height="1800" fill="#F7D6E0"/>{shelves}'
            f'<rect x="760" y="380" width="340" height="800" fill="{out}" stroke="#8A9BB8" stroke-width="18"/>'
            + (stars() if night else "") +
            '<rect x="-900" y="1180" width="2900" height="1400" fill="#9ED0D6"/><path d="M-900 1180 H2000" stroke="#6FA9B3" stroke-width="8"/>'
            + extra + front)


def counter(x=540, w=760):
    """Shop counter whose top is at y 1060 (put a figure behind it with feet near y 1320)."""
    return (f'<rect x="{x-w//2}" y="1060" width="{w}" height="300" rx="14" fill="#4F86C6" stroke="#2E5F95" stroke-width="8"/>'
            f'<rect x="{x-w//2-20}" y="1040" width="{w+40}" height="34" rx="10" fill="#F2E2C4"/>')


def leaf(x, y, r=0, s=1.0, c="#E9893A", e="#A8561C"): return f'<g transform="translate({x} {y}) rotate({r}) scale({s})"><path d="M0 -50 Q40 0 0 50 Q-40 0 0 -50z" fill="{c}" stroke="{e}" stroke-width="5"/><path d="M0 -40 V45" stroke="{e}" stroke-width="4"/></g>'


def bun(x, y, s=1.0): return f'<g transform="translate({x} {y}) scale({s})"><ellipse cx="0" cy="0" rx="70" ry="44" fill="#E9A85A" stroke="#B97A35" stroke-width="6"/><ellipse cx="0" cy="-12" rx="34" ry="14" fill="#FFE08A"/></g>'


def ghost(piece, x=0, y=0): return (glow(x, y, 330, "blue") if x else "") + f'<g opacity=".88" class="fx-float">{piece}</g>'


def anger(x, y, s=1.0):
    """Comic anger mark (four red curved ticks) near a head."""
    return (f'<g class="fx-pulse" transform="translate({x} {y}) scale({s})" stroke="#E5383B" stroke-width="12" stroke-linecap="round" fill="none">'
            '<path d="M-40 -14 q26 0 26 -26 M14 -40 q0 26 26 26 M40 14 q-26 0 -26 26 M-14 40 q0 -26 -26 -26"/></g>')


def melon_slice(x, y, s=1.0, r=0):
    """A watermelon slice (red flesh, black seeds) held at (x, y)."""
    return (f'<g transform="translate({x} {y}) rotate({r}) scale({s})"><path d="M-90 0 A90 90 0 0 0 90 0z" fill="#3E8E5A"/><path d="M-78 0 A78 78 0 0 0 78 0z" fill="#FF5E6C"/>'
            '<g fill="#2B2230"><ellipse cx="-30" cy="22" rx="6" ry="9"/><ellipse cx="10" cy="34" rx="6" ry="9"/><ellipse cx="40" cy="16" rx="6" ry="9"/></g></g>')


def melon(x, y, r=110): return (f'<g class="fx-sway"><path d="M{x} {y-r-80} V{y-r}" stroke="#3E8E5A" stroke-width="10"/><ellipse cx="{x}" cy="{y}" rx="{r*1.2:.0f}" ry="{r}" fill="#3E8E5A" stroke="#2C6B42" stroke-width="7"/>'
                                f'<path d="M{x-r*0.6:.0f} {y-r*0.8:.0f} Q{x-r*0.8:.0f} {y} {x-r*0.6:.0f} {y+r*0.8:.0f} M{x} {y-r} V{y+r} M{x+r*0.6:.0f} {y-r*0.8:.0f} Q{x+r*0.8:.0f} {y} {x+r*0.6:.0f} {y+r*0.8:.0f}" stroke="#7FC77F" stroke-width="10" fill="none"/></g>')


def glass(x, y, full=True): return (f'<path d="M{x-40} {y-110} H{x+40} L{x+32} {y} H{x-32}z" fill="#E8FAFF" stroke="#8AB8D6" stroke-width="6" opacity=".95"/>'
                                    + (f'<path d="M{x-37} {y-80} H{x+37} L{x+32} {y} H{x-32}z" fill="#7CC6F2"/>' if full else ""))


def sprout_pot(x, y, s=1.0): return (f'<g transform="translate({x} {y}) scale({s})"><path d="M-80 -100 H80 L60 0 H-60z" fill="#D9774B" stroke="#A8561C" stroke-width="7"/><rect x="-90" y="-120" width="180" height="30" rx="8" fill="#E98A5C"/>'
                                     '<g class="fx-sway"><path d="M0 -120 V-220" stroke="#3E8E5A" stroke-width="10"/><path d="M0 -200 Q-60 -250 -80 -200 Q-40 -180 0 -200z M0 -215 Q60 -270 85 -215 Q40 -195 0 -215z" fill="#5DBB6B"/></g></g>')


def flower(x, y, s=1.0, c="#FF8FB8", cls="fx-popin"):
    """A cartoon flower whose stem base is at (x, y) (for heads: the lie flower)."""
    petals = "".join(f'<circle cx="{30*__import__("math").cos(a*1.2566):.0f}" cy="{-70+30*__import__("math").sin(a*1.2566):.0f}" r="22" fill="{c}"/>' for a in range(5))
    return f'<g class="{cls}"><g transform="translate({x} {y}) scale({s})"><path d="M0 0 V-60" stroke="#3E8E5A" stroke-width="8"/>{petals}<circle cx="0" cy="-70" r="16" fill="#FFE08A"/></g></g>'


def vase(x, y, broken=False, s=1.0):
    """A blue vase standing at (x, y); broken=True draws three shards on the floor."""
    if broken:
        return (f'<g transform="translate({x} {y}) scale({s})" fill="#4F86C6" stroke="#2E5F95" stroke-width="6">'
                '<path d="M-120 0 l40 -60 l30 50z"/><path d="M-20 0 l20 -80 l40 70z"/><path d="M70 0 l50 -40 l10 40z"/></g>')
    return (f'<g transform="translate({x} {y}) scale({s})"><path d="M-40 -220 H40 L30 -170 Q90 -110 60 0 H-60 Q-90 -110 -30 -170z" fill="#4F86C6" stroke="#2E5F95" stroke-width="7"/>'
            '<path d="M-50 -100 H50" stroke="#F2E2C4" stroke-width="10"/></g>')


def stall(x, y, c1="#FF8FB8", c2="#5EC8FF"):
    """Market cloth stall with an awning, base at (x, y)."""
    return (f'<rect x="{x-220}" y="{y-260}" width="440" height="260" fill="#C99A6E"/>'
            f'<path d="M{x-260} {y-260} H{x+260} L{x+230} {y-340} H{x-230}z" fill="{c1}"/>'
            + "".join(f'<rect x="{x-200+i*100}" y="{y-240}" width="80" height="140" rx="8" fill="{c}"/>' for i, c in enumerate((c2, "#FFC94A", c1, "#B9A3E3"))))


def hand_clock(x, y, h=0, s=1.3): return f'<g transform="translate({x} {y}) scale({s}) translate({-x} {-y})">{clock(x, y, h)}</g>'


def umbrella(x, y, s=1.0, c="#5EC8FF"):
    """An open umbrella whose handle end is at (x, y)."""
    return (f'<g transform="translate({x} {y}) scale({s})"><path d="M0 0 V-330" stroke="#8C5C3E" stroke-width="12"/><path d="M0 0 q0 30 -30 30" stroke="#8C5C3E" stroke-width="12" fill="none"/>'
            f'<path d="M-260 -320 Q0 -560 260 -320 Q195 -360 130 -320 Q65 -360 0 -320 Q-65 -360 -130 -320 Q-195 -360 -260 -320z" fill="{c}" stroke="#2F8FD6" stroke-width="7"/></g>')


# ---------------- 16-bit pixel-art look (owner 2026-12-08) ----------------
# Dark blues and shadows, ONE light source per scene with a hard-edged shaft, one accent colour. Render with
# the series' "pixel": 6 so it becomes 180x320 blocks in a 32-colour palette. Accents: red (default), neon.
ACCENT = {"red": "#C8202E", "neon": "#18B4E8"}


def shaft(x1, w1, x2, w2, y1=380, y2=1500, c="#FFE9A8", op=".42"):
    """Hard-edged light shaft from a source (top edge x1..x1+w1 at y1) down to the floor (x2..x2+w2 at y2); flickers."""
    return f'<path d="M{x1} {y1} H{x1+w1} L{x2+w2} {y2} H{x2}z" fill="{c}" opacity="{op}" class="fx-flicker"/>'


def dust(x=540, y=800):
    """Parallax dust motes drifting in the light (a slow background layer)."""
    return '<g class="fx-drift" fill="#FFE9A8" opacity=".7">' + "".join(
        f'<rect x="{x+dx}" y="{y+dy}" width="10" height="10"/>' for dx, dy in ((-120, -60), (40, -140), (150, 30), (-40, 90), (90, 170))) + '</g>'


def pixroom(extra="", light="window", accent="red", lx=780):
    """Side-on 2D game room at night: navy brick wall, one light source (window moon / lamp) with a hard shaft,
    dark plank floor with a lit patch, an accent-coloured detail. Horizon at y 1180."""
    a = ACCENT.get(accent, accent)
    bricks = "".join(f'<rect x="{-880 + (i % 2) * 60 + j * 120}" y="{200 + i * 60}" width="112" height="52" fill="#1B2547"/>'
                     for i in range(16) for j in range(25) if (i * 7 + j * 3) % 5 == 0)
    if light == "window":
        src = (f'<rect x="{lx-120}" y="380" width="240" height="280" fill="#7A96D0"/><rect x="{lx-120}" y="380" width="240" height="280" fill="none" stroke="#3C2A20" stroke-width="20"/>'
               f'<path d="M{lx} 380 V660 M{lx-120} 520 H{lx+120}" stroke="#3C2A20" stroke-width="14"/><rect x="{lx+20}" y="410" width="70" height="70" fill="#F4F0E6"/>'
               + shaft(lx - 120, 240, lx - 520, 360, 660, 1500, "#B8C8F0", ".30"))
    else:  # lamp
        src = (f'<rect x="{lx-10}" y="300" width="20" height="160" fill="#3C2A20"/><path d="M{lx-80} 460 H{lx+80} L{lx+50} 400 H{lx-50}z" fill="#FFC94A"/>'
               + shaft(lx - 70, 140, lx - 380, 760, 460, 1500))
    return ('<rect x="-900" y="-600" width="2900" height="1800" fill="#131A33"/>' + bricks
            + f'<rect x="-900" y="1060" width="2900" height="24" fill="{a}"/>'  # accent skirting stripe
            + '<rect x="-900" y="1180" width="2900" height="1400" fill="#26335E"/>'
            + "".join(f'<rect x="-900" y="{1180 + k * 70}" width="2900" height="8" fill="#1B2547"/>' for k in range(10))
            + src + dust(lx - 200, 820) + extra)


def save(out, scenes):
    os.makedirs(out, exist_ok=True)
    for n, body in scenes.items():
        open(f"{out}/scene{n}.svg", "w").write(svg(body))
    print(len(scenes), "scenes")
