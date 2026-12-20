"""World's Worst Guard Dog: The Snack Heist.

A proud guard dog, standing on its hind legs, lifts a tiny raccoon up to a
cookie jar on the kitchen counter. Drawn with a tiny pure-Python software
rasterizer (2x supersampled) and written out as PNG with zlib + struct.
No text anywhere. Fully deterministic.
"""

import math
import os
import struct
import zlib

W = H = 1024
SS = 2                      # supersampling factor
CW = W * SS                 # internal canvas size
OW = 5                      # default ink outline width (1024 units)


def hexc(s):
    return bytes(int(s[i:i + 2], 16) for i in (1, 3, 5))


# ---------------------------------------------------------------- palette
INK = hexc("#2a2230")
WALL = hexc("#f7eed8")
FLOOR = hexc("#ecdab4")
FLOOR_SH = hexc("#dcc393")
BASEBOARD = hexc("#e6d2a6")
TOP = hexc("#4f9fa3")
CAB = hexc("#f3c98f")
CAB_D = hexc("#e6b376")
GLASS = hexc("#d6eff1")
GLASS_IN = hexc("#b5dce2")
WHITE = hexc("#ffffff")
LID = hexc("#d9573f")
LID_D = hexc("#b04230")
COOKIE = hexc("#d99a4e")
COOKIE_L = hexc("#e9b56c")
CHIP = hexc("#5a3420")
FUR = hexc("#e9a654")
FUR_D = hexc("#cf8b3c")
CREAM = hexc("#fbe5bd")
EAR = hexc("#a9622c")
TONGUE = hexc("#f17a8c")
MOUTH = hexc("#7a2638")
BLUSH = hexc("#f4a68f")
NAVY = hexc("#26386b")
NAVY_D = hexc("#1b2850")
NAVY_L = hexc("#3b5296")
GOLD = hexc("#f6c533")
RAC = hexc("#8f94a1")
RAC_L = hexc("#dfe1e6")
RAC_D = hexc("#3b3a45")
HEART = hexc("#f2647a")


# ---------------------------------------------------------------- raster
class Canvas:
    def __init__(self, bg):
        self.rows = [bytearray(bg * CW) for _ in range(CW)]

    def span(self, y, x0, x1, col, a=1.0):
        if y < 0 or y >= CW:
            return
        if x0 < 0:
            x0 = 0
        if x1 > CW:
            x1 = CW
        if x1 <= x0:
            return
        row = self.rows[y]
        if a >= 1.0:
            row[x0 * 3:x1 * 3] = col * (x1 - x0)
            return
        b = 1.0 - a
        r, g, bl = col[0] * a, col[1] * a, col[2] * a
        for i in range(x0 * 3, x1 * 3, 3):
            row[i] = int(row[i] * b + r + 0.5)
            row[i + 1] = int(row[i + 1] * b + g + 0.5)
            row[i + 2] = int(row[i + 2] * b + bl + 0.5)

    def downsample(self):
        out = []
        rows = self.rows
        for y in range(H):
            r0 = rows[2 * y]
            r1 = rows[2 * y + 1]
            o = bytearray(W * 3)
            for c in range(3):
                o[c::3] = bytes(
                    (p + q + s + t + 2) >> 2
                    for p, q, s, t in zip(r0[c::6], r0[c + 3::6],
                                          r1[c::6], r1[c + 3::6]))
            out.append(bytes(o))
        return out


CV = None


def fill_poly(pts, col, a=1.0):
    """Even-odd scanline fill of a polygon given in 1024-space."""
    P = [(x * SS, y * SS) for x, y in pts]
    edges = []
    n = len(P)
    for i in range(n):
        ax, ay = P[i]
        bx, by = P[(i + 1) % n]
        if ay == by:
            continue
        if ay > by:
            ax, ay, bx, by = bx, by, ax, ay
        edges.append((ay, by, ax, (bx - ax) / (by - ay)))
    if not edges:
        return
    y0 = max(0, int(math.floor(min(e[0] for e in edges))))
    y1 = min(CW - 1, int(math.ceil(max(e[1] for e in edges))))
    for y in range(y0, y1 + 1):
        yc = y + 0.5
        xs = sorted(ax + (yc - ay) * k for ay, by, ax, k in edges
                    if ay <= yc < by)
        for i in range(0, len(xs) - 1, 2):
            CV.span(y, int(round(xs[i])), int(round(xs[i + 1])), col, a)


