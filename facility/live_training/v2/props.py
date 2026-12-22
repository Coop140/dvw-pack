"""Everything that is not a building: fences, poles, signs, yard kit and fixed furniture.

Each function draws one item into a mesh builder, standing on z = 0 with its front facing -y.
place() puts a shared copy of it in the world.
"""
import math
from mathutils import Matrix, Vector
from shapely.geometry import LinearRing, LineString
from shapely.ops import unary_union
from kit import LINES, MB, TR, add, proto, rng, text_mesh


ROUND = {"sacks", "market_table", "drum", "well", "oven", "haystack", "tyres", "keg"}      # drawn with smooth sides


def place(fn, c, M, x, y, z=0, deg=0, s=1.0, name=None, **k):
    key = name or fn.__name__ + "".join(f"_{v}" for v in k.values())
    return add(proto(key, fn, smooth=fn.__name__ in ROUND, **k), key, c, M @ TR(x, y, z, deg, s))


# ---- utilities ---------------------------------------------------------------------------
def pole(mb, h=9.5, tx=False):
    mb.tube((0, 0, -.3), (0, 0, h), .15, "planks_dark", 10, .105)
    mb.box(-1.15, -.16, h - .55, 1.15, -.06, h - .43, "planks_dark")
    for x in (-1.05, -.55, .55, 1.05):
        mb.tube((x, -.11, h - .43), (x, -.11, h - .28), .035, "ship_white", 8)
    for x in (-.7, .7):
        mb.tube((x, -.11, h - .55), (0, -.11, h - 1.25), .018, "galv", 4)
    if tx:
        mb.tube((0, -.42, h - 2.6), (0, -.42, h - 1.65), .27, "steel_grey", 14)
        mb.box(-.06, -.2, h - 2.4, .06, -.1, h - 1.8, "galv")
        for x in (-.13, .13):
            mb.tube((x, -.42, h - 1.65), (x, -.42, h - 1.42), .03, "ship_white", 6)
    mb.box(-.14, -.27, 1.4, .14, -.14, 1.95, "galv"), mb.tube((0, -.17, 1.95), (0, -.13, h - 1), .02, "galv", 5, caps=False)


def lamp(mb, h=6.5, arm=1.4):
    mb.tube((0, 0, -.2), (0, 0, h), .075, "galv", 10, .045), mb.cbox(0, 0, -.02, .34, .34, .05, "galv")
    mb.tube((0, 0, h - .05), (0, -arm, h + .22), .035, "galv", 8), mb.box(-.13, -arm - .5, h + .17, .13, -arm + .06, h + .27, "steel_grey"), mb.box(-.10, -arm - .45, h + .16, .10, -arm, h + .172, "ship_white")


def floodlight(mb, h=9):
    mb.tube((0, 0, -.2), (0, 0, h), .11, "galv", 10, .07), mb.box(-.9, -.05, h - .1, .9, .05, h, "galv")
    for x in (-.7, 0, .7):
        mb.box(x - .22, -.24, h, x + .22, -.05, h + .34, "steel_grey"), mb.face([(x - .19, -.245, h + .03), (x + .19, -.245, h + .03), (x + .19, -.245, h + .31), (x - .19, -.245, h + .31)], "ship_white", (0, -1, 0))


def wire(mb, p, q, sag=.5, r=.011, n=10, m="black"):
    p, q = Vector(p), Vector(q)
    pts = [p.lerp(q, i / n) - Vector((0, 0, sag * 4 * (i / n) * (1 - i / n))) for i in range(n + 1)]
    for a, b in zip(pts, pts[1:]):
        mb.tube(a, b, r, m, 3, caps=False)


def lantern(mb):
    """Old iron wall lantern with a warm bulb. Stands on a wall face that looks towards -y."""
    mb.box(-.05, -.02, -.10, .05, 0, .12, "rusty"), mb.tube((0, 0, .08), (0, -.24, .13), .012, "rusty", 5), mb.tube((0, -.24, .13), (0, -.24, .04), .008, "rusty", 4)
    mb.tube((0, -.24, .04), (0, -.24, .0), .03, "rusty", 8, .095), mb.tube((0, -.24, -.20), (0, -.24, -.22), .075, "rusty", 8)
    for a in range(4):
        x, y = .068 * math.cos(a * math.pi / 2 + .78), -.24 + .068 * math.sin(a * math.pi / 2 + .78)
        mb.tube((x, y, -.20), (x, y, 0), .006, "rusty", 4)
    mb.tube((0, -.24, -.15), (0, -.24, -.05), .028, "lantern", 8)


def string_lights(c, M, spans, name, sag=.45, gap=.8):
    """Wires with small warm bulbs hung between pairs of points."""
    mb = MB()
    for p, q in spans:
        p, q = Vector(p), Vector(q)
        wire(mb, p, q, sag, .008, 12)
        n = max(2, round((q - p).length / gap))
        for i in range(1, n):
            t = i / n
            v = p.lerp(q, t) - Vector((0, 0, sag * 4 * t * (1 - t)))
            mb.tube(v, v - Vector((0, 0, .05)), .012, "black", 5), mb.tube(v - Vector((0, 0, .05)), v - Vector((0, 0, .11)), .022, "lantern", 6)
    add(mb.mesh(name), name, c, M)


def handcart(mb):
    """Two-wheeled wooden market cart resting on its handles."""
    for y in (-.62, .62):
        for i in range(12):
            a, b = 2 * math.pi * i / 12, 2 * math.pi * (i + 1) / 12
            mb.tube((.34 * math.cos(a), y, .36 + .34 * math.sin(a)), (.34 * math.cos(b), y, .36 + .34 * math.sin(b)), .028, "rubber", 5)
            if i % 2 == 0:
                mb.tube((0, y, .36), (.34 * math.cos(a), y, .36 + .34 * math.sin(a)), .012, "planks_grey", 4)
    mb.tube((0, -.66, .36), (0, .66, .36), .025, "rusty", 6)
    mb.box(-.95, -.5, .56, .85, .5, .62, "planks_grey")
    for y in (-.5, .47):
        mb.box(-.95, y, .62, .85, y + .03, .86, "planks"), mb.tube((-.9, y + .015, .58), (-1.75, y + .015, .12), .025, "planks_dark", 5)
    mb.box(.82, -.5, .62, .85, .5, .86, "planks")


def sacks(mb, n=5, seed=0):
    """Grain sacks standing in a row, a second row on top."""
    r = rng("sacks", n, seed)
    low = (n + 1) // 2 + (n > 3)
    rings = ((0, .17), (.05, .235), (.18, .255), (.34, .25), (.46, .20), (.52, .10), (.60, .115))
    for i in range(n):
        top = i >= low
        x, z = (i - low if top else i) * .50 - (low - 1) * .25 + (.25 if top else 0), .50 if top else 0
        mb.M = Matrix.Translation((x, r.uniform(-.05, .05), z)) @ Matrix.Rotation(r.uniform(0, 6), 4, "Z") @ Matrix.Diagonal((1.0, r.uniform(.80, .92), r.uniform(.92, 1.04), 1))
        for (z0, r0), (z1, r1) in zip(rings, rings[1:]):
            mb.tube((0, 0, z0), (0, 0, z1), r0, "canvas_tan", 14, r1, caps=False)
        mb.tube((0, 0, .575), (0, 0, .60), .115, "sand_bag", 14, .10)
    mb.M = None


def line_of_poles(c, pts, M=None, tx=(), h=9.5):
    """Poles along pts with four sagging wires between them."""
    mb = MB()
    M = M or Matrix.Identity(4)
    prev = None
    for i, (x, y) in enumerate(pts):
        a, b = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]
        ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0])) + 90
        place(pole, c, M, x, y, 0, ang, h=h, tx=i in tx)
        T = M @ TR(x, y, 0, ang)
        cur = [T @ Vector((u, -.11, h - .27)) for u in (-1.05, -.55, .55, 1.05)]
        if prev:
            for p, q in zip(prev, cur):
                wire(mb, p, q, .55)
        prev = cur
    add(mb.mesh("power_lines"), "power_lines", c)


# ---- fences and walls --------------------------------------------------------------------
def chain_fence(c, pts, M, h=2.4, barbed=False, gaps=(), name="fence"):
    """Chain-link fence along points; gaps = [(segment, from, to)] in metres are left open."""
    mb, g = MB(), MB()
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        a, b = Vector((*a, 0)), Vector((*b, 0))
        L = (b - a).length
        d = (b - a) / L
        cuts = [(0, L)]
        for s, u, v in gaps:
            if s == i:
                cuts = [r for p, q in cuts for r in ((p, min(q, u)), (max(p, v), q)) if r[1] - r[0] > .1]
        for u, v in cuts:
            n = max(1, round((v - u) / 3))
            for k in range(n + 1):
                p = a + d * (u + (v - u) * k / n)
                end = k in (0, n)
                mb.tube(p - Vector((0, 0, .1)), p + Vector((0, 0, h)), .038 if end else .028, "galv", 6)
                if barbed:
                    s = Vector((-d.y, d.x, 0)) * .3
                    mb.tube(p + Vector((0, 0, h)), p + s + Vector((0, 0, h + .32)), .018, "galv", 4)
            p, q = a + d * u, a + d * v
            mb.tube(p + Vector((0, 0, h - .02)), q + Vector((0, 0, h - .02)), .021, "galv", 6)
            mb.tube(p + Vector((0, 0, .06)), q + Vector((0, 0, .06)), .006, "galv", 3)
            if barbed:
                s = Vector((-d.y, d.x, 0)) * .3
                for f in (.25, .6, 1):
                    mb.tube(p + s * f + Vector((0, 0, h + .32 * f)), q + s * f + Vector((0, 0, h + .32 * f)), .006, "galv", 3, caps=False)
            g.face([tuple(p + Vector((0, 0, .03))), tuple(q + Vector((0, 0, .03))), tuple(q + Vector((0, 0, h))), tuple(p + Vector((0, 0, h)))], "chainlink")
    add(mb.mesh(name + "_posts"), name + "_posts", c, M), add(g.mesh(name + "_mesh"), name + "_mesh", c, M)


