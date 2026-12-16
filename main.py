#!/usr/bin/env python3
"""Snowman lifeguard, first day on the beach. Pure stdlib rasterizer + PNG."""
import math
import os
import struct
import zlib

S = 2                      # supersample factor
W = H = 1024
DW = W * S
buf = bytearray(DW * DW * 3)


def mix(a, b, t):
    if t < 0.0:
        t = 0.0
    elif t > 1.0:
        t = 1.0
    return (int(a[0] + (b[0] - a[0]) * t),
            int(a[1] + (b[1] - a[1]) * t),
            int(a[2] + (b[2] - a[2]) * t))


def span(y, x0, x1, col):
    if y < 0 or y >= DW:
        return
    if x0 < 0:
        x0 = 0
    if x1 >= DW:
        x1 = DW - 1
    if x1 < x0:
        return
    i = (y * DW + x0) * 3
    n = x1 - x0 + 1
    buf[i:i + n * 3] = bytes(col) * n


def blend_px(x, y, col, a):
    if a <= 0.0 or x < 0 or y < 0 or x >= DW or y >= DW:
        return
    if a > 1.0:
        a = 1.0
    i = (y * DW + x) * 3
    ia = 1.0 - a
    buf[i] = int(buf[i] * ia + col[0] * a)
    buf[i + 1] = int(buf[i + 1] * ia + col[1] * a)
    buf[i + 2] = int(buf[i + 2] * ia + col[2] * a)


def rect(x, y, w, h, col, col2=None):
    x0, y0 = int(x * S), int(y * S)
    x1, y1 = int((x + w) * S) - 1, int((y + h) * S) - 1
    for yy in range(y0, y1 + 1):
        c = mix(col, col2, (yy - y0) / max(1, y1 - y0)) if col2 else col
        span(yy, x0, x1, c)


def ellipse(cx, cy, rx, ry, col, col2=None):
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    y0, y1 = int(cy - ry), int(cy + ry)
    for yy in range(y0, y1 + 1):
        t = (yy - cy) / ry
        if t < -1.0 or t > 1.0:
            continue
        dx = rx * math.sqrt(max(0.0, 1.0 - t * t))
        c = mix(col, col2, (t + 1.0) * 0.5) if col2 else col
        span(yy, int(cx - dx), int(cx + dx), c)


def poly(pts, col, col2=None):
    p = [(x * S, y * S) for x, y in pts]
    ys = [q[1] for q in p]
    y0, y1 = int(min(ys)), int(max(ys))
    n = len(p)
    for yy in range(y0, y1 + 1):
        yv = yy + 0.5
        xs = []
        for i in range(n):
            ax, ay = p[i]
            bx, by = p[(i + 1) % n]
            if (ay <= yv < by) or (by <= yv < ay):
                xs.append(ax + (yv - ay) * (bx - ax) / (by - ay))
        if len(xs) < 2:
            continue
        xs.sort()
        c = mix(col, col2, (yy - y0) / max(1, y1 - y0)) if col2 else col
        for i in range(0, len(xs) - 1, 2):
            span(yy, int(xs[i]), int(xs[i + 1]), c)


def line(x1, y1, x2, y2, w, col):
    x1, y1, x2, y2, w = x1 * S, y1 * S, x2 * S, y2 * S, w * S
    r = w * 0.5
    bx0, bx1 = int(min(x1, x2) - r - 1), int(max(x1, x2) + r + 1)
    by0, by1 = int(min(y1, y2) - r - 1), int(max(y1, y2) + r + 1)
    dx, dy = x2 - x1, y2 - y1
    L2 = dx * dx + dy * dy or 1.0
    for yy in range(by0, by1 + 1):
        for xx in range(bx0, bx1 + 1):
            t = ((xx - x1) * dx + (yy - y1) * dy) / L2
            t = 0.0 if t < 0.0 else (1.0 if t > 1.0 else t)
            px, py = x1 + t * dx - xx, y1 + t * dy - yy
            d2 = px * px + py * py
            rr = r + 0.5
            if d2 > rr * rr:
                continue
            a = rr - math.sqrt(d2)
            if a > 0.0:
                blend_px(xx, yy, col, a)


def polyline(pts, w, col):
    for i in range(len(pts) - 1):
        line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], w, col)


def bez(p0, p1, p2, w, col, steps=26):
    prev = p0
    for i in range(1, steps + 1):
        t = i / steps
        u = 1.0 - t
        q = (u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0],
             u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1])
        line(prev[0], prev[1], q[0], q[1], w, col)
        prev = q


