"""Draws the blueprint sheets (PNG + SVG) and writes the JSON for every building.

python sheets.py <out_dir>      one sheet per building, one panel per floor, all to scale; for the Mock Town one map
                                and a set of sheets with the floors of all its buildings
"""
import glob
import json
import math
import os
import sys
from PIL import Image, ImageDraw, ImageFont
import town_plots
from check_plans import all_plans
from furnish import IT, MID, layout
from plan import NO_LEAF, stair_numbers

BG, GRID, GRID5, WHITE, DIM, ORANGE, GLASS, FILL = "#101417", "#1a2126", "#26313a", "#f2f4f5", "#93a1ab", "#FF6A0F", "#7fc4e8", "#171d21"
PIECE, EDGE = "#262f36", "#5d6b75"                       # furniture
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf"


class Canvas:
    """Draws the same lines into a PNG and an SVG."""

    def __init__(s, w, h):
        s.w, s.h, s.im = w, h, Image.new("RGB", (w, h), BG)
        s.d, s.svg = ImageDraw.Draw(s.im), [f'<rect width="{w}" height="{h}" fill="{BG}"/>']
        s.fonts = {}

    def poly(s, pts, fill=None, line=None, w=1):
        if fill:
            s.d.polygon(pts, fill=fill)
        if line:
            s.d.line(list(pts) + [pts[0]], fill=line, width=w)
        s.svg.append(f'<polygon points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" fill="{fill or "none"}" stroke="{line or "none"}" stroke-width="{w}"/>')

    def line(s, pts, col, w=1):
        s.d.line(pts, fill=col, width=w, joint="curve")
        s.svg.append(f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x, y in pts)}" fill="none" stroke="{col}" stroke-width="{w}"/>')

    def text(s, x, y, t, size, col=WHITE, bold=False, anchor="mm"):
        f = s.fonts.setdefault((size, bold), ImageFont.truetype(FONT % ("-Bold" if bold else ""), size))
        s.d.text((x, y), t, font=f, fill=col, anchor=anchor)
        a = {"l": "start", "m": "middle", "r": "end"}[anchor[0]]
        esc = t.replace("&", "&amp;").replace("<", "&lt;")
        s.svg.append(f'<text x="{x:.1f}" y="{y + size * .35:.1f}" font-family="DejaVu Sans, sans-serif" font-size="{size}" font-weight="{700 if bold else 400}" fill="{col}" text-anchor="{a}">{esc}</text>')

    def width(s, t, size, bold=False):
        f = s.fonts.setdefault((size, bold), ImageFont.truetype(FONT % ("-Bold" if bold else ""), size))
        return f.getlength(t)

    def save(s, path):
        s.im.save(path + ".png")
        with open(path + ".svg", "w") as f:
            f.write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {s.w} {s.h}">' + "".join(s.svg) + "</svg>")


def pieces(key):
    """Seen from above: the rectangles (x0, y0, x1, y1) that make up a piece of furniture, back at +y."""
    chair = lambda x, y: (x - .22, y - .22, x + .22, y + .22)
    if key in MID:
        kw, w, d = MID[key][1:4]
        if key.startswith(("dine", "meet")):
            w, d, n = kw.get("w", 1.4), kw.get("d", .85), kw.get("n", 2)
            seats = [chair(-w / 2 + w * (i + .5) / n, s * (d / 2 + .12)) for i in range(n) for s in (-1, 1)]
            return seats + [chair(s * (w / 2 + .12), 0) for s in (-1, 1) if kw.get("ends")] + [(-w / 2, -d / 2, w / 2, d / 2)]
        if key == "round":
            return [chair(.62 * math.cos(a), .62 * math.sin(a)) for a in (1.9, 4.0, 6.1)] + [(-.4, -.4, .4, .4)]
        if key == "pupils":
            return [chair(-.3, -.52), chair(.3, -.52), (-.6, -.25, .6, .25)]
        return [(-w / 2, -d / 2, w / 2, d / 2)]
    kw, w, d, back = IT[key][1:5]
    if key == "lounge":
        return [(-1, .53, 1, 1.4), (-1, 1.17, 1, 1.4), (-1.8, -.62, -.93, .23), (-1.8, -.62, -1.57, .23), (-.55, -.35, .55, .2)]
    if key.startswith("desk"):
        w = kw.get("w", 1.4)
        return [chair(-.12, -.60), (-w / 2, -.38, w / 2, .38)]
    body = [(-w / 2, back - d, w / 2, back)]
    if key.startswith("bed"):
        body += [(x - .31, .53, x + .31, .95) for x in ((-.38, .38) if w > 1.1 else (0,))]
    if key.startswith("sofa"):
        body += [(-w / 2, back - .22, w / 2, back)]
    return body