def board_fence(c, pts, M, h=1.83, m="fence_wood", picket=False, seed=0, name="board_fence"):
    mb, r = MB(), rng("bf", seed)
    for a, b in zip(pts, pts[1:]):
        a, b = Vector((*a, 0)), Vector((*b, 0))
        L = (b - a).length
        ang = math.degrees(math.atan2((b - a).y, (b - a).x))
        mb.M = TR(a.x, a.y, 0, ang)
        for i in range(int(L / 2.4) + 2):
            x = min(i * 2.4, L)
            mb.cbox(x, .06, -.2, .09, .09, h + .15, m)
        for z in ((.25, h - .3) if not picket else (.25, h - .28)):
            mb.box(0, .02, z, L, .055, z + .09, m)
        st, w = (.147, .14) if not picket else (.15, .085)
        for i in range(int(L / st)):
            x, dz = i * st + .01, r.uniform(-.012, .012)
            mb.box(x, -.02, .05 + dz, x + w, .0, h + dz - (.05 if picket else 0), m)
            if picket:
                mb.face([(x, -.02, h + dz - .05), (x + w, -.02, h + dz - .05), (x + w / 2, -.02, h + dz + .03)], m, (0, -1, 0)), mb.face([(x, 0, h + dz - .05), (x + w, 0, h + dz - .05), (x + w / 2, 0, h + dz + .03)], m, (0, 1, 0))
        mb.M = None
    add(mb.mesh(name), name, c, M)


def wall_run(mb, pts, h, t, m, cap=None, gaps=(), wob=0, seed=0, base=.3, razor=False):
    """Free-standing wall along points, corners mitred. gaps = [(segment, start, end)]. wob = uneven top, like mud walls."""
    pts, r = [Vector((*p, 0)) for p in pts], rng("wall", seed)
    loop = (pts[0] - pts[-1]).length < 1e-6
    runs, run = [], []                                                   # pieces of centre line between the gaps
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        L = (b - a).length
        cuts = sorted((max(0, u), min(L, v)) for q, u, v in gaps if q == i)
        run = run or [a]
        for u, v in cuts:
            run.append(a.lerp(b, u / L)), runs.append(run)
            run = [a.lerp(b, v / L)]
        run.append(b)
    runs.append(run)
    runs = [[p for k, p in enumerate(q) if not k or (p - q[k - 1]).length > .02] for q in runs]
    if loop and gaps and len(runs) > 1:
        runs = [runs[-1] + runs[0][1:]] + runs[1:-1]
    runs = [q for q in runs if len(q) > 1]
    LINES.extend(("wall", None, [tuple(p[:2]) for p in q]) for q in runs)
    if not wob:
        g = unary_union([LineString([p[:2] for p in q]).buffer(t / 2, cap_style="flat", join_style="mitre") if not (loop and len(runs) == 1 and not gaps) else LinearRing([p[:2] for p in q[:-1]]).buffer(t / 2, join_style="mitre") for q in runs])
        if not loop:                                                     # ends reach half a thickness past the last point
            g = unary_union([g] + [LineString([p[:2], (p + (p - q).normalized() * t / 2)[:2]]).buffer(t / 2, cap_style="flat") for p, q in ((pts[0], runs[0][1]), (pts[-1], runs[-1][-2]))])
        mb.slab(g, -base, h, m, cover=not cap)
        if cap:
            mb.slab(g.buffer(t * .125, join_style="mitre"), h, h + .07, cap, under=g)
    else:
        for q in runs:
            fine = [q[0]]
            for a, b in zip(q, q[1:]):
                n = max(1, round((b - a).length / 1.6))
                fine += [a.lerp(b, k / n) for k in range(1, n + 1)]
            ring, row = (q[0] - q[-1]).length < 1e-6, []
            for k, p in enumerate(fine):
                d0 = p - fine[k - 1] if k else (p - fine[-2] if ring else fine[1] - p)
                d1 = fine[k + 1] - p if k + 1 < len(fine) else (fine[1] - p if ring else p - fine[-2])
                n0, n1 = Vector((-d0.y, d0.x, 0)).normalized(), Vector((-d1.y, d1.x, 0)).normalized()
                s = (n0 + n1).normalized()
                s = s * min(2.5, 1 / max(.3, s.dot(n0))) * t / 2
                z = row[0][2] if ring and k == len(fine) - 1 else h + r.uniform(-wob, wob)
                row.append((p, s, z))
            up, dn = (lambda p, s, z: tuple(p + s * .82 + Vector((0, 0, z)))), (lambda p, s, z: tuple(p + s - Vector((0, 0, base))))
            for (p, s, z), (q_, s1, z1) in zip(row, row[1:]):
                mb.face([dn(p, -s, z), dn(q_, -s1, z1), up(q_, -s1, z1), up(p, -s, z)], m, -s), mb.face([dn(p, s, z), dn(q_, s1, z1), up(q_, s1, z1), up(p, s, z)], m, s), mb.face([up(p, -s, z), up(q_, -s1, z1), up(q_, s1, z1), up(p, s, z)], m, (0, 0, 1))
            if not ring:
                for (p, s, z), o in ((row[0], row[0][0] - row[1][0]), (row[-1], row[-1][0] - row[-2][0])):
                    mb.face([dn(p, -s, z), dn(p, s, z), up(p, s, z), up(p, -s, z)], m, o)
    if razor:
        for q_ in runs:
            for a, b in zip(q_, q_[1:]):
                d = (b - a).normalized()
                p, q, s = a + d * .2, b - d * .2, Vector((-d.y, d.x, 0))
                N = max(2, round((q - p).length / 3))
                for k in range(N + 1):
                    o = p.lerp(q, k / N)
                    mb.tube(o + Vector((0, 0, h)), o + Vector((0, 0, h + .55)), .015, "galv", 4)
                turns, R, pr = max(3, round((q - p).length / .32)), .24, None
                for k in range(turns * 7 + 1):
                    an = 2 * math.pi * k / 7
                    o = p.lerp(q, k / (turns * 7)) + s * math.cos(an) * R + Vector((0, 0, h + .34 + math.sin(an) * R))
                    if pr:
                        mb.tube(pr, o, .0055, "galv", 3, caps=False)
                    pr = o


# ---- signs and gates ---------------------------------------------------------------------
def sign_panel(c, M, x, y, deg, lines, w=2.4, h=1.2, z=1.1, back="sign_black", band=None, posts=True, key=""):
    """Flat panel on two posts. lines = [(text, size, height above the panel's bottom, colour)]"""
    mb = MB()
    mb.box(-w / 2, -.02, z, w / 2, .02, z + h, back)
    if band:
        mb.box(-w / 2, -.024, z, w / 2, -.02, z + band[1], band[0])
    for x0 in ((-w / 2 + .18, w / 2 - .18) if posts else ()):
        mb.box(x0 - .035, .02, -.2, x0 + .035, .09, z + h - .06, "galv")
    nm = f"sign_{key}"
    T = M @ TR(x, y, 0, deg)
    add(mb.mesh(nm), nm, c, T)
    for i, (t, sz, hh, col) in enumerate(lines):
        add(text_mesh(f"{nm}_text{i}", t, sz, col), f"{nm}_text{i}", c, T @ TR(0, -.026, z + hh))


def lane_gate(c, M, x, y, deg, lane, title, exit_=False, w=5.6):
    """Steel portal over the lane road with its sign, a raised barrier arm and block footings."""
    col, sg, word = ("paint_red", "sign_red", "EXIT") if exit_ else ("paint_green", "sign_green", "ENTRY")
    T = M @ TR(x, y, 0, deg)

    def frame(mb):
        for s in (-1, 1):
            u = s * w / 2
            mb.box(u - .09, -.09, 0, u + .09, .09, 4.9, col), mb.cbox(u, 0, -.3, .7, .7, .62, "concrete")
            mb.box(u - .10, -.10, .32, u + .10, .10, 1.0, "paint_yellow"), mb.box(u - .102, -.102, .5, u + .102, .102, .68, "sign_black"), mb.box(u - .102, -.102, .84, u + .102, .102, .92, "sign_black")
            mb.tube((u, 0, 4.1), (u - s * .8, 0, 4.82), .045, col, 6)
        mb.box(-w / 2, -.08, 4.74, w / 2, .08, 4.9, col), mb.box(-w / 2, -.05, 4.02, w / 2, .05, 4.12, col)
        mb.box(-2.2, -.14, 3.95, 2.2, -.09, 4.95, "sign_black"), mb.box(-2.2, -.146, 3.95, -1.02, -.14, 4.95, sg)
        mb.box(-2.2, .09, 3.95, 2.2, .14, 4.95, "sign_red" if exit_ else "sign_black")
        u = w / 2 + .75
        mb.cbox(u, 0, 0, .42, .36, 1.05, "paint_yellow")
        a = math.radians(83)
        for i in range(7):
            p, q = i * .72, (i + 1) * .72
            mb.tube((u - p * math.cos(a), -.22, 1.0 + p * math.sin(a)), (u - q * math.cos(a), -.22, 1.0 + q * math.sin(a)), .045, "paint_red" if i % 2 else "ship_white", 8)
    add(proto(f"lane_gate_{word.lower()}", frame), f"L{lane:02d}_gate_{word.lower()}", c, T)
    n = f"gate_L{lane:02d}_{word}"
    size = min(.36, 3.0 / (len(title) * .68))
    for t, sz, u, z in ((word, .27, -1.61, 4.45), (f"LANE {lane}", .30, .62, 4.68), (title.upper(), size, .62, 4.24)):
        add(text_mesh(f"{n}_{t[:9]}", t, sz, "sign_white"), f"{n}_text", c, T @ TR(u, -.15, z))
    for t, sz, z in ((("NO ENTRY", .36, 4.62), ("EXIT ONLY", .22, 4.18)) if exit_ else ((f"LANE {lane}", .30, 4.62), ("KEEP CLEAR", .22, 4.20))):
        add(text_mesh(f"{n}_back_{t[:5]}", t, sz, "sign_white"), f"{n}_text", c, T @ TR(0, .15, z, 180))


