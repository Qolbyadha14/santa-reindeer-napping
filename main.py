#!/usr/bin/env python3
"""Wordless picture: a reindeer asleep in a clawfoot tub on Christmas Eve.

Deterministic, stdlib only. Draws shapes into a supersampled RGB buffer
with a scanline polygon filler, box-downsamples, writes a PNG.
No text, letters, or numerals anywhere in the image.
"""
import math
import os
import struct
import zlib

W = H = 1024
SS = 2
BW, BH = W * SS, H * SS
buf = bytearray(BW * BH * 3)


def fill_poly(pts, color):
    """Scanline-fill a polygon given in final-image coordinates."""
    p = [(x * SS, y * SS) for x, y in pts]
    ys = [q[1] for q in p]
    y0 = max(0, int(math.floor(min(ys))))
    y1 = min(BH - 1, int(math.ceil(max(ys))))
    r, g, b = color
    n = len(p)
    for y in range(y0, y1 + 1):
        yc = y + 0.5
        xs = []
        for i in range(n):
            x1, yy1 = p[i]
            x2, yy2 = p[(i + 1) % n]
            if (yy1 <= yc < yy2) or (yy2 <= yc < yy1):
                xs.append(x1 + (yc - yy1) * (x2 - x1) / (yy2 - yy1))
        xs.sort()
        row = y * BW * 3
        for i in range(0, len(xs) - 1, 2):
            xa = max(0, int(math.ceil(xs[i] - 0.5)))
            xb = min(BW - 1, int(math.floor(xs[i + 1] - 0.5)))
            if xb < xa:
                continue
            seg = bytes((r, g, b)) * (xb - xa + 1)
            buf[row + xa * 3:row + (xb + 1) * 3] = seg


def ellipse(cx, cy, rx, ry, color, rot=0.0, a0=0.0, a1=360.0):
    pts = []
    steps = max(12, int(abs(a1 - a0) / 6))
    cr, sr = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    for i in range(steps + 1):
        t = math.radians(a0 + (a1 - a0) * i / steps)
        x, y = rx * math.cos(t), ry * math.sin(t)
        pts.append((cx + x * cr - y * sr, cy + x * sr + y * cr))
    if abs(a1 - a0) < 360:
        pts.append((cx, cy))
    fill_poly(pts, color)


def circle(cx, cy, r, color):
    ellipse(cx, cy, r, r, color)


def line(x1, y1, x2, y2, w, color):
    dx, dy = x2 - x1, y2 - y1
    ln = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / ln * w / 2, dx / ln * w / 2
    fill_poly([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
               (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], color)
    circle(x1, y1, w / 2, color)
    circle(x2, y2, w / 2, color)


def curve(pts, w, color):
    for i in range(len(pts) - 1):
        line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], w, color)


