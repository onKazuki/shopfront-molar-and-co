#!/usr/bin/env python3
"""MOLAR & CO No. 32 -- a giant molar tooth that is a dental shop.

Stdlib only. Renders a 600x800 portrait shopfront (supersampled 2x, then
box-downsampled for anti-aliasing) and writes /output/entry.png.
"""
import math
import os
import struct
import zlib

W, H = 600, 800
SS = 2
CW, CH = W * SS, H * SS
px = bytearray(CW * CH * 3)


def C(hexs):
    return (int(hexs[0:2], 16), int(hexs[2:4], 16), int(hexs[4:6], 16))


NAVY = C("0b2a4a")
INK = C("123a5e")
WHITE = C("ffffff")
CREAM = C("fff7e8")
SHADE = C("d9e8f2")
MINT = C("2ec4a6")
MINT_D = C("15967c")
RED = C("e63950")
RED_D = C("b81f38")
GOLD = C("ffc94d")
WARM = C("ffe29a")
TEAL_TOP = C("06384f")
TEAL_BOT = C("0e7d99")


def put(x, y, col):
    if 0 <= x < CW and 0 <= y < CH:
        i = (y * CW + x) * 3
        px[i:i + 3] = bytes(col)


def blend(x, y, col, a):
    if 0 <= x < CW and 0 <= y < CH:
        i = (y * CW + x) * 3
        px[i] = int(px[i] * (1 - a) + col[0] * a)
        px[i + 1] = int(px[i + 1] * (1 - a) + col[1] * a)
        px[i + 2] = int(px[i + 2] * (1 - a) + col[2] * a)


def rect(x0, y0, x1, y1, col):
    x0, y0, x1, y1 = int(x0 * SS), int(y0 * SS), int(x1 * SS), int(y1 * SS)
    row = bytes(col) * max(0, x1 - x0)
    for y in range(max(0, y0), min(CH, y1)):
        i = (y * CW + max(0, x0)) * 3
        px[i:i + len(row)] = row


def vgrad(x0, y0, x1, y1, top, bot):
    steps = max(1, int(y1 - y0))
    for k in range(steps):
        t = k / steps
        col = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
        rect(x0, y0 + k, x1, y0 + k + 1, col)


def ellipse(cx, cy, rx, ry, col, a=1.0):
    x0, x1 = int((cx - rx) * SS), int((cx + rx) * SS) + 1
    y0, y1 = int((cy - ry) * SS), int((cy + ry) * SS) + 1
    for y in range(max(0, y0), min(CH, y1)):
        fy = (y / SS - cy) / ry
        for x in range(max(0, x0), min(CW, x1)):
            fx = (x / SS - cx) / rx
            if fx * fx + fy * fy <= 1.0:
                if a >= 1.0:
                    put(x, y, col)
                else:
                    blend(x, y, col, a)


def circle(cx, cy, r, col, a=1.0):
    ellipse(cx, cy, r, r, col, a)


def ring(cx, cy, r, width, col):
    x0, x1 = int((cx - r - width) * SS), int((cx + r + width) * SS) + 1
    y0, y1 = int((cy - r - width) * SS), int((cy + r + width) * SS) + 1
    for y in range(max(0, y0), min(CH, y1)):
        for x in range(max(0, x0), min(CW, x1)):
            d = math.hypot(x / SS - cx, y / SS - cy)
            if abs(d - r) <= width / 2:
                put(x, y, col)


def polygon(points, col, a=1.0):
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    for y in range(max(0, int(min(ys))), min(CH, int(max(ys)) + 1)):
        nodes = []
        n = len(pts)
        for i in range(n):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for k in range(0, len(nodes) - 1, 2):
            xa, xb = int(nodes[k]), int(nodes[k + 1])
            if a >= 1.0:
                row = bytes(col) * max(0, xb - xa)
                i = (y * CW + max(0, xa)) * 3
                px[i:i + len(row)] = row
            else:
                for x in range(max(0, xa), min(CW, xb)):
                    blend(x, y, col, a)


def line(x1, y1, x2, y2, width, col, a=1.0):
    pad = width / 2 + 1
    x0 = int((min(x1, x2) - pad) * SS)
    x3 = int((max(x1, x2) + pad) * SS) + 1
    y0 = int((min(y1, y2) - pad) * SS)
    y3 = int((max(y1, y2) + pad) * SS) + 1
    dx, dy = x2 - x1, y2 - y1
    length2 = dx * dx + dy * dy or 1.0
    for y in range(max(0, y0), min(CH, y3)):
        fy = y / SS
        for x in range(max(0, x0), min(CW, x3)):
            fx = x / SS
            t = max(0.0, min(1.0, ((fx - x1) * dx + (fy - y1) * dy) / length2))
            if math.hypot(fx - (x1 + t * dx), fy - (y1 + t * dy)) <= width / 2:
                if a >= 1.0:
                    put(x, y, col)
                else:
                    blend(x, y, col, a)


