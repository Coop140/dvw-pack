"""Makes every tileable texture the Live Training build uses (colour + OpenGL normal).

Run:  python textures.py <out_dir>
Nothing is downloaded. Seeds are fixed, so the same files come out every time.
TILE holds the real-world size (metres) one repeat covers.
"""
import os
import sys
import numpy as np
import cv2
from scipy.spatial import cKDTree

TILE = {
    "gravel": (3.0, 3.0), "dirt": (4.0, 4.0), "grass": (4.0, 4.0), "concrete": (3.0, 3.0),
    "cmu": (1.6, 1.6), "brick": (1.72, 1.5), "mud": (3.0, 3.0), "stucco": (3.0, 3.0),
    "siding": (2.4, 1.6), "shingle": (2.0, 2.0), "corrugated": (2.0, 4.0), "planks": (1.6, 2.4),
    "plywood": (2.44, 2.44), "tile": (1.2, 1.2), "woodfloor": (1.6, 1.6), "carpet": (1.0, 1.0),
    "rooffelt": (4.0, 4.0), "paint": (2.0, 2.0), "rust": (2.0, 2.0), "bark": (1.0, 1.0), "claytile": (1.6, 1.6),
    "panel": (4.8, 4.8), "board": (3.0, 3.0), "stone": (3.0, 3.0), "batten": (1.2, 2.4), "plate": (6.0, 6.0),
}


def norm(a):
    a = a - a.min()
    return a / (a.max() + 1e-9)


def noise(h, w, seed, lo=1, hi=None, beta=1.6, aniso=(1, 1)):
    """Tileable noise: random phases, 1/f^beta falloff between lo and hi cycles per tile."""
    rng = np.random.default_rng(seed)
    fy = np.fft.fftfreq(h) * h * aniso[0]
    fx = np.fft.rfftfreq(w) * w * aniso[1]
    r = np.sqrt(fy[:, None] ** 2 + fx[None, :] ** 2)
    amp = np.where(r < lo, 0, 1 / np.maximum(r, 1) ** beta)
    if hi:
        amp *= np.exp(-(r / hi) ** 4)
    ph = np.exp(2j * np.pi * rng.random(amp.shape))
    return norm(np.fft.irfft2(amp * ph, s=(h, w)))


def cells(h, w, n, seed, aspect=1.0):
    """Tileable Voronoi: distance to nearest edge (0 at edge), distance to centre, cell id."""
    rng = np.random.default_rng(seed)
    g = int(round(np.sqrt(n)))
    p = (np.stack(np.meshgrid(np.arange(g), np.arange(g)), -1).reshape(-1, 2) + rng.random((g * g, 2))) / g
    off = np.array([[i, j] for i in (-1, 0, 1) for j in (-1, 0, 1)])
    q = (p[None] + off[:, None]).reshape(-1, 2) * [aspect, 1]
    idx = np.tile(np.arange(len(p)), 9)
    yy, xx = np.mgrid[0:h, 0:w]
    pts = np.stack([(xx + .5) / w * aspect, (yy + .5) / h], -1).reshape(-1, 2)
    d, i = cKDTree(q).query(pts, k=2, workers=-1)
    return ((d[:, 1] - d[:, 0]) * g).reshape(h, w), (d[:, 0] * g).reshape(h, w), idx[i[:, 0]].reshape(h, w)


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def ramp(t, *cols):
    """Blend through sRGB colours by t in 0..1."""
    c = np.array(cols, float) / 255
    x = np.clip(t, 0, 1) * (len(c) - 1)
    i = np.minimum(x.astype(int), len(c) - 2)
    f = (x - i)[..., None]
    return c[i] * (1 - f) + c[i + 1] * f


def mix(a, b, t):
    t = np.asarray(t)
    return a * (1 - t[..., None]) + b * t[..., None]


def solid(h, w, *c):
    return np.ones((h, w, 3)) * np.array(c) / 255


def stones(h, w, n, seed, cover, cols, dome=1.0):
    """One layer of loose stones. Returns colour, height, mask."""
    rng = np.random.default_rng(seed)
    e, d, i = cells(h, w, n, seed)
    keep = rng.random(i.max() + 1) < cover
    size = rng.uniform(.55, 1, i.max() + 1)
    m = ss(.02, .22, e) * keep[i] * ss(size[i] * .62, size[i] * .40, d)
    col = np.array(cols, float) / 255
    c = col[rng.integers(0, len(col), i.max() + 1)] * rng.uniform(.78, 1.12, (i.max() + 1, 1))
    return c[i], np.sqrt(np.clip(m, 0, 1)) * dome * (.6 + .4 * size[i]), m