def panel(c, plan, k, ox, oy, S, brief=False):
    """One floor. ox, oy is the pixel of the building's south-west corner. brief: small panel, short words."""
    f = plan.floors[k]
    x0, y0, x1, y1 = plan.box
    X = lambda x, y, bx=x0, by=y0: (ox + (x - bx) * S, oy - (y - by) * S)
    for i in range(int(x1 - x0) + 2):
        c.line([X(x0 + i, y0 - .5), X(x0 + i, y1 + .5)], GRID5 if i % 5 == 0 else GRID, 1)
    for i in range(int(y1 - y0) + 2):
        c.line([X(x0 - .5, y0 + i), X(x1 + .5, y0 + i)], GRID5 if i % 5 == 0 else GRID, 1)
    for r in f.rooms.values():
        a, b, e, g = f.clear(r)
        if r.kind == "shaft":
            c.poly([X(a, b), X(e, b), X(e, g), X(a, g)], FILL)
            c.line([X(a, b), X(e, g)], DIM), c.line([X(a, g), X(e, b)], DIM)
        elif r.kind != "open":
            c.poly([X(a, b), X(e, b), X(e, g), X(a, g)], FILL)
    for o in f.objects:
        if o["type"] == "furniture":
            (x, y), a = o["at"], math.radians(o["deg"])
            at = lambda u, v: X(x + u * math.cos(a) - v * math.sin(a), y + u * math.sin(a) + v * math.cos(a))
            for u0, v0, u1, v1 in pieces(o["note"]):
                c.poly([at(u0, v0), at(u1, v0), at(u1, v1), at(u0, v1)], None if o["note"] == "rug" else PIECE, EDGE, 1)
    # walls, cut at every opening
    for g in f.segs:
        lo, hi, t = g.u0 - g.off[0], g.u1 + g.off[1], g.t / 2
        P = (lambda u, v: X(u, g.c + v)) if g.axis == "x" else (lambda u, v: X(g.c + v, u))
        cur = lo
        for a, b, sill, top, o in sorted(g.ops, key=lambda o: o[0]) + [(hi, hi, 0, 0, None)]:
            if a - cur > .01:
                c.poly([P(cur, -t), P(a, -t), P(a, t), P(cur, t)], WHITE if g.kind == "exterior" else "#c3ccd2")
            if o is not None and hasattr(o, "sill"):
                c.poly([P(a, -t), P(b, -t), P(b, t), P(a, t)], BG, GLASS, 1)
                c.line([P(a, 0), P(b, 0)], GLASS, 2)
            elif o is not None and o.leaf in ("roller", "gate", "lift"):
                c.line([P(a, 0), P(b, 0)], ORANGE, 3)
            cur = b
    for d in f.doors:
        if d.leaf in NO_LEAF:
            continue
        for hinge, al, op in plan.leaves(f, d):
            arc = list(plan.swing(hinge, al, op).exterior.coords)[1:-1]
            c.line([X(*p) for p in arc], ORANGE, 1)
            c.line([X(*hinge), X(hinge[0] + op[0], hinge[1] + op[1])], ORANGE, 2)
    up = "Up"
    for r in f.rooms.values():
        below = k and plan.floors[k - 1].rooms.get(r.name)
        st = r.stair if r.stair and (r.stair.get("top") or r.stair.get("up") or k < len(plan.floors) - 1) else None
        src = st or (below.stair if below and below.stair else None)
        if r.kind != "stair" or not src:
            if r.kind == "stair":
                m = X(*r.c)
                c.text(*m, "Stairs down", max(9, int(S * .34)), ORANGE)
            continue
        cl = f.clear(r)
        n = stair_numbers(src, (r.h if src.get("up") else f.h) if st else plan.floors[k - 1].h, cl)
        dx, dy = {"N": (0, 1), "S": (0, -1), "E": (1, 0), "W": (-1, 0)}[src["dir"]]
        px, py = dy, -dx                       # right-hand side of travel
        bx, by = (cl[0] + cl[2]) / 2, (cl[1] + cl[3]) / 2
        L, W = n["L"], n["W"]
        Q = lambda l, s_: X(bx + dx * (l - L / 2) + px * s_, by + dy * (l - L / 2) + py * s_)
        side = 1 if src.get("first", "r") == "r" else -1
        lanes = [(side * W / 4, 1), (-side * W / 4, -1)] if n["dog"] else [(0, 1)]
        steps = n["n"] // 2 if n["dog"] else n["n"]
        hw = n["width"] / 2
        for mid, way in lanes:
            for i in range(steps):
                l = n["near"] + i * n["going"]
                c.line([Q(l, mid - hw), Q(l, mid + hw)], ORANGE, 1)
        a, b = Q(n["near"], lanes[0][0]), Q(n["near"] + n["run"], lanes[0][0])
        c.line([a, b], ORANGE, 2)
        t = math.atan2(b[1] - a[1], b[0] - a[0])
        c.poly([b, (b[0] - 8 * math.cos(t - .45), b[1] - 8 * math.sin(t - .45)), (b[0] - 8 * math.cos(t + .45), b[1] - 8 * math.sin(t + .45))], ORANGE)
        sz = max(9, int(S * .30))
        m = Q(n["near"] + n["run"] + n["far"] / 2, 0) if n["dog"] else Q(n["near"] + n["run"] / 2, 0)
        if n["dog"]:
            way = up if st else "Down"
            c.text(m[0], m[1], way if brief else f"{way} {n['rise'] * n['n']:.1f} m, {n['n']} steps", sz, ORANGE)
    for r in f.rooms.values():
        if r.kind == "stair" or r.name.startswith("Lift ") and r.kind == "shaft":
            continue
        a, b, e, g = f.clear(r)
        w, h = (e - a) * S, (g - b) * S
        size = min(max(9, int(S * .42)), 17)
        words, lines = r.name.split(" "), [r.name]
        while size > 8 and (max(c.width(l, size) for l in lines) > w - 4 or len(lines) * size * 1.15 > h):
            if len(lines) == 1 and len(words) > 1:
                m = (len(words) + 1) // 2
                lines = [" ".join(words[:m]), " ".join(words[m:])]
            else:
                size -= 1
        if max(c.width(l, size) for l in lines) <= w + 10:
            mx, my = X((a + e) / 2, (b + g) / 2)
            for i, l in enumerate(lines):
                c.text(mx, my + (i - (len(lines) - 1) / 2) * size * 1.15, l, size)
    # size lines
    dm = max(11, int(S * .4))
    rs = f.rooms.values()
    x0, y0, x1, y1 = min(r.x0 for r in rs), min(r.y0 for r in rs), max(r.x1 for r in rs), max(r.y1 for r in rs)
    a, b = X(x0, y0), X(x1, y0)
    c.line([(a[0], a[1] + 22), (b[0], b[1] + 22)], DIM), c.text((a[0] + b[0]) / 2, a[1] + 34, f"{x1 - x0:.1f} m", dm, DIM)
    a, b = X(x0, y0), X(x0, y1)
    c.line([(a[0] - 18, a[1]), (b[0] - 18, b[1])], DIM), c.text(a[0] - 24, (a[1] + b[1]) / 2, f"{y1 - y0:.1f}", dm, DIM, anchor="rm")
    name = f.name.rstrip("*")
    c.text(X(x0, y1)[0], X(x0, y1)[1] - 26, name if brief else f"{name}  -  floor at {f.z:+.2f} m, {f.h:.2f} m to the next level", max(12, min(17, int(S * .5))), WHITE, True, "lm")


