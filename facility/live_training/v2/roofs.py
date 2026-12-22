"""Pitched, saw-tooth and portal roofs."""
import math
from mathutils import Vector

T = .13                              # roof build-up thickness


def _slab(mb, quad, cover, under, edge, t=T):
    """Sloped roof plate from its lower-face corners (eave a, eave b, ridge c, ridge d)."""
    a, b, c, d = [Vector(p) for p in quad]
    n = (b - a).cross(d - a).normalized()
    if n.z < 0:
        n = -n
    A, B, C, D = [p + n * t for p in (a, b, c, d)]
    mb.face([tuple(p) for p in (A, B, C, D)], cover, n)
    mb.face([tuple(p) for p in (a, b, c, d)], under, -n)
    ctr = (a + b + c + d) / 4
    for p, q, P, Q in ((a, b, A, B), (b, c, B, C), (c, d, C, D), (d, a, D, A)):
        mb.face([tuple(p), tuple(q), tuple(Q), tuple(P)], edge, (p + q) / 2 - ctr)




def gable(mb, x0, y0, x1, y1, z, ridge, pitch, over, cover, wall, trim="trim_white", ground=0, gut=True, ends=(True, True), pipes=None, vent=True):
    """Gable roof on the outer wall rectangle. ridge = axis the ridge runs along."""
    if ridge == "y":
        F = lambda u, d, zz: (d, u, zz)
        a0, a1, b0, b1 = y0, y1, x0, x1
    else:
        F = lambda u, d, zz: (u, d, zz)
        a0, a1, b0, b1 = x0, x1, y0, y1
    k, c = math.tan(math.radians(pitch)), (b0 + b1) / 2
    top = z + (c - b0) * k
    e0, e1 = a0 - (over if ends[0] else 0), a1 + (over if ends[1] else 0)
    for s, w in ((-1, b0), (1, b1)):
        ed = w + s * over
        _slab(mb, (F(e0, ed, z - over * k), F(e1, ed, z - over * k), F(e1, c, top), F(e0, c, top)), cover, trim, trim)
        if gut:
            g = ed + s * .07
            zz = z - over * k + .10
            pa, pb = F(e0, g - .06, zz - .11), F(e1, g + .06, zz)
            mb.box(*pa, *pb, trim, skip="Z")
            for u in (a0 + .12, a1 - .12) if pipes is None else pipes:
                q = F(u, w + s * .07, 0)
                mb.tube((q[0], q[1], ground), (q[0], q[1], z - .25), .035, trim, 6, caps=False)
                mb.tube((q[0], q[1], z - .25), F(u, g, zz - .1), .035, trim, 6, caps=False)
    cap = T / math.cos(math.radians(pitch))
    mb.profile([(c - .16, top + cap - .16 * k + .012), (c, top + cap + .03), (c + .16, top + cap - .16 * k + .012), (c, top + cap - .02)], e0 - .01, e1 + .01, cover, ridge)
    for u, on, s in ((a0, ends[0], -1), (a1, ends[1], 1)):
        if on:
            mb.face([F(u, b0, z), F(u, b1, z), F(u, c, top)], wall, F(s, 0, 0))
            if vent and top - z > 1.5:
                mb.box(*F(u + s * .0, c - .22, top - 1.0), *F(u + s * .03, c + .22, top - .55), trim)
    return top