def shelter(mb, w=6, d=3.4):
    """Open briefing shelter: steel posts, sheet roof, benches and a board."""
    mb.box(-w / 2 - .3, -d / 2 - .3, -.25, w / 2 + .3, d / 2 + .3, .06, "concrete")
    for x in (-w / 2 + .1, 0, w / 2 - .1):
        for y, h in ((-d / 2 + .1, 2.75), (d / 2 - .1, 2.4)):
            mb.box(x - .05, y - .05, .06, x + .05, y + .05, h, "steel_grey")
        mb.tube((x, -d / 2 - .3, 2.82), (x, d / 2 + .3, 2.38), .05, "steel_grey", 4)
    mb.face([(-w / 2 - .3, -d / 2 - .4, 2.94), (w / 2 + .3, -d / 2 - .4, 2.94), (w / 2 + .3, d / 2 + .4, 2.46), (-w / 2 - .3, d / 2 + .4, 2.46)], "clad_green", (0, 0, 1))
    mb.face([(-w / 2 - .3, -d / 2 - .4, 2.90), (w / 2 + .3, -d / 2 - .4, 2.90), (w / 2 + .3, d / 2 + .4, 2.42), (-w / 2 - .3, d / 2 + .4, 2.42)], "zinc", (0, 0, -1))
    mb.box(-w / 2 + .1, d / 2 - .13, .5, w / 2 - .1, d / 2 - .09, 2.1, "plywood")
    mb.box(-.95, d / 2 - .17, 1.0, .95, d / 2 - .13, 2.0, "ship_white")
    for y in (-.75, .55):
        for x0, x1 in ((-w / 2 + .5, -.35), (.35, w / 2 - .5)):
            mb.box(x0, y - .16, .46, x1, y + .16, .52, "planks")
            for x in (x0 + .2, x1 - .2):
                mb.box(x - .04, y - .14, .06, x + .04, y + .14, .46, "steel_grey")


# ---- yard kit ----------------------------------------------------------------------------
def container(mb, L=6.06, m="paint_blue"):
    W, H = 2.44, 2.59
    mb.box(-L / 2, -W / 2, 0, L / 2, W / 2, .16, m)
    for x in (-L / 2 + .07, L / 2 - .07):
        for y in (-W / 2 + .07, W / 2 - .07):
            mb.cbox(x, y, 0, .14, .14, H, m)
    for y in (-W / 2 + .05, W / 2 - .05):
        mb.box(-L / 2, y - .05, H - .1, L / 2, y + .05, H, m)
    n = round((L - .28) / .28)
    st = (L - .28) / n
    for s in (-1, 1):
        y0, y1 = s * (W / 2 - .02), s * (W / 2 - .056)
        for i in range(n):
            x = -L / 2 + .14 + i * st
            pts = [(x, y0), (x + st * .28, y0), (x + st * .5, y1), (x + st * .78, y1), (x + st, y0)]
            for p, q in zip(pts, pts[1:]):
                mb.face([(*p, .16), (*q, .16), (*q, H - .1), (*p, H - .1)], m, (0, s, 0))
    mb.box(-L / 2 + .05, -W / 2 + .05, H - .06, L / 2 - .05, W / 2 - .05, H - .02, m)
    mb.box(-L / 2 + .02, -W / 2 + .1, .16, -L / 2 + .08, W / 2 - .1, H - .1, m)
    for y in (-W / 4, W / 4):
        mb.box(L / 2 - .08, y - W / 4 + .1, .16, L / 2 - .02, y + W / 4 - .02, H - .1, m)
        for d in (-.28, .22):
            mb.tube((L / 2 + .005, y + d, .1), (L / 2 + .005, y + d, H - .05), .019, "galv", 6), mb.box(L / 2 - .01, y + d - .02, 1.0, L / 2 + .03, y + d + .26, 1.05, "galv")


def trailer(mb, L=12.2):
    """Box semi-trailer backed to a dock, doors at y = 0 end, floor 1.2 m up."""
    mb.box(-1.27, -L, 1.15, 1.27, 0, 1.25, "steel_grey"), mb.box(-1.28, -L, 1.25, 1.28, -.02, 3.95, "clad_white"), mb.box(-1.30, -L - .02, 3.9, 1.30, 0, 3.98, "alu")
    for x in (-1.24, 1.24):
        for y in (-L + .06, -.08):
            mb.box(x - .05, y - .05, 1.25, x + .05, y + .05, 3.95, "alu")
    for x in (-.45, .45):
        mb.box(x - .06, -L + .5, .9, x + .06, -.5, 1.15, "steel_grey")
    for y in (-1.6, -2.9):
        mb.tube((-1.05, y, .52), (1.05, y, .52), .07, "steel_grey", 6)
        for x in (-1.22, -.90, .62, .94):
            mb.tube((x, y, .52), (x + .28, y, .52), .52, "rubber", 18), mb.tube((x - .005, y, .52), (x + .285, y, .52), .27, "alu", 12)
    for x in (-.8, .8):
        mb.box(x - .06, -L + 2.4, 0, x + .06, -L + 2.55, 1.15, "steel_grey"), mb.cbox(x, -L + 2.47, 0, .3, .3, .05, "steel_grey")
    mb.box(-1.2, -.35, .5, 1.2, -.28, .62, "paint_red")


def forklift(mb):
    mb.box(-.55, -.9, .28, .55, .95, .95, "paint_yellow"), mb.box(-.52, .45, .3, .52, 1.15, 1.15, "steel_grey"), mb.box(-.25, -.05, .95, .25, .42, 1.12, "rubber"), mb.box(-.25, .38, 1.1, .25, .5, 1.6, "rubber")
    for x in (-.5, .5):
        for y in (-.62, .72):
            mb.tube((x, y, .95), (x, y * .8, 2.15), .03, "trim_dark", 6)
        mb.tube((x - .1, -.65, .30), (x + .1, -.65, .30), .30, "rubber", 14), mb.tube((x - .08, .8, .25), (x + .08, .8, .25), .25, "rubber", 14)
        mb.box(x * .7 - .05, -1.05, .05, x * .7 + .05, -.92, 2.15, "steel_grey"), mb.box(x * .55 - .05, -2.1, .06, x * .55 + .05, -1.05, .10, "steel_grey")
    mb.box(-.52, -.55, 2.13, .52, .62, 2.18, "trim_dark"), mb.box(-.45, -1.1, .5, .45, -1.04, 1.2, "steel_grey"), mb.tube((0, -.45, 1.0), (0, -.3, 1.35), .02, "trim_dark", 5), mb.tube((-.0, -.29, 1.36), (.0, -.27, 1.38), .17, "trim_dark", 12)


def pallet(mb, load=0, m="canvas_tan"):
    for y in (-.38, 0, .38):
        mb.box(-.6, y - .05, 0, .6, y + .05, .11, "planks")
    for i in range(6):
        x = -.6 + i * .22
        mb.box(x, -.5, .11, x + .1, .5, .13, "planks")
    r = rng("pal", load, m)
    for k in range(load):
        z = .13 + k * .36
        for i in range(3):
            for j in range(2):
                a, b = -.58 + i * .39, -.47 + j * .47
                e = r.uniform(0, .012)
                mb.box(a + e, b + e, z, a + .38 - e, b + .46 - e, z + .355, m)


def drum(mb, m="paint_blue"):
    mb.tube((0, 0, 0), (0, 0, .88), .285, m, 20)
    for z in (.01, .29, .58, .86):
        mb.tube((0, 0, z), (0, 0, z + .02), .298, m, 20)


def ibc(mb):
    mb.box(-.5, -.6, 0, .5, .6, .14, "steel_grey"), mb.box(-.47, -.57, .14, .47, .57, 1.12, "ship_white")
    for x in (-.5, -.25, 0, .25, .5):
        for y in (-.6, .6):
            mb.tube((x, y, .1), (x, y, 1.16), .01, "galv", 4)
    for z in (.35, .75, 1.15):
        for a, b in (((-.5, -.6), (.5, -.6)), ((.5, -.6), (.5, .6)), ((.5, .6), (-.5, .6)), ((-.5, .6), (-.5, -.6))):
            mb.tube((*a, z), (*b, z), .01, "galv", 4)


def dumpster(mb, m="paint_green"):
    mb.profile([(-.75, .12), (.75, .12), (.85, 1.05), (.75, 1.45), (-.75, 1.15), (-.85, 1.05)], -.95, .95, m)
    for x in (-.95, -.32, .32, .95):
        mb.box(x - .03, -.88, .2, x + .03, -.80, 1.05, m)
    for x in (-.48, .48):
        mb.face([(x - .46, -.80, 1.18), (x + .46, -.80, 1.18), (x + .46, .78, 1.50), (x - .46, .78, 1.50)], "rubber", (0, 0, 1))
    for x in (-.8, .8):
        for y in (-.6, .6):
            mb.tube((x - .03, y, .07), (x + .03, y, .07), .07, "rubber", 8)


def bin_(mb, m="paint_green"):
    mb.profile([(-.26, .08), (.24, .08), (.31, 1.0), (-.31, 1.0)], -.26, .26, m), mb.box(-.29, -.34, 1.0, .29, .33, 1.06, m)
    for x in (-.25, .25):
        mb.tube((x - .03, .24, .1), (x + .03, .24, .1), .1, "rubber", 10)


def jersey(mb, L=3.0):
    mb.profile([(-.30, 0), (.30, 0), (.30, .08), (.17, .28), (.09, .82), (-.09, .82), (-.17, .28), (-.30, .08)], -L / 2, L / 2, "concrete")


def block(mb):
    mb.cbox(0, 0, 0, 1.6, .8, .8, "concrete")
    for x in (-.4, .4):
        mb.cbox(x, 0, .8, .18, .18, .06, "concrete")


def hesco(mb, n=4):
    for i in range(n):
        x = (i - n / 2) * 1.08
        mb.box(x + .02, -.52, 0, x + 1.05, .52, 1.32, "canvas_tan", top="dirt")
        for k in range(8):
            u = x + .02 + k * .147
            mb.tube((u, -.53, 0), (u, -.53, 1.35), .004, "galv", 3, caps=False)
        for z in (.2, .5, .8, 1.1, 1.34):
            mb.tube((x + .02, -.53, z), (x + 1.05, -.53, z), .004, "galv", 3, caps=False)


def sandbags(mb, L=3.0, rows=6):
    r = rng("bags", L, rows)
    for k in range(rows):
        n = int(L / .46)
        for i in range(n):
            x = -L / 2 + (i + .5 * (k % 2)) * .46 + .23
            for y in (-.15, .15):
                a, b, h = .225, .15, .115
                z = k * .105
                e = r.uniform(-.015, .015)
                ring = [(x + a * math.cos(t) * (abs(math.cos(t)) ** -.35 if abs(math.cos(t)) > .05 else 1), y + e + b * math.sin(t)) for t in [i2 * math.pi / 5 for i2 in range(10)]]
                mb.prism(ring, z + .02, z + h, "sand_bag")


