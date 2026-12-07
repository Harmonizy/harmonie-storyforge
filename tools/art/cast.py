"""Shared chibi cast for Khajee episodes: the same big-head proportions and outlines as ขจี,
so everyone on screen looks like one world. Origin is between the feet (like <use data-char>).

    chibi(x, y, s, kind, arms="down", mood="happy", arms_b=None, talk=False)

Every figure keeps something moving: it breathes, blinks, its head tilts a little, and if
arms_b is given its arms swap between two poses every 0.7 s (the .alta/.altb classes of the
episode's STYLE). talk=True flaps the mouth (open/closed) on the same beat.
"""

OUTFITS = {
    #          hair       top        bottom     skin       extra
    "mom":     ("#3B2A2A", "#FF8FB8", "#5B7FD6", "#F5CDA7", "bob"),
    "grandma": ("#E6E2EE", "#B9A3E3", "#F3E6CC", "#F2C9A0", "bun"),
    "dad":     ("#2B2230", "#F2875F", "#2E3D6B", "#E7B88E", "short"),
    "kid":     ("#4A3426", "#FF9F43", "#3F6FD1", "#F5CDA7", "kid"),
    "uncle":   ("#3B2A2A", "#FFFFFF", "#4F86C6", "#E7B88E", "cap"),
}

ARMS = {  # right arm = viewer's right; points: shoulder, elbow, hand
    "down":  [((-105, -520), (-140, -390), (-132, -290)), ((105, -520), (140, -390), (132, -290))],
    "wave":  [((-105, -520), (-140, -390), (-132, -290)), ((105, -520), (200, -590), (220, -760))],
    "point": [((-105, -520), (-140, -390), (-132, -290)), ((105, -520), (230, -500), (340, -530))],
    "open":  [((-105, -520), (-210, -450), (-285, -560)), ((105, -520), (210, -450), (285, -560))],
    "heart": [((-105, -520), (-140, -390), (-132, -290)), ((105, -520), (150, -400), (30, -440))],
    "give":  [((-105, -520), (-140, -390), (-132, -290)), ((105, -520), (210, -470), (300, -560))],
    "lap":   [((-105, -520), (-125, -390), (-35, -350)), ((105, -520), (125, -390), (35, -350))],
    "shrug": [((-105, -520), (-205, -430), (-245, -530)), ((105, -520), (205, -430), (245, -530))],
    "reach": [((-105, -520), (-140, -390), (-132, -290)), ((105, -520), (165, -680), (205, -830))],
    "hold":  [((-105, -520), (-135, -400), (-50, -420)), ((105, -520), (135, -400), (50, -420))],
    "hush":  [((-105, -520), (-140, -390), (-132, -290)), ((105, -520), (165, -560), (40, -665))],
    "look":  [((-105, -520), (-140, -390), (-132, -290)), ((105, -520), (200, -640), (85, -775))],
    "belly": [((-105, -520), (-150, -420), (-40, -400)), ((105, -520), (150, -420), (40, -400))],
    "pole":  [((-105, -520), (-60, -620), (60, -740)), ((105, -520), (150, -640), (60, -820))],
}


def dk(c, f=0.72):
    c = c.lstrip("#")
    return "#" + "".join(f"{int(int(c[i:i+2], 16) * f):02X}" for i in (0, 2, 4))


def _arms(name, sleeve, skin):
    out = ""
    for (x0, y0), (x1, y1), (x2, y2) in ARMS[name]:
        mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        out += (f'<path d="M{x0} {y0} L{x1} {y1} L{x2} {y2}" stroke="{dk(skin)}" stroke-width="50" stroke-linecap="round" stroke-linejoin="round" fill="none"/>'
                f'<path d="M{x0} {y0} L{x1} {y1} L{x2} {y2}" stroke="{skin}" stroke-width="38" stroke-linecap="round" stroke-linejoin="round" fill="none"/>'
                f'<path d="M{x0} {y0} L{mx:.0f} {my:.0f}" stroke="{dk(sleeve)}" stroke-width="64" stroke-linecap="round"/>'
                f'<path d="M{x0} {y0} L{mx:.0f} {my:.0f}" stroke="{sleeve}" stroke-width="52" stroke-linecap="round"/>'
                f'<circle cx="{x2}" cy="{y2}" r="27" fill="{skin}" stroke="{dk(skin)}" stroke-width="6"/>')
    return out


