"""Turns a floor plan (plan.Plan) into Blender geometry: walls, slabs, stairs, roofs, windows, doors."""
import math
from collections import Counter
from mathutils import Matrix, Vector
from kit import MB, TR, add, clean, proto, rng
from plan import SLAB, stair_numbers

WALL = {"plaster": "plaster", "dark": "plaster_dark", "corrugated": "clad_white", "brick_paint": "brick_paint", "tilewall": "tile_wall", "steelwall": "steel_wall", "holdwall": "ship_grey"}
FLOOR = {"concrete": "concrete", "tile": "tile_floor", "woodfloor": "wood_floor", "carpet": "carpet", "steelfloor": "steel_floor"}
BASE = .35                           # walls run this far into the ground


def rail(mb, pts, h=1.0, m="steel_grey", mids=1, r=.022, step=1.3):
    """Guard rail along 3D base points."""
    for a, b in zip(pts, pts[1:]):
        a, b = Vector(a), Vector(b)
        n = max(1, round((b - a).length / step))
        up = Vector((0, 0, h))
        for i in range(n + 1):
            p = a.lerp(b, i / n)
            mb.tube(p, p + up, r, m, 6, caps=False)
        mb.tube(a + up, b + up, r * 1.15, m, 6)
        for k in range(mids):
            q = Vector((0, 0, h * (k + 1) / (mids + 1)))
            mb.tube(a + q, b + q, r * .75, m, 6, caps=False)


def flight(mb, Q, l0, n, rise, going, s0, s1, z, m, side="concrete"):
    """One solid flight. Q(l, s, z) maps along/across/up to 3D."""
    prof = []
    for i in range(n):
        last = i == n - 1
        l, z0, z1 = l0 + i * going - .004 * last, z + i * rise, z + (i + 1) * rise      # the top riser stands proud of the slab edge
        mb.face([Q(l, s0, z0), Q(l, s1, z0), Q(l, s1, z1), Q(l, s0, z1)], m, Vector(Q(0, 0, 0)) - Vector(Q(1, 0, 0)))
        prof += [(l, z0), (l, z1)]
        if not last:
            mb.face([Q(l, s0, z1), Q(l + going, s0, z1), Q(l + going, s1, z1), Q(l, s1, z1)], m, (0, 0, 1))
    le, ze = l0 + (n - 1) * going, z + n * rise
    t = .19
    lo = [(l0, z), (le, ze - rise)]
    under = [(lo[0][0], max(lo[0][1] - t * .2, z - .001)), (lo[1][0], lo[1][1] - t)]
    mb.face([Q(under[0][0], s0, under[0][1]), Q(under[1][0], s0, under[1][1]), Q(under[1][0], s1, under[1][1]), Q(under[0][0], s1, under[0][1])], side, (0, 0, -1))
    ax = Vector(Q(0, 1, 0)) - Vector(Q(0, 0, 0))
    for s_, d in ((s0, -1), (s1, 1)):
        for i in range(n - 1):
            l, zt = l0 + i * going, z + (i + 1) * rise
            f = lambda x: under[0][1] + (under[1][1] - under[0][1]) * (x - l0) / max(le - l0, 1e-6)
            mb.face([Q(l, s_, f(l)), Q(l + going, s_, f(l + going)), Q(l + going, s_, zt), Q(l, s_, zt)], side, ax * d)


