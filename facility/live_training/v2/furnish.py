"""Puts main furniture in every room: against the walls, facing in, never blocking a door or a walkway.

The choice comes from the room's name. Results are cached per plan, so copies of a house match,
and written into the plan's objects for the JSON.
"""
import math
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
import props as P
from kit import TR, add, proto, rng

# key: (function, arguments, width, depth in front of the wall, y of the back edge, height)
IT = {
    "bed": (P.bed, {"w": 1.5}, 1.56, 2.10, 1.05, .6), "bed1": (P.bed, {"w": .95}, 1.0, 2.10, 1.05, .6), "bunk": (P.bunk, {}, .95, 2.05, 1.02, 1.8), "mattress": (P.mattress, {}, .95, 2.0, 1.0, .3),
    "wardrobe": (P.wardrobe, {"w": 1.2}, 1.2, .64, .58, 2.05), "closet": (P.wardrobe, {"w": .9}, .9, .64, .58, 2.05), "chest": (P.chest, {}, 1.05, .56, 0, .56), "sideboard": (P.sideboard, {}, 1.65, .46, 0, .75), "tv": (P.tv_set, {}, 1.55, .46, 0, 1.45),
    "desk": (P.desk_set, {}, 1.45, 1.30, .38, 1.1), "desk2": (P.desk_set, {"w": 1.8}, 1.85, 1.30, .38, 1.1), "sofa": (P.sofa, {"w": 2.0}, 2.0, .92, .45, .85), "sofa1": (P.sofa, {"w": .85}, .85, .92, .45, .85), "lounge": (P.lounge, {}, 3.7, 2.1, 1.4, .85),
    "shelf": (P.shelf, {"w": 1.6}, 1.6, .44, .22, 2.0), "shelf1": (P.shelf, {"w": 1.0}, 1.0, .44, .22, 2.0), "shelf3": (P.shelf, {"w": 2.4}, 2.4, .44, .22, 2.0), "lockers": (P.lockers, {}, 1.62, .52, 0, 1.85), "bench": (P.bench, {}, 1.65, .5, .27, .9),
    "kitchen": (P.kitchen_run, {"w": 2.4}, 2.42, .64, .6, .92), "kitchen3": (P.kitchen_run, {"w": 3.6}, 3.62, .64, .6, .92), "kitchen1": (P.kitchen_run, {"w": 1.8}, 1.82, .64, .6, .92),
    "wc": (P.toilet, {}, .42, .62, .16, .8), "basin": (P.basin, {}, .60, .46, 0, .9), "tub": (P.tub, {}, 1.72, .74, 0, .55), "shower": (P.shower, {}, .92, .92, 0, 2.0), "stall": (P.stall_wc, {}, .92, 1.46, 0, 2.0), "urinal": (P.urinal, {}, .5, .34, 0, 1.15),
    "washer": (P.washer, {}, .64, .62, 0, .85), "workbench": (P.workbench, {}, 2.0, .72, 0, .95), "reception": (P.reception, {"w": 2.6}, 2.7, 1.3, .95, 1.16),
    "lathe": (P.lathe, {}, 2.26, .78, .32, 1.45), "press": (P.press, {}, 1.66, 1.20, .64, 2.8), "mill": (P.mill, {}, 1.44, 1.24, .64, 2.16), "drill": (P.drill, {}, .54, .86, .44, 1.78),
    "stock": (P.stock_rack, {}, 3.02, .60, .04, 1.9), "cabinet": (P.tool_cabinet, {}, .82, .52, .01, 1.03), "generator": (P.generator, {}, 2.85, 1.2, .8, 2.05), "boiler": (P.boiler, {}, 3.0, 1.9, 1.0, 3.0), "crate": (P.crate, {}, .96, .96, .50, .9), "drum": (P.drum, {}, .62, .62, .32, .88), "tyres": (P.tyres, {}, .7, .7, .35, .9),
    "ac": (P.roof_plant, {}, 2.3, 1.5, .8, 1.6), "server": (P.lockers, {"n": 3}, 1.22, .52, 0, 1.85), "pallet": (P.pallet, {"load": 2}, 1.25, 1.05, .52, .9),
}
# key: (function, arguments, width, depth) stands in the open
MID = {"dine2": (P.dining, {"n": 1, "w": .8, "d": .8}, .9, 1.9), "dine4": (P.dining, {}, 1.5, 1.95), "dine6": (P.dining, {"w": 1.8, "n": 2, "ends": True}, 2.6, 1.95), "meet8": (P.dining, {"w": 2.8, "d": 1.1, "n": 3, "ends": True}, 3.6, 2.2), "meet12": (P.dining, {"w": 4.2, "d": 1.2, "n": 5, "ends": True}, 5.0, 2.3),
       "round": (P.round_table, {}, 1.9, 1.9), "pupils": (P.school_desk, {}, 1.3, 1.25), "counter": (P.shop_counter, {}, 2.0, 1.5), "rug": (P.rug, {}, 2.4, 1.6), "casting": (P.casting, {}, 1.6, 1.5), "skid": (P.pump_skid, {}, 3.24, 1.08),
       "engine": (P.ship_engine, {}, 4.4, 1.6), "bridge": (P.bridge_console, {}, 5.2, 1.1), "helm": (P.helm_chair, {}, .7, .7)}