def ell(mb, xw, x1, ys, y0, y1, z, pitch, over, cover, wall, trim="trim_white", ground=0):
    """Main house (xw..x1, y0..y1, ridge along x) with a front wing (0..xw, ys..y1, ridge along y); valleys are cut to fit."""
    k, xc, yc = math.tan(math.radians(pitch)), xw / 2, (y0 + y1) / 2
    hw, hm, o = xc * k, (yc - y0) * k, over
    gable(mb, xw, y0, x1, y1, z, "x", pitch, over, cover, wall, trim, ground, ends=(False, True), pipes=(x1 - .12,))
    dn = -o * k
    _slab(mb, ((-o, ys - o, z + dn), (-o, y1 + o, z + dn), (xc, y1 + o, z + hw), (xc, ys - o, z + hw)), cover, trim, trim)
    _slab(mb, ((xw + o, ys - o, z + dn), (xw + o, y0, z + dn), (xc, y0, z + hw), (xc, ys - o, z + hw)), cover, trim, trim)
    _slab(mb, ((xw, y0, z), (xw, y1 + o, z), (xc, y1 + o, z + hw), (xc, y0, z + hw)), cover, trim, trim)
    c = T / math.cos(math.radians(pitch))
    mb.box(xc - .13, ys - o - .01, z + hw + c - .03, xc + .13, y1 + o + .01, z + hw + c + .035, cover)
    for s in (-1, 1):
        ye, yv = (y0 if s < 0 else y1), yc + s * (hm - hw) / k
        _slab(mb, ((xw, ye, z + .002), (xw, yc, z + hm + .002), (xc, yc, z + hm + .002), (xc, yv, z + hw + .002)), cover, trim, trim)
    mb.box(xc - .02, yc - .13, z + hm + c - .03, xw + .02, yc + .13, z + hm + c + .035, cover)
    mb.face([(xc - .01, yc - (hm - hw) / k, z + hw), (xc - .01, yc + (hm - hw) / k, z + hw), (xc - .01, yc, z + hm)], wall, (-1, 0, 0))
    for y, s in ((ys, -1), (y1, 1)):
        mb.face([(0, y, z), (xw, y, z), (xc, y, z + hw)], wall, (0, s, 0))
    for x, s in ((0, -1), (xw, 1)):
        g, zz = x + s * (o + .07), z + dn + .10
        mb.box(g - .06, ys - o, zz - .11, g + .06, (y1 + o) if s < 0 else y0 - o - .15, zz, trim, skip="Z")
        mb.tube((x + s * .07, ys + .12, ground), (x + s * .07, ys + .12, z - .25), .035, trim, 6, caps=False)
        mb.tube((x + s * .07, ys + .12, z - .25), (g, ys + .12, zz - .1), .035, trim, 6, caps=False)
    return z + hm


def flat(mb, x0, y0, x1, y1, z, parapet=.9, sides="NSEW", cover="roof_felt", wall="stucco_white", t=.30, coping="concrete_new", ceiling=None, thick=.25):
    """Flat roof slab on the outer wall rectangle, with parapets on the named sides."""
    mb.box(x0, y0, z, x1, y1, z + thick, wall, top=cover)
    if ceiling:
        mb.face([(x0 + t, y0 + t, z - .012), (x1 - t, y0 + t, z - .012), (x1 - t, y1 - t, z - .012), (x0 + t, y1 - t, z - .012)], ceiling, (0, 0, -1))
    zt, w = z + thick, .04
    for q, a in (("S", (x0, y0, x1, y0 + t)), ("N", (x0, y1 - t, x1, y1)), ("W", (x0, y0 + (t if "S" in sides else 0), x0 + t, y1 - (t if "N" in sides else 0))), ("E", (x1 - t, y0 + (t if "S" in sides else 0), x1, y1 - (t if "N" in sides else 0)))):
        if q in sides and parapet:
            mb.box(a[0], a[1], zt, a[2], a[3], zt + parapet, wall, skip="zZ" if coping else "z")
            i = (w, w) if q in "NS" else (w, -w)
            if coping:
                mb.box(a[0] - i[0], a[1] - i[1], zt + parapet, a[2] + i[0], a[3] + i[1], zt + parapet + .06, coping)


def hip(mb, x0, y0, x1, y1, z, pitch, over, cover, trim="trim_white", ground=0):
    k = math.tan(math.radians(pitch))
    X0, Y0, X1, Y1 = x0 - over, y0 - over, x1 + over, y1 + over
    zl, h = z - over * k, (Y1 - Y0) / 2
    r0, r1, yc, zt = X0 + h, X1 - h, (Y0 + Y1) / 2, zl + h * k
    A, B, C, D, R, S = (X0, Y0, zl), (X1, Y0, zl), (X1, Y1, zl), (X0, Y1, zl), (r0, yc, zt), (r1, yc, zt)
    up = lambda p, t=T: (p[0], p[1], p[2] + t)
    for f in ((A, B, S, R), (C, D, R, S), (B, C, S), (D, A, R)):
        n = (0, 0, 1)
        mb.face([up(p) for p in f], cover, n), mb.face(list(f), trim, (0, 0, -1))
    for p, q in ((A, B), (B, C), (C, D), (D, A)):
        m = (Vector(p) + Vector(q)) / 2 - Vector(((X0 + X1) / 2, yc, zl))
        mb.face([p, q, up(q), up(p)], trim, m)
    for p, q in ((A, R), (D, R), (B, S), (C, S), (R, S)):
        mb.tube(up(p, T + .01), up(q, T + .01), .07, cover, 6)
    for x, y in ((x0 + .15, y0 - .07), (x1 - .15, y0 - .07), (x0 + .15, y1 + .07), (x1 - .15, y1 + .07)):
        mb.tube((x, y, ground), (x, y, z - .2), .035, trim, 6, caps=False)
    return zt


