"""Floor plans of every building in lanes 2 to 11. Sizes in metres; sources are in SOURCES.md."""
from plan import Door, Floor, Plan, R, Win


class Part:
    """Collects rooms, doors and windows. Can be shifted, mirrored (about x = mx) and name-tagged."""

    def __init__(s, dx=0, dy=0, mx=None, tag=""):
        s.dx, s.dy, s.mx, s.tag = dx, dy, mx, tag
        s.rooms, s.doors, s.wins, s.nowall, s.objs = [], [], [], [], []

    def _x(s, x):
        return round((2 * s.mx - x if s.mx is not None else x) + s.dx, 4)

    def _n(s, n):
        return n if n == "out" or n.startswith("=") else n + s.tag

    def _side(s, side):
        return {"E": "W", "W": "E"}.get(side, side) if s.mx is not None and side else side

    def r(s, name, x0, y0, x1, y1, kind="room", floor="concrete", wall="plaster", **k):
        a, b = sorted((s._x(x0), s._x(x1)))
        if k.get("stair"):
            st = dict(k["stair"])
            st["dir"] = s._side(st["dir"])
            if s.mx is not None and st.get("first"):
                st["first"] = {"l": "r", "r": "l"}[st["first"]]
            k["stair"] = st
        s.rooms.append(R(s._n(name), a, round(y0 + s.dy, 4), b, round(y1 + s.dy, 4), kind, floor, wall, **k))
        return s

    def d(s, a, b="out", x=None, y=None, side=None, hinge="lo", **k):
        if x is not None and s.mx is not None:
            hinge = {"lo": "hi", "hi": "lo"}[hinge]
        at = s._x(x) if x is not None else None if y is None else y + s.dy
        s.doors.append(Door(s._n(a).lstrip("="), s._n(b).lstrip("="), at, s._side(side), hinge=hinge, **k))
        return s

    def w(s, room, side, at=1, w=1.2, sill=.9, top=2.1, kind="casement"):
        if not isinstance(at, int):
            at = [s._x(v) if side in "NS" else v + s.dy for v in at]
        s.wins.append(Win(s._n(room), s._side(side), at, w, sill, top, kind))
        return s

    def open(s, *pairs):
        s.nowall += [(s._n(a).lstrip("="), s._n(b).lstrip("=")) for a, b in pairs]
        return s

    def o(s, type, x, y, note="", **k):
        s.objs.append({"type": type, "at": [s._x(x), round(y + s.dy, 3)], "note": note, **k})
        return s


def floor(name, z, h, *parts, **k):
    j = lambda a: [v for p in parts for v in getattr(p, a)]
    return Floor(name, z, h, j("rooms"), j("doors"), j("wins"), j("objs"), j("nowall"), **k)


ST = lambda d="N", near=1.3, first="r", **k: {"dir": d, "near": near, "first": first, "type": k.pop("type", "dog"), **k}


# ---- lane 5: hotel -----------------------------------------------------------------------
def hotel():
    B, Y1, Y2, D = 3.9, 7.5, 9.85, 17.35
    X = [0, 3.0] + [3.0 + B * i for i in range(1, 12)] + [48.9]          # 11 bays between two stair bays
    g = Part()
    (g.r("Lobby", 14.7, 0, 34.2, Y2, floor="gloss", wall="dark", tall=True)
     .r("Bar and lounge", 0, 0, 14.7, Y1, floor="woodfloor", wall="dark", tall=True)
     .r("Restaurant", 34.2, 0, 48.9, Y1, floor="woodfloor", wall="dark", tall=True)
     .r("Hall W", 0, Y1, 14.7, Y2, "hall", "gloss", wall="dark", tall=True)
     .r("Hall E", 34.2, Y1, 48.9, Y2, "hall", "gloss", wall="dark", tall=True)
     .r("Stair W", 0, Y2, 3.0, D, "stair", stair=ST(near=2.0))
     .r("Stair E", 45.9, Y2, 48.9, D, "stair", stair=ST(near=2.0, first="l"))
     .r("Meeting 1", 3.0, Y2, 10.8, D, floor="carpet", tall=True)
     .r("Meeting 2", 10.8, Y2, 14.7, D, floor="carpet", tall=True)
     .r("WC men", 14.7, Y2, 18.6, D, floor="tile", tall=True)
     .r("WC women", 18.6, Y2, 22.5, D, floor="tile", tall=True)
     .r("Lift lobby", 22.5, Y2, 26.4, 12.05, floor="gloss", wall="dark", tall=True)
     .r("Lift 1", 22.5, 12.05, 24.45, 14.25, "shaft").r("Lift 2", 24.45, 12.05, 26.4, 14.25, "shaft")
     .r("Riser", 22.5, 14.25, 26.4, D, "shaft")
     .r("Front office", 26.4, Y2, 30.3, D, floor="carpet", tall=True)
     .r("Luggage", 30.3, Y2, 34.2, D, tall=True)
     .r("Kitchen", 34.2, Y2, 42.0, D, floor="tile", tall=True)
     .r("Goods in", 42.0, Y2, 45.9, D, tall=True))
    g.open(("Lobby", "Lift lobby"))
    for x in (23.35, 25.55):
        g.d("Lobby", "out", x=x, side="S", swing_out=True, ang=0)
    for x in (22.0, 26.9):
        g.w("Lobby", "S", [x], .9, .15, 3.2, "shop")
    g.w("Lobby", "S", [16.65, 19.5], 2.4, .15, 3.2, "shop").w("Lobby", "S", [29.4, 32.25], 2.4, .15, 3.2, "shop")
    g.w("Bar and lounge", "S", 4, 2.4, .5, 3.0, "shop").w("Restaurant", "S", 4, 2.4, .5, 3.0, "shop")
    (g.d("Lobby", "Bar and lounge", y=4.0, leaf="arch", w=2.4, h=2.6).d("Lobby", "Restaurant", y=4.0, leaf="arch", w=2.4, h=2.6)
     .d("Lobby", "Hall W", leaf="arch", w=1.6, h=2.6).d("Lobby", "Hall E", leaf="arch", w=1.6, h=2.6)
     .d("Hall W", "Stair W", x=1.5).d("Hall E", "Stair E", x=47.4, hinge="hi")
     .d("Stair W", "out", y=11.0, side="W", swing_out=True).d("Stair E", "out", y=11.0, side="E", swing_out=True)
     .d("Meeting 1", "Hall W", x=6.9, ang=70).d("Meeting 2", "Hall W", x=12.7).d("WC men", "Lobby", x=16.6).d("WC women", "Lobby", x=20.5, hinge="hi")
     .d("Front office", "Lobby", x=28.3).d("Luggage", "Lobby", x=32.2).d("Kitchen", "Hall E", x=38.1).d("Goods in", "Hall E", x=44.0)
     .d("Goods in", "out", x=43.2, side="N", leaf="roller", w=1.6, h=2.6).d("Goods in", "out", x=45.1, side="N", swing_out=True, hinge="hi"))
    g.w("Meeting 1", "N", 2, 2.2, .9, 2.6).w("Meeting 2", "N", 1, 2.2, .9, 2.6).w("WC men", "N", 1, .9, 1.7, 2.4).w("WC women", "N", 1, .9, 1.7, 2.4)
    g.w("Front office", "N", 1, 1.6, .9, 2.6).w("Kitchen", "N", 2, 1.4, 1.2, 2.6)
    g.d("Lift lobby", "Lift 1", leaf="lift", w=1.1, h=2.1).d("Lift lobby", "Lift 2", leaf="lift", w=1.1, h=2.1)
    fl = [floor("Ground floor", 0, 4.0, g)]
    for k in range(1, 5):
        p = Part()
        p.r("Corridor", 0, Y1, 48.9, Y2, "hall", "carpet", "dark").w("Corridor", "W", 1, 1.2, .5, 2.1).w("Corridor", "E", 1, 1.2, .5, 2.1)
        top = {"top": True} if k == 4 else {}
        p.r("Stair W", 0, Y2, 3.0, D, "stair", stair=ST(near=2.0, **top)).r("Stair E", 45.9, Y2, 48.9, D, "stair", stair=ST(near=2.0, first="l"))
        p.d("Corridor", "Stair W", x=1.5).d("Corridor", "Stair E", x=47.4, hinge="hi")
        p.w("Stair W", "N", 1, 1.2, .9, 2.1).w("Stair E", "N", 1, 1.2, .9, 2.1)
        p.r("Lift lobby", 22.5, Y2, 26.4, 12.05, floor="carpet", wall="dark").open(("Corridor", "Lift lobby"))
        p.r("Lift 1", 22.5, 12.05, 24.45, 14.25, "shaft").r("Lift 2", 24.45, 12.05, 26.4, 14.25, "shaft").r("Riser", 22.5, 14.25, 26.4, D, "shaft")
        p.d("Lift lobby", "Lift 1", leaf="lift", w=1.1, h=2.1).d("Lift lobby", "Lift 2", leaf="lift", w=1.1, h=2.1)
        p.r("Housekeeping", 26.4, Y2, 30.3, D).d("Housekeeping", "Corridor", x=28.3).w("Housekeeping", "N", 1, 1.2)
        no = [0]

        def key(x0, x1, north, flip, suite=False):
            no[0] += 1
            t = f" {k}{no[0]:02d}"
            q = Part(tag=t)
            ya, yb, yc = (Y2, 12.25, D) if north else (Y1, 5.1, 0)
            lo, hi = min(ya, yb), max(ya, yb)
            e0, e1, b0, b1 = (x0, x0 + 1.5, x0 + 1.5, x1) if flip else (x1 - 1.5, x1, x0, x1 - 1.5)
            q.r("Entry", e0, lo, e1, hi, floor="carpet").r("Bath", b0, lo, b1, hi, floor="tile")
            q.r("Room", x0, min(yb, yc), x1, max(yb, yc), floor="carpet").open(("Entry", "Room"))
            q.d("Entry", "=Corridor", x=(e0 + e1) / 2, hinge="lo" if flip else "hi", ang=(20 if no[0] % 7 == 3 else 0))
            q.d("Bath", "Entry", y=(lo + hi) / 2, hinge="hi" if north else "lo")
            q.w("Room", "N" if north else "S", 2 if suite else 1, 2.2, .45, 2.3, "hotel")
            q.o("bed", (x0 + x1) / 2, (yb + yc) / 2, "bed", face="E" if flip else "W")
            return q
        ks = [key(0, 6.9, False, True, True)] + [key(X[i], X[i + 1], False, i % 2 == 0) for i in range(2, 11)] + [key(42.0, 48.9, False, False, True)]
        ks += [key(X[i], X[i + 1], True, i % 2 == 1) for i in range(1, 12) if i not in (6, 7)]
        fl.append(floor(f"Floor {k}", 4.0 + 3.0 * (k - 1), 3.0, p, *ks))
    r = Part().r("Stair W", 0, Y2, 3.0, D, "stair").r("Lift motor room", 22.5, 12.05, 26.4, D)
    r.d("Stair W", "out", y=11.0, side="E", swing_out=True).d("Lift motor room", "out", x=24.45, side="S", swing_out=True)
    fl.append(floor("Roof", 16.0, 2.7, r))
    return Plan("L05_hotel", "Lane 5 - Hotel, 80 rooms", fl, note="Lift shafts are closed panels in game. Two single doors at the entrance, no double door.")