MOUTHS = {
    "smile": '<path d="M-30 -652 q30 26 60 0" stroke="#8A3A2E" stroke-width="8" fill="none" stroke-linecap="round"/>',
    "grin":  '<path d="M-40 -660 Q0 -600 40 -660z" fill="#8A3A2E"/><path d="M-26 -655 h52" stroke="#FFFFFF" stroke-width="9"/>',
    "open":  '<ellipse cx="0" cy="-648" rx="22" ry="26" fill="#8A3A2E"/><ellipse cx="0" cy="-636" rx="13" ry="9" fill="#F28B8B"/>',
    "o":     '<ellipse cx="0" cy="-648" rx="16" ry="20" fill="#8A3A2E"/>',
    "closed": '<path d="M-22 -655 q22 12 44 0" stroke="#8A3A2E" stroke-width="8" fill="none" stroke-linecap="round"/>',
    "worry": '<path d="M-22 -645 q22 -14 44 0" stroke="#8A3A2E" stroke-width="8" fill="none" stroke-linecap="round"/>',
}
#  mood: (brow tilt, eyes style, mouth)
MOODS = {
    "happy": (0, "open", "smile"), "laugh": (0, "shut", "grin"), "surprised": (-14, "wide", "o"),
    "worried": (12, "open", "worry"), "silent": (0, "shut", "closed"), "speak": (0, "open", "open"),
    "default": (0, "open", "closed"), "proud": (-6, "open", "grin"),
    "angry": (-20, "open", "worry"), "shout": (-20, "open", "open"),
}


def _face(mood, mouth_override=None):
    tilt, eyes, mouth = MOODS[mood]
    if eyes == "shut":
        e = ('<path d="M-82 -735 q26 -26 52 0 M30 -735 q26 -26 52 0" stroke="#2B2230" stroke-width="9" fill="none" stroke-linecap="round"/>')
    else:
        ry = 36 if eyes == "wide" else 30
        e = (f'<g class="fx-blink"><ellipse cx="-56" cy="-735" rx="24" ry="{ry}" fill="#2B2230"/><ellipse cx="56" cy="-735" rx="24" ry="{ry}" fill="#2B2230"/>'
             '<circle cx="-48" cy="-748" r="9" fill="#FFFFFF"/><circle cx="64" cy="-748" r="9" fill="#FFFFFF"/></g>')
    by = -790 if eyes != "wide" else -805
    brows = (f'<path d="M-86 {by + tilt} L-30 {by - tilt}" stroke="#4A3426" stroke-width="10" stroke-linecap="round"/>'
             f'<path d="M30 {by - tilt} L86 {by + tilt}" stroke="#4A3426" stroke-width="10" stroke-linecap="round"/>')
    cheeks = '<ellipse cx="-98" cy="-680" rx="26" ry="15" fill="#F49A90" opacity=".75"/><ellipse cx="98" cy="-680" rx="26" ry="15" fill="#F49A90" opacity=".75"/>'
    return e + brows + cheeks + MOUTHS[mouth_override or mouth]


def _hair(style, hair, back):
    o = dk(hair)
    if style == "bob":
        return (f'<path d="M-190 -700 Q-200 -905 0 -910 Q200 -905 190 -700 L170 -620 L150 -770 Q0 -840 -150 -770 L-170 -620z" fill="{hair}" stroke="{o}" stroke-width="6"/>' if not back
                else f'<path d="M-185 -760 Q-195 -600 -150 -590 L150 -590 Q195 -600 185 -760z" fill="{hair}" stroke="{o}" stroke-width="6"/>')
    if style == "bun":
        return (f'<path d="M-175 -730 Q-180 -890 0 -895 Q180 -890 175 -730 Q120 -810 0 -815 Q-120 -810 -175 -730z" fill="{hair}" stroke="{o}" stroke-width="6"/>' if not back
                else f'<circle cx="0" cy="-905" r="70" fill="{hair}" stroke="{o}" stroke-width="6"/>')
    if style == "short":
        return (f'<path d="M-172 -735 Q-178 -900 0 -900 Q178 -900 172 -735 Q140 -830 40 -820 Q-10 -850 -60 -815 Q-140 -830 -172 -735z" fill="{hair}" stroke="{o}" stroke-width="6"/>' if not back else "")
    if style == "kid":
        return (f'<path d="M-172 -720 Q-180 -895 0 -900 Q180 -895 172 -720 Q150 -800 90 -800 L60 -840 L20 -805 L-30 -845 L-60 -805 Q-150 -800 -172 -720z" fill="{hair}" stroke="{o}" stroke-width="6"/>' if not back else "")
    if style == "cap":
        return (f'<path d="M-170 -760 Q-170 -905 0 -905 Q170 -905 170 -760z" fill="#FFFFFF" stroke="#C9C9D6" stroke-width="6"/><path d="M60 -770 Q190 -790 250 -760 L170 -745z" fill="#FFFFFF" stroke="#C9C9D6" stroke-width="6"/>'
                if not back else "")
    return ""