def shed(mb, x0, y0, x1, y1, z, pitch, over, cover, wall, trim="steel_grey"):
    """Single slope, high side at y1."""
    k = math.tan(math.radians(pitch))
    zt = z + (y1 - y0) * k
    _slab(mb, ((x0 - over, y0 - over, z - over * k), (x1 + over, y0 - over, z - over * k), (x1 + over, y1 + over, zt + over * k), (x0 - over, y1 + over, zt + over * k)), cover, trim, trim, .07)
    for x, s in ((x0, -1), (x1, 1)):
        mb.face([(x, y0, z), (x, y1, z), (x, y1, zt)], wall, (s, 0, 0))
    mb.face([(x0, y1, z), (x1, y1, z), (x1, y1, zt), (x0, y1, zt)], wall, (0, 1, 0))
    return zt


def portal(mb, x0, y0, x1, y1, z, pitch, bay, cover, wall, gl):
    """Low-pitch steel shed: sheeting with roof lights, ridge vents, frames and purlins inside."""
    k, c = math.tan(math.radians(pitch)), (y0 + y1) / 2
    top = z + (c - y0) * k
    n = round((x1 - x0) / bay)
    for s, w in ((-1, y0), (1, y1)):
        for i in range(n):
            a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + 1) / n
            lit = i % 2 == 1
            m = (a + b) / 2
            q = lambda u, t: (u, w + (c - w) * t, z + (top - z) * t)
            if lit:
                _slab(mb, (q(a, 0), q(m - .55, 0), q(m - .55, 1), q(a, 1)), cover, "clad_white", cover, .06)
                _slab(mb, (q(m + .55, 0), q(b, 0), q(b, 1), q(m + .55, 1)), cover, "clad_white", cover, .06)
                for t0, t1, mt in ((0, .12, cover), (.88, 1, cover)):
                    _slab(mb, (q(m - .55, t0), q(m + .55, t0), q(m + .55, t1), q(m - .55, t1)), mt, "clad_white", mt, .06)
                _slab(gl, (q(m - .55, .12), q(m + .55, .12), q(m + .55, .88), q(m - .55, .88)), "glass_milk", "glass_milk", "glass_milk", .03)
            else:
                _slab(mb, (q(a, 0), q(b, 0), q(b, 1), q(a, 1)), cover, "clad_white", cover, .06)
        g = w + s * .14
        mb.box(x0 - .1, min(w, g + s * .06), z - .16, x1 + .1, max(w, g + s * .06), z + .08, "trim_dark")
    mb.profile([(c - .45, top - .45 * k + .07), (c, top + .11), (c + .45, top - .45 * k + .07), (c, top)], x0 - .05, x1 + .05, "steel_grey")
    for x, s in ((x0, -1), (x1, 1)):
        mb.face([(x, y0, z), (x, y1, z), (x, c, top)], wall, (s, 0, 0))
        for p, q in (((x, y0), (x, c)), ((x, y1), (x, c))):
            a, b = (x + s * .06, p[1], z + .06), (x + s * .06, c, top + .06)
            mb.tube(a, b, .09, "trim_dark", 4)
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        x = min(max(x, x0 + .45), x1 - .45)
        for s, w in ((1, y0 + .30), (-1, y1 - .30)):
            mb.box(x - .10, w - .17, 0, x + .10, w + .17, z - .1, "steel_grey")
            a, b = Vector((x, w, z - .42)), Vector((x, c, top - .36))
            for dz, r in ((0, .11), (.30, .11)):
                mb.tube(a + Vector((0, 0, dz)), b + Vector((0, 0, dz)), r * .7, "steel_grey", 4)
            hk = Vector((x, w + s * 2.6, z - .30 + 2.6 * k))
            mb.face([tuple(Vector((x, w, z - 1.3))), tuple(Vector((x, w, z - .3))), tuple(hk)], "steel_grey", (1, 0, 0))
            mb.face([tuple(Vector((x, w, z - 1.3))), tuple(Vector((x, w, z - .3))), tuple(hk)], "steel_grey", (-1, 0, 0))
    for t in [i / 8 for i in range(8)]:
        for w in (y0, y1):
            y, zz = w + (c - w) * t, z + (top - z) * t - .06
            mb.box(x0 + .1, y - .04, zz - .16, x1 - .1, y + .04, zz, "galv")
    return top