# ---- lane 7: walk-up apartments ----------------------------------------------------------
def apartments(name, title, sections, storeys, roof_stair=0):
    fl = []
    for k in range(storeys):
        ps = []
        for i in range(sections):
            c = Part(dx=18 * i, tag=f" {i + 1}")
            last = k == storeys - 1
            c.r("Stair", 7.5, 0, 10.5, 6.3, "stair", stair=ST(near=1.9, **({"top": True} if last and i == roof_stair else {})))
            if k == 0:
                c.d("Stair", "out", x=9.0, side="S", swing_out=True)
            else:
                c.w("Stair", "S", [9.0], 1.4, .9, 2.2)
            ps.append(c)
            for j, m in enumerate((None, 9.0)):
                n = f" {(k * sections * 2) + i * 2 + j + 1}"
                f = Part(dx=18 * i, mx=m, tag=n)
                (f.r("Entry", 4.4, 0, 7.5, 3.0, floor="tile").r("Hall", 4.4, 3.0, 7.5, 6.3, "hall", "tile")
                 .r("Living", 0, 0, 4.4, 4.2, floor="woodfloor").r("Bath", 2.2, 4.2, 4.4, 6.3, floor="tile")
                 .r("Lobby", 0, 4.2, 2.2, 6.3, floor="woodfloor").r("Bed 1", 0, 6.3, 3.4, 12, floor="woodfloor")
                 .r("Bed 2", 3.4, 6.3, 6.0, 12, floor="woodfloor").r("Kitchen", 6.0, 6.3, 9.0, 12, floor="tile"))
                f.open(("Lobby", "Bed 1"))
                (f.d("Entry", f"=Stair {i + 1}", y=.98, hinge="lo", ang=(75 if (k + i + j) % 5 == 1 else 0)).d("Entry", "Hall", leaf="arch", w=1.4, h=2.3)
                 .d("Living", "Entry", y=1.9, ang=60).d("Lobby", "Living", x=1.1, hinge="lo", ang=50).d("Bath", "Hall", y=5.1, hinge="hi")
                 .d("Bed 2", "Hall", x=5.2, hinge="hi", ang=40).d("Kitchen", "Hall", x=6.75, hinge="hi", ang=80))
                f.w("Living", "S", [1.15], 1.4, .8, 2.2).w("Entry", "S", [5.95], .9, 1.2, 2.2)
                f.w("Bed 1", "N", [1.7], 1.4, .8, 2.2).w("Bed 2", "N", [4.7], 1.2, .8, 2.2).w("Kitchen", "N", [7.5], 1.4, .9, 2.2)
                if k:
                    f.d("Living", "out", x=3.2, side="S", hinge="hi", rule="balcony door swings into the room")
                    f.o("balcony", 2.2, 0, "balcony 3.8 x 1.2 m")
                else:
                    f.w("Living", "S", [3.2], 1.2, .8, 2.2)
                if (i == 0 and j == 0) or (i == sections - 1 and j == 1):
                    f.w("Bed 1", "W", [9.4], 1.2, .8, 2.2)
                ps.append(f)
        fl.append(floor("Ground floor" if k == 0 else f"Floor {k}", 3.0 * k, 3.0, *ps))
    r = Part(dx=18 * roof_stair).r("Stair", 7.5, 0, 10.5, 6.3, "stair").d("Stair", "out", y=1.0, side="E", swing_out=True)
    fl.append(floor("Roof", 3.0 * storeys, 2.7, r))
    return Plan(name, title, fl, note="Walk-up block, one stair per entrance, two flats per landing. No lift.")


# ---- lane 2: distribution warehouse ------------------------------------------------------
DOCKS = 5


def DOCK(i):
    """Middle of loading dock i: one dock in every 6 m bay, clear of the steel columns."""
    return 2.87 + 6.04 * i


def warehouse_a():
    g = Part()
    (g.r("Racking", 0, 10, 36, 30, wall="corrugated", tall=True, h=8.0).r("Dispatch", 0, 0, 36, 10, wall="corrugated", tall=True, h=8.0)
     .r("Packing", 36, 10, 48, 30, wall="corrugated", tall=True, h=8.0)
     .open(("Racking", "Dispatch"), ("Racking", "Packing"))
     .r("Reception", 42.6, 0, 48, 4.4, floor="tile").r("Dispatch office", 36, 0, 42.6, 4.4, floor="tile")
     .r("Hall", 36, 4.4, 45.0, 6.8, "hall", "tile").r("Stair", 45.0, 4.4, 48, 10, "stair", stair=ST("N", 1.6))
     .r("Lockers", 36, 6.8, 40.5, 10, floor="tile").r("WC", 40.5, 6.8, 45.0, 10, floor="tile"))
    for i in range(DOCKS):
        g.d("Dispatch", "out", x=DOCK(i), side="S", leaf="roller", w=2.7, h=3.0)
    (g.d("Dispatch", "out", x=33.0, side="S", swing_out=True).d("Reception", "out", x=46.6, side="S", swing_out=True, hinge="hi")
     .d("Packing", "out", y=24.0, side="E", leaf="roller", w=4.0, h=4.5).d("Packing", "out", y=19.6, side="E", swing_out=True)
     .d("Racking", "out", x=7.4, side="N", swing_out=True).d("Racking", "out", y=20.0, side="W", swing_out=True)
     .d("Reception", "Hall", x=43.7, hinge="lo").d("Dispatch office", "Hall", x=39.5).d("Dispatch office", "Dispatch", y=2.2, side="W", hinge="hi")
     .d("Lockers", "Hall", x=38.2).d("WC", "Hall", x=42.7).d("Dispatch", "Hall", side="E", y=5.6)
     .d("Hall", "Stair", side="E", y=5.6, hinge="hi"))
    g.w("Reception", "S", [44.2], 1.8, .9, 2.3, "alum").w("Reception", "E", [2.2], 1.8, .9, 2.3, "alum").w("Dispatch office", "S", 2, 1.8, .9, 2.3, "alum")
    u = Part()
    (u.r("Open office", 36, 0, 48, 4.4, floor="carpet").r("Hall", 36, 4.4, 45.0, 6.8, "hall", "carpet").r("Stair", 45.0, 4.4, 48, 10, "stair", stair=None)
     .r("Meeting", 36, 6.8, 40.5, 10, floor="carpet").r("Canteen", 40.5, 6.8, 45.0, 10, floor="tile"))
    (u.d("Open office", "Hall", x=41.0).d("Meeting", "Hall", x=38.2).d("Canteen", "Hall", x=42.7).d("Hall", "Stair", side="E", y=5.6, hinge="hi"))
    u.w("Open office", "S", 4, 1.8, .9, 2.3, "alum").w("Open office", "E", [2.2], 1.8, .9, 2.3, "alum").w("Meeting", "N", [38.2], 1.8, .9, 2.1, "alum").w("Canteen", "N", [42.7], 1.8, .9, 2.1, "alum")
    u.w("Open office", "W", [2.2], 1.8, .9, 2.1, "alum")
    v = Part().r("Roof void", 36, 0, 48, 10, "shaft")
    return Plan("L02_warehouse_a", "Lane 2 - Distribution warehouse", [floor("Ground floor", 0, 3.2, g), floor("Offices above", 3.2, 3.2, u), floor("Roof void", 6.4, 1.6, v)],
                roof={"type": "portal", "ridge": "x", "pitch": 6, "eaves": 8.0},
                note="Floor sits 1.2 m above the truck yard so trailers back up level with it. Frames every 6 m, one 30 m span.")


# ---- lane 10: old brick factory ----------------------------------------------------------
def warehouse_b():
    g = Part()
    H = 5.6
    (g.r("Machine shop", 8, 0, 26, 27, wall="brick_paint", tall=True, h=H).r("Assembly", 26, 9, 44, 27, wall="brick_paint", tall=True, h=H)
     .r("Paint shop", 26, 0, 35, 9, wall="brick_paint", tall=True, h=H).r("Tool store", 35, 0, 44, 9, wall="brick_paint", tall=True, h=H)
     .r("Boiler house", 44, 0, 52, 9, wall="brick_paint", tall=True, h=4.6)
     .r("Entrance", 0, 10.5, 8, 14.5, floor="tile").r("Stair", 0, 14.5, 5.6, 17.5, "stair", stair=ST("W", 1.5, "r")).r("Under stair store", 5.6, 14.5, 8, 17.5)
     .r("Canteen", 0, 17.5, 8, 27, floor="tile").r("Time office", 0, 7.2, 8, 10.5, floor="tile").r("Locker room", 0, 0, 8, 7.2, floor="tile"))
    (g.d("Entrance", "out", y=12.5, side="W", swing_out=True).d("Machine shop", "Entrance", y=12.5, side="W", ang=70)
     .d("Entrance", "Stair", x=4.9, hinge="lo").d("Canteen", "Machine shop", y=22.0).d("Time office", "Entrance", x=2.4).d("Locker room", "Machine shop", y=3.6)
     .d("Under stair store", "Machine shop", y=16.0)
     .d("Assembly", "Machine shop", y=20.0, leaf="arch", w=4.0, h=4.0).d("Paint shop", "Machine shop", y=4.5, ang=80).d("Tool store", "Assembly", x=39.5)
     .d("Paint shop", "Assembly", x=30.5, leaf="roller", w=3.0, h=3.0).d("Tool store", "Boiler house", y=2.0, hinge="hi")
     .d("Boiler house", "out", x=48, side="S", swing_out=True).d("Assembly", "out", y=18.0, side="E", leaf="roller", w=4.0, h=4.2)
     .d("Assembly", "out", y=23.0, side="E", swing_out=True).d("Machine shop", "out", x=14, side="S", leaf="roller", w=3.6, h=4.0)
     .d("Machine shop", "out", x=18.2, side="S", swing_out=True).d("Canteen", "out", x=6.5, side="N", swing_out=True))
    (g.w("Machine shop", "N", 4, 2.6, 1.2, 4.0, "steel").w("Assembly", "N", 4, 2.6, 1.2, 4.0, "steel").w("Machine shop", "S", [22.6], 2.6, 1.2, 4.0, "steel")
     .w("Paint shop", "S", 2, 2.6, 1.2, 4.0, "steel").w("Tool store", "S", 2, 2.6, 1.2, 4.0, "steel")
     .w("Canteen", "W", 3, 1.4, .9, 2.4, "steel").w("Locker room", "W", 2, 1.4, 1.5, 2.4, "steel").w("Time office", "W", 1, 1.4, .9, 2.4, "steel")
     .w("Boiler house", "E", 2, 1.6, 1.4, 3.0, "steel").w("Canteen", "N", [2.6], 1.4, .9, 2.4, "steel").w("Locker room", "S", 2, 1.4, 1.5, 2.4, "steel"))
    u = Part()
    (u.r("Drawing office", 0, 17.5, 8, 27, floor="woodfloor").r("Stair", 0, 14.5, 5.6, 17.5, "stair").r("Landing", 0, 10.5, 8, 14.5, floor="woodfloor").r("Print store", 5.6, 14.5, 8, 17.5, floor="woodfloor")
     .r("Manager", 0, 5.2, 8, 10.5, floor="woodfloor").r("Accounts", 0, 0, 8, 5.2, floor="woodfloor"))
    (u.d("Landing", "Stair", x=4.9, hinge="lo").d("Print store", "Landing", x=6.8).d("Drawing office", "Print store", x=6.8, hinge="hi").d("Manager", "Landing", x=2.4).d("Accounts", "Manager", x=2.4))
    (u.w("Drawing office", "W", 3, 1.4, .9, 2.4, "steel").w("Landing", "W", 1, 1.8, .9, 2.4, "steel").w("Manager", "W", 2, 1.4, .9, 2.4, "steel").w("Accounts", "W", 2, 1.4, .9, 2.4, "steel")
     .w("Drawing office", "N", 2, 1.4, .9, 2.4, "steel").w("Accounts", "S", 2, 1.4, .9, 2.4, "steel"))
    return Plan("L10_warehouse_b", "Lane 10 - Old brick factory", [floor("Ground floor", 0, 3.2, g), floor("Offices above", 3.2, 3.2, u)],
                roof={"type": "sawtooth", "tooth": 6.0, "eaves": H}, note="North-light roof, brick walls, steel windows. Different kind of fight from Lane 2.")


