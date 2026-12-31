"""Draws the anime_oled frames and writes them to art.h.

Run after changing the art:  python gen_art.py
Frames are portrait, W x H pixels, 1 = lit. Only the standard library is used.
"""
import math
import os
import random

W, H = 32, 116


def new():
    return [[0] * W for _ in range(H)]


def px(f, x, y, v=1):
    x, y = int(round(x)), int(round(y))
    if 0 <= x < W and 0 <= y < H:
        f[y][x] = v


def poly(f, pts, v=1):
    ys = [p[1] for p in pts]
    for y in range(max(0, int(min(ys))), min(H, int(max(ys)) + 1)):
        for x in range(W):
            inside = False
            j = len(pts) - 1
            for i, (xi, yi) in enumerate(pts):
                xj, yj = pts[j]
                if (yi > y + 0.01) != (yj > y + 0.01) and x < (xj - xi) * (y + 0.01 - yi) / (yj - yi) + xi:
                    inside = not inside
                j = i
            if inside:
                f[y][x] = v


def line(f, x0, y0, x1, y1, v=1):
    n = int(max(abs(x1 - x0), abs(y1 - y0), 1))
    for i in range(n + 1):
        px(f, x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n, v)


def disc(f, cx, cy, r, v=1):
    for y in range(max(0, math.floor(cy - r)), min(H, math.ceil(cy + r) + 1)):
        for x in range(max(0, math.floor(cx - r)), min(W, math.ceil(cx + r) + 1)):
            if (x - cx) ** 2 + (y - cy) ** 2 <= r * r:
                f[y][x] = v


def ray(f, cx, cy, deg, d0, d1):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    line(f, cx + d0 * c, cy + d0 * s, cx + d1 * c, cy + d1 * s)


# ---- Shenron: typing collects the seven balls, then the dragon appears ----

BIG_STAR = [
    "    #    ",
    "    #    ",
    "   ###   ",
    "#########",
    " ####### ",
    "  #####  ",
    "  #####  ",
    " ### ### ",
    " #     # ",
]
STAR = [
    "   #   ",
    "   #   ",
    "#######",
    " ##### ",
    "  ###  ",
    " ## ## ",
    " #   # ",
]
SMALL_STAR = [
    "  #  ",
    "#####",
    " ### ",
    " # # ",
]
# Star shape and centers, relative to the middle of the ball
STARS = [
    (BIG_STAR, [(0, 0)]),
    (STAR, [(-5, 3), (5, -3)]),
    (STAR, [(0, -6), (-5, 4), (5, 4)]),
    (STAR, [(-5, -5), (5, -5), (-5, 5), (5, 5)]),
    (SMALL_STAR, [(0, -8), (-7, -2), (7, -2), (-4, 6), (4, 6)]),
    (SMALL_STAR, [(-4, -8), (4, -8), (-8, 0), (8, 0), (-4, 7), (4, 7)]),
    (SMALL_STAR, [(0, 0), (-4, -8), (4, -8), (-8, 0), (8, 0), (-4, 7), (4, 7)]),
]
# The same patterns as single dots, for the balls in the pile
DOTS = [
    [(0, 0)],
    [(-1, 1), (1, -1)],
    [(0, -2), (-2, 1), (2, 1)],
    [(-1, -1), (1, -1), (-1, 1), (1, 1)],
    [(0, -2), (-2, 0), (2, 0), (-1, 2), (1, 2)],
    [(-1, -2), (1, -2), (-3, 0), (3, 0), (-1, 2), (1, 2)],
    [(0, 0), (-1, -2), (1, -2), (-3, 0), (3, 0), (-1, 2), (1, 2)],
]
BALLS = 7
BIG_X, BIG_Y, BIG_R = 15.5, 40, 14.5
SLOTS = [(5, 101), (15, 101), (25, 101), (10, 110), (20, 110), (10, 92), (20, 92)]
SMALL_R = 4.3
PILE_TOP = 87

