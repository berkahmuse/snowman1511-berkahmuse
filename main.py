#!/usr/bin/env python3
"""Snowman lifeguard on his first beach job, bravely pretending not to melt.
Deterministic, programmatic PIL illustration. Writes /output/entry.png (1024x1024).
No external assets, no network, no text."""
import math
import os
from PIL import Image, ImageDraw

S = 3                      # supersample factor
W = 1024 * S
NAVY = (31, 58, 95, 255)
WHITE = (255, 255, 255, 255)
SNOW = (248, 252, 255, 255)
SNOW_SH = (196, 226, 244, 255)
RED = (232, 57, 65, 255)
RED_D = (178, 34, 48, 255)
ORANGE = (245, 124, 32, 255)
BROWN = (110, 72, 40, 255)

img = Image.new("RGBA", (W, W), (135, 206, 250, 255))
d = ImageDraw.Draw(img, "RGBA")


def sc(v):
    return v * S


def box(x0, y0, x1, y1):
    return [sc(x0), sc(y0), sc(x1), sc(y1)]


def ell(x0, y0, x1, y1, fill, outline=None, width=1):
    d.ellipse(box(x0, y0, x1, y1), fill=fill,
              outline=outline, width=max(1, int(sc(width))))


def rrect(x0, y0, x1, y1, r, fill, outline=None, width=1):
    d.rounded_rectangle(box(x0, y0, x1, y1), radius=sc(r), fill=fill,
                        outline=outline, width=max(1, int(sc(width))))


def line(pts, fill, width=1):
    d.line([(sc(x), sc(y)) for x, y in pts], fill=fill,
           width=max(1, int(sc(width))), joint="curve")


def poly(pts, fill, outline=None, width=1):
    p = [(sc(x), sc(y)) for x, y in pts]
    d.polygon(p, fill=fill)
    if outline:
        d.line(p + [p[0]], fill=outline, width=max(1, int(sc(width))), joint="curve")


def arc(x0, y0, x1, y1, a0, a1, fill, width=1):
    d.arc(box(x0, y0, x1, y1), a0, a1, fill=fill, width=max(1, int(sc(width))))


def drop(cx, cy, r, fill=(120, 200, 245, 235)):
    """A teardrop."""
    poly([(cx, cy - r * 1.7), (cx - r * 0.85, cy + r * 0.4),
          (cx + r * 0.85, cy + r * 0.4)], fill)
    ell(cx - r, cy - r * 0.2, cx + r, cy + r * 1.5, fill)
    ell(cx - r * 0.45, cy + r * 0.15, cx - r * 0.05, cy + r * 0.75,
        (255, 255, 255, 190))


# ---------- sky gradient ----------
for y in range(0, 430):
    t = y / 430
    c = (int(96 + 110 * t), int(190 + 55 * t), int(248 + 6 * t), 255)
    d.line([(0, sc(y)), (W, sc(y) + S)], fill=c, width=S + 1)

# sun, top-left, with rays
sx, sy = 138, 128
for i in range(12):
    a = i * math.pi / 6
    line([(sx + 88 * math.cos(a), sy + 88 * math.sin(a)),
          (sx + 122 * math.cos(a), sy + 122 * math.sin(a))],
         (255, 196, 64, 255), 13)
ell(sx - 82, sy - 82, sx + 82, sy + 82, (255, 214, 74, 255), (240, 160, 40, 255), 5)
ell(sx - 58, sy - 62, sx + 20, sy - 6, (255, 236, 150, 160))

# clouds
def cloud(cx, cy, k=1.0):
    for dx, dy, r in [(-70, 8, 42), (-28, -16, 56), (30, -12, 50), (74, 10, 38), (0, 14, 52)]:
        ell(cx + (dx - r) * k, cy + (dy - r * 0.72) * k,
            cx + (dx + r) * k, cy + (dy + r * 0.72) * k, (255, 255, 255, 235))
cloud(812, 108, 1.0)
cloud(430, 78, 0.62)
cloud(958, 238, 0.55)

