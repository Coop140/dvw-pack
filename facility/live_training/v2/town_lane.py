"""Lane 1, Mock Town: builds the plots from town_plots.py with streets, pavements, yards, landmarks and street life."""
import math
from mathutils import Matrix, Vector
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
import build_plan as BP
import dvw as D
import facades as F
import props as P
import roofs as RF
import town
import town_plots as TP
from furnish import furnish
from kit import LINES, MB, TR, add, proto, rng
from site_ground import lane_matrix
from town_plots import STREETS, lines_of

FL = .15                                              # house floors above the street
WALK = .12                                            # pavement height
PAVED = ("main", "ring", "south", "plaza")

# wall finishes by part of town: (walls, plinth)
CENTRE = (("render_char", "dvw_stone"), ("brick_char", "render_band"), ("render_bone", "render_band"), ("render_slate", "dvw_stone"), ("render_grey", "render_band"), ("brick_ox", "render_band"), ("render_stone", "dvw_stone"), ("dvw_stone", "render_band"), ("render_black", "dvw_stone"), ("brick_black", "render_band"))
MIDDLE = (("render_stone", "render_band"), ("render_ochre", "render_band"), ("render_slate", "render_band"), ("render_olive", "render_band"), ("render_clay", "render_band"), ("render_bone", "render_band"), ("render_rust", "render_band"), ("render_grey", "dvw_stone"), ("brick_char", "render_band"), ("dvw_block", "render_band"))
EDGE = (("mud_wall", "mud_dark"), ("mud_light", "mud_dark"), ("render_stone", "render_band"), ("render_clay", "render_band"), ("dvw_block", "render_band"), ("render_ochre", "render_band"), ("mud_dark", "render_band"), ("render_bone", "render_band"), ("cpanel", "render_band"))
SHEDS = (("dvw_clad", "dvw_block"), ("clad_rust", "dvw_block"), ("dvw_block", "render_band"), ("clad_green", "dvw_block"), ("brick_char", "render_band"), ("clad_grey", "dvw_block"))
CLOTH = ("canvas_tan", "canvas_green", "cloth_blue", "cloth_red")


def split(poly, r):
    """Random points well inside an area."""
    x0, y0, x1, y1 = poly.bounds
    while True:
        p = Point(r.uniform(x0, x1), r.uniform(y0, y1))
        if poly.contains(p):
            yield p


def look_for(h, i, r, trades):
    """Finish, balcony, lamps and shop names of one house."""
    zone = "edge" if h.street in ("west", "east") or h.street.startswith("alley") else "centre" if h.street in ("main", "plaza", "souq") else "middle"
    ext, base = r.choice(SHEDS if h.kind == "work" else dict(centre=CENTRE, middle=MIDDLE, edge=EDGE)[zone])
    n = dict(twin=2, shop=1, cafe=1, work=1, court=1).get(h.kind, 0)
    src = trades["cafe" if h.kind == "cafe" else "work" if h.kind == "work" else "shop"]
    names = [src.pop(0) for _ in range(n)]
    for q in names:
        src.append(q)
    poor = zone == "edge" or zone == "middle" and r.random() < .35
    look = dict(ext=ext, base=base, balcony=r.choice(("bars", "bars", "wall", "bay", "bay") if zone != "edge" else ("wall", "bars")), trade=names, poor=poor, rich=0 if poor else 1, plinth=0 if h.kind == "work" else r.choice((.45, .45, .6, .9) if zone != "edge" else (.35, .45)),
                lamp="line" if zone == "centre" else "none" if r.random() < .12 else "lantern", bands=ext not in ("mud_wall", "mud_light", "mud_dark") and h.kind != "work", awning=r.choice(CLOTH) if r.random() < (.55 if zone != "edge" else .3) else None, shopfront=r.choice(("dvw_black", "dvw_black", "timber_black", "render_band")), parapet=r.choice((.55, .7, .9, 1.0)))
    trim = r.choice(("dvw_trim", "dvw_trim", "trim_brown", "planks_dark"))
    door = r.choice(("panel_dark", "plank", "sheet_blue", "sheet_green", "steel") if poor else ("panel_dark", "panel_dark", "steel", "plank"))
    style = dict(ext=ext, trim=trim, frame=trim, door="panel_dark", out_door=lambda d, k: "glazed" if d.a in ("Restaurant",) or d.a.startswith("Shop") and d.leaf == "leaf" else door, parapet=look["parapet"], coping=None if ext.startswith("mud") else r.choice(("render_band", "dvw_conc")), roof="mud_roof" if ext.startswith("mud") else r.choice(("dvw_roof", "dvw_roof", "roof_grey")), rough=ext.startswith("mud"),
                 lit=.62, roller=r.choice(("dvw_trim", "steel_grey", "galv", "paint_blue", "rusty")), gate=lambda o, k, m=r.choice(("paint_blue", "paint_green", "rusty", "dvw_trim")): m, gate_ang=r.choice((0, 25, 70, 88)), stair_mat="dvw_conc", cover="zinc")
    if h.kind == "shop" and zone == "centre" and r.random() < .5:                # stone ground floor under a plain upper wall
        style["ext"] = lambda k, g, q, a=ext: "dvw_stone" if k == 0 else a
        look["plinth"] = 0
    look["ext"] = ext
    return look, style