def bez(p0, p1, p2, n=24):
    out = []
    for i in range(n + 1):
        t = i / n
        out.append(((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
                    (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]))
    return out


# palette
SKY_TOP = (16, 26, 58)
SKY_BOT = (52, 74, 122)
SNOW = (232, 240, 250)
SNOW_SH = (196, 212, 236)
PINE = (18, 52, 48)
PINE2 = (24, 66, 58)
MOON = (250, 240, 200)
BROWN = (150, 96, 58)
BROWN_D = (116, 70, 40)
CREAM = (240, 214, 176)
RED = (196, 40, 44)
RED_D = (150, 28, 34)
GOLD = (232, 178, 64)
WHITE = (248, 248, 246)
TUB_SH = (206, 216, 228)
WATER = (86, 178, 196)
BUBBLE = (238, 250, 252)
SKIN = (246, 196, 158)
GREEN = (46, 140, 84)
TEAL = (38, 128, 140)
PURPLE = (116, 76, 160)
YELLOW = (250, 206, 60)
DARK = (40, 32, 28)


def background():
    for i in range(64):
        t = i / 63
        c = tuple(int(SKY_TOP[k] + (SKY_BOT[k] - SKY_TOP[k]) * t) for k in range(3))
        fill_poly([(0, i * 12), (W, i * 12), (W, i * 12 + 12), (0, i * 12 + 12)], c)
    # stars (fixed pseudo-random positions)
    seed = 1234567
    for _ in range(140):
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        x = seed % 1000 + 12
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        y = seed % 430 + 16
        circle(x, y, 2.2, (220, 232, 252))
    circle(880, 128, 54, MOON)
    circle(856, 112, 48, (40, 58, 102))
    # pine silhouettes
    for x, s, c in [(36, 1.15, PINE), (112, 0.8, PINE2), (952, 1.05, PINE),
                    (1000, 0.75, PINE2), (176, 0.55, PINE2)]:
        for j in range(3):
            wdt = (86 - j * 20) * s
            top = 700 - (j + 1) * 118 * s
            fill_poly([(x - wdt, 700 - j * 96 * s), (x + wdt, 700 - j * 96 * s),
                       (x, top)], c)
        fill_poly([(x - 9 * s, 700), (x + 9 * s, 700), (x + 9 * s, 742),
                   (x - 9 * s, 742)], (70, 48, 32))
    # snow ground with a soft drift line
    pts = [(0, 712)] + [(x, 712 - 26 * math.sin(x / 210.0)) for x in range(0, 1025, 64)]
    fill_poly(pts + [(W, H), (0, H)], SNOW)
    ellipse(512, 946, 470, 66, SNOW_SH)
    ellipse(512, 930, 440, 58, SNOW)


def sleigh_and_santa():
    # slack reins first, so Santa's body occludes the middle span
    curve(bez((492, 530), (620, 668), (748, 646)), 6, RED_D)
    curve(bez((492, 544), (630, 700), (748, 664)), 6, (120, 40, 40))
    # loaded sleigh, right background
    fill_poly([(742, 618), (968, 618), (936, 690), (776, 690)], RED_D)
    fill_poly([(742, 618), (968, 618), (958, 646), (752, 646)], RED)
    curve(bez((758, 706), (856, 736), (962, 700)), 11, GOLD)
    line(800, 688, 792, 712, 10, GOLD)
    line(916, 688, 924, 708, 10, GOLD)
    # presents piled in the sleigh
    for x, y, s, c in [(786, 566, 62, TEAL), (856, 548, 72, PURPLE),
                       (916, 574, 54, GREEN)]:
        fill_poly([(x - s / 2, y - s / 2), (x + s / 2, y - s / 2),
                   (x + s / 2, y + s / 2), (x - s / 2, y + s / 2)], c)
        line(x, y - s / 2, x, y + s / 2, 9, GOLD)
        line(x - s / 2, y, x + s / 2, y, 9, GOLD)
    # Santa standing left of the sleigh, towel over one arm, staring left
    sx, sy = 688, 690  # boots baseline
    fill_poly([(sx - 52, sy), (sx + 52, sy), (sx + 40, sy - 168),
               (sx - 40, sy - 168)], RED)                     # coat
    fill_poly([(sx - 47, sy - 62), (sx + 47, sy - 62), (sx + 45, sy - 34),
               (sx - 45, sy - 34)], DARK)                     # belt
    fill_poly([(sx - 14, sy - 60), (sx + 14, sy - 60), (sx + 14, sy - 36),
               (sx - 14, sy - 36)], GOLD)                     # buckle
    line(sx, sy - 168, sx, sy - 64, 10, WHITE)                # coat trim
    ellipse(sx - 30, sy + 6, 34, 13, DARK)                    # boots
    ellipse(sx + 34, sy + 6, 34, 13, DARK)
    # both arms akimbo: caught, and waiting
    curve(bez((sx - 38, sy - 150), (sx - 80, sy - 120), (sx - 46, sy - 84)),
          30, RED)
    circle(sx - 44, sy - 82, 14, SKIN)
    # tapping boot: motion arcs and a scuffed patch of snow
    for r in (26, 42):
        curve(bez((sx - 66, sy - 6 - r), (sx - 84, sy + 4), (sx - 66, sy + 14 + r // 3)),
              6, (150, 176, 208))
    # other arm on hip
    curve(bez((sx + 38, sy - 150), (sx + 78, sy - 118), (sx + 46, sy - 84)),
          30, RED)
    circle(sx + 44, sy - 82, 14, SKIN)
    # head, beard, hat
    circle(sx, sy - 206, 40, SKIN)
    ellipse(sx, sy - 168, 42, 40, WHITE)                      # beard
    ellipse(sx, sy - 196, 30, 24, SKIN)
    circle(sx - 13, sy - 208, 4.5, DARK)                      # eyes, looking left
    circle(sx + 9, sy - 208, 4.5, DARK)
    line(sx - 24, sy - 222, sx - 4, sy - 216, 6, (120, 110, 104))  # stern brows
    line(sx + 20, sy - 222, sx + 2, sy - 216, 6, (120, 110, 104))
    circle(sx - 3, sy - 196, 7, (238, 160, 140))              # nose
    ellipse(sx, sy - 182, 20, 8, WHITE)                       # moustache
    fill_poly([(sx - 42, sy - 232), (sx + 42, sy - 232), (sx + 10, sy - 292),
               (sx - 30, sy - 278)], RED)                     # hat
    ellipse(sx, sy - 232, 44, 13, WHITE)
    circle(sx + 12, sy - 292, 15, WHITE)


def tub_and_reindeer():
    # claw feet
    for fx in (196, 560):
        fill_poly([(fx - 16, 842), (fx + 16, 842), (fx + 26, 892),
                   (fx - 26, 892)], GOLD)
        ellipse(fx, 894, 34, 12, GOLD)
    # tub body
    fill_poly([(128, 606), (636, 606), (592, 852), (176, 852)], WHITE)
    fill_poly([(128, 606), (636, 606), (628, 668), (138, 668)], TUB_SH)
    ellipse(382, 852, 208, 26, TUB_SH)
    # faucet at the left end, still dripping
    curve(bez((150, 606), (138, 500), (196, 486)), 17, (170, 182, 196))
    line(196, 486, 196, 516, 15, (170, 182, 196))
    circle(150, 606, 15, (170, 182, 196))
    line(128, 560, 172, 560, 10, GOLD)
    circle(150, 560, 10, GOLD)
    for dy in (540, 572):
        ellipse(196, dy, 6, 10, WATER)
    # water surface and rim
    ellipse(382, 606, 254, 52, WHITE)
    ellipse(382, 606, 232, 42, WATER)
    # festive gold stars painted on the tub front
    for cx, cy, r in [(252, 742, 26), (382, 772, 32), (512, 742, 26)]:
        pts = []
        for i in range(10):
            ang = -math.pi / 2 + i * math.pi / 5
            rad = r if i % 2 == 0 else r * 0.45
            pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
        fill_poly(pts, GOLD)
    # soft steam, behind the reindeer
    for x0 in (232,):
        curve(bez((x0, 556), (x0 - 22, 506), (x0 + 6, 462)), 7,
              (168, 196, 228))
    # reindeer neck rising from the water, head lolling right over the rim
    curve(bez((330, 620), (360, 520), (452, 468)), 104, BROWN)
    ellipse(470, 452, 96, 66, BROWN, rot=18)                  # head
    ellipse(540, 486, 52, 36, CREAM, rot=18)                  # muzzle
    circle(584, 500, 17, (176, 60, 60))                       # dim red nose
    # closed eye: a calm downward arc
    curve(bez((452, 438), (470, 450), (490, 438)), 7, DARK)
    # ear flopped back
    ellipse(398, 404, 40, 18, BROWN_D, rot=-32)
    ellipse(400, 406, 26, 10, CREAM, rot=-32)
    # antlers with bubble clusters caught in them
    for bx, by, flip in [(420, 398, -1), (478, 392, 1)]:
        curve(bez((bx, by), (bx + 26 * flip, by - 74), (bx + 58 * flip, by - 128)),
              13, (196, 158, 110))
        curve(bez((bx + 20 * flip, by - 58), (bx + 58 * flip, by - 84),
                  (bx + 84 * flip, by - 82)), 10, (196, 158, 110))
        curve(bez((bx + 38 * flip, by - 96), (bx + 66 * flip, by - 128),
                  (bx + 62 * flip, by - 156)), 9, (196, 158, 110))
    # harness half on: bell collar askew, loose strap dangling over the tub
    curve(bez((392, 520), (452, 556), (508, 516)), 20, RED)
    for bx, by in [(420, 540), (458, 546), (492, 528)]:
        circle(bx, by, 13, GOLD)
        circle(bx - 4, by - 4, 4, (252, 226, 150))
    curve(bez((470, 540), (520, 640), (500, 748)), 16, RED)   # loose strap
    ellipse(500, 762, 17, 22, GOLD)                           # unfastened buckle
    ellipse(500, 762, 9, 13, WHITE)
    # front leg draped over the front rim, hoof dangling
    curve(bez((300, 610), (288, 690), (306, 756)), 44, BROWN)
    ellipse(310, 772, 26, 20, BROWN_D)
    line(310, 756, 310, 788, 5, DARK)
    # bubbles: on the water, on the head, rising sleep bubbles from the nose
    for x, y, r in [(210, 600, 30), (268, 616, 24), (330, 598, 34),
                    (540, 600, 28), (596, 612, 22), (452, 588, 20),
                    (392, 612, 26), (240, 584, 18), (500, 580, 16)]:
        circle(x, y, r, BUBBLE)
        circle(x - r * 0.35, y - r * 0.35, r * 0.28, WHITE)
    for x, y, r in [(428, 372, 17), (452, 348, 13), (540, 330, 19),
                    (566, 300, 14), (470, 404, 15)]:
        circle(x, y, r, BUBBLE)
        circle(x - r * 0.35, y - r * 0.35, r * 0.3, WHITE)
    for x, y, r in [(612, 466, 10), (632, 434, 13), (648, 398, 16)]:
        circle(x, y, r, (206, 228, 248))
        circle(x - r * 0.35, y - r * 0.35, r * 0.3, WHITE)
    # rubber duck riding the bubbles, unbothered
    ellipse(238, 572, 30, 21, YELLOW)
    circle(262, 550, 17, YELLOW)
    ellipse(282, 554, 12, 7, (240, 140, 40))
    circle(266, 546, 3.5, DARK)


def foreground():
    # one slack rein trailing across the snow from tub to sleigh runner
    curve(bez((548, 796), (668, 884), (772, 724)), 7, RED_D)
    # a tipped cocoa mug in the snow by the tub
    ellipse(150, 918, 34, 22, TEAL)
    ellipse(150, 910, 30, 15, (110, 72, 44))
    curve(bez((182, 906), (208, 918), (184, 934)), 8, TEAL)
    ellipse(216, 934, 30, 8, (140, 96, 60))
    # sparkle snow
    seed = 987654
    for _ in range(90):
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        x = seed % 980 + 22
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        y = 760 + seed % 240
        circle(x, y, 2.4, WHITE)


def downsample():
    out = bytearray(W * H * 3)
    for y in range(H):
        for x in range(W):
            i = ((y * SS) * BW + x * SS) * 3
            j = ((y * SS) * BW + x * SS + 1) * 3
            k = (((y * SS + 1)) * BW + x * SS) * 3
            m = (((y * SS + 1)) * BW + x * SS + 1) * 3
            o = (y * W + x) * 3
            for c in range(3):
                out[o + c] = (buf[i + c] + buf[j + c] + buf[k + c] + buf[m + c]) // 4
    return bytes(out)


def write_png(path, rgb):
    raw = b"".join(b"\x00" + rgb[y * W * 3:(y + 1) * W * 3] for y in range(H))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(raw, 9)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    background()
    sleigh_and_santa()
    tub_and_reindeer()
    foreground()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    size = write_png(os.path.join(out_dir, "entry.png"), downsample())
    assert size <= 1024 * 1024, size
    print("entry.png", size, "bytes", W, "x", H)


if __name__ == "__main__":
    main()