def legend(c, S):
    """Scale bar and colours along the bottom edge. Returns where the free space starts."""
    y = c.h - 46
    c.line([(40, y), (40 + 5 * S, y)], WHITE, 3), c.text(46 + 5 * S, y, "5 m", 13, anchor="lm")
    x = 100 + 5 * S
    for col, t in ((WHITE, "outside wall"), ("#c3ccd2", "wood wall"), (GLASS, "window"), (ORANGE, "door and swing, stairs"), (EDGE, "furniture")):
        c.line([(x, y), (x + 22, y)], col, 4), c.text(x + 28, y, t, 13, DIM, anchor="lm")
        x += 46 + c.width(t, 13)
    return x + 10, y


def sheet(plan, out, checks):
    x0, y0, x1, y1 = plan.box
    W, D = x1 - x0, y1 - y0
    n = len(plan.floors)
    S = max(11.0, min(46.0, 1500 / max(W, D * 1.4)))
    pw, ph = W * S + 130, D * S + 110
    cols = max(1, min(n, int(3300 // pw)))
    rows = math.ceil(n / cols)
    w, h = int(max(pw * cols + 60, 980)), int(ph * rows + 210)
    c = Canvas(w, h)
    c.text(40, 40, plan.title, 26, WHITE, True, "lm")
    c.text(40, 70, f"{plan.name}  blueprint v2   not approved yet   {W:.1f} x {D:.1f} m   grid 1 m", 14, DIM, anchor="lm")
    if plan.note:
        c.text(40, 92, plan.note, 14, DIM, anchor="lm")
    for k in range(n):
        panel(c, plan, k, 90 + (k % cols) * pw, 100 + (k // cols + 1) * ph - 70, S)
    x, y = legend(c, S)
    c.text(x, y, checks, 13, DIM, anchor="lm")
    nx = w - 50
    c.poly([(nx, 26), (nx - 9, 54), (nx, 47), (nx + 9, 54)], WHITE), c.text(nx, 68, "N", 14, WHITE, True)
    c.save(os.path.join(out, f"{plan.name}_blueprint_v2"))


def town_book(houses, out, S=22, W=2600, H=1500):
    """Every Mock Town building on its own with all its floors, at one scale, as many to a sheet as fit."""
    pages, x, y, tall = [[]], 40, 110, 0
    for n, h in enumerate(houses, 1):
        x0, y0, x1, y1 = h.plan.box
        pw, ph = (x1 - x0) * S + 74, (y1 - y0) * S + 132
        w = max(pw * len(h.plan.floors), 200)
        if x + w > W - 20:
            x, y, tall = 40, y + tall, 0
        if y + ph > H - 60:
            pages.append([])
            x, y, tall = 40, 110, 0
        pages[-1].append((n, h, x, y, pw, ph))
        x, tall = x + w + 20, max(tall, ph)
    for old in glob.glob(os.path.join(out, "L01_buildings_*")):
        os.remove(old)
    for q in pages:
        a, b = q[0][0], q[-1][0]
        c = Canvas(W, int(max(y + ph for *_, y, _, ph in q)) + 70)
        c.text(40, 36, f"Lane 1 - Mock Town, buildings {a:03d} to {b:03d}", 28, WHITE, True, "lm")
        c.text(40, 68, "blueprint v2   not approved yet   grid 1 m   numbers as on the town map   north is not up here: the map shows how each building is turned", 14, DIM, anchor="lm")
        for n, h, x, y, pw, ph in q:
            title = f"{n:03d}" + (f"  {h.kind.capitalize()}" if h.seed is None else "")
            c.text(x + 40, y + 14, title, 20, WHITE, True, "lm")
            for k in range(len(h.plan.floors)):
                panel(c, h.plan, k, x + 40 + k * pw, y + ph - 58, S, brief=True)
        legend(c, S)
        c.save(os.path.join(out, f"L01_buildings_{a:03d}_to_{b:03d}_blueprint_v2"))


def town_sheet(out, S=15):
    """Street map of the Mock Town with every ground floor, and all 129 house plans in one JSON file."""
    t = town_plots.load()
    c = Canvas(int(240 * S), int(150 * S) + 120)
    X = lambda q: [((x + 120) * S, (75 - y) * S + 100) for x, y in q]

    def fill(g, col, line=None):
        for p in getattr(g, "geoms", [g]):
            if p.geom_type == "Polygon" and not p.is_empty:
                c.poly(X(p.exterior.coords), col, line)
                for i in p.interiors:
                    c.poly(X(i.coords), BG)
    fill(t.street, "#2b3338"), fill(t.carriage, "#3a444a"), fill(town_plots.PLAZA, "#46525a")
    for x in range(-110, 111, 10):
        c.line(X([(x, -74), (x, 74)]), GRID5, 1)
    for y in range(-70, 71, 10):
        c.line(X([(-119, y), (119, y)]), GRID5, 1)
    bad = nd = ns = 0
    data = []
    for n, h in enumerate(t.houses, 1):
        b, d, s = h.plan.check()
        layout(h.plan)
        bad, nd, ns = bad + len(b), nd + d, ns + s
        fill(h.shape, FILL, WHITE)
        for r in h.plan.floors[0].rooms.values():
            c.poly(X(h.to_lane([(r.x0, r.y0), (r.x1, r.y0), (r.x1, r.y1), (r.x0, r.y1)])), None, "#c3ccd2")
        for d in h.doors:
            fill(d, ORANGE)
        p, (x0, y0, x1, y1) = h.shape.centroid, h.plan.box
        lv = sum(f.name != "Roof" for f in h.plan.floors)
        (x, y), = X([(p.x, p.y)])
        c.text(x, y - 7, h.kind.upper() if h.seed is None else h.plan.name[-3:], 14, WHITE, True), c.text(x, y + 9, f"{lv} floor{'s' if lv > 1 else ''}", 11, DIM)
        data.append(dict(name=h.plan.name, kind=h.kind, x=h.x, y=h.y, deg=h.deg, size=[round(x1 - x0, 2), round(y1 - y0, 2)], levels=lv, plan=h.plan.json()))
    sizes = len({tuple(q["size"]) for q in data})
    c.text(30, 36, "Lane 1 - Mock Town", 28, WHITE, True, "lm")
    c.text(30, 68, f"L01_mock_town  blueprint v2   not approved yet   {len(data)} buildings, {sizes} different sizes   grid 10 m   orange: outside doors and their swing   rule check: {nd} doors and {ns} stair flights, {'all pass' if not bad else str(bad) + ' breaks'}", 16, DIM, anchor="lm")
    c.line([(30, c.h - 24), (30 + 20 * S, c.h - 24)], WHITE, 3), c.text(40 + 20 * S, c.h - 24, "20 m", 14, anchor="lm")
    c.poly([(c.w - 50, 20), (c.w - 60, 50), (c.w - 50, 43), (c.w - 40, 50)], WHITE), c.text(c.w - 50, 64, "N", 15, WHITE, True)
    c.save(os.path.join(out, "L01_mock_town_blueprint_v2"))
    with open(os.path.join(out, "L01_mock_town_blueprint_v2.json"), "w") as f:
        json.dump({"building": "Lane 1 - Mock Town", "version": 2, "approved": False, "houses": data}, f, separators=(",", ":"))
    town_book(t.houses, out)


def main(out, only=()):
    os.makedirs(out, exist_ok=True)
    for p in all_plans():
        if only and not any(o in p.name for o in only):
            continue
        bad, nd, ns = p.check()
        layout(p)
        txt = f"rule check: {nd} doors and {ns} stair flights, {'all pass' if not bad else str(len(bad)) + ' breaks'}"
        sheet(p, out, txt)
        with open(os.path.join(out, f"{p.name}_blueprint_v2.json"), "w") as f:
            json.dump(p.json(), f, separators=(",", ":"))
    if not only or any(o in "L01_mock_town" for o in only):
        town_sheet(out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