# ---- landmarks -----------------------------------------------------------------------------
def dome(mb, x, y, z, R, m="dvw_seam", n=28):
    """Drum with small windows, dome and spike."""
    mb.tube((x, y, z), (x, y, z + 1.3), R * 1.02, "render_bone", n, caps=False), mb.tube((x, y, z + 1.3), (x, y, z + 1.48), R * 1.07, "render_band", n)
    for i in range(10):
        a = 2 * math.pi * i / 10
        mb.M = Matrix.Translation((x + R * 1.012 * math.cos(a), y + R * 1.012 * math.sin(a), z)) @ Matrix.Rotation(a + math.pi / 2, 4, "Z")
        mb.box(-.26, -.05, .35, .26, .04, 1.05, "dvw_trim"), mb.box(-.20, -.055, .41, .20, -.05, .99, "line_light")
        mb.M = None
    ring = lambda t: (R * math.cos(t) * (1 + .05 * math.sin(2 * t)), z + 1.48 + R * 1.04 * math.sin(t))
    for j in range(9):
        (r0, z0), (r1, z1) = ring(math.pi / 2 * j / 9), ring(math.pi / 2 * (j + 1) / 9)
        mb.tube((x, y, z0), (x, y, z1), r0, m, n, max(r1, .02), caps=False)
    t = z + 1.48 + R * 1.04
    mb.tube((x, y, t - .1), (x, y, t + 1.5), .05, "dvw_trim", 8, .02), mb.tube((x, y, t + .35), (x, y, t + .62), .16, "dvw_trim", 12, .02)


def minaret(mb, H=21.0):
    """Slim closed tower with a gallery near the top. Nobody goes in."""
    n = 16
    mb.box(-1.5, -1.5, -.4, 1.5, 1.5, 4.2, "dvw_stone", skip="z"), mb.box(-1.58, -1.58, 4.2, 1.58, 1.58, 4.42, "render_band")
    mb.tube((0, 0, 4.42), (0, 0, H - 4.6), 1.22, "render_bone", n, 1.02, caps=False)
    for z in (8.5, 12.5):
        mb.tube((0, 0, z), (0, 0, z + .28), 1.26, "render_band", n)
    a = H - 4.6
    mb.tube((0, 0, a - .5), (0, 0, a), 1.05, "render_band", n, 1.72), mb.tube((0, 0, a), (0, 0, a + .16), 1.76, "render_bone", n)
    for i in range(n):
        t, u = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        p, q = (1.66 * math.cos(t), 1.66 * math.sin(t)), (1.66 * math.cos(u), 1.66 * math.sin(u))
        mb.tube((*p, a + .16), (*p, a + 1.06), .03, "dvw_trim", 5), mb.tube((*p, a + 1.06), (*q, a + 1.06), .04, "dvw_trim", 5), mb.tube((*p, a + .6), (*q, a + .6), .02, "dvw_trim", 4)
    mb.tube((0, 0, a + .16), (0, 0, H - 1.7), .80, "render_bone", n), mb.tube((0, 0, H - 1.7), (0, 0, H - 1.5), .95, "render_band", n)
    mb.tube((0, 0, H - 1.5), (0, 0, H + .9), .84, "dvw_seam", n, .03, caps=False), mb.tube((0, 0, H + .8), (0, 0, H + 1.9), .035, "dvw_trim", 6)
    mb.tube((0, 0, a - .02), (0, 0, a + .005), 1.80, "line_light", n, caps=False)


def pump(mb):
    """Fuel pump on its island."""
    mb.box(-.9, -.45, -.1, .9, .45, .15, "dvw_conc"), mb.box(-.42, -.26, .15, .42, .26, 1.75, "dvw_black"), mb.box(-.44, -.28, 1.75, .44, .28, 1.95, "dvw_trim")
    for s in (-1, 1):
        mb.box(-.30, s * .26, 1.15, .30, s * .27, 1.55, "sign_black"), mb.box(-.26, s * .27, 1.30, .26, s * .275, 1.50, "dvw_letter"), mb.box(-.34, s * .26, .7, -.24, s * .34, 1.0, "rubber"), mb.box(.24, s * .26, .7, .34, s * .34, 1.0, "rubber")
        for x in (-.29, .29):
            mb.tube((x, s * .33, .72), (x, s * .40, .45), .018, "rubber", 5), mb.tube((x, s * .40, .45), (x * 1.3, s * .29, .3), .018, "rubber", 5)