def polyline(points, width, col, closed=False, a=1.0):
    seq = list(points) + ([points[0]] if closed else [])
    for i in range(len(seq) - 1):
        line(seq[i][0], seq[i][1], seq[i + 1][0], seq[i + 1][1], width, col, a)


def rrect(x0, y0, x1, y1, r, col):
    rect(x0 + r, y0, x1 - r, y1, col)
    rect(x0, y0 + r, x1, y1 - r, col)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, col)


def bez(p0, p1, p2, p3, n=24):
    out = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        out.append((u ** 3 * p0[0] + 3 * u * u * t * p1[0] +
                    3 * u * t * t * p2[0] + t ** 3 * p3[0],
                    u ** 3 * p0[1] + 3 * u * u * t * p1[1] +
                    3 * u * t * t * p2[1] + t ** 3 * p3[1]))
    return out


# ---- stroke font (unit box, y down) ---------------------------------------
GLYPHS = {
    "M": [[(0, 1), (0, 0), (0.5, 0.5), (1, 0), (1, 1)]],
    "O": "ellipse",
    "L": [[(0.05, 0), (0.05, 1), (0.95, 1)]],
    "A": [[(0, 1), (0.5, 0), (1, 1)], [(0.24, 0.66), (0.76, 0.66)]],
    "R": [[(0.05, 1), (0.05, 0), (0.62, 0), (0.92, 0.18), (0.92, 0.4),
           (0.62, 0.56), (0.05, 0.56)], [(0.55, 0.56), (0.98, 1)]],
    "&": [[(0.78, 0.1), (0.5, 0.0), (0.24, 0.16), (0.3, 0.38),
           (0.88, 0.92)], [(0.34, 0.5), (0.08, 0.78), (0.2, 1.0),
           (0.55, 0.86), (0.92, 0.58)]],
    "C": "arc",
    "D": [[(0.05, 1), (0.05, 0), (0.55, 0), (0.95, 0.3), (0.95, 0.7),
           (0.55, 1), (0.05, 1)]],
    "E": [[(0.9, 0), (0.05, 0), (0.05, 1), (0.9, 1)],
          [(0.05, 0.5), (0.72, 0.5)]],
    "N": [[(0, 1), (0, 0), (1, 1), (1, 0)]],
    "T": [[(0, 0), (1, 0)], [(0.5, 0), (0.5, 1)]],
    "P": [[(0.05, 1), (0.05, 0), (0.65, 0), (0.95, 0.2), (0.95, 0.42),
           (0.65, 0.58), (0.05, 0.58)]],
    "3": [[(0.15, 0.08), (0.6, 0.0), (0.9, 0.22), (0.62, 0.46),
           (0.3, 0.48)], [(0.62, 0.46), (0.92, 0.68), (0.72, 0.97),
           (0.3, 1.0), (0.08, 0.9)]],
    "2": [[(0.12, 0.25), (0.35, 0.02), (0.72, 0.02), (0.92, 0.28),
           (0.8, 0.55), (0.08, 1.0), (0.95, 1.0)]],
    " ": [],
}


def text_width(s, h, tracking=0.22):
    return sum(h * 0.78 + h * tracking for _ in s) - h * tracking


def draw_text(s, cx, y_top, h, width, col):
    w = text_width(s, h)
    x = cx - w / 2
    for ch in s:
        gw = h * 0.78
        g = GLYPHS[ch]
        if g == "ellipse":
            ring(x + gw / 2, y_top + h / 2, 0, width, col)  # placeholder
            # ellipse outline via sampled polyline
            pts = [(x + gw / 2 + math.cos(t) * gw / 2,
                    y_top + h / 2 + math.sin(t) * h / 2)
                   for t in [i * math.pi / 24 for i in range(49)]]
            polyline(pts, width, col)
        elif g == "arc":
            pts = [(x + gw / 2 + math.cos(t) * gw / 2,
                    y_top + h / 2 + math.sin(t) * h / 2)
                   for t in [0.7 + i * (2 * math.pi - 1.4) / 40
                             for i in range(41)]]
            polyline(pts, width, col)
        else:
            for stroke in g:
                polyline([(x + ux * gw, y_top + uy * h) for ux, uy in stroke],
                         width, col)
        x += gw + h * 0.22