def ac_unit(mb):
    mb.box(-.42, -.16, 0, .42, .16, .56, "ship_white"), mb.tube((-.12, -.161, .28), (-.12, -.185, .28), .22, "trim_dark", 18), mb.tube((-.12, -.18, .28), (-.12, -.19, .28), .06, "ship_white", 10)
    for x in (-.3, .3):
        mb.box(x - .02, -.1, -.1, x + .02, .3, -.06, "galv")
    mb.tube((.35, .16, .15), (.35, .3, .1), .02, "ship_white", 5)


def roof_plant(mb):
    mb.cbox(0, 0, .25, 2.2, 1.3, 1.25, "galv")
    for x in (-.55, .55):
        mb.tube((x, 0, 1.5), (x, 0, 1.62), .42, "trim_dark", 18)
    for i in range(14):
        mb.box(-1.05 + i * .155, -.67, .4, -1.05 + i * .155 + .05, -.65, 1.35, "steel_grey")
    for x in (-.9, .9):
        mb.cbox(x, 0, 0, .12, 1.5, .25, "steel_grey")


def dish(mb):
    mb.tube((0, 0, 0), (0, 0, .7), .025, "galv", 6)
    n, R = 16, .45
    f = Vector((0, -math.cos(.6), math.sin(.6)))
    o = Vector((0, 0, .75))
    u = Vector((1, 0, 0))
    w = f.cross(u)
    P = lambda r, a: tuple(o + (u * math.cos(a) + w * math.sin(a)) * r + f * (r * r * .55))
    for i in range(n):
        a, b = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        for r0, r1 in ((0, .22), (.22, R)):
            q = [P(r0, a), P(r1, a), P(r1, b), P(r0, b)] if r0 else [P(0, a), P(r1, a), P(r1, b)]
            mb.face(q, "ship_white", f), mb.face(q, "alu", -f)
    mb.tube(tuple(o + w * R * .9 + f * .1), tuple(o + f * .5), .01, "galv", 4), mb.tube(tuple(o + f * .5), tuple(o + f * .42), .03, "trim_dark", 6)


def tank(mb, m="rubber", stand=1.0):
    for x in (-.45, .45):
        for y in (-.45, .45):
            mb.box(x - .035, y - .035, 0, x + .035, y + .035, stand, "steel_grey")
    mb.box(-.6, -.6, stand, .6, .6, stand + .06, "steel_grey")
    z = stand + .06
    for i in range(5):
        mb.tube((0, 0, z + i * .22), (0, 0, z + i * .22 + .19), .55, m, 20), mb.tube((0, 0, z + i * .22 + .17), (0, 0, z + i * .22 + .23), .53, m, 20)
    mb.tube((0, 0, z + 1.1), (0, 0, z + 1.32), .55, m, 20, .20), mb.tube((0, 0, z + 1.32), (0, 0, z + 1.40), .22, m, 14)


def bench(mb):
    for x in (-.6, .6):
        mb.box(x - .05, -.22, 0, x + .05, .2, .42, "concrete_new")
    for y in (-.16, 0, .16):
        mb.box(-.8, y - .06, .42, .8, y + .06, .47, "planks")
    for z in (.62, .78):
        mb.box(-.8, .22, z, .8, .26, z + .1, "planks")
    for x in (-.6, .6):
        mb.box(x - .02, .2, .3, x + .02, .24, .9, "trim_dark")


def picnic(mb):
    for i in range(5):
        mb.box(-.9, -.37 + i * .15, .72, .9, -.24 + i * .15, .76, "planks")
    for s in (-1, 1):
        for y in (.62, .76):
            mb.box(-.9, s * y - .06, .43, .9, s * y + .06, .47, "planks")
        mb.tube((s * .65, -.7, 0), (s * .65, .1, .72), .035, "planks", 4), mb.tube((s * .65, .7, 0), (s * .65, -.1, .72), .035, "planks", 4), mb.box(s * .65 - .03, -.8, .37, s * .65 + .03, .8, .43, "planks")


def clothesline(mb, L=6):
    r = rng("cl")
    for x in (-L / 2, L / 2):
        mb.tube((x, 0, 0), (x, 0, 2.1), .035, "rusty", 6), mb.box(x - .02, -.7, 2.05, x + .02, .7, 2.1, "rusty")
    for y in (-.55, 0, .55):
        mb.tube((-L / 2, y, 2.08), (L / 2, y, 2.05), .004, "ship_white", 3)
        x = -L / 2 + .3
        while x < L / 2 - 1.2:
            w, h = r.uniform(.5, 1.3), r.uniform(.6, 1.35)
            if r.random() < .7:
                n = 5
                for i in range(n):
                    a, b = x + w * i / n, x + w * (i + 1) / n
                    mb.face([(a, y + .03 * (i % 2), 2.05 - h), (b, y + .03 * ((i + 1) % 2), 2.05 - h), (b, y, 2.06), (a, y, 2.06)], m := r.choice(["cloth_white", "cloth_blue", "cloth_red", "canvas_tan"]) if i == 0 else m, (0, -1, 0))
            x += w + .2


def swing_set(mb):
    for x in (-1.9, 1.9):
        for y in (-.9, .9):
            mb.tube((x, y, 0), (x, 0, 2.2), .035, "paint_blue", 8)
    mb.tube((-2.0, 0, 2.2), (2.0, 0, 2.2), .04, "paint_yellow", 8)
    for x in (-.95, .95):
        for d in (-.22, .22):
            mb.tube((x + d, 0, 2.2), (x + d, 0, .5), .008, "galv", 4)
        mb.box(x - .24, -.09, .46, x + .24, .09, .5, "rubber")


def climber(mb):
    """Playground platform with steps and a slide."""
    for x in (-.6, .6):
        for y in (-.6, .6):
            mb.box(x - .05, y - .05, 0, x + .05, y + .05, 2.6, "paint_red")
    mb.box(-.65, -.65, 1.15, .65, .65, 1.22, "planks")
    for i in range(6):
        mb.box(-.4, .65 + (5 - i) * .22, i * .2, .4, .65 + (6 - i) * .22, i * .2 + .2, "planks")
    mb.face([(-.3, -.65, 1.22), (.3, -.65, 1.22), (.3, -2.7, .25), (-.3, -2.7, .25)], "alu", (0, 0, 1))
    for x in (-.3, .3):
        mb.face([(x, -.65, 1.22), (x, -2.7, .25), (x, -2.7, .42), (x, -.65, 1.45)], "paint_blue", (x, 0, 0)), mb.face([(x, -.65, 1.22), (x, -2.7, .25), (x, -2.7, .42), (x, -.65, 1.45)], "paint_blue", (-x, 0, 0))
    mb.face([(-.75, -.75, 2.6), (.75, -.75, 2.6), (.75, 0, 3.1), (-.75, 0, 3.1)], "paint_blue", (0, -1, 1)), mb.face([(-.75, .75, 2.6), (.75, .75, 2.6), (.75, 0, 3.1), (-.75, 0, 3.1)], "paint_blue", (0, 1, 1))


def lockups(mb, n=6):
    """Row of single metal garages."""
    cols = ["paint_green", "rusty", "steel_grey", "paint_blue", "rusty", "paint_green", "steel_grey"]
    for i in range(n):
        x = (i - n / 2) * 3.05
        mb.box(x, 0, 0, x + 3.0, 5.6, 2.25, cols[i % 7])
        mb.face([(x - .05, -.08, 2.35), (x + 3.05, -.08, 2.35), (x + 3.05, 5.7, 2.27), (x - .05, 5.7, 2.27)], "zinc", (0, 0, 1))
        for s in (0, 1):
            a = x + .15 + s * 1.36
            mb.box(a, -.04, .08, a + 1.33, 0, 2.1, cols[(i * 3 + 1) % 7])
            for u in (a + .05, a + 1.24):
                mb.box(u, -.06, .08, u + .05, -.04, 2.1, cols[(i * 3 + 1) % 7])
        mb.box(x + 1.42, -.08, .95, x + 1.58, -.04, 1.15, "trim_dark")


def kiosk(mb):
    """Small transformer house."""
    mb.box(-1.6, -1.3, -.3, 1.6, 1.3, 2.6, "brick_red"), mb.box(-1.75, -1.45, 2.6, 1.75, 1.45, 2.75, "concrete_new")
    for x in (-.85, .15):
        mb.box(x, -1.34, .1, x + .72, -1.3, 2.1, "steel_grey")
        for k in range(6):
            mb.box(x + .1, -1.36, 1.35 + k * .1, x + .62, -1.34, 1.39 + k * .1, "steel_grey")
    mb.box(-.6, -1.35, 1.0, -.3, -1.34, 1.26, "paint_yellow")


def mailbox(mb):
    mb.box(-.05, -.05, -.2, .05, .05, 1.05, "planks"), mb.box(-.09, -.27, 1.05, .09, .25, 1.18, "steel_grey"), mb.tube((0, -.27, 1.18), (0, .25, 1.18), .09, "steel_grey", 12), mb.box(.09, -.05, 1.1, .1, .1, 1.3, "paint_red")


def hydrant(mb):
    mb.tube((0, 0, 0), (0, 0, .6), .10, "paint_red", 12), mb.tube((0, 0, .6), (0, 0, .74), .13, "paint_red", 12, .05), mb.tube((-.2, 0, .45), (.2, 0, .45), .05, "paint_red", 8), mb.tube((0, 0, 0), (0, 0, .05), .16, "paint_red", 12)


def hoop(mb):
    mb.tube((0, 0, -.2), (0, 0, 3.0), .05, "steel_grey", 8), mb.tube((0, 0, 3.0), (0, -.7, 3.3), .04, "steel_grey", 6), mb.box(-.9, -.76, 2.9, .9, -.72, 3.95, "ship_white"), mb.box(-.3, -.77, 3.1, .3, -.76, 3.5, "paint_red")
    for i in range(12):
        a, b = 2 * math.pi * i / 12, 2 * math.pi * (i + 1) / 12
        mb.tube((.23 * math.cos(a), -1.05 + .23 * math.sin(a), 3.05), (.23 * math.cos(b), -1.05 + .23 * math.sin(b), 3.05), .012, "paint_orange", 4)


