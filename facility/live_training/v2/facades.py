"""What turns a plain house shell into a real street front: plinth, floor bands, balconies, shop signs, awnings,
pipes, roof gear, the number over the front door. Works on any flat-roofed plan whose street side is y = 0.
"""
import math
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union
import build_plan as BP
import dvw as D
import props as P
from kit import MB, TR, add, proto, rng, text_mesh

GOODS = ("BAKERY", "GROCERY", "PHARMACY", "TAILOR", "PHONES", "BARBER", "BOOKS", "SHOES", "TEXTILES", "SPICES", "TOOLS", "TOYS", "JEWELER", "ELECTRIC", "BUTCHER", "OPTICIAN", "PHOTO", "HARDWARE", "FRUIT", "CARPETS", "LAMPS", "COPY SHOP", "RADIO TV", "BICYCLES", "CERAMICS", "SWEETS", "KITCHENS",
         "PAINT", "SEEDS", "WATCHES", "PERFUME", "FABRICS", "MUSIC", "FISH", "BLANKETS", "MOBILE", "TICKETS", "CLOTHES", "GLASS", "LEATHER")
TABLES = ("TEA HOUSE", "CAFE", "KEBAB", "PIZZA", "COFFEE", "GRILL")
CRAFT = ("TYRES", "WELDING", "CAR PARTS", "CARPENTER", "MOTOR REPAIR", "IRON WORK", "PLUMBER", "MARBLE")


def inside(f, yards=False, grow=None):
    """Outline of a storey to the outside face of its walls."""
    g = unary_union([box(r.x0, r.y0, r.x1, r.y1) for r in f.rooms.values() if yards or r.kind != "open"])
    return g.buffer(f.ext / 2 if grow is None else grow, join_style="mitre")


def band(mb, g, out, z0, z1, m, cuts=()):
    """Flat band standing proud of an outline, let a little into the wall."""
    ring = g.buffer(out, join_style="mitre").difference(g.buffer(-.02, join_style="mitre"))
    for q in cuts:
        ring = ring.difference(q)
    mb.slab(ring, z0, z1, m, under=Polygon())


def door_cuts(f, pad=.08):
    """Boxes over every outside opening that starts at the floor."""
    out = []
    for d in f.doors:
        if d.b == "out":
            g, w = d.seg, d.w / 2 + pad
            out.append(box(d.at - w, g.c - .6, d.at + w, g.c + .6) if g.axis == "x" else box(g.c - .6, d.at - w, g.c + .6, d.at + w))
    return out


def front_openings(f):
    """(x centre, width, kind, room) of everything at street level on the street side."""
    out = [(d.at, d.w, d.leaf, d.a) for d in f.doors if d.b == "out" and d.seg.axis == "x" and d.seg.lo is None]
    for w in f.wins:
        out += [(u, w.w, w.kind, w.room) for u, g in zip(w.at, w.seg) if g.axis == "x" and g.lo is None]
    return sorted(out)


def lattice_bay(mb, w, d, h):
    """Closed timber bay with a lattice front, hung on the wall at y = 0."""
    m = "timber_black"
    mb.box(-w / 2, -d, 0, w / 2, 0, .10, m), mb.box(-w / 2 - .06, -d - .06, h, w / 2 + .06, 0, h + .10, m)
    for x in (-w / 2, w / 2 - .07):
        mb.box(x, -d, .10, x + .07, -d + .07, h, m)
    for a in (.10, .95, h - .12):
        mb.box(-w / 2 + .07, -d, a, w / 2 - .07, -d + .05, a + .12 if a < .5 else a + .07, m)
        for x in (-w / 2, w / 2 - .05):
            mb.box(x, -d + .07, a, x + .05, 0, a + .12 if a < .5 else a + .07, m)
    mb.box(-w / 2 + .07, -d + .02, .22, w / 2 - .07, -d + .035, .95, m)
    for x in (-w / 2 + .02, w / 2 - .035):
        mb.box(x, -d + .07, .22, x + .015, 0, .95, m)
    n = max(3, round(w / .16))
    for i in range(1, n):
        x = -w / 2 + w * i / n
        mb.box(x - .012, -d + .012, 1.02, x + .012, -d + .034, h - .12, m)
    k = max(2, round(d / .18))
    for i in range(1, k):
        for x in (-w / 2 + .012, w / 2 - .034):
            mb.box(x, -d + d * i / k - .012, 1.02, x + .022, -d + d * i / k + .012, h - .12, m)
    for i in range(1, 9):
        z = 1.02 + (h - 1.14) * i / 9
        mb.box(-w / 2 + .07, -d + .036, z - .01, w / 2 - .07, -d + .052, z + .01, m)