# ---- lane 6: night club ------------------------------------------------------------------
def club():
    g = Part()
    H = 6.4
    (g.r("Foyer", 0, 8.4, 9, 13.6, floor="tile").r("Security", 0, 5.2, 4.6, 8.4, floor="tile").r("Cloakroom", 4.6, 5.2, 9, 8.4, floor="tile")
     .r("Stair", 0, 13.6, 6.0, 16.6, "stair", stair=ST("W", 1.6, "r")).r("Lobby N", 6.0, 13.6, 9, 22, "hall", "tile")
     .r("WC women", 0, 16.6, 6.0, 22, floor="tile").r("WC men", 0, 0, 9, 5.2, floor="tile")
     .r("Main room", 9, 0, 27, 22, floor="woodfloor", wall="dark", tall=True, h=H)
     .r("Stage", 27, 6.4, 31.6, 15.6, floor="woodfloor", wall="dark", tall=True, h=H)
     .r("Backstage", 31.6, 6.4, 36, 15.6).r("Dressing room", 27, 15.6, 31.6, 22, floor="carpet").r("Loading", 31.6, 15.6, 36, 22)
     .r("Bar store", 27, 0, 32.4, 6.4).r("Cellar cold room", 32.4, 0, 36, 6.4, wall="tilewall"))
    g.d("Foyer", "out", y=10.35, side="W", swing_out=True, hinge="lo").d("Foyer", "out", y=11.65, side="W", swing_out=True, hinge="hi")
    (g.d("Main room", "Foyer", y=9.7, hinge="lo").d("Main room", "Foyer", y=12.3, hinge="hi", ang=80).d("Security", "Foyer", x=2.3).d("Cloakroom", "Foyer", x=6.0)
     .d("Foyer", "Stair", x=5.0, hinge="lo").d("Lobby N", "Foyer", leaf="arch", w=1.6, h=2.3).d("WC women", "Lobby N", y=19.0).d("Main room", "Lobby N", y=19.0)
     .d("WC men", "Main room", y=2.6).d("Main room", "Stage", leaf="arch", w=8.0, h=4.6).d("Backstage", "Stage", y=8.2, ang=70)
     .d("Loading", "Backstage", x=33.8).d("Dressing room", "Loading", y=18.8).d("Dressing room", "Main room", y=20.4)
     .d("Loading", "out", y=18.0, side="E", leaf="roller", w=2.6, h=2.7).d("Loading", "out", y=20.6, side="E", swing_out=True)
     .d("Bar store", "Main room", y=3.4, ang=60).d("Cellar cold room", "Bar store", y=3.2).d("Bar store", "out", x=30.8, side="S", swing_out=True)
     .d("Main room", "out", x=13.0, side="N", swing_out=True).d("Main room", "out", x=22.0, side="N", swing_out=True).d("Main room", "out", x=24.8, side="S", swing_out=True))
    g.w("Security", "W", 1, 1.0, 1.4, 2.2, "alum").w("WC men", "W", 2, .8, 1.7, 2.3, "alum").w("WC women", "W", 2, .8, 1.7, 2.3, "alum")
    u = Part()
    (u.r("VIP lounge", 0, 5.2, 9, 13.6, floor="carpet", wall="dark").r("Stair", 0, 13.6, 6.0, 16.6, "stair").r("Landing", 6.0, 13.6, 9, 22, "hall", "carpet")
     .r("Manager", 0, 16.6, 6.0, 22, floor="carpet").r("Staff room", 0, 0, 9, 5.2, floor="tile"))
    (u.d("VIP lounge", "Landing", x=7.5).d("Landing", "Stair", y=15.1, side="W", hinge="lo").d("Manager", "Landing", y=19.3).d("Staff room", "VIP lounge", x=2.4))
    u.w("VIP lounge", "W", 3, 1.8, .9, 2.3, "alum").w("Manager", "W", 2, 1.2, .9, 2.3, "alum").w("Staff room", "W", 2, 1.2, .9, 2.3, "alum").w("VIP lounge", "E", 3, 2.2, .9, 2.4, "alum").w("Manager", "N", 1, 1.2, .9, 2.3, "alum")
    return Plan("L06_night_club", "Lane 6 - Night club", [floor("Ground floor", 0, 3.2, g), floor("Upstairs", 3.2, 3.2, u)], roof={"type": "flat"},
                note="Dance floor about 120 m2. Upstairs room looks down on the floor through glass, there is no balcony or catwalk.")


# ---- lane 3: walled compound -------------------------------------------------------------
def stronghold():
    H, W, D = 3.1, 16.2, 12.6
    g = Part()
    (g.r("Hall", 0, 5.1, W, 7.5, "hall", "tile").r("Guest room", 0, 0, 6.0, 5.1, floor="tile").r("Family room", 6.0, 0, 11.1, 5.1, floor="tile").r("Kitchen", 11.1, 0, W, 5.1, floor="tile")
     .r("Store", 0, 7.5, 4.2, D).r("Bed 1", 4.2, 7.5, 9.0, D, floor="tile").r("Bath 1", 9.0, 7.5, 11.7, D, floor="tile")
     .r("Stair", 11.7, 7.5, 14.7, D, "stair", stair=ST("N", 1.25)).r("Pantry", 14.7, 7.5, W, D))
    (g.d("Hall", "out", y=6.3, side="W").d("Kitchen", "out", y=2.4, side="E").d("Guest room", "Hall", x=4.6, ang=70).d("Family room", "Hall", x=8.5).d("Kitchen", "Hall", x=12.6)
     .d("Store", "Hall", x=2.2).d("Bed 1", "Hall", x=6.6).d("Bath 1", "Hall", x=10.4).d("Hall", "Stair", leaf="arch", w=1.3, h=2.3, x=12.5).d("Pantry", "Hall", x=15.4))
    g.w("Guest room", "S", 2, 1.4, .9, 2.2, "grille").w("Family room", "S", 2, 1.4, .9, 2.2, "grille").w("Kitchen", "S", 1, 1.4, 1.1, 2.2, "grille").w("Bed 1", "N", 1, 1.4, .9, 2.2, "grille").w("Bath 1", "N", 1, .7, 1.7, 2.3, "grille").w("Store", "N", 1, .7, 1.7, 2.3, "grille")
    u = Part()
    (u.r("Hall", 0, 5.1, W, 7.5, "hall", "tile").r("Bed 2", 0, 0, 5.4, 5.1, floor="tile").r("Bed 3", 5.4, 0, 10.8, 5.1, floor="tile").r("Bed 4", 10.8, 0, W, 5.1, floor="tile")
     .r("Bed 5", 0, 7.5, 5.1, D, floor="tile").r("Study", 5.1, 7.5, 9.0, D, floor="tile").r("Bath 2", 9.0, 7.5, 11.7, D, floor="tile").r("Stair", 11.7, 7.5, 14.7, D, "stair", stair=ST("N", 1.25)).r("Closet", 14.7, 7.5, W, D))
    (u.d("Bed 2", "Hall", x=2.7).d("Bed 3", "Hall", x=8.1).d("Bed 4", "Hall", x=13.5).d("Bed 5", "Hall", x=2.7).d("Study", "Hall", x=7.0).d("Bath 2", "Hall", x=10.4)
     .d("Hall", "Stair", leaf="arch", w=1.3, h=2.3, x=12.5).d("Closet", "Hall", x=15.4))
    u.w("Bed 2", "S", 2, 1.4, .9, 2.2, "grille").w("Bed 3", "S", 2, 1.4, .9, 2.2, "grille").w("Bed 4", "S", 2, 1.4, .9, 2.2, "grille").w("Hall", "W", 1, 1.2, .9, 2.2, "grille").w("Hall", "E", 1, 1.2, .9, 2.2, "grille").w("Bed 5", "N", 1, 1.4, .9, 2.2, "grille").w("Study", "N", 1, 1.4, .9, 2.2, "grille").w("Bath 2", "N", 1, .7, 1.7, 2.3, "grille")
    t = Part()
    (t.r("Terrace", 0, 0, 4.2, D, "open", h=2.1).r("Hall", 4.2, 5.1, W, 7.5, "hall", "tile").r("Bed 6", 4.2, 0, 10.2, 5.1, floor="tile").r("Bath 3", 10.2, 0, 12.6, 5.1, floor="tile").r("Office", 12.6, 0, W, 5.1, floor="tile")
     .r("Media room", 4.2, 7.5, 9.0, D, floor="tile").r("Wardrobe", 9.0, 7.5, 11.7, D, floor="tile").r("Stair", 11.7, 7.5, 14.7, D, "stair", stair=ST("N", 1.25, top=True)).r("Water heater", 14.7, 7.5, W, D))
    (t.d("Terrace", "Hall", y=6.3, side="E").d("Bed 6", "Hall", x=7.2).d("Bath 3", "Hall", x=11.4).d("Office", "Hall", x=14.4).d("Media room", "Hall", x=6.6).d("Wardrobe", "Hall", x=10.4)
     .d("Hall", "Stair", leaf="arch", w=1.3, h=2.3, x=12.5).d("Water heater", "Hall", x=15.4))
    t.w("Bed 6", "S", 2, 1.4, 1.2, 2.2, "grille").w("Office", "S", 1, 1.4, 1.2, 2.2, "grille").w("Bath 3", "S", 1, .7, 1.7, 2.3, "grille").w("Media room", "N", 1, 1.2, 1.4, 2.2, "grille").w("Hall", "E", 1, 1.2, .9, 2.2, "grille")
    r = Part().r("Stair", 11.7, 7.5, 14.7, D, "stair").d("Stair", "out", y=8.2, side="W", swing_out=True, rule="roof exit swings onto the roof")
    main = Plan("L03_main_house", "Lane 3 - Main house", [floor("Ground floor", 0, H, g), floor("First floor", H, H, u), floor("Second floor", 2 * H, H, t), floor("Roof", 3 * H, 2.7, r)], public=False,
                note="Third level is set back behind a 2.1 m privacy wall. One stair, so the fight up is the hard part.")
    a = Part()
    (a.r("Guest room 1", 0, 0, 4.8, 6.0, floor="tile").r("Guest room 2", 4.8, 0, 9.6, 6.0, floor="tile").r("Wash room", 9.6, 0, 12.2, 6.0, floor="tile").r("Store", 12.2, 0, 15.0, 6.0))
    (a.d("Guest room 1", "out", x=3.6, side="S", ang=60).d("Guest room 2", "out", x=6.0, side="S").d("Wash room", "out", x=10.9, side="S").d("Store", "out", x=13.6, side="S").d("Guest room 2", "Guest room 1", y=4.4))
    a.w("Guest room 1", "S", [1.5], 1.2, .9, 2.1, "grille").w("Guest room 2", "S", [8.2], 1.2, .9, 2.1, "grille").w("Guest room 1", "N", 1, .7, 1.7, 2.3, "grille").w("Guest room 2", "N", 1, .7, 1.7, 2.3, "grille")
    guest = Plan("L03_guest_house", "Lane 3 - Guest house", [floor("Ground floor", 0, 3.1, a)], public=False)
    q = Part()
    (q.r("Guard room", 0, 0, 4.2, 4.2).r("WC", 4.2, 0, 6.6, 4.2, floor="tile").d("Guard room", "out", y=2.1, side="W").d("WC", "Guard room", y=2.1)
     .w("Guard room", "S", 1, 1.2, .9, 2.1, "grille").w("Guard room", "N", 1, 1.2, .9, 2.1, "grille"))
    m = Part()
    (m.r("Garage", 0, 0, 6.6, 7.2).r("Workshop", 6.6, 0, 11.4, 7.2).r("Generator", 11.4, 0, 14.4, 7.2)
     .d("Garage", "out", x=3.3, side="S", leaf="roller", w=3.4, h=2.5).d("Workshop", "out", x=9.0, side="S").d("Workshop", "Garage", y=5.0).d("Generator", "out", x=12.9, side="S")
     .w("Workshop", "N", 1, .9, 1.7, 2.3, "grille").w("Generator", "N", 1, .9, 1.7, 2.3, "grille"))
    return [main, guest, Plan("L03_gate_house", "Lane 3 - Gate house", [floor("Ground floor", 0, 3.0, q)], public=False),
            Plan("L03_workshop", "Lane 3 - Garage, workshop, generator", [floor("Ground floor", 0, 3.1, m)], public=False)]


