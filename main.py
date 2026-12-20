#!/usr/bin/env python3
"""One wordless image: Santa's reindeer caught napping on the job.

Iteration 3, "Pre-Flight Trim": the reindeer is fast asleep reclined
in a barber chair, striped cape on, one antler half-decorated with
tinsel, bell collar askew and a loose harness strap trailing to the
floor. Santa stands over him with scissors in hand, boot tapping,
while the loaded sleigh waits in the snow outside the window.
Deterministic, stdlib only, no words/letters/numerals anywhere.
Writes a 1024x1024 PNG to $MAKEFUN_OUTPUT_DIR/entry.png (or
/output/entry.png, falling back to ./entry.png).
"""
import math
import os
import struct
import zlib

SS = 2                      # supersample factor
W = H = 1024
SW, SH = W * SS, H * SS
canvas = bytearray(SW * SH * 3)


def C(hexstr):
    return bytes.fromhex(hexstr)


def _span(y, x0, x1, col):
    if y < 0 or y >= SH:
        return
    x0 = max(0, int(x0))
    x1 = min(SW - 1, int(x1))
    if x1 < x0:
        return
    i = (y * SW + x0) * 3
    canvas[i:i + (x1 - x0 + 1) * 3] = col * (x1 - x0 + 1)


def rect(x0, y0, x1, y1, col):
    for y in range(int(y0 * SS), int(y1 * SS) + 1):
        _span(y, x0 * SS, x1 * SS, col)