# rows that stand in the middle of a hall: (building, room): [(piece, x, y, turn)]
ROWS = {("L10_warehouse_b", "Machine shop"): [*(("lathe", 11.6, y, 90) for y in (6.6, 9.4, 15.8, 18.6)), *(("mill", 22.4, y, 270) for y in (7.2, 9.6, 12.0, 14.4)), ("casting", 17, 15.55, 90), ("pallet", 14, 7.4, 90), ("pallet", 20, 10.6, 90), ("cabinet", 14.6, 16.6, 90), ("cabinet", 19.4, 7.2, 270)],
        ("L11_ship", "Engine room"): [("engine", -36.4, 0, 0)], ("L11_ship", "Engine room fwd"): [("generator", -30.6, 3.7, 0), ("generator", -27.5, 3.7, 0)],
        ("L11_ship", "Wheelhouse"): [("bridge", -27.35, 0, 270), ("helm", -28.45, .95, 270), ("helm", -28.45, -1.4, 270)],
        ("L09_tunnels", "Loading bay"): [*(("pallet", -4.3, y, 90) for y in (-27.2, -25.6, -24.0)), ("pallet", -2.4, -27.7, 0), ("crate", 1.0, -27.9, 0), ("crate", 2.1, -27.9, 0)],
        ("L10_warehouse_b", "Assembly"): [("skid", 30.8, 23.6, 0), ("skid", 37.2, 23.6, 180), ("skid", 35.4, 13.2, 90), ("skid", 41.8, 13.2, 270), ("cabinet", 34.0, 24.0, 0), ("cabinet", 37.2, 13.2, 90)]}


SMALLER = {"kitchen3": "kitchen", "kitchen": "kitchen1", "kitchen1": "chest", "bed": "bed1", "shelf3": "shelf", "shelf": "shelf1", "wardrobe": "closet", "tub": "shower", "lounge": "sofa", "sofa": "sofa1", "desk2": "desk", "desk": "shelf1", "lockers": "closet", "workbench": "shelf"}


