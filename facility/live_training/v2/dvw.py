"""The DVW facility layer: what makes every lane look and work the same.

Black batten steel, warm split stone, cedar under the roofs, concrete feet, warm light and a hair of orange
(materials from the picture Cooper picked on 21 Dec). Every lane has the same four things: a lit entry with
its number, a start panel just inside, an exit that shows the time, and a number slab on the main road.
"""
import math
from mathutils import Matrix, Vector
from shapely.geometry import Point
import bpy
import kit
from kit import LINES, MB, TR, add, numerals, proto, rng, text_mesh


def words(c, T, items, key, m="dvw_letter"):
    """items = [(text, size, x, z)] on the face y = 0 looking towards -y. Digits use the block numerals."""
    for t, sz, x, z in items:
        num = t.isdigit() and sz > .5
        me = numerals(f"num_{t}_{sz}_{m}", t, sz, m) if num else text_mesh(f"txt_{t}_{sz}_{m}", t, sz * 1.22, m, depth=.012)
        add(me, f"{key}_text", c, T @ TR(x, -.012, z))


def strip(mb, p, q, w=.035, m="line_light"):
    """Thin line of light between two points."""
    p, q = Vector(p), Vector(q)
    lo, hi = [min(a, b) for a, b in zip(p, q)], [max(a, b) for a, b in zip(p, q)]
    mb.box(*[v - w / 2 for v in lo], *[v + w / 2 for v in hi], m)


def edge_line(mb, pts, w=.04):
    """Line of light along a run of 3D points (parapets, canopies)."""
    for p, q in zip(pts, pts[1:]):
        strip(mb, p, q, w)


def _sconce(mb):
    mb.tube((0, -.13, -.20), (0, -.13, .20), .058, "dvw_trim", 14, caps=False), mb.box(-.035, -.08, -.06, .035, 0, .06, "dvw_trim")
    for s in (-1, 1):
        mb.tube((0, -.13, s * .172), (0, -.13, s * .174), .050, "spot_light", 14)


def sconce(c, M, x, y, z, deg=0):
    """Black wall light shining up and down. Stands on a wall face that looks towards -y."""
    add(proto("sconce", _sconce), "wall_light", c, M @ TR(x, y, z, deg))


def bed(c, M, x0, y0, x1, y1, seed=0, gap=.62):
    """Planting bed: dark mulch in a steel edge with clumps of tall grass."""
    r, mb = rng("bed", seed, round(x0, 2), round(y0, 2)), MB()
    mb.box(x0, y0, -.2, x1, y1, .10, "dvw_trim", skip="z", top="soil")
    mb.face([(x0 + .02, y0 + .02, .112), (x1 - .02, y0 + .02, .112), (x1 - .02, y1 - .02, .112), (x0 + .02, y1 - .02, .112)], "soil", (0, 0, 1))
    add(mb.mesh("planting_bed"), "planting_bed", c, M)
    nx, ny = max(1, round((x1 - x0) / gap)), max(1, round((y1 - y0) / gap))
    for i in range(nx):
        for j in range(ny):
            x, y = x0 + (i + .5 + r.uniform(-.22, .22)) * (x1 - x0) / nx, y0 + (j + .5 + r.uniform(-.2, .2)) * (y1 - y0) / ny
            add(bpy.data.meshes[f"orn_{r.choice((0, 0, 1, 2, 2))}"], "tall_grass", c, M @ TR(x, y, .10, r.uniform(0, 360), r.uniform(.75, 1.12)))


def tree_ring(mb, r=3.1, h=.58):
    """Round stone seat wall for a big tree, with a line of light under the coping."""
    o = lambda q: Point(0, 0).buffer(q, quad_segs=8)
    ring = o(r).difference(o(r - .65))
    mb.slab(ring, -.1, h, "dvw_stone"), mb.slab(o(r + .1).difference(o(r - .7)), h, h + .08, "dvw_conc", under=ring), mb.flat(o(r - .65), h - .08, "soil")
    mb.slab(o(r + .03).difference(o(r - .01)), h - .035, h - .005, "line_light")


