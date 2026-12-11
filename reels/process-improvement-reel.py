#!/usr/bin/env python3
# Process-improvement reel — Zahran brand (قمة النمو)
import math, os, sys, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FD = "/tmp/claude-0/s/887582941666/scratchpad/fonts/"
OUT = "/tmp/claude-0/s/887582941666/scratchpad/reel/out/"
os.makedirs(OUT, exist_ok=True)

S = 2
W, H = 1080, 1920
FPS = 30
DUR = 16.0
NF = int(DUR * FPS)

CREAM = (244, 240, 227); CARD = (255, 253, 248); GREEN = (39, 89, 70)
GREEN2 = (74, 128, 104); GOLD = (181, 143, 57); DARK = (74, 74, 74)
GRAY = (138, 138, 138); BEIGE = (241, 233, 213)
WOOD_TOP = (224, 199, 146); WOOD_SIDE = (163, 127, 66); WOOD_HI = (242, 226, 186)
WOOD_GR = (208, 180, 122); SHADOW = (196, 166, 108)
FIG = (255, 253, 248); FIG_OUT = (172, 160, 140)

# ---------------- helpers ----------------
_fc = {}
def fnt(name, size):
    k = (name, size)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(FD + name, int(size * S))
    return _fc[k]

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(x): x = clamp(x); return x * x * (3 - 2 * x)
def ecubic(x):
    x = clamp(x)
    return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def eback(x):
    x = clamp(x); c1 = 1.70158; c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2

_tc = {}
def timg(txt, fn, size, color, ar=True, track=0):
    key = (txt, fn, size, color, ar, track)
    if key in _tc: return _tc[key]
    f = fnt(fn, size)
    tmp = ImageDraw.Draw(Image.new('RGBA', (4, 4)))
    pad = 12
    if track:
        ws = [tmp.textlength(c, font=f) for c in txt]
        tot = sum(ws) + track * S * (len(txt) - 1)
        asc, desc = f.getmetrics()
        im = Image.new('RGBA', (int(tot) + 2 * pad, asc + desc + 2 * pad), (0, 0, 0, 0))
        d = ImageDraw.Draw(im); x = pad
        for c, w in zip(txt, ws):
            d.text((x, pad), c, font=f, fill=color); x += w + track * S
        res = (im, im.width / 2, pad + (asc + desc) / 2)
    else:
        kw = dict(direction='rtl', language='ar') if ar else {}
        bb = tmp.textbbox((0, 0), txt, font=f, anchor='mm', **kw)
        im = Image.new('RGBA', (bb[2] - bb[0] + 2 * pad, bb[3] - bb[1] + 2 * pad), (0, 0, 0, 0))
        ox, oy = pad - bb[0], pad - bb[1]
        ImageDraw.Draw(im).text((ox, oy), txt, font=f, fill=color, anchor='mm', **kw)
        res = (im, ox, oy)
    _tc[key] = res
    return res

def tw(t): return t[0].width / S

def put(fr, t, x, y, alpha=1.0, scale=1.0):
    im, ox, oy = t
    if alpha <= 0.01: return
    if abs(scale - 1) > 1e-3:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.LANCZOS)
        ox *= scale; oy *= scale
    if alpha < 0.999:
        im = im.copy(); im.putalpha(im.getchannel('A').point(lambda v: int(v * alpha)))
    fr.paste(im, (int(x * S - ox), int(y * S - oy)), im)

def L(d, pts, col, w):
    d.line([(x * S, y * S) for x, y in pts], fill=col, width=max(1, int(w * S)), joint='curve')
