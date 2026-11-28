#!/usr/bin/env python3
"""news-image-20261128: draws one 1024x1024 poster summing up the world news
of Saturday 28 November 2026. Pure standard library: a raw pixel buffer, a
hand-defined 5x7 bitmap font, and a hand-rolled PNG encoder. Deterministic:
no timestamps, no randomness, no dict-order dependence."""

import os
import struct
import zlib
from math import isqrt

W = 1024
H = 1024

# ---------------------------------------------------------------- font ----
# 5x7 bitmap font. "#" = ink, "." = blank. Uppercase only; text is uppercased
# before drawing. Covers A-Z, 0-9 and common punctuation.
FONT = {
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"),
    "J": ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    "N": ("#...#", "##..#", "##..#", "#.#.#", "#..##", "#..##", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "Q": (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "V": ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "W": ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    "X": ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    "Y": ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    "Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    "0": (".###.", "#..##", "#.#.#", "##..#", "#...#", "#...#", ".###."),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "2": (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    "3": ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    "4": ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    "6": (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    "7": ("#####", "....#", "...#.", "...#.", "..#..", "..#..", "..#.."),
    "8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
    " ": (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    ".": (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ",": (".....", ".....", ".....", ".....", ".....", ".##..", ".#..."),
    ":": (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    ";": (".....", ".##..", ".##..", ".....", ".##..", ".##..", ".#..."),
    "!": ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    "?": (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    "'": ("..#..", "..#..", ".#...", ".....", ".....", ".....", "....."),
    "-": (".....", ".....", ".....", ".###.", ".....", ".....", "....."),
    "(": ("...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."),
    ")": (".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."),
    "/": ("....#", "...#.", "...#.", "..#..", ".#...", ".#...", "#...."),
    "&": (".###.", "#...#", "#.#..", ".#...", "#.#.#", "#..#.", ".##.#"),
    "%": ("##..#", "##.#.", "...#.", "..#..", ".#...", "#.##.", "#..##"),
    "+": (".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."),
    "=": (".....", ".....", "#####", ".....", "#####", ".....", "....."),
    "$": ("..#..", ".####", "#.#..", ".###.", "..#.#", "####.", "..#.."),
    '"': (".#.#.", ".#.#.", ".#.#.", ".....", ".....", ".....", "....."),
    "#": (".#.#.", ".#.#.", "#####", ".#.#.", "#####", ".#.#.", ".#.#."),
    "*": (".....", ".#.#.", ".###.", "#####", ".###.", ".#.#.", "....."),
    "@": (".###.", "#...#", "#.###", "#.#.#", "#.###", "#....", ".###."),
    "<": ("...#.", "..#..", ".#...", "#....", ".#...", "..#..", "...#."),
    ">": (".#...", "..#..", "...#.", "....#", "...#.", "..#..", ".#..."),
    "_": (".....", ".....", ".....", ".....", ".....", ".....", "#####"),
}

# ------------------------------------------------------- pixel buffer -----
BUF = bytearray(W * H * 3)

PAPER = (246, 241, 227)
INK = (22, 28, 38)
NAVY = (20, 33, 61)
RED = (178, 44, 36)
TEAL = (23, 110, 105)
GOLD = (201, 150, 52)
GREY = (74, 74, 70)
LIGHT_LINE = (210, 205, 190)
ROW_ALT = (238, 232, 216)
WHITE = (255, 255, 255)
SKY = (150, 200, 225)
OCEAN = (170, 210, 225)
LAND = (105, 145, 95)


def px(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        BUF[i] = c[0]
        BUF[i + 1] = c[1]
        BUF[i + 2] = c[2]


def rect(x, y, w, h, c):
    if w <= 0 or h <= 0:
        return
    x0 = max(0, x)
    y0 = max(0, y)
    x1 = min(W, x + w)
    y1 = min(H, y + h)
    for yy in range(y0, y1):
        base = (yy * W + x0) * 3
        for xx in range(x0, x1):
            i = base + (xx - x0) * 3
            BUF[i] = c[0]
            BUF[i + 1] = c[1]
            BUF[i + 2] = c[2]


def border(x, y, w, h, c, t=1):
    rect(x, y, w, t, c)
    rect(x, y + h - t, w, t, c)
    rect(x, y, t, h, c)
    rect(x + w - t, y, t, h, c)


def line(x0, y0, x1, y1, c):
    dx = abs(x1 - x0)
    dy = -abs(y1 - y0)
    sx = 1 if x0 < x1 else -1
    sy = 1 if y0 < y1 else -1
    err = dx + dy
    while True:
        px(x0, y0, c)
        if x0 == x1 and y0 == y1:
            break
        e2 = 2 * err
        if e2 >= dy:
            err += dy
            x0 += sx
        if e2 <= dx:
            err += dx
            y0 += sy


def circle(cx, cy, r, c):
    for dy in range(-r, r + 1):
        dx = isqrt(max(0, r * r - dy * dy))
        rect(cx - dx, cy + dy, 2 * dx + 1, 1, c)


def ring(cx, cy, r, c, t=2):
    circle(cx, cy, r, c)
    bg = (240, 225, 200)
    circle(cx, cy, max(0, r - t), bg)


def poly(pts, c):
    ys = [p[1] for p in pts]
    n = len(pts)
    for y in range(min(ys), max(ys) + 1):
        xs = []
        for i in range(n):
            x0, y0 = pts[i]
            x1, y1 = pts[(i + 1) % n]
            if (y0 <= y < y1) or (y1 <= y < y0):
                t = (y - y0) / (y1 - y0)
                xs.append(x0 + t * (x1 - x0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            x0 = int(round(xs[i]))
            x1 = int(round(xs[i + 1]))
            rect(x0, y, x1 - x0 + 1, 1, c)


def text_w(s, scale):
    return len(s) * 6 * scale - scale if s else 0


def text(s, x, y, scale, c):
    s = s.upper()
    cx = x
    for ch in s:
        glyph = FONT.get(ch)
        if glyph is None:
            glyph = FONT[" "]
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits[col] == "#":
                    rect(cx + col * scale, y + row * scale, scale, scale, c)
        cx += 6 * scale


def text_center(s, cx, y, scale, c):
    text(s, cx - text_w(s, scale) // 2, y, scale, c)


def text15(s, x, y, c):
    """Draw text 15 px tall: 5x7 glyphs, x-scale 2, rows stretched to 15 px."""
    s = s.upper()
    cx = x
    for ch in s:
        glyph = FONT.get(ch)
        if glyph is None:
            glyph = FONT[" "]
        for row in range(7):
            y0 = y + (row * 15) // 7
            y1 = y + ((row + 1) * 15) // 7
            bits = glyph[row]
            for col in range(5):
                if bits[col] == "#":
                    rect(cx + col * 2, y0, 2, y1 - y0, c)
        cx += 12


# --------------------------------------------------------- PNG encode -----
def _chunk(tag, data):
    out = struct.pack(">I", len(data)) + tag + data
    out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    return out


def png_bytes():
    raw = b"".join(
        b"\x00" + bytes(BUF[y * W * 3:(y + 1) * W * 3]) for y in range(H)
    )
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", ihdr)
        + _chunk(b"IDAT", zlib.compress(raw, 9))
        + _chunk(b"IEND", b"")
    )

# ------------------------------------------------------------- header -----
def draw_header():
    rect(0, 0, W, 52, NAVY)
    text("THE WORLD IN ONE DAY - 28 NOVEMBER 2026", 12, 4, 3, WHITE)
    text("38 STORIES: AFGHAN SCHOOL BLAST TO GULF BLOCKADE", 12, 28, 2, GOLD)
    border(800, 4, 212, 44, GOLD, 2)
    text("DATE CHECK", 812, 9, 2, GOLD)
    text("SAT 28 NOV 2026", 812, 27, 2, WHITE)


# --------------------------------------------------------- lead scene -----
def draw_school_scene(x, y, w, h):
    rect(x, y, w, h, SKY)
    circle(x + w - 26, y + 22, 14, GOLD)
    # hills
    poly([(x, y + h), (x + 40, y + h - 34), (x + 90, y + h)], (96, 140, 82))
    poly([(x + 70, y + h), (x + 150, y + h - 44), (x + w, y + h)], (80, 125, 70))
    rect(x, y + h - 16, w, 16, (110, 150, 88))
    # school building
    bx, by, bw, bh = x + 34, y + 52, 130, 62
    rect(bx, by, bw, bh, (245, 235, 215))
    poly([(bx - 6, by), (bx + bw // 2, by - 26), (bx + bw + 6, by)], (150, 80, 50))
    rect(bx + 56, by + 34, 18, 28, (90, 60, 40))
    for wx in (bx + 12, bx + 46, bx + 94):
        rect(wx, by + 12, 16, 14, (60, 110, 150))
    # flag
    line(bx + bw // 2, by - 26, bx + bw // 2, by - 44, INK)
    poly([(bx + bw // 2, by - 44), (bx + bw // 2 + 22, by - 39), (bx + bw // 2, by - 34)], RED)
    # dust cloud at the depot side
    for dx, dy, r in ((168, 96, 10), (182, 88, 13), (196, 98, 9), (176, 104, 8)):
        circle(x + dx, y + dy, r, (190, 185, 175))
    # three small figures
    for fx in (x + 46, x + 66, x + 196):
        circle(fx, y + h - 30, 5, (200, 160, 120))
        rect(fx - 4, y + h - 25, 8, 14, NAVY)


def draw_lead():
    rect(8, 56, 1008, 140, (253, 250, 240))
    border(8, 56, 1008, 140, INK, 1)
    draw_school_scene(16, 62, 230, 128)
    rect(258, 62, 158, 20, RED)
    text("BIGGEST STORY", 264, 65, 2, WHITE)
    text("1 AFGHANISTAN - SCHOOL BLAST", 258, 88, 3, INK)
    text("10 KILLED, ABOUT 110 HURT, MOSTLY STUDENTS", 258, 116, 2, INK)
    text("BLAST AT A MINING-EXPLOSIVES DEPOT BESIDE", 258, 132, 2, INK)
    text("A MIDDLE SCHOOL IN ASADABAD, KUNAR", 258, 148, 2, INK)
    text("OFFICIALS BLAME CARELESSNESS AT THE DEPOT", 258, 164, 2, GREY)


# -------------------------------------------------------- small scenes ----
def draw_tanker(x, y, w, h):
    rect(x, y, w, h, (170, 205, 225))
    circle(x + w - 20, y + 10, 8, GOLD)
    rect(x, y + 22, w, 18, (40, 110, 160))
    # containers
    for i, c in enumerate((RED, GOLD, TEAL, RED)):
        rect(x + 44 + i * 34, y + 4, 30, 12, c)
    # bridge tower
    rect(x + 188, y + 4, 16, 12, WHITE)
    # smoke
    circle(x + 194, y + 4, 3, (200, 200, 200))
    circle(x + 202, y + 2, 2, (200, 200, 200))
    # tanker hull
    rect(x + 30, y + 16, 170, 12, (40, 40, 48))
    rect(x + 30, y + 25, 170, 3, RED)


def draw_ballot(x, y, w, h):
    rect(x, y, w, h, (228, 234, 240))
    # small flag: red field, blue canton, white sun dot
    rect(x + 12, y + 8, 40, 24, (200, 40, 40))
    rect(x + 12, y + 8, 20, 12, (30, 60, 140))
    circle(x + 22, y + 14, 4, WHITE)
    # ballot box
    rect(x + 90, y + 10, 110, 26, (30, 90, 160))
    rect(x + 90, y + 10, 110, 5, (20, 60, 110))
    rect(x + 130, y + 12, 30, 3, INK)
    # paper going in with a check mark
    rect(x + 128, y + 2, 34, 14, WHITE)
    line(x + 134, y + 10, x + 140, y + 15, (20, 140, 60))
    line(x + 140, y + 15, x + 152, y + 2, (20, 140, 60))
    # people dots
    for fx in (x + 30, x + 60, x + 210):
        circle(fx, y + h - 12, 5, (200, 160, 120))
        rect(fx - 4, y + h - 7, 8, 7, NAVY)


def draw_parliament(x, y, w, h):
    rect(x, y, w, h, (220, 232, 238))
    circle(x + w - 18, y + 10, 8, GOLD)
    # flag pole + flag on the roof apex
    line(x + 115, y, x + 115, y + 4, INK)
    poly([(x + 115, y), (x + 137, y + 3), (x + 115, y + 6)], (30, 60, 140))
    # building
    rect(x + 40, y + 12, 150, 24, (240, 232, 210))
    poly([(x + 34, y + 12), (x + 115, y + 4), (x + 196, y + 12)], (180, 150, 110))
    for cx in (x + 52, x + 88, x + 124, x + 160):
        rect(cx, y + 14, 8, 20, WHITE)
    rect(x + 30, y + 36, 170, 4, (160, 130, 95))


def draw_clinic(x, y, w, h):
    rect(x, y, w, h, (232, 236, 240))
    # clinic building
    rect(x + 70, y + 6, 100, 28, WHITE)
    border(x + 70, y + 6, 100, 28, INK, 1)
    rect(x + 116, y + 10, 8, 20, RED)
    rect(x + 109, y + 17, 22, 8, RED)
    text("MSF", x + 72, y + 20, 2, INK)
    rect(x + 148, y + 22, 12, 12, (60, 110, 150))
    # ground + figures
    rect(x, y + h - 6, w, 6, (140, 150, 130))
    for fx in (x + 40, x + 200):
        circle(fx, y + h - 18, 5, (200, 160, 120))
        rect(fx - 4, y + h - 13, 8, 8, TEAL)


def draw_wedding(x, y, w, h):
    rect(x, y, w, h, (240, 225, 200))
    # arch
    rect(x + 70, y + 6, 8, 30, (120, 90, 60))
    rect(x + 152, y + 6, 8, 30, (120, 90, 60))
    rect(x + 70, y + 4, 90, 6, (120, 90, 60))
    # flowers on the arch
    for fx, fy in ((74, 6), (92, 6), (110, 6), (128, 6), (146, 6), (156, 6)):
        circle(fx, fy, 4, (220, 120, 150))
    # rings
    ring(x + 108, y + 18, 8, GOLD, 2)
    ring(x + 122, y + 18, 8, GOLD, 2)
    # two figures
    circle(x + 96, y + h - 16, 5, (200, 160, 120))
    rect(x + 91, y + h - 11, 10, 11, WHITE)
    circle(x + 134, y + h - 16, 5, (200, 160, 120))
    rect(x + 129, y + h - 11, 10, 11, INK)


def draw_scene_cell(cx, cy, draw_fn, line1, line2):
    rect(cx, cy, 246, 78, WHITE)
    border(cx, cy, 246, 78, INK, 1)
    draw_fn(cx + 4, cy + 4, 238, 40)
    text(line1, cx + 6, cy + 46, 2, INK)
    text(line2, cx + 6, cy + 61, 2, GREY)


def draw_scenes():
    draw_scene_cell(516, 198, draw_tanker, "2 GULF BLOCKADE", "TANKER DISABLED")
    draw_scene_cell(770, 198, draw_ballot, "4 TAIWAN VOTES", "KMT HOLDS TAIPEI")
    draw_scene_cell(516, 276, draw_parliament, "5 VICTORIA", "CONSERVATIVES WIN")
    draw_scene_cell(770, 276, draw_clinic, "7 GAZA CLINIC HIT", "2 MSF GUARDS KILLED")
    draw_scene_cell(516, 354, draw_wedding, "9 MYANMAR WEDDING", "ABOUT 20 KILLED")
    # numbers box in the sixth cell
    rect(770, 354, 246, 78, (253, 250, 240))
    border(770, 354, 246, 78, INK, 1)
    text("BY THE NUMBERS", 776, 360, 2, RED)
    text("1,246 DRONES DOWNED", 776, 376, 2, INK)
    text("$13BN FRIDAY SALES", 776, 390, 2, INK)
    text("700K WITHOUT POWER", 776, 404, 2, INK)

# -------------------------------------------------------------- map -------
# Rough continent outlines in (lon, lat). Lat range shown: -60..84.
NORTH_AMERICA = [(-168, 66), (-140, 70), (-125, 71), (-110, 68), (-95, 69),
                 (-85, 66), (-75, 62), (-65, 60), (-55, 52), (-60, 47),
                 (-70, 42), (-75, 35), (-80, 26), (-85, 20), (-90, 15),
                 (-95, 16), (-100, 20), (-105, 22), (-110, 25), (-115, 30),
                 (-125, 40), (-125, 49), (-140, 60), (-155, 58), (-165, 60)]
SOUTH_AMERICA = [(-80, 10), (-75, 5), (-70, 10), (-60, 8), (-52, 5),
                 (-50, 0), (-45, -5), (-35, -8), (-40, -15), (-48, -25),
                 (-55, -35), (-65, -40), (-70, -50), (-73, -40), (-72, -30),
                 (-70, -20), (-75, -15), (-80, -5)]
AFRICA = [(-17, 15), (-10, 30), (-5, 35), (10, 37), (20, 32), (30, 31),
          (35, 28), (40, 15), (43, 11), (48, 10), (51, 12), (45, 5),
          (40, -5), (35, -15), (30, -25), (25, -33), (18, -35), (15, -27),
          (12, -18), (9, -2), (9, 4), (-8, 5), (-15, 10)]
EURASIA = [(-10, 36), (-9, 43), (-2, 48), (0, 50), (5, 53), (8, 57),
           (18, 56), (21, 55), (28, 59), (30, 60), (40, 68), (55, 68),
           (70, 72), (90, 75), (110, 76), (130, 72), (150, 70), (170, 66),
           (178, 65), (170, 60), (162, 56), (158, 52), (142, 50), (140, 40),
           (135, 35), (130, 33), (122, 30), (120, 25), (110, 20), (105, 10),
           (100, 8), (95, 15), (90, 22), (85, 20), (80, 15), (75, 10),
           (72, 20), (68, 24), (60, 25), (55, 26), (50, 28), (48, 30),
           (45, 30), (40, 36), (35, 36), (30, 36), (26, 38), (22, 37),
           (18, 40), (12, 44), (5, 43), (0, 40), (-2, 37), (-6, 36)]
AUSTRALIA = [(113, -22), (114, -30), (115, -35), (120, -34), (129, -32),
             (132, -32), (137, -35), (140, -38), (145, -38), (150, -37),
             (153, -32), (153, -27), (150, -22), (146, -19), (142, -15),
             (142, -11), (137, -12), (135, -15), (132, -12), (130, -13),
             (126, -14), (122, -17), (118, -20)]

MAP_X, MAP_Y, MAP_W, MAP_H = 8, 218, 492, 170


def map_xy(lon, lat):
    x = MAP_X + int((lon + 180) / 360.0 * MAP_W)
    y = MAP_Y + MAP_H - int((lat + 60) / 144.0 * MAP_H)
    return x, y


def draw_pin(num, lon, lat, nudge=None):
    x, y = map_xy(lon, lat)
    px_, py_ = x, y
    if nudge is not None:
        px_, py_ = x + nudge[0], y + nudge[1]
        line(x, y, px_, py_, RED)
        circle(x, y, 3, RED)
    circle(px_, py_, 10, RED)
    border(px_ - 10, py_ - 10, 20, 20, WHITE, 1)
    text_center(str(num), px_, py_ - 7, 2, WHITE)


def draw_map():
    text("WORLD MAP - WHERE IT HAPPENED", 8, 202, 2, INK)
    rect(MAP_X, MAP_Y, MAP_W, MAP_H, OCEAN)
    for continent in (NORTH_AMERICA, SOUTH_AMERICA, AFRICA, EURASIA, AUSTRALIA):
        poly([map_xy(lon, lat) for lon, lat in continent], LAND)
    border(MAP_X, MAP_Y, MAP_W, MAP_H, INK, 1)
    draw_pin(1, 71, 35)
    draw_pin(2, 58, 24)
    draw_pin(3, 32, 49)
    draw_pin(4, 121, 24)
    draw_pin(5, 145, -37)
    draw_pin(6, -4, 40)
    draw_pin(7, 34.5, 31.5)
    draw_pin(8, 47, 25, nudge=(-18, 18))
    draw_pin(9, 96, 20)
    draw_pin(10, -74, 41)
    text("1 AFGHAN 2 GULF 3 UKRAINE 4 TAIWAN 5 VICT", 8, 394, 2, INK)
    text("6 SPAIN 7 GAZA 8 SAUDI 9 MYANMAR 10 MARKETS", 8, 412, 2, INK)


# ---------------------------------------------------------- timeline ------
def draw_timeline():
    text("THE DAY IN ORDER", 16, 442, 2, RED)
    dots = [330, 450, 570, 690, 810, 930]
    labels = ["AFGHAN BLAST", "TAIWAN VOTES", "GULF TANKER",
              "VICTORIA RESULT", "EU SUMMIT ENDS", "BLACK FRIDAY"]
    line(320, 458, 940, 458, INK)
    for i, dx in enumerate(dots):
        circle(dx, 458, 4, RED)
        if i % 2 == 0:
            text_center(labels[i], dx, 442, 2, INK)
        else:
            text_center(labels[i], dx, 460, 2, INK)


# -------------------------------------------------------------- grid ------
# (headline, summary) — 4 grid leads first, then 28 one-liners. 32 rows.
ITEMS = [
    ("3 UKRAINE: 1,246 DRONES DOWNED", "KYIV PROPOSES BLACK SEA CEASEFIRE"),
    ("6 SPAIN: SNAP ELECTION ON SUNDAY", "POLLS PUT PP AHEAD; PP+VOX MAY WIN MOST"),
    ("8 SAUDI DOWNS HOUTHI MISSILE", "THIRD WEAPON TYPE FIRED IN 72 HOURS"),
    ("10 MARKETS REBOUND ON BLACK FRIDAY", "S+P +1.6%, NASDAQ +2.3%, SALES $13BN"),
    ("EU SUMMIT ENDS WITH NO DEAL", "BUDGET TALKS RESUME IN DECEMBER"),
    ("GERMANY PASSES RECORD BUDGET", "556BN EUROS FOR 2027, 210BN BORROWED"),
    ("GERMANY BOOSTS DEFENCE SPENDING", "LARGEST SINCE THE COLD WAR"),
    ("UK ENERGY BILLS TO RISE 26%", "GAS SURGE AFTER IRAN WAR HITS BILLS"),
    ("BRENT CRUDE NEAR $91-97 A BARREL", "HOUTHI ATTACKS TIGHTEN SUPPLY"),
    ("NORSE ATLANTIC FILES BANKRUPT", "AIRLINE BLAMES FUEL COSTS OF WAR"),
    ("ZELENSKY: TRUMP-PUTIN FRIEND TALK", "IS STRANGE; URGES US TO PRESS RUSSIA"),
    ("KUSHNER-WITKOFF TALKS FAIL", "NO DEAL WITH PUTIN; LAND STALEMATE"),
    ("NETANYAHU OFFERS ROTATING PREMIERSHIP", "2 YEARS EACH TO EISENKOT; NO ANSWER"),
    ("FALKLANDS OIL DRILLING GOES AHEAD", "TRIBUNAL REJECTS ARGENTINA BID 18-3"),
    ("UGANDA TRIALS MRNA EBOLA VACCINE", "AFRICA'S FIRST, WITH MODERNA"),
    ("MEASLES DEATHS HIT HISTORIC LOW", "US, MEXICO, BOLIVIA LOSE ELIMINATION"),
    ("KENYA CULT LEADER CONVICTED AGAIN", "MACKENZIE GUILTY OVER 123 MORE DEATHS"),
    ("HUNGER TO DEEPEN IN 16 COUNTRIES", "UN WARNS SUDAN AND YEMEN HOTSPOTS"),
    ("THOUSANDS PROTEST IN ALBANIA", "DEMAND PM RAMA RESIGN; CLASHES"),
    ("CANADA UPHOLDS QUEBEC BILL 21", "TOP COURT BACKS SYMBOLS BAN"),
    ("ANCIENT HUMAN LINEAGE FOUND", "DENISOVAN REMAINS FOUND IN S CHINA"),
    ("US STORMS CUT POWER TO 700,000", "MACY'S PARADE POSTPONED TO SATURDAY"),
    ("UK PENSIONS DEPT HIT BY CYBER-ATTACK", "DWP SERVICES OFFLINE AFTER HACK"),
    ("N KOREA BLAMED FOR $6.3BN CRYPTO HEIST", "LAUNDERERS MOVING OCT 29 HAUL"),
    ("BRAZIL NAMES NEW FINANCE MINISTER", "LULA PICKS BANKER TRABUCO; REAL FALLS"),
    ("EL NINO RAINS FLOOD ECUADOR, PERU", "34 DEAD IN ECUADOR; 47,000 AFFECTED"),
    ("PERU HELICOPTER CRASH KILLS 8", "RESCUE CHOPPER DOWN; PILOT SOLE SURVIVOR"),
    ("US AIR FORCE CLOUD PLATFORM HACKED", "REPORTED BREACH; MILITARY DENIES ISSUES"),
    ("ESTONIA TO SHUT RUSSIA CROSSINGS", "ALL FIVE ROAD BORDERS CLOSE 1 DEC"),
    ("INDIA TO EXPAND PARLIAMENT TO 850", "WOMEN'S QUOTA PUSH; OPPOSITION TO FIGHT"),
    ("VENEZUELA TO LIFT OPPOSITION BANS", "MACHADO BACK; GONZALEZ TO RETURN"),
    ("KAMCHATKA HIT BY 6.7 QUAKE", "MAGNITUDE 6.7 STRIKES PENINSULA"),
]


def draw_grid():
    for i, (head, summ) in enumerate(ITEMS):
        col = i // 16
        row = i % 16
        x0 = 8 if col == 0 else 516
        y0 = 476 + row * 33
        if row % 2 == 0:
            rect(x0, y0, 500, 33, ROW_ALT)
        rect(x0 + 2, y0 + 6, 7, 7, RED)
        text15(head, x0 + 14, y0 + 1, NAVY)
        text15(summ, x0 + 14, y0 + 17, GREY)
        line(x0, y0 + 32, x0 + 500, y0 + 32, LIGHT_LINE)


def draw_footer():
    line(8, 1007, 1016, 1007, INK)
    text_center("SOURCES: BBC, REUTERS, THE GUARDIAN, AL JAZEERA, ONETURN",
                512, 1009, 2, GREY)


def main():
    rect(0, 0, W, H, PAPER)
    draw_header()
    draw_lead()
    draw_map()
    draw_scenes()
    draw_timeline()
    draw_grid()
    draw_footer()
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(outdir, exist_ok=True)
    stale = os.path.join(outdir, "entry.png")
    if os.path.exists(stale):
        os.remove(stale)
    with open(stale, "wb") as f:
        f.write(png_bytes())


if __name__ == "__main__":
    main()