FILL_STEPS, SHIMMER_FRAMES, FOUND_FRAMES = 8, 2, 5
GLOW_FRAMES, BOLT_FRAMES, RISE_FRAMES = 8, 4, 14
HOLD_FRAMES, SCATTER_FRAMES = 8, 8


def small_ball(f, n, x, y, r=SMALL_R):
    disc(f, x, y, r + 1, 0)
    disc(f, x, y, r)
    for dx, dy in DOTS[n]:
        px(f, x + dx, y + dy, 0)


def pile(f, have):
    for n, (x, y) in enumerate(SLOTS):
        if n < have:
            small_ball(f, n, x, y)
        else:
            for a in range(0, 360, 45):
                ray(f, x, y, a, SMALL_R, SMALL_R)


def big_ball(f, n, fill):
    """Fills with light from the bottom; the stars invert as the level passes."""
    star = set()
    rows, spots = STARS[n]
    for sx, sy in spots:
        for y, row in enumerate(rows):
            for x, c in enumerate(row):
                if c == '#':
                    star.add((math.floor(BIG_X) + sx + x - len(row) // 2, BIG_Y + sy + y - len(rows) // 2))
    level = BIG_Y + BIG_R - 2 * BIG_R * fill
    for y in range(H):
        for x in range(W):
            d = math.hypot(x - BIG_X, y - BIG_Y)
            if d <= BIG_R:
                shade = math.hypot(x - BIG_X + 4, y - BIG_Y + 4) > BIG_R + 0.5 and (x + y) % 2
                lit = (y >= level and not shade) or d > BIG_R - 1.2
                f[y][x] = int(lit) ^ int((x, y) in star)


def collect_frame(n, step, i):
    f = new()
    big_ball(f, n, step / FILL_STEPS)
    rnd = random.Random(n * 100 + step * 10 + i)
    for _ in range(1 + step):
        a = rnd.uniform(0, 2 * math.pi)
        px(f, BIG_X + 19 * math.cos(a), BIG_Y + 21 * math.sin(a))
    pile(f, n)
    return f


def found_frame(n, i):
    f = new()
    pile(f, n)
    if i == 0:
        big_ball(f, n, 1)
        for a in range(0, 360, 20):
            ray(f, BIG_X, BIG_Y, a, 17, 21)
        return f
    t = i / (FOUND_FRAMES - 1)
    x, y = SLOTS[n]
    small_ball(f, n, BIG_X + (x - BIG_X) * t, BIG_Y + (y - BIG_Y) * t * t,
               BIG_R + (SMALL_R - BIG_R) * min(1, t * 1.3))
    return f


# Left half of the face, mirrored. '#' lit, '.' dark, ' ' leaves what is behind it
FACE = [
    "    #           ",
    "    ##          ",
    "  #  ##         ",
    "  ## ##         ",
    "   #####        ",
    "     ####       ",
    "       ###      ",
    "        ###    #",
    "        ### # ##",
    "  #      ### ###",
    "  ##    ########",
    "   ##  #########",
    " #  ## #########",
    " ## ##...#######",
    "  ## ###...#####",
    "   # #....#..###",
    " #  ##.##..#..##",
    " ## ###.#...####",
    "  ## ##########.",
    "   # .########.#",
    "  #  .#########.",
    "  ## .########.#",
    "   #  .#########",
    "      .#########",
    "     .####..####",
    "    .####...####",
    "    .####..#####",
    "    .###########",
    "    .##.########",
    "    .##.........",
    "    .#.##.##.###",
    "    ...#..#...#.",
    "     ...........",
    "     ....#..#...",
    "     .#.##.##.##",
    "      .#########",
    "       .########",
    "        ..######",
    "          ..#.##",
    "           .# ##",
    "            #  #",
]
FACE_Y = 1
NECK_Y, TAIL_Y = 32, 92


def spine(t, sway):
    """Center and half width of the body, t = 0 at the neck, 1 at the tail."""
    x = 15.5 + 7 * min(1, t * 2.2) * math.sin(2 * math.pi * 1.05 * t + sway)
    return x, NECK_Y + (TAIL_Y - NECK_Y) * t, 8.6 - 2.2 * t


def dragon(sway):
    f = new()
    n = 300
    pts = [spine(1 - k / n, sway) for k in range(n + 1)]
    for x, y, r in pts:
        disc(f, x, y, r)
    dist, plate, spike = 0, 0, 0
    for (x0, y0, _), (x, y, r) in zip(pts, pts[1:]):
        step = math.hypot(x - x0, y - y0)
        dist += step
        nx, ny = -(y - y0) / step, (x - x0) / step
        # dark seam between the back and the belly, plates across the belly
        px(f, x + nx * r * .1, y + ny * r * .1, 0)
        if dist - plate >= 4:
            plate = dist
            for q in range(int(r * 2)):
                px(f, x + nx * q / 2, y + ny * q / 2, 0)
        if dist - spike >= 7:
            spike = dist
            for w, reach in ((-1, 1), (0, 3), (1, 1)):
                for q in range(reach + 1):
                    px(f, x - nx * (r + q) - ny * w, y - ny * (r + q) + nx * w)
    face = [half + half[::-1] for half in FACE]
    # a dark edge separates the face from the body
    for y, row in enumerate(face):
        for x, c in enumerate(row):
            if c != ' ':
                for a in (-1, 0, 1):
                    for b in (-1, 0, 1):
                        px(f, x + a, FACE_Y + y + b, 0)
    for y, row in enumerate(face):
        for x, c in enumerate(row):
            if c != ' ':
                px(f, x, FACE_Y + y, c == '#')
    for side in (-1, 1):  # whiskers
        for k in range(40):
            t = k / 39
            x = 11.5 + 3.2 * math.sin(math.pi * min(1, t * 1.5) / 2) + .9 * math.sin(6 * t + sway * 4) * t
            px(f, 15.5 + side * x, FACE_Y + 26 + 28 * t)
    full_pile(f)
    return f


def full_pile(f):
    for y in range(PILE_TOP, H):
        f[y] = [0] * W
    pile(f, BALLS)


def glow_frame(i):
    f = new()
    pile(f, BALLS)
    d = 18 + (i * 5) % 20
    for a in range(180, 361, 15):
        ray(f, 15, 100, a, d, d + 3 + i)
    return f


def bolt_frame(i):
    f = new()
    rnd = random.Random(i + 3)
    x, y = 15.0, 0
    while y < PILE_TOP:
        nx, ny = 15 + rnd.uniform(-9, 9), min(y + rnd.randint(8, 14), PILE_TOP)
        for w in (-1, 0, 1):
            line(f, x + w, y, nx + w, ny)
        if rnd.random() < .6:
            line(f, nx, ny, nx + rnd.choice((-9, 9)), ny + 9)
        x, y = nx, ny
    pile(f, BALLS)
    return [[1 - v for v in row] for row in f] if i % 2 else f


def rise_frame(i, hold):
    drop = int((1 - (i + 1) / RISE_FRAMES) * PILE_TOP)
    f = ([[0] * W for _ in range(drop)] + [row[:] for row in hold[i % HOLD_FRAMES]])[:H]
    full_pile(f)
    return f


def scatter_frame(i):
    f = new()
    t = (i + 1) / SCATTER_FRAMES
    for n, (x, y) in enumerate(SLOTS):
        a = math.radians(-150 + 20 * n)
        small_ball(f, n, x + 60 * t * math.cos(a), y + 130 * t * math.sin(a))
    return f


# ---- Menacing: "go" characters drifting up ----

MENACE_LEVELS, MENACE_FRAMES = 3, 40


def go(f, cx, cy, s, tilt):
    """Slanted katakana 'go', about s pixels tall, with a dark edge around it."""
    def strokes(grow, v):
        g = grow
        shapes = [
            [(-.55, -.42), (.38, -.50), (.38, -.24), (-.55, -.16)],
            [(.12, -.48), (.38, -.50), (.36, .50), (.08, .50)],
            [(-.62, .22), (.36, .16), (.36, .46), (-.62, .50)],
            [(.46, -.62), (.58, -.66), (.66, -.36), (.52, -.32)],
            [(.68, -.68), (.80, -.72), (.88, -.42), (.74, -.38)],
        ]
        for sh in shapes:
            mx = sum(p[0] for p in sh) / 4
            my = sum(p[1] for p in sh) / 4
            pts = []
            for x, y in sh:
                x, y = x * s + g * (1 if x > mx else -1), y * s + g * (1 if y > my else -1)
                pts.append((cx + x - tilt * y, cy + y))
            poly(f, pts, v)
    strokes(1.3, 0)
    strokes(0, 1)


# (column, size, phase, lowest level it shows at)
GLYPHS = [(12, 18, .00, 0), (17, 11, .28, 1), (11, 14, .50, 1),
          (22, 10, .13, 2), (18, 17, .70, 2), (8, 9, .86, 2)]


def menace_frame(level, i):
    f = new()
    for n, (x, s, phase, need) in enumerate(GLYPHS):
        if level < need:
            continue
        t = (i / MENACE_FRAMES + phase) % 1
        y = H + s - t * (H + 2 * s)
        sway = 1.6 * math.sin(2 * math.pi * (2 * t + n * .3))
        shake = (i % 2) * (1 if n % 2 else -1) if level == 2 else 0
        go(f, x + sway + shake, y, s, .22)
    return f


COLLECT = [collect_frame(n, s, i) for n in range(BALLS) for s in range(FILL_STEPS)
           for i in range(SHIMMER_FRAMES)]
FOUND = [found_frame(n, i) for n in range(BALLS) for i in range(FOUND_FRAMES)]
HOLD = [dragon(.5 *math.sin(2 * math.pi * i / HOLD_FRAMES)) for i in range(HOLD_FRAMES)]
SUMMON = ([glow_frame(i) for i in range(GLOW_FRAMES)] + [bolt_frame(i) for i in range(BOLT_FRAMES)]
          + [rise_frame(i, HOLD) for i in range(RISE_FRAMES)])
SCATTER = [scatter_frame(i) for i in range(SCATTER_FRAMES)]
MENACE = [menace_frame(l, i) for l in range(MENACE_LEVELS) for i in range(MENACE_FRAMES)]


def packed(f):
    return [sum(row[x + b] << (7 - b) for b in range(8)) for row in f for x in range(0, W, 8)]


def array(name, frames):
    rows = ',\n'.join('    {' + ','.join('0x%02x' % b for b in packed(f)) + '}' for f in frames)
    return 'static const uint8_t %s[%d][ART_BYTES] = {\n%s};\n' % (name, len(frames), rows)


def main():
    out = [
        '/* Generated by gen_art.py, do not edit. */\n#pragma once\n\n#include <stdint.h>\n',
        '#define ART_H %d\n#define ART_BYTES (ART_H * %d)\n' % (H, W // 8),
        '#if defined(CONFIG_ANIME_OLED_SHENRON)',
        '#define BALLS %d\n#define FILL_STEPS %d\n#define SHIMMER_FRAMES %d\n#define FOUND_FRAMES %d'
        % (BALLS, FILL_STEPS, SHIMMER_FRAMES, FOUND_FRAMES),
        array('collect_art', COLLECT),
        array('found_art', FOUND),
        array('summon_art', SUMMON),
        array('hold_art', HOLD),
        array('scatter_art', SCATTER),
        '#else\n#define MENACE_FRAMES %d' % MENACE_FRAMES,
        array('menace_art', MENACE),
        '#endif\n',
    ]
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'art.h')
    with open(path, 'w', newline='\n') as fh:
        fh.write('\n'.join(out))


if __name__ == '__main__':
    main()
