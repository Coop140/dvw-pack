"""Lanes 2 to 11: buildings, yards, fences, plants and gear.

Positions are lane-local metres (x along the lane's width, y north before the lane is turned).
"""
import math
from mathutils import Vector
import build_plan as BP
import buildings as B
import dvw as D
import props as P
import roofs as RF
from furnish import furnish
from kit import MB, TR, add, proto, rng, text_mesh
from site_ground import lane_matrix


HOME = {"walls": {"plaster": "drywall"}, "ceiling": "ceil_white", "skirting": "dvw_trim", "round_lamps": True}      # clean finished rooms


# ---- helpers -----------------------------------------------------------------------------
def spot(plan, x, y, z=0, deg=0, at="mid"):
    """Lane matrix that puts the plan's middle (or the middle of its front) on x, y."""
    x0, y0, x1, y1 = plan.box
    return TR(x, y, z, deg) @ TR(-(x0 + x1) / 2, -(y0 + y1) / 2 if at == "mid" else -y0)


def outside(plan, k=0):
    """Outside person doors: (door, point on the outer face, outward normal)."""
    for d in plan.floors[k].doors:
        if d.b == "out":
            g = d.seg
            n = ((0, -1) if g.lo is None else (0, 1)) if g.axis == "x" else ((-1, 0) if g.lo is None else (1, 0))
            p = (d.at, g.c) if g.axis == "x" else (g.c, d.at)
            yield d, (p[0] + n[0] * g.t / 2, p[1] + n[1] * g.t / 2), n


def face(p, n, z=0):
    """Frame standing on a wall face with -y pointing away from it."""
    return TR(p[0], p[1], z, math.degrees(math.atan2(n[0], -n[1])))


def steps(mb, z, w=1.7, land=1.35, m="dvw_conc", rl="dvw_trim", light=True):
    """Landing level with the floor and steps down to the yard, straight out from the door."""
    n = max(1, math.ceil(z / .18))
    r, g = z / n, .29
    mb.box(-w / 2, -land, -z - .3, w / 2, 0, -.012, m, skip="Y")
    for i in range(1, n):
        mb.box(-w / 2, -land - i * g, -z - .3, w / 2, -land - (i - 1) * g, -i * r - .012, m, skip="Y")
        if light and i % 2 == 0:
            mb.box(-w / 2 + .15, -land - i * g - .004, -i * r - .06, w / 2 - .15, -land - i * g, -i * r - .045, "line_light")
    if z > .5:
        run = (n - 1) * g
        for s in (-w / 2 + .04, w / 2 - .04):
            BP.rail(mb, [(s, -.06, -.012), (s, -land + .05, -.012)], 1.0, rl), BP.rail(mb, [(s, -land + .05, -.012), (s, -land - run + .05, -z + r - .012)], 1.0, rl)


def stoops(plan, c, T, z, seen=(), m="dvw_conc", mat=None):
    """Steps or a door slab at every outside person door. Neighbours sit 6 mm apart in height, so they never fight."""
    for i, (d, p, n) in enumerate(outside(plan)):
        if d.leaf not in ("leaf", "pair") or d.b != "out" or ((plan.roof or {}).get("porch") and n == (0, -1)):
            continue
        k = f"steps_{z:.2f}_{m}"
        add(proto(k, lambda mb: steps(mb, z, 1.7 if z > .3 else 1.5, 1.4 if z > .3 else 1.15, m)), k, c, T @ face((p[0] + n[0] * .004 * (i % 2), p[1] + n[1] * .004 * (i % 2)), n, -.006 * (i % 2)))


def door_lights(plan, c, T, h=2.62, k0=0):
    """Thin light over every outside person door."""
    for k, f in enumerate(plan.floors):
        if f.z < -1:
            continue
        for d, p, n in outside(plan, k):
            if d.leaf in ("leaf", "pair") and f.rooms[d.a].kind != "open":
                add(proto("door_light", lambda mb: (mb.box(-.55, -.07, 0, .55, 0, .06, "dvw_trim"), mb.box(-.5, -.055, -.012, .5, -.025, 0, "line_light"))), "entrance_light", c, T @ TR(0, 0, f.z) @ face(p, n, h))


def hang_ac(plan, c, T, prob, seed=0, drop=.72, floors=None):
    """Air-conditioning boxes under some windows."""
    r = rng("ac", plan.name, seed)
    for k, f in enumerate(plan.floors):
        if floors is not None and k not in floors:
            continue
        for w in f.wins:
            if w.kind in ("slit", "port", "bridge", "shop") or w.sill < .7:
                continue
            for u, g in zip(w.at, w.seg):
                if r.random() < prob and None in (g.lo, g.hi):
                    n = ((0, -1) if g.lo is None else (0, 1)) if g.axis == "x" else ((-1, 0) if g.lo is None else (1, 0))
                    p = (u, g.c) if g.axis == "x" else (g.c, u)
                    q = (p[0] + n[0] * (g.t / 2 + .16), p[1] + n[1] * (g.t / 2 + .16))
                    add(proto("ac_unit", P.ac_unit), "ac_unit", c, T @ face(q, n, f.z + w.sill - drop))


def pitched(plan, style, c, T, z):
    """Roof for a house plan, from plan.roof."""
    r, f = plan.roof, plan.floors[-1]
    x0, y0, x1, y1 = plan.box
    e = f.ext / 2
    top, mb = f.z + f.h, MB()
    cover, wall, trim = style.get("cover", r.get("cover", "shingle_dark")), style.get("gable", style["ext"] if isinstance(style["ext"], str) else "render_char"), style.get("eaves", style.get("trim", "dvw_trim"))
    t = r["type"]
    if t == "gable" and r.get("garage"):
        RF.gable(mb, x0 - e, y0 - e, 11.4 + e, y1 + e, top, "x", r["pitch"], r["over"], cover, wall, trim, -z)
        z1 = plan.floors[0].h
        RF.gable(mb, 11.4 + e + .01, y0 - e, x1 + e, 6.6 + e, z1, "x", r["pitch"], r["over"], cover, wall, trim, -z, ends=(False, True), pipes=(x1,))
    elif t == "gable" and r.get("porch"):
        q = r["porch"]
        RF.gable(mb, x0 - e, y0 - e - q, x1 + e, y1 + e, top, r["ridge"], r["pitch"], r["over"], cover, wall, trim, -z, pipes=(y1,))
        mb.box(x0 - e, y0 - q - e, -.28, x1 + e, y0 - e, -.012, "dvw_conc", skip="Y")
        mb.box(x0 - e, y0 - q - e, top - .32, x1 + e, y0 - q - e + .22, top, trim), mb.box(x0 - e, y0 - q - e, top - .03, x1 + e, y0 - e, top - .012, trim)
        for x in (x0 + .1, x0 + 3.1, x1 - 2.6, x1 - .1):
            mb.box(x - .19, y0 - q - e - .02, -.012, x + .19, y0 - q - e + .36, .95, style.get("base", "dvw_stone")), mb.box(x - .10, y0 - q - e + .07, .95, x + .10, y0 - q - e + .27, top - .32, trim)
        for a, b in ((x0 + .1, x0 + 3.1), (x1 - 2.6, x1 - .1)):
            BP.rail(mb, [(a + .2, y0 - q - e + .17, 0), (b - .2, y0 - q - e + .17, 0)], .92, trim, 3)
        mb.box(3.5, y0 - q - .55, -.4, 5.7, y0 - q - e, -.15, "dvw_conc")
        D.strip(mb, (x0 + .3, y0 - q + .35, top - .045), (x1 - .3, y0 - q + .35, top - .045), .025)
    elif t == "gable":
        RF.gable(mb, x0 - e, y0 - e, x1 + e, y1 + e, top, r["ridge"], r["pitch"], r["over"], cover, wall, trim, -z)
    elif t == "hip":
        RF.hip(mb, x0 - e, y0 - e, x1 + e, y1 + e, top, r["pitch"], r["over"], cover, trim, -z)
    elif t == "ell":
        RF.ell(mb, 6.0 + e, x1 + e, y0 - e, 0 - e, y1 + e, top, r["pitch"], r["over"], cover, wall, trim, -z)
    elif t == "shed":
        RF.shed(mb, x0 - e, y0 - e, x1 + e, y1 + e, top, r["pitch"], .45, cover, wall, trim)
    else:
        return
    n = plan.name + "_roof"
    add(mb.mesh(n), n, c, T)


def house(s, c, M, plan, style, T, z=0.0, seed=0, stoop=True, lights=True):
    """Shell, roof, steps, door lights and furniture. T places the plan in the lane, z included."""
    W = M @ T
    BP.build(plan, style, c, W, seed)
    if plan.roof:
        pitched(plan, style, c, W, z)
    if stoop and z > .05:
        stoops(plan, c, W, z)
    if lights:
        door_lights(plan, c, W)
    s.plan(W, plan)
    furnish(plan, c, W)
    return W


def put(c, M, fn, spots, **k):
    """Copies of a prop: spots = [(x, y, deg)] or (x, y, deg, z)."""
    for q in spots:
        P.place(fn, c, M, q[0], q[1], q[3] if len(q) > 3 else 0, q[2] if len(q) > 2 else 0, **k)


def masts(c, M, spots, h=9.0):
    for x, y, d in spots:
        add(proto(f"mast_{h}", D.mast, h), "light_mast", c, M @ TR(x, y, 0, d))


def arc(cx, cy, r, a0, a1, n=8):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def letters(c, M, txt, size, x, y, z, deg=0, m="dvw_letter", depth=.05):
    add(text_mesh(f"letters_{txt}_{size}_{m}", txt, size, m, depth=depth), "sign_letters", c, M @ TR(x, y, z, deg))


# ---- lane 2: distribution warehouse ------------------------------------------------------
def dock_apron(mb):
    """Steel wheel guides in front of every dock and a drain across the slab."""
    for i in range(B.DOCKS):
        for s_ in (-1, 1):
            x = B.DOCK(i) - 35 + s_ * 1.42
            pts = (x, -5.75, .10), (x, -7.25, .10), (x + s_ * .26, -7.72, .10)
            for p, q in zip(pts, pts[1:]):
                mb.tube(p, q, .07, "steel_grey", 12)
            for p in pts:
                mb.box(p[0] - .11, p[1] - .07, 0, p[0] + .11, p[1] + .07, .07, "steel_grey")
    mb.box(-34.4, -11.15, 0, 1.0, -10.85, .026, "steel_grey"), mb.box(-34.37, -11.11, .02, .97, -10.89, .033, "black")


def lane02(s, c):
    M, plan = lane_matrix(2), B.warehouse_a()
    Z = 1.2
    s.rect(M, -36.8, -27.8, 36.8, 27.8, "gravel", "keep"), s.rect(M, -34.8, -17.8, 1.4, -4.8, "conc"), s.rect(M, 13, 16.2, 24.5, 21.8, "conc")
    s.road(M, [(37, 14), (30, 13.4), (26.5, 6), (25, -6), (27, -12.6), (37, -14)], 5), s.road(M, [(27, -8), (12, -17), (-8, -21), (-30, -21)], 5)
    T = TR(-35, -5, Z)
    style = dict(ext=lambda k, g, r: "dvw_clad", trim="dvw_trim", frame="dvw_trim", door="flush", out_door="steel", parapet=0, roller="dvw_trim", curtains=False, walls={"corrugated": "clad_white"}, lit=.8, posts=lambda o, k: o.w > 3)
    W = house(s, c, M, plan, style, T, Z, stoop=False, lights=False)
    mb, gl = MB(), MB()
    RF.portal(mb, -.15, -.15, 48.15, 30.15, 8.0, 6, 6, "dvw_roof", "dvw_clad", gl)
    mb.box(-.2, -.2, -Z - .3, 48.2, 30.2, -.015, "dvw_conc")
    # dark band with a line of light under the eaves
    for a in ((-.21, -.21, 48.21, -.15), (-.21, 30.15, 48.21, 30.21), (-.21, -.15, -.15, 30.15), (48.15, -.15, 48.21, 30.15)):
        mb.box(a[0], a[1], 6.7, a[2], a[3], 7.86, "dvw_trim")
    for a, b in (((-.2, -.235, 6.66), (48.2, -.235, 6.66)), ((48.235, -.2, 6.66), (48.235, 30.2, 6.66))):
        D.strip(mb, a, b, .04)
    for i in range(9):
        for y in (-.24, 30.24):
            mb.tube((min(max(6 * i, .3), 47.7), y, -Z), (min(max(6 * i, .3), 47.7), y, 6.6), .06, "dvw_trim", 8, caps=False)
    for i in range(B.DOCKS):                                             # docks
        x = B.DOCK(i)
        for s_ in (-1, 1):
            mb.box(x + s_ * 1.36, -.72, -.05, x + s_ * 1.78, -.15, 3.5, "rubber"), mb.box(x + s_ * 1.0 - .13, -.33, -.55, x + s_ * 1.0 + .13, -.2, -.08, "black")
        mb.box(x - 1.78, -.72, 3.06, x + 1.78, -.15, 3.55, "rubber"), D.strip(mb, (x - 1.2, -.74, 3.62), (x + 1.2, -.74, 3.62), .03), mb.box(x - 1.3, -.78, 3.64, x + 1.3, -.15, 3.7, "dvw_trim")
        mb.box(x - 1.0, .16, -.005, x + 1.0, 2.6, .006, "steel_grey")
    # ramp up to the east roller door
    x0, x1, yc = 48.2, 58.6, 24.0
    mb.face([(x0, yc - 2.3, -.012), (x0, yc + 2.3, -.012), (x1, yc + 2.3, -Z + .01), (x1, yc - 2.3, -Z + .01)], "dvw_conc", (0, 0, 1))
    for y in (yc - 2.45, yc + 2.45):
        mb.profile([(y - .15, -Z - .3), (y + .15, -Z - .3), (y + .15, .22), (y - .15, .22)], x0, x0 + .01, "dvw_conc")
        for q, n in ((y - .15, -1), (y + .15, 1)):
            mb.face([(x0, q, -Z - .3), (x1, q, -Z - .3), (x1, q, -Z + .2), (x0, q, .22)], "dvw_conc", (0, n, 0))
        mb.face([(x0, y - .15, .22), (x0, y + .15, .22), (x1, y + .15, -Z + .2), (x1, y - .15, -Z + .2)], "dvw_conc", (0, 0, 1)), mb.face([(x1, y - .15, -Z - .3), (x1, y + .15, -Z - .3), (x1, y + .15, -Z + .2), (x1, y - .15, -Z + .2)], "dvw_conc", (1, 0, 0))
        BP.rail(mb, [(x0 + .1, y, .22), (x1 - .1, y, -Z + .2)], .95, "dvw_trim")
    for d, p, n in outside(plan):
        if d.leaf == "leaf":
            add(proto("dock_steps", steps, Z), "dock_steps", c, W @ face(p, n))
    door_lights(plan, c, W)
    add(mb.mesh("L02_roof_and_docks"), "L02_roof_and_docks", c, W), add(gl.mesh("L02_roof_glass"), "L02_roof_glass", c, W)
    for i in range(B.DOCKS):
        letters(c, W, str(i + 1), .95, B.DOCK(i), -.16, 4.55)
    letters(c, W, "02", 2.6, 43.2, -.20, 5.05), letters(c, W, "DISTRIBUTION", .62, 33.6, -.16, 5.6), letters(c, W, "02", 2.6, 48.20, 6.5, 5.05, 90)
    # inside: racking, staging, packing
    for j, x in enumerate((3.0, 8.4, 13.8, 19.2, 24.6, 30.0)):
        for k, dx in enumerate((0, 1.25)):
            add(proto(f"rack_{(j + k) % 4}", P.rack, 6, 4, (j + k) % 4), "pallet_rack", c, W @ TR(x + dx, 12.0, 0, 90))
    r = rng("dispatch")
    for i in range(B.DOCKS):
        for y in (3.6, 5.0, 6.4):
            if r.random() < .7:
                P.place(P.pallet, c, W, B.DOCK(i) + r.choice((-.75, .75)), y, 0, 90 + r.uniform(-4, 4), load=r.choice((1, 2, 3)))
    for x, y, d in ((38.5, 13, 0), (38.5, 16.2, 0), (38.5, 26.5, 0), (42.5, 28.8, 0)):
        P.place(P.workbench, c, W, x, y, 0, d)
    put(c, W, P.shelf, [(37 + 2.6 * i, 29.5, 0) for i in range(2)], w=2.4), put(c, W, P.crate, [(41.5, 12.2, 8), (42.7, 12.4, -5), (42.0, 12.3, 20, .9)])
    lt = MB()
    for y in (7.0, 11.0) + tuple(15.0 + 5 * i for i in range(3)):
        for i in range(8):
            D.strip(lt, (2 + i * 6, y, 7.3), (5.2 + i * 6, y, 7.3), .07), lt.box(1.95 + i * 6, y - .05, 7.33, 5.25 + i * 6, y + .05, 7.40, "dvw_trim")
    add(lt.mesh("L02_inside_lights"), "L02_inside_lights", c, W)
    # yard
    D.fence(c, [(-37, -28), (37, -28), (37, 28), (-37, 28), (-37, -28)], M, gaps=[(1, 10.7, 17.3), (1, 36.85, 45.98)], name="L02_fence")
    put(c, M, P.container, [(29, -25.9, 0), (22.6, -25.9, 180), (29.2, -23.2, 180, 0), (29, -25.9, 0, 2.6)], m="dvw_clad"), put(c, M, P.container, [(16.2, -25.9, 0), (22.8, -25.9, 0, 2.6)], m="clad_rust")
    put(c, M, P.pallet, [(-34.5 + 1.5 * i, -26.6, 0) for i in range(4)] + [(-34.5, -26.6, 0, .13), (-33.0, -26.6, 0, .13)], load=0), put(c, M, P.ibc, [(-27, -26.3, 0), (-25.7, -26.3, 0), (-27, -26.3, 0, 1.17)]), put(c, M, P.drum, [(-23.9, -26.5, 0), (-23.2, -26.6, 0), (-23.6, -26.0, 0)])
    mb, r = MB(), rng("dock apron")
    dock_apron(mb), add(mb.mesh("L02_dock_apron"), "L02_dock_apron", c, M)
    for i, n in ((0, 10), (2, 6), (3, 8)):                              # stacks of empty pallets between the docks
        put(c, M, P.pallet, [(B.DOCK(i) - 31.98 + r.uniform(-.03, .03), -5.95 + r.uniform(-.03, .03), r.uniform(-2, 2), .02 + .13 * k) for k in range(n)], load=0)
    put(c, M, P.dumpster, [(-12, -26.4, 180), (-9.4, -26.4, 180)]), put(c, M, D.bollard, [(13.9, 16.0, 0), (13.9, 22.0, 0), (24.2, 16.0, 0), (24.2, 22.0, 0)] + [(-35 + B.DOCK(i) + s_ * 2.05, -6.2, 0) for i in range(B.DOCKS) for s_ in (-1, 1)])
    put(c, M, P.reel, [(33.5, 3.5, 90), (33.5, 2.0, 90)]), put(c, M, P.crate, [(18.2, 26.0, 5), (19.4, 26.1, -8), (18.8, 26.0, 12, .9), (22, 26.2, 0)])
    masts(c, M, [(-35.6, -26.6, 180), (1.5, -26.8, 180), (35.6, -3, 90), (15.5, 26.6, 0)])
    return dict(name="WAREHOUSE", start=(31, 22.6, 0), fenced=True)