def sparkle(cx, cy, r, col):
    polygon([(cx, cy - r), (cx + r * 0.28, cy - r * 0.28),
             (cx + r, cy), (cx + r * 0.28, cy + r * 0.28),
             (cx, cy + r), (cx - r * 0.28, cy + r * 0.28),
             (cx - r, cy), (cx - r * 0.28, cy - r * 0.28)], col)


def draw():
    # sky
    vgrad(0, 0, W, 690, TEAL_TOP, TEAL_BOT)
    for cx, cy, r in ((70, 120, 90), (545, 210, 110), (520, 60, 60),
                      (40, 430, 80)):
        circle(cx, cy, r, WHITE, a=0.05)
    for cx, cy, r in ((52, 210, 13), (548, 330, 16), (505, 120, 11),
                      (88, 520, 10), (530, 520, 12)):
        sparkle(cx, cy, r, GOLD)
    for cx, cy in ((120, 90), (480, 70), (560, 450), (36, 330), (440, 180)):
        circle(cx, cy, 3, WHITE, a=0.8)

    # pavement
    rect(0, 678, W, H, C("8d99ae"))
    rect(0, 678, W, 696, C("c7d0dd"))
    for i in range(6):
        x = i * 120
        line(x, 696, x - 30, 800, 4, C("6e7b8f"))
    line(0, 738, W, 738, 4, C("6e7b8f"))
    ellipse(300, 692, 215, 26, NAVY, a=0.28)
    rect(0, 756, W, H, C("54657c"))
    rect(0, 756, W, 764, C("e8eef5"))
    for i in range(5):
        rect(28 + i * 122, 778, 88 + i * 122, 788, GOLD)

    # toothbrush leaning on the left (behind sign, in front of sky)
    line(66, 668, 108, 386, 26, MINT_D)
    line(66, 668, 108, 386, 17, MINT)
    # brush head + bristles + paste
    polygon([(92, 392), (126, 386), (120, 308), (88, 314)], MINT)
    for k in range(5):
        yy = 320 + k * 13
        line(120 - k * 0.8, yy, 144 - k * 0.8, yy - 3, 6, WHITE)
    for cx, cy, r in ((118, 312, 18), (138, 300, 15), (102, 296, 13),
                      (124, 284, 11)):
        circle(cx, cy, r, C("4cc9f0"))
    circle(114, 300, 5, WHITE, a=0.85)

    # ---- the tooth building ----
    tooth = []
    tooth += bez((152, 318), (140, 215), (185, 162), (248, 168))
    tooth += bez((248, 168), (278, 171), (288, 190), (300, 190))[1:]
    tooth += bez((300, 190), (312, 190), (322, 171), (352, 168))[1:]
    tooth += bez((352, 168), (415, 162), (460, 215), (448, 318))[1:]
    tooth += bez((448, 318), (442, 415), (428, 470), (420, 560))[1:]
    tooth += bez((420, 560), (416, 635), (408, 678), (372, 680))[1:]
    tooth += bez((372, 680), (344, 680), (338, 610), (330, 545))[1:]
    tooth += bez((330, 545), (324, 508), (312, 496), (300, 496))[1:]
    tooth += bez((300, 496), (288, 496), (276, 508), (270, 545))[1:]
    tooth += bez((270, 545), (262, 610), (256, 680), (228, 680))[1:]
    tooth += bez((228, 680), (192, 678), (184, 635), (180, 560))[1:]
    tooth += bez((180, 560), (172, 470), (158, 415), (152, 318))[1:]
    polygon(tooth, CREAM)
    # right-side shading + left shine (clipped roughly by staying inside)
    shade = []
    shade += bez((448, 318), (442, 415), (428, 470), (420, 560))
    shade += bez((420, 560), (416, 635), (408, 678), (372, 680))[1:]
    shade += bez((372, 680), (344, 680), (338, 610), (330, 545))[1:]
    shade += [(392, 470), (398, 330), (420, 240)]
    polygon(shade, SHADE, a=0.45)
    ellipse(205, 285, 26, 78, WHITE, a=0.85)
    ellipse(196, 240, 13, 34, WHITE, a=0.95)
    polyline(tooth, 9, NAVY, closed=True)

    # sign board on two posts
    line(205, 168, 205, 128, 12, NAVY)
    line(395, 168, 395, 128, 12, NAVY)
    rrect(58, 36, 542, 146, 26, NAVY)
    rrect(68, 46, 532, 136, 20, C("0e4d73"))
    draw_text("MOLAR & CO", 300, 56, 42, 7.5, WHITE)
    draw_text("DENTAL CARE", 300, 108, 16, 3.4, GOLD)

    # round windows with warm light
    for cx in (222, 378):
        circle(cx, 330, 47, NAVY)
        circle(cx, 330, 40, WARM)
        line(cx - 40, 330, cx + 40, 330, 7, NAVY)
        line(cx, 290, cx, 370, 7, NAVY)
        ellipse(cx - 16, 310, 12, 7, WHITE, a=0.8)

    # mint cross emblem between windows
    circle(300, 322, 34, MINT)
    ring(300, 322, 34, 6, NAVY)
    rect(290, 300, 310, 344, WHITE)
    rect(278, 312, 322, 332, WHITE)

    # rosy cheeks + small glowing windows low on each root
    ellipse(196, 408, 24, 13, C("ffb3c1"), a=0.75)
    ellipse(404, 408, 24, 13, C("ffb3c1"), a=0.75)
    for cx in (208, 392):
        circle(cx, 560, 25, NAVY)
        circle(cx, 560, 19, C("b8f1e4"))
        line(cx - 19, 560, cx + 19, 560, 5, NAVY)
        line(cx, 541, cx, 579, 5, NAVY)

    # scalloped awning over the door
    for i in range(6):
        x0 = 238 + i * 21
        col = MINT if i % 2 == 0 else WHITE
        polygon([(x0, 462), (x0 + 21, 462), (x0 + 24, 500), (x0 - 3, 500)],
                col)
        circle(x0 + 10.5, 500, 11, col)
    line(235, 462, 365, 462, 7, NAVY)

    # red arched door between the roots, number 32
    door = [(262, 680), (262, 560)]
    door += [(300 + math.cos(t) * 38, 560 + math.sin(t) * 44)
             for t in [math.pi + i * math.pi / 20 for i in range(21)]]
    door += [(338, 680)]
    polygon(door, RED)
    polyline(door, 7, NAVY, closed=True)
    line(300, 516, 300, 680, 4, RED_D)
    draw_text("32", 300, 534, 34, 7.5, GOLD)
    rrect(272, 586, 328, 614, 9, NAVY)
    draw_text("OPEN", 300, 592, 15, 3.2, WHITE)
    circle(322, 640, 7, GOLD)
    ring(322, 640, 7, 3, NAVY)
    # step
    polygon([(248, 680), (352, 680), (366, 700), (234, 700)], C("5b6b82"))

    # toothpaste tube standing on the right, balancing the brush
    polygon([(498, 668), (534, 668), (526, 512), (506, 512)], WHITE)
    polygon([(502, 600), (530, 600), (528, 556), (504, 556)], RED)
    polygon([(505, 540), (527, 540), (526, 512), (506, 512)], MINT)
    polyline([(498, 668), (534, 668), (526, 512), (506, 512)], 6, NAVY,
             closed=True)
    # crimped sealed end at the top of the tube
    rect(504, 498, 528, 514, C("c7d0dd"))
    polyline([(504, 498), (528, 498), (528, 514), (504, 514)], 4, NAVY,
             closed=True)
    for i in range(4):
        line(509 + i * 5, 500, 509 + i * 5, 512, 2.5, NAVY)
    circle(516, 578, 10, WHITE)
    rect(513, 571, 519, 585, RED)
    rect(509, 575, 523, 581, RED)

    # planters with mint leaves
    for cx in (128, 472):
        polygon([(cx - 34, 640), (cx + 34, 640), (cx + 26, 684),
                 (cx - 26, 684)], C("c65d3b"))
        rect(cx - 38, 628, cx + 38, 646, C("e07a4f"))
        for dx, dy, r in ((-20, 612, 17), (0, 596, 20), (20, 612, 17),
                          (-9, 622, 14), (11, 622, 14)):
            circle(cx + dx, dy, r, MINT_D)
            circle(cx + dx - 4, dy - 5, r * 0.55, MINT)


def downsample():
    out = bytearray(W * H * 3)
    for y in range(H):
        for x in range(W):
            i = (y * W + x) * 3
            for ch in range(3):
                s = 0
                for dy in range(SS):
                    base = ((y * SS + dy) * CW + x * SS) * 3 + ch
                    for dx in range(SS):
                        s += px[base + dx * 3]
                out[i + ch] = s // (SS * SS)
    return bytes(out)


def write_png(path, rgb):
    raw = b"".join(b"\x00" + rgb[y * W * 3:(y + 1) * W * 3]
                   for y in range(H))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    os.chmod(path, 0o644)


if __name__ == "__main__":
    draw()
    write_png("/output/entry.png", downsample())