def _figure(kind, arms, mood, mouth=None):
    hair, top, bottom, skin, style = OUTFITS[kind]
    long_skirt = kind == "grandma"
    legs = ("" if long_skirt else
            f'<rect x="-82" y="-240" width="58" height="215" rx="26" fill="{skin}" stroke="{dk(skin)}" stroke-width="6"/>'
            f'<rect x="24" y="-240" width="58" height="215" rx="26" fill="{skin}" stroke="{dk(skin)}" stroke-width="6"/>')
    shoes = ('<ellipse cx="-55" cy="-14" rx="58" ry="26" fill="#6B4A32"/><ellipse cx="55" cy="-14" rx="58" ry="26" fill="#6B4A32"/>')
    if long_skirt:
        lower = f'<path d="M-130 -400 Q-170 -120 -165 -30 H165 Q170 -120 130 -400z" fill="{bottom}" stroke="{dk(bottom)}" stroke-width="6"/>'
    elif kind in ("mom",):
        lower = f'<path d="M-118 -390 L-165 -200 Q0 -170 165 -200 L118 -390z" fill="{bottom}" stroke="{dk(bottom)}" stroke-width="6"/>'
    else:
        lower = f'<path d="M-120 -390 L-130 -215 H-20 L0 -260 L20 -215 H130 L120 -390z" fill="{bottom}" stroke="{dk(bottom)}" stroke-width="6"/>'
    torso = f'<path d="M-118 -555 Q0 -590 118 -555 Q138 -460 128 -375 Q0 -350 -128 -375 Q-138 -460 -118 -555z" fill="{top}" stroke="{dk(top)}" stroke-width="6"/>'
    apron = ('<path d="M-80 -520 H80 L95 -250 H-95z" fill="#FFB6C9" stroke="#E08AA3" stroke-width="6"/>' if kind == "uncle" else "")
    cardigan = (f'<path d="M0 -580 L0 -370" stroke="{dk(top)}" stroke-width="6"/><circle cx="0" cy="-500" r="8" fill="#FFFFFF"/><circle cx="0" cy="-440" r="8" fill="#FFFFFF"/>' if kind == "grandma" else "")
    glasses = ('<g fill="none" stroke="#7A5C8A" stroke-width="7"><circle cx="-56" cy="-735" r="44"/><circle cx="56" cy="-735" r="44"/><path d="M-12 -738 h24"/></g>' if kind == "grandma" else "")
    head = (_hair(style, hair, True)
            + f'<ellipse cx="0" cy="-725" rx="178" ry="168" fill="{skin}" stroke="{dk(skin)}" stroke-width="6"/>'
            + f'<ellipse cx="-176" cy="-715" rx="22" ry="34" fill="{skin}" stroke="{dk(skin)}" stroke-width="6"/><ellipse cx="176" cy="-715" rx="22" ry="34" fill="{skin}" stroke="{dk(skin)}" stroke-width="6"/>'
            + _face(mood, mouth) + glasses + _hair(style, hair, False))
    body = legs + shoes + lower + torso + apron + cardigan + _arms(arms, top, skin)
    return body, head


def chibi(x, y, s=1.0, kind="mom", arms="down", mood="happy", arms_b=None, talk=False, flip=False, tops=None, feet=None):
    """A grounded chibi figure about 1000*s tall. Pass the episode's TOPS/FEET lists to frame it."""
    if tops is not None: tops.append(y - 1000 * s - 40)
    if feet is not None: feet.append(y + 20)
    fx = " scale(-1 1)" if flip else ""
    shadow = '<ellipse cx="0" cy="6" rx="190" ry="28" fill="#000" opacity=".14"/>'

    def one(a, mouth=None):
        b, h = _figure(kind, a, mood, mouth)
        return f'<g class="fx-breathe">{b}</g><g class="fx-sway">{h}</g>'
    if arms_b or talk:
        a2 = arms_b or arms
        m2 = "open" if talk else None
        m1 = "closed" if talk and MOODS[mood][2] == "open" else None
        inner = f'<g class="alta">{one(arms, m1)}</g><g class="altb">{one(a2, m2)}</g>'
    else:
        inner = one(arms)
    return f'<g transform="translate({x} {y}) scale({s}){fx}">{shadow}{inner}</g>'