def stair(mb, cl, st, z, H, last, m="concrete", rl="steel_grey"):
    """Whole stair inside the clear rectangle: flights, half landing, rails."""
    n = stair_numbers(st, H, cl)
    dx, dy = {"N": (0, 1), "S": (0, -1), "E": (1, 0), "W": (-1, 0)}[st["dir"]]
    px, py = dy, -dx
    cx, cy, L, W = (cl[0] + cl[2]) / 2, (cl[1] + cl[3]) / 2, n["L"], n["W"]
    Q = lambda l, s, zz: (cx + dx * (l - L / 2) + px * s, cy + dy * (l - L / 2) + py * s, zz)
    a, e, r, g = n["near"], n["near"] + n["run"], n["rise"], n["going"]
    if not n["dog"]:
        flight(mb, Q, a, n["n"], r, g, -W / 2, W / 2, z, m)
        for s in (-W / 2 + .06, W / 2 - .06):
            mb.tube(Q(a, s, z + r + .92), Q(e, s, z + H + .92), .022, rl, 6)
        return
    sg = 1 if st.get("first", "r") == "r" else -1
    k = n["n"] // 2
    A = sorted((sg * .05, sg * W / 2))
    B = sorted((-sg * .05, -sg * W / 2))
    flight(mb, Q, a, k, r, g, *A, z, m)
    zm = z + k * r
    # half landing
    p = [Q(e, -W / 2, zm), Q(L, -W / 2, zm), Q(L, W / 2, zm), Q(e, W / 2, zm)]
    lo = [(x, y, zm - .18) for x, y, _ in p]
    mb.face(p, m, (0, 0, 1)), mb.face(lo, m, (0, 0, -1)), mb.face([p[0], p[3], lo[3], lo[0]], m, Vector(Q(0, 0, 0)) - Vector(Q(1, 0, 0)))
    R = lambda l, s, zz: Q(L - l, s, zz)          # second flight comes back
    flight(mb, R, L - e, k, r, g, *B, zm, m)
    for s0, za, zb, f in ((sg * .035, z + r, zm, Q), (-sg * .035, zm + r, z + H, R)):
        l0 = a if f is Q else L - e
        rail(mb, [f(l0, s0, za), f(l0 + n["run"], s0, zb)], .92, rl, 2)
    for s0, za, zb, f in ((sg * (W / 2 - .06), z + r, zm, Q), (-sg * (W / 2 - .06), zm + r, z + H, R)):
        l0 = a if f is Q else L - e
        mb.tube(f(l0, s0, za + .92), f(l0 + n["run"], s0, zb + .92), .02, rl, 6)
    if last:
        rail(mb, [Q(a - .03, 0, z + H), Q(a - .03, sg * W / 2, z + H)], 1.0, rl, 2)


