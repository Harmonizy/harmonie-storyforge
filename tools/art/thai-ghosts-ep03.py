"""thai-ghosts EP3 กล้องในห้องยาย (กระสือ): realistic pixel noir, a wooden house at night, CCTV views, native close-ups."""
import sys
sys.path.insert(0, "tools/art")
from real import *

noir()
OUT = "series/thai-ghosts/art/ep03"
FL = 176


def L(cls="", role="bg"):
    l = Layer(cls); l.role = role; return l


def room(**bed):
    bg = L(); r_room(bg, FL)
    b = L(role="prop"); r_bed(b, 90, FL + 18, w=150, **bed)
    li = L("fx-flicker"); halo(li, 168, 20, 30, "hot", a=.08)
    c = L("nolight"); corners(c)
    return [bg, b, li, c]


def cctv_layer(cls="fx-flicker"):
    l = L(cls + " nolight", "prop"); r_cctv(l); return l


S = {}
zz = L("fx-breathe", "prop"); r_bed(zz, 90, FL + 18, w=150, net=False, sleeper="grandma")
S[1] = scene(*room(net=True), zz, cctv_layer())
bg = L(); r_room(bg, FL); f = L(role="prop"); r_fridge(f, 96, FL + 10)
f2 = L("fx-flicker nolight", "prop"); halo(f2, 92, FL - 40, 22, "ice", a=.18)
fg = L("fx-pulse nolight", "prop"); halo(fg, 96, FL - 30, 34, "ice", a=.14)
S[2] = scene(bg, f, f2, fg)
net = L("fx-sway", "prop"); [net.dot(x, y, "mist", a=.25) for x in range(44, 150) for y in range(96, 170) if (x + y) % 3 == 0 and y > 100 + abs(x - 96) // 6]
S[3] = scene(*room(thorns=True, net=False), net)
out = L(); r_sky(out); r_moon(out, 140, 60, 10); r_treeline(out, 150)
ba = L(role="prop"); r_banana(ba, 50, 182, 1.5); r_banana(ba, 140, 176, 1.2); r_thorns(ba, 40, 186, 100, seed=9, s=2)
mist = L("fx-drift"); [mist.rect(0, 160 + k * 4, GW, 2, "mist", a=.08) for k in range(5)]
sw = L("fx-sway", "prop"); r_banana(sw, 96, 188, .9)
S[4] = scene(out, ba, sw, mist)
bg = L(); r_room(bg, FL); wnd = L("nolight", "prop"); r_window_dawn(wnd, 60, 40); gl = L(role="prop"); r_glass(gl, 110, FL + 2); r_glass(gl, 124, FL + 2)
dust = L("fx-drift nolight", "prop"); [dust.dot(60 + (k * 37) % 60, 60 + (k * 53) % 90, "glow", a=.6) for k in range(18)]
S[5] = scene(bg, wnd, gl, dust)
ph_bg = L(); dgrad(ph_bg, 0, 0, GW, GH, ["void", "night", "void"])
ph = L(role="prop"); bx = r_phone(ph, 90, 30, 110, 150)
mini = L(role="prop"); dgrad(mini, bx[0], bx[1], bx[2], bx[3], ["night", "dkbrown", "night"])
r_bed(mini, 90, bx[1] + 120, w=70, net=False, sleeper="grandma")
cc = L("fx-flicker nolight", "prop"); r_cctv(cc, bx)
S[6] = scene(ph_bg, ph, mini, cc)
def portrait(expr, whisper=False):
    b = L(); dgrad(b, 0, 0, GW, GH, ["void", "night", "plum", "void"])
    pa = L("alta", "sprite"); r_portrait(pa, 90, 116, "grandma", expr, hair="silver", r=34)
    pb = L("altb", "sprite"); r_portrait(pb, 90, 116, "grandma", expr, hair="silver", r=34, whisper=whisper)
    c = L("nolight"); corners(c)
    return [b, group("fx-breathe", pa, pb), cctv_layer(), c]
S[7] = scene(*portrait("fear"))
S[8] = scene(*portrait("sad", whisper=True))
hall = L(); r_room(hall, FL, seed=8); d = L("fx-pulse nolight", "prop"); r_door(d, 90, FL + 6, s=1.45)
S[9] = scene(hall, d, cctv_layer())
sb = L(); dgrad(sb, 0, 0, GW, GH, ["void", "dkred", "void"]); sc = L("fx-scare nolight", "sprite"); r_scare(sc)
S[10] = scene(sb, sc, cctv_layer(""))
bg = L(); r_room(bg, FL); ub = L(role="prop"); r_bed(ub, 90, FL + 18, w=150, net=False)
th = L(role="prop"); r_thorns(th, 70, FL + 28, 40, seed=4, s=2)
S[11] = scene(bg, ub, group("fx-pulse", th))
gw = L("fx-pulse nolight", "prop"); halo(gw, 104, FL - 12, 26, "hot", a=.25)
S[12] = scene(*room(thorns=True), gw)
save(OUT, S)