def C(d, x, y, r, col, out=None, ow=0):
    d.ellipse([(x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S], fill=col, outline=out, width=int(ow * S))
def E(d, x, y, rx, ry, col, out=None, ow=0):
    d.ellipse([(x - rx) * S, (y - ry) * S, (x + rx) * S, (y + ry) * S], fill=col, outline=out, width=int(ow * S))
def RR(d, x0, y0, x1, y1, r, fill, out=None, ow=0):
    d.rounded_rectangle([x0 * S, y0 * S, x1 * S, y1 * S], radius=r * S, fill=fill, outline=out, width=int(ow * S))
def PG(d, pts, fill, out=None, ow=0):
    d.polygon([(x * S, y * S) for x, y in pts], fill=fill, outline=out, width=int(ow * S))
def cap_line(d, pts, col, w):
    L(d, pts, col, w)
    for (x, y) in (pts[0], pts[-1]): C(d, x, y, w / 2, col)

def panel(w, h, draw_fn):
    """Prerender a centered RGBA panel; draw_fn(d, im) gets 1x coords with origin top-left."""
    im = Image.new('RGBA', (int(w * S), int(h * S)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    draw_fn(d, im)
    return (im, im.width / 2, im.height / 2)

def put_on(im, t, x, y):
    i2, ox, oy = t
    im.alpha_composite(i2, (int(x * S - ox), int(y * S - oy)))

# ---------------- background + chrome ----------------
def make_bg():
    bg = Image.new('RGB', (W * S, H * S), CREAM)
    d = ImageDraw.Draw(bg)
    for i, r in enumerate([260, 380, 500, 620]):
        c = (232, 223, 198) if i % 2 == 0 else (236, 229, 208)
        d.ellipse([(-120 - r) * S, (-120 - r) * S, (-120 + r) * S, (-120 + r) * S], outline=c, width=3 * S)
    for i in range(14):
        x0 = 520 + i * 48
        d.line([(x0 * S, H * S), ((x0 + 420) * S, (H - 420) * S)], fill=(238, 232, 214), width=2 * S)
    return bg

def ig_badge(d, im, x, y):
    C(d, x, y, 23, GREEN, GOLD, 3)
    put_on(im, timg("@", "ARIBLK.TTF", 24, (255, 255, 255), ar=False), x, y - 1)

def make_chrome():
    top = Image.new('RGBA', (W * S, 400 * S), (0, 0, 0, 0))
    a = np.zeros((400 * S, W * S), np.float32)
    ys = np.arange(400 * S) / S
    prof = np.where(ys < 245, 1.0, np.clip(1 - (ys - 245) / 135, 0, 1))
    a[:] = (prof ** 1.3)[:, None]
    arr = np.zeros((400 * S, W * S, 4), np.uint8)
    arr[..., 0], arr[..., 1], arr[..., 2] = CREAM
    arr[..., 3] = (a * 255).astype(np.uint8)
    top = Image.fromarray(arr, 'RGBA')
    d = ImageDraw.Draw(top)
    # logo: two green peaks + rising gold stroke
    cx = 540
    PG(d, [(cx - 72, 112), (cx - 16, 50), (cx + 40, 112)], GREEN2)
    PG(d, [(cx - 32, 112), (cx + 26, 34), (cx + 84, 112)], GREEN)
    L(d, [(cx - 84, 98), (cx + 62, 26)], GOLD, 5)
    PG(d, [(cx + 74, 20), (cx + 52, 22), (cx + 64, 40)], GOLD)
    put_on(top, timg("قمة النمو", "MAJALLAB.TTF", 66, GREEN), cx, 150)
    put_on(top, timg("مختص مالي", "MAJALLAB.TTF", 44, GOLD), cx, 195)
    L(d, [(cx - 40, 224), (cx + 40, 224)], GOLD, 3)

    bh = 260
    arr = np.zeros((bh * S, W * S, 4), np.uint8)
    arr[..., 0], arr[..., 1], arr[..., 2] = CREAM
    ys = np.arange(bh * S) / S
    prof = np.clip((ys - 20) / 110, 0, 1) ** 1.2
    arr[..., 3] = (prof[:, None] * 255).astype(np.uint8)
    bot = Image.fromarray(arr, 'RGBA')
    d = ImageDraw.Draw(bot)
    name = timg("قمة النمو", "MAJALLAB.TTF", 46, GOLD)
    bar = timg("|", "ARIAL.TTF", 30, GRAY, ar=False)
    acc = timg("@Zahranmk", "ARIBLK.TTF", 28, GREEN, ar=False)
    gap = 14
    total = 46 + gap + tw(acc) + gap + tw(bar) + gap + tw(name)
    x = 540 - total / 2; yy = 198
    ig_badge(d, bot, x + 23, yy); x += 46 + gap
    put_on(bot, acc, x + tw(acc) / 2, yy); x += tw(acc) + gap
    put_on(bot, bar, x + tw(bar) / 2, yy); x += tw(bar) + gap
    put_on(bot, name, x + tw(name) / 2, yy + 2)
    return top, bot, H - bh

BG = make_bg()
CH_TOP, CH_BOT, CH_BOT_Y = make_chrome()

# ---------------- world: rising switchback path ----------------
D, R, X0, X1 = 900, 250, 160, 920
RA = (D - R) / 2
def ly(k): return k * D
def landing_wy(k, x):
    f = (x - X0) / (X1 - X0)
    return ly(k) + R * (f if k % 2 == 0 else 1 - f)

def build_path():
    pts = []
    for k in range(-2, 8):
        xa, xb = (X0, X1) if k % 2 == 0 else (X1, X0)
        for i in range(25):
            f = i / 24
            x = xa + (xb - xa) * f
            pts.append((x, landing_wy(k, x)))
        cx = xb; cy = ly(k) + R + RA
        for i in range(1, 30):
            th = -math.pi / 2 + math.pi * i / 30
            ox = math.cos(th) * RA * (1 if k % 2 == 0 else -1)
            pts.append((cx + ox, cy + math.sin(th) * RA))
    return pts
PATH = build_path()

ANCHOR = 1250
T = [0.0, 2.6, 4.8, 7.0, 9.2]
END = 11.4
FX = [470, 650, 300, 640, 300]
CAMS = [landing_wy(k, 540) for k in range(5)]

def camf(t):
    c = CAMS[0]
    for k in range(1, 5):
        c += (CAMS[k] - CAMS[k - 1]) * ecubic((t - T[k]) / 0.75)
    c += 950 * ecubic((t - END) / 1.2)
    return c + 9 * t

def sy(wy, cam): return ANCHOR - (wy - cam)
def gnd(k, x, cam): return sy(landing_wy(k, x), cam)

def draw_path(d, cam):
    pts = [(x, sy(wy, cam)) for x, wy in PATH]
    pts = [p for p in pts if -300 < p[1] < H + 300]
    if len(pts) < 2: return
    L(d, [(x, y + 30) for x, y in pts], WOOD_SIDE, 100)
    L(d, pts, WOOD_TOP, 100)
    L(d, [(x, y - 44) for x, y in pts], WOOD_HI, 5)
    L(d, [(x, y + 8) for x, y in pts], WOOD_GR, 2)
    L(d, [(x, y + 26) for x, y in pts], WOOD_GR, 2)

# ---------------- figure ----------------
STAND = dict(head=(0, -218), neck=(0, -186), hip=(0, -108),
             knee_l=(-11, -54), foot_l=(-19, 0), knee_r=(11, -54), foot_r=(19, 0),
             elb_l=(-24, -146), hand_l=(-28, -104), elb_r=(24, -146), hand_r=(28, -104))

def pose(**kw):
    p = dict(STAND); p.update(kw); return p

def figure(d, fx, fy, J, shadow=True):
    P = lambda k: (fx + J[k][0], fy + J[k][1])
    if shadow:
        E(d, fx, fy + 2, 44, 9, SHADOW)
    segs = [(['hip', 'knee_l', 'foot_l'], 21), (['hip', 'knee_r', 'foot_r'], 21),
            (['neck', 'hip'], 40), (['neck', 'elb_l', 'hand_l'], 15), (['neck', 'elb_r', 'hand_r'], 15)]
    for names, w in segs:
        pts = [P(n) for n in names]
        cap_line(d, pts, FIG_OUT, w + 6)
        cap_line(d, pts, FIG, w)
    hx, hy = P('head')
    C(d, hx, hy, 27, FIG_OUT)
    C(d, hx, hy, 24, FIG)

# ---------------- props ----------------
def rot(cx, cy, pts, a):
    ca, sa = math.cos(a), math.sin(a)
    return [(cx + x * ca - y * sa, cy + x * sa + y * ca) for x, y in pts]

def paper(d, cx, cy, w, h, a):
    PG(d, rot(cx, cy, [(-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2)], a), CARD, GOLD, 2)
    for j in range(3):
        yy = -h / 2 + h * (0.3 + 0.2 * j)
        L(d, rot(cx, cy, [(-w * 0.32, yy), (w * (0.32 if j < 2 else 0.1), yy)], a), (170, 170, 170), 2)

def gear(d, cx, cy, r, n, ang, col):
    pts = []
    for i in range(n * 4):
        a = ang + i * 2 * math.pi / (n * 4)
        rr = r if (i % 4 in (1, 2)) else r * 0.8
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    PG(d, pts, col)
    C(d, cx, cy, r * 0.42, CARD)
    C(d, cx, cy, r * 0.16, col)

def folder(d, x0, y1, w, h, col):
    RR(d, x0, y1 - h - 8, x0 + w * 0.4, y1 - h + 6, 4, col)
    RR(d, x0, y1 - h, x0 + w, y1, 6, col)
    L(d, [(x0 + 12, y1 - h / 2), (x0 + w * 0.5, y1 - h / 2)], BEIGE, 3)

def leaf(d, x, y, a, s, col):
    pts = [(0, 0), (s * 0.5, -s * 0.28), (s, 0), (s * 0.5, s * 0.28)]
    PG(d, rot(x, y, pts, a), col)

# ---------------- stages ----------------
def stage0(fr, d, t, cam):
    fx = FX[0]; fy = gnd(0, fx, cam)
    cx, cy = fx, fy - 150
    papers = []
    for i in range(9):
        a = i * 2 * math.pi / 9 + t * (1.3 if i % 2 else -1.0)
        rx = 170 + 18 * math.sin(i * 1.7); ry = 62
        px = cx + rx * math.cos(a); py = cy + ry * math.sin(a) - 30 * math.sin(t * 2.2 + i)
        papers.append((math.sin(a), px, py, t * 2.4 + i))
    for z, px, py, ra in papers:
        if z < 0: paper(d, px, py, 46, 58, ra)
    # papers lying on the path
    for x, a in ((290, 0.25), (650, -0.35), (720, 0.6)):
        g = gnd(0, x, cam)
        PG(d, rot(x, g + 4, [(-24, -8), (24, -8), (24, 8), (-24, 8)], a), CARD, GOLD, 2)
    sw = 4 * math.sin(t * 9)
    J = pose(head=(sw, -218), neck=(sw * .6, -186),
             elb_l=(-48, -214), hand_l=(-18 + sw, -238), elb_r=(48, -214), hand_r=(18 + sw, -238))
    figure(d, fx, fy, J)
    # stress marks
    for k, a in enumerate((-2.3, -1.57, -0.85)):
        r0 = 44 + 4 * math.sin(t * 10 + k)
        hx, hy = fx + sw, fy - 218
        L(d, [(hx + r0 * math.cos(a), hy + r0 * math.sin(a)),
              (hx + (r0 + 18) * math.cos(a), hy + (r0 + 18) * math.sin(a))], GOLD, 4)
    for z, px, py, ra in papers:
        if z >= 0: paper(d, px, py, 46, 58, ra)

def stage1(fr, d, t, cam):
    k = 1; u = t - T[k]
    bx = 410; g = gnd(k, bx, cam)
    L(d, [(355, g), (385, g - 140)], WOOD_SIDE, 8)
    L(d, [(465, g), (435, g - 140)], WOOD_SIDE, 8)
    RR(d, 285, g - 340, 535, g - 132, 12, CARD, GOLD, 4)
    p = clamp((u - 0.35) / 1.4)
    by = g - 280
    xs = [330, 410, 490]
    for j, x in enumerate(xs):
        s = eback((p * 4 - j * 1.1))
        if s > 0.02:
            RR(d, x - 28 * s, by - 20 * s, x + 28 * s, by + 20 * s, 6, GREEN)
        if j < 2:
            q = clamp(p * 4 - j * 1.1 - 0.7)
            if q > 0:
                L(d, [(x + 30, by), (x + 30 + 20 * q, by)], GOLD, 4)
    q = clamp(p * 4 - 3.2)
    if q > 0:
        L(d, [(490, by + 22), (490, by + 22 + 30 * q)], GOLD, 4)
        s = eback(q)
        dy = g - 196
        PG(d, [(490, dy - 26 * s), (490 + 30 * s, dy), (490, dy + 26 * s), (490 - 30 * s, dy)], GOLD)
    fx = FX[k]; fy = gnd(k, fx, cam)
    wob = 12 * math.sin(t * 7) if 0 < u < 2.2 else 0
    J = pose(elb_l=(-58, -192), hand_l=(-108, -222 + wob), elb_r=(22, -146), hand_r=(26, -104))
    figure(d, fx, fy, J)
    hx, hy = fx - 108, fy - 222 + wob
    L(d, [(hx, hy), (hx - 18, hy - 12)], GOLD, 5)
    # neat folders
    x2 = 800; g2 = gnd(k, x2 + 50, cam)
    for j, col in enumerate((GREEN, GOLD, GREEN2)):
        folder(d, x2, g2 - j * 30, 110, 26, col)

def stage2(fr, d, t, cam):
    k = 2; u = t - T[k]
    xa, xb = 440, 860
    ga, gb = gnd(k, xa, cam), gnd(k, xb, cam)
    ya, yb = ga - 100, gb - 100
    for x in (470, 650, 830):
        gx = gnd(k, x, cam); yy = ya + (yb - ya) * (x - xa) / (xb - xa)
        L(d, [(x, gx), (x, yy)], WOOD_SIDE, 8)
    cap_line(d, [(xa, ya), (xb, yb)], (88, 88, 88), 26)
    for (x, y) in ((xa, ya), (xb, yb)):
        C(d, x, y, 10, GOLD)
    ang = math.atan2(yb - ya, xb - xa)
    for j in range(4):
        s = (t * 0.32 + j / 4) % 1
        x = xa + (xb - xa) * (0.08 + 0.84 * s); y = ya + (yb - ya) * (0.08 + 0.84 * s)
        nx, ny = math.sin(ang) * 30, -math.cos(ang) * 30
        paper(d, x + nx, y + ny, 40, 30, ang)
    g720 = gnd(k, 720, cam)
    r1, r2 = 70, 46
    c1 = (725, g720 - 270)
    c2 = (c1[0] - 98, c1[1] + 52)
    gear(d, c1[0], c1[1], r1, 12, t * 1.4, GREEN)
    gear(d, c2[0], c2[1], r2, 8, -t * 1.4 * r1 / r2 + 0.2, GOLD)
    fx = FX[k]; fy = gnd(k, fx, cam)
    J = pose(elb_r=(38, -136), hand_r=(14, -112), elb_l=(-22, -146), hand_l=(-26, -104),
             head=(3 * math.sin(t * 2), -218))
    figure(d, fx, fy, J)

def stage3(fr, d, t, cam):
    k = 3; u = t - T[k]
    gx = 400; g = gnd(k, gx, cam)
    L(d, [(gx, g), (gx, g - 100)], WOOD_SIDE, 10)
    E(d, gx, g, 34, 7, WOOD_SIDE)
    RR(d, 270, g - 290, 530, g - 96, 18, CARD, GOLD, 3)
    cx, cy, r = gx, g - 165, 98
    box = [(cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S]
    d.arc(box, 180, 238, fill=(206, 200, 186), width=20 * S)
    d.arc(box, 242, 298, fill=GOLD, width=20 * S)
    d.arc(box, 302, 360, fill=GREEN, width=20 * S)
    p = ease((u - 0.35) / 1.4)
    a = math.radians(192 + (338 - 192) * p)
    L(d, [(cx, cy), (cx + 78 * math.cos(a), cy + 78 * math.sin(a))], DARK, 6)
    C(d, cx, cy, 11, DARK)
    val = int(round(45 + (92 - 45) * p))
    put(fr, timg(f"{val}%", "ARIBLK.TTF", 34, GREEN, ar=False), cx, g - 125)
    fx = FX[k]; fy = gnd(k, fx, cam)
    J = dict(head=(-16, -184), neck=(-10, -154), hip=(4, -80),
             knee_l=(-36, -46), foot_l=(-40, 0), knee_r=(16, -4), foot_r=(52, -2),
             elb_l=(-48, -150), hand_l=(-88, -172), elb_r=(-20, -104), hand_r=(-34, -56))
    figure(d, fx, fy, J)
    mx, my = fx - 88 - 30, fy - 172 - 12
    L(d, [(fx - 88, fy - 172), (mx + 14, my + 10)], DARK, 7)
    C(d, mx, my, 26, (232, 240, 236), GOLD, 5)

def stage4(fr, d, t, cam):
    k = 4; u = t - T[k]
    hs = [70, 112, 160, 224]
    xs = [500, 590, 680, 770]
    tops = []
    for j, (x, h) in enumerate(zip(xs, hs)):
        gr = ease((u - 0.3 - j * 0.15) / 0.6)
        g = gnd(k, x, cam)
        hh = h * gr
        tops.append((x, g - hh))
        if hh > 2:
            RR(d, x - 29, g - hh, x + 29, g + 8, 6, GREEN)
            RR(d, x - 29, g - hh, x + 29, g - hh + 9, 4, GOLD)
    q = ease((u - 1.05) / 0.6)
    if q > 0:
        pts = [(x - 10, y - 46) for x, y in tops]
        pts = [(450, gnd(k, 450, cam) - 50)] + pts + [(840, tops[-1][1] - 110)]
        segs = len(pts) - 1
        upto = q * segs
        drawn = [pts[0]]
        for i in range(segs):
            if upto >= i + 1: drawn.append(pts[i + 1])
            elif upto > i:
                f = upto - i
                drawn.append((pts[i][0] + (pts[i + 1][0] - pts[i][0]) * f, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * f))
                break
        L(d, drawn, GOLD, 7)
        if q >= 1:
            ex, ey = pts[-1]; a = math.atan2(ey - pts[-2][1], ex - pts[-2][0])
            PG(d, rot(ex, ey, [(14, 0), (-14, -13), (-14, 13)], a), GOLD)
    pg = ease((u - 1.25) / 0.8)
    if pg > 0:
        x, y = tops[-1]
        st = 76 * pg
        L(d, [(x, y), (x + 4, y - st)], GREEN2, 6)
        if pg > .4: leaf(d, x + 2, y - st * 0.55, -0.6, 38 * ease((pg - .4) / .6), GREEN2)
        if pg > .6: leaf(d, x + 2, y - st * 0.8, math.pi + 0.6, 34 * ease((pg - .6) / .4), (96, 150, 110))
    # coin stack
    cx = 420; g = gnd(k, cx, cam)
    for j in range(4):
        E(d, cx, g - 6 - j * 11, 24, 9, GOLD, (150, 115, 40), 2)
    fx = FX[k]; fy = gnd(k, fx, cam) - 4
    J = dict(head=(10, -132), neck=(6, -102), hip=(0, -24),
             knee_l=(-52, -40), foot_l=(-64, 6), knee_r=(-44, -34), foot_r=(-54, 10),
             elb_l=(-14, -64), hand_l=(-42, -46), elb_r=(30, -64), hand_r=(40, -26))
    figure(d, fx, fy, J)

STAGES = [stage0, stage1, stage2, stage3, stage4]
AR = ["هِيَ فَوْضَى", "ثُمَّ تَوْثِيقٌ", "ثُمَّ أَتْمَتَةٌ", "ثُمَّ قِيَاسٌ", "فَنُمُوٌّ"]
EN = ["IT STARTS WITH CHAOS", "THEN DOCUMENTATION", "THEN AUTOMATION", "THEN MEASUREMENT", "THEN GROWTH"]

def label_alpha(k, t):
    a = 1.0 if k == 0 else ease((t - (T[k] + 0.4)) / 0.45)
    if k < 4:
        a *= 1 - 0.5 * ease((t - T[k + 1] - 0.3) / 0.5)
    return a

# ---------------- fixed panels ----------------
def _hook(d, im):
    RR(d, 6, 6, 914, 196, 26, GREEN, GOLD, 4)
    put_on(im, timg("لماذا تتعب شركتك رغم كثرة العمل؟", "MAJALLAB.TTF", 74, (255, 255, 255)), 460, 78)
    put_on(im, timg("الطريق إلى النمو يبدأ من هنا", "MAJALLAB.TTF", 54, BEIGE), 460, 148)
HOOK = panel(920, 202, _hook)

def _smart(d, im):
    RR(d, 6, 6, 734, 170, 26, GREEN, GOLD, 4)
    put_on(im, timg("بل اعمل أذكى", "MAJALLAB.TTF", 124, (255, 255, 255)), 370, 84)
SMART = panel(740, 176, _smart)

def _q(d, im):
    RR(d, 4, 4, 856, 316, 26, CARD, GOLD, 3)
    put_on(im, timg("في أي مرحلة عملك الآن؟", "MAJALLAB.TTF", 92, GREEN), 430, 86)
    put_on(im, timg("فوضى  •  توثيق  •  أتمتة  •  قياس  •  نمو", "MAJALLAB.TTF", 56, GOLD), 430, 168)
    RR(d, 230, 214, 630, 280, 33, BEIGE)
    put_on(im, timg("اكتبها في التعليقات", "MAJALLAB.TTF", 54, GREEN), 430, 246)
QCARD = panel(860, 320, _q)

FALL = [(((i * 137) % 980) + 50, (i * 211) % 700, 0.6 + (i * 53 % 100) / 120, i % 3) for i in range(16)]

def render(fi):
    t = fi / FPS
    fr = BG.copy()
    d = ImageDraw.Draw(fr)
    cam = camf(t)
    draw_path(d, cam)
    for k in range(5):
        g = gnd(k, 540, cam)
        if -450 < g < H + 350:
            STAGES[k](fr, d, t, cam)
    for k in range(5):
        a = label_alpha(k, t)
        if a > 0.01:
            wy = CAMS[k] + 565
            y = sy(wy, cam) + 26 * (1 - (1.0 if k == 0 else ease((t - T[k] - 0.4) / 0.45)))
            if -100 < y < H:
                put(fr, timg(AR[k], "MAJALLAB.TTF", 150 if k < 4 else 170, GREEN), 540, y, a)
                put(fr, timg(EN[k], "ARIALBD.TTF", 26, GOLD, ar=False, track=5), 540, y + 92, a)
    if t > END:
        fa = ease((t - END) / 1.0) * 0.95
        fr = Image.blend(fr, BG, fa)
        d = ImageDraw.Draw(fr)
        fall_a = ease((t - 11.9) / 0.6)
        if fall_a > 0:
            for x0, y0, sp, kind in FALL:
                y = (y0 + (t - 11.9) * 260 * sp) % 1500 + 260
                if kind == 0:
                    gear(d, x0, y, 16, 8, t * 2 * sp, (214, 190, 130))
                else:
                    E(d, x0, y, 13, 13 * abs(math.cos(t * 3 * sp + x0)) + 2, (222, 196, 128))
        a = ease((t - 11.9) / 0.5)
        put(fr, timg("2027", "ARIBLK.TTF", 230, GOLD, ar=False), 540, 690, a, 0.86 + 0.14 * eback((t - 11.9) / 0.6))
        a = ease((t - 12.45) / 0.45)
        put(fr, timg("لا تعمل أكثر..", "MAJALLAB.TTF", 140, GREEN), 540, 930 + 24 * (1 - a), a)
        a = ease((t - 12.9) / 0.45)
        put(fr, SMART, 540, 1100 + 30 * (1 - a), a)
        a = ease((t - 13.8) / 0.5)
        put(fr, QCARD, 540, 1460 + 40 * (1 - a), a)
    if t < 2.6:
        put(fr, HOOK, 540, 372, 1 - ease((t - 2.15) / 0.45))
    fr.paste(CH_TOP, (0, 0), CH_TOP)
    fr.paste(CH_BOT, (0, CH_BOT_Y * S), CH_BOT)
    return fr.reduce(2)

SCENES = [0, 2.6, 4.8, 7.0, 9.2, 11.4, 13.8, 16.0]

def render_scene(i):
    f0, f1 = int(round(SCENES[i] * FPS)), int(round(SCENES[i + 1] * FPS))
    path = f"{OUT}scene_{i}.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264",
                          "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", path],
                         stdin=subprocess.PIPE)
    for fi in range(f0, f1):
        p.stdin.write(render(fi).tobytes())
    p.stdin.close(); p.wait()
    return path

# ---------------- audio ----------------
def make_audio(path):
    sr = 44100; n = int(DUR * sr); a = np.zeros(n)
    tt = np.arange(n) / sr
    def tone(t0, freqs, amp, dec):
        i0 = int(t0 * sr); m = n - i0; x = np.arange(m) / sr
        env = np.minimum(x / 0.015, 1) * np.exp(-x / dec)
        s = sum(np.sin(2 * np.pi * f * x) + 0.25 * np.sin(4 * np.pi * f * x) for f in freqs) / len(freqs)
        a[i0:] += amp * env * s
    def whoosh(t0, dur, amp):
        i0 = int(t0 * sr); m = int(dur * sr)
        rng = np.random.default_rng(int(t0 * 100))
        nz = rng.standard_normal(m)
        k = 60; nz = np.convolve(nz, np.ones(k) / k, mode='same')
        x = np.linspace(0, 1, m); env = np.sin(np.pi * x) ** 2
        a[i0:i0 + m] += amp * 6 * nz * env
    for k, tk in enumerate(T[1:]):
        whoosh(tk - 0.1, 0.8, 0.05)
        tone(tk + 0.4, [523.25 * (2 ** (k * 2 / 12))], 0.11, 0.55)
    tone(8.45, [783.99, 1046.5], 0.08, 0.5)
    whoosh(END - 0.1, 1.1, 0.05)
    tone(11.95, [392.0, 523.25, 659.25], 0.14, 1.4)
    tone(13.85, [659.25, 880.0], 0.09, 0.8)
    a = np.clip(a, -1, 1)
    pcm = (a * 32767).astype(np.int16)
    st = np.stack([pcm, pcm], 1).tobytes()
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr); w.writeframes(st)

if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "full"
    if mode == "preview":
        ts = [float(x) for x in sys.argv[2].split(",")]
        ims = [render(int(t * FPS)) for t in ts]
        sc = 0.3
        tw_, th_ = int(W * sc), int(H * sc)
        sheet = Image.new('RGB', (tw_ * len(ims), th_), (255, 255, 255))
        for i, im in enumerate(ims):
            sheet.paste(im.resize((tw_, th_), Image.LANCZOS), (i * tw_, 0))
        sheet.save(OUT + "preview.png")
        for i, im in enumerate(ims):
            im.save(OUT + f"frame_{ts[i]:.1f}.png")
    else:
        from multiprocessing import Pool
        with Pool(4) as pool:
            paths = pool.map(render_scene, range(len(SCENES) - 1))
        with open(OUT + "list.txt", "w") as f:
            for p in paths: f.write(f"file '{p}'\n")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", OUT + "list.txt",
                        "-c", "copy", OUT + "video.mp4"], check=True)
        make_audio(OUT + "audio.wav")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", OUT + "video.mp4", "-i", OUT + "audio.wav",
                        "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", OUT + "final.mp4"], check=True)
        print("done", OUT + "final.mp4")