def ring(cx, cy, rx, ry, w, col_fn, a0=-math.pi, a1=math.pi):
    """Elliptical ring; col_fn(angle)->colour or None to skip."""
    cx, cy, rx, ry, w = cx * S, cy * S, rx * S, ry * S, w * S
    pad = w * 0.5 + 2
    bx0, bx1 = int(cx - rx - pad), int(cx + rx + pad)
    by0, by1 = int(cy - ry - pad), int(cy + ry + pad)
    for yy in range(by0, by1 + 1):
        for xx in range(bx0, bx1 + 1):
            nx, ny = (xx - cx) / rx, (yy - cy) / ry
            q = math.sqrt(nx * nx + ny * ny)
            if q < 0.001:
                continue
            grad = math.sqrt((nx / (rx * q)) ** 2 + (ny / (ry * q)) ** 2)
            d = abs(q - 1.0) / grad if grad > 0 else 999.0
            a = w * 0.5 + 0.5 - d
            if a <= 0.0:
                continue
            ang = math.atan2(ny, nx)
            if ang < a0 or ang > a1:
                continue
            col = col_fn(ang)
            if col is not None:
                blend_px(xx, yy, col, a)


def dot(cx, cy, r, col, col2=None):
    ellipse(cx, cy, r, r, col, col2)


# ---------------------------------------------------------------- palette
INK = (43, 52, 66)
SKY_T, SKY_B = (46, 169, 214), (190, 238, 245)
SEA_T, SEA_B = (18, 138, 168), (64, 196, 196)
SAND_T, SAND_B = (252, 226, 160), (238, 190, 112)
SNOW_T, SNOW_B = (255, 255, 255), (196, 224, 240)
RED, RED_D = (226, 44, 48), (168, 26, 36)
WOOD, WOOD_D = (170, 116, 72), (122, 78, 46)
CREAM = (255, 248, 232)