def sawtooth(mb, gl, x0, y0, x1, y1, z, tooth, cover, wall, glaze=2.3):
    """North-light roof: glass faces look along +x, slopes fall back to the next gutter."""
    n = round((x1 - x0) / tooth)
    w = (x1 - x0) / n
    frames = max(2, round((y1 - y0) / 4.5))
    for i in range(n):
        a, b = x0 + i * w, x0 + (i + 1) * w
        low = lambda x: z + .13 + (x - a) * (glaze + .10) / (w - .15)        # underside of the boards
        for t in (.12, .40, .68, .93):                                       # steel under them: purlins, then a frame every 4.5 m
            x = a + w * t
            mb.box(x - .04, y0 + .28, low(x) - .13, x + .04, y1 - .28, low(x) + .02, "dvw_trim")
        for j in range(1, frames):
            y, m = y0 + (y1 - y0) * j / frames, (a + b) / 2
            mb.profile([(a + .02, low(a) - .02), (a + .02, low(a) - .10), (b - .32, low(b) - .30), (b - .32, low(b) - .14)], y - .05, y + .05, "dvw_trim", "y")
            mb.box(a + .02, y - .04, z + .04, b - .30, y + .04, z + .14, "dvw_trim"), mb.tube((m, y, z + .12), (m, y, low(m) - .15), .035, "dvw_trim", 8)
            mb.tube((m, y, z + .12), (b - .34, y, low(b) - .26), .03, "dvw_trim", 8), mb.box(b - .30, y - .05, z + .30, b - .20, y + .05, z + glaze + .20, "dvw_trim")
        _slab(mb, ((a, y0, z + .25), (a, y1, z + .25), (b - .15, y1, z + glaze + .35), (b - .15, y0, z + glaze + .35)), cover, "planks_grey", "trim_dark", .10)
        if i == n - 1:
            mb.box(b - .30, y0, z, b, y1, z + .35, wall)
        else:
            mb.box(b - .30, y0 + .28, z, b, y1 - .28, z + .35, "dvw_trim")   # the gutter beam rests on the columns
        m = max(3, round((y1 - y0) / 1.1))
        gl.face([(b - .15, y0, z + .35), (b - .15, y1, z + .35), (b - .15, y1, z + glaze + .30), (b - .15, y0, z + glaze + .30)], "glass_milk", (1, 0, 0))
        for j in range(m + 1):
            y = y0 + (y1 - y0) * j / m
            mb.box(b - .19, y - .025, z + .35, b - .09, y + .025, z + glaze + .3, "trim_dark")
        for zz in (.35, .35 + glaze / 2, glaze + .28):
            mb.box(b - .19, y0, z + zz - .03, b - .09, y1, z + zz + .03, "trim_dark")
        for y, s in ((y0, -1), (y1, 1)):
            for t in (0, -s * .28):
                mb.face([(a, y + t, z), (b, y + t, z), (b, y + t, z + glaze + .42), (b - .2, y + t, z + glaze + .42), (a, y + t, z + .30)], wall, (0, s if t == 0 else -s, 0))
            mb.face([(a, y, z + .36), (b - .2, y, z + glaze + .48), (b - .2, y - s * .28, z + glaze + .48), (a, y - s * .28, z + .36)], "concrete_new", (0, 0, 1))
            mb.face([(b - .2, y, z + glaze + .48), (b, y, z + glaze + .48), (b, y - s * .28, z + glaze + .48), (b - .2, y - s * .28, z + glaze + .48)], "concrete_new", (0, 0, 1))