# ---- lane 3: walled compound -------------------------------------------------------------
def lane03(s, c):
    M = lane_matrix(3)
    main, guest, gate, shop = B.stronghold()
    A, B_, C_, E = (-25, -31), (36, -33), (37, 29), (-23, 33)
    s.poly(M, [A, B_, C_, E], "dirt", "keep"), s.road(M, [(-41, -20), (-35.5, -21), (-32.6, -26.4), (-26, -27.5), (0, -28), (14, -28.6)], 4.6), s.road(M, [(-34.5, -20), (-33.2, -8), (-33.2, 8), (-35, 18), (-41, 20)], 4.6), s.road(M, [(-41, 20), (-34, 19.6), (-22, 19.4)], 4)
    s.poly(M, [(14, -31), (34, -32), (35, -2), (24, 0), (19, -8), (13, -23)], "gravel"), s.poly(M, [(-1, -7), (20.5, -6), (20.5, 11), (-1, 10)], "conc")
    st = dict(ext="render_stone", trim="dvw_trim", frame="dvw_trim", door="flush", out_door="steel", roof="dvw_roof", parapet=.95, coping="dvw_trim", lit=.85, **HOME)
    main_ext = lambda k, g, r: ("dvw_stone", "render_char", "render_stone", "render_char")[k]
    W = house(s, c, M, main, {**st, "ext": main_ext, "door": "panel_dark", "lit": .97}, TR(2, -4, .15, 4), .15)
    mb = MB()
    for z in (3.1, 6.2):                                                 # floor bands, balcony edge and light
        for a in ((-.21, -.21, 16.41, -.15), (-.21, 12.75, 16.41, 12.81), (-.21, -.15, -.15, 12.75), (16.35, -.15, 16.41, 12.75)):
            mb.box(a[0], a[1], z - .16, a[2], a[3], z + .16, "dvw_trim")
    D.edge_line(mb, [(-.24, -.24, 6.12), (16.44, -.24, 6.12), (16.44, 12.84, 6.12), (-.24, 12.84, 6.12), (-.24, -.24, 6.12)], .035)
    mb.box(-2.4, 4.7, 2.72, -.15, 7.9, 2.92, "dvw_trim"), D.strip(mb, (-2.2, 6.3, 2.70), (-.4, 6.3, 2.70), .03)
    for y in (4.85, 7.75):
        mb.box(-2.35, y - .06, -.2, -2.23, y + .06, 2.72, "dvw_trim")
    add(mb.mesh("L03_main_trim"), "L03_main_trim", c, W)
    G = house(s, c, M, guest, st, spot(guest, -5.5, -20.35, .12, 178.8), .12)
    house(s, c, M, gate, st, spot(gate, -20.8, -21.0, .12, 178.8), .12)
    house(s, c, M, shop, {**st, "roller": "dvw_trim"}, spot(shop, 32.1, -10.2, .1, -91), .1)
    hang_ac(main, c, W, .35), hang_ac(guest, c, G, .5)
    # walls
    mb = MB()
    P.wall_run(mb, [E, A, B_, C_, E], 4.6, .42, "dvw_stone", cap="dvw_trim", razor=True, gaps=[(0, 11.6, 15.6), (0, 58.3, 62.5)])
    y = lambda x: -23.2 - (x + 24.7) * .0207
    for a, b in ((-24.7, -24.15), (-17.45, -13.05), (2.05, 14.0)):
        P.wall_run(mb, [(a, y(a)), (b, y(b))], 3.2, .3, "dvw_stone", cap="dvw_trim")
    P.wall_run(mb, [(14, -24.0), (14.1, -25.9)], 3.2, .3, "dvw_stone", cap="dvw_trim"), P.wall_run(mb, [(14.3, -30.0), (14.4, -32.2)], 3.2, .3, "dvw_stone", cap="dvw_trim")
    P.wall_run(mb, [(-22.6, 21.6), (-7.5, 21.0), (-7.2, 32.0)], 1.5, .3, "dvw_stone", gaps=[(0, 11, 12.6)]), P.wall_run(mb, [(13.6, 30.0), (13.2, 7.2), (22, 6.8), (35.8, 6.2)], 1.1, .3, "dvw_stone", cap="dvw_trim", gaps=[(1, 3, 4.6)])
    add(mb.mesh("L03_walls"), "L03_walls", c, M)

    def leafgate(mb, w=2.05, h=3.0):
        mb.box(0, -.03, .08, w, .03, h, "dvw_trim")
        for i in range(8):
            mb.box(.05 + i * w / 8, -.05, .12, .05 + i * w / 8 + .12, .05, h - .04, "dvw_black")
    q = proto("compound_gate", leafgate)
    for x, yy, d in ((-24.75, -29.6, 20), (-24.88, -25.35, -14), (-23.8, 17.0, 14), (-23.68, 20.95, -8), (14.1, -25.95, 200), (14.3, -29.95, 165)):
        add(q, "compound_gate", c, M @ TR(x, yy, 0, d))
    for yy, t in ((-27.5, 5.2), (19, 5.2)):                              # line of light over each gate
        mb = MB()
        x = -24.9 if yy < 0 else -23.7
        mb.box(x - .35, yy - 2.4, 4.72, x + .35, yy + 2.4, 5.05, "dvw_trim"), D.strip(mb, (x - .2, yy - 2.0, 4.70), (x - .2, yy + 2.0, 4.70), .04)
        add(mb.mesh("L03_gate_head"), "L03_gate_head", c, M)
    for yy in (-19.5, -12, -4.5, 3, 10.5, 25.5):                          # wall lights along the road side
        D.sconce(c, M, -25 + (yy + 31) / 32 - .215, yy, 2.35, -91.8)
    # yard life
    put(c, W, P.tank, [(5.4, 10.6, 0, 9.3), (7.4, 10.8, 20, 9.3)]), put(c, W, P.dish, [(9.6, 2.0, 30, 9.3), (6.4, 1.2, 10, 9.3)]), put(c, W, P.solar, [(7 + 1.2 * i, 5.8, 0, 9.3) for i in range(4)] + [(7 + 1.2 * i, 8.0, 0, 9.3) for i in range(3)])
    # front court: ring drive round an old tree, paved way to the house, lit canopy and planters at the entrance
    put(c, M, D.tree_ring, [(-12.4, 1.6, 0)], r=2.4), s.tree(M, -12.4, 1.6, "oak", 2, .95)
    s.road(M, arc(-12.4, 1.6, 6.0, 0, 360, 24), 4.2, tracks=True, curve=False), s.road(M, [(-22, 19.2), (-17.5, 14.5), (-14.4, 7.4)], 4.0, curve=False), s.rect(W, -5.4, 4.1, -.15, 8.5, "conc"), s.rect(W, -2.2, -2.0, 0, 14.0, "conc")
    put(c, W, P.planter, [(-1.05, 1.6, 90, -.132), (-1.05, 11.0, 90, -.132)], L=3.4, W=.8), put(c, W, D.bollard, [(-5.2, 3.7, 0, -.13), (-5.2, 8.9, 0, -.13), (-3.0, 3.7, 0, -.13), (-3.0, 8.9, 0, -.13)])
    for yy in (.4, 1.6, 2.8, 9.8, 11.0, 12.2):
        shrub(c, W, -1.05, yy, .29, 1, .5, yy * 60)
    for yy in (4.35, 8.25):
        D.sconce(c, W, -.15, yy, 1.95, -90)
    for xx in (3.0, 6.0, 11.1, 15.4):
        D.sconce(c, W, xx, -.15, 2.05)
    mb = MB()                                                            # covered walk along the guest house
    D.roof(mb, -.5, -2.7, 15.5, -.15, 2.72, .24, [((.2, -2.35), (14.8, -2.35)), ((.2, -.6), (14.8, -.6))])
    for xx in (-.2, 3.1, 7.3, 12.2, 15.2):
        D.column(mb, xx, -2.4, 2.72, .3, .16, .4)
    mb.box(-.5, -2.8, -.3, 15.5, -.15, .02, "dvw_conc", skip="Y", top="dvw_paving")
    add(mb.mesh("L03_guest_walk"), "L03_guest_walk", c, G)
    mb = MB()
    P.wall_run(mb, [(14.05, -23.7), (15.2, -12.4), (24.6, -12.0)], 2.6, .3, "dvw_stone", cap="dvw_trim", gaps=[(0, 5.6, 8.6), (1, 2.6, 4.2)])
    P.wall_run(mb, [(-3.4, 9.6), (-3.8, 16.2), (-7.2, 21.0)], 2.2, .3, "dvw_stone", cap="dvw_trim", gaps=[(0, 2.4, 4.0)])
    add(mb.mesh("L03_inner_walls"), "L03_inner_walls", c, M)
    for i in range(4):                                                   # kitchen garden in raised beds, orchard in rows
        put(c, M, P.garden_bed, [(16.4 + 4.6 * i, 10.0, 2)], seed=i)
    put(c, M, P.well, [(-19.6, -8.6, 0)]), put(c, M, P.clothesline, [(-11, -13.0, -1)]), put(c, M, P.trellis, [(-13, 12.5, 4)]), put(c, M, P.bench, [(-13.5, 11.6, 10), (-9.0, 4.2, 40), (-15.4, -1.6, 215)]), put(c, M, P.generator, [(25.5, -20.4, 5)])
    put(c, M, P.drum, [(26.2, -4.6, 0), (26.9, -4.3, 0), (26.6, -5.2, 0)]), put(c, M, P.tyres, [(27.2, -19.0, 0), (26.4, -18.6, 0)]), put(c, M, P.crate, [(-20, -12, 12), (-19, -11.4, 30), (24.4, 1.5, 5)]), put(c, M, P.firewood, [(-22.2, -3, 88), (-22.1, 0, 88)]), put(c, M, P.haystack, [(-19, 29, 0), (-13, 29.6, 40)], s=.6)
    put(c, M, P.sandbags, [(-19.5, -25.0, 0), (-16.2, -25.1, 3)], L=2.6, rows=8), put(c, M, P.jersey, [(-29.5, -23.4, 40), (-30.2, -30.2, 0)])
    for i in range(12):
        s.tree(M, 17.0 + 5.0 * (i % 4), 14.6 + 5.2 * (i // 4), "oak", i % 3, .54 + .05 * (i % 3))
    for x, yy, i in ((-20.4, 9.4, 1), (-1.5, 15.6, 2), (-18.0, -16.6, 0), (5.5, 24.5, 1), (30.5, -27.6, 0)):
        s.tree(M, x, yy, "oak", i, .70)
    for x, yy in ((4, -8.2), (7, -8.4), (15.5, -8.0), (17.5, -7.6), (22, 1), (23, 9)):
        s.bush(M, x, yy, 1, .8)
    masts(c, M, [(-34.6, -14, 90), (-34.4, 13, 90)])
    return dict(name="COMPOUND", start=(-36.4, -30.2, 180))


# ---- lane 4: suburban street -------------------------------------------------------------
def lane04(s, c):
    M = lane_matrix(4)
    hs = {p.name.split("_")[-1]: p for p in B.suburb()}
    Z = .2
    road = [(56, 25)] + arc(-28, 13, 12, 90, 180) + arc(-28, -13, 12, 180, 270) + [(56, -25)]
    s.road(M, road, 7.3, curve=False)
    from site_ground import offset
    for o in (-5.9, 5.9):
        q = offset(road, o)
        s.line(M, q[:1] + q[1:-1] + q[-1:], 1.4, "conc")
    s.rect(M, -52, 28.7, 47, 49.5, "lawn", "keep"), s.rect(M, -52, -49.5, 56, -28.7, "lawn", "keep"), s.poly(M, [(-36.3, 14), (-28, 21.3), (54, 21.3), (54, -21.3), (-28, -21.3), (-36.3, -14)], "lawn", "keep")
    looks = [dict(ext="side_char", cover="shingle_dark", trim="dvw_trim", out_door="panel_dark", base="dvw_stone"), dict(ext="side_stone", cover="shingle_brown", trim="dvw_trim", out_door="panel_dark"), dict(ext="timber_black", cover="shingle_dark", trim="dvw_trim", out_door="flush", gable="side_black"),
             dict(ext="side_green", cover="shingle_grey", trim="dvw_trim", out_door="panel_dark"), dict(ext="brick_ox", cover="shingle_dark", trim="dvw_trim", out_door="panel_dark", gable="side_char"), dict(ext="side_black", cover="shingle_dark", trim="dvw_trim", out_door="flush"),
             dict(ext="side_navy", cover="shingle_grey", trim="siding_white", eaves="siding_white", out_door="panel_dark"), dict(ext="side_bone", cover="shingle_dark", trim="dvw_trim", out_door="panel_dark"), dict(ext="brick_char", cover="shingle_dark", trim="dvw_trim", out_door="flush", gable="timber_black"),
             dict(ext="side_wine", cover="shingle_dark", trim="dvw_trim", out_door="panel_dark")]
    lots = [("N", x, 36, 180 - 180, k, l) for x, k, l in ((37, "colonial", 0), (16.5, "ranch", 2), (-4, "bungalow", 3), (-24.5, "ell", 4), (-44, "cottage", 5))]
    lots += [("S", x, -36, 180, k, l) for x, k, l in ((44, "duplex", 8), (23.5, "cottage", 7), (3, "colonial", 6), (-17.5, "bungalow", 9), (-38, "ranch", 1))]
    lots += [("A", x, 14, 180, k, l) for x, k, l in ((41, "cottage", 6), (20.5, "duplex", 5), (0, "ranch", 0), (-20.5, "colonial", 1))]
    lots += [("B", x, -14, 0, k, l) for x, k, l in ((41, "ranch", 9), (20.5, "colonial", 2), (0, "cottage", 8), (-20.5, "duplex", 3))]
    r = rng("suburb")
    for i, (row, x, y, deg, kind, look) in enumerate(lots):
        p = hs[kind]
        T = spot(p, x, y, Z, deg if row in "SB" and deg else 0, "front") if row in "NB" else spot(p, x, y, Z, 180, "front")
        W = house(s, c, M, p, {**looks[look], "frame": "dvw_trim", "door": "panel_white", "parapet": 0, "roller": "dvw_black", "lit": .6, "posts": False, **HOME, "skirting": "trim_white"}, T, Z, seed=i)
        x0, y0, x1, y1 = p.box
        L = 7.3
        doors = [(d.at, q[1]) for d, q, n in outside(p) if n == (0, -1) and d.leaf == "leaf"]
        rollers = [(d.at, q[1]) for d, q, n in outside(p) if d.leaf == "roller"]
        for dx, dy in doors:
            s.rect(W, dx - .65, y0 - 5.6, dx + .65, dy - (2.6 if p.roof.get("porch") else 0), "conc")
        half = 10.1
        cx = (x0 + x1) / 2
        gx = rollers[0][0] if rollers else min(x1 + 2.0, cx + half - 1.35) if kind != "duplex" else None
        if gx is not None:
            s.rect(W, gx - (2.6 if rollers else 1.25), y0 - L - .3, gx + (2.6 if rollers else 1.25), rollers[0][1] if rollers else y0 + 3, "conc")
        g = lambda f_, a, b, d=0, **k: P.place(f_, c, W, a, b, -Z, d, **k)
        g(P.mailbox, (gx or x0 + 1) - 3.2, y0 - L + .3)
        num = f"{4}-{i + 1:02d}"
        dx, dy = doors[0]
        D.plate(c, W @ TR(dx + .80, dy, 1.80, 0, .5), 0, 0, 0, 0, num), D.sconce(c, W, dx - .95, dy, 1.85)
        for q in range(3):
            bx = x0 + .8 + r.uniform(0, x1 - x0 - 1.6)
            if all(abs(bx - a) > 1.3 for a, _ in doors) and (gx is None or abs(bx - gx) > 3.2):
                s.bush(W, bx, y0 - .8, r.choice((0, 1, 3)), r.uniform(.6, .95))
        if r.random() < .75:
            tx = x0 + 1.5 if gx is None or gx > (x0 + x1) / 2 else x1 - 1.5
            s.tree(W, tx, y0 - 3.4, "oak", r.randint(0, 2), r.uniform(.55, .8))
        # back yard
        back = {"N": 49 - y, "S": 49 - 36, "A": 14, "B": 14}[row]
        by, fy = y0 + back - .2, y0 + 3.2
        ends = [q for q in range(len(lots)) if lots[q][0] == row]
        if i == (ends[0] if row in "NB" else ends[-1]):
            P.board_fence(c, [(cx + half, fy), (cx + half, by)], W @ TR(0, 0, -Z), 1.83, "fence_dark", seed=i + 200)
        P.board_fence(c, [(cx - half, fy), (cx - half, by)], W @ TR(0, 0, -Z), 1.83, "fence_dark", seed=i)
        if cx - half < x0 - 1.4:
            P.board_fence(c, [(cx - half, fy), (x0 - 1.2, fy)], W @ TR(0, 0, -Z), 1.83, "fence_dark", seed=i + 50)
        if cx + half > x1 + 1.4 and gx is not None and not (rollers == [] and gx > x1):
            P.board_fence(c, [(x1 + 1.2, fy), (cx + half, fy)], W @ TR(0, 0, -Z), 1.83, "fence_dark", seed=i + 90)
        room = by - y1
        if room > 4.0:
            pick = r.choice((0, 1, 2, 3))
            if pick == 0:
                g(P.swing_set, cx - 4, by - 2.0)
            if pick in (1, 3):
                g(P.garden_shed, cx + half - 2.2, by - 1.7, 180, m=r.choice(("side_char", "timber_black", "side_green")))
            if pick in (0, 2):
                g(P.patio, cx + 1.5, y1 + 2.4)
            g(P.picnic if pick == 1 else P.clothesline, cx - 1.5, by - 2.6, r.uniform(-8, 8))
        g(P.bin_, x1 + .7, y1 - 1.2, 90), g(P.bin_, x1 + .7, y1 - 2.0, 90, m="paint_blue"), g(P.ac_unit, x0 - .4, y1 - 2.2, -90)
        if kind in ("colonial", "ell") and r.random() < .6:
            g(P.hoop, gx + 3.6, y0 - 4.2, -90)
    P.board_fence(c, [(-31, 0), (51.4, 0)], M, 1.83, "fence_dark", seed=300), P.board_fence(c, [(-54, 49), (47.2, 49)], M, 1.83, "fence_dark", seed=301), P.board_fence(c, [(-48.5, -49), (54.2, -49)], M, 1.83, "fence_dark", seed=302)
    for x, y, i, k in ((-33, 6, 2, 1.0), (-32.5, -7, 0, .95), (-51, 8, 1, 1), (-52, -8, 2, .9), (-50.5, 25, 0, 1.0), (-51, -26, 1, 1.05), (52.5, 9, 1, .8), (52.8, -9, 0, .8)):
        s.tree(M, x, y, "oak", i, k)
    put(c, M, P.hydrant, [(28, 30.0, 0), (-10, -30.0, 180)])
    for x in (46, 20, -6, -26):
        add(proto("mast_6.5", D.mast, 6.5), "street_light", c, M @ TR(x, 29.6, 0, 0)), add(proto("mast_6.5", D.mast, 6.5), "street_light", c, M @ TR(x + 5, -29.6, 0, 180))
    add(proto("mast_6.5", D.mast, 6.5), "street_light", c, M @ TR(-44.6, 0, 0, 90))
    P.street_sign(c, M, 50.2, 20.2, 0, "OAK ST", "FIRST AVE"), P.street_sign(c, M, -34.0, 19.2, 40, "FIRST AVE", "OAK ST"), P.stop_sign(c, M, 51.5, -29.6, -90)
    P.line_of_poles(c, [(-36, 1.0), (-8, 1.0), (22, 1.0), (52, 1.0)], M, tx=(1, 3), h=8.5)
    return dict(name="SUBURB", start=(51.2, 34.4, 0))


# ---- lane 5: hotel -----------------------------------------------------------------------
def shrub(c, M, x, y, z=0, i=1, sc=.6, deg=0):
    """One bush placed by hand, for planters."""
    import bpy
    add(bpy.data.meshes[f"bush_{i}"], "planter_bush", c, M @ TR(x, y, z, deg, sc))


def lane05(s, c):
    M, plan = lane_matrix(5), B.hotel()
    s.rect(M, -35.8, -20.8, 35.8, 20.8, "lawn", "keep")
    s.road(M, [(-36, -10.5), (-28, -10.6), (-18, -10.95), (0, -10.95), (18, -10.95), (28, -10.6), (33.0, -6), (34.0, 2), (33.4, 11), (28, 15.4), (16, 15.6), (-10, 15.4), (-24, 13), (-30, 10.8), (-36, 10.5)], 4.6)
    s.rect(M, 20.5, 11.4, 31.5, 14, "gravel"), s.rect(M, -3, -8.6, 16, -6, "conc"), s.rect(M, -18, -8.0, 31, -6, "conc"), s.rect(M, -25.6, -6, -18, 3.6, "conc")
    style = dict(ext=lambda k, g, r: "dvw_stone" if k == 0 else "dvw_panel" if k < 5 else "dvw_clad", trim="dvw_trim", frame="dvw_trim", door="flush", out_door=lambda o, k: "glazed" if o.a == "Lobby" else "steel",
                 roof="dvw_roof", parapet=1.0, coping="dvw_trim", lit=.78, own_light=("Corridor",), floors={"woodfloor": "wood_floor", "gloss": "dvw_gloss"}, **{**HOME, "walls": {"dark": "drywall_dark", "plaster": "drywall"}})
    W = house(s, c, M, plan, style, TR(-18, -6, .15), .15)
    X = [0, 3.0] + [3.0 + 3.9 * i for i in range(1, 12)] + [48.9]
    mb = MB()
    for x in X:                                                          # black fins between the bays
        for y0, y1 in ((-.52, -.15), (17.5, 17.87)):
            mb.box(x - .05, y0, 4.12, x + .05, y1, 17.0, "dvw_trim")
    for z in (4.0, 7.0, 10.0, 13.0):
        for y0, y1 in ((-.24, -.15), (17.5, 17.59)):
            mb.box(-.15, y0, z - .10, 49.05, y1, z + .10, "dvw_trim")
    ring = lambda z, e: [(-e, -e, z), (48.9 + e, -e, z), (48.9 + e, 17.35 + e, z), (-e, 17.35 + e, z), (-e, -e, z)]
    mb.box(-.55, -.55, 17.06, 49.45, .16, 17.22, "dvw_trim"), mb.box(-.55, 17.19, 17.06, 49.45, 17.9, 17.22, "dvw_trim"), mb.box(-.55, .16, 17.06, .16, 17.19, 17.22, "dvw_trim"), mb.box(48.74, .16, 17.06, 49.45, 17.19, 17.22, "dvw_trim")
    D.edge_line(mb, ring(17.04, .5), .05), D.edge_line(mb, [(-.3, -.27, 3.88), (49.2, -.27, 3.88)], .04)
    # entrance canopy over the drive
    mb.box(17.6, -8.6, 4.15, 31.3, -.24, 4.62, "dvw_black"), mb.face([(17.75, -8.45, 4.14), (31.15, -8.45, 4.14), (31.15, -.3, 4.14), (17.75, -.3, 4.14)], "cedar_dark", (0, 0, -1))
    for x in (18.3, 30.6):
        for y in (-8.2, -1.9):
            mb.box(x - .16, y - .30, -.2, x + .16, y + .30, 4.15, "dvw_black")
    for i in range(7):
        D.strip(mb, (18.6, -7.9 + i * 1.15, 4.125), (30.3, -7.9 + i * 1.15, 4.125), .03)
    D.edge_line(mb, [(17.58, -8.62, 4.60), (31.32, -8.62, 4.60)], .04)
    for x in (20, 24.45, 28.9):                                          # letters stand on a rail
        mb.box(x - .03, -8.3, 4.62, x + .03, -8.24, 4.95, "dvw_trim")
    mb.box(18.2, -8.3, 4.9, 30.7, -8.24, 4.95, "dvw_trim")
    # roof sign frame
    for i in range(8):
        x = 15.6 + i * 2.53
        mb.box(x - .04, 1.0, 16.2, x + .04, 1.08, 20.2, "dvw_trim"), mb.tube((x, 1.04, 20.1), (x, 3.0, 16.25), .03, "dvw_trim", 6)
    mb.box(15.4, 1.0, 17.6, 33.5, 1.08, 17.7, "dvw_trim"), mb.box(15.4, 1.0, 20.1, 33.5, 1.08, 20.2, "dvw_trim")
    add(mb.mesh("L05_facade"), "L05_facade", c, W)
    letters(c, W, "HOTEL", 3.3, 24.45, .895, 18.9, m="line_light", depth=.10), letters(c, W, "HOTEL", .95, 24.45, -8.32, 5.238), letters(c, W, "05", 3.4, -.20, 3.7, 12.0, -90), letters(c, W, "05", 3.4, 49.10, 3.7, 12.0, 90)
    # lobby
    P.place(P.reception, c, W, 29.4, 7.4, 0, 0, w=5.4)
    lt = MB()
    for x in (19.3, 29.6):
        for y in (2.6, 6.4):
            lt.box(x - .25, y - .25, 0, x + .25, y + .25, 3.66, "dvw_stone")
    lt.box(16.6, .7, 3.66, 32.3, 8.9, 3.70, "cedar"), lt.box(16.5, .6, 3.70, 32.4, 9.0, 3.735, "dvw_trim")       # hung wood ceiling with four thin lines
    for y in (1.6, 3.5, 5.4, 7.3):
        D.strip(lt, (17.2, y, 3.655), (31.7, y, 3.655), .03)
    for x0, x1, z0 in ((26.5, 27.72, 0), (28.88, 31.62, 0), (27.72, 28.88, 2.44)):                               # stone behind the desk, open at the office door
        lt.box(x0, 9.70, z0, x1, 9.775, 3.6, "dvw_stone")
    add(lt.mesh("L05_lobby"), "L05_lobby", c, W)
    for x, y, d in ((17.1, 6.5, 0), (17.3, 1.65, 180), (31.8, 1.65, 180)):
        P.place(P.rug, c, W, x, y, 0, 0, w=3.9, d=2.3, m="cloth_dark"), P.place(P.lounge, c, W, x, y, .024, d, m="canvas_tan")
    # guest floors: wood ceiling between two lines of light, thin lines in the carpet, a number and a small light at every room
    co = MB()
    co.box(.15, 7.69, 2.70, 48.75, 9.66, 2.74, "cedar")
    for y in (7.635, 9.715):
        D.strip(co, (.2, y, 2.72), (48.7, y, 2.72), .05)
    for y in (7.86, 9.46):
        co.box(.6, y, 0, 48.3, y + .03, .006, "canvas_tan", skip="z")
    hall = co.mesh("L05_corridor")
    for f in plan.floors[1:]:
        add(hall, "L05_corridor", c, W @ TR(0, 0, f.z))
        rooms = [(d, (d.a if d.b == "Corridor" else d.b).split()[-1]) for d in f.doors if "Corridor" in (d.a, d.b) and "Entry " in d.a + d.b]
        for d, no in rooms:
            n = (0, -1) if d.seg.c > 8.7 else (0, 1)
            near = min((o.at - d.at for o, _ in rooms if o is not d and o.seg.c == d.seg.c), key=abs)
            x = next(q for q in ((d.at - .90, d.at + .90) if near > 0 else (d.at + .90, d.at - .90)) if .4 < q < 48.5)      # away from the next door, except at the ends
            T = W @ face((x, d.seg.c + n[1] * d.seg.t / 2), n, f.z)
            D.plate(c, T @ TR(0, 0, 1.55, 0, .5), 0, 0, 0, 0, no), D.sconce(c, T, 0, 0, 1.92)
    # outside
    put(c, W, P.roof_plant, [(8, 5.4, 0, 16.004), (12.5, 5.4, 0, 16.004), (37, 6.2, 90, 16.004), (41, 12, 0, 16.004), (9, 12.2, 90, 16.004)]), put(c, W, P.dish, [(34.6, 13.5, 20, 16.004)])
    for x in (-15, -9.6, -4.2, 17.6, 23, 28.4):
        P.place(P.planter, c, M, x, -7.1, 0, 0, L=2.6)
        for k in range(3):
            shrub(c, M, x - .8 + .8 * k, -7.1, .42, (1, 3, 1)[k], .55, 40 * k)
    put(c, M, P.patio, [(-22.6, -4.0, 0), (-22.4, -.4, 30), (-22.6, 2.4, 10)]), put(c, M, D.bollard, [(-1.6 + i * 1.9, -8.45, 0) for i in range(9)])
    for i in range(3):
        P.place(P.flagpole, c, M, -14 + i * 2.4, -17.4, 0, 0, h=9, m=("dvw_letter", "canvas_green", "cloth_blue")[i])
    P.board_fence(c, [(19.6, 12.2), (19.6, 14.0)], M, 1.9, "fence_dark"), put(c, M, P.dumpster, [(21.4, 12.6, 0)]), put(c, M, P.bin_, [(23.2, 12.2, 0), (23.9, 12.2, 0)]), put(c, M, P.propane, [(29.6, 13.0, 0)])
    for x, y, i, k in ((-33, -3, 0, .8), (-31, 4, 1, .8), (-26.5, -17.2, 2, .75), (-20, -18, 0, .8), (-7, -17.4, 1, .85), (3, -18, 0, .8), (14, -17.6, 2, .7), (24, -18, 1, .85), (32, -17, 0, .8), (-33, 17.6, 2, .75), (-18, 18.6, 1, .8), (4, 18.8, 0, .7), (31, 18.6, 1, .7)):
        s.tree(M, x, y, "oak", i, k)
    for i in range(26):
        s.bush(M, -11 + i * 1.7, -14.6, 3, 1.0)
    masts(c, M, [(-27, -7.6, 0), (-26, 8.4, 0), (10, 18.2, 0)])
    return dict(name="HOTEL", start=(-30.4, -17.6, 180))


# ---- lane 6: night club ------------------------------------------------------------------
def lane06(s, c):
    M, plan = lane_matrix(6), B.club()
    s.rect(M, -30.8, -22.8, 30.8, 22.8, "gravel", "keep"), s.rect(M, -19.4, -11.4, -13, 11.4, "conc")
    s.road(M, [(-31, -11.5), (-26, -11), (-22.6, -5), (-22.6, 5), (-26, 11), (-31, 11.5)], 4.8), s.road(M, [(-23, -9.5), (-17, -15.6), (-6, -17.2), (16, -17.2), (25, -15.5), (27.4, -8), (27.4, 9), (24, 16), (12, 17.6), (-8, 17.6), (-18, 15.6), (-23, 9.5)], 4.4)
    front = lambda g: g.axis == "y" and abs(g.c) < 1e-6
    style = dict(ext=lambda k, g, r: "brick_black" if front(g) else "render_black", trim="dvw_trim", frame="dvw_trim", door="flush", out_door=lambda o, k: "glazed" if o.a == "Foyer" else "steel", roof="dvw_roof", parapet=1.1, coping="dvw_trim", lit=.6, curtains=False,
                 walls={"dark": "plaster_dark"}, floors={"woodfloor": "dvw_gloss"}, roller="dvw_trim", ceiling="dvw_ceil")
    W = house(s, c, M, plan, style, TR(-13, -11, .12), .12)
    mb, H = MB(), 6.4
    RF.flat(mb, 9.153, -.15, 27.15, 22.15, H, 1.1, "NSE", "dvw_roof", "render_black", coping="dvw_trim", ceiling="dvw_ceil", thick=.02), RF.flat(mb, 27.15, 6.25, 31.75, 15.75, H, 1.1, "NSE", "dvw_roof", "render_black", coping="dvw_trim", ceiling="dvw_ceil", thick=.02)
    D.edge_line(mb, [(-.20, -.2, 7.46), (-.20, 22.2, 7.46)], .05), D.edge_line(mb, [(-.18, .2, 3.18), (-.18, 21.8, 3.18)], .03)
    # entrance: deep black frame with light, and a blade sign
    for y0, y1 in ((8.55, 8.85), (13.15, 13.45)):
        mb.box(-2.7, y0, -.2, -.15, y1, 3.1, "dvw_black")
    mb.box(-2.7, 8.55, 3.1, -.15, 13.45, 3.45, "dvw_black"), mb.face([(-2.6, 8.86, 3.095), (-.2, 8.86, 3.095), (-.2, 13.14, 3.095), (-2.6, 13.14, 3.095)], "cedar_dark", (0, 0, -1))
    D.edge_line(mb, [(-2.72, 8.70, .1), (-2.72, 8.70, 3.28), (-2.72, 13.30, 3.28), (-2.72, 13.30, .1)], .045)
    for i in range(4):
        D.strip(mb, (-2.3 + i * .62, 9.1, 3.08), (-2.3 + i * .62, 12.9, 3.08), .025)
    mb.box(-1.75, 14.95, 2.9, -.15, 15.2, 9.4, "dvw_black"), D.edge_line(mb, [(-1.77, 15.07, 2.9), (-1.77, 15.07, 9.42), (-.15, 15.07, 9.42)], .04)
    for i in range(3):                                                   # main room ceiling grid
        mb.box(9.4, 5.6 + i * 5.4, 5.9, 26.8, 5.75 + i * 5.4, 6.2, "dvw_trim")
    add(mb.mesh("L06_front_and_roof"), "L06_front_and_roof", c, W)
    for i, t in enumerate("CLUB"):
        letters(c, W, t, 1.15, -.95, 14.94, 8.5 - i * 1.45, 0, "line_light", .03), letters(c, W, t, 1.15, -.95, 15.21, 8.5 - i * 1.45, 180, "line_light", .03)
    letters(c, W, "06", 3.0, 16.5, -.2, 3.6), letters(c, W, "06", 3.0, 17.6, 22.2, 3.6, 180)
    # inside
    P.place(P.bar, c, W, 17.0, 2.2, 0, 180, L=10), put(c, W, P.stool, [(12.8 + .85 * i, 3.0, 0) for i in range(11)])
    put(c, W, P.booth, [(16.4, 20.7, 0), (18.9, 20.7, 0), (10.35, 15.7, 90)]), put(c, W, P.round_table, [(11.2, 7.0, 15), (25.0, 17.8, 80), (24.6, 5.6, 200)])
    lt = MB()
    lt.box(26.2, 7.6, 0, 27.1, 14.4, .55, "dvw_black"), lt.box(27.1, 7.0, 0, 30.2, 15.0, .55, "wood_floor"), D.strip(lt, (26.18, 7.7, .50), (26.18, 14.3, .50), .035)
    lt.box(28.6, 9.4, .55, 29.5, 12.6, 1.6, "dvw_black"), D.strip(lt, (28.58, 9.5, 1.55), (28.58, 12.5, 1.55), .03)
    for i in range(3):
        lt.box(26.2, 14.4 + i * .3, 0, 26.86, 14.7 + i * .3, .55 - (i + 1) * .1375, "dvw_black"), lt.box(30.2 + i * .3, 11.6, 0, 30.5 + i * .3, 13.0, .55 - (i + 1) * .1375, "dvw_black")
    for i in range(9):                                                   # light lines over the floor, running to the stage
        D.strip(lt, (12.4, 7.2 + i * 1.0, 5.55 + .22 * math.sin(i * .8)), (25.4, 7.2 + i * 1.0, 5.55 + .22 * math.sin(i * .8)), .045)
    for i in range(5):
        D.strip(lt, (31.50, 8.0 + i * 1.5 + (.9 if i == 0 else 0), .7), (31.50, 8.0 + i * 1.5 + (.9 if i == 0 else 0), 5.2), .05)
    lt.box(12.6, .22, 2.5, 21.4, .28, 2.56, "line_light")
    add(lt.mesh("L06_stage_and_lights"), "L06_stage_and_lights", c, W)
    put(c, W, P.speaker, [(27.7, 7.6, -90, .55), (27.7, 14.4, -90, .55), (26.3, 16.0, -60), (26.3, 5.0, -120)]), put(c, W, P.truss, [(21.5, 7.4, 90, 5.75), (15.5, 11.5, 90, 5.75)])
    # outside
    P.place(P.stanchion, c, W, -1.3, 14.9, -.10, 90, n=5), put(c, M, D.bollard, [(-19.2, -9 + 2.0 * i, 0) for i in range(10)]), put(c, M, P.bin_, [(5 + .8 * i, 12.0, 0) for i in range(4)]), put(c, M, P.dumpster, [(13.5, 12.6, 0)])
    put(c, M, P.keg, [(24.2 + .45 * (i % 3), 11.4 + .45 * (i // 3 % 2), 0, .54 * (i // 6)) for i in range(9)]), put(c, W, P.roof_plant, [(13, 6, 0, 6.45), (20, 16, 90, 6.45), (4, 4, 0, 6.42), (4, 18, 90, 6.42)]), put(c, M, P.pallet, [(20.5, -12.6, 0), (22.0, -12.6, 0)], load=2), put(c, M, P.bench, [(-15.4, -6.9, 0), (-15.4, -4.4, 180)])
    for y in (-9.6, 8.6):
        P.place(P.planter, c, M, -14.6, y, 0, 90, L=2.4)
        for k in range(3):
            shrub(c, M, -14.6, y - .7 + .7 * k, .42, (3, 1, 3)[k], .5)
    for x, y, i in ((-29, 1, 0), (-28.6, 6.4, 1), (-12, -21.4, 2), (2, -21.6, 0), (16, -21.4, 1), (-16, 20.8, 1), (0, 21.2, 0), (18, 21, 2)):
        s.tree(M, x, y, "oak", i, .75)
    masts(c, M, [(-24.6, -13.8, 180), (-24.6, 13.8, 0), (29.8, -14, 90)])
    return dict(name="NIGHT CLUB", start=(-26.2, -19.6, 180))


# ---- lane 7: flats -----------------------------------------------------------------------
def balconies(plan, c, T, ext="dvw_clad", seed=0):
    mb, r = MB(), rng("balc", plan.name, seed)
    for k, f in enumerate(plan.floors):
        for o in f.objects:
            if o["type"] != "balcony":
                continue
            x, z = o["at"][0], f.z
            y0, y1 = -1.45, -.15
            mb.box(x - 1.95, y0, z - .18, x + 1.95, y1, z - .015, "dvw_conc", skip="Y")
            for u in (x - 1.95, x + 1.87):
                mb.box(u, y0, z - .015, u + .08, y1, z + 2.62 if r.random() < .5 else z + 1.05, "dvw_trim")
            m = ext if (k + int(x)) % 3 else "timber_black"
            mb.box(x - 1.87, y0, z + .02, x + 1.87, y0 + .05, z + 1.02, m), mb.box(x - 1.95, y0 - .02, z + 1.02, x + 1.95, y0 + .07, z + 1.08, "dvw_trim")
            q = r.random()
            if q < .25:
                for i in range(4):
                    a = x - 1.4 + i * .7
                    mb.face([(a, y0 + .3, z + 1.0), (a + .55, y0 + .3, z + 1.0), (a + .55, y0 + .3, z + 1.75), (a, y0 + .3, z + 1.75)], r.choice(("cloth_white", "cloth_blue", "canvas_tan")), (0, -1, 0)), mb.face([(a, y0 + .3, z + 1.0), (a + .55, y0 + .3, z + 1.0), (a + .55, y0 + .3, z + 1.75), (a, y0 + .3, z + 1.75)], r.choice(("cloth_white", "canvas_tan")), (0, 1, 0))
                mb.tube((x - 1.87, y0 + .3, z + 1.76), (x + 1.87, y0 + .3, z + 1.76), .006, "galv", 4)
            elif q < .5:
                mb.cbox(x + 1.2, y0 + .55, z - .015, .8, .4, .55, "planks_grey")
            if r.random() < .4:
                D.strip(mb, (x - .8, y1 - .05, z + 2.55), (x + .8, y1 - .05, z + 2.55), .025)
    add(mb.mesh(plan.name + "_balconies"), plan.name + "_balconies", c, T)


def lane07(s, c):
    M = lane_matrix(7)
    A, B2, C3 = B.apartments("L07_block_a", "Lane 7 - Flats, block A", 2, 4), B.apartments("L07_block_b", "Lane 7 - Flats, block B", 2, 3, 1), B.apartments("L07_block_c", "Lane 7 - Flats, block C", 1, 5)
    s.rect(M, -46.8, -33.8, 46.8, 33.8, "lawn", "keep")
    s.road(M, [(47, 17), (40, 15.4), (30, 15), (-20, 15)] + arc(-20, 8, 7, 90, 180)[1:] + arc(-20, -8, 7, 180, 270) + [(30, -15), (40, -15.4), (47, -17)], 5, curve=False)
    s.rect(M, -41, 17.5, -3, 19, "conc"), s.rect(M, -41, -19, -3, -17.5, "conc"), s.rect(M, -32, -10, -29.5, 10, "conc"), s.rect(M, 6, 17.4, 33, 24, "gravel")
    s.line(M, [(-18, 0), (38, 0)], 2.0, "conc"), s.line(M, [(8, 12.6), (8, -12.6)], 2.0, "conc"), s.poly(M, [(p[0] * 7 + 23, p[1] * 4.8 + 7.2) for p in [(math.cos(i * .524), math.sin(i * .524)) for i in range(12)]], "dirt")
    base = dict(trim="dvw_trim", frame="dvw_trim", door="flush", out_door="steel", roof="dvw_roof", parapet=.85, coping="dvw_trim", lit=.7, **HOME)
    for plan, T, mats, tag, seed in ((A, TR(-40, 19, .15), ("cpanel_dark", "cpanel"), "A", 1), (B2, TR(-4, -19, .15, 180), ("dvw_stone", "cpanel_dark"), "B", 2), (C3, spot(C3, -38, 0, .15, 90), ("cpanel_dark", "cpanel_light"), "C", 3)):
        W = house(s, c, M, plan, {**base, "ext": lambda k, g, r, m=mats: "dvw_clad" if r and r.name.startswith("Stair") and g.axis == "x" else m[0] if k == 0 else m[1]}, T, .15, seed)
        balconies(plan, c, W, seed=seed), hang_ac(plan, c, W, .22, seed, floors=range(1, 6))
        mb = MB()
        x1, y1, top = plan.box[2], plan.box[3], plan.floors[-1].z
        for i in range(round(x1 / 18)):
            a, b = 18 * i + 7.5, 18 * i + 10.5
            mb.box(a - .1, -1.7, 2.72, b + .1, -.15, 2.92, "dvw_black"), D.strip(mb, (a + .4, -.9, 2.70), (b - .4, -.9, 2.70), .035)
            for x in (a - .02, b + .02):
                mb.box(x - .07, -.30, 2.92, x + .07, -.15, top + .9, "dvw_trim"), D.strip(mb, (x, -.32, 3.0), (x, -.32, top + .85), .035)
        for z in [3.0 * q for q in range(1, len(plan.floors))]:
            for a in ((-.171, -.171, x1 + .171, -.15), (-.171, y1 + .15, x1 + .171, y1 + .171), (-.171, -.15, -.15, y1 + .15), (x1 + .15, -.15, x1 + .171, y1 + .15)):
                mb.box(a[0], a[1], z - .06, a[2], a[3], z + .06, "dvw_trim")
        add(mb.mesh(plan.name + "_trim"), plan.name + "_trim", c, W)
        z = 3 * (len(plan.floors) - 2) + 1.53
        letters(c, W, f"07 {tag}", 2.1, -.21, y1 / 2 - (1.6 if tag == "C" else 2.4), z, -90), letters(c, W, f"07 {tag}", 2.1, x1 + .21, y1 / 2 - 2.4, z, 90)
        for i in range(round(x1 / 18) * 2):
            P.place(P.dish, c, W, 4 + 9 * i, 9.2, top + .02, 20 * i), add(proto("vent", lambda mb: (mb.cbox(0, 0, 0, .7, .7, 1.0, "dvw_conc"), mb.cbox(0, 0, 1.0, .85, .85, .1, "dvw_trim"))), "roof_vent", c, W @ TR(6.2 + 9 * i, 8.0, top))
    put(c, M, P.lockups, [(19, 24.4, 0)], n=7), put(c, M, P.kiosk, [(38, 27.5, 0)])
    # yard between the blocks
    put(c, M, P.climber, [(20.4, 7.8, 20)]), put(c, M, P.swing_set, [(26.2, 6.8, 84)]), put(c, M, P.bench, [(14.6, 6.6, 90), (31.4, 6.4, -90), (12, -4.4, 120), (-12, 1.9, 0), (-2, 1.9, 0), (31, 1.9, 0), (-36.6, 17.9, 0), (-18.6, 17.9, 0), (-8, -17.9, 180), (-26, -17.9, 180)])
    put(c, M, P.clothesline, [(33, -5.4, -4), (33, -8.4, -4)]), [put(c, M, P.garden_bed, [(15.4 + 4.9 * i, -6.6 - 2.6 * j, 0)], seed=i + 3 * j) for i in range(3) for j in range(2)], put(c, M, P.dumpster, [(36, 20.2, 0), (38.6, 20.2, 0), (2.4, -21.4, 180)], m="dvw_trim"), put(c, M, P.bin_, [(-29.0, 11.0, 0), (-29.0, -11.0, 0)])
    # ball court
    s.rect(M, 12, -32, 28, -19.6, "conc"), D.fence(c, [(12, -32), (28, -32), (28, -19.6), (12, -19.6), (12, -32)], M, 3.6, gaps=[(2, 6, 8.2)], name="L07_court"), put(c, M, P.hoop, [(13.2, -25.8, 90), (26.8, -25.8, -90)])
    for x, y, i, k in ((-14, 6, 0, .9), (-4, -6, 1, 1), (2, 6.5, 2, .85), (12.6, 9.6, 1, .8), (36, 3.4, 0, .9), (27.6, -3.2, 2, .7), (-22, 25, 1, .8), (2, 26, 0, 1), (4, 31, 2, .8), (-44, 22, 1, .8), (-44.5, -24, 0, .8), (6, -27, 1, .95), (33, -24, 2, .9), (40, -29, 0, 1), (42.5, 8, 1, .8), (42, -7, 2, .7), (-45.4, 5, 0, .6)):
        s.tree(M, x, y, "oak", i, k)
    for i in range(14):
        s.bush(M, -39 + i * 2.7, 18.6, (3, 1, 3)[i % 3], .8), s.bush(M, -39 + i * 2.7, -18.6, (3, 1, 3)[i % 3], .8)
    masts(c, M, [(0, 12, 180), (30, 12, 180), (-15, -12, 0), (22, -12, 0), (-29, 0, -90)], 7.5)
    return dict(name="APARTMENTS", start=(41.6, 24.4, 0))


# ---- lane 8: mud-wall village ------------------------------------------------------------
def beams(plan, c, T, seed=0):
    """Round roof beams showing through the yard walls."""
    mb, r = MB(), rng("beam", plan.name, seed)
    for f in plan.floors:
        for g in f.segs:
            R_ = [f.rooms.get(n) if n else None for n in (g.lo, g.hi)]
            out = [q is None or q.kind == "open" for q in R_]
            if out[0] == out[1]:
                continue
            room = R_[1] if out[0] else R_[0]
            w, d = room.x1 - room.x0, room.y1 - room.y0
            if (g.axis == "x") != (d <= w):
                continue
            s_ = -1 if out[0] else 1
            n = int((g.u1 - g.u0 - .6) / .62)
            for i in range(n + 1):
                u = g.u0 + .3 + (g.u1 - g.u0 - .6) * i / max(1, n)
                L, z = r.uniform(.18, .42), f.z + f.h - .16 + r.uniform(-.02, .02)
                p, q = ((u, g.c + s_ * g.t * .4), (u, g.c + s_ * (g.t / 2 + L))) if g.axis == "x" else ((g.c + s_ * g.t * .4, u), (g.c + s_ * (g.t / 2 + L), u))
                mb.tube((*p, z), (*q, z), r.uniform(.045, .065), "planks_grey", 7)
    add(mb.mesh(plan.name + "_beams"), plan.name + "_beams", c, T)


def gate_lanterns(plan, c, W, off=.45, h=2.25):
    """A lantern beside every way in from the street."""
    for d, p, n in outside(plan):
        q = d.w / 2 + off
        x, y = (p[0] + q, p[1]) if n[1] else (p[0], p[1] + q)
        add(proto("lantern", P.lantern), "wall_light", c, W @ face((x, y), n, h))


def lane08(s, c):
    """Walled village: one lane between mud compounds, a small square with four shops, a back lane out."""
    M = lane_matrix(8)
    v = {p.name[4:]: p for p in B.village()}
    alley = [(-48, -15), (-43, -14.2), (-37.5, -11.6), (-32.5, -6.2), (-25, -3.2), (-12, -1.2), (4, -.5), (18, .5), (31, 1.8), (41, 3.8), (45.4, 8.6), (45.9, 15), (45.3, 21.6), (42.2, 25.8), (36, 27.3), (10, 27.4), (-20, 27.2), (-32.6, 23.8), (-39.6, 17.4), (-43, 15.4), (-48, 15)]
    s.poly(M, [(-47, -20), (-40, -28.5), (-20, -29.6), (2, -28), (8, -29.6), (42, -29.4), (47, -20), (47.6, 6), (47, 22), (40, 29.6), (20, 29.8), (-4, 29.4), (-26, 29.6), (-45, 28.6), (-47.4, 10)], "dirt", "keep")
    s.road(M, alley, 4.0, kind="dirt"), s.road(M, [(-48, -15), (-43, -14.2), (-38, -11.8)], 5), s.road(M, [(-48, 15), (-43, 15.4), (-38, 18.6)], 5)
    s.road(M, [(-8.4, -1), (-8.75, 12), (-8.8, 27)], 1.8, kind="dirt", tracks=False), s.road(M, [(9.3, 0), (9.0, 12), (8.6, 27)], 2.4, kind="dirt", tracks=False), s.road(M, [(17.4, 0), (17.3, -12), (17.4, -26)], 1.8, kind="dirt", tracks=False)
    base = dict(trim="planks_grey", frame="planks_grey", door="plank", out_door="plank", roof="mud_roof", parapet=.32, coping=None, rough=True, curtains=False, lit=.62, walls={"plaster": "mud_light"}, floors={"concrete": "mud_roof"}, ceiling="planks_dark", gate=lambda o, k: "paint_green")
    looks = {"compound_1": ("mud_wall", "paint_blue", (2.2, -16.4, 183)), "compound_2": ("mud_light", "rusty", (20.6, 14.5, 91)), "compound_3": ("mud_dark", "paint_green", (-20.2, 11.4, 3)), "compound_4": ("mud_wall", "rusty", (-20.6, -14.8, -5)),
             "compound_5": ("mud_light", "paint_blue", (36.6, 14.2, -1)), "compound_6": ("mud_wall", "paint_green", (-.7, 16.4, 1)), "compound_7": ("mud_dark", "paint_green", (26.0, -10.6, 3)), "bazaar": ("mud_light", "planks_dark", (.9, 6.9, 1)), "grape_house": ("mud_light", "rusty", (26.4, -23.6, 2))}
    W = {}
    for i, (n, (m, gate, at)) in enumerate(looks.items()):
        shop = n == "bazaar"
        W[n] = house(s, c, M, v[n], {**base, "ext": m, "gate": gate, "gate_ang": 88 if shop else 58 + 7 * i, "lit": 0 if n == "grape_house" else 1 if shop else .62}, spot(v[n], at[0], at[1], .05, at[2]), .05, i, stoop=False, lights=False)
        beams(v[n], c, W[n])
        if n != "grape_house":
            gate_lanterns(v[n], c, W[n]) if not shop else [add(proto("lantern", P.lantern), "wall_light", c, W[n] @ TR(x, -.25, 2.5)) for x in (3.5, 10.4)]
    mb = MB()
    gx = v["grape_house"].box                                            # roof of the drying house
    RF.flat(mb, gx[0] - .3, gx[1] - .3, gx[2] + .3, gx[3] + .3, 4.4, .3, "NSEW", "mud_roof", "mud_light", .5, None, "planks_dark", .2)
    add(mb.mesh("L08_grape_roof"), "L08_grape_roof", c, W["grape_house"])
    # shaded walk in front of the shops
    mb, (x0, _, x1, _) = MB(), v["bazaar"].box
    for i in range(5):
        x = x0 + .2 + (x1 - x0 - .4) * i / 4
        mb.tube((x, -2.5, -.2), (x, -2.5, 2.5), .075, "planks_dark", 7), mb.box(x - .22, -2.6, 2.42, x + .22, -2.4, 2.52, "planks_dark")
    mb.tube((x0 - .1, -2.5, 2.58), (x1 + .1, -2.5, 2.58), .08, "planks_dark", 7)
    for i in range(20):
        x = x0 + (x1 - x0) * i / 19
        mb.tube((x, -2.95, 2.68), (x, .1, 2.92), .045, "planks_grey", 6)
    mb.face([(x0 - .2, -2.9, 2.735), (x1 + .2, -2.9, 2.735), (x1 + .2, -.2, 2.95), (x0 - .2, -.2, 2.95)], "planks_dark", (0, 0, -1)), mb.face([(x0 - .27, -3.0, 2.87), (x1 + .27, -3.0, 2.87), (x1 + .27, -.2, 3.10), (x0 - .27, -.2, 3.10)], "mud_roof", (0, 0, 1))
    mb.face([(x0 - .27, -3.0, 2.72), (x1 + .27, -3.0, 2.72), (x1 + .27, -3.0, 2.87), (x0 - .27, -3.0, 2.87)], "mud_dark", (0, -1, 0))
    for x, d in ((x0 - .27, -1), (x1 + .27, 1)):
        mb.face([(x, -3.0, 2.72), (x, -.2, 2.94), (x, -.2, 3.10), (x, -3.0, 2.87)], "mud_dark", (d, 0, 0))
    mb.box(x0 - .21, -2.9, -.3, x1 + .21, -.26, .04, "mud_dark", skip="z")
    add(mb.mesh("L08_shop_walk"), "L08_shop_walk", c, W["bazaar"])
    # ruined compound, field walls, garden walls
    mb = MB()
    for a, b, h, w in (((-45.6, 21.6), (-39.4, 21.8), 2.1, .5), ((-45.6, 21.6), (-45.0, 28.4), 1.3, .45), ((-42.4, 21.7), (-42.0, 27.6), 1.0, .3), ((-45.0, 28.4), (-38.6, 28.6), .8, .3), ((-39.4, 21.8), (-38.6, 24.2), 1.4, .5)):
        P.wall_run(mb, [a, b], h, .45, "mud_dark", wob=w, seed=hash(a) % 97)
    for pts, h in (([(-29.8, 3.6), (-35.6, 5.0), (-36.6, 11.6), (-31.4, 18.4)], 1.9), ([(-28.2, -7.6), (-33.4, -11.4), (-34.6, -27.2), (-12.6, -28.2), (-11.6, -25.4)], 1.8), ([(15.6, -26.6), (15.4, -28.6), (33.6, -28.8), (33.4, -20.4)], 1.7), ([(33.4, -17.6), (33.2, -3.4), (41.0, -1.6), (46.6, 1.8), (47.0, -20), (41.0, -28.6), (36.6, -28.8)], 1.2),
                  ([(-12.6, -9.2), (-11.3, -9.2)], 2.3), ([(29.9, 6.4), (30.4, 6.6)], 2.3), ([(29.8, 23.4), (31.2, 21.6)], 2.0), ([(-46.6, -8.4), (-40.4, -6.8), (-37.6, 2.4), (-39.0, 9.6), (-46.4, 10.6)], 1.0)):
        P.wall_run(mb, pts, h, .42, "mud_wall", wob=.10, seed=len(pts) * 7 + int(h * 10))
    add(mb.mesh("L08_field_walls"), "L08_field_walls", c, M)
    put(c, M, P.rubble, [(-41.0, 23.2, 0), (-43.4, 26.0, 60), (-38.6, 26.4, 20)], m="mud_dark")
    # the square
    put(c, M, P.well, [(-2.6, -4.3, 0)]), put(c, M, P.stall, [(10.6, 3.6, 188)], m="canvas_tan"), put(c, M, P.stall, [(-13.4, 1.6, 184)], m="canvas_green"), put(c, M, P.bench, [(2.6, -4.6, 182), (13.6, -3.4, 184)]), put(c, M, P.handcart, [(-12.6, -3.6, 172), (22.4, 3.5, 12)])
    put(c, W["bazaar"], P.sacks, [(5.05, -1.0, 0, .04), (12.9, -1.4, 80, .04)]), put(c, W["bazaar"], P.crate, [(.5, -.9, 8), (.6, -.95, -10, .562), (8.6, -1.1, 4)], s=.62)
    a, b = W["compound_3"] @ Vector((18.6, .2, 3.6)), W["compound_1"] @ Vector((25.8, 21.8, 3.5))
    inv = M.inverted()
    P.string_lights(c, M, [(tuple(inv @ a), tuple(inv @ b)), (tuple(inv @ b), tuple(inv @ (W["bazaar"] @ Vector((3.4, -2.5, 3.0))))), (tuple(inv @ (W["compound_1"] @ Vector((13, 21.8, 3.5)))), tuple(inv @ (W["bazaar"] @ Vector((6.8, -2.5, 3.0))))), (tuple(inv @ (W["compound_1"] @ Vector((1.0, 21.8, 3.5)))), tuple(inv @ (W["bazaar"] @ Vector((13.4, -2.5, 3.0)))))], "L08_string_lights", .35)
    # yard life; the yards lie on the ground, 5 cm below the house floors
    yard = lambda w, f, spots, **k: put(c, w, f, [q if len(q) > 3 else (*q, -.05) for q in spots], **k)
    W1, W2, W3, W4, W5, W6, W7 = (W[f"compound_{i}"] for i in range(1, 8))
    yard(W1, P.oven, [(17.6, 14.8, 0)]), yard(W1, P.haystack, [(17.8, 1.7, 0)], s=.62), yard(W1, P.trellis, [(9.4, 13.4, 0)]), yard(W1, P.tank, [(24.4, 14.6, 0)], stand=1.6), yard(W1, P.clothesline, [(11.0, 9.2, 86)]), yard(W1, P.firewood, [(23.6, 6.4, 0), (21.6, 6.4, 0)]), yard(W1, P.solar, [(3, 18.6, 0, 3.12), (4.1, 18.6, 0, 3.12)]), yard(W1, P.dish, [(13, 20, 0, 3.12)])
    yard(W2, P.oven, [(11, 6.8, 0)]), yard(W2, P.firewood, [(1.6, 6.2, 0)]), yard(W2, P.trellis, [(5, 14.6, 90)]), yard(W2, P.solar, [(18, 14, 0, 3.12)]), yard(W2, P.tank, [(13.6, 16.2, 0)], stand=1.2)
    yard(W3, P.haystack, [(2.2, 9.2, 0)], s=.55), yard(W3, P.well, [(9.4, 4.4, 0)]), yard(W3, P.oven, [(11.8, 11.4, 0)]), yard(W3, P.solar, [(2.4, 16, 0, 3.12), (3.5, 16, 0, 3.12)]), yard(W3, P.clothesline, [(4.6, 6.8, 0)])
    yard(W4, P.firewood, [(7.9, 1.2, 90)]), yard(W4, P.trellis, [(4, 6.4, 90)]), yard(W4, P.drum, [(1.0, 13.8, 0), (1.7, 14.2, 0)], m="rusty"), yard(W4, P.dish, [(12, 13, 30, 3.12)])
    yard(W5, P.trellis, [(2.0, 4.8, 90)], L=4), yard(W5, P.oven, [(6.9, 8.0, 0)]), yard(W5, P.sacks, [(7.2, 5.0, 90)]), yard(W5, P.solar, [(11, 13.6, 0, 6.02), (12.1, 13.6, 0, 6.02)]), yard(W5, P.dish, [(9.4, 14, -20, 6.02)]), yard(W5, P.clothesline, [(2.4, 12.8, 0, 3.12)], L=3.6)
    yard(W6, P.oven, [(6.6, 6.2, 0)]), yard(W6, P.firewood, [(3.2, .75, 0)]), yard(W6, P.tank, [(11.6, 9.6, 0, 3.12)]), yard(W6, P.bench, [(.75, 5.0, 270)]), yard(W7, P.haystack, [(12.4, 6.4, 0)], s=.5), yard(W7, P.oven, [(6.0, 8.6, 0)]), yard(W7, P.solar, [(1.6, 6, 0, 3.12), (2.7, 6, 0, 3.12)]), yard(W7, P.clothesline, [(9.2, 9.4, 90)], L=5)
    for w, x, y, i, k in ((W1, 20.6, 12.0, 1, .62), (W1, 7.6, 7.4, 2, .6), (W2, 8, 10.6, 0, .62), (W3, 10, 9.0, 1, .66), (W4, 5.4, 11.0, 2, .6), (W5, 3.6, 7.2, 0, .55), (W6, 4.2, 3.6, 2, .5), (W7, 7.2, 11.4, 1, .58)):
        s.tree(w, x, y, "oak", i, k)
    for i, (x, y) in enumerate((x, y) for x in (36.4, 40.6, 44.6) for y in (-25.0, -20.4, -15.8, -11.2, -6.6) if not (x > 44 and y < -22)):
        s.tree(M, x + (i % 3 - 1) * .5, y + (i * 7 % 5 - 2) * .3, "oak", i % 3, .52 + .06 * (i % 4))
    for x, y, i, k in ((-9.4, 23.5, 0, .75), (-43, 3, 2, .7), (-37.4, -18.6, 1, .8), (-33.0, 27.6, 0, .75), (-7.4, -4.7, 2, .72), (15.0, -28.2, 1, .8), (-24, -26.0, 0, .62), (-17, -25.8, 2, .58), (44.8, 26.4, 1, .75)):
        s.tree(M, x, y, "oak", i, k)
    put(c, M, P.haystack, [(-43.8, -3.0, 0), (-41.6, 6.6, 30), (31.6, -26.6, 0)], s=.6), put(c, M, P.firewood, [(-30.6, 8.0, 100), (-9.9, 9.4, 88), (14.4, -4.0, 184)]), put(c, M, P.drum, [(29.8, 3.6, 0), (30.2, 4.2, 0)], m="rusty"), put(c, M, P.sacks, [(-28.8, -5.6, 30)])
    P.line_of_poles(c, [(-39.4, -7.6), (-29.6, 1.0), (-10.0, 3.2), (15.2, 3.4), (32.2, 4.8), (43.0, 8.0)], M, h=7.2)
    return dict(name="VILLAGE", start=(-43.4, -22.4, 180))


# ---- lane 9: hamlet over the tunnels -----------------------------------------------------
def way_down(mb, x0, xf, x1, ya, yb, zl, curb=1.0, t=.55):
    """Open ramp going down from x1 to x0: floor, side walls with a guard-height curb and light lines."""
    k = -zl / (x1 - xf)
    fl = lambda x: zl if x <= xf else zl + (x - xf) * k
    mb.face([(x0, ya, zl), (xf, ya, zl), (xf, yb, zl), (x0, yb, zl)], "dvw_conc", (0, 0, 1)), mb.face([(xf, ya, zl), (x1, ya, 0), (x1, yb, 0), (xf, yb, zl)], "dvw_conc", (0, 0, 1))
    mb.box(x1, ya - t, -.3, x1 + .9, yb + t, .015, "dvw_conc")
    n = int((x1 - xf) / .42)
    for i in range(1, n):                                                # anti-slip ribs
        x = xf + (x1 - xf) * i / n
        mb.box(x - .02, ya + .55, fl(x) - .02, x + .02, yb - .55, fl(x) + .012, "dvw_trim")
    for y, o in ((ya, -1), (yb, 1)):
        mb.face([(x0, y, zl), (xf, y, zl), (x1, y, 0), (x1, y, curb), (x0, y, curb)], "dvw_stone", (0, -o, 0))
        q = y + o * t
        mb.face([(x0, q, -.4), (x1, q, -.4), (x1, q, curb), (x0, q, curb)], "dvw_stone", (0, o, 0)), mb.face([(x1, y, -.3), (x1, q, -.3), (x1, q, curb), (x1, y, curb)], "dvw_stone", (1, 0, 0))
        mb.box(x0, min(y, q) - .04, curb, x1 + .04, max(y, q) + .04, curb + .07, "dvw_trim")
        for h, w in ((.34, .045), (1.75, .03)):                          # two light lines follow the slope down
            for a, b in ((x0 + .1, xf), (xf, x1 - .1 if h < 1 else x1 - (h - curb + .25) / k)):
                p, r_ = Vector((a, y - o * .03, fl(a) + h)), Vector((b, y - o * .03, fl(b) + h))
                mb.tube(p, r_, w * .62, "line_light", 4)


def lane09(s, c):
    M, Z = lane_matrix(9), .12
    v = {p.name[4:]: p for p in B.hamlet()}
    s.poly(M, [(-46, -29), (-6, -30), (34, -30), (46, -24), (46.5, 12), (37, 31), (-10, 31.5), (-30, 29), (-46, 25)], "dirt", "keep"), s.poly(M, [(8.4, -5.6), (17.6, -5.6), (17.6, 7.6), (8.4, 7.6)], "lawn")
    s.road(M, [(48, 17.5), (42, 16.6), (34, 13.2), (22, 12), (0, 12), (-13, 11.6), (-18, 7), (-18.4, 0), (-17.6, -6.5), (-12, -10), (2, -10.2), (18, -10.4), (33, -11.5), (41, -15.8), (48, -17.5)], 4.8)
    s.road(M, [(30, -25.2), (36, -23.6), (40.5, -20), (44.5, -17)], 4.4), s.road(M, [(-17.8, -8.5), (-26, -12.2), (-36, -12.8), (-43.6, -9.5), (-44, 0), (-43, 8.6), (-36, 11.8), (-26, 11.6), (-17.8, 8.6)], 3.2, kind="dirt")
    s.rect(M, -5, -7.6, 6, 9.4, "conc"), s.rect(M, -6.4, 14.2, 3, 17.4, "conc"), s.rect(M, 18, -8.0, 26.4, -4.8, "conc")
    base = dict(trim="dvw_trim", frame="dvw_trim", door="panel_dark", out_door="panel_dark", roof="mud_roof", parapet=.55, coping="render_band", lit=.6, roller="dvw_trim", eaves="planks_dark")
    looks = {"house_1": dict(ext="render_clay", landing="E"), "house_2": dict(ext="render_bone", landing="W"), "house_3": dict(ext="render_slate", landing="S", cover="zinc"), "house_4": dict(ext="render_ochre"), "house_5": dict(ext="render_stone"),
             "house_6": dict(ext="render_olive"), "house_7": dict(ext="render_bone"), "house_8": dict(ext="render_rust"), "chapel": dict(ext="render_bone", eaves="render_band", lit=1)}
    at = {"house_1": TR(0, 0, Z), "house_2": TR(0, 0, Z), "house_3": TR(0, 0, Z), "house_4": spot(v["house_4"], 18.7, 23.2, Z, 5), "house_5": spot(v["house_5"], -19.8, 23.3, Z, -6), "house_6": spot(v["house_6"], -38, 19.5, Z, 10),
          "house_7": spot(v["house_7"], -34.8, -21.6, Z, 176), "house_8": spot(v["house_8"], -14.2, -21.4, Z, 185), "chapel": spot(v["chapel"], -8.7, 1.7, Z, 0)}
    W = {}
    for i, (n, T) in enumerate(at.items()):
        W[n] = house(s, c, M, v[n], {**base, **looks[n]}, T, Z, i, stoop=False)
        x0, y0, x1, y1 = v[n].box
        mb, e = MB(), .125                                               # painted plinth
        doors = [(d.at, d.w, nn) for d, p, nn in outside(v[n]) if d.leaf != "roller"] + [(d.at, d.w, nn) for d, p, nn in outside(v[n]) if d.leaf == "roller"]
        for a, b, f, nn in ((x0 - e, x1 + e, y0 - e, (0, -1)), (x0 - e, x1 + e, y1 + e, (0, 1)), (y0 - e, y1 + e, x0 - e, (-1, 0)), (y0 - e, y1 + e, x1 + e, (1, 0))):
            cuts = [(a, b)]
            for u, w, m in doors:
                if m == nn:
                    cuts = [q for p0, p1 in cuts for q in ((p0, min(p1, u - w / 2 - .08)), (max(p0, u + w / 2 + .08), p1)) if q[1] - q[0] > .05]
            for p0, p1 in cuts:
                box = (p0, f, -Z - .2, p1, f + nn[1] * .034, .62) if nn[1] else (f, p0, -Z - .2, f + nn[0] * .034, p1, .62)
                mb.box(*box, "render_band", skip="z" + {(0, -1): "Y", (0, 1): "y", (-1, 0): "X", (1, 0): "x"}[nn])
        if n != "house_6" and n != "house_4" and n != "house_8":         # those have open yards or porches on the edge
            add(mb.mesh(f"L09_{n}_plinth"), f"L09_{n}_plinth", c, W[n])
    hang_ac(v["house_2"], c, W["house_2"], .5), hang_ac(v["house_7"], c, W["house_7"], .4, 3), hang_ac(v["house_5"], c, W["house_5"], .4, 4)
    # tunnels
    U = M @ TR(0, 0, Z)
    BP.build(v["tunnels"], dict(ext="tunnel_wall", trim="dvw_trim", frame="dvw_trim", door="steel", out_door="steel", roller="dvw_trim", walls={"plaster": "tunnel_wall"}, floors={"concrete": "dvw_conc"}, lit=1, lamp="work_light", stair_mat="dvw_conc", curtains=False), c, U, 9)
    furnish(v["tunnels"], c, U), s.prints.append((v["tunnels"].name, U.copy(), v["tunnels"]))
    mb, zc = MB(), -3.6 + 2.6 - BP.SLAB                                  # pipes on one side, a cable tray on the other, all along the ceiling
    for a, b, lo, hi, turn, drop in ((-21.35, 23.85, -.85, .85, True, 0), (-29.85, 25.85, .15, 1.85, False, .03), (2.15, 16.85, -21.85, -20.15, True, 0), (-21.85, -1.15, 15.15, 16.85, False, .03)):
        at = (lambda u, w, z: (w, u, zc - z)) if turn else (lambda u, w, z: (u, w, zc - z))
        for w, r_, m in ((hi - .07, .035, "galv"), (hi - .16, .022, "trim_dark")):
            mb.tube(at(a, w, .075), at(b, w, .075), r_, m, 10)
        mb.box(*at(a, lo + .04, .13 + drop), *at(b, lo + .20, .118 + drop), "galv"), mb.box(*at(a, lo + .19, .118 + drop), *at(b, lo + .20, .095 + drop), "galv")
        for k, r_ in enumerate((.012, .009, .014, .010)):
            mb.tube(at(a, lo + .06 + .035 * k, .118 + drop - r_), at(b, lo + .06 + .035 * k, .118 + drop - r_), r_, "rubber", 6)
        n = round((b - a) / 2.4)
        for k in range(n):
            u = a + (b - a) * (k + .5) / n
            mb.box(*at(u - .015, hi - .20, .125), *at(u + .015, hi - .02, .112), "dvw_trim"), mb.box(*at(u - .015, hi - .20, .112), *at(u + .015, hi - .19, 0), "dvw_trim")
            mb.box(*at(u - .015, lo + .20, .13 + drop), *at(u + .015, lo + .21, 0), "dvw_trim")
    add(mb.mesh("L09_tunnel_pipes"), "L09_tunnel_pipes", c, U)
    for r in ((-35.4, -.4, -30.0, 2.4), (26.0, -.4, 31.4, 2.4), (-1.4, 24.0, 1.4, 29.4), (6.3, -27.5, 29.7, -22.9)):
        s.rect(M, *r, "hole", "keep")
    mb = MB()
    for a in ((-36.1, -.95, -35.52, 2.904), (31.52, -.95, 32.1, 2.904), (-1.95, 29.52, 1.95, 30.1)):
        mb.box(a[0], a[1], -.3, a[2], a[3], .05, "dvw_conc")
    way_down(mb, 6.15, 8.6, 30, -27.4, -23.0, -3.48)
    mb.box(5.6, -27.95, -.88, 6.15, -22.45, 1.0, "dvw_stone"), mb.box(5.55, -28.0, 1.0, 6.2, -22.4, 1.07, "dvw_trim")
    D.edge_line(mb, [(6.18, -27.05, -3.4), (6.18, -27.05, -1.12), (6.18, -23.35, -1.12), (6.18, -23.35, -3.4)], .04)
    for x in (6.0, 14.6):                                                # black steel roof over the way down
        for y in (-27.68, -22.72):
            mb.box(x - .14, y - .14, 1.0, x + .14, y + .14, 3.3, "dvw_black")
    mb.box(4.9, -28.5, 3.3, 15.7, -21.9, 3.72, "dvw_black"), mb.face([(5.0, -28.4, 3.295), (15.6, -28.4, 3.295), (15.6, -22.0, 3.295), (5.0, -22.0, 3.295)], "cedar", (0, 0, -1))
    for i in range(5):
        D.strip(mb, (6.6 + 2.0 * i, -27.9, 3.28), (6.6 + 2.0 * i, -22.5, 3.28), .035)
    D.edge_line(mb, [(15.72, -28.5, 3.32), (15.72, -21.9, 3.32)], .045), D.edge_line(mb, [(4.9, -21.88, 3.32), (15.7, -21.88, 3.32)], .03)
    add(mb.mesh("L09_way_down"), "L09_way_down", c, M)
    mb = MB()
    mb.box(15.35, -28.3, 3.72, 15.45, -22.1, 3.80, "dvw_trim")
    add(mb.mesh("L09_sign_rail"), "L09_sign_rail", c, M)
    letters(c, M, "09 TUNNELS", .95, 15.40, -25.2, 4.10, 90), letters(c, M, "TUNNELS", .60, 6.17, -25.2, .12, 90)
    # bell wall on the chapel
    mb, h = MB(), 4.4 + 3.3 * math.tan(math.radians(28))
    for a in ((2.35, 2.75), (3.85, 4.25)):
        mb.box(a[0], -.12, h - .4, a[1], .22, h + 1.5, "render_bone")
    mb.box(2.25, -.16, h + 1.5, 4.35, .26, h + 1.72, "render_band"), mb.tube((3.3, .05, h + 1.05), (3.3, .05, h + .62), .10, "rusty", 12, .22), mb.tube((3.3, .05, h + 1.5), (3.3, .05, h + 1.05), .03, "dvw_trim", 6), mb.tube((3.3, .05, h + 1.72), (3.3, .05, h + 2.4), .03, "dvw_trim", 6), mb.tube((3.08, .05, h + 2.12), (3.52, .05, h + 2.12), .03, "dvw_trim", 6)
    add(mb.mesh("L09_bell"), "L09_bell", c, W["chapel"])
    # walls and yards
    mb = MB()
    P.wall_run(mb, [(8, -6), (18, -6), (18, 8), (8, 8), (8, -6)], 1.0, .4, "dvw_stone", gaps=[(3, 5.6, 7.2), (1, 5.0, 6.6)], wob=.06, seed=3)
    for pts, h, m, g in (([(-25.8, 18.2), (-25.4, 29.8), (-13.6, 30.6), (-13.4, 18.6)], 1.7, "render_stone", []), ([(24.6, 17.6), (26.2, 29.6), (13.0, 30.4)], 1.5, "render_ochre", []), ([(-43.4, 14.6), (-44.6, 25.2), (-33.4, 26.6)], 1.8, "render_olive", []), ([(-41.2, -17.4), (-41.6, -28.2), (-28.4, -28.6), (-28.2, -17.8)], 1.6, "render_bone", []),
                       ([(-21.4, -17.2), (-20.8, -27.8), (-8.0, -28.4), (-7.8, -17.0)], 1.5, "render_rust", []), ([(-24.2, 3.4), (-23.4, 8.0), (-35.8, 8.4)], 1.4, "render_clay", []), ([(33.0, 8.6), (33.4, -7.2), (28.0, -7.0)], 1.5, "render_bone", [(0, 8.4, 11.6)])):
        P.wall_run(mb, pts, h, .24, m, cap="render_band", gaps=g)
    add(mb.mesh("L09_yard_walls"), "L09_yard_walls", c, M)
    # square, shop and yard life
    put(c, M, P.well, [(.6, .6, 0)]), put(c, M, P.bench, [(4.8, 4.4, 90), (4.8, -2.6, 90), (2.0, 8.4, 0)]), put(c, M, P.stall, [(3.6, -5.6, 180), (-.6, -5.8, 176)], m="canvas_tan")
    put(c, M, D.tree_ring, [(-1.6, 5.4, 0)], r=1.5, h=.46)
    for y in (.45, 3.45, 6.95, 10.1):                                    # lanterns along the chapel, bulbs across the square
        add(proto("lantern", P.lantern), "wall_light", c, W["chapel"] @ face((6.75, y), (1, 0), 2.45))
    mb, post, wall = MB(), ((5.5, -6.9), (5.6, 1.0)), (-4.4, -1.0, 2.6)
    for x, y in post:
        mb.tube((x, y, -.3), (x, y, 4.1), .055, "planks_dark", 8)
    add(mb.mesh("L09_light_poles"), "L09_light_poles", c, M)
    P.string_lights(c, M, [((-5.2, wall[0], 3.9), (*post[0], 4.0)), ((*post[0], 4.0), (-5.2, wall[1], 3.9)), ((-5.2, wall[1], 3.9), (*post[1], 4.0)), ((*post[1], 4.0), (-5.2, wall[2], 3.9))], "L09_string_lights", .4)
    P.place(P.awning, c, W["house_2"], 24.2, -4.93, 2.35, 0, w=3.0, d=1.4, m="canvas_green"), D.plate(c, W["house_2"], 21.4, -4.93, 2.75, 0, "SHOP"), D.plate(c, W["house_3"], -3.4, 17.27, 2.86, 0, "GARAGE")
    put(c, M, P.crate, [(27.0, -6.0, 8), (28.2, -5.9, -6), (9.8, 27.6, 12), (11.0, 27.9, -4), (10.3, 27.7, 30, .9), (33, -28.4, 10)]), put(c, M, P.tyres, [(-8.0, 19.0, 0), (-7.9, 20.0, 0), (-8.6, 19.6, 0)]), put(c, M, P.drum, [(7.6, 19.0, 0), (8.2, 19.4, 0), (7.7, 19.8, 0), (-21.6, -2.4, 0)], m="rusty")
    put(c, M, P.firewood, [(-24.6, -5.0, 90), (-24.6, 1.0, 90), (-31.4, 25.6, 0)]), put(c, M, P.oven, [(-28.8, -25.6, 30), (-36, 25.4, 0)]), put(c, M, P.clothesline, [(-19.6, 29.2, 2), (-30.4, 7.4, 0)]), put(c, M, P.trellis, [(-14.0, -27.0, 185)]), put(c, M, P.haystack, [(29.6, 23.4, 0), (31.8, 20.6, 40)], s=.6), put(c, M, P.dumpster, [(36.6, 8.0, 90)])
    put(c, W["house_2"], P.tank, [(29.4, 5.4, 0, 2.904)]), put(c, W["house_1"], P.tank, [(-33.4, 5.0, 0, 2.904)]), put(c, W["house_1"], P.dish, [(-28, -5, 20, 2.904)]), put(c, W["house_2"], P.dish, [(21.4, 5.8, -10, 2.904)]), put(c, W["house_8"], P.dish, [(2, 6.5, 0, 2.904)]), put(c, W["house_1"], P.solar, [(-29.4 + 1.2 * i, 5.0, 0, 2.904) for i in range(3)])
    put(c, M, P.container, [(37.6, -29.4, 2), (37.8, -29.4, 3, 2.6)], m="dvw_clad"), put(c, M, P.jersey, [(32.6, -20.6, 14), (35.8, -28, 8)]), put(c, M, P.pallet, [(31.6, -30.0, 0), (33.1, -30.1, 4)], load=2), put(c, M, D.bollard, [(17.4 + 1.8 * i, -8.3, 0) for i in range(6)])
    put(c, M, P.sandbags, [(-22.6, 14.4, 12), (12.6, -13.4, -4)], L=2.6, rows=6)
    for x, y, i, k in ((10.4, -3.6, 0, .55), (13.0, -3.4, 1, .5), (15.6, -3.8, 2, .55), (10.6, .6, 1, .5), (15.4, .8, 0, .52), (10.2, 5.2, 2, .55), (13.2, 5.6, 0, .5), (15.8, 5.0, 1, .55), (-1.6, 5.4, 0, .85), (-22.6, -14.8, 1, .8), (-41, 13.6, 2, .7), (28, 16.6, 0, .75), (-9.6, 27.0, 1, .7), (39.6, 2.0, 2, .8), (40.4, -7.4, 0, .75), (-45, -24, 1, .85), (-24.4, -23.0, 2, .7), (4, -18.4, 1, .8), (-3, -17.0, 0, .7), (33.6, 28.6, 1, .85)):
        s.tree(M, x, y, "oak", i, k)
    for x, y in ((-23.6, 21), (-15.8, 28.6), (24.4, 21), (-40.4, -20), (-29.6, -26), (-19.6, -25), (12, -13.8), (20, -14.4), (-22, 9.6), (7, 9.8)):
        s.bush(M, x, y, 0, .8)
    P.line_of_poles(c, [(39.6, 11.6), (24.6, 9.2), (6.8, 9.6), (-13.6, 14.8), (-28.6, 14.2)], M, tx=(2,), h=7.8)
    masts(c, M, [(33.4, -20.8, 180), (-15.0, -7.0, 180), (30, 15.6, 0), (-21.0, 13.8, 0)], 7.5)
    return dict(name="TUNNELS", start=(42.5, 25, 0))


# ---- lane 10: old factory ----------------------------------------------------------------
def chimney(mb, h=20.0, r0=1.25, r1=.8):
    n = 12
    f = lambda z: r0 + (r1 - r0) * z / h
    mb.cbox(0, 0, -.3, 3.1, 3.1, 1.5, "brick_ox"), mb.cbox(0, 0, 1.2, 3.25, 3.25, .14, "dvw_conc")
    for i in range(n):
        a, b = 1.34 + (h - 1.34) * i / n, 1.34 + (h - 1.34) * (i + 1) / n
        mb.tube((0, 0, a), (0, 0, b), f(a), "brick_ox", 24, f(b), caps=False)
        if i % 3 == 2:
            mb.tube((0, 0, b - .09), (0, 0, b), f(b) + .03, "dvw_trim", 24)
    mb.tube((0, 0, h), (0, 0, h + .55), r1 + .16, "brick_char", 24, r1 + .16), mb.tube((0, 0, h + .55), (0, 0, h + .56), r1 - .12, "black", 24)
    mb.tube((0, 0, h - .10), (0, 0, h - .04), r1 + .19, "line_light", 24)


def water_tower(mb):
    """Black riveted tank on braced legs."""
    H, w = 9.6, 1.75
    for x in (-w, w):
        for y in (-w, w):
            mb.tube((x * 1.18, y * 1.18, -.2), (x, y, H), .12, "dvw_trim", 8), mb.cbox(x * 1.18, y * 1.18, -.2, .8, .8, .4, "dvw_conc")
    for z0, z1 in ((.4, 3.4), (3.4, 6.5), (6.5, 9.4)):
        k0, k1 = 1.18 - .18 * z0 / H, 1.18 - .18 * z1 / H
        for a, b in (((-1, -1), (1, -1)), ((1, -1), (1, 1)), ((1, 1), (-1, 1)), ((-1, 1), (-1, -1))):
            p, q = (a[0] * w * k0, a[1] * w * k0, z0), (b[0] * w * k1, b[1] * w * k1, z1)
            mb.tube(p, q, .03, "dvw_trim", 5), mb.tube((b[0] * w * k0, b[1] * w * k0, z0), (a[0] * w * k1, a[1] * w * k1, z1), .03, "dvw_trim", 5), mb.tube((a[0] * w * k1, a[1] * w * k1, z1), q, .06, "dvw_trim", 6)
    mb.cbox(0, 0, H, 4.6, 4.6, .16, "dvw_trim"), mb.tube((0, 0, H + .16), (0, 0, H + 4.4), 2.1, "dvw_clad", 28), mb.tube((0, 0, H + 4.4), (0, 0, H + 5.4), 2.2, "dvw_roof", 28, .15), mb.tube((0, 0, 0), (0, 0, H), .10, "dvw_trim", 8)
    for z in (H + .22, H + 4.30):
        mb.tube((0, 0, z), (0, 0, z + .05), 2.13, "line_light", 28)
    for z in (11.35, 12.55):                                             # rails that carry the big number on two sides
        mb.box(-1.35, -2.21, z, 1.35, -2.15, z + .08, "dvw_trim"), mb.box(-2.21, -1.35, z, -2.15, 1.35, z + .08, "dvw_trim")
        for u in (-1.2, 1.2):
            mb.box(u - .04, -2.15, z, u + .04, -1.6, z + .08, "dvw_trim"), mb.box(-2.15, u - .04, z, -1.6, u + .04, z + .08, "dvw_trim")


def lane10(s, c):
    M, plan = lane_matrix(10), B.warehouse_b()
    Z = .15
    s.rect(M, -37.6, -27.8, 37.6, 27.8, "gravel", "keep"), s.rect(M, -31, -13.6, -22, 12.6, "conc"), s.rect(M, -14, -18.4, 13, -14, "conc"), s.rect(M, 22, -1, 27, 13, "conc")
    s.road(M, [(-39, -14), (-33, -14.2), (-28, -17.6), (-20, -20.8), (0, -21), (24, -21), (31.6, -18.6), (34, -12), (34, 10), (31.4, 17.6), (24, 20.4), (0, 20.5), (-20, 20.4), (-28, 17.4), (-33, 14.2), (-39, 14)], 4.6)
    T = TR(-22, -14, Z)
    front = lambda g: g.axis == "y" and abs(g.c) < 1e-6
    style = dict(ext=lambda k, g, r: "brick_ox" if front(g) or (r and r.name in ("Canteen", "Locker room", "Drawing office", "Accounts")) else "brick_char", trim="dvw_trim", frame="dvw_trim", door="steel", out_door="steel", parapet=0, roller="dvw_trim", curtains=False, roof="dvw_roof",
                 walls={"brick_paint": "brick_paint"}, lit=.7, ceiling="ceiling")
    W = house(s, c, M, plan, style, T, Z, stoop=False)
    mb, gl = MB(), MB()
    RF.sawtooth(mb, gl, 8.0, -.15, 43.84, 27.15, 5.6, 6.0, "dvw_roof", "brick_char")
    R_ = W @ TR(52, 27, 0, 180)                                          # glass looks at the entry
    add(mb.mesh("L10_north_light_roof"), "L10_north_light_roof", c, R_), add(gl.mesh("L10_roof_glass"), "L10_roof_glass", c, R_)
    mb = MB()
    RF.flat(mb, -.15, -.15, 7.99, 27.15, 6.4, 1.05, "NSEW", "dvw_roof", "brick_ox", .30, "dvw_trim", None, .02), RF.flat(mb, 44.16, -.15, 52.15, 9.15, 4.6, .8, "NSE", "dvw_roof", "brick_char", .30, "dvw_trim", "ceiling", .02)
    for y in (0, 7.2, 10.5, 14.5, 17.5, 27):                             # brick piers, bands and a light line on the front
        mb.box(-.32, y - .22 if 0 < y < 27 else (y - .15 if y == 0 else y - .29), -.3, -.15, y + .22 if 0 < y < 27 else (y + .29 if y == 0 else y + .15), 6.55, "brick_ox")
    for z in (3.05, 6.45):
        mb.box(-.36, -.2, z, -.15, 27.2, z + .16, "dvw_conc")
    D.edge_line(mb, [(-.36, -.15, 7.42), (-.36, 27.15, 7.42)], .05), D.edge_line(mb, [(-.38, .0, 3.02), (-.38, 27.0, 3.02)], .03)
    mb.box(-1.9, 10.9, 2.75, -.15, 14.1, 2.95, "dvw_trim"), D.strip(mb, (-1.0, 11.3, 2.735), (-1.0, 13.7, 2.735), .04), D.strip(mb, (-1.91, 10.9, 2.85), (-1.91, 14.1, 2.85), .03)
    # long walls: piers between the big windows, a light line at the eaves
    for x in (14, 20, 26, 32, 38, 43.7):
        for y0, y1 in ((-.36, -.15), (27.15, 27.36)):
            if not (y0 < 0 and 11.6 < x < 20.4):
                mb.box(x - .25, y0, -.3, x + .25, y1, 5.7, "brick_char")
    for y0, y1 in ((-.30, -.15), (27.15, 27.30)):
        mb.box(8, y0, 5.62, 44, y1, 5.84, "dvw_trim")
    D.edge_line(mb, [(8, -.32, 5.60), (44, -.32, 5.60)], .04), D.edge_line(mb, [(8, 27.32, 5.60), (44, 27.32, 5.60)], .04)
    mb.box(11.6, -2.4, 4.15, 16.4, -.15, 4.35, "dvw_trim"), D.strip(mb, (12, -1.3, 4.13), (16, -1.3, 4.13), .04)
    add(mb.mesh("L10_front_and_trim"), "L10_front_and_trim", c, W)
    letters(c, W, "10  IRON WORKS", .72, -.17, 13.5, 7.03, -90)
    # shop floor: steel columns, light lines, crane beam
    lt = MB()
    for x in (14, 20):
        for y in (9, 18):
            lt.box(x - .12, y - .12, 0, x + .12, y + .12, 5.6, "dvw_trim"), lt.cbox(x, y, 0, .5, .5, .25, "dvw_conc")
    for x in (32, 38):
        lt.box(x - .12, 17.9, 0, x + .12, 18.14, 5.6, "dvw_trim"), lt.cbox(x, 18.02, 0, .5, .5, .25, "dvw_conc")
    for y in (4.5, 13.5, 22.5):
        for i in range(3):
            D.strip(lt, (9.2 + i * 5.6, y, 4.95), (13.0 + i * 5.6, y, 4.95), .07), lt.box(9.1 + i * 5.6, y - .06, 4.985, 13.1 + i * 5.6, y + .06, 5.06, "dvw_trim")
            for q in (9.6, 12.6):
                lt.tube((q + i * 5.6, y, 5.06), (q + i * 5.6, y, 6.0), .008, "galv", 4)
    for y in (13.5, 22.5):
        for i in range(3):
            D.strip(lt, (27.2 + i * 5.6, y, 4.95), (31.0 + i * 5.6, y, 4.95), .07), lt.box(27.1 + i * 5.6, y - .06, 4.985, 31.1 + i * 5.6, y + .06, 5.06, "dvw_trim")
    for x in (30.5, 39.5):
        D.strip(lt, (x - 2.6, 4.5, 4.95), (x + 2.6, 4.5, 4.95), .07)
    for x in (8.6, 25.4):
        lt.box(x - .12, .3, 4.5, x + .12, 26.7, 4.78, "paint_yellow")
    lt.box(8.6, 15.4, 4.55, 25.4, 15.75, 4.95, "paint_yellow"), lt.cbox(17, 15.55, 4.1, .8, .8, .45, "dvw_trim"), lt.tube((17, 15.55, 4.1), (17, 15.55, 3.0), .02, "galv", 5), lt.cbox(17, 15.55, 2.75, .25, .25, .3, "dvw_trim")
    for u in (-.27, .27):                                                # slings down to the casting
        for v in (-.27, .27):
            lt.tube((17, 15.55, 2.78), (17 + u, 15.55 + v, 1.12), .012, "galv", 5)
    add(lt.mesh("L10_inside"), "L10_inside", c, W)
    # chimney, water tower, yard
    add(proto("brick_chimney", chimney), "brick_chimney", c, M @ TR(27, -3.2)), add(proto("water_tower", water_tower), "water_tower", c, M @ TR(33.4, 25.0, 0, 0))
    letters(c, M, "10", 2.6, 31.18, 25.0, 12.0, -90, "line_light", .06), letters(c, M, "10", 2.6, 33.4, 22.78, 12.0, 0, "line_light", .06)
    s.rect(M, 31, 22.6, 36, 27.4, "conc")
    mb = MB()                                                            # brick front wall between the portals
    for a, b in ((-28, -17.95), (-8.85, 10.7), (17.3, 28)):
        P.wall_run(mb, [(-37.9, a), (-37.9, b)], 2.0, .30, "brick_ox", cap="dvw_conc")
        n = max(1, round((b - a) / 4.2))
        for i in range(n + 1):
            y = a + (b - a) * i / n
            mb.cbox(-37.9, y, -.3, .56, .56, 2.75, "brick_ox"), mb.cbox(-37.9, y, 2.45, .70, .70, .12, "dvw_conc")
            if i < n:
                yb = a + (b - a) * (i + 1) / n
                for z in (2.22, 2.42):
                    mb.box(-37.92, y + .28, z, -37.88, yb - .28, z + .04, "dvw_trim")
    D.edge_line(mb, [(-38.12, -8.5, 1.94), (-38.12, 10.4, 1.94)], .035)
    add(mb.mesh("L10_front_wall"), "L10_front_wall", c, M), letters(c, M, "IRON WORKS", .85, -38.07, 1.5, 1.05, -90)
    D.fence(c, [(-37.6, -28), (38, -28), (38, 28), (-37.6, 28)], M, name="L10_fence")
    put(c, M, P.pipes, [(-14, 25.8, 0), (-6.6, 25.8, 0), (-14, 23.6, 0)]), put(c, M, P.reel, [(1.0, 25.4, 20), (2.8, 25.8, -10), (4.6, 25.2, 60)]), put(c, M, P.container, [(12, 26.2, 0), (18.4, 26.2, 0), (15.2, 26.2, 0, 2.6)], m="clad_rust"), put(c, M, P.container, [(24.8, 26.2, 0)], m="dvw_clad")
    put(c, M, P.tyres, [(-20, 25.8, 0), (-21, 25.4, 0)]), put(c, M, P.drum, [(-23.4, 25.6, 0), (-24.1, 25.4, 0), (-23.7, 26.1, 0), (24.6, -5.8, 0), (24.6, -6.5, 0)], m="rusty"), put(c, M, P.pallet, [(-16, -25.6, 0), (-14.4, -25.6, 0), (-12.8, -25.7, 0)], load=2), put(c, M, P.crate, [(-9.6, -25.8, 6), (-8.5, -25.7, -8), (-9.0, -25.8, 20, .9), (15.4, -16.2, 0), (16.5, -16.0, 12)])
    put(c, M, P.ibc, [(3, -25.9, 0), (4.3, -25.9, 0), (5.6, -25.9, 0), (3.6, -25.9, 0, 1.17)]), put(c, M, P.dumpster, [(12, -25.9, 180), (14.6, -25.9, 180)], m="dvw_trim"), put(c, M, P.pipes, [(24, -25.8, 0)], n=7), put(c, M, P.jersey, [(-26, -24.6, 12), (-22.6, -24.4, 4)]), put(c, M, D.bollard, [(-30.6, -12.6 + 2.1 * i, 0) for i in range(12) if not 4.2 < i < 7.4])
    put(c, W, P.roof_plant, [(4.4, 21.6, 0, 6.44), (4.2, 5.4, 90, 6.44)]), put(c, W, P.dish, [(5.8, 12, 0, 6.44)]), put(c, M, P.bench, [(-24.4, 6.8, 90), (-24.4, -9.6, 90)])
    for x, y, i, k in ((-34, 4, 0, .8), (-34.2, -3, 1, .85), (-33.6, 22.6, 2, .8), (-33, -24.6, 0, .85)):
        s.tree(M, x, y, "oak", i, k)
    masts(c, M, [(-31, -25.6, 180), (0, -26.4, 180), (36.2, -4, 90), (-2, 26.4, 0), (-31.6, 24.6, 0)])
    return dict(name="IRON WORKS", start=(-33, -22, 180), fenced=True, wing=False)


# ---- lane 11: coaster on keel blocks -----------------------------------------------------
KEEL, DECK = 1.2, B.DECK


def hull_half(x, z):
    """Half breadth of the hull at plan x and height z (above ground). Bow at +x."""
    t = (z - KEEL) / (DECK - KEEL)
    if x > 27:
        xe = 41 + 2.6 * max(t, 0) ** 1.2
        b = 6.5 * max(0, 1 - min(1, (x - 27) / (xe - 27)) ** 3.2) ** .5
    elif x < -33:
        q = min(1, max(0, (t - .42) / .22))
        xe = -40.6 - 6 * q * q * (3 - 2 * q)
        u = min(1, (-33 - x) / (-33 - xe))
        low, up = 6.5 * max(0, 1 - u ** 2.5) ** .5, 6.5 - .9 * ((-33 - x) / 11.9) ** 2
        q = min(1, max(0, (t - .55) / .35))
        b = low + (up - low) * q * q * (3 - 2 * q)
    else:
        b = 6.5
    d = z - KEEL
    r = 1.1
    return max(0, b - (r - math.sqrt(max(0, r * r - (r - d) ** 2)) if d < r else 0))


def hull_ends(z):
    t = (z - KEEL) / (DECK - KEEL)
    q = min(1, max(0, (t - .42) / .22))
    return max(-44.9, -40.6 - 6 * q * q * (3 - 2 * q)), 41 + 2.6 * max(t, 0) ** 1.2


def hull(mb, gaps):
    """Shell from keel to rail, transom, bottom and the inside of the bulwark. gaps = [(side, x0, x1)] in the bulwark."""
    Zs = [KEEL, KEEL + .06, KEEL + .22, KEEL + .48, KEEL + .8, KEEL + 1.1, 2.75, 3.25, 3.75, 4.2, 4.62, 4.9, 5.03, 5.7, 6.5, 7.2, DECK]
    fr = [i / 26 for i in range(27)]
    ease = lambda f: 1 - (1 - f) ** 1.7
    mid = sorted({-33.0, 27.0, *(-33 + 60 * i / 20 for i in range(21)), *(v for g in gaps for v in g[1:])})

    def xs(z):
        a, b = hull_ends(z)
        return [-33 + (a + 33) * ease(f) for f in fr[::-1]] + mid[1:-1] + [27 + (b - 27) * ease(f) for f in fr]
    m = lambda z: "hull_red" if z < 4.89 else "dvw_letter" if z < 5.02 else "hull_blue"
    X = [xs(z) for z in Zs]
    N = len(X[0])
    Y = [[hull_half(x, z) for x in q] for q, z in zip(X, Zs)]
    # the plating follows the skin: u along each waterline, v up from the keel
    U, V = [], [[0.0] * N]
    for q, y in zip(X, Y):
        u = [0.0]
        for i in range(N - 1):
            u.append(u[-1] + math.dist((q[i], y[i]), (q[i + 1], y[i + 1])))
        U.append([v - u[len(fr)] for v in u])
    for j in range(1, len(Zs)):
        V.append([V[-1][i] + math.dist((X[j - 1][i], Y[j - 1][i], Zs[j - 1]), (X[j][i], Y[j][i], Zs[j])) for i in range(N)])
    for j in range(len(Zs) - 1):
        z0, z1 = Zs[j], Zs[j + 1]
        for i in range(N - 1):
            uv = [(U[a][b], V[a][b]) for a, b in ((j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i))]
            for s in (-1, 1):
                p = [(X[j][i], s * Y[j][i], z0), (X[j][i + 1], s * Y[j][i + 1], z0), (X[j + 1][i + 1], s * Y[j + 1][i + 1], z1), (X[j + 1][i], s * Y[j + 1][i], z1)]
                n = (0, s, 0) if -33 <= X[j][i] < 27 else (.4 if X[j][i] >= 27 else -.4, s, -.1)
                mb.face(p[:3], m(z0), n, uv[:3]), mb.face([p[0], p[2], p[3]], m(z0), n, [uv[0], uv[2], uv[3]])
        a, b = (X[j][0], Y[j][0], z0), (X[j + 1][0], Y[j + 1][0], z1)      # stern closing
        mb.face([(a[0], -a[1], z0), (a[0], a[1], z0), (b[0], b[1], z1), (b[0], -b[1], z1)] if a[1] > 1e-3 else [(a[0], 0, z0), (b[0], b[1], z1), (b[0], -b[1], z1)], m(z0), (-1, 0, -.4))
    for i in range(N - 1):
        mb.face([(X[0][i], -Y[0][i], KEEL), (X[0][i + 1], -Y[0][i + 1], KEEL), (X[0][i + 1], Y[0][i + 1], KEEL), (X[0][i], Y[0][i], KEEL)], "hull_red", (0, 0, -1))
    # bulwark, higher towards the bow
    top = lambda x: DECK + 1.0 + 1.35 * max(0, min(1, (x - 33) / 9)) ** 2
    Xd, Yd = X[-1], Y[-1]
    Xt = [x if x <= 27 else 27 + (x - 27) * (hull_ends(top(x))[1] - 27) / (hull_ends(DECK)[1] - 27) for x in Xd]
    Yt = [hull_half(x, top(x0)) if x > 27 else y for x, x0, y in zip(Xt, Xd, Yd)]
    for i in range(N - 1):
        for s in (-1, 1):
            xm = (Xd[i] + Xd[i + 1]) / 2
            if any(g[0] == s and g[1] < xm < g[2] for g in gaps):
                continue
            q = lambda k, dy, up, zz=0: (Xt[k] if up else Xd[k], s * max(0, (Yt[k] if up else Yd[k]) - dy), (top(Xd[k]) if up else DECK) + zz)
            out = (.3 if xm > 27 else -.3 if xm < -33 else 0, s, 0)
            w = lambda k, up: (U[-1][k], V[-1][k] + up * (top(Xd[k]) - DECK))
            for t in (((i, 0), (i + 1, 0), (i + 1, 1)), ((i, 0), (i + 1, 1), (i, 1))):
                mb.face([q(k, 0, up) for k, up in t], "hull_blue", out, [w(*k) for k in t])
            for tri in ((q(i, .10, 0), q(i + 1, .10, 0), q(i + 1, .10, 1)), (q(i, .10, 0), q(i + 1, .10, 1), q(i, .10, 1))):
                mb.face(tri, "ship_grey", tuple(-v for v in out))
            for tri in ((q(i, -.05, 1), q(i + 1, -.05, 1), q(i + 1, .16, 1)), (q(i, -.05, 1), q(i + 1, .16, 1), q(i, .16, 1))):
                mb.face([(a, b_, c_ + .02) for a, b_, c_ in tri], "dvw_trim", (0, 0, 1))
    b, x = Yd[0], -44.9
    mb.box(x, -b, DECK, x + .10, b, DECK + 1.0, "hull_blue"), mb.box(x - .05, -b - .05, DECK + 1.0, x + .16, b + .05, DECK + 1.03, "dvw_trim")
    for s, x0, x1 in gaps:
        for xx in (x0, x1):
            mb.box(xx - .04, s * 6.38, DECK, xx + .04, s * 6.52, DECK + 1.03, "dvw_trim")


def deck_plate(mb, z, holes, m):
    """Main deck cut to the hull outline, with openings [(x0, y0, x1, y1)]."""
    a, b = hull_ends(DECK)
    xs = sorted({a, b, *(a + (b - a) * i / 90 for i in range(91)), *(v for h in holes for v in (h[0], h[2]))})
    for x0, x1 in zip(xs, xs[1:]):
        if x1 - x0 < 1e-6:
            continue
        xm = (x0 + x1) / 2
        cut = sorted((h[1], h[3]) for h in holes if h[0] < xm < h[2])
        ys, e = [], None
        for c0, c1 in cut:
            ys.append((e, c0)), (e := c1)
        ys.append((e, None))
        for y0, y1 in ys:
            p0, p1 = (hull_half(x, DECK) for x in (x0, x1))
            mb.face([(x0, -p0 if y0 is None else y0, z), (x1, -p1 if y0 is None else y0, z), (x1, p1 if y1 is None else y1, z), (x0, p0 if y1 is None else y1, z)], m, (0, 0, 1))


def stair_tower(mb, H, flights=4, w=1.15, run=2.8, land=1.25, m="dvw_trim"):
    """Free-standing steel stair, no ladders: starts at -x, x along the flights, exit platform on +y at height H."""
    n = round(H / .173 / flights)
    r, g, L = H / flights / n, run / (n - 1), run + 2 * land
    ya, yb = (-w - .08, -.08), (.08, w + .08)
    for f in range(flights):
        z, fwd = f * n * r, f % 2 == 0
        y0, y1 = ya if fwd else yb
        X = (lambda u: -L / 2 + land + u) if fwd else (lambda u: L / 2 - land - u)
        d = 1 if fwd else -1
        for i in range(n - 1):
            a = X(i * g)
            mb.box(min(a, a + d * (g + .02)), y0 + .05, z + (i + 1) * r - .045, max(a, a + d * (g + .02)), y1 - .05, z + (i + 1) * r, "steel_grey")
            if i % 2 == 1:
                mb.box(a - .008, y0 + .12, z + (i + 1) * r - .070, a + .008, y1 - .12, z + (i + 1) * r - .050, "line_light")
        for y in (y0, y1):
            mb.face([(X(0), y, z), (X(run), y, z + (n - 1) * r), (X(run), y, z + (n - 1) * r + .20), (X(0), y, z + .20)], m, (0, -1, 0)), mb.face([(X(0), y, z), (X(run), y, z + (n - 1) * r), (X(run), y, z + (n - 1) * r + .20), (X(0), y, z + .20)], m, (0, 1, 0))
            BP.rail(mb, [(X(0), y, z + r), (X(run), y, z + n * r)], 1.0, m, 2)
        zl = (f + 1) * n * r                                             # landing
        a, b = (L / 2 - land, L / 2) if fwd else (-L / 2, -L / 2 + land)
        mb.box(a, ya[0], zl - .10, b, yb[1], zl, "steel_grey"), D.strip(mb, (a + .1, ya[0] + .05, zl - .13), (b - .1, ya[0] + .05, zl - .13), .03)
        e = b if fwd else a
        BP.rail(mb, [(a, ya[0], zl), (b, ya[0], zl)] if fwd else [(b, ya[0], zl), (a, ya[0], zl)], 1.05, m, 2), BP.rail(mb, [(e, ya[0], zl), (e, yb[1], zl)], 1.05, m, 2)
        if f < flights - 1:
            BP.rail(mb, [(a, yb[1], zl), (b, yb[1], zl)], 1.05, m, 2)
    top = H
    for x in (-L / 2, -L / 2 + land, L / 2 - land, L / 2):
        for y in (ya[0], yb[1]):
            mb.box(x - .06, y - .06, -.1, x + .06, y + .06, top + 1.05, m)
        mb.cbox(x, ya[0], -.3, .5, .5, .36, "dvw_conc"), mb.cbox(x, yb[1], -.3, .5, .5, .36, "dvw_conc")
    for y in (ya[0] - .062, ):
        D.strip(mb, (-L / 2, y, .2), (-L / 2, y, top + 1.0), .03), D.strip(mb, (L / 2, y, .2), (L / 2, y, top + 1.0), .03)
    return L, land, yb[1]


def ship_flight(mb, x0, x1, y0, y1, z, H, m="dvw_trim"):
    """Straight outside stair climbing from y0 to y1 (either way), with rails."""
    n = round(H / .18)
    r, g = H / n, (y1 - y0) / (n - 1)
    for i in range(n - 1):
        a = y0 + i * g
        mb.box(x0 + .04, min(a, a + g), z + (i + 1) * r - .04, x1 - .04, max(a, a + g), z + (i + 1) * r, "steel_grey")
    for x in (x0, x1):
        for s in (-1, 1):
            mb.face([(x, y0, z), (x, y1, z + H - r), (x, y1, z + H - r + .2), (x, y0, z + .2)], m, (s, 0, 0))
        BP.rail(mb, [(x, y0, z + r), (x, y1, z + H)], 1.0, m, 2)


def lane11(s, c):
    M, plan = lane_matrix(11), B.ship()
    s.rect(M, -53.8, -19.6, 53.8, 19.6, "gravel", "keep"), s.rect(M, -50.5, -8.4, 44, 8.4, "conc")
    s.road(M, [(54, 10), (48.6, 10.6), (43, 13.2), (30, 13.7), (-36, 13.7), (-46, 12.4), (-51.2, 6), (-51.2, -6), (-46, -12.4), (-36, -13.7), (30, -13.7), (43, -13.2), (48.6, -10.6), (54, -10)], 4.4)
    s.rect(M, 14, 8.4, 30, 11.4, "conc"), s.rect(M, -28, -11.4, -12, -8.4, "conc")
    T = TR(-3, 0, 0)
    U = 2.7
    style = dict(ext=lambda k, g, r: "ship_grey" if k >= 2 else "hull_red", trim="dvw_trim", frame="dvw_trim", door="steel", out_door="steel", roof="deck_green", parapet=0, curtains=False, stair_mat="steel_floor", floors={"tile": "tile_floor"}, ceiling="steel_wall", lit=.75, lamp="line_light", lit_rooms=("Engine room", "Engine room fwd", "Control room", "Wheelhouse"))
    W = M @ T
    BP.build(plan, style, c, W, 11), door_lights(plan, c, W, 2.45), furnish(plan, c, W), s.prints.append((plan.name, W.copy(), plan))
    top, mb = DECK - BP.SLAB, MB()                                        # engine room, two decks high: light lines, exhausts, air duct
    for x0, x1, y in ((-38.3, -33.7, -1.9), (-38.3, -33.7, 1.9), (-32.3, -26.7, 1.7)):
        D.strip(mb, (x0, y, 5.90), (x1, y, 5.90), .07), mb.box(x0 - .1, y - .06, 5.935, x1 + .1, y + .06, 6.01, "dvw_trim")
        for x in (x0 + .4, x1 - .4):
            mb.tube((x, y, 6.0), (x, y, top), .008, "galv", 4)
    for x in (-29.7, -26.6):
        mb.tube((x, 3.7, 4.2), (x, 3.7, top), .09, "galv", 24)
    mb.tube((-34.71, .10, 4.6), (-34.71, .10, top), .19, "galv", 36)
    for z in (5.4, 6.5):
        mb.tube((-34.71, .10, z), (-34.71, .10, z + .06), .23, "steel_grey", 36)
    mb.box(-38.4, 2.55, 6.55, -26.5, 3.15, 7.05, "galv")
    for x in (-37.5, -34.5, -31.5, -28.5):
        mb.box(x - .02, 2.52, 6.52, x + .02, 3.18, top, "dvw_trim"), mb.box(x + .9, 2.53, 6.68, x + 1.5, 2.55, 6.92, "trim_dark")
    for s_, y, x0, x1 in ((1, 3.52, -38.9, -33.1), (-1, 3.52, -38.9, -33.1), (1, 4.52, -32.9, -26.1)):        # hull frames above the lining, pipes in front
        Y = lambda a, b: sorted((s_ * (y - a), s_ * (y - b)))
        n = round((x1 - x0) / .72)
        for i in range(n):
            x, (a, b), (p, q) = x0 + (x1 - x0) * (i + .5) / n, Y(0, .15), Y(.15, .17)
            mb.box(x - .008, a, 4.02, x + .008, b, top, "steel_wall"), mb.box(x - .05, p, 4.02, x + .05, q, top, "steel_wall")
        a, b = Y(0, .20)
        mb.box(x0, a, 3.96, x1, b, 4.02, "dvw_trim")
        for i in range(3):                                                # wall lamps under the frames, so the engine sides are lit too
            x, (a, b) = x0 + (x1 - x0) * (i + .5) / 3, Y(0, .06)
            mb.box(x - .42, a, 3.66, x + .42, b, 3.80, "dvw_trim"), D.strip(mb, (x - .36, s_ * (y - .085), 3.73), (x + .36, s_ * (y - .085), 3.73), .045, "work_light")
        for z, r_, m in ((4.24, .055, "machine"), (4.42, .04, "galv"), (4.57, .03, "paint_blue"), (4.70, .025, "galv")):
            mb.tube((x0, s_ * (y - .24), z), (x1, s_ * (y - .24), z), r_, m, 12)
            for i in range(1, 3):                                         # valves
                x = x0 + (x1 - x0) * i / 3 + (z - 4.4)
                mb.tube((x - .05, s_ * (y - .24), z), (x + .05, s_ * (y - .24), z), r_ + .025, "steel_grey", 12), mb.tube((x, s_ * (y - .24), z), (x, s_ * (y - .40), z), .010, "alu", 6), mb.tube((x, s_ * (y - .39), z), (x, s_ * (y - .405), z), .055, "trim_dark", 14)
    for y in (-1.12, 1.12):                                               # hand rails along the engine
        for z in (2.72, 3.22):
            mb.tube((-38.5, y, z), (-34.1, y, z), .019, "alu", 8)
        for i in range(5):
            mb.tube((-38.5 + 1.1 * i, y, 2.2), (-38.5 + 1.1 * i, y, 3.22), .019, "alu", 8)
    add(mb.mesh("L11_engine_room"), "L11_engine_room", c, W)
    WAY_IN, WAY_OUT = 22.0, -20.0                                         # plan x of the two gangways
    sh = MB()
    hull(sh, [(1, WAY_IN - .75, WAY_IN + .75), (-1, WAY_OUT - .75, WAY_OUT + .75)])
    H1, H2 = (6.0, -5.0, 33.5, 5.0), (-23.4, -5.0, 4.5, 5.0)
    deck_plate(sh, DECK - .014, [H1, H2, (-33, -5.4, -30, -1.1), (34, -5, 37, -.7)], "deck_green")
    add(sh.mesh("L11_hull", smooth=True), "L11_hull", c, W)
    # bulb, propeller, rudder
    mb = MB()
    for i in range(24):
        for j in range(16):
            def f(i, j):
                a, b = math.pi * (j / 16 - .5), math.pi * i / 12
                return 40.6 + 2.5 * math.sin(a), math.cos(a) * math.cos(b), 2.85 + 1.45 * math.cos(a) * math.sin(b)
            q = ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))
            p, uv = [f(*k) for k in q], [(k[1] * .33, k[0] * .32) for k in q]
            n = tuple(p[0][k] + p[2][k] - 2 * (40.6, 0, 2.85)[k] for k in range(3))
            mb.face(p[:3], "hull_red", n, uv[:3]), mb.face([p[0], p[2], p[3]], "hull_red", n, [uv[0], uv[2], uv[3]])
    add(mb.mesh("L11_bulb", smooth=True), "L11_bulb", c, W)
    mb = MB()
    mb.tube((-40.2, 0, 2.55), (-41.9, 0, 2.55), .24, "rusty", 12, .12)
    for k in range(4):
        a = math.pi / 2 * k + .4
        for q in range(6):
            r0, r1, tw = .2 + .17 * q, .2 + .17 * (q + 1), lambda r_: .9 - .55 * r_
            wd = lambda r_: .34 * math.sin(min(1, .25 + r_ * .85) * math.pi) + .06
            P_ = lambda r_, e: (-41.55 + e * wd(r_) * math.sin(tw(r_)), math.cos(a + e * wd(r_) * math.cos(tw(r_)) / max(r_, .3)) * r_, 2.55 + math.sin(a + e * wd(r_) * math.cos(tw(r_)) / max(r_, .3)) * r_)
            for n in (1, -1):
                mb.face([P_(r0, -1), P_(r0, 1), P_(r1, 1)], "paint_yellow", (n, 0, 0)), mb.face([P_(r0, -1), P_(r1, 1), P_(r1, -1)], "paint_yellow", (n, 0, 0))
    mb.box(-44.1, -.12, 1.5, -42.5, .12, 4.4, "hull_red"), mb.tube((-42.9, 0, 4.3), (-42.9, 0, 5.4), .12, "hull_red", 10)
    # keel blocks, side blocks, shores and the line of light under the hull
    for i in range(27):
        x = -38 + 3 * i
        mb.cbox(x, 0, -.05, .7, 1.7, .95, "dvw_conc"), mb.cbox(x, 0, .90, .6, 1.5, .31, "planks_dark")
        if i % 2 and -32 < x < 28:
            for y in (-4.1, 4.1):
                mb.cbox(x, y, -.05, .7, 1.1, .95, "dvw_conc"), mb.cbox(x, y, .90, .6, .9, .31, "planks_dark")
    for y in (-2.55, 2.55):
        mb.box(-39, y - .10, -.05, 40, y + .10, .10, "dvw_trim"), mb.box(-39, y - .045, .10, 40, y + .045, .115, "line_light")
    for i in range(9):
        x = -29 + 7 * i
        for q in (-1, 1):
            if not (q > 0 and 15 < x < 29) and not (q < 0 and -27 < x < -13):
                mb.tube((x, q * 8.1, -.05), (x, q * 6.50, 5.2), .11, "dvw_trim", 8), mb.cbox(x, q * 8.1, -.05, .7, .7, .25, "dvw_conc")
    add(mb.mesh("L11_blocks_and_gear"), "L11_blocks_and_gear", c, W)
    # hatches
    mb = MB()
    for (x0, y0, x1, y1) in (H1, H2):
        for a in ((x0 - .16, y0 - .16, x1 + .16, y0), (x0 - .16, y1, x1 + .16, y1 + .16), (x0 - .16, y0, x0, y1), (x1, y0, x1 + .16, y1)):
            mb.box(a[0], a[1], DECK - .05, a[2], a[3], DECK + 1.1, "ship_grey")
        for i in range(int((x1 - x0) / 2.1) + 1):
            for q in (-1, 1):
                x = x0 + 2.1 * i
                mb.box(x - .02, q * 5.16, DECK, x + .02, q * 5.42, DECK + .95, "ship_grey")
        mb.box(x0 - .22, y0 - .24, DECK + 1.1, x1 + .22, y0 + .02, DECK + 1.16, "dvw_trim"), mb.box(x0 - .22, y1 - .02, DECK + 1.1, x1 + .22, y1 + .24, DECK + 1.16, "dvw_trim")
    cover = [(6.0 + 5.5 * i, 0) for i in range(5)] + [(-23.4, 0), (-17.9, 0), (-23.4, .62), (-17.9, .62)]
    for x, up in cover:                                                  # steel covers; two are stacked so hold 2 is open to the sky
        z = DECK + 1.17 + up
        mb.box(x + .04, -5.24, z, x + 5.46, 5.24, z + .55, "deck_red")
        for k in range(1, 5):
            mb.box(x + k * 1.1 - .03, -5.25, z + .55, x + k * 1.1 + .03, 5.25, z + .60, "dvw_trim")
    for x in (-12.35, 4.4):                                              # rail round the open part
        BP.rail(mb, [(x, -5.0, DECK + 1.16 if x < 0 else DECK + 1.16), (x, 5.0, DECK + 1.16)], .5, "dvw_trim", 1)
    # side frames of the holds, with the light line running over them
    for x0, x1 in ((-24.9, 4.0), (6.0, 33.2)):
        n = round((x1 - x0) / 1.5)
        for i in range(n + 1):
            x = x0 + (x1 - x0) * i / n
            for q in (-1, 1):
                mb.box(x - .012, q * 4.72, DECK - 5.4, x + .012, q * 4.95, DECK - .12, "ship_grey"), mb.box(x - .07, q * 4.70, DECK - 5.4, x + .07, q * 4.72, DECK - .12, "ship_grey")
        for q in (-1, 1):
            mb.box(x0, q * 4.74, DECK - 3.1, x1, q * 4.95, DECK - 3.08, "ship_grey"), D.strip(mb, (x0, q * 4.67, DECK - .7), (x1, q * 4.67, DECK - .7), .05)
    # superstructure: decks, outside stairs, rails, wings
    for k in (1, 2):
        z = DECK + U * k
        mb.box(-43.3, -3.0, z - .10, -41.08, 3.5, z - .01, "deck_green"), mb.box(-44.3, -3.0, z - .10, -43.3, -1.3, z - .01, "deck_green"), mb.box(-44.3, 2.6, z - .10, -43.3, 3.5, z - .01, "deck_green")
        BP.rail(mb, [(-41.1, -3.0, z), (-44.3, -3.0, z), (-44.3, -1.3, z)], 1.05, "dvw_trim", 2), BP.rail(mb, [(-44.3, 2.6, z), (-44.3, 3.5, z), (-41.1, 3.5, z)], 1.05, "dvw_trim", 2), BP.rail(mb, [(-43.3, -1.3, z), (-43.3, 2.6, z)], 1.05, "dvw_trim", 2)
        mb.box(-25.92, -1.7, z - .10, -24.5, 1.7, z - .01, "deck_green"), BP.rail(mb, [(-25.9, -1.7, z), (-24.5, -1.7, z), (-24.5, 1.7, z), (-25.9, 1.7, z)], 1.05, "dvw_trim", 2)
        D.strip(mb, (-24.48, -1.7, z - .05), (-24.48, 1.7, z - .05), .035)
        for x, y in ((-44.2, -2.9), (-44.2, 3.4)):
            mb.box(x - .05, y - .05, DECK, x + .05, y + .05, DECK + U * 3, "dvw_trim")
    z = DECK + U * 3
    mb.box(-44.3, -3.0, z - .10, -41.08, -1.3, z - .01, "deck_green"), BP.rail(mb, [(-41.1, -3.0, z), (-44.3, -3.0, z), (-44.3, -1.3, z)], 1.05, "dvw_trim", 2), BP.rail(mb, [(-43.3, -1.3, z), (-41.1, -1.3, z)], 1.05, "dvw_trim", 2)
    for k in range(3):
        ship_flight(mb, -44.25, -43.35, 2.55, -1.25, DECK + U * k, U)
    BP.rail(mb, [(-33.1, 5.35, z), (-40.95, 5.35, z), (-40.95, -1.2, z)], 1.05, "dvw_trim", 2), BP.rail(mb, [(-40.95, -3.05, z), (-40.95, -5.35, z), (-33.1, -5.35, z)], 1.05, "dvw_trim", 2)
    for q in (-1, 1):                                                    # bridge wings
        a, b = sorted((q * 5.48, q * 7.4))
        mb.box(-30.4, a, z - .14, -26.08, b, z - .01, "deck_green"), mb.box(-30.4, q * 7.34, z - .14, -26.08, q * 7.42, z + 1.05, "ship_grey"), mb.box(-26.16, a, z - .14, -26.08, b, z + 1.05, "ship_grey"), mb.box(-30.4, a, z - .14, -30.32, b, z + 1.05, "ship_grey")
        mb.box(-30.45, min(q * 7.30, q * 7.46), z + 1.05, -26.02, max(q * 7.30, q * 7.46), z + 1.09, "dvw_trim"), D.strip(mb, (-30.4, q * 7.44, z - .08), (-26.08, q * 7.44, z - .08), .035)
        for x in (-30.0, -26.5):
            mb.face([(x, q * 5.48, z - 1.5), (x, q * 5.48, z - .14), (x, q * 7.3, z - .14)], "ship_grey", (1, 0, 0)), mb.face([(x, q * 5.48, z - 1.5), (x, q * 5.48, z - .14), (x, q * 7.3, z - .14)], "ship_grey", (-1, 0, 0))
    for k in (1, 2, 3):                                                  # dark bands and light lines at every deck
        zz = DECK + U * k
        x1 = -25.9
        for y in (-5.49, 5.49):
            mb.box(-41.1, min(y, y * 1.006), zz - .16, x1, max(y, y * 1.006), zz - .02, "dvw_trim")
        mb.box(x1, -5.5, zz - .16, x1 + .03, 5.5, zz - .02, "dvw_trim"), mb.box(-41.11, -5.5, zz - .16, -41.08, 5.5, zz - .02, "dvw_trim")
    r = DECK + U * 4
    mb.box(-33.5, -5.9, r + .01, -25.5, 5.9, r + .16, "dvw_trim"), D.edge_line(mb, [(-33.5, -5.92, r + .05), (-25.48, -5.92, r + .05), (-25.48, 5.92, r + .05), (-33.5, 5.92, r + .05)], .045)
    # masts, radar, funnel, boat, winches
    mb.tube((-29.5, 0, r), (-29.5, 0, r + 6.0), .16, "dvw_trim", 10, .09)
    for zz, w in ((r + 2.0, 1.6), (r + 3.6, 1.1), (r + 5.0, .8)):
        mb.box(-29.56, -w, zz, -29.44, w, zz + .08, "dvw_trim")
    mb.box(-28.9, -.12, r + 2.4, -28.6, .12, r + 2.7, "ship_grey"), mb.box(-28.82, -1.25, r + 2.7, -28.68, 1.25, r + 2.86, "ship_white"), mb.tube((-31.8, 2.6, r + .16), (-31.8, 2.6, r + 1.0), .05, "dvw_trim", 8), mb.tube((-31.8, 2.6, r + 1.0), (-31.8, 2.6, r + 1.7), .45, "ship_white", 16, .30)
    f = [(-39.9, z), (-36.3, z), (-36.7, z + 4.6), (-39.6, z + 4.3)]
    mb.profile([(a, b) for a, b in f], -1.25, 1.25, "dvw_clad", "y"), mb.box(-39.82, -1.29, z + 2.5, -36.42, 1.29, z + 3.3, "dvw_letter")
    for y in (-.6, 0, .6):
        mb.tube((-38.4, y, z + 4.3), (-38.6, y, z + 5.2), .16, "rusty", 10)
    mb.tube((40.0, 0, DECK + 2.7), (40.0, 0, DECK + 9.2), .15, "dvw_trim", 10, .08), mb.box(39.94, -.9, DECK + 6.4, 40.06, .9, DECK + 6.5, "dvw_trim"), mb.box(40.06, -.8, DECK + 6.36, 40.10, .8, DECK + 6.40, "line_light")
    for q in (-1, 1):
        mb.tube((37.6, q * 1.9, DECK + .55), (37.6, q * 3.0, DECK + .55), .38, "steel_grey", 14), mb.cbox(37.6, q * 1.8, DECK - .02, .9, .25, .9, "dvw_trim"), mb.cbox(37.6, q * 3.1, DECK - .02, .9, .25, .9, "dvw_trim")
        for x in (30, 16, -2, -14, -42.4):
            for e in (-.28, .28):
                mb.tube((x + e, q * (5.95 if x > -40 else 4.6), DECK - .02), (x + e, q * (5.95 if x > -40 else 4.6), DECK + .55), .11, "dvw_trim", 10)
        for x in (-24.4, 5.25):
            mb.tube((x, q * 5.75, DECK - .02), (x, q * 5.75, DECK + .85), .14, "ship_grey", 10), mb.tube((x, q * 5.75, DECK + .85), (x, q * 5.75, DECK + 1.05), .26, "ship_grey", 12, .10)
    # rescue boat on the bridge deck
    P0 = [(-40.0, .12), (-39.4, .55), (-37.0, .82), (-34.8, .80), (-34.2, .62)]
    for (xa, ba), (xb, bb) in zip(P0, P0[1:]):
        for q in (-1, 1):
            y0 = 3.55
            mb.face([(xa, y0 + q * ba * .35, z + .55), (xb, y0 + q * bb * .35, z + .55), (xb, y0 + q * bb, z + 1.25), (xa, y0 + q * ba, z + 1.25)], "hull_blue", (0, q, -.3)), mb.face([(xa, y0 + q * ba, z + 1.25), (xb, y0 + q * bb, z + 1.25), (xb, y0 + q * bb * .55, z + 1.85), (xa, y0 + q * ba * .55, z + 1.85)], "dvw_letter", (0, q, .4))
        mb.face([(xa, y0 - ba * .55, z + 1.85), (xb, y0 - bb * .55, z + 1.85), (xb, y0 + bb * .55, z + 1.85), (xa, y0 + ba * .55, z + 1.85)], "dvw_letter", (0, 0, 1)), mb.face([(xa, y0 - ba * .35, z + .55), (xb, y0 - bb * .35, z + .55), (xb, y0 + bb * .35, z + .55), (xa, y0 + ba * .35, z + .55)], "hull_blue", (0, 0, -1))
    mb.face([(-34.2, 3.55 - .62 * .35, z + .55), (-34.2, 3.55 + .62 * .35, z + .55), (-34.2, 3.55 + .62, z + 1.25), (-34.2, 3.55 + .62 * .55, z + 1.85), (-34.2, 3.55 - .62 * .55, z + 1.85), (-34.2, 3.55 - .62, z + 1.25)], "dvw_letter", (1, 0, 0))
    for x in (-39.0, -35.2):
        mb.box(x - .08, 2.7, z, x + .08, 4.4, z + .5, "dvw_trim"), mb.tube((x, 4.5, z), (x, 4.9, z + 2.6), .09, "dvw_trim", 8), mb.tube((x, 4.9, z + 2.6), (x, 3.6, z + 2.9), .08, "dvw_trim", 8)
    add(mb.mesh("L11_deck_gear"), "L11_deck_gear", c, W)
    # two stair towers: way up near the bow, way out near the stern
    for x, q, txt in ((WAY_IN, 1, "WAY UP"), (WAY_OUT, -1, "WAY OUT")):
        mb = MB()
        L_, land, yb = stair_tower(mb, DECK)
        gx, gap = -L_ / 2 + land / 2, 1.95                                # bridge from the top landing to the deck
        mb.box(gx - .6, yb, DECK - .10, gx + .6, yb + gap, DECK + .005, "steel_grey"), BP.rail(mb, [(gx - .6, yb, DECK), (gx - .6, yb + gap, DECK)], 1.05, "dvw_trim", 2), BP.rail(mb, [(gx + .6, yb, DECK), (gx + .6, yb + gap, DECK)], 1.05, "dvw_trim", 2)
        BP.rail(mb, [(gx + .62, yb, DECK), (-L_ / 2 + land, yb, DECK)], 1.05, "dvw_trim", 2), D.strip(mb, (gx - .6, yb + .02, DECK - .12), (gx - .6, yb + gap, DECK - .12), .03), D.strip(mb, (gx + .6, yb + .02, DECK - .12), (gx + .6, yb + gap, DECK - .12), .03)
        n = "L11_stair_tower_" + ("up" if q > 0 else "out")
        yc = 6.45 + gap + yb
        R_ = W @ (TR(x + gx, yc, 0, 180) if q > 0 else TR(x - gx, -yc, 0, 0))
        add(mb.mesh(n), n, c, R_)
        D.tag(c, R_, -L_ / 2 - .9, -1.75, 0, txt)
    # names and numbers
    for q, a in ((-6.515, 0), (6.515, 180)):
        letters(c, W, "MV IRON TIDE", 1.0, 13.0, q, 6.55, a), D.words(c, W @ TR(-8.6, q, 0, a), [("11", 2.05, 0, 6.33)], "L11_number")
    letters(c, W, "IRON TIDE", .8, -44.92, 0, 6.9, -90), D.words(c, W @ TR(-25.98, 0, 0, 90), [("11", 1.5, 3.4, DECK + 1.5)], "L11_number")
    # cargo and yard
    put(c, W, P.container, [(12, -2.6, 0, DECK + 1.755), (18.6, -2.6, 0, DECK + 1.755), (12, .1, 0, DECK + 1.755), (24.8, 2.4, 0, DECK + 1.755)], m="dvw_clad"), put(c, W, P.container, [(12.4, -1.3, 0, DECK + 4.35), (18.6, 2.6, 0, DECK + 1.755)], m="clad_rust"), put(c, W, P.container, [(12, -3.4, 0, 2.2), (20, 2.6, 0, 2.2), (28, -3.2, 0, 2.2), (-14, 3.4, 0, 2.2)], m="clad_blue"), put(c, W, P.container, [(12, -3.4, 0, 4.8), (-3, -3.3, 0, 2.2), (-20, -3.4, 0, 2.2)], m="clad_rust")
    put(c, W, P.pallet, [(-9, 1.4, 0, 2.2), (-7.4, 1.6, 8, 2.2), (24, -3.8, 0, 2.2), (1.4, 3.6, 4, 2.2)], load=3), put(c, W, P.drum, [(-24.6, 3.9, 0, 2.2), (-24.0, 4.2, 0, 2.2), (32.6, 3.6, 0, 2.2), (33.0, 4.3, 0, 2.2)], m="rusty"), put(c, W, P.reel, [(33.8, -5.6, 90, DECK)])
    put(c, M, P.container, [(-30, 17.6, 0), (-23.6, 17.6, 0)], m="dvw_clad"), put(c, M, P.container, [(-27, 17.6, 0, 2.6)], m="clad_rust"), put(c, M, P.reel, [(-17, 17.6, 10), (-15.2, 17.8, -20)]), put(c, M, P.pipes, [(-6, 17.8, 0), (6, -17.8, 0)]), put(c, M, P.drum, [(1, 17.6, 0), (1.7, 17.9, 0), (1.2, 18.3, 0)], m="rusty"), put(c, M, P.crate, [(-34, -17.6, 6), (-32.9, -17.8, -5), (-33.4, -17.7, 20, .9)]), put(c, M, P.pallet, [(-14, -17.8, 0), (-12.4, -17.7, 0)], load=2)
    s.rect(M, 29.4, 15.2, 41, 19.2, "lawn"), s.rect(M, 14, -19.2, 40, -16.2, "lawn")
    for x, y, i, k in ((32, 17.4, 0, .75), (38.6, 17.2, 1, .8), (17, -18, 2, .75), (27, -17.6, 0, .8), (37, -17.8, 1, .75), (-44, 17.8, 1, .75), (-46, -17.6, 0, .75)):
        s.tree(M, x, y, "oak", i, k)
    masts(c, M, [(10, 17.4, 0), (-38, 17.4, 0), (-2, -17.4, 180), (43, -17.2, 180)])
    return dict(name="CARGO SHIP", start=(48.5, 3.4, 180))