def column(mb, x, y, z1, foot=.75, w=.30, f=.80):
    """Black steel column standing on a concrete foot."""
    mb.box(x - f / 2, y - f / 2, -.35, x + f / 2, y + f / 2, foot, "dvw_conc"), mb.box(x - w / 2 - .05, y - w / 2 - .05, foot, x + w / 2 + .05, y + w / 2 + .05, foot + .03, "dvw_trim")
    mb.box(x - w / 2, y - w / 2, foot + .03, x + w / 2, y - w / 2 + .03, z1, "dvw_black"), mb.box(x - w / 2, y + w / 2 - .03, foot + .03, x + w / 2, y + w / 2, z1, "dvw_black"), mb.box(x - .02, y - w / 2 + .03, foot + .03, x + .02, y + w / 2 - .03, z1, "dvw_black")


def roof(mb, x0, y0, x1, y1, z, t=.36, lines=()):
    """Thin black steel roof with a cedar underside and light lines let into it."""
    mb.box(x0, y0, z, x1, y1, z + t, "dvw_trim", skip="z", top="dvw_roof")
    mb.face([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)], "dvw_trim", (0, 0, -1))
    e = .10
    mb.face([(x0 + e, y0 + e, z - .004), (x1 - e, y0 + e, z - .004), (x1 - e, y1 - e, z - .004), (x0 + e, y1 - e, z - .004)], "cedar", (0, 0, -1), [(y0 + e, x0 + e), (y0 + e, x1 - e), (y1 - e, x1 - e), (y1 - e, x0 + e)])
    for a, b in lines:
        strip(mb, (*a, z - .016), (*b, z - .016), .034)


def portal(c, M, x, y, deg, lane, title, wing=True):
    """Entry, 6 m clear: black pylon with the number, stone wing wall, cedar-lined beam on one steel column."""
    T = M @ TR(x, y, 0, deg)

    def f(mb):
        mb.box(-5.1, -.45, -.3, -3.0, .45, 6.3, "dvw_batten", skip="zZ"), mb.box(-5.14, -.49, 6.3, -2.96, .49, 6.38, "dvw_trim"), mb.box(-5.2, -.55, -.3, -2.92, .55, .14, "dvw_conc")
        roof(mb, -3.0, -.85, 4.05, .85, 4.9, .44, [((-2.7, -.5), (3.7, -.5)), ((-2.7, .5), (3.7, .5))])
        mb.box(-2.998, -.03, .2, -2.975, .03, 4.86, "line_light")
        column(mb, 3.55, 0, 4.9)
        mb.box(-4.78, -.468, 2.66, -3.32, -.45, 2.705, "dvw_orange")

    def g(mb):
        mb.box(-8.7, -.62, -.3, -5.14, -.10, 1.72, "dvw_stone", skip="z"), mb.box(-8.76, -.68, 1.72, -5.14, -.04, 1.82, "dvw_conc")
    add(proto("portal_entry", f), f"L{lane:02d}_portal_entry", c, T)
    if wing:
        add(proto("portal_wing", g), f"L{lane:02d}_portal_wing", c, T), sconce(c, T, -7.9, -.62, 1.12), sconce(c, T, -6.1, -.62, 1.12), bed(c, T, -8.5, -1.75, -3.2, -.66, lane)
    n, k = f"{lane:02d}", min(.40, 1.62 / (len(title) * .50))
    words(c, T @ TR(0, -.45, 0), [(n, 1.45, -4.05, 4.70), (title, k, -4.05, 3.18)], f"L{lane:02d}_portal")
    words(c, T @ TR(0, -.85, 0), [("ENTRY", .22, -2.35, 5.12)], f"L{lane:02d}_portal")
    words(c, T @ TR(0, .45, 0, 180), [(n, 1.45, 4.05, 4.70)], f"L{lane:02d}_portal")
    sconce(c, T, -4.05, -.45, 1.75), sconce(c, T, 3.55, -.15, 2.15)