def balcony(mb, x, y, z, w, d, kind, m, light):
    """Slab and guard on the street front; y = wall face."""
    x0, x1, y0 = x - w / 2, x + w / 2, y - d
    mb.box(x0, y0, z - .17, x1, y, z - .013, "dvw_conc", skip="Y")
    if kind == "wall":
        g = box(x0, y0, x1, y + .01).difference(box(x0 + .11, y0 + .11, x1 - .11, y + .5))
        mb.slab(g, z - .013, z + .92, m), mb.slab(g.buffer(.025, join_style="mitre").difference(box(x0 - 1, y - .001, x1 + 1, y + 1)), z + .92, z + .97, "render_band", under=g)
    else:
        BP.rail(mb, [(x0 + .04, y - .038, z - .013), (x0 + .04, y0 + .04, z - .013), (x1 - .04, y0 + .04, z - .013), (x1 - .04, y - .038, z - .013)], .98, "dvw_trim", 0 if kind == "bars" else 3)
        if kind == "bars":
            for a, b, ax in ((x0 + .04, x1 - .04, "x"), (y0 + .04, y - .03, "l"), (y0 + .04, y - .03, "r")):
                n = max(2, round((b - a) / .13))
                for i in range(1, n):
                    u = a + (b - a) * i / n
                    px, py = (u, y0 + .04) if ax == "x" else (x0 + .04, u) if ax == "l" else (x1 - .04, u)
                    mb.box(px - .007, py - .007, z - .013, px + .007, py + .007, z + .96, "dvw_trim", skip="zZ")
    if light:
        D.strip(mb, (x0 + .2, y0 + .12, z - .172), (x1 - .2, y0 + .12, z - .172), .025)


def sign(c, W, x, y, z, w, h, txt, m="dvw_black", lit=True):
    """Shop sign: dark board, light line on top, plain letters."""
    k = f"shop_sign_{w:.1f}_{h:.2f}_{m}_{int(lit)}"

    def f(mb):
        mb.box(-w / 2, -.09, 0, w / 2, 0, h, m)
        if lit:
            mb.box(-w / 2, -.17, h, w / 2, 0, h + .035, "dvw_trim"), D.strip(mb, (-w / 2 + .05, -.14, h - .004), (w / 2 - .05, -.14, h - .004), .02)
    T = W @ TR(x, y, z)
    add(proto(k, f), "shop_sign", c, T)
    s = min(h * .82, w * 1.75 / max(3, len(txt)))
    add(text_mesh(f"shop_{txt}_{s:.2f}", txt, round(s, 2), "dvw_letter", depth=.012), "shop_letters", c, T @ TR(0, -.10, h / 2))


def rebar(mb, h=.55):
    """Column stub waiting for the next storey."""
    mb.box(-.15, -.15, 0, .15, .15, h, "concrete", skip="z")
    for x in (-.1, .1):
        for y in (-.1, .1):
            mb.tube((x, y, h), (x + .02, y, h + .55), .009, "rusty", 4)