def garden_shed(mb, m="siding_red"):
    mb.box(-1.5, -1.2, 0, 1.5, 1.2, 2.0, m)
    for s in (-1, 1):
        mb.face([(-1.65, s * 1.4, 1.92), (1.65, s * 1.4, 1.92), (1.65, 0, 2.85), (-1.65, 0, 2.85)], "shingle_grey", (0, s, 1)), mb.face([(-1.65, s * 1.4, 1.86), (1.65, s * 1.4, 1.86), (1.65, 0, 2.79), (-1.65, 0, 2.79)], "trim_white", (0, -s, -1))
    for x, s in ((-1.5, -1), (1.5, 1)):
        mb.face([(x, -1.2, 2.0), (x, 1.2, 2.0), (x, 0, 2.8)], m, (s, 0, 0))
    mb.box(-.65, -1.24, .1, .65, -1.2, 1.85, "trim_white")
    for a, b in ((-.6, -.03), (.03, .6)):
        mb.box(a, -1.27, .15, b, -1.24, 1.8, m)


def patio(mb):
    mb.tube((0, 0, .70), (0, 0, .73), .55, "dvw_trim", 20), mb.tube((0, 0, 0), (0, 0, 2.4), .02, "alu", 6)
    for i in range(8):
        a, b = 2 * math.pi * i / 8, 2 * math.pi * (i + 1) / 8
        p, q = (1.3 * math.cos(a), 1.3 * math.sin(a), 2.15), (1.3 * math.cos(b), 1.3 * math.sin(b), 2.15)
        m = "canvas_green"
        mb.face([p, q, (0, 0, 2.5)], m, (0, 0, 1)), mb.face([p, q, (0, 0, 2.48)], m, (0, 0, -1))
    for i in range(4):
        a = math.pi / 4 + i * math.pi / 2
        x, y = .95 * math.cos(a), .95 * math.sin(a)
        mb.cbox(x, y, .40, .42, .42, .04, "dvw_trim"), mb.box(x * 1.2 - .2 * abs(math.sin(a)) - .02, y * 1.2 - .2 * abs(math.cos(a)) - .02, .42, x * 1.2 + .2 * abs(math.sin(a)) + .02, y * 1.2 + .2 * abs(math.cos(a)) + .02, .85, "dvw_trim")
        for u in (-.18, .18):
            for v in (-.18, .18):
                mb.box(x + u - .015, y + v - .015, 0, x + u + .015, y + v + .015, .4, "dvw_trim")


def propane(mb):
    mb.tube((-.9, 0, .75), (.9, 0, .75), .42, "ship_white", 18), mb.tube((-.9, 0, .75), (-1.12, 0, .75), .42, "ship_white", 18, .15), mb.tube((.9, 0, .75), (1.12, 0, .75), .42, "ship_white", 18, .15), mb.tube((0, 0, 1.15), (0, 0, 1.32), .1, "steel_grey", 10)
    for x in (-.6, .6):
        mb.box(x - .08, -.35, 0, x + .08, .35, .42, "concrete")


def stall(mb, m="cloth_red"):
    """Market stall with a sagging cloth roof."""
    for x in (-1.4, 1.4):
        mb.tube((x, -1.0, 0), (x, -1.0, 2.15), .035, "planks", 5), mb.tube((x, 1.0, 0), (x, 1.0, 2.45), .035, "planks", 5)
    n = 6
    for i in range(n):
        x0, x1 = -1.6 + 3.2 * i / n, -1.6 + 3.2 * (i + 1) / n
        d = lambda x: -.16 * (1 - (x / 1.6) ** 2)
        for s in (1, -1):
            mb.face([(x0, -1.25, 2.1 + d(x0)), (x1, -1.25, 2.1 + d(x1)), (x1, 1.1, 2.5 + d(x1)), (x0, 1.1, 2.5 + d(x0))], m, (0, 0, s))
    mb.box(-1.3, -.8, .72, 1.3, .1, .77, "planks")
    for x in (-1.2, 1.2):
        for y in (-.75, .05):
            mb.box(x - .03, y - .03, 0, x + .03, y + .03, .72, "planks")
    r = rng("stall", m)
    for i in range(5):
        x = -1.05 + i * .5
        mb.box(x, -.7, .77, x + .42, -.1, .95, "planks_grey"), mb.box(x + .03, -.67, .93, x + .39, -.13, 1.0, r.choice(["paint_orange", "leaf_light", "paint_red", "canvas_tan", "paint_yellow"]))


def market_table(mb, kind=0, L=2.5):
    """Trader's table for the covered market: boxes of fruit, open sacks, cloth rolls or metal pots."""
    r = rng("market", kind)
    for x in (-L / 2 + .08, L / 2 - .08):
        for y in (-.34, .34):
            mb.box(x - .035, y - .035, 0, x + .035, y + .035, .74, "timber")
    mb.box(-L / 2, -.40, .74, L / 2, .40, .785, "planks"), mb.box(-L / 2, -.42, .60, L / 2, -.38, .74, "timber")
    if kind == 0:
        for i in range(4):                                       # boxes tipped towards the walkway
            x, w = -L / 2 + .06 + i * (L - .12) / 4, (L - .12) / 4 - .05
            m = r.choice(("fruit_red", "fruit_green", "fruit_gold", "fruit_brown"))
            mb.M = TR(x + w / 2, 0, .80) @ Matrix.Rotation(math.radians(13), 4, "X")
            mb.box(-w / 2, -.34, 0, w / 2, .34, .05, "planks_grey"), mb.box(-w / 2, -.36, 0, w / 2, -.34, .15, "planks_grey"), mb.box(-w / 2, .34, 0, w / 2, .36, .15, "planks_grey")
            for s in (-1, 1):
                mb.box(min(s * w / 2, s * (w / 2 - .02)), -.34, .05, max(s * w / 2, s * (w / 2 - .02)), .34, .15, "planks_grey")
            for a in range(5):
                for b in range(6):
                    mb.ball((-w / 2 + .06 + a * (w - .12) / 4, -.28 + b * .112, .115 + r.uniform(-.012, .018)), .052, m, 6, 4)
            mb.M = None
    elif kind == 1:
        for i in range(5):
            x = -L / 2 + .27 + i * (L - .54) / 4
            mb.tube((x, 0, .785), (x, 0, 1.02), .19, "canvas_tan", 14, .215, caps=False), mb.tube((x, 0, 1.0), (x, 0, 1.12), .205, r.choice(("fruit_gold", "fruit_brown", "fruit_red", "canvas_tan")), 14, .03)
    elif kind == 2:
        for row, n in enumerate((7, 6, 4)):                      # rolls of cloth lying across the table
            for i in range(n):
                x, z = -L / 2 + .24 + (i + row * .5) * .30, .785 + .085 + row * .15
                mb.tube((x, -.44, z), (x, .40, z), .084, r.choice(("cloth_blue", "cloth_red", "canvas_tan", "canvas_green", "cloth_dark")), 12)
    else:
        for i in range(6):
            x, y, k = -L / 2 + .22 + i * (L - .44) / 5, r.uniform(-.14, .14), r.uniform(.10, .17)
            mb.tube((x, y, .785), (x, y, .785 + k * 1.5), k * .8, r.choice(("brass", "rusty", "steel_grey")), 14, k), mb.tube((x, y, .785 + k * 1.5), (x, y, .785 + k * 1.5 + .02), k * 1.1, "steel_grey", 14)
    for i, x in enumerate((-L / 2 + .35, 0, L / 2 - .4)):         # stock under the table
        if r.random() < .75:
            mb.box(x - .24, -.24, 0, x + .24, .24, r.choice((.24, .36, .48)), "planks_grey")


def crate(mb, s=.9):
    mb.box(-s / 2, -s / 2, 0, s / 2, s / 2, s, "planks_grey")
    for a in (-1, 1):
        for z in (0, s - .1):
            mb.box(-s / 2 - .02, a * s / 2 - (.02 if a < 0 else 0), z, s / 2 + .02, a * s / 2 + (.02 if a > 0 else 0), z + .1, "planks")
            mb.box(a * s / 2 - (.02 if a < 0 else 0), -s / 2, z, a * s / 2 + (.02 if a > 0 else 0), s / 2, z + .1, "planks")
        for b in (-1, 1):
            mb.box(b * s / 2 - .05 + (-.022 if b < 0 else -.03), a * s / 2 - .022, 0, b * s / 2 + .05 + (.03 if b < 0 else .022), a * s / 2 + .022, s, "planks")


def reel(mb):
    for y in (-.35, .30):
        mb.tube((0, y, .65), (0, y + .06, .65), .65, "planks_grey", 24)
    mb.tube((0, -.3, .65), (0, .3, .65), .34, "rubber", 16)


def tyres(mb, n=4):
    for i in range(n):
        z = i * .23
        for a, b, r0, r1 in ((0, .06, .27, .33), (.06, .17, .33, .33), (.17, .22, .33, .27)):
            mb.tube((0, 0, z + a), (0, 0, z + b), r0, "rubber", 16, r1, caps=False)
        mb.tube((0, 0, z + .215), (0, 0, z + .22), .27, "black", 16)


def well(mb):
    for i in range(14):
        a, b = 2 * math.pi * i / 14, 2 * math.pi * (i + 1) / 14
        o, q = .85, .62
        P = lambda r, t, z: (r * math.cos(t), r * math.sin(t), z)
        m = ((a + b) / 2)
        mb.face([P(o, a, -.2), P(o, b, -.2), P(o, b, .7), P(o, a, .7)], "mud_dark", (math.cos(m), math.sin(m), 0)), mb.face([P(q, a, -.2), P(q, b, -.2), P(q, b, .7), P(q, a, .7)], "black", (-math.cos(m), -math.sin(m), 0)), mb.face([P(q, a, .7), P(o, a, .7), P(o, b, .7), P(q, b, .7)], "mud_wall", (0, 0, 1))
    mb.tube((0, 0, -.1), (0, 0, -.09), .62, "black", 14)
    for x in (-.8, .8):
        mb.tube((x, 0, 0), (x, 0, 1.75), .05, "planks_dark", 6)
    mb.tube((-.95, 0, 1.7), (.95, 0, 1.7), .055, "planks_dark", 8), mb.tube((0, 0, 1.7), (0, 0, .9), .012, "canvas_tan", 4), mb.tube((0, 0, .72), (0, 0, .95), .10, "steel_grey", 10, .13)


def oven(mb):
    mb.tube((0, 0, 0), (0, 0, .75), .62, "mud_dark", 14, .5), mb.tube((0, 0, .75), (0, 0, .85), .5, "mud_wall", 14, .30), mb.tube((0, 0, .851), (0, 0, .853), .24, "black", 12)