# ---- windows -----------------------------------------------------------------------------
def window(B, a, b, z0, z1, t, kind, trim, rg, curtains=True, cloth="cloth_white"):
    """B(u0, v0, z0, u1, v1, z1, mat) draws a box; v is metres out from the wall centre. cloth = the room's curtains."""
    o = t / 2                                   # outside face
    f, d = .055, .06
    v0 = o - .13 if t > .22 else o - .09
    fr = {"steel": "trim_dark", "alum": "trim_dark", "shop": "trim_dark", "bridge": "trim_dark", "hotel": "trim_dark", "wood": "trim_brown", "port": "ship_white"}.get(kind, trim)
    if kind == "slit":
        return
    w, h = b - a, z1 - z0

    def frame(u0, u1, y0, y1, f=f, v=v0, dd=d):
        B(u0, v, y0, u0 + f, v + dd, y1, fr), B(u1 - f, v, y0, u1, v + dd, y1, fr)
        B(u0 + f, v, y0, u1 - f, v + dd, y0 + f, fr), B(u0 + f, v, y1 - f, u1 - f, v + dd, y1, fr)

    def pane(u0, u1, y0, y1, g="glass", v=v0 + d / 2):
        B(u0, v - .003, y0, u1, v + .003, y1, g)
    if kind in ("casement", "grille", "wood"):
        frame(a, b, z0, z1)
        m = (a + b) / 2
        if w > .8:
            B(m - .045, v0 - .005, z0 + f, m + .045, v0 + d + .005, z1 - f, fr)
        for u0, u1 in ([(a + f, m - .045), (m + .045, b - f)] if w > .8 else [(a + f, b - f)]):
            frame(u0, u1, z0 + f, z1 - f, .035, v0 + .012, .036)
            if kind == "casement" and h > 1.2:
                B(u0 + .035, v0 + .015, z1 - .42, u1 - .035, v0 + .045, z1 - .38, fr)
            if kind == "wood":
                y = (z0 + z1) / 2
                B(u0 + .03, v0 + .015, y - .015, u1 - .03, v0 + .045, y + .015, fr)
            pane(u0 + .03, u1 - .03, z0 + f + .03, z1 - f - .03)
        if kind == "grille":
            for i in range(int(w / .12) + 1):
                u = a + .03 + i * (w - .06) / int(w / .12)
                B(u - .007, o + .03, z0 - .04, u + .007, o + .044, z1 + .04, "trim_dark")
            for y in (z0 + .06, (z0 + z1) / 2, z1 - .06):
                B(a - .05, o + .024, y - .012, b + .05, o + .05, y + .012, "trim_dark")
            for u in (a - .04, b + .04):
                for y in (z0 + .06, z1 - .06):
                    B(u - .02, o - .01, y - .02, u + .02, o + .03, y + .02, "trim_dark")
        if kind == "wood" and rg.random() < .7:
            for u0, s in ((a, -1), (b, 1)):
                B(u0 + s * .02, o + .01, z0, u0 + s * (.02 + w / 2), o + .04, z1, "planks_grey")
    elif kind == "sash":
        frame(a, b, z0, z1, .045)
        y = (z0 + z1) / 2
        n = max(1, round(w / 1.1))
        for i in range(n):
            u0, u1 = a + .045 + i * (w - .09) / n, a + .045 + (i + 1) * (w - .09) / n
            frame(u0, u1, y - .02, z1 - .045, .04, v0 + .03, .03), frame(u0, u1, z0 + .045, y + .02, .04, v0, .03)
            c = (u0 + u1) / 2
            B(c - .01, v0 + .035, y, c + .01, v0 + .055, z1 - .06, fr)
            pane(u0 + .03, u1 - .03, y + .01, z1 - .07, v=v0 + .045), pane(u0 + .03, u1 - .03, z0 + .07, y - .01, v=v0 + .015)
        c = .10
        B(a - c, o, z0 - .02, a, o + .025, z1 + c, trim), B(b, o, z0 - .02, b + c, o + .025, z1 + c, trim)
        B(a - c - .02, o, z1 + c - .02, b + c + .02, o + .045, z1 + c + .02, trim), B(a, o, z1, b, o + .025, z1 + c - .02, trim)
        B(a - c - .02, o - .02, z0 - .07, b + c + .02, o + .06, z0 - .02, trim)
    elif kind in ("alum", "bridge"):
        frame(a, b, z0, z1)
        n = 1 if kind == "bridge" else 2 if w < 2.6 else 3
        for i in range(n):
            u0, u1 = a + f + i * (w - 2 * f) / n, a + f + (i + 1) * (w - 2 * f) / n
            frame(u0, u1, z0 + f, z1 - f, .035, v0 + .01 + .02 * (i % 2), .025)
            pane(u0 + .03, u1 - .03, z0 + f + .03, z1 - f - .03, "glass_dark" if kind == "bridge" else "glass", v0 + .022 + .02 * (i % 2))
    elif kind == "steel":
        frame(a, b, z0, z1, .04)
        nx, nz = max(2, round(w / .42)), max(2, round(h / .46))
        for i in range(1, nx):
            u = a + w * i / nx
            B(u - .014, v0 + .01, z0 + .04, u + .014, v0 + .045, z1 - .04, fr)
        for i in range(1, nz):
            y = z0 + h * i / nz
            B(a + .04, v0 + .012, y - .014, b - .04, v0 + .043, y + .014, fr)
        for i in range(nx):
            for j in range(nz):
                q = rg.random()
                if q > .06:
                    pane(a + w * i / nx + .015, a + w * (i + 1) / nx - .015, z0 + h * j / nz + .015, z0 + h * (j + 1) / nz - .015, "glass_dark" if q < .20 else "glass", v0 + .028)
        curtains = False
    elif kind == "shop":
        frame(a, b, z0, z1, .06)
        B(a + .06, v0 + .005, z1 - .72, b - .06, v0 + d - .005, z1 - .66, fr)
        pane(a + .05, b - .05, z0 + .05, z1 - .69), pane(a + .05, b - .05, z1 - .69, z1 - .05)
        curtains = False
    elif kind == "hotel":
        frame(a, b, z0, z1, .06)
        u = a + w * .68
        B(u - .03, v0, z0 + .06, u + .03, v0 + d, z1 - .06, fr), B(u + .03, v0, z0 + .86, b - .06, v0 + d, z0 + .92, fr)
        pane(a + .05, u - .02, z0 + .05, z1 - .05), pane(u + .02, b - .05, z0 + .9, z1 - .05), B(u + .03, v0 + .02, z0 + .06, b - .06, v0 + .05, z0 + .86, "alu")
        for i in range(9):
            y = z0 + .12 + i * .08
            B(u + .05, v0 + .05, y, b - .08, v0 + .07, y + .02, fr)
    elif kind == "port":
        frame(a, b, z0, z1, .05, o - .04, .07)
        pane(a + .04, b - .04, z0 + .04, z1 - .04, "glass_dark", o - .01)
    if kind in ("casement", "grille", "alum", "hotel"):
        B(a - .05, o - .10, z0 - .05, b + .05, o + .06, z0, "concrete_new" if kind != "alum" else "trim_dark")
    if curtains and kind not in ("port", "bridge", "wood") and rg.random() < .72:
        c = "cloth_white" if kind == "hotel" else cloth
        q = rg.uniform(.18, .45) if rg.random() < .75 else 1.0
        v = -o + .06
        for u0, u1 in ([(a, b)] if q == 1.0 else [(a, a + w * q), (b - w * q, b)]):
            n = max(2, round((u1 - u0) / .11))
            for i in range(n):
                s0, s1 = u0 + (u1 - u0) * i / n, u0 + (u1 - u0) * (i + 1) / n
                B(s0, v + .02 * (i % 2), z0 - .1, s1, v + .02 * (i % 2) + .012, z1 - .01, c)


