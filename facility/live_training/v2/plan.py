"""Floor plans for the Live Training buildings.

A floor is a list of rooms given as rectangles on wall centre-lines (metres, origin at the
south-west corner, +y north). Walls come from the room edges, so a wall can never run past the
outside of the building. The same plan feeds the rule checks, the JSON, the drawn sheet and the
Blender geometry (kit.build_plan).
"""
import json
import math
from collections import defaultdict
from dataclasses import dataclass, field
from shapely.geometry import LineString, Point, Polygon, box

EXT, INT, SLAB = .30, .15, .20
DOOR_W, DOOR_H = 1.00, 2.30          # the game's door opening, never resized
GOING = .27
NO_LEAF = ("arch", "gap", "roller", "lift", "gate")
SIDES = {"N": (0, 1), "S": (0, -1), "E": (1, 0), "W": (-1, 0)}


@dataclass
class Room:
    name: str
    x0: float
    y0: float
    x1: float
    y1: float
    kind: str = "room"               # room | hall | stair | shaft | open (no roof, outside air)
    floor: str = "concrete"
    wall: str = "plaster"
    tall: bool = False               # hall, lobby or shed that is meant to be over 3.0 m high
    stair: dict = None               # {"dir": "N", "type": "dog"|"straight", "near": 1.3, "first": "l"|"r"}
    h: float = None                  # height of the walls when it is not the storey height

    def has(s, x, y):
        return s.x0 < x < s.x1 and s.y0 < y < s.y1

    @property
    def c(s):
        return (s.x0 + s.x1) / 2, (s.y0 + s.y1) / 2


def R(name, x0, y0, x1, y1, kind="room", floor="concrete", wall="plaster", **k):
    return Room(name, x0, y0, x1, y1, kind, floor, wall, **k)


@dataclass
class Door:
    a: str                           # swings into a
    b: str                           # "out" for outside
    at: float = None                 # centre, measured along the wall axis
    side: str = None                 # N/S/E/W face of room a, only needed when unclear
    w: float = DOOR_W
    h: float = DOOR_H
    hinge: str = "lo"                # end of the opening the hinge sits on (lo/hi coordinate)
    leaf: str = "leaf"               # leaf | pair | arch (no leaf) | gap (no wall) | roller | lift
    ang: float = 0                   # how far it stands open in the pictures, degrees
    rule: str = ""
    swing_out: bool = False          # outside doors: True swings out of the building
    seg: object = None


@dataclass
class Win:
    room: str
    side: str
    at: object = 1                   # list of centres, or a count to space evenly
    w: float = 1.2
    sill: float = .9
    top: float = 2.1
    kind: str = "casement"
    seg: object = None


@dataclass
class Seg:
    p: tuple
    q: tuple
    axis: str                        # x or y
    lo: str                          # room on the low side (south of an x wall, west of a y wall)
    hi: str
    t: float
    kind: str
    off: list = field(default_factory=lambda: [0, 0, False, False])   # end offsets, end caps
    ops: list = field(default_factory=list)

    @property
    def u0(s):
        return s.p[0] if s.axis == "x" else s.p[1]

    @property
    def u1(s):
        return s.q[0] if s.axis == "x" else s.q[1]

    @property
    def c(s):
        return s.p[1] if s.axis == "x" else s.p[0]