def shade(mb, w, d, m, sag=.35):
    """Cloth stretched over a lane between two rails, corners at z = 0."""
    n = 6
    z = lambda u, v: -sag * 4 * u * (1 - u) * (.4 + .6 * 4 * v * (1 - v)) - .02
    for i in range(n):
        for j in range(3):
            q = [(-w / 2 + w * a / n, -d / 2 + d * b / 3, z(a / n, b / 3)) for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
            for s in (1, -1):
                mb.face([tuple(Vector(p) + Vector((0, 0, s * .004))) for p in q], m, (0, 0, s))


def lane01(s, c):
    M = lane_matrix(1)
    t = TP.load()
    r = rng("mock town", 3)
    put = lambda fn, spots, W=M, z=0, **k: [P.place(fn, c, W, q[0], q[1], q[3] if len(q) > 3 else z, q[2] if len(q) > 2 else 0, **k) for q in spots]

    # ---- ground ----------------------------------------------------------------------------
    s.poly(M, [(-117, -71), (117, -71), (117, 71), (-117, 71)], "keep")
    for g in getattr(TP.LIMIT.buffer(1).difference(t.street), "geoms", []):
        s.poly(M, list(g.exterior.coords), "dirt", v=205)
    for n, (_, w, k, cls) in STREETS.items():
        s.road(M, list(t.lines[n].coords), w, tracks=cls in ("main", "ring", "lane"), curve=False)
    fronts = {}
    for i, h in enumerate(t.houses):                   # strip between a front wall and the street
        b = h.plan.box
        g = h.place(box(b[0] - .125, b[1] - 2.6, b[2] + .125, b[1])).difference(unary_union([t.street, *(o.shape for o in t.houses if o.shape.distance(h.shape) < 4)]))
        fronts[i] = unary_union([q for q in getattr(g, "geoms", [g]) if q.geom_type == "Polygon" and q.distance(h.shape) < .05 and q.distance(t.street) < .05])
    built = unary_union([h.shape for h in t.houses])
    pave = unary_union([t.walks[n] for n in ("main", "ring", "south")] + [TP.PLAZA] + [fronts[i].buffer(.02) for i, h in enumerate(t.houses) if h.street in PAVED]).difference(t.carriage).difference(built)
    pave = pave.buffer(-.15).buffer(.15, join_style="mitre").difference(built.buffer(.03))
    pave = unary_union([q for q in getattr(pave, "geoms", [pave]) if q.area > 1.2])
    pave = pave.intersection(box(-116, -68.6, 116, 70)).difference(unary_union([box(-64.6, -74, -53.4, -68.6), box(53.4, -74, 64.6, -68.6)]))      # the ways in and out stay open
    mb = MB()
    kerb = pave.difference(pave.buffer(-.16, join_style="mitre"))
    mb.slab(pave.buffer(-.16, join_style="mitre"), WALK - .02, WALK - .008, "town_paving"), mb.slab(kerb, -.25, WALK, "dvw_conc")
    for i in range(-24, 20, 3):                        # joints between the big slabs of the plaza
        mb.flat(box(i - .012, -8, i + .012, 20).intersection(TP.PLAZA.buffer(-.2)), WALK - .005, "render_black"), mb.flat(box(-24, i + 1 - .012, 20, i + 1 + .012).intersection(TP.PLAZA.buffer(-.2)), WALK - .0045, "render_black")
    add(mb.mesh("L01_pavement"), "L01_pavement", c, M)
    for g in getattr(pave, "geoms", [pave]):           # nothing grows through the pavement
        s.poly(M, list(g.exterior.coords), "solid")

    # ---- houses ----------------------------------------------------------------------------
    trades = {"shop": r.sample(F.GOODS, len(F.GOODS)), "cafe": r.sample(F.TABLES, len(F.TABLES)), "work": r.sample(F.CRAFT, len(F.CRAFT))}
    number, W = 0, {}
    for i, h in enumerate(t.houses):
        T = TR(h.x, h.y, FL, h.deg)
        if h.seed is None:
            continue
        number += 1
        q = rng("look", h.plan.name)
        look, style = look_for(h, i, q, trades)
        A = W[i] = M @ T
        BP.build(h.plan, style, c, A, i)
        F.dress(h.plan, c, A, look, f"{number:03d}", i)
        s.plan(A, h.plan)
        furnish(h.plan, c, A)
        hang(h, look, style, c, A, i)
        doorsteps(h, c, A, "dvw_conc")
    marks = {h.kind: h for h in t.houses if h.seed is None}
    landmarks(s, c, M, t, marks)

    # ---- yards -----------------------------------------------------------------------------
    walls(s, c, M, t, unary_union(list(fronts.values())), r)

    # ---- street life -----------------------------------------------------------------------
    street_life(s, c, M, t, pave, r)
    fuel(s, c, M)
    fence = [(-116.6, -71), (116.6, -71), (116.6, 71), (-116.6, 71), (-116.6, -71)]
    D.fence(c, fence, M, gaps=[(0, 116.6 - 59 - 8.8, 116.6 - 59 + 4.1), (0, 116.6 + 59 - 3.45, 116.6 + 59 + 3.45)], name="L01_fence")
    return dict(name="MOCK TOWN", start=(-68.0, -64.6, 90), fenced=True)


def hang(h, look, style, c, A, i):
    from lanes import hang_ac
    if h.kind != "work" and len(h.plan.floors) > 1:
        hang_ac(h.plan, c, A, .16 if look["poor"] else .24, i, floors=[k for k in range(1, len(h.plan.floors))])


def doorsteps(h, c, A, m):
    from lanes import face, outside, steps
    for i, (d, p, n) in enumerate(outside(h.plan)):                      # neighbours sit 6 mm apart in height, so they never fight
        if d.leaf in ("leaf", "pair"):
            add(proto(f"steps_{FL:.2f}_{m}", lambda mb: steps(mb, FL, 1.5, 1.0, m)), "entry_step", c, A @ face((p[0] + n[0] * .004 * (i % 3), p[1] + n[1] * .004 * (i % 3)), n, -.006 * (i % 3)))


def landmarks(s, c, M, t, h):
    from lanes import door_lights
    A = {}
    looks = {"mosque": dict(ext="render_bone", parapet=.75, coping="render_band", door="panel_dark", out_door="plank", trim="planks_dark", lit=.8), "town hall": dict(ext=lambda k, g, q: "dvw_stone" if k == 0 else "dvw_panel", parapet=1.0, coping="dvw_trim", out_door="glazed", door="panel_dark", lit=.85),
             "school": dict(ext=lambda k, g, q: "render_stone" if k else "dvw_stone", parapet=.8, coping="render_band", out_door="steel", door="panel_dark", lit=.7), "police station": dict(ext="dvw_block", parapet=.9, coping="dvw_trim", out_door="steel", door="steel", lit=.8, gate=lambda o, k: "dvw_trim")}
    for k, st in looks.items():
        q = h[k]
        A[k] = M @ TR(q.x, q.y, FL, q.deg)
        BP.build(q.plan, {"trim": "dvw_trim", "frame": "dvw_trim", "roof": "dvw_roof", "stair_mat": "dvw_conc", **st}, c, A[k], 7)
        s.plan(A[k], q.plan), furnish(q.plan, c, A[k]), door_lights(q.plan, c, A[k], 2.55), doorsteps(q, c, A[k], "dvw_conc")
        F.roof_gear(q.plan, c, A[k], rng("roof", k), 1) if k != "mosque" else None
    # mosque: flat roof over the tall hall, dome, porch arcade, closed tower
    B, mb = A["mosque"], MB()
    RF.flat(mb, -.175, 3.425, 14.175, 17.575, 5.4, .8, "NSEW", "dvw_roof", "render_bone", .3, "render_band", "ceiling", .25)
    dome(mb, 7, 10.6, 5.66, 3.9)
    for x in (.0, 3.5, 5.6, 8.4, 10.5, 14.0):
        mb.box(x - .19, -.19, .6 if .5 < abs(x - 7) and x not in (5.6, 8.4) else 0, x + .19, .19, 3.0, "render_bone", skip="z")
    mb.box(-.25, -.25, 3.0, 14.25, 3.42, 3.42, "render_bone"), mb.box(-.32, -.32, 3.42, 14.32, 3.42, 3.52, "render_band"), D.strip(mb, (.3, .5, 2.985), (13.7, .5, 2.985), .03), D.strip(mb, (.3, 2.9, 2.985), (13.7, 2.9, 2.985), .03)
    F.band(mb, F.inside(h["mosque"].plan.floors[0]), .035, -.3, .588, "render_band", F.door_cuts(h["mosque"].plan.floors[0]))
    add(mb.mesh("L01_mosque_roof"), "L01_mosque_roof", c, B)
    add(proto("minaret", minaret), "minaret", c, B @ TR(-2.15, 2.4, -.1))
    D.plate(c, B, 16.2, 3.6 - .175, 2.95, 0, "MOSQUE")
    # town hall: canopy, cornice light, sign, flags
    B, mb, f = A["town hall"], MB(), h["town hall"].plan.floors
    y = -.175
    D.roof(mb, 7.4, -3.4, 16.6, y, 3.05, .34, [((8.0, -2.6), (16.0, -2.6)), ((8.0, -1.4), (16.0, -1.4))])
    for x in (7.9, 16.1):
        D.column(mb, x, -3.0, 3.05, .45)
    D.edge_line(mb, [(7.4, -3.42, 3.10), (16.6, -3.42, 3.10)], .03)
    F.band(mb, F.inside(f[0]), .06, 3.42, 3.58, "dvw_trim"), D.strip(mb, (-.2, y - .05, 3.415), (24.2, y - .05, 3.415), .03), F.band(mb, F.inside(f[1]), .05, 6.55, 6.72, "dvw_trim")
    BP.rail(mb, [(8.8, y - .05, 3.6), (8.8, -1.8, 3.6), (15.2, -1.8, 3.6), (15.2, y - .05, 3.6)], 1.0, "dvw_trim", 3)
    add(mb.mesh("L01_town_hall_front"), "L01_town_hall_front", c, B)
    D.words(c, B @ TR(0, y - .02, 0), [("TOWN HALL", .62, 12.0, 6.98)], "town_hall_sign")
    F.sign(c, B, 12, -3.40, 3.42, 3.6, .42, "TOWN HALL", lit=False)
    put = lambda fn, q, **k: [P.place(fn, c, B, x, v, -FL, d, **k) for x, v, d in q]
    put(P.flagpole, [(5.6, -4.4, 0)], m="cloth_blue"), put(P.flagpole, [(4.4, -4.4, 0)], m="canvas_green")
    for x in (2.67, 5.33, 18.67, 21.33):                                 # between the windows
        D.sconce(c, B, x, y, 1.9)
    # school and police fronts
    B, y = A["school"], -.15
    F.sign(c, B, 12.3, y, 2.62, 3.4, .42, "SCHOOL"), D.sconce(c, B, 10.7, y, 1.9), D.sconce(c, B, 13.9, y, 1.9)
    mb = MB()
    for k, g in enumerate(h["school"].plan.floors):
        F.band(mb, F.inside(g), .05, g.z + 3.02, g.z + 3.17, "render_band")
    add(mb.mesh("L01_school_bands"), "L01_school_bands", c, B)
    B = A["police station"]
    F.sign(c, B, 7.5, y, 2.66, 2.4, .40, "POLICE"), D.sconce(c, B, 4.4, y, 1.9), D.sconce(c, B, 10.6, y, 1.9)
    mb = MB()
    F.band(mb, F.inside(h["police station"].plan.floors[0]), .04, -.3, .6, "render_band", F.door_cuts(h["police station"].plan.floors[0]))
    mb.tube((11.8, 10.2, 3.2), (11.8, 10.2, 13.5), .10, "dvw_trim", 8, .04)
    for z, k in ((6.0, .5), (8.6, .5), (11.2, .4)):
        mb.box(11.8 - k, 10.16, z, 11.8 + k, 10.24, z + .05, "dvw_trim"), mb.box(11.76, 10.2 - k, z + .4, 11.84, 10.2 + k, z + .45, "dvw_trim")
    add(mb.mesh("L01_police_front"), "L01_police_front", c, B)


def walls(s, c, M, t, fronts, r):
    """Yard walls between the houses, one height and finish per block, with gates to the street and gaps between yards."""
    skip = t.street
    t.street = unary_union([t.street, fronts.buffer(.01)])
    ys, _ = TP.yards(t)
    t.street = skip
    doors = {id(h): unary_union(h.doors) for h in t.houses}
    alldoors = unary_union(list(doors.values()))
    built = unary_union([h.shape for h in t.houses])
    near, edge = built.buffer(.28, join_style="mitre"), unary_union([t.street, fronts]).buffer(.3)
    blocks = [b for b in TP.LIMIT.buffer(2).difference(t.street).geoms if b.area > 20]
    done, by = Polygon(), {}
    for k, (g, h) in enumerate(sorted(ys, key=lambda q: -q[0].area)):
        if g.area < 5:
            continue
        rim = LineString(g.exterior.coords).difference(near)
        b = next((j for j, q in enumerate(blocks) if q.contains(g.representative_point())), None)
        for ln in lines_of(rim.difference(done.buffer(.5))):
            ln = ln.simplify(.25)
            if ln.length < .9:
                continue
            street = ln.intersection(edge).length > ln.length * .6
            by.setdefault(b, []).append((ln, street))
            done = unary_union([done, ln])
    mbs = {}
    for b, items in by.items():
        q = rng("block", b)
        poor = b is not None and blocks[b].centroid.distance(Point(0, 0)) > 62
        h, m = q.choice((2.0, 2.1, 2.2, 2.35)), q.choice(("mud_wall", "mud_light", "dvw_block", "render_stone", "mud_dark") if poor else ("render_stone", "dvw_block", "render_clay", "render_bone", "dvw_stone", "render_slate"))
        solid, cut = [], [alldoors.buffer(-.05), built]
        for ln, street in items:
            pts = [Vector((*p, 0)) for p in ln.coords]
            for a, z in ((0, 1), (-1, -2)):                                 # run on into the next wall
                pts[a] = pts[a] + (pts[a] - pts[z]).normalized() * .42
            solid.append(LineString([p[:2] for p in pts]).buffer(.12, cap_style="flat", join_style="mitre", mitre_limit=2.5))
            if ln.length > 2.4 and (street or q.random() < .5):
                wide = street and ln.length > 5.5 and q.random() < .55
                w = 3.0 if wide else 1.2
                p = ln.interpolate(q.uniform(w / 2 + .5, ln.length - w / 2 - .5))
                cut.append(p.buffer(w / 2, quad_segs=2))
        LINES.extend(("wall", M, list(q.coords)) for ln, _ in items for q in lines_of(ln.difference(unary_union(cut))))
        g = unary_union(solid).difference(unary_union(cut))
        g = unary_union([p for p in getattr(g, "geoms", [g]) if p.area > .06])
        mb = mbs.setdefault(m, MB())
        mb.slab(g, -.3, h, m, cover=False), mb.slab(g.buffer(.035, join_style="mitre", mitre_limit=2).difference(built), h, h + .06, "render_band" if m != "dvw_stone" else "dvw_conc", under=g)
    for m, mb in mbs.items():
        add(mb.mesh(f"L01_yard_walls_{m}"), f"L01_yard_walls_{m}", c, M)
    # life in the yards
    full = unary_union([built.buffer(.5), alldoors, done.buffer(.45), t.street, box(-69, -74, -50, -60), box(50, -74, 69, -60)])
    for k, (g, h) in enumerate(ys):
        q = rng("yard", k)
        room = g.difference(full)
        if room.is_empty or room.area < 3:
            continue
        kit = [(P.tank, .7, dict(stand=1.0)), (P.oven, .75, {}), (P.firewood, 1.0, {}), (P.clothesline, 1.6, dict(L=3.2)), (P.drum, .4, dict(m="rusty")), (P.crate, .6, {}), (P.bench, 1.0, {}), (P.tyres, .5, {}), (P.trellis, 1.9, dict(L=2)), (P.haystack, .8, {}), (P.garden_shed, 1.8, dict(m="timber_black")), (P.sacks, .8, {}), (P.dumpster, 1.2, {})]
        placed = []
        for _ in range(min(7, 1 + int(g.area / 16))):
            fn, pad, kw = q.choice(kit)
            sp = room.buffer(-pad)
            if sp.is_empty:
                continue
            p = next(split(sp, q))
            if all(p.distance(o) > pad + e for o, e in placed):
                placed.append((p, pad))
                P.place(fn, c, M, p.x, p.y, 0, h.deg + q.choice((0, 90, 180, 270)), .45 if fn is P.haystack else 1, **kw)
        for _ in range(int(g.area / 45) + (g.area > 18 and q.random() < .7)):
            sp = room.buffer(-.8)
            if not sp.is_empty:
                p = next(split(sp, q))
                if all(p.distance(o) > e + .4 for o, e in placed):
                    placed.append((p, .5)), s.tree(M, p.x, p.y, "oak", q.randrange(3), q.uniform(.5, .85))


def along(line, step, off, side, start=0.0):
    """Points beside a street: (x, y, direction of the street in degrees)."""
    u = start
    while u < line.length:
        a, b = line.interpolate(max(0, u - .5)), line.interpolate(min(line.length, u + .5))
        p, d = line.interpolate(u), math.atan2(b.y - a.y, b.x - a.x)
        yield p.x - math.sin(d) * off * side, p.y + math.cos(d) * off * side, math.degrees(d), u
        u += step


def street_life(s, c, M, t, pave, r):
    doors = unary_union([q for h in t.houses for q in h.doors])
    taken = [doors.buffer(.25), unary_union([h.shape for h in t.houses]).buffer(.1), unary_union([box(-67, -74, -51, -59), box(51, -74, 67, -59)])]      # houses, doors, both gates
    used = []

    def free(x, y, pad=.3, on=None):
        p = Point(x, y)
        ok = not any(q.intersects(p.buffer(pad)) for q in taken) and all(p.distance(o) > pad + e for o, e in used) and (on is None or on.contains(p.buffer(pad * .8)))
        if ok:
            used.append((p, pad))
        return ok
    crossing = lambda n: unary_union([t.lines[k].buffer(STREETS[k][1] / 2 + .3) for k in STREETS if k != n])
    main, ring, south = t.lines["main"], t.lines["ring"], t.lines["south"]
    # lamps and street trees on the main street, poles and wires round the ring road
    q = crossing("main")
    for side in (1, -1):
        for x, y, d, u in along(main, 21, 3.5 + .55, side, 14 + (side < 0) * 10.5):
            if not q.contains(Point(x, y)) and free(x, y, .3):
                add(proto("mast_7.2", D.mast, 7.2), "light_mast", c, M @ TR(x, y, WALK, d + (180 if side > 0 else 0)))
        for x, y, d, u in along(main, 13, 3.5 + .75, side, 30 + (side < 0) * 6):
            if not q.contains(Point(x, y)) and free(x, y, .55):
                put_tree(s, c, M, x, y, d, r)
        for x, y, d, u in along(main, 7, 3.5 + .5, side, 26):
            if r.random() < .5 and not q.contains(Point(x, y)) and free(x, y, .7):
                fn, kw = r.choice(((P.bench, {}), (P.bin_, dict(m="dvw_trim")), (P.bench, {}), (P.sacks, {}), (P.crate, {}), (P.handcart, {})))
                P.place(fn, c, M, x, y, WALK, d + (180 if side > 0 else 0), **kw)
    for line, off, side, n, st in ((ring, 3.3, -1, "ring", 8), (south, 2.9, -1, "south", 6)):
        q, pts = crossing(n), []
        for x, y, d, u in along(line, 3, off, side, st):
            if (not pts or math.dist(pts[-1], (x, y)) > 22) and not q.contains(Point(x, y)) and free(x, y, .25):
                pts.append((x, y))
        P.line_of_poles(c, pts, M, tx=(2, 7), h=8.2)
    for n, off, side in (("ring", 3.2, 1), ("south", 2.9, 1), ("west", 2.35, 1), ("east", 2.35, -1)):
        q = crossing(n)
        for x, y, d, u in along(t.lines[n], 27, off, side, 12):
            if not q.contains(Point(x, y)) and free(x, y, .3):
                add(proto("mast_6.2", D.mast, 6.2), "light_mast", c, M @ TR(x, y, 0, d + (180 if side > 0 else 0)))
        for x, y, d, u in along(t.lines[n], 11, off, -side, 9):
            if r.random() < .55 and not q.contains(Point(x, y)) and free(x, y, .8):
                fn, kw = r.choice(((P.crate, {}), (P.drum, dict(m="rusty")), (P.dumpster, {}), (P.sacks, {}), (P.bench, {}), (P.handcart, {}), (P.tyres, {}), (P.firewood, {})))
                P.place(fn, c, M, x, y, 0, d + (180 if side < 0 else 0), **kw)
    # covered market lane
    q, mb, line = [], MB(), t.lines["souq"]
    for x, y, d, u in along(line, 3.7, 0, 1, 1.6):
        a = math.radians(d)
        n = Vector((-math.sin(a), math.cos(a), 0))
        o = Vector((x, y, 0))
        for w in (-1, 1):
            p = o + n * w * 2.62
            mb.tube(p, p + Vector((0, 0, 3.7)), .06, "dvw_trim", 8)
        mb.tube(o - n * 2.75 + Vector((0, 0, 3.62)), o + n * 2.75 + Vector((0, 0, 3.62)), .055, "dvw_trim", 8), mb.tube(o - n * 1.5 + Vector((0, 0, 3.55)), o + n * 1.5 + Vector((0, 0, 3.55)), .018, "line_light", 4)
        q.append((o, n, d))
    for w in (-1, 1):
        for (a, na, _), (b, nb, _) in zip(q, q[1:]):
            mb.tube(a + na * w * 2.62 + Vector((0, 0, 3.62)), b + nb * w * 2.62 + Vector((0, 0, 3.62)), .045, "dvw_trim", 6), mb.tube(a + na * w * 1.6 + Vector((0, 0, 3.51)), b + nb * w * 1.6 + Vector((0, 0, 3.51)), .012, "dvw_trim", 5)
    add(mb.mesh("L01_market_frame"), "L01_market_frame", c, M)
    for i, ((a, na, d0), (b, nb, d1)) in enumerate(zip(q, q[1:])):
        o = (a + b) / 2
        if i % 4 != 3:
            m = CLOTH[i % len(CLOTH)]
            add(proto(f"market_cloth_{m}", shade, 3.62, 5.0, m), "market_cloth", c, M @ TR(o.x, o.y, 3.6, (d0 + d1) / 2))
    for i, ((a, na, d0), (b, nb, d1)) in enumerate(zip(q, q[1:])):       # traders on the closed side, walkway kept over 3 m
        o, n = (a + b) / 2, (na + nb).normalized()
        for off, turn in ((1.95, 90), (-1.95, -90)):
            x, y = o.x + n.x * off, o.y + n.y * off
            if (off > 0 or i % 3 == 1) and free(x, y, .95):
                P.place(P.market_table, c, M, x, y, 0, (d0 + d1) / 2 + turn, kind=(i * 3 + (off < 0)) % 4)
                P.place(hanging_lantern, c, M, x - n.x * .35 * (1 if off > 0 else -1), y - n.y * .35 * (1 if off > 0 else -1), 2.45)
    P.string_lights(c, M, [((*(a + na * 1.2 + Vector((0, 0, 3.5))),), (*(b - nb * 1.2 + Vector((0, 0, 3.5))),)) for (a, na, _), (b, nb, _) in zip(q, q[1:])], "L01_market_lights", .12, .62)
    # plaza: old tree in a stone ring, benches, stalls, lights on poles
    x, y = -4, 6.5
    P.place(D.tree_ring, c, M, x, y, WALK), s.tree(M, x, y, "oak", 1, 1.15), used.append((Point(x, y), 3.4))
    poles = [(-20, -3.2), (-20.4, 15.6), (-8.0, 16.4), (3.6, 15.8), (14.8, -4.6), (14.6, 14.2)]
    for px, py in poles:
        P.place(_pole, c, M, px, py, WALK), used.append((Point(px, py), .3))
    h = 4.6 + WALK
    P.string_lights(c, M, [((*poles[a], h), (*poles[b], h)) for a, b in ((0, 1), (0, 2), (4, 3), (4, 2), (5, 4), (5, 0))], "L01_plaza_lights", .75)
    for i, (px, py, d) in enumerate(((-13.6, 12.6, 168), (-9.6, 13.4, 172), (8.6, 12.2, 190), (12.2, 8.6, 262), (12.4, 4.4, 270))):
        if free(px, py, 1.7):
            P.place(P.stall, c, M, px, py, WALK, d, m=CLOTH[i % 4])
    for px, py, d in ((-9.6, 6.6, 90), (-4, .8, 180), (1.7, 6.6, 270), (-16.2, -2.4, 180), (8.4, -3.8, 180)):
        if free(px, py, .8):
            P.place(P.bench, c, M, px, py, WALK, d)
    for i in range(13):                                                  # light posts along the street side
        px = -20.4 + 3.05 * i
        if free(px, -4.75 - .037 * (px + 20.4), .25):
            add(proto("bollard_light", D.bollard), "bollard_light", c, M @ TR(px, -4.75 - .037 * (px + 20.4), WALK))
    for px, py, d in ((-16.6, 8.2, 20), (5.6, 1.4, -70)):
        P.place(P.handcart, c, M, px, py, WALK, d)
    for px, py in ((-18.8, 11.6), (-18.6, 3.4), (10.8, -.6)):
        if free(px, py, 1.2):
            P.place(P.round_table, c, M, px, py, WALK, 0, m="cloth_dark")
    # way signs at the corners, so nobody gets lost
    for px, py, d, txt, w in ((-63.6, -40.4, -90, "PLAZA", 1), (-26.4, -4.6, 0, "PLAZA", 1), (17.9, -5.2, 0, "EXIT", 1), (53.6, -34.0, 0, "EXIT", 1), (-52.6, -34.6, 0, "SCHOOL", 1), (51.0, -37.4, 0, "SCHOOL", -1)):
        if free(px, py, .7):
            D.tag(c, M, px, py, d, txt, w)
    # school yard and police yard
    y0 = TP.YARD.bounds
    for fn, px, py, d in ((P.hoop, 20.5, -67.6, 180), (P.climber, 25.4, -56.4, 20), (P.swing_set, 18.6, -53.8, 0)):
        P.place(fn, c, M, px, py, 0, d)
    s.rect(M, y0[0] + 2, y0[1] + 1, y0[2] - 1, y0[1] + 9.4, "conc")
    mb = MB()
    P.wall_run(mb, [(12.9, -50.6), (13.4, -49.4), (29.4, -49.7), (29.8, -69.0), (13.0, -69.0), (12.9, -64.0)], .9, .3, "dvw_stone", cap="dvw_conc", gaps=[(1, 5.6, 8.4)])
    add(mb.mesh("L01_school_wall"), "L01_school_wall", c, M)
    for px, py, k in ((15.6, -51.8, .6), (28.0, -52.0, .65), (28.2, -61.4, .6)):
        s.tree(M, px, py, "oak", int(px) % 3, k)
    P.place(P.sandbags, c, M, -55.0, -52.6, 0, 96, L=2.4, rows=5)
    # trees round the outside
    lim = TP.LIMIT.buffer(.5)
    for _ in range(240):
        px, py = r.uniform(-114, 114), r.uniform(-69, 69)
        if (abs(px) > 104 or abs(py) > 58) and lim.contains(Point(px, py)) and Point(px, py).distance(t.street) > 2 and not any(z.contains(Point(px, py)) for z in (TP.FUEL, TP.START, TP.YARD)) and free(px, py, 2.0):
            s.tree(M, px, py, r.choice(("oak", "oak", "pine")), r.randrange(3), r.uniform(.6, 1.0))


def hanging_lantern(mb, drop=1.05):
    """Lantern on a cord under the market roof."""
    mb.tube((0, 0, .22), (0, 0, drop), .006, "dvw_trim", 5)
    for z in (0, .19):
        mb.cbox(0, 0, z, .15, .15, .03, "dvw_trim")
    for x in (-.065, .065):
        for y in (-.065, .065):
            mb.box(x - .006, y - .006, .03, x + .006, y + .006, .19, "dvw_trim")
    mb.ball((0, 0, .10), .036, "lantern", 10, 6)


def _pole(mb, h=4.7):
    mb.tube((0, 0, -.1), (0, 0, h), .055, "dvw_trim", 8), mb.cbox(0, 0, -.1, .34, .34, .16, "dvw_conc")


def put_tree(s, c, M, x, y, d, r):
    """Street tree in a steel-edged square."""
    add(proto("tree_square", lambda mb: (mb.box(-.6, -.6, -.1, .6, .6, .03, "dvw_trim", skip="z"), mb.box(-.52, -.52, .03, .52, .52, .036, "soil", skip="z"))), "tree_square", c, M @ TR(x, y, WALK, d))
    s.tree(M, x, y, "oak", r.randrange(3), r.uniform(.48, .62))


def fuel(s, c, M):
    """Fuel station by the way in: black steel canopy, four pumps, small shop."""
    s.road(M, [(-78, -46.5), (-77.6, -56), (-80, -66), (-86, -66.6), (-88.4, -58), (-88.6, -46.8)], 4.6, tracks=False), s.rect(M, -90.4, -65.6, -76.2, -53.4, "conc", "keep")
    T, mb = M @ TR(-83.4, -59.6, 0), MB()
    D.roof(mb, -6.4, -4.4, 6.4, 4.4, 4.7, .55, [((-5.6, y), (5.6, y)) for y in (-3.0, -1.0, 1.0, 3.0)])
    for x in (-3.4, 3.4):
        D.column(mb, x, 0, 4.7, .5, .3, .8)
    D.edge_line(mb, [(-6.4, -4.42, 4.76), (6.4, -4.42, 4.76)], .045), D.edge_line(mb, [(6.42, -4.4, 4.76), (6.42, 4.4, 4.76)], .045)
    add(mb.mesh("L01_fuel_roof"), "L01_fuel_roof", c, T)
    for x in (-1.7, 1.7):
        for y in (-1.9, 1.9):
            P.place(pump, c, T, x * 2.9, y, .012, 0)
    D.words(c, T @ TR(0, -4.40, 0), [("FUEL", .42, -5.0, 4.98)], "fuel_sign")
    for x, y in ((-74.6, -52.4), (-74.6, -56.4), (-92, -52.8)):
        add(proto("bollard_light", D.bollard), "bollard_light", c, M @ TR(x, y))