# ---- door leaves -------------------------------------------------------------------------
def leaf_mesh(mb, kind, sg):
    """Leaf 0.98 x 2.27 m, hinge at the origin, thickness on the -sg side."""
    w, h, t = .98, 2.27, .045
    Y = lambda v: -sg * v
    B = lambda x0, v0, z0, x1, v1, z1, m: mb.box(x0, Y(v0), z0, x1, Y(v1), z1, m)
    main = {"panel_white": "trim_white", "panel_dark": "trim_brown", "panel_red": "siding_red", "flush": "veneer", "flush_white": "trim_white", "steel": "steel_grey", "glazed": "trim_dark", "plank": "planks_dark", "sheet_green": "paint_green",
            "sheet_blue": "paint_blue", "ship": "ship_white", "fire": "paint_red"}[kind]
    if kind == "glazed":
        for a in ((0, 0, .07, h), (w - .07, 0, w, h), (.07, 0, w - .07, .22), (.07, h - .09, w - .07, h), (.07, 1.0, w - .07, 1.06)):
            B(a[0], 0, a[1], a[2], t, a[3], main)
        B(.07, t / 2 - .004, .22, w - .07, t / 2 + .004, 1.0, "glass"), B(.07, t / 2 - .004, 1.06, w - .07, t / 2 + .004, h - .09, "glass")
    else:
        B(0, 0, 0, w, t, h, main)
    if kind.startswith("panel"):
        for z0, z1 in ((.22, .92), (1.06, 1.62), (1.74, 2.12)):
            for x0, x1 in ((.12, .45), (.53, .86)):
                for v0, v1 in ((-.012, 0), (t, t + .012)):
                    B(x0, v0, z0, x1, v1, z1, main)
    if kind.startswith("sheet"):
        for z0 in (.05, .78, 1.5, h - .11):
            B(.02, t, z0, w - .02, t + .02, z0 + .06, main), B(.02, -.02, z0, w - .02, 0, z0 + .06, main)
        for x0 in (.02, w / 2 - .03, w - .08):
            B(x0, t, .05, x0 + .06, t + .021, h - .05, main), B(x0, -.021, .05, x0 + .06, 0, h - .05, main)
    if kind == "plank":
        for z0 in (.25, 1.1, 1.9):
            B(.02, t, z0, w - .02, t + .03, z0 + .13, "planks_dark"), B(.02, -.03, z0, w - .02, 0, z0 + .13, "planks_dark")
    if kind in ("steel", "fire"):
        B(.05, t, .02, w - .05, t + .003, .3, "alu"), B(.05, -.003, .02, w - .05, 0, .3, "alu")
        B(.66, -.004, 1.35, .84, t + .004, 1.95, "glass_dark")
    if kind == "ship":
        for z0 in (.3, .85, 1.4, 1.95):
            B(w - .16, t, z0, w - .02, t + .05, z0 + .04, "steel_grey")
        B(.3, t, 1.45, .68, t + .02, 1.85, "steel_grey"), B(.33, t + .015, 1.48, .65, t + .025, 1.82, "glass_dark")
    for v, d in ((t, 1), (0, -1)):
        z0 = 1.03
        B(w - .10, v, z0 - .07, w - .05, v + d * .008, z0 + .08, "alu"), B(w - .085, v + d * .008, z0 - .012, w - .065, v + d * .05, z0 + .012, "alu"), B(w - .20, v + d * .038, z0 - .011, w - .065, v + d * .055, z0 + .011, "alu")


def leaf(kind, sg):
    return proto(f"door_slot_{kind}_{'L' if sg > 0 else 'R'}", leaf_mesh, kind, sg)


def pick(v, *k):
    return v(*k) if callable(v) else v