def wants(plan, r, a, rg):
    """(against the wall, in the middle) for a room of clear area a."""
    n, L = r.name.lower(), plan.name[:3]
    has = lambda *k: any(q in n for q in k)
    if r.kind in ("hall", "stair", "shaft", "open") or a < 1.6:
        return [], []
    if L == "L08":                                        # village: low furniture on the floor
        if has("room"):
            return ["mattress"] * (1 + (a > 18)) + ["chest"] + (["shelf1"] if rg.random() < .4 else []), ["rug"]
        if has("kitchen"):
            return ["shelf1", "chest"], []
        if has("shop"):
            return ["shelf3", "shelf", "shelf"], []
        return (["chest", "shelf1"] if has("store") else []), []
    if L == "L11":
        if has("crew", "officer", "engineer", "pilot"):
            return ["bed1", "desk", "closet"], []
        if has("captain"):
            return ["bed", "desk2", "wardrobe", "sofa"], []
        if has("hospital"):
            return ["bed1", "shelf1", "basin"], []
        if has("mess", "day room"):
            return ["sideboard"], ["dine6", "dine4"]
        if has("galley"):
            return ["kitchen", "kitchen1"], []
        if has("laundry"):
            return ["washer"] * 4, []
        if has("changing"):
            return ["lockers", "lockers"], []
        if has("wheelhouse"):
            return ["shelf1"], []
        if has("engine room fwd"):
            return ["server", "server"], []
        if has("engine room"):
            return ["workbench", "drum", "drum"], []
        if has("control", "office"):
            return ["desk", "shelf1", "server"], []
        if has("chart"):
            return ["desk2", "shelf1"], []
        if has("pump"):
            return ["server", "drum", "drum"], []
        return (["shelf", "shelf", "crate"] if has("store") else []), []
    if has("main bed", "bed 1", "guest room", "bed 6", "chief") and a > 9:
        return ["bed", "wardrobe"] + (["desk"] if a > 15 else []) + (["sideboard"] if a > 18 else []), []
    if has("bed", "sacristy", "cell", "holding", "pilot") and not has("lobby"):
        if has("cell"):
            return ["bunk"] * (2 if a > 20 else 1) + ["wc"], []
        return (["bed", "closet"] if a > 10.5 else ["bed1", "closet"]) + (["desk"] if a > 12 else []), []
    if has("bunk"):
        return ["bunk"] * 6 + ["lockers"] * 2, ["dine4"]
    if has("bath", "ensuite", "wash"):
        return ["wc", "basin"] + (["tub"] if a > 5 else ["shower"] if a > 3.4 else []), []
    if has("wc", "latrine"):
        if a < 6:
            return ["wc", "basin"], []
        return ["stall"] * min(5, int(a / 5)) + ["basin"] * min(4, 1 + int(a / 8)) + (["urinal"] * 3 if " men" in n else []), []
    if has("living", "family", "front room", "porch room", "media", "vip"):
        if has("vip"):
            return ["sofa"] * 4, ["round"] * 3
        return (["lounge", "tv"] if a > 15 else ["sofa", "tv"]) + (["sideboard"] if a > 22 else []), (["dine4"] if a > 30 else [])
    if has("kitchen", "galley"):
        return (["kitchen3"] if a > 13 else ["kitchen"] if a > 6 else ["kitchen1"]) + (["kitchen", "kitchen", "shelf"] if a > 24 else []), (["dine4"] if 10 < a else ["dine2"] if a > 8.5 else [])
    if has("dining", "canteen", "restaurant", "mess"):
        k = max(1, int(a / 11))
        return ["sideboard"], ["dine6" if a < 20 else "dine4"] * min(k, 9)
    if has("bar and lounge"):
        return ["sofa", "sofa"], ["round"] * 6
    if has("meeting", "planning", "command", "drawing"):
        if has("drawing"):
            return ["desk2"] * 6 + ["shelf", "shelf"], []
        return ["sideboard"] + (["shelf", "server"] if has("command") else []), ["meet12" if a > 34 else "meet8" if a > 16 else "dine6"]
    if has("open office"):
        return ["desk"] * 10 + ["shelf"] * 2, []
    if has("office", "study", "manager", "accounts", "security", "guard", "control", "staff", "radio", "dressing", "backstage", "sacristy"):
        k = max(1, min(4, int(a / 9)))
        return ["desk"] * k + ["shelf1" if a < 10 else "shelf"] + (["sofa"] if a > 20 else []) + (["server"] if has("radio", "security", "control") else []), []
    if has("reception"):
        return ["reception", "sofa"], []
    if has("lockers", "locker room", "changing", "cloakroom"):
        return ["lockers"] * max(2, int(a / 7)) + ["bench"], []
    if has("laundry"):
        return ["washer", "washer", "shelf1"], []
    if has("classroom"):
        return ["shelf", "sideboard"], ["pupils"] * min(16, int(a / 3.4))
    if has("library"):
        return ["shelf3"] * 5, ["dine4"] * 2
    if has("council"):
        return ["sideboard", "sideboard", "shelf"], ["meet12"]
    if has("front desk"):
        return ["reception", "bench", "bench"], []
    if n.startswith("shop"):
        return ["shelf3", "shelf3", "shelf", "shelf1"], ["counter"] if a > 9 else []
    if has("lobby") and L == "L01":
        return ["bench"] if a > 8 else [], []
    if has("machine shop"):
        return ["press"] * 2 + ["stock"] * 2 + ["workbench"] * 4 + ["drill"] * 3 + ["cabinet"] * 2, []
    if has("assembly"):
        return ["stock"] + ["workbench"] * 4 + ["drill", "cabinet", "cabinet", "crate", "crate", "pallet", "pallet"], []
    if has("workshop", "garage", "paint"):
        return ["workbench", "shelf", "tyres", "drum"] + (["workbench", "crate", "shelf"] if a > 30 else []), []
    if has("boiler"):
        return ["boiler", "workbench", "drum"], []
    if has("generator"):
        return ["generator"] + (["shelf"] if a > 12 else []), []
    if has("air plant"):
        return ["ac", "server"], []
    if has("armoury", "store", "pantry", "luggage", "housekeeping", "closet", "wardrobe", "stairs", "loading", "goods", "cold", "tool", "print", "parts", "water", "box room"):
        k = max(1, min(6, int(a / 6)))
        return ["shelf" if a > 4.5 else "shelf1"] * k + (["crate"] if a > 14 else []), []
    if has("room ", "room\u00a0"):                       # hotel and guest rooms
        return ["bed", "desk", "sofa1"], []
    return [], []