def portal_exit(c, M, x, y, deg, lane, best="02:41.7"):
    """Exit: two steel columns and a beam. The inside shows EXIT and your time, the outside NO ENTRY."""
    T = M @ TR(x, y, 0, deg)

    def f(mb):
        for s in (-1, 1):
            column(mb, s * 2.95, 0, 4.7, .60, .26, .66)
        roof(mb, -3.4, -.42, 3.4, .42, 4.7, .16, [((-2.6, 0), (2.6, 0))])
        mb.box(-2.75, -.12, 4.86, 2.75, .12, 5.72, "dvw_black"), mb.box(-.25, -.14, 4.92, 2.68, -.12, 5.66, "sign_black")
    add(proto("portal_exit", f), f"L{lane:02d}_portal_exit", c, T)
    words(c, T @ TR(0, -.12, 0), [("EXIT", .48, -1.55, 5.29)], f"L{lane:02d}_exit")
    words(c, T @ TR(0, -.14, 0), [("YOUR TIME", .13, .42, 5.49), (best, .34, .72, 5.18), ("BEST", .13, 2.10, 5.49), (best, .20, 2.10, 5.20)], f"L{lane:02d}_exit")
    words(c, T @ TR(0, .12, 0, 180), [("NO ENTRY", .46, 0, 5.29)], f"L{lane:02d}_exit")


def arrow(c, T, x, z, d, key):
    """Straight arrow on a sign face, d = 1 right, -1 left."""
    def g(mb):
        mb.box(-.42, -.012, -.04, .42, 0, .04, "dvw_letter")
        for e in (1, -1):
            mb.face([(d * .46, -.012, 0), (d * .18, -.012, e * .28), (d * .05, -.012, e * .28), (d * .33, -.012, 0)], "dvw_letter", (0, -1, 0))
    add(proto(f"arrow_{'r' if d > 0 else 'l'}", g), key, c, T @ TR(x, 0, z))


def slab(c, M, x, y, deg, lane, title, way=""):
    """Number slab on the main road, readable from both directions."""
    T = M @ TR(x, y, 0, deg)

    def f(mb):
        mb.box(-1.25, -.42, -.3, 1.25, .42, .95, "dvw_stone", skip="z"), mb.box(-1.31, -.48, .95, 1.31, .48, 1.04, "dvw_conc")
        mb.box(-.95, -.16, 1.04, .95, .16, 5.0, "dvw_batten", skip="zZ"), mb.box(-1.0, -.42, 5.0, 1.0, .42, 5.10, "dvw_trim")
        for s in (-1, 1):
            strip(mb, (-.85, s * .36, 4.985), (.85, s * .36, 4.985), .03), mb.box(-.68, min(s * .16, s * .176), 2.60, .68, max(s * .16, s * .176), 2.64, "dvw_orange")
    add(proto("lane_slab", f), f"L{lane:02d}_slab", c, T)
    k = min(.34, 1.5 / (len(title) * .50))
    for s, d in ((0, {">": 1, "<": -1}.get(way, 0)), (180, {">": -1, "<": 1}.get(way, 0))):
        F = T @ TR(0, 0, 0, s) @ TR(0, -.16, 0)
        words(c, F, [(f"{lane:02d}", 1.35, 0, 3.98), (title, k, 0, 2.94)], f"L{lane:02d}_slab")
        if d:
            arrow(c, F, 0, 2.05, d, f"L{lane:02d}_arrow")


def tag(c, M, x, y, deg, txt, d=0):
    """Small black wayfinding sign with a light line on top."""
    T = M @ TR(x, y, 0, deg)
    w = .5 + .20 * len(txt)
    k = f"way_sign_{w:.2f}"
    add(proto(k, lambda mb: (mb.box(-w / 2, -.07, 0, w / 2, .07, 1.75, "dvw_batten", skip="z"), mb.box(-w / 2 - .05, -.13, -.25, w / 2 + .05, .13, .10, "dvw_conc"), mb.box(-w / 2, -.16, 1.75, w / 2, .16, 1.80, "dvw_trim"), strip(mb, (-w / 2 + .06, -.13, 1.74), (w / 2 - .06, -.13, 1.74), .022))), "way_sign", c, T)
    words(c, T @ TR(0, -.07, 0), [(txt, .30, 0, 1.30)], "way_sign")
    if d:
        arrow(c, T @ TR(0, -.07, 0), 0, .78, d, "way_arrow")