# ---- lane 8: mud-wall village ------------------------------------------------------------
MUD = dict(ext=.5, int_=.4)


def village():
    out = []

    def yard(name, title, build, note=""):
        p = Part()
        build(p)
        out.append(Plan(name, title, [floor("Ground floor", 0, 3.1, p, **MUD)], public=False, note=note))

    def a(p):
        (p.r("Yard", 5.6, 5.6, 26, 16.2, "open", h=3.0).r("Gate yard", 5.6, 0, 13, 5.6, "open", h=3.0).r("Animal pen", 13, 0, 20, 5.6, "open", h=1.5).open(("Yard", "Gate yard"))
         .r("Room 1", 0, 16.2, 5.6, 22).r("Room 2", 5.6, 16.2, 11.2, 22).r("Room 3", 11.2, 16.2, 16.4, 22).r("Kitchen", 16.4, 16.2, 21, 22).r("Store", 21, 16.2, 26, 22)
         .r("Guest room", 0, 0, 5.6, 7.6).r("Room 4", 0, 7.6, 5.6, 16.2).r("Stable", 20, 0, 26, 5.6))
        (p.d("Gate yard", "out", x=9.3, side="S", leaf="gate", w=3.2, h=2.6).d("Guest room", "Gate yard", y=3.0, ang=60).d("Guest room", "out", y=4.0, side="W").d("Room 4", "Yard", y=12.0).d("Room 1", "Room 2", y=19.0)
         .d("Room 2", "Yard", x=8.4, ang=50).d("Room 3", "Yard", x=13.8).d("Kitchen", "Yard", x=18.7, ang=80).d("Store", "Yard", x=23.4).d("Stable", "Yard", x=23.0).d("Animal pen", "Yard", x=16.5, leaf="arch", w=1.4, h=1.4))
        p.w("Room 2", "S", [10.2], .8, 1.0, 1.9, "wood").w("Room 3", "S", [15.4], .8, 1.0, 1.9, "wood").w("Room 4", "E", [9.0, 14.4], .8, 1.0, 1.9, "wood").w("Room 1", "N", [2.8], .4, 1.8, 2.3, "wood").w("Guest room", "S", [2.8], .8, 1.0, 1.9, "wood")

    def b(p):
        (p.r("Yard", 0, 5.4, 15.6, 18, "open", h=3.2).r("Room 1", 15.6, 0, 21, 6.0).r("Room 2", 15.6, 6.0, 21, 12.0).r("Room 3", 15.6, 12.0, 21, 18)
         .r("Kitchen", 9.6, 0, 15.6, 5.4).r("Room 4", 4.4, 0, 9.6, 5.4).r("Latrine", 0, 0, 4.4, 5.4))
        (p.d("Yard", "out", y=11.0, side="W", leaf="gate", w=3.0, h=2.6).d("Yard", "out", x=12.0, side="N", rule="yard door swings into the yard").d("Room 1", "Room 2", x=18.3).d("Room 2", "Yard", y=9.0, ang=70).d("Room 3", "Yard", y=15.0)
         .d("Kitchen", "Yard", x=12.4).d("Room 4", "Yard", x=7.0, ang=45).d("Latrine", "Yard", x=2.2))
        p.w("Room 2", "W", [7.2, 11.0], .8, 1.0, 1.9, "wood").w("Room 3", "W", [13.1, 16.8], .8, 1.0, 1.9, "wood").w("Room 1", "E", [3.0], .5, 1.8, 2.3, "wood").w("Kitchen", "N", [14.4], .8, 1.0, 1.9, "wood")

    def c(p):
        (p.r("Yard", 0, 0, 13.4, 13.0, "open", h=2.8).r("Room 1", 0, 13.0, 6.0, 19).r("Room 2", 6.0, 13.0, 13.4, 19).r("Tower room", 13.4, 13.0, 19, 19).r("Room 3", 13.4, 6.4, 19, 13.0).r("Store", 13.4, 0, 19, 6.4))
        (p.d("Yard", "out", x=5.0, side="S", leaf="gate", w=3.0, h=2.6).d("Room 1", "Yard", x=3.0).d("Room 2", "Yard", x=9.0, ang=75).d("Tower room", "Room 2", y=16.0).d("Room 3", "Yard", y=9.6).d("Store", "Yard", y=3.2, ang=30))
        p.w("Room 1", "S", [5.1], .7, 1.0, 1.9, "wood").w("Room 2", "S", [11.6], .8, 1.0, 1.9, "wood").w("Room 3", "W", [7.6, 11.8], .8, 1.0, 1.9, "wood").w("Tower room", "E", [16.0], .5, 1.6, 2.2, "wood")

    def d(p):
        (p.r("Yard", 0, 0, 9.0, 16, "open", h=2.9).r("Room 1", 9.0, 0, 15, 5.4).r("Room 2", 9.0, 5.4, 15, 10.8).r("Shop", 9.0, 10.8, 15, 16))
        (p.d("Yard", "out", x=3.4, side="N", leaf="gate", w=2.8, h=2.6).d("Room 1", "Yard", y=2.7).d("Room 2", "Yard", y=8.0, ang=70).d("Shop", "out", x=12.0, side="N", ang=80).d("Shop", "Yard", y=13.2))
        p.w("Room 2", "W", [6.4], .7, 1.0, 1.9, "wood").w("Room 1", "W", [4.4], .6, 1.0, 1.9, "wood").w("Shop", "N", [10.3, 13.7], .9, .9, 2.0, "wood")

    def f(p):
        (p.r("Yard", 0, 0, 7.4, 7.0, "open", h=2.7).r("Kitchen", 7.4, 0, 13, 3.5).r("Room 3", 7.4, 3.5, 13, 7.0).r("Room 1", 0, 7.0, 4.8, 11.6).r("Room 2", 4.8, 7.0, 9.4, 11.6).r("Store", 9.4, 7.0, 13, 11.6))
        (p.d("Yard", "out", y=2.6, side="W", rule="yard door swings into the yard").d("Kitchen", "Yard", y=1.8, ang=60).d("Room 3", "Yard", y=5.2).d("Room 1", "Yard", x=2.4, ang=45).d("Room 2", "Yard", x=6.0).d("Store", "Room 3", x=11.6))
        p.w("Room 3", "E", [5.2], .6, 1.5, 2.2, "wood").w("Room 1", "N", [2.4], .5, 1.7, 2.3, "wood").w("Room 2", "N", [7.1], .5, 1.7, 2.3, "wood")

    def g(p):
        (p.r("Yard", 5.2, 5.0, 14, 13.4, "open", h=2.9).r("Room 1", 0, 8.4, 5.2, 13.4).r("Room 2", 0, 3.4, 5.2, 8.4).r("Store", 0, 0, 5.2, 3.4).r("Kitchen", 5.2, 0, 9.4, 5.0).r("Stable", 9.4, 0, 14, 5.0))
        (p.d("Yard", "out", x=11.4, side="N", leaf="gate", w=2.8, h=2.6).d("Room 1", "Yard", y=10.4, ang=70).d("Room 2", "Yard", y=6.6).d("Store", "Kitchen", y=1.8).d("Kitchen", "Yard", x=7.2, ang=40).d("Stable", "Yard", x=11.8, leaf="arch", w=1.6, h=2.2))
        p.w("Room 1", "E", [12.2], .7, 1.0, 1.9, "wood").w("Room 1", "W", [10.9], .5, 1.7, 2.3, "wood").w("Room 2", "W", [5.9], .5, 1.7, 2.3, "wood").w("Room 1", "N", [2.6], .8, 1.1, 2.0, "wood")

    def bazaar(p):
        for i, (x0, x1, a) in enumerate(((0, 3.5, 0), (3.5, 6.6, 0), (6.6, 10.4, 0), (10.4, 13.5, 0))):
            n = f"Shop {'ABCD'[i]}"
            p.r(n, x0, 0, x1, 4.1).d(n, "out", x=(x0 + x1) / 2, side="S", leaf="gate", w=2.1, h=2.3)

    yard("L08_compound_1", "Lane 8 - Compound 1", a, "Biggest family compound: guest room by the gate, rooms along two walls, stable and pen.")
    yard("L08_compound_2", "Lane 8 - Compound 2", b)
    yard("L08_compound_3", "Lane 8 - Compound 3", c)
    yard("L08_compound_4", "Lane 8 - Compound 4 and shop", d)
    # two-storey guest house: the stair comes out on the roof next to the upstairs guest room
    lo, up = Part(), Part()
    (lo.r("Yard", 0, 0, 8.2, 9.0, "open", h=2.9).r("Kitchen", 8.2, 0, 13, 4.4).r("Store", 8.2, 4.4, 13, 9.0).r("Room 1", 0, 9.0, 5.0, 15).r("Stair", 5.0, 9.0, 8.2, 15, "stair", stair=ST("N", 1.3)).r("Room 2", 8.2, 9.0, 13, 15)
     .d("Yard", "out", x=5.4, side="S", leaf="gate", w=2.8, h=2.6).d("Kitchen", "Yard", y=2.0, ang=60).d("Store", "Yard", y=6.0).d("Room 1", "Yard", x=2.4).d("Stair", "Yard", x=6.6, leaf="arch", w=1.1, h=2.2).d("Room 2", "Stair", y=9.85)
     .w("Room 1", "W", [12.4], .5, 1.7, 2.3, "wood").w("Room 1", "S", [4.1], .6, 1.0, 1.9, "wood").w("Kitchen", "W", [3.6], .6, 1.1, 1.9, "wood").w("Room 2", "E", [12.2], .5, 1.7, 2.3, "wood"))
    (up.r("Roof terrace", 0, 9.0, 5.0, 15, "open", h=.85).r("Stair", 5.0, 9.0, 8.2, 15, "stair").r("Guest room", 8.2, 9.0, 13, 15)
     .d("Roof terrace", "Stair", y=9.85, rule="roof door swings onto the terrace").d("Guest room", "Stair", y=9.85, ang=50)
     .w("Guest room", "S", [9.6, 11.6], .8, .9, 2.0, "wood").w("Guest room", "E", [12.0], .8, .9, 2.0, "wood").w("Stair", "N", 1, .6, 1.2, 2.0, "wood"))
    out.append(Plan("L08_compound_5", "Lane 8 - Compound 5, two floors", [floor("Ground floor", 0, 3.1, lo, **MUD), floor("Upper floor", 3.1, 2.9, up, **MUD)], public=False, note="Guest room upstairs looks over the lane and the yards."))
    yard("L08_compound_6", "Lane 8 - Compound 6", f, "Small house behind the shops, door on the side alley.")
    yard("L08_compound_7", "Lane 8 - Compound 7", g)
    yard("L08_bazaar", "Lane 8 - Row of four shops", bazaar)
    k = Part().r("Drying hall", 0, 0, 12, 5.6, tall=True, h=4.4).d("Drying hall", "out", y=2.8, side="W", swing_out=False)
    k.w("Drying hall", "S", 13, .16, 1.0, 3.4, "slit").w("Drying hall", "N", 13, .16, 1.0, 3.4, "slit")
    out.append(Plan("L08_grape_house", "Lane 8 - Grape drying house", [floor("Ground floor", 0, 4.4, k, ext=.6)], public=False, note="Thick walls and narrow air slits, like the real ones."))
    return out