# ---- the building ------------------------------------------------------------------------
def build(plan, style, c, M=None, seed=0):
    """style keys: ext (material or f(level, seg, room)), trim, door, out_door, frame, parapet, wall (house walls),
    curtains, coping, stair_mat, ceiling, windows(kind, level), skirting (material), round_lamps, lit_rooms (names), own_light (names: rooms that get no ceiling lamp here)"""
    M = M or Matrix.Identity(4)
    ext, trim = style.get("ext", "stucco_white"), style.get("trim", "trim_white")
    rg = rng(plan.name, seed)
    nf = len(plan.floors)
    pitched = plan.roof.get("type", "flat") != "flat"
    tag, shells = style.get("tag", plan.name), []
    for k, f in enumerate(plan.floors):
        mb, gl = MB(), MB()
        over = plan.floors[k + 1].rooms.values() if k + 1 < nf else []
        covered = lambda x, y: any(r.has(x, y) and r.kind != "open" for r in over)
        ground = k == 0 and f.z > -1
        under = f.z < -1
        for g in f.segs:
            R = [f.rooms.get(n) if n else None for n in (g.lo, g.hi)]
            H, t = f.wall_h(g), g.t / 2
            z0, z1 = f.z, f.z + H
            out = [r is None or r.kind == "open" for r in R]
            exm = pick(ext, k, g, next((r for r in R if r), None))
            ms = [exm if o else style.get("walls", {}).get(r.wall, WALL.get(r.wall, r.wall)) for o, r in zip(out, R)]
            if under:
                ms = ["dvw_conc" if o else m for o, m in zip(out, ms)]
            nrm = [(0, -1, 0), (0, 1, 0)] if g.axis == "x" else [(-1, 0, 0), (1, 0, 0)]
            U = (1, 0, 0) if g.axis == "x" else (0, 1, 0)
            nU = tuple(-v for v in U)
            P = (lambda u, v, z, c0=g.c: (u, c0 + v, z)) if g.axis == "x" else (lambda u, v, z, c0=g.c: (c0 + v, u, z))
            lo, hi = g.u0 - g.off[0], g.u1 + g.off[1]
            yard = out[0] and out[1]
            ops = sorted(g.ops, key=lambda o: o[0])
            cuts = sorted({lo, hi} | {round(v, 5) for o in ops for v in o[:2]})
            for a, b in zip(cuts, cuts[1:]):
                if b - a < 1e-4:
                    continue
                o = next((o for o in ops if o[0] < (a + b) / 2 < o[1]), None)
                zs = [(0, H)] if not o else [(0, o[2]), (o[3], H)]
                for s, m in enumerate(ms):
                    v = t if s else -t
                    for q0, q1 in zs:
                        q0 = -BASE if ground and out[s] and q0 == 0 else q0
                        low = getattr(g, "top", None) and R[s] and not R[s].h        # above a low neighbour the wall is an outside wall
                        for y0, y1, mm in ((q0, min(q1, f.h), m), (max(q0, f.h), q1, exm)) if low else ((q0, q1, m),):
                            if y1 - y0 > 1e-4:
                                mb.face([P(a, v, z0 + y0), P(b, v, z0 + y0), P(b, v, z0 + y1), P(a, v, z0 + y1)], mm, nrm[s])
                        if style.get("skirting") and not out[s] and q0 == 0 and q1 > .2:
                            w = v + (.010 if s else -.010)
                            mb.face([P(a, w, z0), P(b, w, z0), P(b, w, z0 + .09), P(a, w, z0 + .09)], style["skirting"], nrm[s])
                            mb.face([P(a, v, z0 + .09), P(b, v, z0 + .09), P(b, w, z0 + .09), P(a, w, z0 + .09)], style["skirting"], (0, 0, 1))
                if (yard or R[0] and R[0].h or R[1] and R[1].h) and (not o or o[3] < H - 1e-4):
                    zt = z1 - .006 * under                                                # tunnel walls end just below the house floor
                    mb.face([P(a, -t, zt), P(b, -t, zt), P(b, t, zt), P(a, t, zt)], ms[0], (0, 0, 1))
            for e, u, n in ((2, lo, nU), (3, hi, U)):
                if g.off[e]:
                    mb.face([P(u, -t, z0 - (BASE if ground else 0)), P(u, t, z0 - (BASE if ground else 0)), P(u, t, z1), P(u, -t, z1)], exm if any(out) else ms[0], n)
            sg = 1 if out[1] and not out[0] else -1
            for a, b, sill, top, o in ops:
                win = hasattr(o, "sill")
                rm = exm if any(out) else ms[0]
                if not win and o.leaf == "gap":
                    continue
                za, zb = z0 + sill, z0 + top
                inner, sash = 0 if sg > 0 else 1, sg * (t - (.10 if g.t > .22 else .06))
                sides = [(-sg * t, sash, ms[inner], trim), (sash, sg * t, exm, exm)] if win and any(out) else [(-t, t, rm, rm if win else "concrete")]
                for v0, v1, m, m_sill in sides:                  # around a window: outside finish up to the sash, room finish behind it
                    mb.face([P(a, v0, za), P(a, v1, za), P(a, v1, zb), P(a, v0, zb)], m, U), mb.face([P(b, v0, za), P(b, v1, za), P(b, v1, zb), P(b, v0, zb)], m, nU)
                    mb.face([P(a, v0, zb), P(b, v0, zb), P(b, v1, zb), P(a, v1, zb)], m, (0, 0, -1)), mb.face([P(a, v0, za), P(b, v0, za), P(b, v1, za), P(a, v1, za)], m_sill, (0, 0, 1))

                def B(u0, v0, y0, u1, v1, y1, m, sg=sg, P=P):
                    p, q = P(u0, sg * v0, y0), P(u1, sg * v1, y1)
                    (gl if "glass" in m else mb).box(*p, *q, m)
                if win:
                    cloth = rng("cloth", plan.name, k, R[inner].name if R[inner] else "").choice(["cloth_white", "cloth_white", "cloth_white", "canvas_tan", "cloth_blue"])
                    window(B, a, b, za, zb, g.t, pick(style.get("windows", lambda kd, lv: kd), o.kind, k), trim, rg, style.get("curtains", True), cloth)
                else:
                    door(plan, f, g, o, B, mb, gl, style, c, M, P, U, z0, sg, any(out), tag, rg, k)
        for r in f.rooms.values():
            cl = f.clear(r)
            if r.kind == "shaft" or r.kind == "open" and f.z < .5:
                continue
            fm = style.get("floors", {}).get(r.floor, FLOOR.get(r.floor, r.floor))
            prev = plan.floors[k - 1].rooms.get(r.name) if k else None
            x0, y0, x1, y1 = cl
            if r.name == "Stair down":            # only the top landing: the flight below arrives here
                q, L = style["landing"], 1.2
                s = {"E": (x1 - L, y0, r.x1, y1), "W": (r.x0, y0, x0 + L, y1), "S": (x0, r.y0, x1, y0 + L), "N": (x0, y1 - L, x1, r.y1)}[q]
                mb.box(s[0], s[1], f.z - SLAB, s[2], s[3], f.z, "concrete", top=fm)
                mb.face([(x0, y0, f.z + f.h - SLAB), (x1, y0, f.z + f.h - SLAB), (x1, y1, f.z + f.h - SLAB), (x0, y1, f.z + f.h - SLAB)], style.get("ceiling", "ceiling"), (0, 0, -1))
            if r.kind == "stair" and prev and prev.stair:
                n = stair_numbers(prev.stair, plan.floors[k - 1].h, cl)
                l0, l1 = (0, n["near"]) if n["dog"] else (n["near"] + n["run"], n["L"])
                d = prev.stair["dir"]
                if d in "SW":
                    l0, l1 = n["L"] - l1, n["L"] - l0
                s = (x0, y0 + l0, x1, y0 + l1) if d in "NS" else (x0 + l0, y0, x0 + l1, y1)
                if l1 - l0 > .02:
                    mb.box(s[0], s[1], f.z - SLAB, s[2], s[3], f.z, "concrete", top=fm)
            else:
                mb.face([(x0, y0, f.z), (x1, y0, f.z), (x1, y1, f.z), (x0, y1, f.z)], fm, (0, 0, 1))
            up = r.stair and (k < nf - 1 or r.stair.get("top") or r.stair.get("up"))
            if r.kind != "open" and not up and not (r.h and not style.get("ceil_tall")) and not (r.kind == "stair" and under):
                zc = f.z + f.h - SLAB
                mb.face([(x0, y0, zc), (x1, y0, zc), (x1, y1, zc), (x0, y1, zc)], style.get("under_ceiling", "dvw_conc") if under else style.get("ceiling", "ceiling"), (0, 0, -1))
            lit = style.get("lit", 0)
            if lit and r.name not in style.get("own_light", ()) and not up and r.kind != "open" and not (r.h and not under) and (r.kind in ("hall",) or under or rg.random() < lit or r.name in style.get("lit_rooms", ())):
                zc, lm = f.z + f.h - SLAB, style.get("lamp", "line_light" if under or r.kind == "hall" else "room_light")
                W_, L_ = sorted((x1 - x0, y1 - y0))
                n = 1 if L_ < 4 else max(1, round(L_ / 3.4))
                along = x1 - x0 >= y1 - y0
                at = lambda u, v: (x0 + (x1 - x0) * u, y0 + (y1 - y0) * v) if along else (x0 + (x1 - x0) * v, y0 + (y1 - y0) * u)
                for i in range(n):
                    if style.get("round_lamps") and r.kind != "hall":
                        cx, cy = at((i + .5) / n, .5)
                        mb.tube((cx, cy, zc - .025), (cx, cy, zc + .04), .20, "dvw_trim", 16), mb.tube((cx, cy, zc - .085), (cx, cy, zc - .025), .14, lm, 16, r2=.18)
                        continue
                    h0 = min(1.5, L_ / n * .36)
                    for q in (.5,) if W_ < 5.5 else (.28, .72):
                        cx, cy = at((i + .5) / n, q)
                        hx, hy = (h0, .035) if along else (.035, h0)
                        mb.box(cx - hx, cy - hy, zc - .03, cx + hx, cy + hy, zc - .002, lm, skip="Z")
            if up:
                H = r.h if r.stair.get("up") else f.h
                stair(mb, cl, r.stair, f.z, H, k == nf - 2 or r.stair.get("top") or r.stair.get("up"), style.get("stair_mat", "concrete"))
            # flat roof over whatever has no storey above it
            if r.kind != "open" and not under and not r.h and not (pitched and k >= nf - 1):
                zr = f.z + f.h
                xs = sorted({r.x0, r.x1} | {v for q in over for v in (q.x0, q.x1) if r.x0 < v < r.x1})
                ys = sorted({r.y0, r.y1} | {v for q in over for v in (q.y0, q.y1) if r.y0 < v < r.y1})
                for a, b in zip(xs, xs[1:]):
                    for d, e in zip(ys, ys[1:]):
                        if not covered((a + b) / 2, (d + e) / 2) and not (pitched and not any(True for _ in over)):
                            q = next((q for q in over if q.kind == "open" and q.has((a + b) / 2, (d + e) / 2)), None)
                            if not q:
                                mb.face([(a, d, zr), (b, d, zr), (b, e, zr), (a, e, zr)], style.get("roof", "roof_felt"), (0, 0, 1))
        ph = style.get("parapet", .9)
        if not under and ph and not (pitched and k == nf - 1):
            crown = []                                 # stretches of wall that carry a parapet: (wall, from, to, room)
            for g in f.segs:
                R = [f.rooms.get(n) if n else None for n in (g.lo, g.hi)]
                if g.kind != "exterior" or (R[0] or R[1]).h:
                    continue
                s = .05 * (-1 if R[0] and R[0].kind != "open" else 1)
                us = sorted({g.u0, g.u1} | {v for q in over for v in ((q.x0, q.x1) if g.axis == "x" else (q.y0, q.y1)) if g.u0 < v < g.u1})
                run = []
                for a, b in zip(us, us[1:]):           # storeys above decide, stretch by stretch
                    p = ((a + b) / 2, g.c + s) if g.axis == "x" else (g.c + s, (a + b) / 2)
                    if any(q.has(*p) for q in over):
                        continue
                    if run and run[-1][1] == a:
                        run[-1][1] = b
                    else:
                        run.append([a, b])
                crown += [(g, a, b, R[0] or R[1]) for a, b in run]
            at = lambda g, u: (round(u, 3), round(g.c, 3)) if g.axis == "x" else (round(g.c, 3), round(u, 3))
            meets = Counter(at(g, u) for g, a, b, _ in crown for u in (a, b))
            under_wall = lambda p: any(q.kind != "open" and q.x0 - .01 < p[0] < q.x1 + .01 and q.y0 - .01 < p[1] < q.y1 + .01 for q in over)
            for g, a, b, inner in crown:
                z, t = f.z + f.h, g.t / 2
                hh = ph if k >= nf - 2 or nf == 1 else min(ph, 1.0)
                m = pick(ext, k, g, inner)
                stop = [under_wall(at(g, a)), under_wall(at(g, b))]                     # runs into the wall of the next storey
                ends = [not stop[0] and (meets[at(g, a)] == 1 or a == g.u0 and g.off[2]), not stop[1] and (meets[at(g, b)] == 1 or b == g.u1 and g.off[3])]
                a, b = a + t + .002 if stop[0] else a - g.off[0] if a == g.u0 else a, b - t - .002 if stop[1] else b + g.off[1] if b == g.u1 else b
                if b - a < .05:
                    continue
                bx = (a, g.c - t, z, b, g.c + t, z + hh) if g.axis == "x" else (g.c - t, a, z, g.c + t, b, z + hh)
                skip = "".join("" if e else ch for e, ch in zip(ends, "xX" if g.axis == "x" else "yY"))
                cp = style.get("coping", "concrete_new")
                mb.box(*bx, m, skip="z" + skip + ("Z" if cp else ""))
                if cp:
                    w = .04
                    bx = (a, g.c - t - w, z + hh, b, g.c + t + w, z + hh + .06) if g.axis == "x" else (g.c - t - w, a, z + hh, g.c + t + w, b, z + hh + .06)
                    mb.box(*bx, cp, skip=skip)
        lv = f"{tag}_{'B' if under else 'F'}{k}"
        shells.append((lv, mb))
        if gl.f:
            add(gl.mesh(lv + "_glass"), lv + "_glass", c, M)
    clean(*(mb for _, mb in shells))
    for lv, mb in shells:
        add(mb.mesh(lv + "_shell"), lv + "_shell", c, M)