_cache = {}


def layout(plan):
    if plan.name in _cache:
        return _cache[plan.name]
    out = []
    for k, f in enumerate(plan.floors):
        stop, tall, pts = {}, {}, {}
        for d in f.doors:
            for n in (d.a, d.b):
                if n == "out":
                    continue
                g, r = d.seg, f.rooms[n]
                into = 1 if (r.c[1] > g.c if g.axis == "x" else r.c[0] > g.c) else -1
                a, b, e0, e1 = d.at - d.w / 2 - .12, d.at + d.w / 2 + .12, g.c, g.c + into * (g.t / 2 + 1.08)
                q = box(a, min(e0, e1), b, max(e0, e1)) if g.axis == "x" else box(min(e0, e1), a, max(e0, e1), b)
                stop.setdefault(n, []).append(q)
                e = g.c + into * (g.t / 2 + .60)
                pts.setdefault(n, []).append((d.at, e) if g.axis == "x" else (e, d.at))
            if d.leaf in ("leaf", "pair") and not (d.b == "out" and d.swing_out):
                for h, al, op in plan.leaves(f, d):
                    stop.setdefault(d.a, []).append(plan.swing(h, al, op).buffer(.05))
        for p in f.nowall:                              # openings with no wall stay open
            a, b = [f.rooms[n] for n in p]
            q = box(a.x0, a.y0, a.x1, a.y1).buffer(.01).intersection(box(b.x0, b.y0, b.x1, b.y1).buffer(.01))
            for r in (a, b):
                if r.kind in ("room",) and min(r.x1 - r.x0, r.y1 - r.y0) < 6:
                    stop.setdefault(r.name, []).append(q.buffer(.9, cap_style=3))
                m = q.centroid
                v = (r.c[0] - m.x, r.c[1] - m.y)
                l = math.hypot(*v) or 1
                pts.setdefault(r.name, []).append((m.x + v[0] / l * .65, m.y + v[1] / l * .65))
        for w in f.wins:
            for c, g in zip(w.at, w.seg):
                q = LineString([(c - w.w / 2, g.c), (c + w.w / 2, g.c)] if g.axis == "x" else [(g.c, c - w.w / 2), (g.c, c + w.w / 2)]).buffer(.45, cap_style=2)
                tall.setdefault(w.room, []).append((w.sill, q))
        for r in f.rooms.values():
            c = f.clear(r)
            a = (c[2] - c[0]) * (c[3] - c[1])
            rg = rng("furnish", plan.name, k, r.name)
            wall, mid = wants(plan, r, a, rg)
            rows = ROWS.get((plan.name, r.name), ())
            if not wall and not mid and not rows:
                continue
            full, no = box(*c), unary_union(stop.get(r.name, [])) if stop.get(r.name) else Polygon()
            used, ps = [], pts.get(r.name, [])

            def fits(q):
                if not full.buffer(1e-4).contains(q) or q.intersection(no).area > 1e-3 or any(q.buffer(.03).intersects(u) for u in used):
                    return False
                free = full.difference(unary_union(used + [q])).buffer(-.40)
                parts = list(getattr(free, "geoms", [free]))
                if not ps:
                    return True
                return any(all(p.distance(Point(*v)) < .42 for v in ps) for p in parts if not p.is_empty)

            for key, x, y, deg in rows:
                w, d, back = IT[key][2:5] if key in IT else (*MID[key][2:4], MID[key][3] / 2)
                s, t = round(math.sin(math.radians(deg))), round(math.cos(math.radians(deg)))
                q = Polygon([(x + u * t - v * s, y + u * s + v * t) for u, v in ((-w / 2, back - d), (w / 2, back - d), (w / 2, back), (-w / 2, back))])
                assert fits(q), f"{plan.name}, {r.name}: no room for {key} at {x}, {y}"
                used.append(q), out.append((k, r.name, key, x, y, f.z, deg))
            todo = list(wall)
            while todo:
                key = todo.pop(0)
                fn, kw, w, d, back, h = IT[key]
                n0 = len(used)
                cand = []
                for side, L, n, p0 in (("S", c[2] - c[0], (0, 1), (c[0], c[1])), ("N", c[2] - c[0], (0, -1), (c[0], c[3])), ("W", c[3] - c[1], (1, 0), (c[0], c[1])), ("E", c[3] - c[1], (-1, 0), (c[2], c[1]))):
                    if L < w + .02:
                        continue
                    m = max(1, int((L - w) / .3))
                    pref = rg.random() * .5 + (0 if key not in ("bed", "bed1") else .8 if any(abs((v[0] - p0[0]) * n[0] + (v[1] - p0[1]) * n[1]) < .8 for v in ps) else 0)
                    for i in range(m + 1):
                        u = w / 2 + (L - w) * i / m
                        corner = min(u - w / 2, L - w / 2 - u)
                        s = pref + (corner * .12 if key not in ("bed", "sofa", "lounge", "tv", "meet") else abs(u - L / 2) * .15)
                        cand.append((s, u, n, p0, side))
                for s, u, n, p0, side in sorted(cand, key=lambda q: q[0]):
                    t = (1, 0) if side in "SN" else (0, 1)
                    x, y = p0[0] + t[0] * u, p0[1] + t[1] * u
                    e = .02
                    q = box(*[f_(v1, v2) for v1, v2, f_ in ((x - t[0] * w / 2 + n[0] * e, x + t[0] * w / 2 + n[0] * (d + e), min), (y - t[1] * w / 2 + n[1] * e, y + t[1] * w / 2 + n[1] * (d + e), min), (x - t[0] * w / 2 + n[0] * e, x + t[0] * w / 2 + n[0] * (d + e), max), (y - t[1] * w / 2 + n[1] * e, y + t[1] * w / 2 + n[1] * (d + e), max))])
                    if any(h > sill + .05 and q.intersects(wq) for sill, wq in tall.get(r.name, [])) or not fits(q):
                        continue
                    used.append(q)
                    deg = math.degrees(math.atan2(n[0], -n[1]))
                    out.append((k, r.name, key, x + n[0] * (back + e), y + n[1] * (back + e), f.z, deg))
                    break
                if len(used) == n0 and key in SMALLER:
                    todo.insert(0, SMALLER[key])
            for key in mid:
                fn, kw, w, d = MID[key]
                best = None
                for deg in (0, 90):
                    a_, b_ = (w, d) if deg == 0 else (d, w)
                    nx, ny = int((c[2] - c[0] - a_ - .5) / .35), int((c[3] - c[1] - b_ - .5) / .35)
                    for i in range(max(0, nx) + 1):
                        for j in range(max(0, ny) + 1):
                            x, y = c[0] + a_ / 2 + .25 + i * .35, c[1] + b_ / 2 + .25 + j * .35
                            q = box(x - a_ / 2, y - b_ / 2, x + a_ / 2, y + b_ / 2)
                            if key == "rug":
                                if q.intersection(no).area > .01 or not full.contains(q):
                                    continue
                                s = -Point(x, y).distance(Point(*r.c))
                            else:
                                s = min([Point(x, y).distance(u) for u in used] + [2.2]) - .15 * Point(x, y).distance(Point(*r.c)) / 3 + rg.random() * .02
                                if len(mid) > 2:       # many tables: keep them on a grid
                                    s = -(j * 100 + i) / 1000
                            if best is None or s > best[0]:
                                if key == "rug" or fits(q):
                                    best = (s, x, y, deg, q)
                if best:
                    _, x, y, deg, q = best
                    if key != "rug":
                        used.append(q.buffer(.25, join_style=2) if len(mid) > 2 else q)
                    out.append((k, r.name, key, x, y, f.z, deg))
    _cache[plan.name] = out
    for k, n, key, x, y, z, deg in out:
        plan.floors[k].objects.append({"type": "furniture", "at": [round(x, 2), round(y, 2)], "note": key, "deg": round(deg)})
    return out


def furnish(plan, c, M):
    for k, n, key, x, y, z, deg in layout(plan):
        fn, kw = (IT.get(key) or MID[key])[:2]
        add(proto("furn_" + key, fn, **kw), f"furn_{plan.name[:3]}_{key}", c, M @ TR(x, y, z, deg))
    return len(layout(plan))