# ---- lane 4: suburban street -------------------------------------------------------------
STR = lambda d="N", **k: {"dir": d, "type": "straight", **k}


def suburb():
    out = []

    def ranch():
        p = Part()
        (p.r("Living room", 0, 0, 5.4, 4.8, floor="woodfloor").r("Kitchen", 0, 4.8, 5.4, 8.4, floor="tile").r("Hall", 5.4, 3.7, 14.4, 5.0, "hall", "woodfloor")
         .r("Bed 1", 5.4, 0, 9.6, 3.7, floor="carpet").r("Bed 2", 9.6, 0, 14.4, 3.7, floor="carpet").r("Bath", 5.4, 5.0, 7.9, 8.4, floor="tile").r("Laundry", 7.9, 5.0, 10.0, 8.4, floor="tile").r("Main bed", 10.0, 5.0, 14.4, 8.4, floor="carpet"))
        (p.d("Living room", "out", x=4.5, side="S", hinge="hi").d("Kitchen", "Living room", x=2.6, leaf="arch", w=2.0, h=2.3).d("Kitchen", "out", x=1.2, side="N").d("Living room", "Hall", y=4.24, leaf="arch", w=.9, h=2.3)
         .d("Bed 1", "Hall", x=8.4, ang=60).d("Bed 2", "Hall", x=11.0).d("Bath", "Hall", x=6.7).d("Laundry", "Hall", x=8.95).d("Main bed", "Hall", x=11.4, ang=40))
        p.w("Living room", "S", [1.9], 2.4, .5, 2.1, "sash").w("Kitchen", "N", [3.6], 1.5, 1.0, 2.1, "sash").w("Kitchen", "W", 1, 1.2, .9, 2.1, "sash").w("Living room", "W", 1, 1.2, .7, 2.1, "sash")
        p.w("Bed 1", "S", 1, 1.5, .8, 2.1, "sash").w("Bed 2", "S", 1, 1.5, .8, 2.1, "sash").w("Bed 2", "E", 1, .9, .8, 2.1, "sash").w("Bath", "N", 1, .7, 1.3, 2.1, "sash").w("Main bed", "N", 1, 1.5, .8, 2.1, "sash").w("Main bed", "E", 1, .9, .8, 2.1, "sash")
        return Plan("L04_house_ranch", "Lane 4 - Ranch house", [floor("Ground floor", 0, 2.75, p, ext=.2, int_=.12)], public=False, roof={"type": "gable", "ridge": "x", "pitch": 20, "over": .5})

    def colonial():
        g, u = Part(), Part()
        (g.r("Entry", 4.5, 0, 6.9, 3.0, floor="woodfloor").r("Passage", 4.5, 3.0, 5.7, 9.0, "hall", "woodfloor").r("Stair", 5.7, 3.0, 6.9, 7.7, "stair", stair=STR()).r("Under stairs", 5.7, 7.7, 6.9, 9.0, floor="woodfloor")
         .r("Living room", 0, 0, 4.5, 9.0, floor="woodfloor").r("Dining", 6.9, 0, 11.4, 4.2, floor="woodfloor").r("Kitchen", 6.9, 4.2, 11.4, 9.0, floor="tile").r("Garage", 11.4, 0, 17.4, 6.6)
         .open(("Entry", "Passage"), ("Entry", "Stair"), ("Passage", "Under stairs")))
        (g.d("Entry", "out", x=5.7, side="S", hinge="hi").d("Living room", "Entry", y=1.5, leaf="arch", w=1.5, h=2.3).d("Dining", "Entry", y=1.5, leaf="arch", w=1.5, h=2.3).d("Kitchen", "Dining", x=9.0, leaf="arch", w=1.4, h=2.3)
         .d("Living room", "Passage", y=6.0, ang=60).d("Kitchen", "Under stairs", y=8.3).d("Kitchen", "out", x=8.75, side="N", hinge="hi").d("Kitchen", "Garage", y=5.5, hinge="hi").d("Garage", "out", x=14.4, side="S", leaf="roller", w=4.8, h=2.2).d("Garage", "out", x=16.2, side="N"))
        g.w("Living room", "S", 2, 1.0, .6, 2.1, "sash").w("Living room", "N", 2, 1.0, .6, 2.1, "sash").w("Dining", "S", 2, 1.0, .6, 2.1, "sash").w("Kitchen", "N", [10.4], 1.3, 1.0, 2.1, "sash").w("Living room", "W", [3.0, 6.0], 1.0, .6, 2.1, "sash").w("Garage", "E", 1, .9, 1.0, 1.9, "sash")
        (u.r("Landing", 4.5, 0, 5.7, 9.0, "hall", "woodfloor").r("Landing S", 5.7, 0, 6.9, 3.0, floor="woodfloor").r("Landing N", 5.7, 7.7, 6.9, 9.0, floor="woodfloor").r("Stair", 5.7, 3.0, 6.9, 7.7, "stair")
         .open(("Landing", "Landing S"), ("Landing", "Landing N"), ("Stair", "Landing N"))
         .r("Bed 1", 0, 0, 4.5, 3.8, floor="carpet").r("Bath", 0, 3.8, 4.5, 5.7, floor="tile").r("Bed 2", 0, 5.7, 4.5, 9.0, floor="carpet").r("Bed 3", 6.9, 0, 11.4, 3.8, floor="carpet").r("Ensuite", 6.9, 3.8, 11.4, 5.7, floor="tile").r("Main bed", 6.9, 5.7, 11.4, 9.0, floor="carpet"))
        (u.d("Bed 1", "Landing", y=2.0, ang=50).d("Bath", "Landing", y=4.75).d("Bed 2", "Landing", y=7.2).d("Bed 3", "Landing S", y=1.5).d("Main bed", "Landing N", y=8.3, hinge="hi").d("Ensuite", "Main bed", x=9.2))
        u.w("Bed 1", "S", 2, 1.0, .7, 2.1, "sash").w("Bed 3", "S", 2, 1.0, .7, 2.1, "sash").w("Landing S", "S", [6.2], .8, .7, 2.1, "sash").w("Bed 2", "N", 2, 1.0, .7, 2.1, "sash").w("Main bed", "N", 2, 1.0, .7, 2.1, "sash").w("Bath", "W", 1, .7, 1.2, 2.1, "sash").w("Main bed", "E", 1, .9, .7, 2.1, "sash")
        return Plan("L04_house_colonial", "Lane 4 - Two-storey house with garage", [floor("Ground floor", 0, 2.85, g, ext=.2, int_=.12), floor("Upstairs", 2.85, 2.7, u, ext=.2, int_=.12)], public=False,
                    roof={"type": "gable", "ridge": "x", "pitch": 30, "over": .4, "garage": True})

    def cottage():
        p = Part()
        (p.r("Living room", 0, 0, 5.2, 4.3, floor="woodfloor").r("Kitchen", 5.2, 0, 9.8, 3.4, floor="tile").r("Hall", 3.4, 4.3, 5.2, 7.6, floor="woodfloor").r("Bed 1", 0, 4.3, 3.4, 7.6, floor="carpet").r("Bath", 5.2, 3.4, 7.0, 7.6, floor="tile").r("Bed 2", 7.0, 3.4, 9.8, 7.6, floor="carpet"))
        (p.d("Living room", "out", x=4.2, side="S", hinge="hi").d("Kitchen", "Living room", y=2.2, leaf="arch", w=1.6, h=2.3).d("Kitchen", "out", y=1.6, side="E").d("Hall", "Living room", x=4.3, leaf="arch", w=1.1, h=2.3).d("Bed 1", "Hall", y=6.4).d("Bath", "Hall", y=5.2).d("Bed 2", "Kitchen", x=8.6, ang=60).d("Hall", "out", x=4.3, side="N"))
        p.w("Living room", "S", [1.9], 2.0, .5, 2.1, "sash").w("Kitchen", "S", 1, 1.5, .9, 2.1, "sash").w("Living room", "W", 1, 1.0, .7, 2.1, "sash").w("Bed 1", "N", 1, 1.2, .8, 2.1, "sash").w("Bath", "N", 1, .6, 1.3, 2.1, "sash").w("Bed 2", "N", 1, 1.2, .8, 2.1, "sash").w("Bed 2", "E", 1, .9, .8, 2.1, "sash")
        return Plan("L04_house_cottage", "Lane 4 - Small post-war house", [floor("Ground floor", 0, 2.75, p, ext=.2, int_=.12)], public=False, roof={"type": "gable", "ridge": "x", "pitch": 38, "over": .3})

    def bungalow():
        p = Part()
        (p.r("Living room", 0, 0, 5.0, 5.0, floor="woodfloor").r("Dining", 0, 5.0, 5.0, 8.4, floor="woodfloor").r("Kitchen", 0, 8.4, 5.0, 12.0, floor="tile").r("Bed 1", 5.0, 0, 9.0, 3.8, floor="carpet").r("Hall", 5.0, 3.8, 6.4, 12.0, "hall", "woodfloor").r("Bath", 6.4, 3.8, 9.0, 6.0, floor="tile").r("Bed 2", 6.4, 6.0, 9.0, 9.2, floor="carpet").r("Study", 6.4, 9.2, 9.0, 12.0, floor="woodfloor"))
        (p.d("Living room", "out", x=2.5, side="S").d("Living room", "Dining", leaf="arch", w=2.4, h=2.3).d("Dining", "Kitchen", x=2.5, leaf="arch", w=1.2, h=2.3).d("Bed 1", "Living room", y=2.6).d("Dining", "Hall", y=6.7, leaf="arch", w=1.1, h=2.3).d("Bath", "Hall", y=4.9).d("Bed 2", "Hall", y=7.6, ang=70).d("Study", "Hall", y=10.6).d("Kitchen", "out", x=2.0, side="N"))
        p.w("Living room", "S", [.95, 4.05], .9, .6, 2.1, "sash").w("Living room", "W", 1, 1.6, .7, 2.1, "sash").w("Dining", "W", 1, 1.4, .8, 2.1, "sash").w("Kitchen", "W", 1, 1.0, 1.0, 2.1, "sash").w("Bed 1", "S", 1, 1.6, .7, 2.1, "sash").w("Bed 1", "E", 1, .9, .7, 2.1, "sash").w("Bath", "E", 1, .6, 1.3, 2.1, "sash").w("Bed 2", "E", 1, 1.2, .8, 2.1, "sash").w("Study", "E", 1, 1.0, .8, 2.1, "sash").w("Study", "N", 1, 1.0, .8, 2.1, "sash")
        return Plan("L04_house_bungalow", "Lane 4 - Porch bungalow", [floor("Ground floor", 0, 2.85, p, ext=.2, int_=.12)], public=False, roof={"type": "gable", "ridge": "y", "pitch": 26, "over": .6, "porch": 2.4})

    def duplex():
        g, u = [], []
        for j, m in enumerate((None, 7.8)):
            p, q = Part(mx=m, tag=f" {'AB'[j]}"), Part(mx=m, tag=f" {'AB'[j]}")
            (p.r("Living room", 0, 0, 5.4, 5.0, floor="woodfloor").r("Entry", 5.4, 0, 7.8, 2.6, floor="woodfloor").r("Stair", 6.6, 2.6, 7.8, 7.2, "stair", stair=STR()).r("Passage", 5.4, 2.6, 6.6, 9.0, "hall", "woodfloor").r("WC", 6.6, 7.2, 7.8, 9.0, floor="tile").r("Kitchen", 0, 5.0, 5.4, 9.0, floor="tile")
             .open(("Entry", "Passage"), ("Entry", "Stair")))
            (p.d("Entry", "out", x=6.4, side="S").d("Living room", "Entry", y=1.3, leaf="arch", w=1.4, h=2.3).d("Kitchen", "Living room", x=2.6, leaf="arch", w=1.6, h=2.3).d("Kitchen", "Passage", y=6.6).d("WC", "Passage", leaf="arch", w=.9, h=2.3).d("Kitchen", "out", x=1.3, side="N"))
            p.w("Living room", "S", 1, 2.0, .5, 2.1, "sash").w("Living room", "W", 1, 1.0, .7, 2.1, "sash").w("Kitchen", "N", [3.8], 1.5, 1.0, 2.1, "sash").w("Kitchen", "W", 1, 1.0, .9, 2.1, "sash")
            (q.r("Landing", 5.4, 0, 6.6, 9.0, "hall", "woodfloor").r("Box room", 6.6, 0, 7.8, 2.6, floor="woodfloor").r("Stair", 6.6, 2.6, 7.8, 7.2, "stair").r("Landing N", 6.6, 7.2, 7.8, 9.0, floor="woodfloor").open(("Landing", "Landing N"), ("Stair", "Landing N"), ("Landing", "Box room"))
             .r("Bed 1", 0, 0, 5.4, 3.8, floor="carpet").r("Bath", 2.6, 3.8, 5.4, 5.8, floor="tile").r("Closet", 0, 3.8, 2.6, 5.8, floor="carpet").r("Bed 2", 0, 5.8, 5.4, 9.0, floor="carpet"))
            q.d("Bed 1", "Landing", y=2.2, ang=50).d("Bath", "Landing", y=4.8).d("Closet", "Bed 1", x=1.3).d("Bed 2", "Landing", y=7.2)
            q.w("Bed 1", "S", 2, 1.0, .7, 2.1, "sash").w("Bed 2", "N", 2, 1.0, .7, 2.1, "sash").w("Bed 1", "W", 1, .9, .7, 2.1, "sash").w("Landing N", "N", 1, .7, .7, 2.1, "sash")
            g.append(p), u.append(q)
        return Plan("L04_house_duplex", "Lane 4 - Duplex", [floor("Ground floor", 0, 2.85, *g, ext=.2, int_=.12), floor("Upstairs", 2.85, 2.7, *u, ext=.2, int_=.12)], public=False, roof={"type": "hip", "pitch": 26, "over": .5})

    def ell():
        p = Part()
        (p.r("Living room", 6.0, 0, 11.4, 5.2, floor="woodfloor").r("Kitchen", 6.0, 5.2, 11.4, 8.8, floor="tile").r("Hall", 11.4, 3.8, 18.0, 5.2, "hall", "woodfloor").r("Bed 1", 11.4, 0, 14.7, 3.8, floor="carpet").r("Bed 2", 14.7, 0, 18.0, 3.8, floor="carpet").r("Bath", 11.4, 5.2, 13.8, 8.8, floor="tile").r("Main bed", 13.8, 5.2, 18.0, 8.8, floor="carpet")
         .r("Garage", 0, -3.0, 6.0, 3.6).r("Family room", 0, 3.6, 6.0, 8.8, floor="woodfloor"))
        (p.d("Living room", "out", x=7.2, side="S").d("Kitchen", "Living room", x=8.6, leaf="arch", w=2.0, h=2.3).d("Family room", "Kitchen", y=7.0, leaf="arch", w=1.6, h=2.3).d("Family room", "out", x=3.0, side="N").d("Garage", "out", x=3.0, side="S", leaf="roller", w=4.8, h=2.2).d("Garage", "Family room", x=4.6)
         .d("Living room", "Hall", y=4.5, leaf="arch", w=1.0, h=2.3).d("Bed 1", "Hall", x=13.0, ang=60).d("Bed 2", "Hall", x=16.2).d("Bath", "Hall", x=12.6).d("Main bed", "Hall", x=15.0))
        p.w("Living room", "S", [9.6], 2.4, .5, 2.1, "sash").w("Bed 1", "S", 1, 1.4, .8, 2.1, "sash").w("Bed 2", "S", 1, 1.4, .8, 2.1, "sash").w("Kitchen", "N", 1, 1.6, 1.0, 2.1, "sash").w("Family room", "N", [1.4], 1.2, .7, 2.1, "sash").w("Family room", "W", 1, 1.4, .7, 2.1, "sash").w("Bath", "N", 1, .7, 1.3, 2.1, "sash").w("Main bed", "N", 1, 1.5, .8, 2.1, "sash").w("Main bed", "E", 1, .9, .8, 2.1, "sash").w("Garage", "W", 1, .9, 1.0, 1.9, "sash")
        return Plan("L04_house_ell", "Lane 4 - L-shaped ranch with garage", [floor("Ground floor", 0, 2.75, p, ext=.2, int_=.12)], public=False, roof={"type": "ell", "pitch": 22, "over": .5})

    return [ranch(), colonial(), cottage(), bungalow(), duplex(), ell()]