def haystack(mb):
    mb.tube((0, 0, 0), (0, 0, 1.1), 1.5, "canvas_tan", 12, 1.6), mb.tube((0, 0, 1.1), (0, 0, 2.3), 1.6, "canvas_tan", 12, .25)


def trellis(mb, L=6):
    for i in range(int(L / 2) + 1):
        x = -L / 2 + i * 2
        for y in (-1, 1):
            mb.tube((x, y, 0), (x, y, 2.3), .045, "planks_grey", 5)
        mb.tube((x, -1.3, 2.3), (x, 1.3, 2.3), .04, "planks_grey", 5)
    for y in (-1.1, -.4, .3, 1.1):
        mb.tube((-L / 2 - .3, y, 2.36), (L / 2 + .3, y, 2.36), .025, "planks_grey", 4)


def rubble(mb, r=1.4, m="cmu", n=60, seed=0):
    g = rng("rub", r, m, seed)
    for i in range(n):
        d, a = r * g.random() ** .7, g.uniform(0, 6.28)
        s = g.uniform(.07, .3)
        z = max(0, (1 - d / r) * r * .34 + g.uniform(-.1, .05))
        mb.M = Matrix.Translation((d * math.cos(a), d * math.sin(a), z)) @ Matrix.Rotation(g.uniform(0, 3), 4, Vector((g.random(), g.random(), g.random() + .1)).normalized())
        mb.box(-s * .8, -s * .5, -s * .35, s * .8, s * .5, s * .35, m)
    mb.M = None


# ---- fixed furniture ---------------------------------------------------------------------
def bed(mb, w=1.5):
    mb.box(-w / 2, -1.02, .12, w / 2, 1.0, .34, "timber"), mb.box(-w / 2 + .03, -1.0, .34, w / 2 - .03, .98, .56, "cloth_white"), mb.box(-w / 2 - .02, -1.03, .40, w / 2 + .02, .35, .60, "cloth_blue"), mb.box(-w / 2, .98, 0, w / 2, 1.05, 1.05, "timber")
    for x in ((-w / 4, w / 4) if w > 1.1 else (0,)):
        mb.box(x - .3, .52, .56, x + .3, .93, .69, "cloth_white")


def bunk(mb):
    for z in (.35, 1.35):
        mb.box(-.45, -1.0, z, .45, 1.0, z + .06, "steel_grey"), mb.box(-.42, -.97, z + .06, .42, .97, z + .18, "canvas_green")
    for x in (-.45, .45):
        for y in (-1, 1):
            mb.box(x - .025, y - .025, 0, x + .025, y + .025, 1.8, "steel_grey")


def desk(mb, w=1.5):
    mb.box(-w / 2, -.38, .71, w / 2, .38, .75, "timber")
    for x in (-w / 2 + .03, w / 2 - .06):
        mb.box(x, -.35, 0, x + .03, .35, .71, "steel_grey")
    mb.box(w / 2 - .5, -.3, .15, w / 2 - .08, .33, .70, "steel_grey")


def chair(mb, m="cloth_blue"):
    mb.box(-.22, -.22, .43, .22, .22, .48, m), mb.box(-.22, .18, .48, .22, .23, .92, m)
    for x in (-.2, .2):
        for y in (-.2, .2):
            mb.box(x - .015, y - .015, 0, x + .015, y + .015, .43, "trim_dark")


def table(mb, w=1.6, d=.9):
    mb.box(-w / 2, -d / 2, .71, w / 2, d / 2, .75, "timber")
    for x in (-w / 2 + .08, w / 2 - .08):
        for y in (-d / 2 + .08, d / 2 - .08):
            mb.box(x - .03, y - .03, 0, x + .03, y + .03, .71, "timber")


def sofa(mb, w=2.0, m="canvas_tan"):
    mb.box(-w / 2 + .06, -.36, 0, w / 2 - .06, .36, .08, "trim_dark", skip="zZ"), mb.box(-w / 2, -.42, .08, w / 2, .42, .40, m), mb.box(-w / 2, .22, .40, w / 2, .45, .85, m)
    for x in (-w / 2, w / 2 - .18):
        mb.box(x, -.42, .40, x + .18, .42, .62, m)
    n = max(1, round((w - .36) / .8))
    for i in range(n):
        a = -w / 2 + .18 + (w - .36) * i / n
        mb.box(a + .01, -.44, .40, a + (w - .36) / n - .01, .22, .52, m)


def shelf(mb, w=2.0, h=2.0, m="steel_grey", full=True):
    for x in (-w / 2, w / 2 - .04):
        for y in (-.22, .18):
            mb.box(x, y, 0, x + .04, y + .04, h, m)
    r = rng("shelf", w, h)
    for i in range(5):
        z = .1 + i * (h - .15) / 4
        mb.box(-w / 2, -.22, z, w / 2, .22, z + .03, m)
        x = -w / 2 + .06
        while full and i < 4 and x < w / 2 - .3:
            b = r.uniform(.22, .5)
            if x + b < w / 2 - .05 and r.random() < .75:
                mb.box(x, -.18, z + .03, x + b, .16, z + .03 + r.uniform(.15, .36), r.choice(["canvas_tan", "plywood", "steel_grey", "paint_blue", "canvas_green"]))
            x += b + .04


def rack(mb, bays=6, levels=4, seed=0):
    """Pallet racking, one row 1.1 m deep, 2.7 m bays."""
    r = rng("rack", bays, seed)
    H = 1.75 * (levels - 1) + 1.1
    for i in range(bays + 1):
        x = i * 2.7
        for y in (0, 1.05):
            mb.box(x - .05, y - .035, 0, x + .05, y + .035, H, "paint_blue")
        for k in range(int(H / .9)):
            a, b = (0, 1.05) if k % 2 else (1.05, 0)
            mb.tube((x, a, .2 + k * .9), (x, b, .2 + (k + 1) * .9), .018, "paint_blue", 4)
    for i in range(bays):
        for l in range(levels):
            z = 0 if l == 0 else .1 + l * 1.75
            if l:
                for y in (0, 1.05):
                    mb.box(i * 2.7 + .05, y - .025, z - .12, (i + 1) * 2.7 - .05, y + .025, z, "paint_orange")
            for j in (0, 1):
                if r.random() < .80:
                    x = i * 2.7 + .72 + j * 1.26
                    mb.M = TR(x, .525, z, 90)
                    q = r.random()
                    if q < .75:
                        pallet(mb, r.choice([2, 3, 3, 4]), r.choice(["canvas_tan", "plywood", "canvas_tan", "cloth_white"]))
                    else:
                        pallet(mb, 0)
                        mb.box(-.5, -.45, .13, .5, .45, 1.1, r.choice(["ship_white", "canvas_green", "paint_blue"]))
                    mb.M = None


def bar(mb, L=9):
    """Bar counter with back shelves; staff side is +y."""
    mb.box(-L / 2, -.05, 0, L / 2, .30, 1.05, "planks_dark"), mb.box(-L / 2 - .05, -.25, 1.05, L / 2 + .05, .45, 1.11, "timber"), mb.tube((-L / 2, -.18, .2), (L / 2, -.18, .2), .025, "alu", 8)
    mb.box(-L / 2, 1.55, 0, L / 2, 2.0, .95, "planks_dark"), mb.box(-L / 2, 1.93, .95, L / 2, 2.0, 2.4, "trim_dark")
    r = rng("bar", L)
    for z in (1.25, 1.6, 1.95):
        mb.box(-L / 2, 1.70, z, L / 2, 1.95, z + .025, "dvw_gloss")
        x = -L / 2 + .1
        while x < L / 2 - .1:
            mb.tube((x, 1.83, z + .025), (x, 1.83, z + .20), .035, r.choice(["paint_green", "trim_brown", "dvw_gloss", "planks_dark"]), 6), mb.tube((x, 1.83, z + .20), (x, 1.83, z + .29), .012, "trim_dark", 5)
            x += r.choice([.1, .11, .12, .25])


def stool(mb):
    mb.tube((0, 0, 0), (0, 0, .02), .2, "alu", 14), mb.tube((0, 0, 0), (0, 0, .72), .025, "alu", 8), mb.tube((0, 0, .72), (0, 0, .79), .18, "cloth_red", 14)


def booth(mb):
    """Horseshoe seat with a table."""
    for a, b in (((-1.1, .75), (1.1, 1.0)), ((-1.1, -.7), (-.85, .75)), ((.85, -.7), (1.1, .75))):
        mb.box(a[0], a[1], 0, b[0], b[1], 1.1, "cloth_red")
    mb.box(-.85, .35, 0, .85, .75, .45, "cloth_red"), mb.box(-.85, -.7, 0, -.45, .35, .45, "cloth_red"), mb.box(.45, -.7, 0, .85, .35, .45, "cloth_red"), mb.tube((0, -.2, 0), (0, -.2, .72), .04, "alu", 8), mb.box(-.38, -.6, .72, .38, .2, .76, "trim_dark")


def speaker(mb, h=1.9):
    mb.box(-.4, -.35, 0, .4, .35, h, "rubber")
    for z in (.45, 1.2):
        if z < h:
            mb.tube((0, -.351, z), (0, -.37, z), .3, "trim_dark", 18), mb.tube((0, -.37, z), (0, -.375, z), .10, "steel_grey", 10)


def truss(mb, L=10):
    for y, z in ((-.15, 0), (.15, 0), (-.15, .3), (.15, .3)):
        mb.tube((-L / 2, y, z), (L / 2, y, z), .022, "alu", 6)
    n = int(L / .4)
    for i in range(n):
        x0, x1 = -L / 2 + L * i / n, -L / 2 + L * (i + 1) / n
        for y in (-.15, .15):
            mb.tube((x0, y, .3 * (i % 2)), (x1, y, .3 * ((i + 1) % 2)), .009, "alu", 4)
    for i in range(int(L / 1.4)):
        x = -L / 2 + .7 + i * 1.4
        mb.tube((x, 0, -.02), (x, -.12, -.36), .10, "trim_dark", 12, .12), mb.tube((x, -.12, -.362), (x, -.122, -.366), .1, "neon_blue" if i % 2 else "neon_pink", 12)


def reception(mb, w=5):
    """Front desk: ribbed black front lit from under the top, stone-dark counter, work top behind."""
    mb.box(-w / 2, -.35, 0, w / 2, -.05, 1.1, "dvw_batten"), mb.box(-w / 2 - .06, -.47, 1.1, w / 2 + .06, .1, 1.16, "dvw_gloss"), mb.box(-w / 2, -.05, .72, w / 2, .45, .76, "timber"), mb.box(-w / 2, -.37, 0, w / 2, -.35, .10, "dvw_trim")
    mb.box(-w / 2 + .02, -.44, 1.085, w / 2 - .02, -.41, 1.099, "line_light")