def screen(c, T, name, w, h, path, glow=1.5):
    """Flat display, picture facing -y, bottom centre at the origin."""
    kit.screen_mat("screen_" + name, path, glow)
    mb = MB()
    mb.box(-w / 2 - .04, 0, -.04, w / 2 + .04, .05, h + .04, "dvw_trim")
    mb.face([(-w / 2, -.004, 0), (w / 2, -.004, 0), (w / 2, -.004, h), (-w / 2, -.004, h)], "screen_" + name, (0, -1, 0), [(0, 0), (1, 0), (1, 1), (0, 1)])
    add(mb.mesh("display_" + name), "display_" + name, c, T)


def start_point(c, M, x, y, deg, lane, title, path):
    """The same start panel in every lane: roof hung off one wall, lane map on the wall, one console, two benches."""
    T = M @ TR(x, y, 0, deg)

    def f(mb):
        mb.box(-4.2, -2.7, -.3, 4.2, 2.3, .08, "dvw_conc", top="dvw_paving")
        for a, b in ((-4.05, -2.52), (2.52, 4.05)):
            mb.box(a, 1.55, .08, b, 2.15, 3.0, "dvw_stone", skip="zZ")
        mb.box(-2.52, 1.75, .08, 2.52, 2.05, 3.0, "dvw_batten", skip="zZxX")
        mb.box(-4.05, -.35, .08, -3.60, 1.55, 3.0, "dvw_stone", skip="zZY")
        roof(mb, -4.45, -3.05, 4.45, 2.45, 3.0, .34, [((-3.4, -2.3), (4.0, -2.3)), ((-3.4, -.6), (4.0, -.6)), ((-2.4, 1.35), (2.4, 1.35))])
        # console with the start line
        mb.profile([(-1.62, .08), (-1.22, .08), (-1.22, 1.16), (-1.72, .94)], -.55, .55, "dvw_black"), mb.box(-.55, -1.70, .84, .55, -1.655, .865, "dvw_orange")
        for s in (-1, 1):
            mb.box(s * 1.75 - .85, .05, .42, s * 1.75 + .85, .47, .50, "timber_black"), mb.box(s * 1.75 - .7, .12, .08, s * 1.75 + .7, .40, .42, "dvw_conc")
    add(proto("start_point", f), f"L{lane:02d}_start_point", c, T)
    for a in (-3.28, 3.28):
        sconce(c, T, a, 1.55, 1.95)
    screen(c, T @ TR(0, 1.72, .62), f"L{lane:02d}", 4.6, 2.3, path)
    q = T @ Matrix.Translation((0, -1.47, 1.058)) @ Matrix.Rotation(math.radians(-90 + 23.7), 4, "X") @ TR(0, 0, -.21)
    screen(c, q, f"L{lane:02d}_console", .84, .42, path, 1.2)
    bed(c, T, 4.25, -1.6, 5.35, 2.2, lane + 20), bed(c, T, -5.35, -1.6, -4.25, 2.2, lane + 40)


def light_rail(c, runs, side, name="light_rail"):
    """Low black rail along a road edge with a continuous line of light on the road side."""
    mb = MB()
    for a, b in runs:
        a, b = Vector((*a, 0)), Vector((*b, 0))
        L = (b - a).length
        mb.M = TR(a.x, a.y, 0, math.degrees(math.atan2((b - a).y, (b - a).x)))
        s = side
        mb.box(0, -.06, -.5, L, .06, .36, "dvw_trim"), mb.box(0, min(s * .06, s * .072), .27, L, max(s * .06, s * .072), .295, "line_light")
        n = max(1, round(L / 3))
        for i in range(n + 1):
            mb.box(L * i / n - .05, -.09, -.5, L * i / n + .05, .09, .37, "dvw_trim")
        mb.M = None
    add(mb.mesh(name), name, c)


def mast(mb, h=9.0):
    """Slim black mast with a straight light bar and a camera."""
    mb.tube((0, 0, -.2), (0, 0, h), .085, "dvw_trim", 8, .055), mb.cbox(0, 0, -.1, .5, .5, .5, "dvw_conc")
    mb.box(-.07, -2.0, h - .04, .07, .3, h + .07, "dvw_trim"), mb.box(-.035, -1.95, h - .055, .035, -.25, h - .04, "line_light")
    mb.tube((0, .2, h - .04), (0, .2, h - .14), .05, "dvw_trim", 10), mb.tube((0, .2, h - .14), (0, .2, h - .20), .075, "dvw_gloss", 12)