# ---- lane 9: hamlet over a tunnel loop ---------------------------------------------------
DOWN = 3.6                           # tunnel floor below the houses
S1, S2, S3 = (-35.4, -.4, -30.0, 2.4), (26.0, -.4, 31.4, 2.4), (-1.4, 24.0, 1.4, 29.4)
DOWN_NOTE = "stairs down to the tunnels, bottom landing below this one"


def hamlet():
    """Three houses sit over the tunnel stairs, so their plans use the lane's own coordinates."""
    k = dict(ext=.25, int_=.15)
    a = Part()
    (a.r("Stair down", *S1, "stair").r("Kitchen", -30.0, -3.6, -25.4, 2.4, floor="tile").r("Front room", -35.4, -7.6, -30.0, -.4, floor="tile").r("Bed 1", -35.4, 2.4, -31.2, 6.6, floor="tile").r("Bed 2", -31.2, 2.4, -25.4, 6.6, floor="tile").r("Porch room", -30.0, -7.6, -25.4, -3.6, floor="tile"))
    (a.d("Kitchen", "Stair down", y=1.0, leaf="arch", w=1.3, h=2.3).d("Front room", "out", x=-33.8, side="S", ang=50).d("Porch room", "Front room", y=-5.6, leaf="arch", w=1.4, h=2.3).d("Kitchen", "Porch room", x=-27.6).d("Kitchen", "out", y=-1.6, side="E").d("Bed 2", "Kitchen", x=-27.6).d("Bed 1", "Bed 2", y=4.5))
    a.w("Front room", "W", 1, 1.2, .9, 2.1, "grille").w("Front room", "S", [-31.6], 1.2, .9, 2.1, "grille").w("Porch room", "S", 1, 1.4, .9, 2.1, "grille").w("Porch room", "E", 1, 1.2, .9, 2.1, "grille").w("Bed 1", "N", 1, 1.2, .9, 2.1, "grille").w("Bed 2", "N", 1, 1.2, .9, 2.1, "grille").w("Bed 1", "W", 1, .8, .9, 2.1, "grille")
    b = Part()
    (b.r("Stair down", *S2, "stair").r("Shop", 19.6, -4.8, 26.0, 2.4, floor="tile").r("Back store", 26.0, -4.8, 31.4, -.4).r("Living room", 19.6, 2.4, 25.4, 7.2, floor="tile").r("Bed 1", 25.4, 2.4, 31.4, 7.2, floor="tile"))
    (b.d("Shop", "Stair down", y=1.0, leaf="arch", w=1.3, h=2.3).d("Shop", "out", x=21.4, side="S", ang=80).d("Shop", "out", y=-1.0, side="W").d("Back store", "Shop", y=-2.8).d("Living room", "Shop", x=22.4).d("Bed 1", "Living room", y=4.8).d("Living room", "out", y=5.4, side="W"))
    b.w("Shop", "S", [24.2], 2.2, .8, 2.2, "shop").w("Living room", "N", 1, 1.4, .9, 2.1, "grille").w("Bed 1", "N", 1, 1.2, .9, 2.1, "grille").w("Bed 1", "E", 1, 1.0, .9, 2.1, "grille").w("Back store", "E", 1, .7, 1.6, 2.2, "grille")
    c = Part()
    (c.r("Stair down", *S3, "stair").r("Workshop", -6.4, 17.4, 3.6, 24.0).r("Office", -6.4, 24.0, -1.4, 29.4, floor="tile").r("Parts store", 1.4, 24.0, 6.2, 29.4).r("Paint room", 3.6, 17.4, 6.2, 24.0))
    (c.d("Workshop", "Stair down", x=0, leaf="arch", w=1.3, h=2.3).d("Workshop", "out", x=-3.4, side="S", leaf="roller", w=3.2, h=2.5).d("Workshop", "out", x=1.0, side="S").d("Office", "Workshop", x=-4.4, ang=70).d("Parts store", "Workshop", x=2.5).d("Paint room", "Workshop", y=20.4).d("Office", "out", y=26.8, side="W"))
    c.w("Office", "N", 1, 1.4, .9, 2.1, "grille").w("Workshop", "W", 2, 1.4, 1.3, 2.2, "grille").w("Paint room", "E", 1, 1.0, 1.3, 2.2, "grille").w("Parts store", "E", 1, .7, 1.6, 2.2, "grille")

    def small(name, title, build, h=2.9, **kw):
        p = Part()
        build(p)
        return Plan(name, title, [floor("Ground floor", 0, h, p, **k)], public=False, roof=kw.pop("roof", {"type": "flat"}), **kw)

    def h4(p):
        (p.r("Living room", 0, 0, 4.4, 4.6, floor="tile").r("Kitchen", 4.4, 0, 7.8, 4.6, floor="tile").r("Bed 1", 0, 4.6, 4.0, 8.4, floor="tile").r("Bath", 4.0, 4.6, 5.8, 8.4, floor="tile").r("Bed 2", 5.8, 4.6, 9.4, 8.4, floor="tile").r("Porch", 7.8, 0, 9.4, 4.6, "open", h=1.0)
         .d("Living room", "out", x=2.0, side="S").d("Kitchen", "Living room", y=2.2, leaf="arch", w=1.4, h=2.3).d("Kitchen", "Porch", y=2.4).d("Bed 1", "Living room", x=3.0).d("Bath", "Kitchen", x=5.1).d("Bed 2", "Kitchen", x=6.8, ang=60)
         .d("Porch", "out", y=2.3, side="E", leaf="arch", w=1.2, h=1.0)
         .w("Living room", "W", 1, 1.4, .9, 2.1, "grille").w("Kitchen", "S", 1, 1.4, 1.0, 2.1, "grille").w("Bed 1", "W", 1, 1.2, .9, 2.1, "grille").w("Bed 2", "N", 1, 1.2, .9, 2.1, "grille").w("Bath", "N", 1, .5, 1.6, 2.1, "grille"))

    def h5(p):
        (p.r("Living room", 0, 0, 5.2, 5.0, floor="tile").r("Bed 1", 0, 5.0, 5.2, 8.6, floor="tile").r("Kitchen", 5.2, 0, 8.4, 3.6, floor="tile").r("Bath", 5.2, 3.6, 8.4, 5.6, floor="tile").r("Bed 2", 5.2, 5.6, 8.4, 8.6, floor="tile")
         .d("Living room", "out", x=1.4, side="S").d("Bed 1", "Living room", x=3.0, ang=70).d("Kitchen", "Living room", y=1.8).d("Bath", "Living room", y=4.3, hinge="hi").d("Bed 2", "Bed 1", y=7.0).d("Kitchen", "out", y=1.8, side="E")
         .w("Living room", "S", [3.6], 1.6, .9, 2.1, "grille").w("Bed 1", "W", 1, 1.2, .9, 2.1, "grille").w("Kitchen", "S", 1, 1.0, 1.0, 2.1, "grille").w("Bed 2", "E", 1, 1.0, .9, 2.1, "grille"))

    def h6(p):
        (p.r("Room 1", 0, 0, 4.2, 4.2, floor="tile").r("Room 2", 4.2, 0, 8.0, 4.2, floor="tile").r("Kitchen", 0, 4.2, 4.2, 7.0, floor="tile").r("Yard", 4.2, 4.2, 8.0, 7.0, "open", h=2.2)
         .d("Room 1", "out", x=2.1, side="S", ang=40).d("Room 2", "Room 1", y=2.1).d("Kitchen", "Room 1", x=2.8).d("Kitchen", "Yard", y=5.6).d("Yard", "out", x=6.0, side="N")
         .w("Room 2", "S", 1, 1.2, .9, 2.1, "grille").w("Room 1", "W", 1, 1.0, .9, 2.1, "grille").w("Kitchen", "W", 1, .9, 1.1, 2.1, "grille"))

    def h7(p):
        (p.r("Hall", 4.0, 0, 6.2, 9.0, "hall", "tile").r("Living room", 0, 0, 4.0, 5.0, floor="tile").r("Kitchen", 0, 5.0, 4.0, 9.0, floor="tile").r("Bed 1", 6.2, 0, 10.4, 3.6, floor="tile").r("Bath", 6.2, 3.6, 10.4, 5.6, floor="tile").r("Bed 2", 6.2, 5.6, 10.4, 9.0, floor="tile")
         .d("Hall", "out", x=5.1, side="S").d("Living room", "Hall", y=2.4, ang=80).d("Kitchen", "Hall", y=7.0).d("Bed 1", "Hall", y=1.8).d("Bath", "Hall", y=4.6).d("Bed 2", "Hall", y=7.2).d("Kitchen", "out", x=1.6, side="N")
         .w("Living room", "S", 1, 1.6, .9, 2.1, "grille").w("Kitchen", "W", 1, 1.0, 1.0, 2.1, "grille").w("Bed 1", "S", 1, 1.4, .9, 2.1, "grille").w("Bed 2", "E", 1, 1.2, .9, 2.1, "grille").w("Bath", "E", 1, .5, 1.6, 2.1, "grille"))

    def h8(p):
        (p.r("Living room", 0, 0, 5.0, 4.2, floor="tile").r("Kitchen", 5.0, 0, 8.4, 4.2, floor="tile").r("Bed 1", 0, 4.2, 3.6, 8.2, floor="tile").r("Bath", 3.6, 4.2, 5.4, 8.2, floor="tile").r("Terrace", 5.4, 4.2, 8.4, 8.2, "open", h=1.0)
         .d("Living room", "out", x=1.4, side="S").d("Kitchen", "Living room", y=2.0, leaf="arch", w=1.4, h=2.3).d("Kitchen", "Terrace", x=7.2, ang=50).d("Bed 1", "Living room", x=2.4).d("Bath", "Living room", x=4.4, hinge="hi")
         .d("Terrace", "out", y=6.4, side="E", leaf="arch", w=1.2, h=1.0)
         .w("Living room", "S", [3.7], 1.4, .9, 2.1, "grille").w("Kitchen", "S", 1, 1.0, 1.0, 2.1, "grille").w("Kitchen", "E", 1, .9, 1.0, 2.1, "grille").w("Bed 1", "W", 1, 1.2, .9, 2.1, "grille").w("Bed 1", "N", 1, .9, .9, 2.1, "grille").w("Bath", "N", 1, .5, 1.6, 2.1, "grille"))

    def chapel(p):
        p.r("Nave", 0, 0, 6.6, 10.4, floor="tile", tall=True).r("Sacristy", 0, 10.4, 6.6, 13.4, floor="tile", tall=True)
        p.d("Nave", "out", x=3.3, side="S").d("Sacristy", "Nave", x=1.4).d("Sacristy", "out", y=11.9, side="E")
        p.w("Nave", "W", 3, .7, 1.6, 3.2, "wood").w("Nave", "E", 3, .7, 1.6, 3.2, "wood").w("Sacristy", "N", 1, .7, 1.2, 2.2, "wood")

    t = Part()
    hall = dict(kind="hall")
    (t.r("Stair 1", *S1, "stair", stair={**ST("W", 1.2), "up": True}, h=DOWN).r("Stair 2", *S2, "stair", stair={**ST("E", 1.2), "up": True}, h=DOWN).r("Stair 3", *S3, "stair", stair={**ST("N", 1.2), "up": True}, h=DOWN)
     .r("Loading bay", -7, -29, 6, -21.5).r("Tunnel A", -1, -21.5, 1, 0, **hall).r("Crossing", -1, 0, 1, 2, **hall).r("Tunnel B", -30, 0, -1, 2, **hall).r("Tunnel C", 1, 0, 26, 2, **hall).r("Tunnel D", -1, 2, 1, 24, **hall)
     .r("Tunnel E", -22, 2, -20, 17, **hall).r("Tunnel F", -20, 15, -1, 17, **hall)
     .r("Generator", 1, -20.5, 7, -14.5).r("Air plant", -7, -20.5, -1, -15.5).r("Bunk room", 1, -13, 9, -6.5).r("Cell block", -8, -14, -1, -9).r("Holding cell", -11.6, -14, -8, -9)
     .r("Command room", -13, 2, -5, 8.4).r("Armoury", -19, 2, -13, 7).r("Workshop", 5, 2, 14, 8).r("Store", 14, -5, 21, 0).r("Kitchen", 3, -5, 9, 0).r("Planning room", 1, 10, 8, 16).r("Radio room", -7, 10, -1, 15))
    t.open(("Tunnel A", "Crossing"), ("Tunnel B", "Crossing"), ("Tunnel C", "Crossing"), ("Tunnel D", "Crossing"), ("Tunnel E", "Tunnel F"))
    (t.d("Loading bay", "out", y=-25.2, side="E", leaf="roller", w=3.6, h=2.3).d("Loading bay", "Tunnel A", leaf="arch", w=1.5, h=2.2).d("Tunnel B", "Stair 1", leaf="arch", w=1.3, h=2.2).d("Tunnel C", "Stair 2", leaf="arch", w=1.3, h=2.2).d("Tunnel D", "Stair 3", leaf="arch", w=1.3, h=2.2)
     .d("Tunnel B", "Tunnel E", leaf="arch", w=1.5, h=2.2).d("Tunnel D", "Tunnel F", leaf="arch", w=1.5, h=2.2)
     .d("Generator", "Tunnel A", y=-17.5).d("Air plant", "Tunnel A", y=-18.0).d("Bunk room", "Tunnel A", y=-9.6, ang=60).d("Cell block", "Tunnel A", y=-11.4).d("Holding cell", "Cell block", y=-11.4)
     .d("Command room", "Tunnel B", x=-9.0, ang=70).d("Armoury", "Tunnel B", x=-16.0).d("Workshop", "Tunnel C", x=8.0).d("Workshop", "Tunnel C", x=12.4, hinge="hi").d("Store", "Tunnel C", x=17.5).d("Kitchen", "Tunnel C", x=6.0)
     .d("Planning room", "Tunnel D", y=13.0).d("Radio room", "Tunnel D", y=12.4).d("Command room", "Armoury", y=5.2))
    tun = floor("Tunnels", -DOWN, 2.6, t, ext=.3, int_=.3)
    tile = {"type": "gable", "ridge": "x", "pitch": 22, "over": .4, "cover": "claytile"}
    return [Plan("L09_house_1", "Lane 9 - House 1, stairs in the kitchen", [floor("Ground floor", 0, 2.9, a, **k)], public=False, roof={"type": "flat"}, note=DOWN_NOTE),
            Plan("L09_house_2", "Lane 9 - Corner shop, stairs behind the counter", [floor("Ground floor", 0, 2.9, b, **k)], public=False, roof={"type": "flat"}, note=DOWN_NOTE),
            Plan("L09_house_3", "Lane 9 - Car workshop, stairs at the back", [floor("Ground floor", 0, 3.1, c, **k)], public=False, roof={"type": "shed", "pitch": 6}, note=DOWN_NOTE),
            small("L09_house_4", "Lane 9 - House with side porch", h4, roof=tile), small("L09_house_5", "Lane 9 - House", h5, roof={**tile, "ridge": "y"}), small("L09_house_6", "Lane 9 - Two-room house with yard", h6),
            small("L09_house_7", "Lane 9 - Family house", h7, roof=tile), small("L09_house_8", "Lane 9 - House with terrace", h8), small("L09_chapel", "Lane 9 - Chapel", chapel, h=4.4, roof={**tile, "ridge": "y", "pitch": 28}),
            Plan("L09_tunnels", "Lane 9 - Tunnels under the hamlet", [tun], public=False, note="Built wider than real smuggling tunnels so a team can move. Three stairs up and one ramp, all on one loop.")]


