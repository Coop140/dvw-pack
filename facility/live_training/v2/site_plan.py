"""The whole area on one sheet: roads, lanes, gates and every building outline.

build.py writes the layout file with collect(). Drawing it needs no Blender:
python site_plan.py out/layout.json <out_dir>
"""
import json
import os
import sys
from shapely.geometry import LineString, box
from sheets import BG, DIM, GRID5, ORANGE, WHITE, Canvas

PLOT = (0, 0, 272, 617)                                # metres: x to the east, z to the south from the north-west corner
ROAD, PAD, LANE, HOUSE, WALL, FENCE = "#3a444a", "#2b3338", "#171d21", "#c3ccd2", "#93a1ab", "#5d6a73"
S, TOP, SIDE = 4, 150, 640                             # pixels per metre, title height, list width


def collect(s, info, lanes, gates, matrix):
    """Everything on the ground in plot metres, taken from the finished build."""
    from kit import LINES
    from mathutils import Vector
    vec = lambda p: Vector((*p[:2], 0))
    r = lambda p: [round(p[0], 2), round(-p[1], 2)]    # Blender y points north, z on the plan points south
    out = dict(plot=PLOT, approved=False, roads=[dict(width=w, points=[r(q) for q in p]) for p, w, _ in s.roads], lanes=[], buildings=[], pads=[])
    for n, d in info.items():
        M, (a, b, o) = matrix(n), gates(n)
        x, z, w, dp, turn, side, _ = lanes[n]
        at = lambda p: r(M @ vec(p))
        c = [at((i * w / 2, j * dp / 2)) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        out["lanes"].append(dict(number=n, name=d["name"], centre=[x, z], size=[w, dp], turn=turn, corners=c, entry=at(a), exit=at(b), start=at(d["start"]), outward=[round(v, 3) for v in (M.to_3x3() @ vec(o))[:2]]))
    for name, T, plan in s.prints:
        rooms = [q for q in plan.floors[0].rooms.values() if q.kind != "open"]
        out["buildings"].append(dict(name=name, lane=int(name[1:3]), floors=sum(f.name != "Roof" and any(q.kind not in ("open", "shaft") for q in f.rooms.values()) for f in plan.floors), below=name.endswith("tunnels"),
                                     rooms=[[r(T @ vec(p)) for p in ((q.x0, q.y0), (q.x1, q.y0), (q.x1, q.y1), (q.x0, q.y1))] for q in rooms]))
    out["walls"], out["fences"] = [[r(M @ vec(p)) for p in q] for k, M, q in LINES if k == "wall"], [[r(M @ vec(p)) for p in q] for k, M, q in LINES if k == "fence"]
    for M, shape, _ in s.pads:
        for g in getattr(shape, "geoms", [shape]):
            out["pads"].append([r(M @ vec(p)) if M else r(p) for p in g.exterior.coords])
    return out


def draw(d, path):
    w, h = PLOT[2], PLOT[3]
    c = Canvas(int(w * S) + SIDE + 100, int(h * S) + TOP + 60)
    X = lambda p: (50 + p[0] * S, TOP + p[1] * S)
    for i in range(0, w + 1, 20):
        c.line([X((i, 0)), X((i, h))], GRID5, 1)
    for i in range(0, h + 1, 20):
        c.line([X((0, i)), X((w, i))], GRID5, 1)
    for q in d["lanes"]:
        c.poly([X(p) for p in q["corners"]], LANE, "#4a565e", 2)
    for p in d["pads"]:
        c.poly([X(q) for q in p], PAD)
    for q in d["roads"]:                               # piece by piece, so a loop keeps its middle
        p = list(LineString(q["points"]).simplify(.06).coords)
        for a, b in zip(p, p[1:]):
            g = LineString([a, b]).buffer(q["width"] / 2, quad_segs=4).intersection(box(*PLOT))
            if not g.is_empty:
                c.poly([X(v) for v in g.exterior.coords], ROAD)
    for k, col, wd in (("fences", FENCE, 1), ("walls", WALL, 2)):
        for q in d[k]:
            c.line([X(p) for p in q], col, wd)
    for b in d["buildings"]:
        for q in b["rooms"]:
            if b["below"]:
                c.line([X(p) for p in q + q[:1]], DIM, 1)
            else:
                c.poly([X(p) for p in q], HOUSE)
        if not b["below"]:
            for q in b["rooms"]:
                c.line([X(p) for p in q + q[:1]], BG, 1)
    c.poly([X(p) for p in ((0, 0), (w, 0), (w, h), (0, h))], None, WHITE, 2)
    c.text(50, 44, "Live Training - the whole area", 34, WHITE, True, "lm")
    c.text(50, 88, f"layout v2   not approved yet   {w} x {h} m   11 lanes on one straight gravel road, every lane with its own way in and way out", 17, DIM, anchor="lm")
    c.text(50, 116, f"{sum(not b['below'] for b in d['buildings'])} buildings   grid 20 m   orange: way in   white: way out   grey lines: walls and fences   grey outlines in lane 09: tunnels below ground", 17, DIM, anchor="lm")
    c.text(X((w - 6, 0))[0], X((0, 270))[1], "road to HQ", 17, WHITE, anchor="rm")
    for q in d["lanes"]:
        ox, oy = q["outward"][0], -q["outward"][1]
        for g, col, sgn in ((q["entry"], ORANGE, -1), (q["exit"], WHITE, 1)):
            (x, y), k = X(g), 17
            dx, dy = ox * sgn, oy * sgn
            c.poly([(x + dx * k, y + dy * k), (x - dx * k * .3 - dy * k * .8, y - dy * k * .3 + dx * k * .8), (x - dx * k * .3 + dy * k * .8, y - dy * k * .3 - dx * k * .8)], col)
        x, y = X(min(q["corners"], key=lambda p: p[0] + p[1]))
        c.poly([(x, y), (x + 54, y), (x + 54, y + 40), (x, y + 40)], BG, WHITE, 2), c.text(x + 27, y + 20, f"{q['number']:02d}", 26, WHITE, True)
    lx, y = 50 + w * S + 60, TOP + 20
    for q in d["lanes"]:
        n = [b for b in d["buildings"] if b["lane"] == q["number"] and not b["below"]]
        c.text(lx, y, f"{q['number']:02d}", 34, WHITE, True, "lm"), c.text(lx + 74, y - 8, q["name"], 24, WHITE, True, "lm")
        c.text(lx + 74, y + 20, f"{q['size'][0]:g} x {q['size'][1]:g} m   {len(n)} building{'s' if len(n) != 1 else ''}, up to {max(b['floors'] for b in n)} floor{'s' if max(b['floors'] for b in n) > 1 else ''}", 17, DIM, anchor="lm")
        y += 84
    c.line([(lx, y + 40), (lx + 50 * S, y + 40)], WHITE, 4), c.text(lx + 50 * S + 14, y + 40, "50 m", 18, anchor="lm")
    c.poly([(lx + 340, y + 10), (lx + 326, y + 52), (lx + 340, y + 42), (lx + 354, y + 52)], WHITE), c.text(lx + 340, y + 70, "N", 20, WHITE, True)
    c.save(path)


if __name__ == "__main__":
    with open(sys.argv[1]) as f:
        layout = json.load(f)
    os.makedirs(sys.argv[2], exist_ok=True)
    draw(layout, os.path.join(sys.argv[2], "L00_site_plan_v2"))
    with open(os.path.join(sys.argv[2], "L00_site_plan_v2.json"), "w") as f:
        json.dump(layout, f, separators=(",", ":"))