# seagulls
for gx, gy, k in [(700, 190, 1.0), (782, 238, 0.75), (268, 232, 0.8)]:
    arc(gx - 34 * k, gy - 16 * k, gx, gy + 18 * k, 200, 345, NAVY, 5)
    arc(gx, gy - 16 * k, gx + 34 * k, gy + 18 * k, 195, 340, NAVY, 5)

# ---------- sea ----------
for y in range(408, 648):
    t = (y - 408) / 240
    c = (int(24 + 40 * t), int(150 + 55 * t), int(205 + 30 * t), 255)
    d.line([(0, sc(y)), (W, sc(y) + S)], fill=c, width=S + 1)
# wave foam arcs
for row, (wy, amp, step) in enumerate([(452, 13, 128), (512, 15, 150), (574, 16, 138)]):
    for x in range(-40, 1080, step):
        off = 34 if row % 2 else 0
        arc(x + off, wy - amp, x + off + 92, wy + amp, 180, 360,
            (255, 255, 255, 205), 7)
# sparkles
for x, y in [(120, 492), (880, 470), (760, 548), (180, 590), (930, 600), (70, 545)]:
    line([(x - 16, y), (x + 16, y)], (255, 255, 255, 220), 6)

# ---------- sand ----------
poly([(0, 640), (1024, 612), (1024, 1024), (0, 1024)], (250, 219, 152, 255))
# wet-sand band + shoreline foam
poly([(0, 640), (1024, 612), (1024, 668), (0, 700)], (240, 198, 128, 255))
for x in range(-30, 1080, 118):
    arc(x, 612 + (x % 3) * 4, x + 104, 652 + (x % 3) * 4, 15, 165,
        (255, 255, 255, 235), 10)
# sand speckles (fixed pseudo-random pattern)
for i in range(90):
    x = (i * 173 + 41) % 1000 + 10
    y = 700 + (i * 97 + 13) % 300
    ell(x, y, x + 7, y + 4, (232, 188, 110, 170))

# ---------- lifeguard chair (behind snowman) ----------
# legs (splayed), drawn before body
for (x0, x1) in [(392, 330), (632, 700)]:
    line([(x0, 600), (x1, 912)], NAVY, 44)
    line([(x0, 600), (x1, 912)], WHITE, 32)
# cross braces
line([(362, 760), (668, 700)], (225, 238, 248, 255), 20)
line([(668, 800), (356, 846)], (225, 238, 248, 255), 20)
# ladder rungs centre
for i, y in enumerate([668, 728, 788, 848]):
    wdt = 92 + i * 14
    rrect(512 - wdt, y, 512 + wdt, y + 24, 10, WHITE, NAVY, 4)
# striped canopy roof of the lifeguard tower
for px in (322, 702):
    line([(px, 210), (px, 640)], NAVY, 26)
    line([(px, 210), (px, 640)], WHITE, 17)
for px in (322, 702):
    ell(px-20, 188, px+20, 228, RED, NAVY, 5)
# backrest
rrect(330, 286, 694, 640, 36, (255, 244, 238, 255), NAVY, 6)
for i in range(5):  # red slats
    y = 330 + i * 62
    rrect(356, y, 668, y + 34, 16, RED if i % 2 == 0 else WHITE, None)
# seat platform
rrect(340, 600, 690, 652, 18, RED, NAVY, 6)
rrect(340, 600, 690, 626, 14, (255, 120, 120, 255))

# ---------- rescue buoy hanging on right post ----------
bx, by, br = 724, 520, 92
ell(bx - br, by - br, bx + br, by + br, WHITE, NAVY, 6)
for a0 in (15, 105, 195, 285):   # red segments
    d.pieslice(box(bx - br, by - br, bx + br, by + br), a0, a0 + 55,
               fill=RED, outline=NAVY, width=int(sc(4)))
ell(bx - 46, by - 46, bx + 46, by + 46, (70, 180, 220, 255), NAVY, 6)