def bollard(mb):
    """Low black post with a ring of light."""
    mb.tube((0, 0, -.2), (0, 0, .92), .08, "dvw_trim", 12), mb.tube((0, 0, .74), (0, 0, .84), .083, "line_light", 12, caps=False), mb.tube((0, 0, .92), (0, 0, .95), .08, "dvw_trim", 12, .06)


def fence(c, pts, M, h=2.4, gaps=(), name="fence", m="meshpanel"):
    """Black welded mesh on slim posts. gaps = [(segment, start, end)]."""
    mb, g = MB(), MB()
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        a, b = Vector((*a, 0)), Vector((*b, 0))
        L = (b - a).length
        cuts = [(0, L)]
        for q, u, v in gaps:
            if q == i:
                cuts = [e for p, w in cuts for e in ((p, min(w, u)), (max(p, v), w)) if e[1] - e[0] > .05]
        mb.M = g.M = TR(a.x, a.y, 0, math.degrees(math.atan2((b - a).y, (b - a).x)))
        for u, v in cuts:
            LINES.append(("fence", M, [tuple(a.lerp(b, k / L)[:2]) for k in (u, v)]))
            n = max(1, round((v - u) / 2.5))
            for k in range(n + 1):
                x = u + (v - u) * k / n
                mb.box(x - .03, -.03, -.2, x + .03, .03, h + .05, "dvw_trim")
            mb.box(u, -.02, h, v, .02, h + .035, "dvw_trim")
            g.face([(u, 0, .05), (v, 0, .05), (v, 0, h), (u, 0, h)], m)
        mb.M = g.M = None
    add(mb.mesh(name + "_posts"), name + "_posts", c, M), add(g.mesh(name + "_mesh"), name + "_mesh", c, M)


def plate(c, M, x, y, z, deg, txt, w=None):
    """Small black building number by a door, with the thin orange line."""
    w = w or .26 + .13 * len(txt)
    k = f"plate_{w:.2f}"
    T = M @ TR(x, y, z, deg)
    add(proto(k, lambda mb: (mb.box(-w / 2, -.044, -.21, w / 2, 0, .21, "dvw_black"), mb.box(-w / 2 + .06, -.050, -.155, w / 2 - .06, -.044, -.143, "dvw_orange"))), "number_plate", c, T)
    add(text_mesh(f"plate_{txt}", txt, .28, "dvw_letter", depth=.006), "number_text", c, T @ TR(0, -.050, .03))


def welcome_wall(c, M, x, y, deg):
    """Long low wall facing the road from HQ: stone with standing letters, then black steel with the way to go."""
    T = M @ TR(x, y, 0, deg)

    def f(mb):
        mb.box(-15, -.40, -.4, 2.6, .30, 3.1, "dvw_stone", skip="z"), mb.box(2.6, -.30, -.4, 15, .30, 3.1, "dvw_batten", skip="z")
        mb.box(-15.1, -.75, 3.1, 15.1, .42, 3.26, "dvw_trim"), mb.box(-14.8, -.62, 3.085, 14.8, -.585, 3.10, "line_light")
        mb.box(-15.3, -.9, -.4, 15.3, .6, .12, "dvw_conc"), mb.box(-13.9, -.425, .74, -9.3, -.40, .79, "dvw_orange")
    add(proto("welcome_wall", f), "welcome_wall", c, T)
    words(c, T @ TR(0, -.42, 0), [("LIVE TRAINING", 1.42, -6.2, 1.95)], "welcome", "dvw_letter")
    words(c, T @ TR(0, -.30, 0), [("LANES 01 TO 03", .50, 9.2, 2.25), ("LANES 04 TO 11", .50, 9.2, 1.15)], "welcome")
    arrow(c, T @ TR(0, -.30, 0), 13.4, 2.25, 1, "welcome_arrow"), arrow(c, T @ TR(0, -.30, 0), 4.9, 1.15, -1, "welcome_arrow")
    bed(c, T, -15, -2.3, 15, -.95, 99)
    for u in (-13.6, -9.9, -2.4, 1.2):
        sconce(c, T, u, -.40, 1.0 if u not in (-13.6,) else 2.2)