class Floor:
    def __init__(s, name, z, h, rooms, doors=(), wins=(), objects=(), nowall=(), ext=EXT, int_=INT, thick=None):
        s.name, s.z, s.h = name, z, h
        s.rooms = {r.name: r for r in rooms}
        assert len(s.rooms) == len(rooms), f"{name}: two rooms share a name"
        s.doors, s.wins, s.objects = [Door(*d) if isinstance(d, tuple) else d for d in doors], list(wins), list(objects)
        s.nowall = {frozenset(p) for p in nowall}
        s.ext, s.int, s.thick = ext, int_, {frozenset(k): v for k, v in (thick or {}).items()}
        s.segs = []
        s._walls()
        s._openings()

    def at(s, x, y):
        for r in s.rooms.values():
            if r.has(x, y):
                return r.name
        return None

    def _walls(s):
        e = 1e-4
        rs = list(s.rooms.values())
        for axis in "xy":
            lines = defaultdict(set)
            for r in rs:
                for c in ((r.y0, r.y1) if axis == "x" else (r.x0, r.x1)):
                    lines[round(c, 4)] |= {round(v, 4) for v in ((r.x0, r.x1) if axis == "x" else (r.y0, r.y1))}
            for c, us in lines.items():
                us = sorted(us)
                for u0, u1 in zip(us, us[1:]):
                    m = (u0 + u1) / 2
                    lo, hi = (s.at(m, c - e), s.at(m, c + e)) if axis == "x" else (s.at(c - e, m), s.at(c + e, m))
                    if lo == hi or frozenset((lo, hi)) in s.nowall:
                        continue
                    out = [n is None or s.rooms[n].kind == "open" for n in (lo, hi)]
                    ext = any(out) and not all(out)
                    t = s.thick.get(frozenset((lo, hi)), s.ext if ext or all(out) else s.int)
                    p, q = ((u0, c), (u1, c)) if axis == "x" else ((c, u0), (c, u1))
                    s.segs.append(Seg(p, q, axis, lo, hi, t, "exterior" if ext else "interior"))
        nodes = defaultdict(dict)
        for g in s.segs:
            nodes[g.p]["R" if g.axis == "x" else "U"] = g
            nodes[g.q]["L" if g.axis == "x" else "D"] = g
        for g in s.segs:
            for end, pt in ((0, g.p), (1, g.q)):
                n = nodes[pt]
                if g.axis == "x":
                    through = "L" in n and "R" in n
                    vs = [n[k] for k in "UD" if k in n]
                    if not through and len(vs) == 2:
                        g.off[end] = -max(v.t for v in vs) / 2
                    elif not through and len(vs) == 1:
                        g.off[end], g.off[2 + end] = vs[0].t / 2, True
                    elif not through:
                        g.off[2 + end] = True
                else:
                    hs = [n[k] for k in "LR" if k in n]
                    if hs and not ("U" in n and "D" in n and len(hs) == 1):
                        g.off[end] = -max(v.t for v in hs) / 2
                    elif not hs and not ("U" in n and "D" in n):
                        g.off[2 + end] = True

    def wall_h(s, g):
        if getattr(g, "top", None):
            return g.top
        rs = [s.rooms[n] for n in (g.lo, g.hi) if n]
        every = len(rs) == 1 or all(r.h for r in rs) or any(r.h and r.kind == "stair" for r in rs)
        return max(r.h or s.h for r in rs) if every else min(r.h or s.h for r in rs) if any(r.kind == "open" for r in rs) else s.h

    def between(s, a, b, side=None):
        a, b = [None if n == "out" else n for n in (a, b)]
        out = []
        for g in s.segs:
            if {g.lo, g.hi} != {a, b}:
                continue
            if side:
                r = a if a else b
                face = ("N" if g.lo == r else "S") if g.axis == "x" else ("E" if g.lo == r else "W")
                if face != side:
                    continue
            out.append(g)
        return out

    def _openings(s):
        for d in s.doors:
            for n in (d.a, d.b):
                assert n == "out" or n in s.rooms, f"{s.name}: door names unknown room {n!r}"
            gs = s.between(d.a, d.b, d.side)
            if d.at is not None:
                gs = [g for g in gs if g.u0 < d.at < g.u1]
            assert gs, f"{s.name}: no wall between {d.a} and {d.b} at {d.at}"
            d.seg = max(gs, key=lambda g: g.u1 - g.u0)
            if d.at is None:
                d.at = (d.seg.u0 + d.seg.u1) / 2
            if d.leaf == "gap":
                d.w, d.h = d.seg.u1 - d.seg.u0, s.h - SLAB
            d.seg.ops.append((d.at - d.w / 2, d.at + d.w / 2, 0, d.h, d))
        for w in s.wins:
            r = s.rooms[w.room]
            gs = [g for g in s.between(w.room, "out", w.side)]
            for o in s.rooms.values():
                if o.kind == "open":
                    gs += s.between(w.room, o.name, w.side)
            assert gs, f"{s.name}: {w.room} has no outside wall on {w.side}"
            if isinstance(w.at, int):
                g = max(gs, key=lambda g: g.u1 - g.u0)
                L = (g.u1 - g.u0) / w.at
                w.at = [g.u0 + L * (i + .5) for i in range(w.at)]
            w.seg = []
            for c in w.at:
                g = [g for g in gs if g.u0 < c < g.u1]
                assert g, f"{s.name}: window of {w.room} at {c} misses the {w.side} wall"
                g[0].ops.append((c - w.w / 2, c + w.w / 2, w.sill, w.top, w))
                w.seg.append(g[0])
            assert r

    def clear(s, r):
        """Room rectangle inside its walls."""
        r = s.rooms[r] if isinstance(r, str) else r
        e = {"N": 0, "S": 0, "E": 0, "W": 0}
        for g in s.segs:
            if r.name in (g.lo, g.hi):
                f = ("N" if g.lo == r.name else "S") if g.axis == "x" else ("E" if g.lo == r.name else "W")
                e[f] = max(e[f], g.t / 2)
        return r.x0 + e["W"], r.y0 + e["S"], r.x1 - e["E"], r.y1 - e["N"]