def disc(cx, cy, r, col, a=1.0):
    cx, cy, r = cx * SS, cy * SS, r * SS
    for y in range(int(cy - r) - 1, int(cy + r) + 2):
        dy = y + 0.5 - cy
        if abs(dy) >= r:
            continue
        h = math.sqrt(r * r - dy * dy)
        CV.span(y, int(round(cx - h)), int(round(cx + h)), col, a)


def ellipse_pts(cx, cy, rx, ry, rot=0.0, n=96):
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        x, y = rx * math.cos(t), ry * math.sin(t)
        pts.append((cx + x * c - y * s, cy + x * s + y * c))
    return pts


def arc_pts(cx, cy, rx, ry, a0, a1, n=32):
    pts = []
    for i in range(n + 1):
        t = math.radians(a0 + (a1 - a0) * i / n)
        pts.append((cx + rx * math.cos(t), cy + ry * math.sin(t)))
    return pts


def rrect_pts(x0, y0, x1, y1, r, n=8):
    pts = []
    for cx, cy, a0 in ((x1 - r, y0 + r, 270), (x1 - r, y1 - r, 0),
                       (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for i in range(n + 1):
            t = math.radians(a0 + 90 * i / n)
            pts.append((cx + r * math.cos(t), cy + r * math.sin(t)))
    return pts


def capsule_pts(p, q, r, n=16):
    ang = math.atan2(q[1] - p[1], q[0] - p[0])
    pts = []
    for i in range(n + 1):
        t = ang + math.pi / 2 + math.pi * i / n
        pts.append((p[0] + r * math.cos(t), p[1] + r * math.sin(t)))
    for i in range(n + 1):
        t = ang - math.pi / 2 + math.pi * i / n
        pts.append((q[0] + r * math.cos(t), q[1] + r * math.sin(t)))
    return pts


def bezier(p0, p1, p2, p3, n=40):
    pts = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        pts.append((u ** 3 * p0[0] + 3 * u * u * t * p1[0]
                    + 3 * u * t * t * p2[0] + t ** 3 * p3[0],
                    u ** 3 * p0[1] + 3 * u * u * t * p1[1]
                    + 3 * u * t * t * p2[1] + t ** 3 * p3[1]))
    return pts


def star_pts(cx, cy, R, r, rot=-90.0):
    pts = []
    for i in range(10):
        rad = R if i % 2 == 0 else r
        t = math.radians(rot + 36 * i)
        pts.append((cx + rad * math.cos(t), cy + rad * math.sin(t)))
    return pts


def heart_pts(cx, cy, s, n=60):
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        x = 16 * math.sin(t) ** 3
        y = -(13 * math.cos(t) - 5 * math.cos(2 * t)
              - 2 * math.cos(3 * t) - math.cos(4 * t))
        pts.append((cx + x * s, cy + y * s))
    return pts


def quad(p, q, r):
    """Quad around segment p-q with half-width r."""
    dx, dy = q[0] - p[0], q[1] - p[1]
    d = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / d * r, dx / d * r
    return [(p[0] + nx, p[1] + ny), (q[0] + nx, q[1] + ny),
            (q[0] - nx, q[1] - ny), (p[0] - nx, p[1] - ny)]


def stroke(pts, w, col, closed=False):
    """Thick polyline with round joins and caps."""
    r = w / 2.0
    seq = list(pts) + ([pts[0]] if closed else [])
    for i in range(len(seq) - 1):
        fill_poly(quad(seq[i], seq[i + 1], r), col)
    for p in seq:
        disc(p[0], p[1], r, col)


def taper(pts, w0, w1, col):
    n = len(pts) - 1
    for i in range(n):
        w = w0 + (w1 - w0) * i / n
        fill_poly(quad(pts[i], pts[i + 1], w / 2), col)
        disc(pts[i][0], pts[i][1], w / 2, col)
    disc(pts[-1][0], pts[-1][1], w1 / 2, col)


def taper_pts(pts, w0, w1):
    """Outline polygon of a tapered stroke (for single-pass alpha fills)."""
    n = len(pts) - 1
    left, right = [], []
    for i, p in enumerate(pts):
        a = pts[max(i - 1, 0)]
        b = pts[min(i + 1, n)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        d = math.hypot(dx, dy) or 1.0
        r = (w0 + (w1 - w0) * i / n) / 2
        left.append((p[0] - dy / d * r, p[1] + dx / d * r))
        right.append((p[0] + dy / d * r, p[1] - dx / d * r))
    return left + right[::-1]


def ink(pts, ow=OW):
    fill_poly(pts, INK)
    stroke(pts, 2 * ow, INK, closed=True)


def part(pts, col, ow=OW):
    ink(pts, ow)
    fill_poly(pts, col)


def group(items, ow=OW):
    """Several shapes sharing one outer ink silhouette."""
    for pts, _ in items:
        ink(pts, ow)
    for pts, col in items:
        fill_poly(pts, col)


def frame(ox, oy, deg):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))

    def f(u, v):
        return (ox + u * c - v * s, oy + u * s + v * c)
    return f


def T(f, pts):
    return [f(u, v) for u, v in pts]


# ---------------------------------------------------------------- props
CHIPS = ((-0.35, -0.3, 0.16), (0.3, -0.38, 0.13), (0.05, 0.05, 0.15),
         (-0.42, 0.3, 0.12), (0.4, 0.25, 0.14), (0.0, 0.55, 0.11))


def cookie(cx, cy, r, rot=0.0, ow=OW):
    part(ellipse_pts(cx, cy, r, r * 0.96, rot, 64), COOKIE, ow)
    fill_poly(ellipse_pts(cx - r * 0.12, cy - r * 0.14, r * 0.62,
                          r * 0.5, rot, 40), COOKIE_L)
    c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    for u, v, k in CHIPS:
        x, y = u * r, v * r
        fill_poly(ellipse_pts(cx + x * c - y * s, cy + x * s + y * c,
                              k * r, k * r * 0.8, rot + 20, 16), CHIP)


def background():
    fill_poly([(0, 790), (W, 790), (W, H), (0, H)], FLOOR)
    fill_poly([(0, 776), (W, 776), (W, 790), (0, 790)], BASEBOARD)
    fill_poly(ellipse_pts(330, 935, 200, 26), FLOOR_SH)


def counter():
    part([(600, 362), (1040, 362), (1040, 800), (600, 800)], CAB)
    for x0, x1 in ((630, 802), (826, 1004)):
        part(rrect_pts(x0, 392, x1, 762, 12), CAB_D, 4)
        part(rrect_pts(x0 + 18, 410, x1 - 18, 744, 8), CAB, 3)
    part(ellipse_pts(786, 578, 9, 9), GOLD, 4)
    part(ellipse_pts(842, 578, 9, 9), GOLD, 4)
    part(rrect_pts(584, 330, 1044, 366, 10), TOP)


JAR_BODY = rrect_pts(665, 150, 875, 332, 42)
JAR_NECK = [(692, 118), (848, 118), (848, 165), (692, 165)]
RIM = (770, 118, 84, 17)


def jar_back():
    group([(JAR_BODY, GLASS), (JAR_NECK, GLASS)], 6)
    for cx, cy, r, rot in ((705, 298, 30, 10), (768, 302, 31, -15),
                           (833, 297, 30, 30), (735, 252, 30, 40),
                           (800, 256, 31, 0), (848, 230, 24, 15),
                           (770, 212, 28, 60)):
        cookie(cx, cy, r, rot, 3)
    part(ellipse_pts(*RIM), GLASS_IN, 6)


def jar_front():
    # translucent glass over everything inside, then the front lip
    fill_poly(JAR_BODY, GLASS, 0.28)
    fill_poly([(692, 122), (848, 122), (848, 160), (692, 160)], GLASS, 0.28)
    lip = arc_pts(RIM[0], RIM[1], RIM[2], RIM[3], 0, 180, 40)
    stroke(lip, 12, INK)
    stroke(lip, 4, GLASS)
    fill_poly(rrect_pts(682, 182, 697, 302, 7), WHITE, 0.75)
    fill_poly(rrect_pts(705, 182, 712, 232, 3), WHITE, 0.75)
    # lid knocked off, leaning on its edge
    part(ellipse_pts(950, 284, 22, 50, 22), LID, 5)
    fill_poly(ellipse_pts(946, 283, 12, 39, 22), LID_D)
    part(ellipse_pts(925, 274, 8, 13, 22), LID, 4)


# ---------------------------------------------------------------- dog
HEAD = (235, 500)
HEAD_ROT = -35


def dog_tail_and_legs():
    # ghost tail at the other end of the wag + sweeping motion arcs
    base = (215, 775)
    ghost = bezier(base, (140, 792), (80, 792), (40, 742), 30)
    fill_poly(taper_pts(ghost, 42, 20), FUR_D, 0.35)
    disc(ghost[-1][0], ghost[-1][1], 10, FUR_D, 0.35)
    for r, a0, a1 in ((160, 200, 222), (190, 197, 224), (220, 201, 219)):
        stroke(arc_pts(base[0], base[1], r, r, a0, a1, 16), 7, INK)
    tail = bezier(base, (140, 780), (80, 720), (86, 632), 30)
    taper(tail, 42 + 2 * OW, 20 + 2 * OW, INK)
    taper(tail, 42, 20, FUR)
    # hind legs, torso, chest share one silhouette
    torso = ellipse_pts(320, 725, 112, 150, 12)
    group([
        (ellipse_pts(222, 926, 64, 25), FUR),
        (ellipse_pts(424, 930, 60, 24), FUR),
        (ellipse_pts(250, 845, 70, 64, -10), FUR),
        (ellipse_pts(390, 852, 62, 58, 10), FUR),
        (torso, FUR),
    ])
    fill_poly(ellipse_pts(342, 735, 64, 112, 12), CREAM)
    # thigh creases and toes
    stroke(arc_pts(250, 845, 70, 64, 150, 250, 16), 5, INK)
    stroke(arc_pts(390, 852, 62, 58, 290, 390, 16), 5, INK)
    for x in (200, 224, 248):
        stroke([(x, 916), (x - 2, 940)], 4, INK)
    for x in (404, 428, 452):
        stroke([(x, 920), (x + 2, 944)], 4, INK)


FAR_SH, FAR_PAW = (385, 600), (495, 395)
NEAR_SH, NEAR_PAW = (440, 628), (566, 402)


def dog_arm(sh, paw, col):
    group([(capsule_pts(sh, paw, 29), col),
           (ellipse_pts(paw[0], paw[1], 35, 28, -10), col)])
    for dx in (-12, 0, 12):
        stroke([(paw[0] + dx, paw[1] + 6), (paw[0] + dx * 1.1, paw[1] + 22)],
               4, INK)


def dog_head():
    f = frame(HEAD[0], HEAD[1], HEAD_ROT)

    def E(u, v, rx, ry, rot=0.0, n=72):
        return T(f, ellipse_pts(u, v, rx, ry, rot, n))

    # floppy ear flying back
    part(E(-98, 22, 38, 74, 35), EAR)
    # cranium + snout + lower jaw as one silhouette
    group([(E(0, 0, 112, 112), FUR),
           (E(104, 10, 84, 48, -4), CREAM),
           (E(100, 98, 64, 26, -8), CREAM)])
    # big open grin
    mouth = T(f, [(46, 44), (176, 28), (162, 74), (118, 100), (64, 92)])
    part(mouth, MOUTH, 4)
    fill_poly(T(f, [(146, 36), (160, 33), (154, 52)]), WHITE)
    # tongue lolling out
    part(E(118, 104, 25, 44, -14), TONGUE, 4)
    stroke(T(f, [(119, 80), (121, 122)]), 4, INK)
    # nose
    part(E(186, -2, 22, 17, -5), INK, 2)
    fill_poly(E(180, -9, 7, 4), WHITE)
    # loose cheek and blush
    stroke(T(f, arc_pts(30, 30, 46, 34, 20, 150, 20)), 5, INK)
    fill_poly(E(28, 46, 24, 12), BLUSH)
    # smug squinted eyes + raised brows
    stroke(T(f, arc_pts(28, -28, 22, 16, 195, 345, 20)), 9, INK)
    stroke(T(f, arc_pts(100, -40, 16, 12, 195, 345, 16)), 8, INK)
    # guard cap, a bit crooked
    g = frame(*f(-18, -86), HEAD_ROT - 10)
    crown = arc_pts(0, 0, 92, 72, 180, 360, 40) + arc_pts(0, -2, 92, 16,
                                                          0, 180, 30)[1:-1]
    part(T(g, crown), NAVY, 6)
    stroke(T(g, arc_pts(0, -10, 90, 14, 15, 165, 24)), 14, NAVY_L)
    part(T(g, [(46, -6), (148, 2), (162, 14), (150, 24), (48, 14)]), NAVY_D, 6)
    part(T(g, ellipse_pts(0, -70, 8, 8)), NAVY_D, 4)
    part(T(g, star_pts(8, -38, 22, 10, -90 + HEAD_ROT - 10)), GOLD, 4)


def dog():
    dog_tail_and_legs()
    dog_arm(FAR_SH, FAR_PAW, FUR_D)
    dog_head()
    dog_arm(NEAR_SH, NEAR_PAW, FUR)


# ---------------------------------------------------------------- raccoon
def raccoon_back():
    # striped tail curling left
    tail = bezier((510, 320), (440, 360), (380, 305), (418, 262), 36)
    taper(tail, 40 + 2 * OW, 30 + 2 * OW, INK)
    n = len(tail) - 1
    for i in range(n):
        band = (i * 6) // n
        col = RAC_D if band % 2 == 1 or i > n - 5 else RAC
        w = 40 - 10 * i / n
        fill_poly(quad(tail[i], tail[i + 1], w / 2), col)
        disc(tail[i + 1][0], tail[i + 1][1], w / 2, col)
    # legs and body
    for p, q in (((515, 338), (503, 362)), ((550, 342), (555, 366))):
        part(capsule_pts(p, q, 9), RAC, 4)
    part(ellipse_pts(502, 368, 17, 8), RAC_D, 4)
    part(ellipse_pts(556, 372, 17, 8), RAC_D, 4)
    part(ellipse_pts(535, 295, 44, 62, 20), RAC)
    fill_poly(ellipse_pts(540, 305, 24, 40, 20), RAC_L)
    # arm reaching deep into the jar
    arm = bezier((596, 262), (648, 140), (706, 76), (748, 200), 30)
    taper(arm, 24 + 2 * OW, 22 + 2 * OW, INK)
    taper(arm, 24, 22, RAC)
    part(ellipse_pts(750, 208, 17, 14, 20), RAC_D, 4)


def raccoon_front():
    # giant cookie held up, bigger than the face
    cookie(430, 160, 68, 15)
    part(capsule_pts((530, 262), (480, 214), 10), RAC, 4)
    part(ellipse_pts(477, 212, 14, 12), RAC_D, 4)
    # head with stuffed cheeks
    group([(ellipse_pts(527, 140, 16, 22, -30), RAC),
           (ellipse_pts(603, 140, 16, 22, 30), RAC),
           (ellipse_pts(565, 180, 50, 48), RAC),
           (ellipse_pts(521, 209, 38, 32, -10), RAC_L),
           (ellipse_pts(609, 209, 38, 32, 10), RAC_L)])
    fill_poly(ellipse_pts(528, 142, 8, 12, -30), RAC_D)
    fill_poly(ellipse_pts(602, 142, 8, 12, 30), RAC_D)
    fill_poly(ellipse_pts(565, 160, 38, 14), RAC_L)
    for pts in (ellipse_pts(545, 182, 22, 14, 15),
                ellipse_pts(585, 182, 22, 14, -15),
                ellipse_pts(565, 184, 14, 9)):
        fill_poly(pts, RAC_D)
    stroke(arc_pts(545, 186, 10, 8, 200, 340, 12), 5, RAC_L)
    stroke(arc_pts(585, 186, 10, 8, 200, 340, 12), 5, RAC_L)
    fill_poly(ellipse_pts(565, 207, 20, 15), RAC_L)
    part(ellipse_pts(565, 198, 8, 6), INK, 2)
    stroke([(553, 214), (559, 218), (565, 214), (571, 218), (577, 214)],
           3, INK)
    stroke(arc_pts(517, 207, 26, 21, 195, 250, 10), 5, WHITE)
    stroke(arc_pts(613, 207, 26, 21, 290, 345, 10), 5, WHITE)
    # cheek squeeze marks
    stroke(arc_pts(521, 209, 52, 44, 160, 200, 8), 4, INK)
    stroke(arc_pts(609, 209, 52, 44, -20, 20, 8), 4, INK)
    # crumb poking out of the mouth corner
    part(ellipse_pts(583, 220, 7, 6), COOKIE, 3)


# ---------------------------------------------------------------- effects
def effects():
    for cx, cy, r, rot in ((630, 455, 28, 20), (598, 585, 22, -30),
                           (660, 705, 18, 50)):
        cookie(cx, cy, r, rot, 4)
        for dx in (-r * 0.5, r * 0.4):
            stroke([(cx + dx, cy - r - 30), (cx + dx, cy - r - 12)], 4, INK)
    for x, y, r in ((600, 245, 4), (607, 268, 5), (598, 292, 3),
                    (648, 520, 4), (612, 640, 4)):
        part(ellipse_pts(x, y, r, r, 0, 16), COOKIE, 2)
    part(heart_pts(118, 330, 1.7), HEART, 4)
    part(star_pts(215, 318, 24, 11, -80), GOLD, 4)


# ---------------------------------------------------------------- output
def write_png(path, rows):
    raw = b"".join(b"\x00" + r for r in rows)

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(png)


def main():
    global CV
    CV = Canvas(WALL)
    background()
    counter()
    jar_back()
    dog()
    raccoon_back()
    jar_front()
    raccoon_front()
    effects()
    write_png(os.environ.get("OUTPUT_PATH") or "/output/entry.png",
              CV.downsample())


if __name__ == "__main__":
    main()