def number(c, W, plan, txt, z=2.63, signs=()):
    """The number plate over the front door (or beside the gate or the shop sign), so every building can be called out."""
    f, y = plan.floors[0], plan.box[1] - plan.floors[0].ext / 2
    ds = [d for d in f.doors if d.b == "out" and d.seg.axis == "x" and d.seg.lo is None]
    leaf = [d for d in ds if d.leaf in ("leaf", "pair")]
    if leaf:
        d = min(leaf, key=lambda d: (d.a not in ("Entry", "Stair", "Hall", "Office"), d.at))
        over = [q for q in signs if q[0] - .6 < d.at < q[1] + .6]
        if not over:
            D.plate(c, W, d.at, y, z, 0, txt, .66)
            return d
        for x in (over[0][1] + .45, over[0][0] - .45):                 # the shop sign hangs over this one: number beside it
            if plan.box[0] + .35 < x < plan.box[2] - .35 and all(abs(x - o[0]) > o[1] / 2 + .40 for o in front_openings(f)):
                D.plate(c, W, x, y, 1.85, 0, txt, .66)
                return None
        D.plate(c, W, d.at, y - .09, 2.32, 0, txt, .66)
        return None
    gate = min(ds, key=lambda d: d.at) if ds else None
    if gate:
        roll = [d for d in ds if d.leaf == "roller"]
        x = (roll[0].at + roll[0].w / 2 + roll[1].at - roll[1].w / 2) / 2 if len(roll) > 1 else gate.at - gate.w / 2 - .55 if gate.at - gate.w / 2 > plan.box[0] + 1.0 else gate.at + gate.w / 2 + .55
        D.plate(c, W, x, y, 1.85, 0, txt, .66)
    return gate


def roof_gear(plan, c, W, r, rich):
    """Tanks, dishes, solar panels, air units and washing on the flat roof."""
    top = plan.floors[-1]
    hut = top.name == "Roof"
    f = plan.floors[-2] if hut else top
    z = f.z + f.h + .012
    g = inside(f, grow=-.75)
    if hut:
        g = g.difference(inside(top, grow=1.1))
    if g.is_empty:
        return
    x0, y0, x1, y1 = g.bounds
    done = []

    def spot(pad):
        for _ in range(30):
            p = Point(r.uniform(x0, x1), r.uniform(y0, y1))
            if g.contains(p.buffer(pad)) and all(p.distance(q) > pad + e for q, e in done):
                done.append((p, pad))
                return p
    for fn, pad, chance, kw in ((P.tank, .72, .75, dict(stand=round(r.choice((.35, .35, 1.0)), 2))), (P.dish, .3, .6, {}), (P.solar, .6, .3 + rich * .2, {}), (P.dish, .3, .25, {}), (P.roof_plant, 1.0, rich * .5, {}), (P.clothesline, 1.3, .3 if hut else 0, dict(L=2.6)), (P.crate, .4, .2, {})):
        if r.random() < chance:
            p = spot(pad)
            if p:
                a = r.choice((0, 90, 180, 270)) if fn is not P.dish else r.uniform(-40, 40) - W.to_euler().z * 57.3
                P.place(fn, c, W, p.x, p.y, z, a, **kw)
                q = Point(p.x + 1.15 * math.cos(math.radians(a)), p.y + 1.15 * math.sin(math.radians(a)))
                if fn is P.solar and g.contains(q.buffer(.6)) and all(q.distance(o) > .6 + e for o, e in done[:-1]):
                    P.place(fn, c, W, q.x, q.y, z, a), done.append((q, .6))
    return z