def draw():
    # ---- sky
    rect(0, 0, W, 452, SKY_T, SKY_B)
    # sun, top right, with blunt rays
    sx, sy = 862, 128
    for k in range(12):
        a = k * math.pi / 6.0 + 0.26
        line(sx + 96 * math.cos(a), sy + 96 * math.sin(a),
             sx + 132 * math.cos(a), sy + 132 * math.sin(a), 13, (255, 196, 64))
    dot(sx, sy, 88, (255, 214, 74), (255, 176, 48))
    dot(sx, sy, 70, (255, 226, 110), (255, 198, 66))
    # heat wiggles dropping from the sun toward the snowman
    for hx in (730, 782, 834):
        pts = [(hx + 10 * math.sin((yy - 210) / 28.0), yy) for yy in range(222, 300, 15)]
        polyline(pts, 6, (255, 170, 70))
    # clouds
    for cx, cy, sc in ((150, 108, 1.0), (430, 74, 0.72), (640, 150, 0.55)):
        for ox, oy, rx, ry in ((-70, 14, 72, 34), (0, -12, 84, 44), (74, 16, 66, 32), (0, 22, 96, 30)):
            ellipse(cx + ox * sc, cy + oy * sc, rx * sc, ry * sc, (255, 255, 255))
        ellipse(cx, cy + 30 * sc, 92 * sc, 22 * sc, (214, 240, 248))
    # gulls
    for gx, gy, gs in ((300, 196, 1.0), (392, 238, 0.7), (96, 268, 0.8)):
        bez((gx - 30 * gs, gy), (gx - 12 * gs, gy - 16 * gs), (gx, gy), 6, (52, 84, 104))
        bez((gx, gy), (gx + 12 * gs, gy - 16 * gs), (gx + 30 * gs, gy), 6, (52, 84, 104))

    # ---- sea
    rect(0, 438, W, 212, SEA_T, SEA_B)
    rect(0, 438, W, 7, (226, 250, 248))
    # sun glitter on water
    for i in range(46):
        gx = 700 + (i * 67) % 300
        gy = 462 + (i * 41) % 168
        gw = 16 + (i * 13) % 34
        line(gx, gy, gx + gw, gy, 5, (255, 236, 160))
    for i in range(30):
        gx = (i * 173) % 980 + 10
        gy = 466 + (i * 57) % 170
        line(gx, gy, gx + 26 + (i * 11) % 30, gy, 5, (168, 232, 232))
    # distant sailboat
    poly([(398, 500), (398, 446), (436, 500)], (255, 255, 255))
    poly([(390, 500), (390, 460), (366, 500)], (255, 214, 120))
    poly([(358, 504), (444, 504), (428, 524), (372, 524)], RED)

    # ---- sand with a curved shoreline
    shore = [(0, 648)]
    for x in range(0, 1025, 64):
        shore.append((x, 648 - 26 * math.sin(x / 1024.0 * math.pi) + 8 * math.sin(x / 90.0)))
    shore += [(1024, 648), (1024, 1024), (0, 1024)]
    poly(shore, SAND_T, SAND_B)
    # foam scallops along the shore
    for x in range(24, 1024, 76):
        y = 646 - 26 * math.sin(x / 1024.0 * math.pi) + 8 * math.sin(x / 90.0)
        ellipse(x, y, 44, 13, (255, 255, 255))
        ellipse(x + 34, y + 16, 30, 9, (240, 252, 250))
    # sand speckles
    for i in range(260):
        x = (i * 389 + 53) % 1000 + 12
        y = 700 + (i * 211) % 306
        dot(x, y, 2.6, (222, 172, 96) if i % 3 else (255, 240, 196))

    # ---- lifeguard tower (left, behind hero)
    tx = 196
    # legs + cross braces
    for (x1, y1, x2, y2) in ((tx - 118, 884, tx - 70, 566), (tx + 118, 884, tx + 70, 566),
                              (tx - 104, 884, tx + 62, 640), (tx + 104, 884, tx - 62, 640)):
        line(x1, y1, x2, y2, 17, WOOD_D)
        line(x1, y1, x2, y2, 11, WOOD)
    # ramp with rungs
    poly([(tx + 112, 580), (tx + 250, 896), (tx + 208, 896), (tx + 70, 600)], WOOD)
    for i in range(7):
        t = i / 6.0
        rx0 = tx + 92 + 138 * t
        ry0 = 604 + 272 * t
        line(rx0 - 16, ry0, rx0 + 20, ry0 - 8, 7, WOOD_D)
    # hut
    rect(tx - 108, 392, 216, 176, CREAM, (240, 226, 198))
    for i in range(4):  # red stripes
        rect(tx - 108 + i * 56, 392, 27, 176, RED, RED_D)
    # window opening over stripes
    rect(tx - 58, 424, 116, 92, (38, 84, 108), (86, 160, 186))
    line(tx, 424, tx, 516, 7, CREAM)
    rect(tx - 66, 416, 132, 10, WOOD_D)
    rect(tx - 66, 514, 132, 10, WOOD_D)
    # platform + rails
    rect(tx - 132, 560, 264, 20, WOOD, WOOD_D)
    for rx0 in range(tx - 124, tx + 125, 36):
        line(rx0, 560, rx0, 522, 8, WOOD_D)
    line(tx - 128, 524, tx + 128, 524, 9, WOOD)
    # roof
    poly([(tx - 142, 404), (tx, 302), (tx + 142, 404)], RED, RED_D)
    poly([(tx - 108, 404), (tx, 330), (tx + 108, 404)], (198, 36, 44))
    # flag (plain, no text)
    line(tx, 310, tx, 238, 8, WOOD_D)
    poly([(tx, 240), (tx + 76, 258), (tx, 282)], RED)
    # spare lifebuoy hanging on the hut
    ring(tx - 132, 486, 40, 40, 22,
         lambda a: RED if int((a + math.pi) / (math.pi / 2)) % 2 == 0 else (255, 255, 255))
    ring(tx - 132, 486, 51, 51, 4, lambda a: (150, 60, 60))
    ring(tx - 132, 486, 29, 29, 4, lambda a: (150, 60, 60))

    # ---- palm, right edge, leaning in (its shade misses the hero)
    bez((1018, 1010), (1002, 720), (952, 472), 26, (146, 102, 62))
    bez((1018, 1010), (1002, 720), (952, 472), 15, (178, 132, 84))
    for ang, ln in ((-2.95, 148), (-2.4, 206), (-1.8, 210), (-1.2, 188), (-0.6, 164)):
        ex = 952 + ln * math.cos(ang)
        ey = 472 + ln * math.sin(ang) * 0.6 + 74
        mx = 952 + ln * 0.55 * math.cos(ang)
        my = 472 + ln * 0.55 * math.sin(ang) * 0.6 - 40
        bez((952, 472), (mx, my), (ex, ey), 16, (34, 150, 84))
        bez((952, 472), (mx, my), (ex, ey), 7, (66, 184, 104))
    dot(936, 492, 19, (120, 84, 48))
    dot(970, 500, 17, (140, 100, 56))

    # ---- hero shadow + melt puddle
    ellipse(628, 952, 300, 62, (226, 176, 104))
    ellipse(618, 944, 272, 56, (168, 222, 240), (116, 196, 228))
    ellipse(560, 930, 150, 30, (214, 244, 252))
    for px, py, pr in ((392, 936, 44), (852, 928, 52), (782, 972, 66), (470, 976, 58)):
        ellipse(px, py, pr, pr * 0.32, (150, 214, 236))
        ellipse(px - pr * 0.25, py - 5, pr * 0.45, pr * 0.14, (226, 248, 254))

    # ---- stick arms (behind body): left raised "STOP", right pointing
    arm = (96, 62, 38)
    polyline([(486, 618), (382, 540), (330, 428)], 17, arm)          # left upper
    for fx, fy in ((300, 372), (330, 360), (360, 376)):               # twig fingers
        line(330, 428, fx, fy, 11, arm)
    polyline([(726, 622), (842, 668), (928, 640)], 17, arm)          # right, pointing
    for fx, fy in ((968, 612), (976, 644), (962, 676)):
        line(928, 640, fx, fy, 11, arm)

    # ---- snowman body: three sagging tiers, leaning a touch
    ellipse(612, 826, 228, 158, SNOW_T, SNOW_B)                      # base
    ring(612, 826, 228, 158, 5, lambda a: (150, 190, 214))
    ellipse(604, 636, 172, 152, SNOW_T, SNOW_B)                      # belly
    ring(604, 636, 172, 152, 5, lambda a: (150, 190, 214))
    # glossy melt sheen + drips on the belly
    for dx, dy, dl in ((478, 700, 64), (712, 676, 84), (648, 748, 52)):
        bez((dx, dy), (dx - 6, dy + dl * 0.6), (dx, dy + dl), 15, (206, 234, 248))
        dot(dx, dy + dl + 8, 11, (190, 226, 246))
    # coal buttons, the lowest one sliding off in the melt
    dot(604, 706, 14, INK)
    dot(644, 758, 13, INK)
    bez((612, 720), (632, 740), (642, 748), 6, (170, 210, 232))

    # ---- lifebuoy worn round the waist, tilted, half-slipping
    def buoy_col(a):
        seg = int((a + math.pi) / (math.pi / 4.0))
        return RED if seg % 2 == 0 else (255, 255, 255)
    ring(606, 726, 202, 84, 46, buoy_col, -0.55, math.pi + 0.55)
    ring(606, 726, 225, 107, 5, lambda a: (150, 60, 60), -0.48, math.pi + 0.48)
    ring(606, 726, 179, 61, 5, lambda a: (170, 120, 120), -0.4, math.pi + 0.4)

    # ---- head
    ellipse(616, 446, 136, 126, SNOW_T, SNOW_B)
    ring(616, 446, 136, 126, 5, lambda a: (150, 190, 214))
    ellipse(562, 398, 46, 62, (255, 255, 255))
    # chin drip + flying sweat
    bez((676, 548), (684, 584), (676, 612), 13, (206, 234, 248))
    dot(676, 624, 10, (190, 226, 246))
    for dx, dy in ((452, 392), (428, 452), (788, 384), (806, 452)):
        dot(dx, dy, 9, (120, 205, 240))
        poly([(dx - 8, dy - 4), (dx + 8, dy - 4), (dx, dy - 24)], (120, 205, 240))
    # red lifeguard cap with a big brim shading nothing useful
    ellipse(616, 352, 122, 66, RED, RED_D)
    ellipse(622, 388, 152, 24, RED, RED_D)
    ellipse(616, 334, 72, 11, (255, 255, 255))

    # stern brows, eyes glancing sideways at the sea
    line(520, 424, 584, 444, 15, INK)
    line(712, 424, 650, 444, 15, INK)
    dot(554, 466, 15, INK)
    dot(680, 466, 15, INK)
    dot(549, 460, 5, (255, 255, 255))
    dot(675, 460, 5, (255, 255, 255))
    # rosy, overheating cheeks
    ellipse(508, 516, 28, 18, (255, 158, 150))
    ellipse(694, 548, 24, 14, (255, 158, 150))
    # drooping carrot nose with a sunscreen stripe
    poly([(606, 478), (792, 548), (612, 526)], (244, 122, 32), (214, 88, 22))
    ellipse(610, 502, 13, 25, (244, 122, 32))
    line(678, 494, 682, 528, 9, (196, 78, 20))
    line(726, 512, 728, 540, 8, (196, 78, 20))
    line(644, 486, 648, 522, 14, (255, 255, 255))
    # small, determined, slightly wobbly mouth
    pts = [(552, 546), (574, 556), (596, 550), (618, 558), (640, 548)]
    polyline(pts, 8, INK)

    # whistle on a lanyard, ready for action
    polyline([(542, 562), (604, 634), (666, 562)], 7, RED_D)
    ellipse(604, 650, 32, 23, (250, 196, 52), (226, 156, 30))
    rect(626, 636, 32, 13, (250, 196, 52))
    dot(596, 646, 8, (146, 96, 20))

    # ---- foreground props
    # bucket of ice cubes, already soup
    poly([(316, 884), (428, 884), (412, 986), (332, 986)], (52, 140, 200), (34, 104, 164))
    ellipse(372, 884, 56, 15, (190, 232, 248))
    for ix, iy, ir in ((342, 876, 17), (378, 866, 20), (408, 878, 15)):
        poly([(ix - ir, iy), (ix, iy - ir), (ix + ir, iy), (ix, iy + ir * 0.6)],
             (232, 250, 255))
    bez((322, 890), (372, 822), (422, 890), 8, (34, 104, 164))
    # beach ball
    dot(902, 918, 58, (255, 255, 255))
    ring(902, 918, 58, 58, 4, lambda a: (170, 170, 180))
    for a0, col in ((-2.6, RED), (-0.5, (52, 140, 220)), (1.6, (250, 196, 52))):
        ring(902, 918, 40, 40, 34, lambda a, c=col: c, a0, a0 + 1.15)
    dot(902, 918, 13, (255, 255, 255))
    # starfish + shells
    cx0, cy0 = 150, 958
    for k in range(5):
        a = -math.pi / 2 + k * 2 * math.pi / 5
        line(cx0, cy0, cx0 + 44 * math.cos(a), cy0 + 44 * math.sin(a), 24, (246, 140, 70))
    dot(cx0, cy0, 17, (250, 162, 92))
    for shx, shy in ((238, 1002), (520, 1006), (700, 1010)):
        ellipse(shx, shy, 22, 13, (255, 214, 206))
        line(shx - 14, shy + 4, shx + 14, shy + 4, 4, (232, 160, 150))
    # crab fanning the hero with a leaf, bottom right of the puddle
    ellipse(836, 992, 40, 26, (232, 84, 52), (196, 56, 38))
    dot(820, 962, 9, (255, 255, 255))
    dot(852, 962, 9, (255, 255, 255))
    dot(820, 964, 4.5, INK)
    dot(852, 964, 4.5, INK)
    dot(782, 966, 21, (232, 84, 52))
    dot(892, 970, 19, (232, 84, 52))
    for lx in (806, 836, 866):
        line(lx, 1010, lx - 14, 1024, 8, (196, 56, 38))
    bez((782, 952), (752, 926), (736, 934), 8, (196, 56, 38))
    poly([(706, 904), (736, 922), (730, 956), (700, 940)], (232, 250, 255))
    polyline([(706, 904), (736, 922), (730, 956), (700, 940), (706, 904)], 4, (150, 205, 232))
    line(706, 904, 718, 930, 4, (190, 230, 248))


def main():
    draw()
    # 2x2 box downsample
    raw = bytearray()
    src = buf
    stride = DW * 3
    for y in range(H):
        raw.append(0)
        r0 = (2 * y) * stride
        r1 = r0 + stride
        row = bytearray(W * 3)
        j = 0
        for x in range(W):
            i = r0 + x * 6
            k = r1 + x * 6
            row[j] = (src[i] + src[i + 3] + src[k] + src[k + 3]) >> 2
            row[j + 1] = (src[i + 1] + src[i + 4] + src[k + 1] + src[k + 4]) >> 2
            row[j + 2] = (src[i + 2] + src[i + 5] + src[k + 2] + src[k + 5]) >> 2
            j += 3
        raw += row

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 6)) +
           chunk(b"IEND", b""))
    out = os.environ.get("ENTRY_OUT") or "/output/entry.png"
    folder = os.path.dirname(out)
    if folder:
        try:
            os.makedirs(folder, exist_ok=True)
        except OSError:
            pass
    with open(out, "wb") as f:
        f.write(png)


if __name__ == "__main__":
    main()