def door(plan, f, g, o, B, mb, gl, style, c, M, P, U, z0, sg, outside, tag, rg, k):
    a, b, t, top = o.at - o.w / 2, o.at + o.w / 2, g.t / 2, z0 + o.h
    fr = style.get("frame", style.get("trim", "trim_white"))
    if o.leaf == "arch":
        if not style.get("rough") and o.h > 1.5:
            for u0, u1 in ((a, a + .03), (b - .03, b)):
                B(u0, -t - .012, z0, u1, t + .012, top, fr)
            B(a, -t - .012, top - .03, b, t + .012, top, fr)
        return
    if o.leaf in ("leaf", "pair"):
        for u0, u1 in ((a, a + .01), (b - .01, b)):
            B(u0, -t - .015, z0, u1, t + .015, top, fr)
        B(a, -t - .015, top - .02, b, t + .015, top, fr)
        for v0, v1 in ((-t - .02, -t), (t, t + .02)):
            B(a - .07, v0, z0, a, v1, top + .07, fr), B(b, v0, z0, b + .07, v1, top + .07, fr), B(a, v0, top, b, v1, top + .07, fr)
        kind = pick(style.get("out_door" if outside else "door", "flush"), o, k)
        for hinge, al, op in plan.leaves(f, o):
            s = 1 if al[0] * op[1] - al[1] * op[0] > 0 else -1
            ang = math.degrees(math.atan2(al[1], al[0])) + s * o.ang
            h = (hinge[0] + al[0] * .01, hinge[1] + al[1] * .01)
            add(leaf(kind, s), f"door_slot_{tag}", c, M @ TR(*h, z0 + .01, ang))
        return
    if o.leaf == "lift":
        m = o.at
        for u0, u1 in ((a, m - .003), (m + .003, b)):
            B(u0, -.03, z0, u1, .02, top, "alu")
        for u0, u1 in ((a - .08, a), (b, b + .08)):
            B(u0, -t - .015, z0, u1, t + .015, top + .08, "alu")
        B(a, -t - .015, top, b, t + .015, top + .08, "alu")
        return
    if o.leaf == "roller":
        frac = o.ang / 100
        zb = z0 + o.h * frac
        n = max(1, int((top - zb) / .10))
        for i in range(n):
            y = zb + (top - zb) * i / n
            B(a + .02, -.015, y, b - .02, .02 if i % 2 else .008, y + (top - zb) / n, style.get("roller", "galv"))
        for u0, u1 in ((a - .02, a + .06), (b - .06, b + .02)):
            B(u0, -t - .02, z0, u1, t + .03, top, "steel_grey")
        B(a - .06, -t - .30, top - .02, b + .06, -t, top + .36, "steel_grey")
        for u0 in (a - .30, b + .14):
            if outside and o.w > 2 and pick(style.get("posts", True), o, k):
                B(u0, t, z0 - .3, u0 + .16, t + .16, z0 + .95, "paint_yellow")
        return
    if o.leaf == "gate":
        m = pick(style.get("gate", "paint_green"), o, k)
        w = o.w / 2
        for u, d in ((a, 1), (b, -1)):
            base = P(u, 0, z0)
            ax = math.degrees(math.atan2(U[1] * d, U[0] * d))
            q = Matrix.Translation(base) @ Matrix.Rotation(math.radians(ax + style.get("gate_ang", 72) * d * (1 if (g.hi is not None) == (g.axis == "x") else -1)), 4, "Z")
            mb.M = q
            mb.box(.02, -.02, .08, w - .02, .02, o.h - .06, m)
            for x0 in (.02, w / 2 - .03, w - .08):
                mb.box(x0, -.045, .06, x0 + .06, .045, o.h - .04, m)
            for y in (.08, o.h / 2, o.h - .12):
                mb.box(.02, -.04, y, w - .02, .04, y + .06, m)
            for x0 in (w * .25, w * .72):
                mb.box(x0 - .12, -.05, o.h * .62, x0 + .12, .05, o.h * .62 + .24, m)
            mb.M = None