# ---------- snowman body (sagging, melting) ----------
# lower body: wide sagging blob spilling over the seat
ell(352, 428, 676, 688, SNOW_SH, NAVY, 6)
ell(360, 434, 660, 664, SNOW)                          # lit mass, shade crescent below
# melt drips hanging off the belly over the seat edge
for cx, ln in [(408, 66), (478, 92), (560, 58), (626, 80)]:
    rrect(cx - 15, 620, cx + 15, 620 + ln, 15, SNOW, NAVY, 4)
    ell(cx - 15, 612 + ln, cx + 15, 644 + ln, SNOW)
# buttons
for cy in (520, 578):
    ell(498, cy - 14, 526, cy + 14, NAVY)
    ell(503, cy - 9, 513, cy + 1, (255, 255, 255, 200))
# red lifeguard sash across body
poly([(404, 478), (444, 458), (632, 606), (596, 632)], RED, NAVY, 4)
ell(520, 528, 566, 574, (255, 214, 74, 255), NAVY, 4)  # badge disc (no symbol)

# ---------- arms (stick) ----------
# left arm raised high, confident wave
line([(392, 500), (286, 392)], BROWN, 17)
for dx, dy in [(-38, -34), (-6, -52), (30, -40)]:
    line([(286, 392), (286 + dx, 392 + dy)], BROWN, 11)
# right arm drooping, melting, dripping
line([(636, 512), (742, 618)], BROWN, 17)
for dx, dy in [(6, 44), (38, 30), (46, -4)]:
    line([(742, 618), (742 + dx, 618 + dy)], BROWN, 11)
drop(770, 706, 15)
drop(728, 664, 11)

# ---------- head (big, expressive, tilted features) ----------
hx, hy, hr = 512, 322, 142
ell(hx - hr, hy - hr, hx + hr, hy + hr, SNOW_SH, NAVY, 6)
ell(hx - hr + 6, hy - hr + 4, hx + hr - 14, hy + hr - 22, SNOW)
ell(hx - 104, hy - 116, hx + 6, hy - 16, (255, 255, 255, 255))
# neck shadow separating head from body
arc(hx - 92, hy + 96, hx + 92, hy + 168, 15, 165, (150, 195, 228, 255), 12)
# melt drips off chin / cheeks
for cx, ln in [(420, 44), (512, 60), (604, 38)]:
    rrect(cx - 12, hy + hr - 26, cx + 12, hy + hr - 26 + ln, 12, SNOW, NAVY, 4)
# rosy cheeks
ell(404, 356, 462, 396, (255, 150, 150, 175))
ell(566, 348, 624, 388, (255, 150, 150, 175))

# red lifeguard cap perched on top, sliding with the melt
d.pieslice(box(408, 150, 640, 300), 180, 360, fill=RED, outline=NAVY, width=int(sc(5)))
ell(560, 196, 700, 232, RED_D, NAVY, 5)          # brim to the right
ell(500, 158, 548, 190, (255, 130, 130, 255))    # cap highlight
# sunglasses slipping diagonally (right side lower)
# left lens higher, right lens dropped -> melting joke
def lens(cx, cy):
    rrect(cx - 56, cy - 40, cx + 56, cy + 42, 34, (28, 34, 48, 255), NAVY, 5)
    line([(cx - 34, cy + 22), (cx + 6, cy - 26)], (170, 220, 250, 230), 13)
    line([(cx + 2, cy + 26), (cx + 34, cy - 14)], (170, 220, 250, 160), 8)
lens(448, 292)
lens(580, 322)
line([(504, 300), (524, 312)], NAVY, 10)               # bridge, slanted
line([(392, 282), (376, 268)], NAVY, 9)                # temple arms
line([(636, 330), (652, 340)], NAVY, 9)
# one worried-but-brave eyebrow peeking above glasses
arc(408, 222, 492, 262, 195, 330, NAVY, 9)

# carrot nose drooping down-right (bent, wilted)
poly([(498, 326), (652, 424), (498, 382)], ORANGE, (190, 84, 20, 255), 4)
line([(552, 362), (540, 388)], (190, 84, 20, 255), 5)
line([(592, 388), (582, 408)], (190, 84, 20, 255), 5)
drop(652, 452, 12)