def kitchen_run(mb, w=3.0, m="trim_white"):
    mb.box(-w / 2 + .01, .05, 0, w / 2 - .01, .57, .1, "trim_dark", skip="zZ"), mb.box(-w / 2, 0, .1, w / 2, .58, .87, m), mb.box(-w / 2 - .01, -.02, .87, w / 2 + .01, .6, .91, "tile_wall"), mb.box(-w / 2, .27, 1.45, w / 2 - .7, .6, 2.15, m)
    for i in range(int(w / .6)):
        x = -w / 2 + i * .6
        mb.box(x + .01, -.015, .13, x + .59, 0, .84, m), mb.box(x + .22, -.03, .78, x + .38, -.015, .8, "alu")


def wardrobe(mb, w=1.2):
    mb.box(-w / 2, 0, 0, w / 2, .58, 2.05, "timber")
    for i in range(2):
        a = -w / 2 + i * w / 2
        mb.box(a + .01, -.018, .06, a + w / 2 - .01, 0, 2.0, "timber"), mb.box(a + (w / 2 - .08 if i == 0 else .06), -.04, .95, a + (w / 2 - .06 if i == 0 else .08), -.018, 1.15, "alu")


def lathe(mb):
    mb.box(-1.1, -.35, 0, 1.1, .35, .75, "paint_green"), mb.box(-1.1, -.3, .75, -.55, .3, 1.35, "paint_green"), mb.tube((-.55, 0, 1.1), (-.4, 0, 1.1), .16, "alu", 14), mb.box(.7, -.15, .75, 1.05, .15, 1.2, "paint_green"), mb.box(-.5, -.18, .75, 1.0, .18, .84, "alu"), mb.box(0, -.3, .84, .3, .25, 1.02, "steel_grey")


def press(mb):
    mb.box(-.75, -.6, 0, .75, .6, .7, "paint_olive"), mb.box(-.75, -.1, .7, -.45, .55, 2.7, "paint_olive"), mb.box(.45, -.1, .7, .75, .55, 2.7, "paint_olive"), mb.box(-.75, -.45, 2.2, .75, .6, 3.0, "paint_olive"), mb.box(-.4, -.4, 1.3, .4, .4, 2.2, "steel_grey"), mb.box(-.45, -.5, .7, .45, .4, .85, "alu")


def generator(mb):
    mb.box(-1.3, -.5, .1, 1.3, .5, 1.5, "paint_yellow"), mb.box(-1.4, -.55, 0, 1.4, .55, .1, "steel_grey"), mb.tube((.9, 0, 1.5), (.9, 0, 2.05), .06, "rusty", 8)
    for i in range(9):
        mb.box(-1.1 + i * .11, -.52, .5, -1.05 + i * .11, -.5, 1.2, "steel_grey")
    mb.box(.35, -.52, .7, .95, -.5, 1.2, "trim_dark")


def boiler(mb):
    mb.tube((-1.4, 0, 1.1), (1.4, 0, 1.1), .9, "rusty", 20), mb.tube((-1.42, 0, 1.1), (-1.4, 0, 1.1), .75, "steel_grey", 20)
    for x in (-.9, .9):
        mb.box(x - .15, -.7, 0, x + .15, .7, .5, "concrete")
    mb.tube((.9, 0, 1.9), (.9, 0, 4.2), .18, "rusty", 10), mb.tube((0, -.5, 1.9), (0, -.5, 3.6), .05, "ship_white", 8)


# ---- more yard kit -------------------------------------------------------------------------
def bollard(mb, m="paint_yellow", h=1.0):
    mb.tube((0, 0, -.2), (0, 0, h), .085, m, 12), mb.tube((0, 0, h), (0, 0, h + .05), .085, m, 12, .04)
    for z in (.55, .78):
        mb.tube((0, 0, z), (0, 0, z + .1), .088, "sign_black", 12, caps=False)


def cabin(mb):
    """Gate hut 2.4 x 2.4 m."""
    mb.box(-1.25, -1.25, 0, 1.25, 1.25, .15, "concrete"), mb.box(-1.2, -1.2, .15, 1.2, 1.2, 1.05, "ship_white"), mb.box(-1.2, -1.2, 2.15, 1.2, 1.2, 2.55, "ship_white"), mb.box(-1.4, -1.4, 2.55, 1.4, 1.4, 2.68, "steel_grey")
    for x in (-1.16, 0, 1.16):
        for y in (-1.16, 1.16):
            mb.cbox(x, y, 1.05, .08, .08, 1.1, "ship_white")
    for y in (-1.15, 1.15):
        mb.cbox(0, y, 1.05, 2.3, .012, 1.1, "glass_dark")
    for x in (-1.15, 1.15):
        mb.cbox(x, 0, 1.05, .012, 2.3, 1.1, "glass_dark")
    mb.box(-1.23, -.45, .17, -1.2, .45, 2.12, "steel_grey"), mb.box(-1.26, .28, 1.02, -1.23, .38, 1.06, "alu")


def flagpole(mb, h=8, m="cloth_red"):
    mb.tube((0, 0, -.2), (0, 0, h), .05, "galv", 10, .03), mb.cbox(0, 0, -.1, .5, .5, .22, "concrete_new")
    n = 10
    P_ = lambda i, z: (.05 + 1.7 * i / n, .16 * math.sin(i * .9) * i / n, z - .25 * i / n)
    for i in range(n):
        q = [P_(i, h - 1.15), P_(i + 1, h - 1.15), P_(i + 1, h - .1), P_(i, h - .1)]
        mb.face(q, m, (0, -1, 0)), mb.face(q, m, (0, 1, 0))


def planter(mb, L=1.6, W=.6):
    mb.box(-L / 2, -W / 2, 0, L / 2, W / 2, .55, "concrete_new", top="soil")


def garden_bed(mb, L=4.0, W=1.3, seed=0):
    """Raised bed with rows of vegetables."""
    r = rng("garden", seed)
    for y in (-W / 2, W / 2 - .05):
        mb.box(-L / 2, y, 0, L / 2, y + .05, .42, "timber")
    for x in (-L / 2, L / 2 - .05):
        mb.box(x, -W / 2 + .05, 0, x + .05, W / 2 - .05, .42, "timber")
    mb.box(-L / 2 + .05, -W / 2 + .05, .30, L / 2 - .05, W / 2 - .05, .36, "soil", skip="xXyYz")
    for j in range(3):
        y, m, h = -W / 2 + .25 + j * .40, r.choice(("leaf_light", "leaf_oak", "grass_blade")), r.uniform(.12, .34)
        for i in range(int(L / .26)):
            x = -L / 2 + .2 + i * .26 + r.uniform(-.04, .04)
            for a in range(5):
                t, k = a * 1.2566 + r.random(), h * r.uniform(.7, 1.2)
                mb.face([(x, y, .36), (x + math.cos(t - .35) * k * .5, y + math.sin(t - .35) * k * .5, .36 + k * .75), (x + math.cos(t) * k * .8, y + math.sin(t) * k * .8, .36 + k), (x + math.cos(t + .35) * k * .5, y + math.sin(t + .35) * k * .5, .36 + k * .75)], m)


def stanchion(mb, n=5, m="cloth_red"):
    """Queue posts with rope."""
    for i in range(n):
        mb.tube((i * 1.6, 0, 0), (i * 1.6, 0, .03), .16, "alu", 14), mb.tube((i * 1.6, 0, 0), (i * 1.6, 0, .95), .025, "alu", 8), mb.tube((i * 1.6, 0, .95), (i * 1.6, 0, 1.0), .04, "alu", 8)
        if i < n - 1:
            wire(mb, (i * 1.6, 0, .88), ((i + 1) * 1.6, 0, .88), .22, .016, 8, m)


def street_sign(c, M, x, y, deg, a, b="", key=""):
    """Green street name blades on a post."""
    T = M @ TR(x, y, 0, deg)
    add(proto("street_post", lambda mb: (mb.tube((0, 0, -.2), (0, 0, 2.95), .03, "galv", 8), mb.box(-.45, -.012, 2.5, .45, .012, 2.72, "sign_green"), mb.box(-.012, -.45, 2.74, .012, .45, 2.96, "sign_green"))), "street_post", c, T)
    for i, (t, D, z) in enumerate(((a, 0, 2.61), (a, 180, 2.61), (b, 90, 2.85), (b, 270, 2.85))):
        if t:
            add(text_mesh(f"street_{t}", t, .13, "sign_white"), "street_text", c, T @ TR(0, 0, 0, D) @ TR(0, -.018, z))


def stop_sign(c, M, x, y, deg):
    def f(mb):
        mb.tube((0, .03, -.2), (0, .03, 2.7), .03, "galv", 6)
        q = lambda r: [(r * math.cos(math.pi / 8 + i * math.pi / 4), 0, 2.3 + r * math.sin(math.pi / 8 + i * math.pi / 4)) for i in range(8)]
        mb.face([(x_, -.012, z_) for x_, _, z_ in q(.40)], "ship_white", (0, -1, 0)), mb.face([(x_, -.016, z_) for x_, _, z_ in q(.37)], "sign_red", (0, -1, 0)), mb.face([(x_, -.004, z_) for x_, _, z_ in q(.40)], "galv", (0, 1, 0))
    T = M @ TR(x, y, 0, deg)
    add(proto("stop_sign", f), "stop_sign", c, T), add(text_mesh("stop_text", "STOP", .22, "sign_white"), "stop_text", c, T @ TR(0, -.021, 2.3))


def keg(mb):
    mb.tube((0, 0, 0), (0, 0, .53), .20, "alu", 14)
    for z in (0, .17, .34, .50):
        mb.tube((0, 0, z), (0, 0, z + .03), .212, "alu", 14)