def gravel(n=2048):
    g = noise(n, n, 1, 2, 700, 1.0)
    big = noise(n, n, 2, 1, 6, 1.4)
    col = ramp(g * .7 + big * .3, (104, 94, 80), (140, 128, 110), (164, 152, 134))
    hgt = g * .12
    pal = [(150, 143, 132), (120, 114, 106), (171, 163, 150), (138, 124, 106), (98, 94, 90), (178, 170, 160)]
    for cnt, cov, amp, sd in ((60000, .75, .16, 3), (22000, .55, .3, 4), (6500, .34, .5, 5), (1500, .10, .8, 6)):
        c, hh, m = stones(n, n, cnt, sd, cov, pal, amp)
        col = mix(col, c * (.86 + .28 * g[..., None]), m)
        hgt = np.maximum(hgt, hh * (m > .05) + hgt * .3)
    col *= (.62 + .38 * ss(0, .38, hgt))[..., None]
    return col, hgt, 2.6


def dirt(n=2048):
    a, b, f = noise(n, n, 11, 1, 10, 1.3), noise(n, n, 12, 3, 300, 1.2), noise(n, n, 13, 60, 900, .4)
    col = ramp(a * .5 + b * .5, (116, 94, 70), (142, 119, 91), (165, 143, 113))
    col *= (.88 + .24 * f)[..., None]
    hgt = b * .5 + f * .10
    bury = ss(.36, .60, noise(n, n, 17, 24, 420, .9))                  # stones sit half in the dust, so none is a clean disc
    for cnt, cov, amp, sd in ((26000, .16, .08, 14), (5200, .07, .16, 15), (1100, .03, .26, 16)):     # grit and a few small stones, dusty
        c, hh, m = stones(n, n, cnt, sd, cov, [(138, 118, 92), (122, 104, 81), (148, 129, 102), (110, 96, 78)], amp)
        m, hh = m * bury, hh * bury
        col = mix(col, c * (.9 + .2 * f[..., None]), m * .8)
        hgt = hgt + hh * .6
    return col, hgt, 1.6


def grass(n=2048):
    rng = np.random.default_rng(21)
    a, b = noise(n, n, 22, 1, 8, 1.2), noise(n, n, 23, 4, 80, 1.0)
    col = ramp(a * .4 + b * .6, (52, 50, 30), (70, 72, 38), (88, 86, 48)) * 255
    col = np.clip(col, 0, 255).astype(np.uint8).copy()
    hgt = np.zeros((n, n), np.uint8)
    pal = [(72, 88, 38), (92, 104, 48), (110, 116, 58), (134, 128, 76), (58, 74, 32), (150, 140, 92)]
    k = 52000
    x, y = rng.integers(0, n, k), rng.integers(0, n, k)
    an, ln = rng.uniform(0, 6.28, k), rng.uniform(18, 52, k)
    z = np.sort(rng.integers(40, 255, k))
    for i in range(k):
        dx, dy = np.cos(an[i]) * ln[i], np.sin(an[i]) * ln[i]
        c = np.array(pal[rng.integers(0, 6)]) * (.55 + .5 * z[i] / 255)
        for ox in (0, n if x[i] + dx < 0 else -n if x[i] + dx >= n else 0):
            for oy in (0, n if y[i] + dy < 0 else -n if y[i] + dy >= n else 0):
                p = (int(x[i] + ox), int(y[i] + oy)), (int(x[i] + dx + ox), int(y[i] + dy + oy))
                cv2.line(col, *p, tuple(float(v) for v in c), 2, cv2.LINE_AA)
                cv2.line(hgt, *p, int(z[i]), 2)
                if oy == 0 and not (y[i] + dy < 0 or y[i] + dy >= n):
                    break
            if ox == 0 and not (x[i] + dx < 0 or x[i] + dx >= n):
                break
    return col / 255., hgt / 255., 1.6


def concrete(n=2048):
    a, b, f = noise(n, n, 31, 1, 7, 1.4), noise(n, n, 32, 4, 120, 1.1), noise(n, n, 33, 80, 900, .3)
    col = ramp(a * .55 + b * .45, (128, 124, 116), (156, 152, 143), (178, 174, 166))
    col *= (.93 + .14 * f)[..., None]
    e, d, i = cells(n, n, 9000, 34)
    pit = (np.random.default_rng(35).random(i.max() + 1) < .16)[i] * ss(.22, .06, d)
    col *= (1 - .38 * pit)[..., None]
    return col, b * .10 + f * .05 - pit * .5, 1.0