def dress(plan, c, W, look, txt, seed=0):
    """Everything on the outside of one house. look keys: ext, base (plinth), shopfront, balcony, trade, lamp, poor."""
    r = rng("dress", plan.name, seed)
    mb, box_, f0 = MB(), plan.box, plan.floors[0]
    e = f0.ext / 2
    y = box_[1] - e
    # plinth and floor bands
    base, hp = look.get("base", "render_band"), look.get("plinth", .45)
    if hp:
        band(mb, inside(f0, True), .035, -.30, hp - .012, base, door_cuts(f0))
    for k, f in enumerate(plan.floors[1:], 1):
        if f.name != "Roof" and look.get("bands", True):
            band(mb, inside(plan.floors[k - 1]), .04, f.z - .15, f.z - .02, "render_band")
    # balconies
    kind = look.get("balcony", "bars")
    for k, f in enumerate(plan.floors):
        for o in f.objects:
            if o["type"] == "balcony":
                w, d = o["size"]
                if kind == "bay" and w < 3.7:
                    add(proto(f"lattice_bay_{w:.2f}", lattice_bay, w, .95, 2.62), "lattice_bay", c, W @ TR(o["at"][0], y, f.z - .11))
                else:
                    balcony(mb, o["at"][0], y, f.z, w, d, "bars" if kind == "bay" else kind, look["ext"] if isinstance(look["ext"], str) else "render_char", look.get("lamp") == "line")
                    if look.get("poor") and r.random() < .6:                # washing over the rail
                        for i in range(r.randint(1, 3)):
                            u = o["at"][0] - w / 2 + .4 + i * .8
                            if u + .55 < o["at"][0] + w / 2:
                                m = r.choice(("cloth_white", "cloth_blue", "cloth_red", "canvas_tan"))
                                for s in (1, -1):
                                    mb.face([(u, y - d + .005, f.z + .35), (u + .55, y - d + .005, f.z + .35), (u + .55, y - d + .005, f.z + 1.0), (u, y - d + .005, f.z + 1.0)], m, (0, s, 0))
    # shop signs and awnings
    signs, ops, low = [], front_openings(f0), any(o["type"] == "balcony" for f in plan.floors[1:2] for o in f.objects)
    trade = list(look.get("trade", ()))
    for room in dict.fromkeys(q[3] for q in ops):
        q = [o for o in ops if o[3] == room and o[2] in ("roller", "shop")]
        if not q or not trade:
            continue
        a, b = min(o[0] - o[1] / 2 for o in q), max(o[0] + o[1] / 2 for o in q)
        top = max(3.0 if o[2] == "roller" and f0.h > 3.5 else 2.5 for o in q)
        w = round(min(b - a, 3.4 if f0.h < 3.5 else 4.6), 1)
        signs.append(((a + b - w) / 2, (a + b + w) / 2))
        sign(c, W, (a + b) / 2, y, top + .08, w, .24 if low else .32, trade.pop(0), look.get("shopfront", "dvw_black"), look.get("lamp") != "none")
        if look.get("awning") and f0.h < 3.5:
            P.place(P.awning, c, W, (a + b) / 2, y - .01, top + .02, 0, w=round(min(b - a + .3, 5.0), 1), d=1.25, m=look["awning"])
    # rain pipe, meter box
    if r.random() < .75:
        f = plan.floors[-2] if plan.floors[-1].name == "Roof" else plan.floors[-1]
        s = r.choice((0, 1))
        x = box_[0] - e + .22 if s else box_[2] + e - .22
        if all(abs(x - o[0]) > o[1] / 2 + .16 for o in ops):
            mb.tube((x, y - .09, .10), (x, y - .09, f.z + f.h - .10), .045, "dvw_trim", 8), mb.box(x - .09, y - .16, f.z + f.h - .14, x + .09, y, f.z + f.h + .10, "dvw_trim"), mb.tube((x, y - .09, .10), (x, y - .24, .02), .045, "dvw_trim", 8)
    add(mb.mesh(plan.name + "_front"), plan.name + "_front", c, W)
    # number and light over the front door
    d = number(c, W, plan, txt, signs=signs)
    lamp = look.get("lamp", "line")
    if d is not None:
        if d.leaf in ("leaf", "pair") and lamp != "none":
            if lamp == "line":
                add(proto("door_light", lambda q: (q.box(-.55, -.07, 0, .55, 0, .06, "dvw_trim"), q.box(-.5, -.055, -.012, .5, -.025, 0, "line_light"))), "entrance_light", c, W @ TR(d.at, y - .003, 2.88))
            else:
                s = 1 if all(abs(d.at + .82 - o[0]) > o[1] / 2 + .1 for o in ops if o[0] != d.at) and d.at + .9 < box_[2] else -1
                add(proto("lantern", P.lantern), "wall_light", c, W @ TR(d.at + s * .82, y, 2.05))
        elif d.leaf not in ("leaf", "pair") and lamp != "none":
            add(proto("lantern", P.lantern), "wall_light", c, W @ TR(d.at + d.w / 2 + .3, y, 2.25))
    if look.get("poor") and len(plan.floors) < 3 and plan.floors[-1].name != "Roof" and r.random() < .3:
        f = plan.floors[-1]
        z = f.z + f.h + look.get("parapet", .6)
        for x, v in ((box_[0], box_[1]), (box_[2], box_[1]), (box_[0], box_[3]), (box_[2], box_[3])):
            if inside(f).contains(Point(x + math.copysign(.05, (box_[0] + box_[2]) / 2 - x), v + math.copysign(.05, (box_[1] + box_[3]) / 2 - v))):
                add(proto("rebar_stub", rebar), "rebar_stub", c, W @ TR(x, v, z))
    roof_gear(plan, c, W, r, look.get("rich", 0))
    return d