def ellipse(cx, cy, rx, ry, col):
    for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
        t = (yy / SS - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        _span(yy, (cx - dx) * SS, (cx + dx) * SS, col)


def ring(cx, cy, rx, ry, thick, col):
    for yy in range(int((cy - ry) * SS), int((cy + ry) * SS) + 1):
        t = (yy / SS - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        ti = (yy / SS - cy) / max(1.0, ry - thick)
        if abs(ti) < 1:
            di = max(0.0, (rx - thick)) * math.sqrt(1 - ti * ti)
            _span(yy, (cx - dx) * SS, (cx - di) * SS, col)
            _span(yy, (cx + di) * SS, (cx + dx) * SS, col)
        else:
            _span(yy, (cx - dx) * SS, (cx + dx) * SS, col)


def poly(pts, col):
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
        y = yy / SS
        xs = []
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(yy, xs[i] * SS, xs[i + 1] * SS, col)


def capsule(x1, y1, x2, y2, r, col):
    dist = math.hypot(x2 - x1, y2 - y1)
    steps = max(2, int(dist / max(1.0, r * 0.45)))
    for i in range(steps + 1):
        t = i / steps
        ellipse(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, r, col)


def arc(cx, cy, r, a0, a1, thick, col):
    steps = max(4, int(abs(a1 - a0) * r / 3))
    prev = None
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        p = (cx + r * math.cos(a), cy + r * math.sin(a))
        if prev:
            capsule(prev[0], prev[1], p[0], p[1], thick, col)
        prev = p


def lerp_col(a, b, t):
    return bytes(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


# palette
CREAM, CREAM_D = C("f6e3bd"), C("e8cfa0")
TEAL, TEAL_D = C("1f5c4d"), C("17473b")
WOOD, WOOD_D = C("8a5a34"), C("6e4525")
NIGHT, NIGHT_D = C("16294d"), C("0e1c38")
SNOW, SNOW_D = C("eef4fb"), C("cfdff2")
RED, RED_D = C("c1272d"), C("8f1d22")
WHITE, GOLD, GOLD_D = C("fffaf0"), C("f2b234"), C("c9851d")
BROWN, BROWN_D, TAN = C("9c6642"), C("74482a"), C("d9b48a")
SKIN, CHROME, DARK = C("f2c49b"), C("c9d4dc"), C("2b2118")
GREEN, GREEN_D = C("2e7d4f"), C("1f5c39")
CAPE, CAPE_D = C("2a7f8f"), C("1f6170")


def room():
    for y in range(0, 760, 4):                      # warm wall gradient
        rect(0, y, W, y + 4, lerp_col(CREAM, CREAM_D, y / 760))
    rect(0, 640, W, 770, TEAL)                      # wainscot
    rect(0, 640, W, 656, TEAL_D)
    for x in range(40, W, 128):                     # wainscot panels
        rect(x, 676, x + 84, 748, TEAL_D)
        rect(x + 6, 682, x + 78, 742, TEAL)
    for y in range(770, H, 6):                      # wood floor
        rect(0, y, W, y + 6, lerp_col(WOOD, WOOD_D, (y - 770) / 254))
    for i, y in enumerate(range(812, H, 46)):       # floor boards
        rect(0, y, W, y + 3, WOOD_D)
        rect((i * 173) % 900, y - 43, (i * 173) % 900 + 3, y, WOOD_D)
    ellipse(520, 918, 430, 62, C("7a2e35"))         # rug
    ellipse(520, 918, 392, 50, C("93393f"))
    ellipse(520, 918, 330, 38, C("7a2e35"))


def garland():
    for (x0, x1) in [(0, 340), (340, 680), (680, 1024)]:
        for i in range(41):
            t = i / 40
            x = x0 + (x1 - x0) * t
            y = 26 + 58 * math.sin(math.pi * t)
            ellipse(x, y, 15, 12, GREEN if i % 2 else GREEN_D)
            if i % 5 == 2:
                ellipse(x, y + 16, 9, 9, RED if i % 10 == 2 else GOLD)


def window():
    # arched window, night outside, loaded sleigh waiting in the snow
    poly([(170, 540), (170, 230), (200, 140), (270, 92), (370, 92),
          (440, 140), (470, 230), (470, 540)], WOOD_D)
    poly([(188, 522), (188, 236), (214, 156), (276, 112), (364, 112),
          (426, 156), (452, 236), (452, 522)], NIGHT)
    for (x, y, r) in [(240, 170, 4), (330, 140, 3), (410, 200, 4),
                      (270, 250, 3), (390, 290, 3), (220, 320, 3),
                      (350, 210, 2), (300, 330, 2)]:
        ellipse(x, y, r, r, WHITE)
    ellipse(398, 168, 30, 30, C("f7ead0"))          # moon
    ellipse(386, 158, 26, 26, NIGHT)
    for (x, s) in [(215, 1.0), (430, 0.8)]:         # pines
        for k in range(3):
            wdt = (44 - 11 * k) * s
            poly([(x - wdt, 470 - 62 * k * s), (x + wdt, 470 - 62 * k * s),
                  (x, 392 - 62 * k * s)], GREEN_D)
        rect(x - 5 * s, 468, x + 5 * s, 492, WOOD_D)
    poly([(188, 522), (188, 470), (300, 448), (452, 466), (452, 522)], SNOW)
    # sleigh silhouette with gift sack
    poly([(252, 452), (392, 452), (372, 492), (282, 492)], RED_D)
    poly([(252, 452), (236, 420), (262, 416), (276, 452)], RED_D)
    ellipse(322, 428, 52, 34, GREEN_D)
    rect(292, 398, 330, 436, GOLD_D)
    rect(306, 398, 316, 436, RED_D)
    rect(338, 408, 368, 440, TEAL_D)
    capsule(258, 506, 396, 506, 5, GOLD_D)          # runner
    capsule(396, 506, 414, 488, 5, GOLD_D)
    capsule(292, 492, 292, 506, 4, GOLD_D)
    capsule(362, 492, 362, 506, 4, GOLD_D)
    rect(312, 112, 328, 522, WOOD_D)                # mullions
    rect(188, 318, 452, 332, WOOD_D)
    rect(156, 522, 484, 546, WOOD)                  # sill
    ellipse(232, 514, 26, 12, SNOW)
    ellipse(420, 516, 20, 10, SNOW)


def barber_pole():
    rect(78, 196, 122, 560, WHITE)
    for i in range(7):                              # diagonal stripes
        y = 196 + i * 52
        poly([(78, y + 26), (122, y), (122, y + 26), (78, y + 52)],
             RED if i % 2 == 0 else C("2a5f9e"))
    rect(78, 196, 86, 560, C("d8cfc0"))             # soft edge shade
    rect(70, 176, 130, 200, GOLD_D)
    rect(70, 556, 130, 580, GOLD_D)
    ellipse(100, 168, 16, 16, GOLD)
    ellipse(100, 588, 16, 16, GOLD)


def mirror_and_lamp():
    ellipse(556, 182, 74, 74, GOLD_D)
    ellipse(556, 182, 63, 63, C("bcd6e2"))
    poly([(522, 146), (556, 128), (532, 216), (508, 204)], C("dcecf4"))
    for i in range(11):                             # wreath on mirror
        a = math.pi * (0.08 + 0.84 * i / 10)
        x, y = 556 + 74 * math.cos(a), 182 - 74 * math.sin(a)
        ellipse(x, y, 12, 10, GREEN if i % 2 else GREEN_D)
        if i % 3 == 1:
            ellipse(x, y + 7, 5, 5, RED)


def chair():
    ellipse(540, 892, 150, 26, C("5d3a1e"))         # shadow/base
    ellipse(540, 880, 132, 24, CHROME)
    rect(522, 742, 558, 872, CHROME)                # pedestal
    rect(522, 742, 534, 872, C("9fb2bd"))
    capsule(518, 802, 416, 764, 11, C("9fb2bd"))    # footrest arm
    poly([(288, 730), (412, 730), (424, 762), (302, 762)], RED_D)
    poly([(288, 730), (412, 730), (416, 746), (296, 746)], RED)
    poly([(700, 330), (786, 386), (742, 640), (648, 596)], RED_D)  # backrest
    poly([(706, 352), (766, 398), (730, 612), (660, 576)], RED)
    poly([(372, 668), (700, 636), (724, 712), (404, 748)], RED_D)  # seat
    poly([(372, 668), (700, 636), (712, 682), (392, 714)], RED)
    capsule(612, 652, 716, 624, 15, RED_D)          # armrest under cape
    capsule(612, 652, 716, 624, 10, RED)


def reindeer():
    # legs + hooves up on the footrest (left)
    capsule(446, 688, 372, 700, 20, BROWN)
    capsule(462, 724, 388, 734, 19, BROWN_D)
    poly([(334, 678), (378, 682), (376, 714), (338, 714)], DARK)
    poly([(350, 714), (392, 716), (390, 748), (354, 746)], DARK)
    # striped barber cape over the body
    cape = [(648, 452), (742, 540), (700, 700), (560, 756),
            (392, 742), (372, 640), (520, 512)]
    poly(cape, CAPE)
    for (x1, y1, x2, y2) in [(560, 500, 470, 736), (620, 486, 548, 752),
                             (678, 520, 622, 736), (500, 528, 402, 716)]:
        capsule(x1, y1, x2, y2, 13, C("e8f2f0"))
    poly([(648, 452), (742, 540), (724, 596), (636, 512)], CAPE_D)
    # front leg draped over the cape edge, hoof dangling
    capsule(612, 584, 640, 682, 15, BROWN)
    poly([(622, 676), (658, 678), (654, 708), (626, 706)], DARK)
    # loose harness strap trailing from the collar to the floor
    capsule(664, 486, 700, 640, 9, C("7a4a22"))
    capsule(700, 640, 668, 806, 9, C("7a4a22"))
    capsule(668, 806, 560, 856, 9, C("7a4a22"))
    ring(548, 858, 20, 13, 6, GOLD_D)               # unbuckled buckle
    # head, tilted back asleep, muzzle clear of Santa's arm
    ellipse(584, 398, 32, 18, BROWN_D)              # far ear
    ellipse(640, 422, 94, 68, BROWN)                # skull
    ellipse(618, 456, 58, 40, TAN)                  # cheek
    ellipse(718, 394, 54, 40, TAN)                  # muzzle tipped up
    ellipse(764, 378, 25, 23, C("a81f26"))          # dim red nose
    ellipse(756, 370, 8, 7, C("d95a5e"))
    ellipse(720, 440, 19, 13, C("5d3423"))          # open mouth
    ellipse(724, 446, 12, 8, C("e58aa0"))           # tongue
    arc(666, 410, 17, 0.15 * math.pi, 0.9 * math.pi, 5, DARK)  # closed eye
    capsule(650, 384, 686, 378, 6, BROWN_D)         # brow
    ellipse(586, 428, 30, 17, TAN)                  # near ear
    ellipse(588, 428, 18, 10, C("e5a9a0"))
    # antlers; near one half-decorated with tinsel + bauble
    for (bx, by, s) in [(598, 358, 0.85), (656, 350, 1.0)]:
        capsule(bx, by, bx - 26 * s, by - 108 * s, 11 * s, C("c8a06a"))
        capsule(bx - 12 * s, by - 52 * s, bx - 58 * s, by - 84 * s, 8 * s,
                C("c8a06a"))
        capsule(bx - 20 * s, by - 84 * s, bx - 8 * s, by - 140 * s, 8 * s,
                C("c8a06a"))
        capsule(bx - 6 * s, by - 30 * s, bx + 34 * s, by - 62 * s, 8 * s,
                C("c8a06a"))
    for i in range(9):                              # tinsel strand
        t = i / 8
        x = 656 - 26 * t + 10 * math.sin(t * 9)
        y = 350 - 108 * t
        ellipse(x, y, 7, 7, GOLD if i % 2 else RED)
    capsule(690, 288, 690, 318, 3, GOLD_D)
    ellipse(690, 332, 15, 15, RED)                  # dangling bauble
    ellipse(684, 326, 5, 5, C("e88a8e"))
    # bell collar, askew over the cape neck
    for i in range(6):
        a = math.pi * (0.15 + 0.16 * i)
        x, y = 664 + 58 * math.cos(a), 470 + 34 * math.sin(a)
        ellipse(x, y, 13, 13, GOLD)
        ellipse(x - 4, y - 4, 4, 4, C("ffe1a0"))
    # a thread of drool from the open mouth
    capsule(728, 452, 734, 484, 4, C("bcd6e2"))
    ellipse(735, 490, 6, 8, C("bcd6e2"))
    # hair clippings on cape and floor
    for (x, y) in [(540, 640), (600, 680), (480, 700), (640, 730),
                   (470, 862), (600, 884), (380, 850)]:
        arc(x, y, 13, 0.1 * math.pi, 0.95 * math.pi, 4, BROWN_D)


def santa():
    # legs and tapping boot
    rect(838, 742, 880, 846, RED_D)
    rect(896, 742, 938, 846, RED_D)
    poly([(826, 842), (888, 842), (892, 876), (820, 876)], DARK)
    poly([(892, 842), (952, 836), (962, 868), (896, 876)], DARK)
    for r in (26, 42):                              # tap motion arcs
        arc(968, 838, r, -0.45 * math.pi, 0.25 * math.pi, 5, GOLD_D)
    # coat + belt
    poly([(818, 520), (958, 520), (972, 762), (804, 762)], RED)
    ellipse(888, 640, 86, 128, RED)
    rect(812, 648, 964, 692, DARK)
    rect(866, 652, 910, 688, GOLD)
    rect(878, 660, 898, 680, DARK)
    rect(880, 520, 896, 648, WHITE)                 # coat trim
    ellipse(888, 762, 84, 20, WHITE)
    # right arm, hand on hip
    capsule(950, 548, 986, 640, 26, RED)
    capsule(986, 640, 930, 690, 22, RED)
    ellipse(926, 692, 19, 19, SKIN)
    # left arm raised, scissors poised at the tinsel antler
    capsule(830, 548, 794, 372, 26, RED)
    ellipse(790, 366, 20, 20, WHITE)                # cuff
    ellipse(784, 360, 17, 17, SKIN)                 # hand
    poly([(778, 354), (706, 296), (720, 284), (790, 344)], CHROME)
    poly([(784, 372), (712, 332), (718, 318), (788, 358)], CHROME)
    ring(790, 382, 13, 13, 5, DARK)                 # scissor handles
    ring(808, 360, 13, 13, 5, DARK)
    # head, beard, hat
    ellipse(888, 452, 62, 58, SKIN)
    poly([(832, 448), (944, 448), (922, 566), (888, 612), (854, 566)], WHITE)
    ellipse(848, 500, 22, 52, C("f0e6d2"))
    ellipse(928, 500, 22, 52, C("f0e6d2"))
    ellipse(888, 492, 40, 30, WHITE)                # moustache mass
    ellipse(888, 462, 15, 12, C("e8a37c"))          # nose
    ellipse(862, 440, 7, 9, DARK)                   # eyes, glaring left
    ellipse(906, 440, 7, 9, DARK)
    capsule(842, 418, 876, 432, 8, C("cfc4ae"))      # stern brows
    capsule(934, 418, 900, 432, 8, C("cfc4ae"))
    ellipse(888, 402, 68, 22, WHITE)                # hat brim
    poly([(828, 398), (948, 398), (976, 306), (900, 330)], RED)
    capsule(976, 306, 986, 352, 20, RED)
    ellipse(988, 366, 20, 20, WHITE)                # pompom


def side_table():
    rect(196, 664, 300, 682, WOOD_D)
    rect(210, 682, 226, 806, WOOD_D)
    rect(270, 682, 286, 806, WOOD_D)
    rect(222, 606, 252, 664, TEAL)                  # spray bottle
    poly([(228, 606), (246, 606), (262, 588), (240, 584)], DARK)
    rect(262, 628, 292, 664, RED)                   # tonic bottle
    rect(270, 612, 284, 628, GOLD_D)
    capsule(206, 656, 292, 656, 4, GOLD_D)          # comb on the table


def render():
    room()
    window()
    garland()
    mirror_and_lamp()
    barber_pole()
    side_table()
    chair()
    reindeer()
    santa()
    # downsample SSxSS -> 1024x1024
    out = bytearray(W * H * 3)
    for y in range(H):
        for x in range(W):
            r = g = b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * SW + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += canvas[i]
                    g += canvas[i + 1]
                    b += canvas[i + 2]
            j = (y * W + x) * 3
            n = SS * SS
            out[j], out[j + 1], out[j + 2] = r // n, g // n, b // n
    return bytes(out)


def write_png(path, pixels):
    raw = b"".join(b"\x00" + pixels[y * W * 3:(y + 1) * W * 3]
                   for y in range(H))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    try:
        os.makedirs(out_dir, exist_ok=True)
        path = os.path.join(out_dir, "entry.png")
        size = write_png(path, render())
    except OSError:
        path = "entry.png"
        size = write_png(path, render())
    assert 0 < size <= 1024 * 1024, size
    print(path, size)


if __name__ == "__main__":
    main()
