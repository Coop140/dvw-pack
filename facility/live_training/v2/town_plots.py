"""Mock Town layout (lane 1): streets first, then buildings placed along them, then the yards behind.

Pure geometry in lane-local metres, no Blender in here. Running this file draws the plots again (about a minute) and
saves them in mock_town_plots.json; load() reads that file and hands every house back with its floor plan.
A building stands on a chord of the street edge, so rows follow the bends. Every plot is tested: no building on a
street, none touching another, and clear ground in front of every outside door.
"""
import json
import math
import os
import random
from collections import Counter
from dataclasses import dataclass, field
import shapely
from shapely.affinity import affine_transform
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import linemerge, unary_union
import town
from site_smooth import offset, smooth

PLOTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mock_town_plots.json")
LIMIT = box(-115.5, -69.5, 115.5, 69.5)
# name: (points, carriageway, sidewalk, what stands along it)
STREETS = {
    "main": ([(-59, -72), (-59, -60), (-62, -44), (-57, -28), (-44, -16), (-24, -10), (-4, -9), (18, -11), (40, -15), (56, -27), (61, -44), (59, -60), (59, -72)], 7.0, 1.8, "main"),
    "ring": ([(-57, -28), (-69, -11), (-72, 13), (-61, 35), (-37, 45), (-8, 42.5), (20, 45), (48, 40.5), (67, 23), (70, -2), (56, -27)], 5.5, 1.2, "ring"),
    "south": ([(-60.5, -48), (-46, -46), (-30, -42.5), (-4, -45), (24, -42), (46, -47), (60.6, -49)], 5.0, .9, "ring"),
    "west": ([(-62, -44), (-84, -45), (-99, -31), (-102, -4), (-98, 22), (-84, 43), (-61, 35)], 4.2, .5, "lane"),
    "east": ([(61, -44), (82, -48), (98, -36), (101, -8), (95, 16), (99, 36), (82, 50), (48, 40.5)], 4.2, .5, "lane"),
    "souq": ([(9.5, 16), (11.5, 28), (14.5, 44)], 5.0, .2, "souq"),
    "alley_a": ([(-44, -16), (-42, 2), (-44.5, 20), (-37, 45)], 3.0, .35, "alley"),
    "alley_b": ([(40, -15), (37, 2), (40.5, 20), (48, 40.5)], 3.0, .35, "alley"),
    "alley_c": ([(-24, -10), (-26, -27), (-30, -42.5)], 3.0, .35, "alley"),
    "alley_d": ([(18, -11), (20.5, -27), (24, -42)], 3.0, .35, "alley"),
    "alley_e": ([(-72, 13), (-85, 9), (-101, 6)], 3.0, .35, "alley"),
    "alley_f": ([(70, -2), (84, 2), (100, 0)], 3.0, .35, "alley"),
    "alley_g": ([(-37, 45), (-40, 58), (-37, 72)], 2.6, .3, "alley"),
    "alley_h": ([(20, 45), (23, 58), (21, 72)], 2.6, .3, "alley"),
}
ENDS = {"alley_g": 64.6, "alley_h": 67.8}            # these alleys stop at a yard wall, y in lane metres
PLAZA = Polygon([(-22.5, -5.5), (17.5, -7), (17.5, 17.5), (6, 18.6), (-22.5, 18.0)])
# which house types stand along which kind of street, and how often
MIX = {"main": dict(shop=5, flats=3, cafe=2, twin=1, hall2=2, row=2), "ring": dict(row=4, shop=2, hall2=3, court=2, front=2, work=1.6, flats=1.5, hall1=2), "lane": dict(court=4, hall1=3, front=3, deep=2.5, work=1.5, hall2=1.5, row=1),
       "alley": dict(row=3, front=3, deep=3, hall1=1.5, court=1.5, twin=.4), "souq": dict(twin=4, shop=2, row=1), "plaza": dict(cafe=4, shop=3, row=1)}
SMALL = ("row", "front", "deep", "row", "hall1", "shop", "twin")
MOST = dict(twin=15, flats=6, cafe=6, work=8, court=13)            # no more than this many of a type


@dataclass
class House:
    plan: object
    x: float
    y: float
    deg: float                                         # turn of the plan: its street side is y = 0
    street: str
    kind: str
    seed: object = None
    shape: Polygon = None
    doors: list = field(default_factory=list)          # clear ground in front of every outside door
    sides: tuple = ("E", "W")                          # side walls with open air next to them

    def to_lane(s, pts):
        a = math.radians(s.deg)
        c, n = math.cos(a), math.sin(a)
        return [(s.x + px * c - py * n, s.y + px * n + py * c) for px, py in pts]

    def place(s, g):
        a = math.radians(s.deg)
        c, n = math.cos(a), math.sin(a)
        return affine_transform(g, [c, -n, n, c, s.x, s.y])