def blocks(h, w, bw, bh, mortar, seed, cols, mcol, jit=.10, rough=.12, bond=.5):
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    row = (yy // bh).astype(int)
    xs = (xx + (row % 2) * bw * bond) % w
    colm = (xs // bw).astype(int)
    fx, fy = xs % bw, yy % bh
    wob = (noise(h, w, seed + 1, 8, 200, 1.0) - .5) * mortar * .9
    ed = np.minimum(np.minimum(fx, bw - fx), np.minimum(fy, bh - fy)) + wob
    m = ss(mortar * .35, mortar * .75, ed)
    k = row * 97 + colm
    tab = rng.uniform(1 - jit, 1 + jit, k.max() + 1)
    pick = np.array(cols, float)[rng.integers(0, len(cols), k.max() + 1)] / 255
    n1, n2 = noise(h, w, seed + 2, 3, 80, 1.1), noise(h, w, seed + 3, 60, 500, .4)
    face = pick[k] * tab[k][..., None] * (.86 + .28 * n1[..., None]) * (.94 + .12 * n2[..., None])
    mc = solid(h, w, *mcol) * (.85 + .3 * n1[..., None])
    return mix(mc, face, m), m * .6 + n1 * rough + n2 * .08 + (tab[k] - 1) * .3 * m


def cmu(n=1024):
    c, h = blocks(n, n, n // 4, n // 8, 7, 41, [(158, 154, 145), (149, 145, 137), (166, 161, 151)], (136, 132, 124), .06)
    return c, h, 1.3


def brick(n=1024):
    c, h = blocks(n, n, n / 8, n / 20, 6, 45, [(146, 78, 58), (128, 66, 50), (158, 92, 68), (116, 62, 50), (138, 84, 66)],
                  (168, 158, 144), .13, .2)
    return c, h, 1.5


def mud(n=2048):
    a, b, f = noise(n, n, 51, 1, 6, 1.3), noise(n, n, 52, 3, 90, 1.2), noise(n, n, 53, 50, 900, .5)
    col = ramp(a * .5 + b * .5, (146, 119, 89), (171, 143, 110), (190, 164, 130))
    col *= (.92 + .16 * f)[..., None]
    u8 = np.clip(col * 255, 0, 255).astype(np.uint8).copy()
    rng = np.random.default_rng(54)
    straw = np.zeros((n, n), np.uint8)
    for _ in range(5200):
        x, y, t, l = rng.integers(0, n), rng.integers(0, n), rng.uniform(0, 3.14), rng.uniform(8, 30)
        q = (int(x + np.cos(t) * l), int(y + np.sin(t) * l))
        cv2.line(u8, (int(x), int(y)), q, (206, 184, 146) if rng.random() < .7 else (118, 94, 68), 1, cv2.LINE_AA)
        cv2.line(straw, (int(x), int(y)), q, 255, 1)
    crack = 0                                          # thin shrinkage cracks that wander, in patches: a few long ones, more fine ones
    for k, (count, bend, width, dark, lo) in enumerate(((60, 150, .010, .50, .50), (420, 70, .022, .26, .54))):
        yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
        yy, xx = [(q + (noise(n, n, 200 + 2 * k + j, 2, 70, 1.75) - .5) * bend).astype(np.float32) % n for j, q in enumerate((yy, xx))]
        e = cv2.remap(cells(n, n, count, 55 + k)[0].astype(np.float32), xx, yy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
        crack = np.maximum(crack, dark * ss(width, 0, e) * ss(lo, lo + .16, noise(n, n, 210 + k, 1, 6, 1.2)))
    col = u8 / 255. * (1 - crack)[..., None]
    return col, b * .75 + f * .08 + straw / 255. * .05 - crack * .6, 1.7


def stucco(n=1024):
    a, b, f = noise(n, n, 61, 1, 6, 1.4), noise(n, n, 62, 3, 60, 1.2), noise(n, n, 63, 90, 480, .1)
    col = ramp(a * .5 + b * .5, (196, 192, 184), (216, 213, 206), (230, 228, 222)) * (.96 + .08 * f)[..., None]
    return col, f * .5 + b * .2, .9


def siding(n=1024):
    h, w = n, n
    yy = np.mgrid[0:h, 0:w][0].astype(float)
    bh = h / 8
    fy = (yy % bh) / bh
    g = noise(h, w, 71, 2, 300, 1.0, (.08, 1))
    a = noise(h, w, 72, 1, 6, 1.3)
    shade = 1 - .55 * ss(.93, 1.0, fy) - .10 * ss(.10, 0, fy)
    row = np.random.default_rng(73).uniform(.97, 1.03, 8)[(yy // bh).astype(int)]
    col = solid(h, w, 222, 220, 215) * (shade * row * (.95 + .06 * g + .05 * a))[..., None]
    return col, fy * .9 + g * .03, 3.0


def shingle(n=1024):
    rng = np.random.default_rng(81)
    yy, xx = np.mgrid[0:n, 0:n].astype(float)
    rows, tab = 14, 6
    bh, bw = n / rows, n / tab
    r = (yy // bh).astype(int)
    xs = (xx + rng.uniform(0, bw, rows)[r]) % n
    c = (xs // bw).astype(int)
    fy, fx = (yy % bh) / bh, (xs % bw)
    k = r * 31 + c
    tone = rng.uniform(.74, 1.16, k.max() + 1)[k]
    grit = noise(n, n, 82, 60, 512, .1)
    slot = ss(3, 6, np.minimum(fx, bw - fx))
    col = solid(n, n, 98, 94, 90) * (tone * (.74 + .5 * grit) * (.62 + .38 * slot) * (1 - .5 * ss(.90, 1, fy)))[..., None]
    return col, fy * .7 + slot * .3 + grit * .22, 1.8


def corrugated(n=1024):
    h, w = 2 * n, n
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    p = (xx / w * 10) % 1
    prof = ss(.08, .20, p) * ss(.62, .50, p)
    a, st = noise(h, w, 91, 1, 8, 1.3), noise(h, w, 92, 3, 260, 1.0, (1, .10))
    seam = ss(8, 0, yy % (h / 2))
    col = solid(h, w, 206, 208, 208) * (.88 + .10 * a + .10 * st - .14 * seam)[..., None]
    col *= (.90 + .12 * prof)[..., None]
    return col, prof * 1.0 + st * .02, 5.0


def boards(h, w, k, seed, cols, gap=3, along=0):
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(float)
    bw = w / k
    i = (xx // bw).astype(int)
    f = xx % bw
    ed = ss(0, gap, np.minimum(f, bw - f))
    g = noise(h, w, seed + 1, 2, 500, .9, (1, .05))
    ring = np.sin((g * 26 + rng.uniform(0, 9, k)[i])) * .5 + .5
    col = np.array(cols, float)[rng.integers(0, len(cols), k)][i] / 255 * rng.uniform(.88, 1.1, k)[i][..., None]
    return col * (.80 + .16 * g + .14 * ring)[..., None] * (.40 + .60 * ed)[..., None], ed * .7 + ring * .06 + g * .1


def planks(n=1024):
    c, h = boards(int(n * 1.5), n, 8, 101, [(150, 124, 92), (134, 110, 82), (164, 140, 106), (124, 104, 80)])
    return c, h, 1.6


def woodfloor(n=1024):
    c, h = boards(n, n, 10, 105, [(140, 98, 62), (126, 86, 54), (152, 108, 70)], 2)
    return c, h, .7


def plywood(n=1024):
    yy, xx = np.mgrid[0:n, 0:n].astype(float)
    a, g = noise(n, n, 111, 1, 8, 1.2), noise(n, n, 112, 2, 400, .9, (1, .07))
    seam = ss(0, 3, np.minimum(xx % (n / 2), n / 2 - xx % (n / 2)))
    knots = ss(.80, .94, noise(n, n, 113, 5, 26, .3))
    col = ramp(a * .4 + g * .6, (176, 142, 98), (196, 163, 116), (212, 182, 136))
    col = mix(col, solid(n, n, 124, 88, 56), knots * .7) * (.50 + .50 * seam)[..., None]
    return col, seam * .5 + g * .10, .9


def tile(n=1024):
    c, h = blocks(n, n, n / 4, n / 4, 5, 121, [(196, 190, 178), (190, 184, 172), (202, 196, 185)], (128, 122, 112), .03, .02, 0)
    return c, h, .7


def carpet(n=1024):
    f, a = noise(n, n, 131, 90, 512, .1), noise(n, n, 132, 1, 10, 1.2)
    return solid(n, n, 150, 146, 140) * (.70 + .5 * f + .08 * a)[..., None], f, 1.0


def rooffelt(n=1024):
    a, b, f = noise(n, n, 141, 1, 6, 1.2), noise(n, n, 142, 3, 80, 1.1), noise(n, n, 143, 70, 512, .1)
    yy, xx = np.mgrid[0:n, 0:n].astype(float)
    seam = ss(5, 0, np.abs((xx + (b - .5) * 8) % (n / 4) - n / 8))
    col = ramp(a * .6 + b * .4, (92, 90, 86), (122, 119, 112), (150, 146, 137)) * (.86 + .26 * f - .26 * seam)[..., None]
    return col, f * .3 + seam * .4, 1.0


def paint(n=1024):
    a, st = noise(n, n, 151, 1, 8, 1.3), noise(n, n, 152, 3, 200, 1.1, (1, .16))
    sc = ss(.80, .90, noise(n, n, 153, 6, 300, .8))
    col = solid(n, n, 224, 224, 222) * (.90 + .10 * a + .06 * st)[..., None]
    return mix(col, solid(n, n, 120, 112, 104), sc * .22), st * .05 + a * .05, .5


def rust(n=1024):
    a, b = noise(n, n, 161, 1, 12, 1.2), noise(n, n, 162, 3, 260, 1.0)
    dr = noise(n, n, 163, 3, 260, 1.0, (1, .12))
    m = ss(.50, .66, a * .55 + b * .30 + dr * .22)
    base = solid(n, n, 210, 208, 204) * (.88 + .16 * b)[..., None]
    rst = ramp(b, (72, 40, 26), (122, 66, 36), (156, 92, 52))
    return mix(base, rst, m), b * .2 + m * .3, 1.0


def plate(n=2048):
    """Painted ship plate: welded strakes 2 m high, small rust spots that gather at the seams, faint runs below them."""
    rng = np.random.default_rng(211)
    a, b, f = noise(n, n, 212, 1, 7, 1.2), noise(n, n, 213, 5, 60, .9), noise(n, n, 214, 40, 420, .35)
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)
    s = n / 3
    row = (yy // s).astype(int) % 3
    off = rng.uniform(0, n, 3)[row]
    d = np.minimum(np.abs((yy + s / 2) % s - s / 2), np.abs((xx - off + n / 2) % n - n / 2))
    weld, near = ss(7, 1, d), np.exp(-d / 60)
    spot = ss(.655, .74, f * .52 + b * .42 + near * .11 + a * .05)
    run, w = np.zeros((n, n), np.float32), spot.astype(np.float32)
    for k in range(1, 90):
        run = np.maximum(run * .965, np.roll(w, k * 3, 0) * .965 ** k) if k % 3 == 0 else run
    run = cv2.GaussianBlur(run, (0, 0), 2.2)
    base = solid(n, n, 206, 205, 202) * (.86 + .14 * a + .08 * b)[..., None]
    col = mix(base, solid(n, n, 118, 74, 48), np.clip(run * 1.3, 0, 1) * .5)
    col = mix(col, ramp(f, (74, 44, 30), (112, 64, 38), (140, 86, 52)), spot * .9)
    return col * (1 - .07 * weld)[..., None], weld * .30 + a * 1.4 + b * .10 - spot * .1, 2.0


def claytile(n=1024):
    """Barrel roof tiles, eight across and four courses per repeat."""
    rng = np.random.default_rng(181)
    yy, xx = np.mgrid[0:n, 0:n].astype(float)
    bw, bh = n / 8, n / 4
    fx, fy = (xx % bw) / bw, (yy % bh) / bh
    arch = np.sqrt(np.clip(1 - (2 * fx - 1) ** 2, 0, 1))
    k = (yy // bh).astype(int) * 8 + (xx // bw).astype(int)
    pal = np.array([(176, 96, 62), (190, 112, 74), (158, 82, 54), (200, 128, 90), (168, 102, 78)]) / 255.
    g, m = noise(n, n, 182, 3, 200, 1.0), noise(n, n, 183, 1, 8, 1.2)
    col = pal[rng.integers(0, 5, 32)][k] * (rng.uniform(.84, 1.12, 32)[k] * (.80 + .30 * g) * (.45 + .55 * arch) * (1 - .45 * ss(.90, 1, fy)))[..., None]
    col = mix(col, solid(n, n, 92, 84, 70), .45 * ss(.62, .9, m))
    return col, arch * .8 + fy * .2, 6.0


def bark(n=1024):
    a, b = noise(n, n, 171, 2, 260, .9, (1, .22)), noise(n, n, 172, 4, 300, .8)
    r = np.abs(a - .5) * 2
    return ramp(r * .7 + b * .3, (48, 38, 30), (86, 72, 58), (124, 108, 90)), r + b * .2, 3.0


def panel(n=2048):
    """Flat metal cassettes 2.4 x 1.2 m with thin shadow joints. Neutral grey, tinted by the material."""
    h = np.ones((n, n))
    tone = np.random.default_rng(91).uniform(.93, 1.05, (4, 2))
    c = np.repeat(np.repeat(tone, n // 4, 0), n // 2, 1)
    j = np.ones((n, n))
    px = n / 4800                                  # pixels per millimetre
    for i in range(4):
        y = i * n // 4
        j[y:y + max(3, int(14 * px))] = 0
    for i in range(2):
        x = i * n // 2
        j[:, x:x + max(3, int(14 * px))] = 0
    e = cv2.GaussianBlur(j, (0, 0), 1.2)
    c = c * (.975 + .05 * noise(n, n, 92, 2, 60, 1.2)) * (.985 + .03 * noise(n, n, 93, 60, 900, .5))
    c = .62 * c * (.12 + .88 * e)
    return solid(n, n, 255, 255, 255) * c[..., None], e * .6 + h * .4, 1.2


def board(n=2048):
    """Board-marked concrete: 0.15 m boards, bolt holes, soft tone changes."""
    k, r = 20, np.random.default_rng(95)
    bh = n // k
    tone = np.repeat(np.repeat(r.uniform(.90, 1.08, (k + 1, 1)), bh, 0), n, 1)[:n]
    grain = noise(n, n, 96, 3, 420, .9, aniso=(.16, 5))
    j = np.ones((n, n))
    for i in range(k):
        j[i * bh:i * bh + 3] = 0
    for i in range(k):
        x = int(r.integers(0, n))
        j[i * bh:(i + 1) * bh, x:x + 3] = .25
    j = cv2.GaussianBlur(j, (0, 0), 1.0)
    pits = ss(.80, .86, noise(n, n, 97, 60, 500, .3))
    t = (.80 + .26 * noise(n, n, 98, 2, 24, 1.3)) * tone * (.93 + .14 * grain) * (.72 + .28 * j) * (1 - .35 * pits)
    for y in (n // 4, 3 * n // 4):
        for x in (n // 4, 3 * n // 4):
            cv2.circle(t, (x, y), 9, .28, -1, cv2.LINE_AA)
    return solid(n, n, 153, 153, 150) * t[..., None], .55 * j + .30 * grain * j - .3 * pits, 2.2


def stone(n=2048):
    """Split-face ledge stone: thin courses of long stones, warm and cool greys mixed."""
    r = np.random.default_rng(101)
    t, h, w_ = np.zeros((n, n)), np.zeros((n, n)), np.zeros((n, n))
    y = 0
    rows = r.choice([56, 72, 88, 104, 132], 31, p=[.22, .28, .24, .16, .10]).astype(float)
    rows = [int(v) for v in np.round(rows * n / rows.sum())]
    rows[-1] += n - sum(rows)
    for q in rows:
        x0, x = int(r.integers(0, n)), 0
        while x < n:
            w = int(r.integers(110, 430))
            if n - x - w < 100:
                w = n - x
            ix = (np.arange(x + 3, x + w - 3) + x0) % n
            t[y + 2:y + q - 2, ix], h[y + 2:y + q - 2, ix], w_[y + 2:y + q - 2, ix] = r.uniform(.52, 1.22), r.uniform(.25, 1.0), r.uniform(0, 1)
            x += w
        y += q
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32)      # hand-laid: joints wander a little
    dx, dy = ((noise(n, n, 104 + i, 3, 60, 1.0) - .5) * v for i, v in enumerate((18, 13)))
    at = (((yy + dy) % n).astype(int) % n, ((xx + dx) % n).astype(int) % n)
    t, h, w_ = t[at], h[at], w_[at]
    m = cv2.GaussianBlur((h > 0).astype(np.float64), (0, 0), 2.2)
    rough, fine = noise(n, n, 102, 5, 200, .95, (.5, 1)), noise(n, n, 103, 40, 900, .6)
    H = (cv2.GaussianBlur(h, (0, 0), 2.2) * .55 + rough * .60 + fine * .12) * ss(.25, .95, m)
    warm, cool = np.array([168, 146, 122.]), np.array([142, 140, 138.])
    k = cv2.GaussianBlur(w_, (0, 0), 1.5)[..., None]
    c = (cool * (1 - k) + warm * k) / 255 * (cv2.GaussianBlur(t, (0, 0), 1.5) * (.74 + .40 * rough + .10 * fine) * (.30 + .70 * ss(.15, .85, m)))[..., None]
    return c, H, 4.2


def batten(n=1024):
    """Board and batten steel: flat pans 0.4 m wide with a raised seam between them. Neutral grey."""
    w, hh = n, 2 * n
    xx = np.mgrid[0:hh, 0:w][1].astype(float)
    p = (xx / w * 3 % 1) * 400                      # millimetres across one pan
    seam = ss(0, 5, p) * ss(38, 33, p)
    a, st = noise(hh, w, 171, 1, 8, 1.3), noise(hh, w, 172, 3, 200, 1.1, (1, .12))
    pan = noise(hh, w, 173, 1, 5, 1.6, (.4, 1))
    v = .60 * (.93 + .07 * a + .05 * st) * (1 - .22 * ss(46, 38, p) * ss(33, 38, p)) * (1 + .06 * seam)
    return np.repeat(v[..., None], 3, 2), seam + pan * .10 + st * .012, 3.2


def normal_map(h, tile_m, strength):
    """Height 0..1 -> OpenGL normal map; strength is the relief in centimetres."""
    hh, ww = h.shape
    k = strength / 100
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * k / (2 * tile_m[0] / ww)
    dy = (np.roll(h, 1, 0) - np.roll(h, -1, 0)) * k / (2 * tile_m[1] / hh)
    nz = 1 / np.sqrt(dx ** 2 + dy ** 2 + 1)
    return np.stack([-dx * nz, -dy * nz, nz], -1) * .5 + .5


def write(path, rgb):
    cv2.imwrite(path, (np.clip(rgb, 0, 1)[..., ::-1] * 255 + .5).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 1])


def chainlink(out, n=512):
    """Wire mesh with see-through gaps: 5 cm diamonds, 0.4 m per repeat."""
    s = n * 4
    im = np.zeros((s, s), np.uint8)
    st = s // 8
    for i in range(-9, 18):
        cv2.line(im, (i * st, 0), (i * st + s, s), 255, 26, cv2.LINE_AA)
        cv2.line(im, (i * st, 0), (i * st - s, s), 255, 26, cv2.LINE_AA)
    a = cv2.resize(im, (n, n), interpolation=cv2.INTER_AREA)
    rgba = np.dstack([np.full((n, n), v, np.uint8) for v in (150, 152, 152)] + [a])
    cv2.imwrite(os.path.join(out, "chainlink.png"), rgba)


def mesh_panel(out, n=1024):
    """Welded fence mesh, 50 x 200 mm openings, 6 mm wire. 0.4 m per repeat."""
    a = np.zeros((n, n), np.uint8)
    mm = n / 400
    for i in range(8):
        x = int((i + .5) * n / 8)
        a[:, max(0, int(x - 2.6 * mm)):int(x + 2.6 * mm)] = 255
    for i in range(2):
        for d in (-7, 7):
            y = int((i + .5) * n / 2 + d * mm)
            a[max(0, int(y - 3 * mm)):int(y + 3 * mm)] = 255
    a = cv2.GaussianBlur(a, (0, 0), .8)
    cv2.imwrite(os.path.join(out, "meshpanel.png"), np.dstack([np.full((n, n), 120, np.uint8)] * 3 + [a]))


def bridge_screens(out, w=640, h=420):
    """Pictures for the ship's bridge desk, 4 x 2 tiles: radar, chart, engine, alarms, depth, steering, chart, engine."""
    rng = np.random.default_rng(71)
    back, line, dim, soft, warm = (17, 15, 13), (196, 204, 188), (96, 104, 88), (60, 64, 52), (60, 150, 235)          # BGR
    im = np.full((2 * h, 4 * w, 3), back, np.uint8)
    word = lambda t, s, x, y, c=line, k=1: cv2.putText(t, s, (x, y), cv2.FONT_HERSHEY_DUPLEX, .62 * k, c, 1, cv2.LINE_AA)

    def radar(t):
        c = (w // 2 - 60, h // 2)
        cv2.ellipse(t, c, (180, 180), 0, 250, 292, soft, -1, cv2.LINE_AA)
        for r in (60, 120, 180):
            cv2.circle(t, c, r, dim, 1, cv2.LINE_AA)
        for a in range(0, 360, 30):
            p = np.array([np.cos(np.radians(a)), np.sin(np.radians(a))])
            cv2.line(t, tuple((p * 172 + c).astype(int)), tuple((p * 188 + c).astype(int)), line, 1, cv2.LINE_AA)
        for _ in range(26):
            a, r = rng.uniform(3.4, 5.4), rng.uniform(95, 170)
            cv2.ellipse(t, (int(c[0] + r * np.cos(a)), int(c[1] + r * np.sin(a))), (int(rng.integers(3, 12)), 3), float(np.degrees(a) + 90), 0, 360, line, -1, cv2.LINE_AA)
        cv2.line(t, c, (c[0], c[1] - 180), line, 2, cv2.LINE_AA)
        for i, s in enumerate(("RADAR", "RANGE 6 NM", "HDG 274", "SPD 0.0")):
            word(t, s, w - 178, 60 + 40 * i, line if i == 0 else dim)

    def chart(t):
        x = np.arange(0, w + 8, 8)
        for k, c in enumerate((soft, dim, dim, dim)):
            y = 150 + 46 * k + 34 * np.sin(x / 90 + .5 * k) + 16 * np.sin(x / 31 + k)
            p = np.stack([x, y], -1).astype(np.int32)
            if k == 0:
                cv2.fillPoly(t, [np.vstack([p, [[w, 0], [0, 0]]])], soft, cv2.LINE_AA)
            cv2.polylines(t, [p], False, c, 1, cv2.LINE_AA)
        q = [(90, 380), (220, 330), (330, 346), (470, 300), (580, 322)]
        for a, b in zip(q, q[1:]):
            cv2.line(t, a, b, warm, 2, cv2.LINE_AA)
        for a in q:
            cv2.circle(t, a, 7, line, 1, cv2.LINE_AA)
        word(t, "CHART", 24, 44)

    def engine(t):
        for i in range(6):
            v = rng.uniform(.52, .72)
            cv2.rectangle(t, (40 + 58 * i, 110), (76 + 58 * i, 340), dim, 1), cv2.rectangle(t, (44 + 58 * i, int(336 - 222 * v)), (72 + 58 * i, 336), line, -1)
            word(t, str(i + 1), 52 + 58 * i, 372, dim)
        cv2.ellipse(t, (510, 220), (92, 92), 0, 150, 390, dim, 2, cv2.LINE_AA), cv2.ellipse(t, (510, 220), (92, 92), 0, 150, 262, line, 6, cv2.LINE_AA)
        word(t, "ENGINE", 24, 44), word(t, "RPM", 482, 232)

    def alarms(t):
        word(t, "ALARMS", 24, 44)
        for i in range(8):
            y = 90 + 38 * i
            cv2.rectangle(t, (28, y - 12), (44, y + 4), warm if i == 2 else dim, -1), cv2.rectangle(t, (64, y - 8), (64 + int(rng.integers(180, 420)), y), line if i == 2 else dim, -1)

    def depth(t):
        x = np.arange(0, w, 4)
        y = 250 + 40 * np.sin(x / 110) + 14 * np.sin(x / 23) + rng.uniform(-5, 5, len(x))
        for d, c in ((0, line), (16, dim), (40, soft)):
            cv2.polylines(t, [np.stack([x, y + d], -1).astype(np.int32)], False, c, 3 if d == 0 else 6, cv2.LINE_AA)
        word(t, "DEPTH", 24, 44), word(t, "18.4 M", 24, 92, line, 1.5)

    def steering(t):
        c = (w // 2, 130)
        cv2.ellipse(t, c, (210, 210), 0, 30, 150, dim, 2, cv2.LINE_AA)
        for a in range(30, 151, 15):
            p = np.array([np.cos(np.radians(a)), np.sin(np.radians(a))])
            cv2.line(t, tuple((p * 196 + c).astype(int)), tuple((p * 212 + c).astype(int)), line, 2, cv2.LINE_AA)
        cv2.line(t, c, (c[0] + 22, c[1] + 188), line, 3, cv2.LINE_AA), word(t, "RUDDER", 24, 44), word(t, "274", c[0] - 44, 88, line, 2)

    for i, f in enumerate((radar, chart, engine, alarms, depth, steering, chart, engine)):
        t = np.full((h, w, 3), back, np.uint8)
        f(t)
        im[i // 4 * h:(i // 4 + 1) * h, i % 4 * w:(i % 4 + 1) * w] = t
    cv2.imwrite(os.path.join(out, "bridge_screens.png"), im)


def main(out):
    os.makedirs(out, exist_ok=True)
    for k, sz in TILE.items():
        p = os.path.join(out, k + "_col.png")
        if os.path.exists(p):
            continue
        c, h, s = globals()[k]()
        write(p, c)
        write(os.path.join(out, k + "_nrm.png"), normal_map(h, sz, s))
    chainlink(out)
    mesh_panel(out)
    bridge_screens(out)


if __name__ == "__main__":
    main(sys.argv[1])