# ---- lane 11: cargo ship on dry land -----------------------------------------------------
DECK = 7.6                           # main deck above the ground; keel blocks lift the hull 1.2 m


def ship():
    """89.8 x 13 m coaster. x runs stern to bow, holds 63 x 10 m, accommodation aft."""
    k = dict(ext=.15, int_=.10)
    DH = 2.7
    e0, e1 = Part(), Part()
    trunk = (34, -5, 37, -.7)
    (e0.r("Engine room", -39, -3.6, -33, 3.6, tall=True, h=2 * DH, wall="steelwall", floor="steelfloor").r("Engine room fwd", -33, -1.1, -26, 4.6, tall=True, h=2 * DH, wall="steelwall", floor="steelfloor")
     .r("Stair", -33, -5.4, -30, -1.1, "stair", wall="steelwall", stair=ST("S", 1.05)).r("Pump room", -30, -5.4, -26, -1.1, wall="steelwall", floor="steelfloor")
     .r("Hold 2", -26, -5, 5, 5, tall=True, h=2 * DH, wall="holdwall", floor="steelfloor").r("Hold 1", 5, -5, 34, 5, tall=True, h=2 * DH, wall="holdwall", floor="steelfloor").r("Hold 1 end", 34, -.7, 37, 5, tall=True, h=2 * DH, wall="holdwall", floor="steelfloor")
     .r("Stair fwd", *trunk, "stair", wall="steelwall", stair=ST("S", 1.05)).open(("Engine room", "Engine room fwd"), ("Hold 1", "Hold 1 end")))
    (e0.d("Engine room fwd", "Stair", x=-31.5, leaf="arch", w=1.3, h=2.3).d("Pump room", "Engine room fwd", x=-28.0).d("Hold 2", "Pump room", y=-3.4, rule="training door, a real ship has none here")
     .d("Hold 1", "Hold 2", y=0, leaf="arch", w=2.4, h=2.4).d("Hold 1 end", "Stair fwd", x=35.5, leaf="arch", w=1.3, h=2.3))
    (e1.r("Stair", -33, -5.4, -30, -1.1, "stair", wall="steelwall", stair=ST("S", 1.05)).r("Control room", -30, -5.4, -26, -1.1, wall="steelwall", floor="tile").r("Stair fwd", *trunk, "stair", wall="steelwall", stair=ST("S", 1.05))
     .d("Control room", "Stair", y=-1.75, side="W"))
    e1.w("Control room", "N", 1, 2.4, 1.0, 2.0, "alum")

    def deck(tag, port, star, extra=None):
        p = Part()
        p.r("Corridor", -41, -1.1, -26, 1.1, "hall", "tile", "steelwall").r("Stair", -33, -5.4, -30, -1.1, "stair", wall="steelwall", stair=ST("S", 1.05)).d("Corridor", "Stair", x=-31.5, leaf="arch", w=1.3, h=2.3)
        for x0, x1, n in port:
            p.r(n, x0, 1.1, x1, 5.4, floor="tile", wall="steelwall").d(n, "Corridor", x=x1 - .8, hinge="hi", ang=(70 if n in ("Mess", "Crew 2", "Captain") else 0)).w(n, "N", max(1, round((x1 - x0) / 3.6)), .7, 1.05, 1.75, "port")
        for x0, x1, n in star:
            p.r(n, x0, -5.4, x1, -1.1, floor="tile", wall="steelwall").d(n, "Corridor", x=x1 - .8, hinge="hi").w(n, "S", 1, .7, 1.05, 1.75, "port")
        p.d("Corridor", "out", side="W", y=0, swing_out=True).d("Corridor", "out", side="E", y=0, swing_out=True)
        return p
    d1 = deck("1", [(-41, -33.5, "Mess"), (-33.5, -29.75, "Galley"), (-29.75, -26, "Dry store")], [(-41, -37, "Laundry"), (-37, -33, "Changing room"), (-30, -26, "Ship office")])
    (d1.r("Stair fwd", *trunk, "stair", wall="steelwall").d("Stair fwd", "out", y=-1.75, side="E", swing_out=True).r("Forecastle store", 38.6, -3.2, 41.4, 3.2, wall="steelwall", floor="steelfloor").d("Forecastle store", "out", y=1.6, side="W", swing_out=True))
    d2 = deck("2", [(-41, -37.25, "Crew 1"), (-37.25, -33.5, "Crew 2"), (-33.5, -29.75, "Crew 3"), (-29.75, -26, "Crew 4")], [(-41, -37, "Crew 5"), (-37, -33, "Crew 6"), (-30, -26, "Day room")])
    d3 = deck("3", [(-41, -37.25, "Second officer"), (-37.25, -33.5, "Chief officer"), (-33.5, -26, "Captain")], [(-41, -37, "Hospital"), (-37, -33, "Pilot"), (-30, -26, "Chief engineer")])
    b = Part()
    (b.r("Wheelhouse", -30, -5.4, -26, 5.4, floor="tile", wall="steelwall").r("Stair", -33, -5.4, -30, -1.1, "stair", wall="steelwall").r("Lobby", -33, -1.1, -30, 1.1, floor="tile", wall="steelwall").r("Chart room", -33, 1.1, -30, 5.4, floor="tile", wall="steelwall")
     .d("Lobby", "Stair", x=-31.5, leaf="arch", w=1.3, h=2.3).d("Wheelhouse", "Lobby", y=0).d("Chart room", "Wheelhouse", y=3.0).d("Lobby", "out", y=0, side="W", swing_out=True)
     .d("Wheelhouse", "out", x=-29.2, side="N", swing_out=True).d("Wheelhouse", "out", x=-29.2, side="S", swing_out=True)
     .w("Wheelhouse", "E", 7, 1.3, 1.0, 2.1, "bridge").w("Wheelhouse", "N", [-27.4], 1.4, 1.0, 2.1, "bridge").w("Wheelhouse", "S", [-27.4], 1.4, 1.0, 2.1, "bridge").w("Chart room", "W", 1, .7, 1.05, 1.75, "port"))
    z = DECK
    fl = [floor("Engine room and holds", z - 2 * DH, DH, e0, **k), floor("Control flat", z - DH, DH, e1, **k), floor("Main deck*", z, DH, d1, **k), floor("Crew deck", z + DH, DH, d2, **k), floor("Officers deck", z + 2 * DH, DH, d3, **k), floor("Bridge", z + 3 * DH, DH, b, **k)]
    return Plan("L11_ship", "Lane 11 - Cargo ship on dry land", fl, note="Based on an 89.8 x 13 m coaster with a 63 x 10 m hold. Stairs everywhere, no ladders.")


ALL = [hotel, lambda: apartments("L07_block_a", "Lane 7 - Flats, block A", 2, 4), lambda: apartments("L07_block_b", "Lane 7 - Flats, block B", 2, 3, 1),
       lambda: apartments("L07_block_c", "Lane 7 - Flats, block C", 1, 5), warehouse_a, warehouse_b, club, stronghold, village, suburb, hamlet, ship]