# confident grin + whistle at mouth corner on lanyard
arc(452, 352, 580, 448, 18, 128, NAVY, 10)
# whistle
wx, wy = 602, 452
rrect(wx - 42, wy - 26, wx + 42, wy + 30, 20, RED, NAVY, 5)
rrect(wx - 88, wy - 12, wx - 38, wy + 10, 8, (255,170,170,255), NAVY, 4)  # mouthpiece
ell(wx - 2, wy - 26, wx + 26, wy + 2, RED_D, NAVY, 4)         # top hole bump
# lanyard down to neck
arc(452, 398, 640, 540, 25, 155, RED_D, 8)
# whistle sound arcs
arc(650, 414, 706, 490, -50, 50, NAVY, 7)

# flying melt/sweat drops around head
drop(348, 238, 15)
drop(678, 222, 17)
drop(706, 318, 12)
drop(330, 352, 11)

# ---------- giant puddle under the chair ----------
ell(196, 866, 838, 992, (96, 190, 238, 255), NAVY, 5)
ell(238, 884, 796, 972, (140, 214, 250, 255))
ell(300, 896, 560, 940, (215, 244, 255, 220))          # sky reflection
# ripples where drips land
for cx, cy, rw in [(408, 922, 62), (560, 940, 78), (690, 918, 52)]:
    arc(cx - rw, cy - rw // 4, cx + rw, cy + rw // 4, 0, 360,
        (255, 255, 255, 220), 6)
    arc(cx - rw // 2, cy - rw // 8, cx + rw // 2, cy + rw // 8, 0, 360,
        (255, 255, 255, 180), 5)
# drip stream from seat to puddle
for cx in (478, 626):
    line([(cx, 716), (cx, 884)], (140, 214, 250, 200), 9)
drop(478, 800, 13)
drop(626, 772, 11)
# little snow lumps floating in puddle
for cx, cy, r in [(330, 946, 26), (716, 952, 20)]:
    ell(cx - r, cy - r * 0.55, cx + r, cy + r * 0.55, SNOW, NAVY, 4)

# chair feet in puddle (redraw tips over water)
ell(300, 896, 372, 926, (140, 214, 250, 160))
ell(656, 896, 728, 926, (140, 214, 250, 160))

# ---------- bucket & spade, starfish, shell ----------
# bucket bottom-left
poly([(96, 830), (196, 830), (182, 934), (110, 934)], RED, NAVY, 5)
rrect(88, 812, 204, 844, 12, RED_D, NAVY, 5)
arc(104, 762, 188, 838, 180, 360, NAVY, 7)             # handle
ell(112, 792, 180, 828, (250, 219, 152, 255))          # sand mound in bucket
# spade leaning on bucket
line([(252, 820), (226, 892)], (46, 160, 90, 255), 15)
arc(228, 798, 278, 842, 180, 360, (46, 160, 90, 255), 12)
poly([(196, 884), (258, 884), (244, 950), (227, 966), (210, 950)], (46, 190, 110, 255), NAVY, 4)
# starfish bottom-right
cx, cy = 902, 934
pts = []
for i in range(10):
    a = -math.pi / 2 + i * math.pi / 5
    r = 54 if i % 2 == 0 else 24
    pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
poly(pts, (250, 150, 80, 255), (190, 96, 40, 255), 4)
ell(cx - 9, cy - 9, cx + 9, cy + 9, (190, 96, 40, 255))
# shell
arc(842, 806, 918, 872, 180, 360, (255, 183, 197, 255), 26)
line([(880, 812), (880, 862)], (220, 120, 150, 255), 6)
line([(856, 824), (866, 862)], (220, 120, 150, 255), 6)
line([(904, 824), (894, 862)], (220, 120, 150, 255), 6)

out = img.convert("RGB").resize((1024, 1024), Image.LANCZOS)
dest = os.environ.get("ENTRY_OUT", "/output/entry.png")
os.makedirs(os.path.dirname(dest) or ".", exist_ok=True)
out.save(dest, format="PNG", optimize=True)
print("wrote", dest, out.size)