def pipes(mb, L=6, n=5, r=.16, m="rusty"):
    """Stack of steel pipes on timbers."""
    for x in (-L / 3, L / 3):
        mb.box(x - .06, -n * r - .2, 0, x + .06, n * r + .2, .1, "planks_dark")
        for s in (-1, 1):
            mb.box(x - .04, s * (n * r + .12) - .04, .1, x + .04, s * (n * r + .12) + .04, 1.1, "planks_dark")
    for k in range(3):
        for i in range(n - k):
            y, z = (i - (n - k - 1) / 2) * 2 * r, .1 + r + k * r * 1.732
            for a, b, q in ((-L / 2, L / 2, m),):
                mb.tube((a, y, z), (b, y, z), r, q, 12, caps=False)
            for x, s in ((-L / 2, -1), (L / 2, 1)):
                mb.tube((x + s * .002, y, z), (x + s * .004, y, z), r * .86, "black", 12)


def solar(mb):
    mb.M = Matrix.Rotation(math.radians(28), 4, "X")
    mb.box(-.5, -.8, .32, .5, .8, .36, "alu", top="paint_blue")
    mb.M = None
    for x in (-.45, .45):
        mb.box(x - .02, .44, 0, x + .02, .49, .62, "galv")


def firewood(mb, L=1.6):
    r = rng("wood", L)
    for k in range(5):
        for i in range(int(L / .15)):
            x = -L / 2 + i * .15 + (.07 if k % 2 else 0)
            mb.tube((x, -.25 + r.uniform(-.04, .04), .08 + k * .13), (x, .25, .08 + k * .13), .07, "planks_grey" if r.random() < .5 else "bark", 6)


def awning(mb, w=3.4, d=1.6, m="cloth_red"):
    """Sloping cloth awning, wall at y = 0, top at z = 0."""
    n = 8
    for i in range(n):
        a, b = -w / 2 + w * i / n, -w / 2 + w * (i + 1) / n
        q = m if i % 2 else "cloth_dark"
        for s in (1, -1):
            mb.face([(a, 0, 0), (b, 0, 0), (b, -d, -.5), (a, -d, -.5)], q, (0, 0, s)), mb.face([(a, -d, -.5), (b, -d, -.5), (b, -d, -.72), (a, -d, -.72)], q, (0, -s, 0))
    for x in (-w / 2 + .05, w / 2 - .05):
        mb.tube((x, 0, -.62), (x, -d, -.52), .018, "trim_dark", 5)


# ---- more fixed furniture ------------------------------------------------------------------
def toilet(mb):
    mb.box(-.19, -.12, .38, .19, .16, .78, "ship_white"), mb.box(-.10, -.55, 0, .10, -.10, .38, "ship_white"), mb.tube((0, -.38, .36), (0, -.38, .42), .20, "ship_white", 14)


def basin(mb):
    mb.box(-.28, -.42, .78, .28, 0, .88, "ship_white"), mb.box(-.08, -.22, 0, .08, -.06, .78, "ship_white"), mb.tube((0, -.06, .88), (0, -.06, 1.02), .015, "alu", 6), mb.box(-.25, -.015, 1.2, .25, 0, 1.85, "alu")


def tub(mb):
    mb.box(-.85, -.72, 0, .85, 0, .50, "ship_white", skip="Z")
    for a in ((-.85, -.72, .85, -.65), (-.85, -.07, .85, 0), (-.85, -.65, -.76, -.07), (.76, -.65, .85, -.07)):
        mb.box(a[0], a[1], .50, a[2], a[3], .53, "ship_white")
    mb.box(-.76, -.65, .12, .76, -.07, .14, "ship_white")


def shower(mb):
    mb.box(-.45, -.9, 0, .45, 0, .08, "ship_white"), mb.box(-.45, -.9, .08, -.43, 0, 2.0, "ship_white"), mb.box(-.43, -.9, .08, .45, -.88, 2.0, "ship_white"), mb.tube((.2, -.05, 1.0), (.2, -.05, 2.1), .012, "alu", 6), mb.tube((.2, -.05, 2.1), (.2, -.25, 2.08), .012, "alu", 6), mb.tube((.2, -.25, 2.04), (.2, -.25, 2.08), .08, "alu", 12)


def urinal(mb):
    mb.box(-.18, -.32, .55, .18, 0, 1.15, "ship_white"), mb.box(-.13, -.325, .72, .13, -.32, 1.08, "steel_grey")


def stall_wc(mb):
    """Toilet cubicle with open front."""
    toilet_y = -.18
    for x in (-.45, .43):
        mb.box(x, -1.45, .15, x + .02, 0, 2.0, "timber")
    mb.M = TR(0, toilet_y, 0)
    toilet(mb)
    mb.M = None


def washer(mb):
    mb.box(-.30, -.58, 0, .30, 0, .85, "ship_white"), mb.tube((0, -.581, .45), (0, -.60, .45), .19, "steel_grey", 18), mb.tube((0, -.60, .45), (0, -.605, .45), .15, "dvw_gloss", 18), mb.box(-.28, -.585, .74, .28, -.58, .82, "alu")


def sideboard(mb, w=1.6):
    mb.box(-w / 2, -.42, .1, w / 2, 0, .72, "timber"), mb.box(-w / 2 - .02, -.44, .72, w / 2 + .02, 0, .75, "timber")
    n = max(2, round(w / .5))
    for i in range(n):
        a = -w / 2 + w * i / n
        mb.box(a + .01, -.435, .14, a + w / n - .01, -.42, .70, "timber"), mb.box(a + w / n - .06, -.45, .40, a + w / n - .04, -.435, .52, "alu")
    for x in (-w / 2 + .05, w / 2 - .09):
        mb.box(x, -.38, 0, x + .04, -.34, .1, "trim_dark"), mb.box(x, -.08, 0, x + .04, -.04, .1, "trim_dark")


def tv_set(mb):
    sideboard(mb, 1.5), mb.box(-.55, -.24, .80, .55, -.20, 1.45, "trim_dark"), mb.box(-.53, -.243, .82, .53, -.24, 1.43, "black"), mb.box(-.2, -.3, .75, .2, -.14, .77, "trim_dark"), mb.box(-.03, -.22, .77, .03, -.18, .82, "trim_dark")


def desk_set(mb, w=1.4):
    desk(mb, w)
    mb.M = TR(-.12, -.60, 0, 176)
    chair(mb)
    mb.M = None
    mb.box(-.3, .02, .75, .3, .06, 1.12, "trim_dark"), mb.box(-.1, -.02, .75, .1, .16, .77, "trim_dark")


def _chairs(mb, w, d, n, m, ends=False):
    for i in range(n):
        x = -w / 2 + w * (i + .5) / n
        for s in (-1, 1):
            mb.M = TR(x, s * (d / 2 + .12), 0, 0 if s > 0 else 180)
            chair(mb, m)
    if ends:
        for s in (-1, 1):
            mb.M = TR(s * (w / 2 + .12), 0, 0, -90 * s)
            chair(mb, m)
    mb.M = None


def dining(mb, w=1.4, d=.85, n=2, m="cloth_blue", ends=False):
    table(mb, w, d), _chairs(mb, w, d, n, m, ends)


def round_table(mb, m="cloth_red"):
    mb.tube((0, 0, .72), (0, 0, .75), .45, "timber", 22), mb.tube((0, 0, 0), (0, 0, .72), .035, "trim_dark", 8), mb.tube((0, 0, 0), (0, 0, .03), .26, "trim_dark", 16)
    for a in (20, 140, 260):
        mb.M = TR(0, 0, 0, a) @ TR(0, .62, 0)
        chair(mb, m)
    mb.M = None


def school_desk(mb):
    """Desk for two with both chairs on the same side."""
    table(mb, 1.2, .5)
    for x in (-.3, .3):
        mb.M = TR(x, -.52, 0, 180)
        chair(mb, "cloth_dark")
    mb.M = None


def shop_counter(mb, w=1.9):
    """Counter with a till shelf, standing free in the shop."""
    mb.box(-w / 2, -.28, 0, w / 2, .28, .94, "planks_dark"), mb.box(-w / 2 - .04, -.33, .94, w / 2 + .04, .33, .985, "dvw_trim"), mb.box(-w / 2 + .1, -.30, .12, w / 2 - .1, -.28, .82, "planks")


def lounge(mb, m="canvas_tan"):
    """Sofa, two arm chairs and a low table; sofa back at +y."""
    mb.M = TR(0, .95, 0)
    sofa(mb, 2.0, m)
    mb.M = TR(-1.35, -.2, 0, 90)
    sofa(mb, .85, m)
    mb.M = None
    mb.box(-.55, -.35, .36, .55, .2, .40, "timber")
    for x in (-.5, .46):
        for y in (-.3, .11):
            mb.box(x, y, 0, x + .04, y + .04, .36, "timber")


def mattress(mb, m="cloth_red"):
    mb.box(-.45, -.98, 0, .45, .98, .14, m), mb.box(-.32, .62, .14, .32, .94, .24, "canvas_tan")


def chest(mb):
    mb.box(-.5, -.52, 0, .5, 0, .48, "planks_dark"), mb.box(-.52, -.54, .48, .52, 0, .56, "planks_dark")
    for x in (-.38, .34):
        mb.box(x, -.548, .02, x + .04, -.52, .56, "trim_dark")


def rug(mb, w=2.4, d=1.6, m="cloth_red"):
    mb.box(-w / 2, -d / 2, .004, w / 2, d / 2, .014, m), mb.box(-w / 2 + .15, -d / 2 + .15, .014, w / 2 - .15, d / 2 - .15, .018, "canvas_tan"), mb.box(-w / 2 + .3, -d / 2 + .3, .018, w / 2 - .3, d / 2 - .3, .022, m)


def lockers(mb, n=4):
    for i in range(n):
        x = -n * .2 + i * .4
        mb.box(x, -.48, .05, x + .39, 0, 1.85, "steel_grey"), mb.box(x + .02, -.492, .08, x + .37, -.48, 1.82, "paint_blue"), mb.box(x + .30, -.505, .95, x + .32, -.492, 1.08, "alu")
        for k in range(3):
            mb.box(x + .1, -.498, 1.55 + k * .05, x + .29, -.492, 1.57 + k * .05, "trim_dark")


def workbench(mb, w=2.0):
    mb.box(-w / 2, -.7, .82, w / 2, 0, .90, "timber"), mb.box(-w / 2, -.65, .25, w / 2, -.05, .28, "planks"), mb.box(-w / 2, -.03, .95, w / 2, 0, 1.7, "plywood")
    for x in (-w / 2 + .03, w / 2 - .11):
        for y in (-.68, -.12):
            mb.box(x, y, 0, x + .08, y + .08, .82, "steel_grey")
    mb.box(w / 2 - .5, -.62, .90, w / 2 - .25, -.35, 1.08, "paint_blue")
