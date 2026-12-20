#!/usr/bin/env python3
"""Santa's Reindeer Caught Napping on the Job -- one wordless PNG.

A big reindeer sleeps curled on the snow, head pillowed on a wrapped
present, bell collar askew, chest strap buckled only at the top with
its loose end dangling unbuckled, and slack reins drooping across the
snow to the loaded sleigh. Santa stands by the sleigh, arms crossed,
one boot tapping, staring at the culprit. A tipped-over alarm clock
in the foreground says he snoozed the biggest night of the year.
No words, no letters, no numerals anywhere.

Deterministic, stdlib only: a small scanline rasteriser renders the
scene at 2x supersample and a zlib PNG writer emits the result.
No network, no random, no clock, no model call.
"""

import math
import os
import struct
import sys
import zlib

W = H = 1024
SS = 2
SW, SH = W * SS, H * SS

INK = (38, 30, 52)
SKY_TOP = (14, 22, 58)
SKY_BOT = (44, 82, 122)
MOON = (252, 240, 196)
STAR = (255, 246, 205)
PINE = (18, 58, 66)
PINE_DARK = (12, 42, 52)
SNOW = (236, 243, 252)
SNOW_SHADE = (196, 216, 240)
SNOW_DEEP = (168, 196, 230)
GLOW = (255, 214, 140)
DEER = (176, 116, 72)
DEER_DARK = (140, 86, 50)
DEER_LIGHT = (216, 164, 112)
CREAM = (250, 232, 200)
ANTLER = (222, 192, 146)
NOSE = (224, 48, 56)
NOSE_HI = (255, 150, 140)
RED = (206, 44, 52)
RED_DARK = (160, 30, 42)
GOLD = (250, 192, 66)
GOLD_DARK = (214, 148, 36)
TEAL = (34, 140, 140)
GREEN = (46, 138, 84)
SKIN = (250, 204, 168)
WHITE = (255, 252, 246)
BUBBLE = (186, 222, 250)
BROWN = (110, 72, 44)

buf = bytearray(SW * SH * 3)


def _row_span(y, x0, x1, color):
    if y < 0 or y >= SH:
        return
    x0 = max(0, x0)
    x1 = min(SW - 1, x1)
    if x1 < x0:
        return
    base = (y * SW + x0) * 3
    n = x1 - x0 + 1
    buf[base:base + n * 3] = bytes(color) * n