def outline(plan):
    """Ground-floor outline to the outside face of the walls, and the clear ground every outside door needs."""
    f = plan.floors[0]
    u = unary_union([box(r.x0, r.y0, r.x1, r.y1) for r in f.rooms.values()]).buffer(f.ext / 2, join_style=2)
    need = []
    for d in f.doors:
        if d.b == "out":
            g, w = d.seg, d.w / 2 + .1
            far = g.t / 2 + (1.5 if d.leaf in ("leaf", "pair", "arch") else 2.4)
            lo = g.lo is None
            need.append(box(d.at - w, g.c - far, d.at + w, g.c - g.t / 2) if g.axis == "x" and lo else box(d.at - w, g.c + g.t / 2, d.at + w, g.c + far) if g.axis == "x" else
                        box(g.c - far, d.at - w, g.c - g.t / 2, d.at + w) if lo else box(g.c + g.t / 2, d.at - w, g.c + far, d.at + w))
    return u, need


class Town:
    def __init__(s, seed=5):
        s.r = random.Random(seed)
        s.lines = {n: LineString([q for q in smooth(p) if q[1] < ENDS.get(n, 99)]) for n, (p, *_) in STREETS.items()}
        s.carriage = unary_union([s.lines[n].buffer(w / 2) for n, (_, w, _, _) in STREETS.items()])
        s.walks = {n: s.lines[n].buffer(w / 2 + k) for n, (_, w, k, _) in STREETS.items()}
        s.street = unary_union([*s.walks.values(), PLAZA])
        s.houses, s.kept, s.pool, s.used, s.count = [], [], {}, set(), Counter()

    # ---- plots -----------------------------------------------------------------------------
    def stock(s, kind):
        """Checked plans of one type, smallest frontage last."""
        if kind not in s.pool:
            out, i = [], 0
            while len(out) < 46:
                p = town.make("x", kind, i)
                if p:
                    out.append((i, p, *outline(p)))
                i += 1
            s.r.shuffle(out)
            s.pool[kind] = out
        return s.pool[kind]

    def fits(s, h, back=.35):
        if not LIMIT.contains(h.shape) or h.shape.intersection(s.street).area > .03:
            return False
        fat = h.shape.buffer(.06, join_style=2)
        for o in s.houses:
            if o.shape.distance(h.shape) > 4:
                continue
            if fat.intersects(o.shape) or any(d.intersects(o.shape) for d in h.doors) or any(d.intersects(h.shape) for d in o.doors):
                return False
        return not any(k.intersects(h.shape) for k in s.kept)

    def add(s, plan, x, y, deg, street, kind, seed=None, check=True):
        u, need = outline(plan)
        h = House(plan, x, y, deg, street, kind, seed)
        h.shape, h.doors = h.place(u), [h.place(d) for d in need]
        assert not check or s.fits(h), f"{plan.name} does not fit"
        s.houses.append(h)
        return h

    def along(s, name, line, off, side, kinds, a=0.0, b=None, gap=(.08, .45), alley=.10):
        """Fill one side of a street from a to b (metres along it) with buildings, front wall on the street edge."""
        r = s.r
        edge = LineString(offset(list(line.coords), side * off))
        L, u = edge.length, a
        b = L if b is None else b
        names, w8 = list(kinds), list(kinds.values())
        while u < b - 4:
            done = False
            tries = [r.choices(names, w8)[0] for _ in range(5)] + r.sample(SMALL, 6)
            for kind in tries:
                if s.count[kind] >= MOST.get(kind, 99):
                    continue
                for i, p, sh, need in r.sample(s.stock(kind), 9):
                    key = (round(p.box[2], 2), round(p.box[3], 2))
                    W = p.box[2] + .25
                    if key in s.used or u + W > b + .3:
                        continue
                    p0, v = edge.interpolate(u), u + W
                    for _ in range(4):                  # the chord has to be as long as the house is wide
                        p1 = edge.interpolate(v)
                        c = p0.distance(p1)
                        v += W - c
                    if v > b + .5 or c < W * .9:
                        continue
                    t = ((p1.x - p0.x) / c, (p1.y - p0.y) / c)
                    n = (-t[1] * side, t[0] * side)
                    o, ax = (p0, t) if side > 0 else (p1, (-t[0], -t[1]))
                    for back in (.13, .35, .6, .9, 1.3, 1.8):    # step back from the street on inside bends
                        x, y = o.x + ax[0] * .125 + n[0] * back, o.y + ax[1] * .125 + n[1] * back
                        h = House(p, x, y, math.degrees(math.atan2(ax[1], ax[0])), name, kind, i)
                        h.shape = h.place(sh)
                        if h.shape.intersection(s.street).area < .03:
                            break
                    h.doors = [h.place(d) for d in need]
                    if s.fits(h):
                        s.houses.append(h), s.used.add(key), s.count.update([kind])
                        u = v + (r.uniform(1.5, 2.6) if r.random() < alley else r.uniform(*gap))
                        done = True
                        break
                if done:
                    break
            if not done:
                u += .8

    def finish(s):
        """Name the houses along the walk, and give windows only to side walls with air next to them."""
        n = 0
        for h in s.houses:
            if h.seed is None:
                continue
            n += 1
            b, ok = h.plan.box, []
            for e, x0, x1 in (("W", b[0] - 1.0, b[0] - .2), ("E", b[2] + .2, b[2] + 1.0)):
                strip = h.place(box(x0, b[1] + .3, x1, b[3] - .3))
                if not any(o is not h and o.shape.intersects(strip) for o in s.houses):
                    ok.append(e)
            h.sides = tuple(ok)
            h.plan = town.make(f"L01_house_{n:03d}", h.kind, h.seed, h.sides)
        return s