def stair_numbers(st, h, clear):
    """Steps for a stair rising h inside the clear rectangle. Returns a dict of what gets built."""
    x0, y0, x1, y1 = clear
    d = SIDES[st["dir"]]
    L, W = (y1 - y0, x1 - x0) if d[0] == 0 else (x1 - x0, y1 - y0)
    dog = st.get("type", "dog") == "dog"
    n = round(h / .167)
    if dog and n % 2:
        n += 1
    going = st.get("going", GOING)
    if dog:
        run = (n / 2 - 1) * going
        near = st.get("near", 1.3)
        wid = (W - .10) / 2
        return dict(n=n, rise=h / n, going=going, run=run, near=near, far=L - near - run, width=wid, L=L, W=W, dog=True)
    run = (n - 1) * going
    return dict(n=n, rise=h / n, going=going, run=run, near=st.get("near", 0), far=L - st.get("near", 0) - run, width=W, L=L, W=W, dog=False)


class Plan:
    def __init__(s, name, title, floors, public=True, roof=None, note=""):
        s.name, s.title, s.floors, s.public, s.roof, s.note = name, title, floors, public, roof or {}, note
        xs = [v for f in floors for r in f.rooms.values() for v in (r.x0, r.x1)]
        ys = [v for f in floors for r in f.rooms.values() for v in (r.y0, r.y1)]
        s.box = min(xs), min(ys), max(xs), max(ys)
        for k, f in enumerate(floors):
            up = floors[k + 1].rooms.values() if k + 1 < len(floors) else []
            for g in f.segs:
                a, b = [f.rooms.get(n) if n else None for n in (g.lo, g.hi)]
                if not a or not b or bool(a.h) == bool(b.h) or "open" in (a.kind, b.kind) or "stair" in (a.kind, b.kind):
                    continue
                m, e = (g.u0 + g.u1) / 2, (-.2 if a.h is None else .2)
                x, y = (m, g.c + e) if g.axis == "x" else (g.c + e, m)
                if (a.h or b.h) > f.h and not any(r.has(x, y) and r.kind != "open" for r in up):
                    g.top = a.h or b.h

    # ---- door geometry -------------------------------------------------------------------
    def leaves(s, f, d):
        """Every leaf of a door: hinge point, direction along the wall, direction it opens."""
        g = d.seg
        into_lo = (g.lo == (None if d.a == "out" else d.a))
        if d.b == "out" and d.swing_out:
            into_lo = not into_lo
        sgn = -1 if into_lo else 1
        face = g.c + sgn * g.t / 2
        ends = [("lo", d.at - d.w / 2, 1), ("hi", d.at + d.w / 2, -1)]
        if d.leaf != "pair":
            ends = [e for e in ends if e[0] == d.hinge]
        for _, u, dr in ends:
            if g.axis == "x":
                yield (u, face), (dr, 0), (0, sgn)
            else:
                yield (face, u), (0, dr), (sgn, 0)

    def swing(s, hinge, al, op, w=DOOR_W):
        a0, a1 = math.atan2(al[1], al[0]), math.atan2(op[1], op[0])
        d = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
        return Polygon([hinge] + [(hinge[0] + w * math.cos(a0 + d * i / 8), hinge[1] + w * math.sin(a0 + d * i / 8)) for i in range(9)])

    # ---- rules ---------------------------------------------------------------------------
    def check(s):
        bad = []
        nd = ns = 0
        for k, f in enumerate(s.floors):
            tag = f"{s.name}/{f.name}"
            for g in f.segs:
                ops = sorted(g.ops, key=lambda o: o[0])
                lo, hi = g.u0 - min(g.off[0], 0), g.u1 + min(g.off[1], 0)
                for o in ops:
                    if o[4].__class__ is Door and o[4].leaf == "gap":
                        continue
                    if o[0] < lo + .04 or o[1] > hi - .04:
                        bad.append(f"{tag}: opening at {o[0]:.2f}-{o[1]:.2f} runs into the end of wall {g.lo}|{g.hi} {g.u0}-{g.u1}")
                for a, b in zip(ops, ops[1:]):
                    if a[1] > b[0] - .05:
                        bad.append(f"{tag}: openings overlap on wall {g.lo}|{g.hi} at {b[0]:.2f}")
            arcs, hall = [], defaultdict(set)
            for d in f.doors:
                if d.leaf in NO_LEAF:
                    continue
                nd += 1
                if d.leaf == "leaf" and abs(d.w - 1) > 1e-6 or d.leaf == "pair" and abs(d.w - 2) > 1e-6 or abs(d.h - DOOR_H) > 1e-6:
                    bad.append(f"{tag}: door {d.a}|{d.b} is not the game door size")
                kinds = [f.rooms[n].kind for n in (d.a, d.b) if n != "out"]
                if d.leaf == "pair" and ("hall" in kinds or "stair" in kinds) and d.b != "out":
                    bad.append(f"{tag}: double door on a hallway or stair {d.a}|{d.b}")
                into = d.b if d.b == "out" and d.swing_out else d.a
                if d.b == "out" and s.public and not d.swing_out and not d.rule:
                    bad.append(f"{tag}: public outside door {d.a} must swing out")
                if d.b == "out" and not s.public and d.swing_out and not d.rule:
                    bad.append(f"{tag}: house door {d.a} must swing in")
                for hinge, al, op in s.leaves(f, d):
                    arc = s.swing(hinge, al, op)
                    arcs.append((d, arc))
                    if into == "out":
                        continue
                    r = f.rooms[into]
                    c = f.clear(r)
                    if r.kind in ("stair", "shaft"):
                        bad.append(f"{tag}: door {d.a}|{d.b} swings into {r.kind} {r.name}")
                    if not box(*c).buffer(.06).contains(arc):
                        bad.append(f"{tag}: door {d.a}|{d.b} at {d.at:.2f} has no room to swing in {r.name}")
                    if r.kind == "hall":
                        W = min(c[2] - c[0], c[3] - c[1])
                        long_x = c[2] - c[0] >= c[3] - c[1]
                        side = (d.seg.axis == "x") == long_x
                        left = W - DOOR_W if side else W - .05
                        if W < 2.0 - 1e-6 or left < 1.2 - 1e-6:
                            bad.append(f"{tag}: door {d.a}|{d.b} leaves {left:.2f} m clear in hallway {r.name} ({W:.2f} m wide)")
                for n in (d.a, d.b):
                    if n != "out" and f.rooms[n].kind == "hall" and d.b != "out" and "stair" not in kinds:
                        hall[n].add("in" if into == n else "out")
            for n, v in hall.items():
                if len(v) > 1:
                    bad.append(f"{tag}: doors along hallway {n} swing different ways")
            for i, (d, a) in enumerate(arcs):
                for e, b in arcs[i + 1:]:
                    if d is not e and a.intersection(b).area > .01:
                        bad.append(f"{tag}: doors {d.a}|{d.b} and {e.a}|{e.b} hit each other")
            for r in f.rooms.values():
                c = f.clear(r)
                ch = f.h - SLAB
                if r.kind in ("room", "hall") and not r.tall and not 2.4 - 1e-6 <= ch <= 3.0 + 1e-6:
                    bad.append(f"{tag}: ceiling in {r.name} is {ch:.2f} m")
                if min(c[2] - c[0], c[3] - c[1]) < (.9 if r.kind == "shaft" else 1.0) - 1e-6 and r.kind != "open":
                    bad.append(f"{tag}: {r.name} is only {min(c[2] - c[0], c[3] - c[1]):.2f} m wide")
                if r.stair and (r.stair.get("top") or r.stair.get("up") or k < len(s.floors) - 1):
                    ns += 1
                    n = stair_numbers(r.stair, r.h if r.stair.get("up") else f.h, c)
                    a = math.degrees(math.atan2(n["rise"], n["going"]))
                    if not .15 - 1e-6 <= n["rise"] <= .19 + 1e-6 or not 29.5 <= a <= 37:
                        bad.append(f"{tag}: stair {r.name} step {n['rise']:.3f} m, {a:.0f} deg")
                    if n["far"] < (.95 if n["dog"] else -1e-6) or n["width"] < .95:
                        bad.append(f"{tag}: stair {r.name} does not fit: far landing {n['far']:.2f} m, width {n['width']:.2f} m")
            # everything reachable
            seen, todo = set(), ["out"] * (f.z > -.5) + [r.name for r in f.rooms.values() if r.stair or r.kind == "open" or k and r.kind == "stair"]
            link = defaultdict(set)
            for d in f.doors:
                link[d.a].add(d.b), link[d.b].add(d.a)
            for p in f.nowall:
                a, b = tuple(p)
                link[a].add(b), link[b].add(a)
            while todo:
                n = todo.pop()
                if n not in seen:
                    seen.add(n)
                    todo += link[n]
            for r in f.rooms.values():
                if r.name not in seen and r.kind != "shaft":
                    bad.append(f"{tag}: no way into {r.name}")
            if k:
                below = [box(r.x0, r.y0, r.x1, r.y1) for r in s.floors[k - 1].rooms.values()]
                from shapely.ops import unary_union
                u = unary_union(below).buffer(.02)
                for r in f.rooms.values():
                    if not u.contains(box(r.x0, r.y0, r.x1, r.y1)) and not f.name.endswith("*"):
                        bad.append(f"{tag}: {r.name} sits outside the walls below")
        return bad, nd, ns

    # ---- JSON for the Blender build ------------------------------------------------------
    def json(s):
        fl = []
        for f in s.floors:
            ix = {id(g): i for i, g in enumerate(f.segs)}
            ds, ws, st = [], [], []
            for d in f.doors:
                into = "outside" if d.b == "out" and d.swing_out else d.a
                hinge, al, op = next(s.leaves(f, d))
                cr = al[0] * op[1] - al[1] * op[0]
                ds.append({"wall": ix[id(d.seg)], "at": round(d.at - d.seg.u0, 3), "width": round(d.w, 2), "height": round(d.h, 2),
                           "type": d.leaf, "pair": "double" if d.leaf == "pair" else "",
                           "swing": "" if d.leaf in NO_LEAF else "out" if d.b == "out" and d.swing_out else "in",
                           "swings_into": "" if d.leaf in NO_LEAF else into,
                           "between": [d.a, "outside" if d.b == "out" else d.b], "hinge": "left" if cr > 0 else "right",
                           "rule": d.rule or ("public outside door swings out" if d.b == "out" and d.swing_out else
                                              "house door swings in" if d.b == "out" else "swings into the room, never the stair")})
            for w in f.wins:
                for c, g in zip(w.at, w.seg):
                    ws.append({"wall": ix[id(g)], "at": round(c - g.u0, 3), "width": w.w, "sill": w.sill, "top": w.top, "type": w.kind})
            for r in f.rooms.values():
                if r.stair and (f is not s.floors[-1] or r.stair.get("top") or r.stair.get("up")):
                    n = stair_numbers(r.stair, r.h if r.stair.get("up") else f.h, f.clear(r))
                    c = f.clear(r)
                    st.append({"room": r.name, "from": [round(c[0], 3), round(c[1], 3)], "dir": r.stair["dir"], "type": "switchback" if n["dog"] else "straight",
                               "width": round(n["width"], 2), "rise": round(n["rise"] * n["n"], 3), "run": round(n["run"], 2), "steps": n["n"],
                               "step_rise": round(n["rise"], 4), "step_depth": n["going"], "rails": True})
            fl.append({"name": f.name.rstrip("*"), "z": round(f.z, 3), "height": round(f.h, 3),
                       "walls": [{"from": list(g.p), "to": list(g.q), "thick": g.t, "height": round(f.wall_h(g), 3),
                                  "kind": "exterior" if g.kind == "exterior" else "cqb_wood"} for g in f.segs],
                       "doors": ds, "windows": ws, "stairs": st,
                       "rooms": [{"name": r.name, "center": [round(v, 3) for v in r.c], "kind": r.kind,
                                  "size": [round(r.x1 - r.x0, 2), round(r.y1 - r.y0, 2)]} for r in f.rooms.values()],
                       "objects": [dict(o) for o in f.objects]})
        b = s.box
        return {"building": s.name, "title": s.title, "version": 2, "approved": False,
                "lot": [round(b[2] - b[0], 2), round(b[3] - b[1], 2)], "floors": fl, "roof": s.roof,
                "notes": [s.note] if s.note else []}