def poly(points, color):
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    y0 = max(0, int(math.floor(min(ys))))
    y1 = min(SH - 1, int(math.ceil(max(ys))))
    n = len(pts)
    for y in range(y0, y1 + 1):
        yc = y + 0.5
        xs = []
        for i in range(n):
            x1, yy1 = pts[i]
            x2, yy2 = pts[(i + 1) % n]
            if (yy1 <= yc < yy2) or (yy2 <= yc < yy1):
                xs.append(x1 + (yc - yy1) * (x2 - x1) / (yy2 - yy1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _row_span(y, int(math.ceil(xs[i])), int(math.floor(xs[i + 1])), color)


def ellipse(cx, cy, rx, ry, color, rot=0.0):
    pts = []
    cr, sr = math.cos(rot), math.sin(rot)
    for i in range(56):
        a = 2 * math.pi * i / 56
        ex, ey = rx * math.cos(a), ry * math.sin(a)
        pts.append((cx + ex * cr - ey * sr, cy + ex * sr + ey * cr))
    poly(pts, color)


def blob(cx, cy, rx, ry, color, rot=0.0, outline=5.0):
    ellipse(cx, cy, rx + outline, ry + outline, INK, rot)
    ellipse(cx, cy, rx, ry, color, rot)


def circle(cx, cy, r, color):
    ellipse(cx, cy, r, r, color)


def ring(cx, cy, r, width, color):
    steps = 40
    for i in range(steps):
        a = 2 * math.pi * i / steps
        circle(cx + r * math.cos(a), cy + r * math.sin(a), width / 2, color)


def line(p1, p2, width, color):
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    length = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / length * width / 2, dx / length * width / 2
    poly([(p1[0] + nx, p1[1] + ny), (p1[0] - nx, p1[1] - ny),
          (p2[0] - nx, p2[1] - ny), (p2[0] + nx, p2[1] + ny)], color)
    circle(p1[0], p1[1], width / 2, color)
    circle(p2[0], p2[1], width / 2, color)


def polyline(points, width, color):
    for a, b in zip(points, points[1:]):
        line(a, b, width, color)


def arc(cx, cy, rx, ry, a0, a1, width, color):
    steps = max(8, int(abs(a1 - a0) * 28))
    prev = None
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev is not None:
            line(prev, p, width, color)
        prev = p


def rrect(x, y, w, h, r, color):
    poly([(x + r, y), (x + w - r, y), (x + w, y + r), (x + w, y + h - r),
          (x + w - r, y + h), (x + r, y + h), (x, y + h - r), (x, y + r)], color)


def rrect_o(x, y, w, h, r, color, outline=5.0):
    rrect(x - outline, y - outline, w + 2 * outline, h + 2 * outline,
          r + outline, INK)
    rrect(x, y, w, h, r, color)


def pine(x, base, h, color):
    w = h * 0.34
    poly([(x, base - h), (x - w * 0.55, base - h * 0.55),
          (x - w * 0.3, base - h * 0.55), (x - w * 0.8, base - h * 0.22),
          (x - w * 0.42, base - h * 0.22), (x - w, base),
          (x + w, base), (x + w * 0.42, base - h * 0.22),
          (x + w * 0.8, base - h * 0.22), (x + w * 0.3, base - h * 0.55),
          (x + w * 0.55, base - h * 0.55)], color)
    ellipse(x, base - h + 6, 16, 9, SNOW)


def sky_and_ground():
    for y in range(H):
        t = min(1.0, y / 760)
        c = tuple(int(SKY_TOP[i] + (SKY_BOT[i] - SKY_TOP[i]) * t)
                  for i in range(3))
        _row_span(y * SS, 0, SW - 1, c)
        _row_span(y * SS + 1, 0, SW - 1, c)
    # stars: fixed scatter from a simple deterministic formula
    for i in range(90):
        x = (i * 173 + 61) % 1000 + 12
        y = (i * 97 + 29) % 430 + 24
        r = 2.2 if i % 5 else 3.6
        circle(x, y, r, STAR)
        if i % 9 == 0:
            line((x - 9, y), (x + 9, y), 2.4, STAR)
            line((x, y - 9), (x, y + 9), 2.4, STAR)
    # crescent moon, top right
    pts = []
    for i in range(33):
        a = math.radians(-115 + 230 * i / 32)
        pts.append((898 + 64 * math.cos(a), 138 + 64 * math.sin(a)))
    for i in range(33):
        a = math.radians(115 - 230 * i / 32)
        pts.append((872 + 52 * math.cos(a), 138 + 52 * math.sin(a)))
    poly(pts, MOON)
    # distant pines on the horizon
    for x, h in [(36, 300), (104, 220), (952, 280), (1010, 340), (640, 150)]:
        pine(x, 742, h, PINE_DARK if x % 2 else PINE)
    # warm glow behind the scene, stepped so the edge stays soft
    for rx, ry, c in [(500, 268, (40, 66, 104)), (452, 238, (52, 78, 116)),
                      (404, 208, (66, 92, 128))]:
        ellipse(520, 648, rx, ry, c)
    # snow ground
    pts = [(-20, 760), (180, 716), (430, 700), (700, 716), (1044, 756),
           (1044, 1044), (-20, 1044)]
    poly(pts, SNOW)
    ellipse(240, 940, 300, 60, SNOW_SHADE)
    ellipse(830, 905, 280, 52, SNOW_SHADE)
    ellipse(560, 1010, 420, 58, SNOW_DEEP)
    # sleigh tracks curving in from the right
    for i in range(7):
        x = 980 - i * 52
        y = 852 + int(26 * math.sin(i * 0.9))
        ellipse(x, y, 20, 6, SNOW_DEEP)
        ellipse(x, y + 34, 20, 6, SNOW_DEEP)


def sleigh_and_santa():
    # gift sack behind Santa
    blob(902, 560, 92, 104, GREEN, rot=0.15)
    rrect_o(838, 430, 74, 74, 8, TEAL)
    line((875, 430), (875, 504), 12, GOLD)
    line((838, 467), (912, 467), 12, GOLD)
    rrect_o(908, 452, 62, 62, 8, RED)
    line((939, 452), (939, 514), 10, CREAM)
    line((908, 483), (970, 483), 10, CREAM)
    # sleigh body
    body = [(716, 612), (760, 566), (958, 566), (986, 600), (962, 690),
            (800, 716), (728, 686)]
    poly([(x, y + 7) for x, y in body], INK)
    poly(body, RED)
    polyline([(730, 626), (800, 650), (958, 632)], 10, GOLD)
    # curled front + runners
    arc(716, 600, 34, 34, math.radians(80), math.radians(330), 13, GOLD)
    polyline([(700, 756), (800, 772), (958, 758)], 11, GOLD_DARK)
    arc(700, 728, 30, 28, math.radians(90), math.radians(300), 11, GOLD_DARK)
    line((770, 706), (780, 762), 10, GOLD_DARK)
    line((920, 692), (928, 756), 10, GOLD_DARK)
    # lantern hanging at the sleigh front: the warm light source
    line((716, 566), (688, 592), 6, INK)
    circle(688, 622, 40, GLOW)
    rrect_o(674, 598, 28, 44, 8, GOLD_DARK)
    circle(688, 620, 12, (255, 240, 190))
    # Santa: coat, belt, beard, hat, crossed arms, tapping boot
    poly([(726, 724), (742, 520), (806, 520), (824, 724)], INK)
    poly([(732, 718), (747, 528), (801, 528), (818, 718)], RED)
    line((740, 640), (812, 640), 26, INK)          # belt
    rrect(762, 626, 28, 28, 4, GOLD)               # buckle
    line((776, 528), (776, 718), 14, WHITE)        # coat trim
    blob(776, 492, 52, 58, WHITE)                  # beard
    blob(776, 448, 42, 40, SKIN)                   # face
    ellipse(776, 508, 34, 30, WHITE)               # beard front
    circle(758, 452, 6, INK)                       # eyes, glaring left
    circle(786, 452, 6, INK)
    line((744, 436), (768, 444), 8, WHITE)         # stern brows
    line((800, 436), (776, 444), 8, WHITE)
    circle(772, 470, 9, (240, 150, 130))           # nose
    arc(772, 492, 15, 9, math.radians(200), math.radians(340), 6, INK)
    poly([(728, 424), (776, 338), (828, 424)], INK)   # hat
    poly([(736, 420), (776, 352), (820, 420)], RED)
    rrect_o(724, 410, 104, 26, 12, WHITE)          # hat brim
    circle(776, 344, 17, WHITE)                    # pompom
    # crossed arms
    line((742, 556), (812, 606), 30, RED_DARK)
    line((810, 556), (740, 606), 30, RED)
    circle(812, 606, 15, SKIN)
    circle(740, 606, 15, SKIN)
    # legs: one planted, one boot tapping mid-air with motion arcs
    line((756, 718), (752, 786), 30, RED_DARK)
    rrect_o(722, 780, 58, 26, 10, INK)
    line((800, 718), (830, 748), 30, RED_DARK)
    rrect_o(816, 732, 58, 26, 10, INK)
    arc(888, 746, 24, 24, math.radians(-70), math.radians(70), 6, INK)
    arc(902, 746, 38, 38, math.radians(-60), math.radians(60), 6, INK)


def reindeer():
    # tail
    blob(646, 596, 34, 26, CREAM, rot=-0.6)
    # body, curled on the snow
    blob(440, 648, 232, 128, DEER, rot=-0.06)
    ellipse(470, 690, 168, 82, DEER_LIGHT, rot=-0.06)   # belly light
    # spots on the flank
    for x, y, r in [(540, 596, 15), (592, 632, 12), (500, 640, 11),
                    (612, 584, 10)]:
        circle(x, y, r, CREAM)
    # hind leg folded, hoof tucked
    blob(580, 724, 96, 44, DEER_DARK, rot=0.12)
    rrect_o(640, 736, 52, 30, 12, INK)
    # front leg stretched out in front, hoof on the snow
    line((330, 724), (176, 792), 44, DEER)
    rrect_o(118, 778, 60, 32, 13, INK)
    # chest strap: buckled at the top only, loose end dangling
    arc(392, 648, 128, 122, math.radians(-105), math.radians(38), 26, RED)
    for a in (-80, -45, -10, 25):
        x = 392 + 128 * math.cos(math.radians(a))
        y = 648 + 122 * math.sin(math.radians(a))
        circle(x, y, 13, GOLD)
        circle(x - 4, y - 4, 4, CREAM)
    dangling = [(500, 726), (528, 796), (516, 852)]
    polyline([(x, y) for x, y in dangling], 24, INK)
    polyline(dangling, 16, RED)
    rrect_o(492, 842, 48, 36, 6, GOLD)            # unbuckled buckle
    rrect(506, 852, 20, 16, 3, SNOW)
    # slack reins drooping across the snow from collar to sleigh front:
    # nobody is holding them taut, because nobody is awake to pull.
    # Quadratic beziers with a deep sag so they read as loose rope.
    def sag(p0, p1, p2):
        pts = []
        for i in range(25):
            t = i / 24
            pts.append(((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0]
                        + t ** 2 * p2[0],
                        (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1]
                        + t ** 2 * p2[1]))
        return pts

    rein_a = sag((336, 696), (520, 880), (706, 680))
    rein_b = sag((344, 724), (536, 916), (712, 710))
    polyline(rein_a, 10, INK)
    polyline(rein_a, 6, RED_DARK)
    polyline(rein_b, 10, INK)
    polyline(rein_b, 6, BROWN)
    # neck + head resting toward the present pillow
    line((330, 620), (258, 648), 104, DEER)
    # present pillow under the head
    rrect_o(120, 724, 196, 92, 14, TEAL)
    line((218, 724), (218, 816), 16, GOLD)
    line((120, 770), (316, 770), 16, GOLD)
    arc(196, 714, 26, 16, math.radians(180), math.radians(360), 10, GOLD)
    arc(242, 714, 26, 16, math.radians(180), math.radians(360), 10, GOLD)
    # front hoof draped over the present pillow, fast asleep
    line((338, 736), (262, 798), 40, DEER)
    rrect_o(214, 786, 58, 30, 13, INK)
    # antlers (behind head)
    for base, tip, flip in [((268, 566), (196, 420), -1),
                            ((316, 556), (300, 396), 1)]:
        polyline([base, ((base[0] + tip[0]) / 2 + 14 * flip,
                          (base[1] + tip[1]) / 2), tip], 17, INK)
        polyline([base, ((base[0] + tip[0]) / 2 + 14 * flip,
                          (base[1] + tip[1]) / 2), tip], 11, ANTLER)
        for t in (0.35, 0.58, 0.8):
            x = base[0] + (tip[0] - base[0]) * t
            y = base[1] + (tip[1] - base[1]) * t
            line((x, y), (x + 44 * flip, y - 34), 9, ANTLER)
    # ear flopped over
    blob(330, 592, 44, 20, DEER_DARK, rot=0.7)
    blob(330, 592, 28, 11, (240, 178, 168), rot=0.7, outline=0)
    # head
    blob(252, 650, 104, 80, DEER, rot=0.32)
    ellipse(196, 692, 62, 44, CREAM, rot=0.32)    # muzzle
    circle(140, 716, 40, (255, 120, 110))         # nose glow
    blob(140, 716, 27, 24, NOSE, outline=4)
    circle(131, 707, 8, NOSE_HI)
    arc(196, 724, 30, 16, math.radians(15), math.radians(150), 7, INK)
    # closed sleeping eye + peaceful brow
    arc(252, 640, 30, 20, math.radians(15), math.radians(165), 9, INK)
    arc(256, 612, 26, 14, math.radians(200), math.radians(330), 7,
        DEER_DARK)
    circle(300, 684, 17, (244, 168, 140))         # cheek blush
    # bell collar, askew across the neck
    collar = [(306, 574), (348, 646), (330, 724)]
    polyline(collar, 34, INK)
    polyline(collar, 26, RED)
    for x, y in [(314, 606), (338, 652), (334, 700)]:
        circle(x, y, 15, GOLD)
        circle(x - 5, y - 5, 5, CREAM)
        line((x - 9, y + 7), (x + 9, y + 7), 4, GOLD_DARK)
    # sleep bubbles drifting up from the muzzle (no letters)
    for x, y, r in [(96, 640, 17), (70, 578, 24), (92, 500, 32),
                    (150, 428, 22)]:
        circle(x, y, r + 4, INK)
        circle(x, y, r, BUBBLE)
        circle(x - r * 0.35, y - r * 0.35, r * 0.28, WHITE)
    # breath puff at the nose
    ellipse(96, 742, 30, 15, WHITE)
    ellipse(66, 756, 20, 11, WHITE)


def foreground():
    # tipped-over twin-bell alarm clock, snoozed in the snow
    cx, cy = 632, 914
    ellipse(cx, cy + 52, 92, 18, SNOW_DEEP)
    line((cx - 52, cy - 44), (cx - 84, cy - 78), 10, GOLD_DARK)
    line((cx + 52, cy - 44), (cx + 84, cy - 78), 10, GOLD_DARK)
    blob(cx - 92, cy - 84, 30, 20, GOLD, rot=-0.5)
    blob(cx + 92, cy - 84, 30, 20, GOLD, rot=0.5)
    blob(cx, cy, 74, 74, RED, outline=6)
    circle(cx, cy, 58, CREAM)
    for i in range(12):                            # tick marks, no numerals
        a = 2 * math.pi * i / 12
        line((cx + 46 * math.cos(a), cy + 46 * math.sin(a)),
             (cx + 54 * math.cos(a), cy + 54 * math.sin(a)), 5, INK)
    line((cx, cy), (cx + 6, cy - 42), 9, INK)      # hands near twelve
    line((cx, cy), (cx - 34, cy - 18), 9, INK)
    circle(cx, cy, 8, RED)
    line((cx - 40, cy + 62), (cx - 58, cy + 92), 10, GOLD_DARK)
    line((cx + 40, cy + 62), (cx + 58, cy + 92), 10, GOLD_DARK)
    # untouched carrot beside the clock
    poly([(770, 936), (862, 960), (774, 972)], INK)
    poly([(774, 940), (850, 959), (778, 966)], (244, 132, 44))
    for dx, dy in [(0, 0), (-16, -14), (-4, -22)]:
        line((774 + dx, 954 + dy), (742 + dx, 926 + dy), 9, GREEN)
    # falling snow
    for i in range(70):
        x = (i * 211 + 47) % 1000 + 12
        y = (i * 131 + 83) % 900 + 30
        circle(x, y, 3.4 if i % 4 else 5.2, WHITE)


def render():
    sky_and_ground()
    sleigh_and_santa()
    reindeer()
    foreground()


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        row0 = (2 * y) * SW * 3
        row1 = (2 * y + 1) * SW * 3
        for x in range(W):
            i0 = row0 + 6 * x
            i1 = row1 + 6 * x
            for c in range(3):
                raw.append((buf[i0 + c] + buf[i0 + 3 + c] +
                            buf[i1 + c] + buf[i1 + 3 + c] + 2) // 4)

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        return out + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main(argv):
    render()
    if len(argv) > 1:
        out = argv[1]
    else:
        out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
        try:
            os.makedirs(out_dir, exist_ok=True)
            out = os.path.join(out_dir, "entry.png")
        except OSError:
            out = "entry.png"
    size = write_png(out)
    print(f"wrote {out} {W}x{H} {size} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