FUEL, START, YARD = box(-97, -69.5, -73, -49.8), box(-72.6, -70.2, -64.4, -58.4), box(12.6, -69.5, 30, -48.6)   # fuel station, start point, school yard


def landmarks(t):
    t.add(town.mosque(), -18.6, 20.4, 0, "plaza", "mosque")
    t.add(town.town_hall(), 19.6, 19.0, -90, "plaza", "town hall")
    t.add(town.school(), 12.6, -53.2, 180, "south", "school")
    t.add(town.police(), -53.0, -54.6, -90, "main", "police station")
    t.kept += [FUEL, START, YARD, box(-15.2, -53.2, 12.6, -48.6), PLAZA.buffer(.2)]


def layout(seed=5):
    t = Town(seed)
    landmarks(t)
    # plaza first, then the streets, busiest first
    q = t.lines
    t.along("plaza", LineString([(-23, 18.2), (-23, -5.2)]), 0, -1, MIX["plaza"], alley=0)
    t.along("plaza", LineString([(8, 19), (-1, 19)]), 0, -1, MIX["plaza"])
    for side in (1, -1):
        t.along("main", q["main"], 5.3, side, MIX["main"], 21, alley=.12)
    for n in ("souq", "ring", "south", "alley_a", "alley_b", "west", "east", "alley_c", "alley_d", "alley_e", "alley_f", "alley_g", "alley_h"):
        _, w, k, cls = STREETS[n]
        for side in (1, -1):
            t.along(n, q[n], w / 2 + k, side, MIX[cls], alley=.18 if cls in ("lane", "ring") else .08)
    return t.finish()


def save(t, path=PLOTS):
    rows = [dict(kind=h.kind, seed=h.seed, sides="".join(h.sides), x=round(h.x, 3), y=round(h.y, 3), deg=round(h.deg, 3), street=h.street) for h in t.houses if h.seed is not None]
    with open(path, "w") as f:
        f.write("[\n" + ",\n".join(json.dumps(q) for q in rows) + "\n]\n")


def load(path=PLOTS):
    """The saved town, with a freshly drawn and checked plan for every house."""
    t = Town()
    landmarks(t)
    for n, q in enumerate(json.load(open(path)), 1):
        p = town.make(f"L01_house_{n:03d}", q["kind"], q["seed"], tuple(q["sides"]))
        t.add(p, q["x"], q["y"], q["deg"], q["street"], q["kind"], q["seed"], check=False).sides = tuple(q["sides"])
    return t


def yards(t, tol=.35):
    """Open ground behind the houses, split so every house gets the part nearest to it. [(polygon, house or None)]"""
    built = unary_union([h.shape.buffer(.02) for h in t.houses])
    free = LIMIT.buffer(1.5, join_style=2).difference(unary_union([t.street, built, *t.kept]))
    pts, owner = [], []
    for i, h in enumerate(t.houses):
        near = unary_union([o.shape for o in t.houses if o is not h and o.shape.distance(h.shape) < 1])
        ring = h.shape.exterior
        n = max(8, int(ring.length / 1.1))
        for k in range(n):
            p = ring.interpolate(k / n, normalized=True)
            if near.is_empty or near.distance(p) > .7:        # no yard between walls that nearly touch
                pts.append((round(p.x, 2), round(p.y, 2))), owner.append(i)
    cells = shapely.voronoi_polygons(shapely.MultiPoint(pts), extend_to=LIMIT.buffer(20), ordered=True)
    out = []
    for i, h in enumerate(t.houses):
        cell = unary_union([c.buffer(.004, join_style=2) for c, o in zip(cells.geoms, owner) if o == i]).buffer(-.004, join_style=2).simplify(tol)
        g = cell.intersection(free).intersection(h.shape.buffer(9.5, join_style=2))
        for part in getattr(g, "geoms", [g]):
            if part.geom_type == "Polygon" and part.area > .6:
                out.append((part, h))
    return out, free


def lines_of(g):
    """All line strings inside any geometry."""
    if g.is_empty:
        return []
    if g.geom_type == "LineString":
        return [g]
    if g.geom_type in ("MultiLineString", "GeometryCollection"):
        ls = [q for p in g.geoms for q in lines_of(p)]
        m = linemerge(ls) if len(ls) > 1 else ls[0] if ls else g
        return [m] if m.geom_type == "LineString" else list(getattr(m, "geoms", []))
    return []


if __name__ == "__main__":
    town_ = layout()
    save(town_)
    print(len(town_.houses), "buildings", dict(Counter(h.kind for h in town_.houses)))
