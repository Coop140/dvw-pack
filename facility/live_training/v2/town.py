"""Mock Town plans (lane 1).

Homes, shops and workshops are drawn by code from eleven house types. Every one gets its own size and its own
room layout and has to pass the same plan rules as the hand-drawn buildings; a draft that breaks a rule is
thrown away and drawn again. The landmarks (mosque, town hall, school, police station) are drawn by hand.
"""
import random
from buildings import Part, floor, ST
from plan import Plan

EXT = dict(ext=.25, int_=.15)
DW = .95                                          # clear space kept from a door centre to a window edge


def u(r, a, b):
    return round(r.uniform(a, b), 2)


def wins(p, room, side, a, b, w=1.2, sill=.9, top=2.1, kind="grille", n=None, avoid=()):
    """Evenly spaced windows on one wall between a and b, never on top of a door."""
    n = max(1, int((b - a) / 2.5)) if n is None else n
    at = [a + (b - a) * (i + .5) / n for i in range(n)]
    at = [q for q in at if q - w / 2 > a + .36 and q + w / 2 < b - .36 and all(abs(q - d) > w / 2 + DW - .2 for d in avoid)]
    if at:
        p.w(room, side, at, w, sill, top, kind)


def stl(H):
    """Length of a switchback stair room for this storey height."""
    return 4.75 if H <= 3.05 else 5.05


# ---- house types: each returns (list of storeys, storey height, extra facts) ----------------
def row(r, sd):
    """Narrow town house: front room, stair across the middle, kitchen at the back."""
    H = r.choice((3.0, 3.0, 3.2))
    w, a, nf = u(r, 5.1 if H < 3.1 else 5.4, 6.7), u(r, 3.4, 4.7), r.choice((2, 2, 3))
    b, d = a + 2.4, a + 2.4 + u(r, 3.1, 4.8)
    c, m, up, out = w - u(r, 1.7, 2.0), (w / 2 if r.random() < .5 else None), r.random() < .45, []
    bal, ter = r.random() < .55, nf == 3 and r.random() < .5
    for k in range(nf):
        p, last = Part(mx=m), k == nf - 1
        p.r("Stair", 0, a, w, b, "stair", floor="tile", stair=ST("E", 1.25, r.choice("lr"), **({"top": True} if last and up and not ter else {})) if not last or up and not ter else None)
        if k == 0:
            fx = w - u(r, .95, 1.3)
            (p.r("Front room", 0, 0, w, a, floor="tile").r("Kitchen", 0, b, c, d, floor="tile").r("WC", c, b, w, d, floor="tile")
             .d("Front room", "out", x=fx, side="S", hinge="hi", ang=r.choice((0, 0, 0, 65))).d("Kitchen", "out", x=c - .9, side="N").d("WC", "Kitchen", y=(b + d) / 2))
            wins(p, "Front room", "S", 0, w, avoid=(fx,), n=2, w=1.1), wins(p, "Kitchen", "N", 0, c, .9, 1.0, 2.1, avoid=(c - .9,), n=2)
        else:
            f, g = ("Living room", "Bed 1") if k == 1 else ("Bed 2", "Terrace" if ter else "Bed 3")
            p.r(f, 0, 0, w, a, floor="tile")
            av = ()
            if bal and k == 1:
                av = (w * .5,)
                p.d(f, "out", x=av[0], side="S", rule="balcony door swings into the room").o("balcony", av[0], 0, "balcony", size=[round(min(w - .9, 3.4), 2), 1.1])
            wins(p, f, "S", 0, w, 1.0, kind="wood" if r.random() < .3 else "casement", avoid=av, n=3 if av else 2)
            if g == "Terrace":
                p.r(g, 0, b, w, d, "open", h=1.05).d("Terrace", "Stair", x=.76, rule="roof door swings onto the terrace")
            else:
                p.r(g, 0, b, c, d, floor="tile").r("Bath", c, b, w, d, floor="tile").d(g, "Stair", x=.76).d("Bath", g, y=(b + d) / 2)
                wins(p, g, "N", 0, c, 1.1, kind="casement", n=1), wins(p, "Bath", "N", c, w, .5, 1.6, 2.2, "casement", n=1)
        for f in ("Front room", "Living room", "Bed 2"):
            if any(q.name == f for q in p.rooms):
                p.d(f, "Stair", x=.76, ang=r.choice((0, 50, 70)))
        if k == 0:
            p.d("Kitchen", "Stair", x=.76, hinge="lo")
        for e in sd:
            wins(p, p.rooms[1].name, e, 0, a, 1.0, kind="casement", n=1)
        out.append(p)
    return out, H, dict(kind="row house", up=up and not ter, stair=(0, a, w, b), exit=("S", .76), m=m, w=w)


def shop(r, sd, front="Shop", nf=None):
    """Shop on the street, home above, own stair door at the side."""
    H = r.choice((3.0, 3.2))
    nf, sx, e, L = nf or r.choice((2, 2, 3)), 2.5, u(r, 1.95, 2.5), stl(H)
    q = e + L
    d = q if r.random() < .35 else q + u(r, 1.45, 4.2)
    x0 = u(r, 4.15, 7.2)
    w, m, up = round(x0 + sx, 2), None, r.random() < .4
    m = w / 2 if r.random() < .5 else None
    s, s2, s3 = u(r, .50, .64) * d, u(r, .40, .56) * d, u(r, .38, .6) * d
    bal, ter, glass, out = r.random() < .5, nf == 3 and r.random() < .5, r.random() < .4, []
    for k in range(nf):
        p, last = Part(mx=m), k == nf - 1
        lv = {"top": True} if last and up and not ter else {}
        p.r("Stair", x0, e, w, q, "stair", floor="tile", stair=ST("N", 1.25, r.choice("lr"), **lv) if not last or lv else None)
        back = d - q > 1.2
        if k == 0:
            p.r("Entry", x0, 0, w, e, floor="tile").r(front, 0, 0, x0, s, floor="tile").r("Store", 0, s, x0, d)
            p.d("Entry", "out", x=x0 + sx / 2, side="S").d("Entry", "Stair", x=x0 + sx / 2, leaf="arch", w=1.3, h=2.3)
            if glass:
                dx = x0 / 2
                p.d(front, "out", x=dx, side="S", swing_out=True, rule="shop door swings out to the pavement").w(front, "S", [dx / 2 - .1, x0 - dx / 2 + .1], round(min(2.2, dx - 1.2), 2), .5, 2.4, "shop")
            else:
                rw = round(min(3.2, x0 - 2.05), 2)
                p.d(front, "out", x=.42 + rw / 2, side="S", leaf="roller", w=rw, h=2.5, ang=r.choice((0, 100, 100, 55, 100))).d(front, "out", x=x0 - .85, side="S", swing_out=True, rule="shop door swings out to the pavement")
            p.d("Store", front, x=r.choice((1.0, x0 - 1.0)), ang=r.choice((0, 60)))
            bx = r.choice((1.2, x0 - 1.2))
            p.d("Store", "out", x=bx, side="N"), wins(p, "Store", "N", 0, x0, .7, 1.6, 2.2, avoid=(bx,), n=2)
            if back:
                p.r("WC", x0, q, w, d, floor="tile").d("WC", "Store", y=max((q + d) / 2, s + .75))
        else:
            p.r("Landing", x0, 0, w, e, floor="tile").d("Landing", "Stair", x=x0 + sx / 2, leaf="arch", w=1.3, h=2.3)
            wins(p, "Landing", "S", x0, w, .9, kind="casement", n=1)
            f, y = ("Living room", s2) if k == 1 else ("Bed 2", s3)
            p.r(f, 0, 0, x0, y, floor="tile").d(f, "Landing", y=e / 2 + .02, ang=r.choice((0, 60)))
            av = ()
            if bal and k == 1:
                av = (x0 * .5,)
                p.d(f, "out", x=av[0], side="S", rule="balcony door swings into the room").o("balcony", av[0], 0, "balcony", size=[round(min(x0 - .8, 4.2), 2), 1.15])
            wins(p, f, "S", 0, x0, 1.2, kind=r.choice(("casement", "alum", "wood")), avoid=av, n=(3 if x0 > 5.2 else 2) if av else None)
            if ter and last:
                p.r("Terrace", 0, y, x0, d, "open", h=1.05).d(f, "Terrace", x=x0 / 2)
                if back:
                    p.r("Store", x0, q, w, d).d("Store", "Terrace", y=(q + d) / 2)
            else:
                g = "Bed 1" if k == 1 else "Bed 3"
                if x0 > 4.9:
                    c = u(r, 2.5, x0 - 2.2)
                    p.r(g, 0, y, c, d, floor="tile").r("Kitchen" if k == 1 else "Bath", c, y, x0, d, floor="tile").d(g, f, x=c / 2 + .2).d("Kitchen" if k == 1 else "Bath", f, x=(c + x0) / 2)
                    wins(p, g, "N", 0, c, 1.1, kind="casement", n=1), wins(p, "Kitchen" if k == 1 else "Bath", "N", c, x0, .8, 1.1, 2.1, "casement", n=1)
                else:
                    p.r(g, 0, y, x0, d, floor="tile").d(g, f, x=x0 / 2), wins(p, g, "N", 0, x0, 1.2, kind="casement", n=1)
                if back:
                    b = "Bath" if k == 1 or x0 <= 4.9 else "Store"
                    p.r(b, x0, q, w, d, floor="tile").d(b, p.rooms[-2].name, y=max((q + d) / 2, y + .75)), wins(p, b, "N", x0, w, .5, 1.6, 2.2, "casement", n=1)
        far = "E" if m else "W"
        if far in sd:
            wins(p, p.rooms[2].name, "W", 0, s if k == 0 else y, 1.2, kind="casement", n=1)
        out.append(p)
    return out, H, dict(kind={"Shop": "shop with home above", "Restaurant": "cafe with home above", "Office": "office with home above"}.get(front, "shop with home above"), up=up and not ter, stair=(x0, e, w, q), exit=("S", x0 + sx / 2), m=m, w=w)


def hall1(r, sd):
    """One floor, rooms on both sides of a hall."""
    a, h, c, d = u(r, 3.2, 4.6), 2.3, u(r, 3.3, 4.7), u(r, 7.8, 11.2)
    w, m = round(a + h + c, 2), None
    m = w / 2 if r.random() < .5 else None
    y1, y2 = u(r, .42, .6) * d, u(r, .34, .46) * d
    p = Part(mx=m)
    (p.r("Hall", a, 0, a + h, d, "hall", "tile").r("Living room", 0, 0, a, y1, floor="tile").r("Kitchen", 0, y1, a, d, floor="tile").r("Bed 1", a + h, 0, w, y2, floor="tile").r("Bath", a + h, y2, w, y2 + 1.9, floor="tile").r("Bed 2", a + h, y2 + 1.9, w, d, floor="tile")
     .d("Hall", "out", x=a + h / 2, side="S", ang=r.choice((0, 0, 70))).d("Hall", "out", x=a + h / 2, side="N").d("Living room", "Hall", y=y1 / 2, ang=60).d("Kitchen", "Hall", y=(y1 + d) / 2).d("Bed 1", "Hall", y=y2 / 2).d("Bath", "Hall", y=y2 + .95).d("Bed 2", "Hall", y=(y2 + 1.9 + d) / 2, ang=r.choice((0, 45))))
    k = r.choice(("grille", "casement"))
    wins(p, "Living room", "S", 0, a, 1.4, kind=k, n=1), wins(p, "Bed 1", "S", a + h, w, 1.3, kind=k, n=1), wins(p, "Kitchen", "N", 0, a, 1.0, 1.0, 2.1, k, n=1), wins(p, "Bed 2", "N", a + h, w, 1.2, kind=k, n=1)
    if ("E" if m else "W") in sd:
        wins(p, "Living room", "W", 0, y1, 1.2, kind=k, n=1), wins(p, "Kitchen", "W", y1, d, .9, 1.0, 2.1, k, n=1)
    if ("W" if m else "E") in sd:
        wins(p, "Bed 1", "E", 0, y2, 1.1, kind=k, n=1), wins(p, "Bath", "E", y2, y2 + 1.9, .5, 1.6, 2.2, k, n=1), wins(p, "Bed 2", "E", y2 + 1.9, d, 1.1, kind=k, n=1)
    return [p], 3.0, dict(kind="hall house", up=False, m=m, w=w)


def hall2(r, sd, nf=None):
    """Bigger family house: hall and stair in the middle, rooms on both sides, two or three floors."""
    H = r.choice((3.0, 3.2))
    nf, L, a, c, h1 = nf or r.choice((2, 2, 2, 3)), stl(H), u(r, 3.4, 4.8), u(r, 3.4, 4.8), u(r, 4.5, 5.8)
    b, w = a + 2.4, round(a + 2.4 + c, 2)
    d = round(h1 + L, 2) if r.random() < .5 else round(h1 + L + u(r, 1.45, 2.0), 2)
    m, up, out = (w / 2 if r.random() < .5 else None), r.random() < .6, []
    y1, y2, bal = u(r, 2.7, h1 - 1.5), u(r, 2.7, h1 - 1.5), r.random() < .6
    for k in range(nf):
        p, last = Part(mx=m), k == nf - 1
        lv = {"top": True} if last and up else {}
        hall = "Hall" if k == 0 else "Landing"
        p.r("Stair", a, h1, b, h1 + L, "stair", floor="tile", stair=ST("N", 1.25, r.choice("lr"), **lv) if not last or lv else None).r(hall, a, 0, b, h1, "hall", "tile").d(hall, "Stair", x=a + 1.2, leaf="arch", w=1.3, h=2.3)
        z = (y1, y2) if k == 0 else (u(r, 2.7, h1 - 1.5), 1.95)
        n = (("Living room", "Dining room", "Kitchen", "Study") if k == 0 else ("Bed 1", "Bed 2", "Bath", "Main bed") if k == 1 else ("Bed 3", "Store", "Bath", "Bed 4"))
        if k == 0 and r.random() < .5:
            n = ("Guest room", "Living room", "Study", "Kitchen")
        (p.r(n[0], 0, 0, a, z[0], floor="tile").r(n[1], 0, z[0], a, d, floor="tile").r(n[2], b, 0, w, z[1], floor="tile").r(n[3], b, z[1], w, d, floor="tile")
         .d(n[0], hall, y=z[0] / 2, ang=r.choice((0, 60))).d(n[1], hall, y=(z[0] + h1) / 2).d(n[2], hall, y=z[1] / 2).d(n[3], hall, y=(z[1] + h1) / 2, ang=r.choice((0, 40))))
        if d - h1 - L > 1.2:
            p.r("Rear store", a, h1 + L, b, d).d("Rear store", n[1], y=h1 + L + (d - h1 - L) / 2)
            if k == 0:
                p.d("Rear store", "out", x=a + 1.2, side="N")
        elif k == 0:
            p.d(n[1], "out", x=a / 2, side="N")
        kd = r.choice(("grille", "casement", "alum")) if k else "grille"
        av = (a / 2,) if k == 0 and d - h1 - L <= 1.2 else ()
        if k == 0:
            p.d(hall, "out", x=a + 1.2, side="S", ang=r.choice((0, 0, 75)))
        elif k == 1 and bal:
            p.d(hall, "out", x=a + 1.2, side="S", rule="balcony door swings into the hall").o("balcony", a + 1.2, 0, "balcony", size=[2.9, 1.3])
        else:
            wins(p, hall, "S", a, b, 1.1, kind=kd, n=1)
        wins(p, n[0], "S", 0, a, 1.4, kind=kd, n=1), wins(p, n[2], "S", b, w, 1.4 if z[1] > 2 else .6, .9 if z[1] > 2 else 1.6, 2.1, kd, n=1), wins(p, n[1], "N", 0, a, 1.2, kind=kd, n=2 if av else 1, avoid=av), wins(p, n[3], "N", b, w, 1.2, kind=kd, n=1)
        if ("E" if m else "W") in sd:
            wins(p, n[0], "W", 0, z[0], 1.1, kind=kd, n=1), wins(p, n[1], "W", z[0], d, 1.1, kind=kd, n=2)
        if ("W" if m else "E") in sd:
            wins(p, n[3], "E", z[1], d, 1.1, kind=kd, n=2)
        out.append(p)
    return out, H, dict(kind="family house", up=up, stair=(a, h1, b, h1 + L), exit=("S", a + 1.2), m=m, w=w)


def court(r, sd):
    """Rooms around a walled yard with its own gate."""
    w, d, rd, rs = u(r, 10.4, 15), u(r, 10.4, 15), u(r, 4.2, 5.3), u(r, 3.9, 5.0)
    m, X, Y = (w / 2 if r.random() < .5 else None), w - rs, d - rd
    p = Part(mx=m)
    gate = r.random() < .65
    p.r("Yard", 0, 0, X, Y, "open", h=2.7)
    gx = u(r, 1.9, X - 1.9)
    if gate:
        p.d("Yard", "out", x=gx, side="S", leaf="gate", w=2.6 if X < 6.4 else 3.0, h=2.45)
    else:
        p.d("Yard", "out", x=gx, side="S", rule="yard door swings into the yard")
    x1 = u(r, .30, .44) * w
    x2 = u(r, max(x1 + 2.4, X - 1.2), max(x1 + 2.5, X + .6)) if w > 11 else None
    if x2:
        p.r("Living room", 0, Y, x1, d, floor="tile").r("Kitchen", x1, Y, x2, d, floor="tile").r("Bed 1", x2, Y, w, d, floor="tile").d("Bed 1", "Kitchen", y=Y + rd * .5)
        p.d("Kitchen", "Yard", x=(x1 + min(x2, X)) / 2)
        wins(p, "Bed 1", "N", x2, w, 1.1, n=1)
    else:
        p.r("Living room", 0, Y, x1, d, floor="tile").r("Kitchen", x1, Y, w, d, floor="tile").d("Kitchen", "Yard", x=(x1 + X) / 2)
    p.d("Living room", "Yard", x=x1 / 2, ang=r.choice((0, 70)))
    wins(p, "Living room", "N", 0, x1, .8, 1.5, 2.2, n=1)
    if Y > 6.3:
        y1 = u(r, .46, .56) * Y
        p.r("Shop" if r.random() < .5 else "Guest room", X, 0, w, y1, floor="tile").r("Bed 2", X, y1, w, Y, floor="tile").d("Bed 2", "Yard", y=(y1 + Y) / 2)
        wins(p, "Bed 2", "W", y1, Y, .8, avoid=((y1 + Y) / 2,), n=2)
    else:
        y1 = Y
        p.r("Shop" if r.random() < .5 else "Guest room", X, 0, w, Y, floor="tile")
    f = next(q.name for q in p.rooms if q.name in ("Shop", "Guest room"))
    p.d(f, "Yard", y=y1 / 2, hinge="hi")
    if f == "Shop":
        p.d(f, "out", x=X + rs / 2, side="S", leaf="roller", w=round(min(2.6, rs - 1.1), 2), h=2.4, ang=100)
    else:
        wins(p, f, "S", X, w, 1.2, n=1)
    return [p], 3.0, dict(kind="courtyard house", up=False, m=m, w=w, gate=gate)


def front(r, sd):
    """Small house: big room on the street, small rooms behind it."""
    w, a = u(r, 6.6, 9.6), u(r, 3.7, 5.0)
    b, m = a + u(r, 3.0, 4.6), (w / 2 if r.random() < .5 else None)
    x1 = u(r, .36, .44) * w
    p, dx = Part(mx=m), u(r, 1.0, w - 1.0)
    (p.r("Living room", 0, 0, w, a, floor="tile").r("Kitchen", 0, a, x1, b, floor="tile").r("Bath", x1, a, x1 + 1.75, b, floor="tile").r("Bed 1", x1 + 1.75, a, w, b, floor="tile")
     .d("Living room", "out", x=dx, side="S", ang=r.choice((0, 0, 60))).d("Kitchen", "Living room", x=x1 / 2, ang=r.choice((0, 75))).d("Bath", "Living room", x=x1 + .875).d("Bed 1", "Living room", x=(x1 + 1.75 + w) / 2).d("Kitchen", "out", x=x1 / 2, side="N"))
    k = r.choice(("grille", "casement", "wood"))
    wins(p, "Living room", "S", 0, w, 1.3, kind=k, avoid=(dx,), n=3 if w > 7.6 else 2), wins(p, "Bed 1", "N", x1 + 1.75, w, 1.2, kind=k, n=1), wins(p, "Bath", "N", x1, x1 + 1.75, .5, 1.6, 2.2, k, n=1)
    for e in sd:
        wins(p, "Living room", e, 0, a, 1.2, kind=k, n=1)
    return [p], 3.0, dict(kind="small house", up=False, m=m, w=w)


def deep(r, sd):
    """Long narrow house: front room, then a passage past the other rooms."""
    w, y1, y2 = u(r, 5.7, 7.4), u(r, 3.5, 4.6), u(r, 2.7, 3.7)
    y2, y3 = y1 + y2, y1 + y2 + 1.75
    d, m, q = y3 + u(r, 2.9, 4.0), (w / 2 if r.random() < .5 else None), 1.55
    p, dx = Part(mx=m), u(r, 1.0, w - 1.0)
    (p.r("Living room", 0, 0, w, y1, floor="tile").r("Passage", 0, y1, q, d, "hall", "tile").r("Bed 1", q, y1, w, y2, floor="tile").r("Bath", q, y2, w, y3, floor="tile").r("Kitchen", q, y3, w, d, floor="tile")
     .d("Living room", "out", x=dx, side="S").d("Living room", "Passage", x=q / 2 + .02, leaf="arch", w=1.1, h=2.3).d("Bed 1", "Passage", y=(y1 + y2) / 2, ang=r.choice((0, 60))).d("Bath", "Passage", y=(y2 + y3) / 2).d("Kitchen", "Passage", y=(y3 + d) / 2 - .3).d("Kitchen", "out", x=w - 1.1, side="N"))
    k = r.choice(("grille", "casement"))
    wins(p, "Living room", "S", 0, w, 1.2, kind=k, avoid=(dx,), n=2), wins(p, "Passage", "N", 0, q, .6, 1.2, 2.1, k, n=1), wins(p, "Kitchen", "N", q, w, 1.0, 1.0, 2.1, k, avoid=(w - 1.1,), n=2)
    if ("W" if m else "E") in sd:
        wins(p, "Bed 1", "E", y1, y2, 1.2, kind=k, n=1), wins(p, "Kitchen", "E", y3, d, 1.0, 1.0, 2.1, k, n=1), wins(p, "Living room", "E", 0, y1, 1.2, kind=k, n=1)
    return [p], 3.0, dict(kind="long house", up=False, m=m, w=w)


def work(r, sd):
    """Workshop: tall bay with roller shutters, office and store at the side."""
    x0, o, d = u(r, 5.4, 9.8), u(r, 2.9, 4.0), u(r, 8.0, 12.5)
    w, y1 = round(x0 + o, 2), u(r, .36, .5) * d
    m, two = (w / 2 if r.random() < .5 else None), x0 > 8.2
    p = Part(mx=m)
    (p.r("Workshop", 0, 0, x0, d, tall=True).r("Office", x0, 0, w, y1, floor="tile", tall=True).r("Parts store", x0, y1, w, d, tall=True)
     .d("Office", "out", x=x0 + o / 2, side="S").d("Office", "Workshop", y=y1 * .55, ang=r.choice((0, 70))).d("Parts store", "Workshop", y=(y1 + d) / 2).d("Workshop", "out", x=x0 - 1.1, side="N"))
    for i in range(2 if two else 1):
        p.d("Workshop", "out", x=x0 * (.27 + .46 * i) if two else x0 / 2, side="S", leaf="roller", w=3.2 if two or x0 > 6 else 2.9, h=3.0, ang=(100, 60, 0)[(i + int(d)) % 3])
    wins(p, "Workshop", "N", 0, x0 - 1.9, 1.7, 1.7, 3.1, "steel"), wins(p, "Parts store", "N", x0, w, .9, 1.9, 2.8, "steel", n=1)
    if ("E" if m else "W") in sd:
        wins(p, "Workshop", "W", 0, d, 1.7, 1.7, 3.1, "steel")
    return [p], r.choice((3.9, 4.2)), dict(kind="workshop", up=False, m=m, w=w)


def cafe(r, sd):
    """Tea house or cafe: one big room with shop windows, kitchen behind."""
    w, a = u(r, 7.2, 11.2), u(r, 4.6, 6.2)
    d, m = a + u(r, 2.7, 3.8), (w / 2 if r.random() < .5 else None)
    x1 = u(r, .40, .50) * w
    x2 = x1 + 1.8
    p, dx = Part(mx=m), w * r.choice((.32, .5, .68))
    (p.r("Restaurant", 0, 0, w, a, floor="tile").r("Kitchen", 0, a, x1, d, floor="tile").r("WC", x1, a, x2, d, floor="tile").r("Store", x2, a, w, d)
     .d("Restaurant", "out", x=dx, side="S", swing_out=True, rule="shop door swings out to the pavement", ang=r.choice((0, 60))).d("Kitchen", "Restaurant", x=x1 / 2, ang=r.choice((0, 70))).d("WC", "Restaurant", x=x1 + .9).d("Store", "Restaurant", x=(x2 + w) / 2).d("Kitchen", "out", x=x1 / 2, side="N"))
    for s0, s1 in ((0, dx - .5), (dx + .5, w)):
        if s1 - s0 > 1.7:
            p.w("Restaurant", "S", [(s0 + s1) / 2], round(min(3.0, s1 - s0 - .8), 2), .5, 2.5, "shop")
    for e in sd:
        wins(p, "Restaurant", e, 0, a, 1.8, .5, 2.4, "shop", n=1)
    return [p], 3.2, dict(kind="tea house", up=False, m=m, w=w)


def twin(r, sd):
    """Two lock-up shops side by side with a store behind each."""
    x1, x2, a = u(r, 3.6, 5.8), u(r, 3.6, 5.8), u(r, 3.4, 4.8)
    w, d, p = round(x1 + x2, 2), a + u(r, 1.9, 3.0), Part()
    (p.r("Shop A", 0, 0, x1, a, floor="tile").r("Shop B", x1, 0, w, a, floor="tile").r("Store A", 0, a, x1, d).r("Store B", x1, a, w, d)
     .d("Store A", "Shop A", x=1.0).d("Store B", "Shop B", x=w - 1.0, hinge="hi").d("Store A", "out", x=x1 - 1.1, side="N").d("Store B", "out", x=x1 + 1.1, side="N"))
    for n, c, L in (("Shop A", x1 / 2, x1), ("Shop B", x1 + x2 / 2, x2)):
        p.d(n, "out", x=c, side="S", leaf="roller", w=round(min(L - .95, 3.6), 2), h=2.5, ang=r.choice((100, 100, 0, 50)))
    return [p], 3.0, dict(kind="pair of shops", up=False, m=None, w=w)


def flats(r, sd):
    """Corner block of flats: one stair, two flats of different size on every landing."""
    nf, ky = r.choice((3, 4)), u(r, .97, 1.06)
    ka, kb, L = u(r, .92, 1.12), u(r, .92, 1.12), 6.3 * ky
    XA, XB, d = 7.5 * ka, 7.5 * kb, round(12 * ky, 2)
    w, out, ps = round(XA + 3.0 + XB, 2), [], 0
    for k in range(nf):
        last, c = k == nf - 1, Part()
        c.r("Stair", XA, 0, XA + 3.0, L, "stair", floor="tile", stair=ST(near=1.9, **({"top": True} if last else {})))
        if k == 0:
            c.d("Stair", "out", x=XA + 1.5, side="S", swing_out=True, rule="public outside door swings out")
        else:
            c.w("Stair", "S", [XA + 1.5], 1.4, .9, 2.2)
        parts = [c]
        for j, (X, kx) in enumerate(((XA, ka), (XB, kb))):
            f = Part(mx=None if j == 0 else w / 2, tag=f" {k * 2 + j + 1}")
            x = lambda v, kx=kx, X=X: round(v * kx if v <= 7.5 else X + (v - 7.5), 3)
            y = lambda v: round(v * ky, 3)
            (f.r("Entry", x(4.4), 0, X, y(3.0), floor="tile").r("Hall", x(4.4), y(3.0), X, L, "hall", "tile").r("Living", 0, 0, x(4.4), y(4.2), floor="woodfloor").r("Bath", x(2.2), y(4.2), x(4.4), L, floor="tile")
             .r("Lobby", 0, y(4.2), x(2.2), L, floor="woodfloor").r("Bed 1", 0, L, x(3.4), d, floor="woodfloor").r("Bed 2", x(3.4), L, x(6.0), d, floor="woodfloor").r("Kitchen", x(6.0), L, X + 1.5, d, floor="tile").open(("Lobby", "Bed 1")))
            (f.d("Entry", "=Stair", y=.98, ang=(75 if (k + j) % 3 == 1 else 0)).d("Entry", "Hall", leaf="arch", w=1.4, h=2.3).d("Living", "Entry", y=1.9, ang=60).d("Lobby", "Living", x=x(1.1), ang=50).d("Bath", "Hall", y=y(5.2), hinge="hi")
             .d("Bed 2", "Hall", x=x(5.2), hinge="hi", ang=40).d("Kitchen", "Hall", x=x(6.75), hinge="hi"))
            f.w("Living", "S", [x(1.15)], 1.3, .8, 2.2).w("Entry", "S", [x(5.95)], .9, 1.2, 2.2).w("Bed 1", "N", [x(1.7)], 1.4, .8, 2.2).w("Bed 2", "N", [x(4.7)], 1.2, .8, 2.2).w("Kitchen", "N", [x(7.5)], 1.4, .9, 2.2)
            if k:
                f.d("Living", "out", x=x(3.2), side="S", hinge="hi", rule="balcony door swings into the room").o("balcony", x(2.2), 0, "balcony", size=[round(3.6 * kx, 2), 1.3])
            else:
                f.w("Living", "S", [x(3.2)], 1.2, .8, 2.2)
            if ("W" if j == 0 else "E") in sd:
                f.w("Bed 1", "W", [y(9.4)], 1.2, .8, 2.2)
            parts.append(f)
        out.append(parts)
    return out, 3.0, dict(kind="block of flats", up=True, stair=(XA, 0, XA + 3.0, L), exit=("E", 1.0), m=None, w=w)


TYPES = dict(row=row, shop=shop, hall1=hall1, hall2=hall2, court=court, front=front, deep=deep, work=work, cafe=cafe, twin=twin, flats=flats)


def make(name, kind, seed, sides=("E", "W")):
    """One checked plan, or None when this seed breaks a rule. The same seed gives the same rooms; sides = walls that may have windows."""
    r = random.Random(f"{kind}-{seed}")
    try:
        ps, H, info = TYPES[kind](r, sides)
        fl = [floor("Ground floor" if k == 0 else f"Floor {k}", round(H * k, 3), H, *(p if isinstance(p, list) else [p]), **EXT) for k, p in enumerate(ps)]
        if info["up"]:                                 # the stair comes out on the roof under its own small roof
            x0, y0, x1, y1 = info["stair"]
            q = Part(mx=info["m"]).r("Stair", x0, y0, x1, y1, "stair", floor="tile")
            e, at = info["exit"]
            q.d("Stair", "out", side=e, swing_out=True, rule="roof exit swings onto the roof", **({"x": at} if e in "NS" else {"y": y0 + at}))
            fl.append(floor("Roof", round(H * len(ps), 3), 2.6, q, **EXT))
        p = Plan(name, "Lane 1 - " + info["kind"][0].upper() + info["kind"][1:], fl, public=False, note=info["kind"])
    except AssertionError:
        return None
    if p.check()[0]:
        return None
    p.info = info
    return p


# ---- landmarks -----------------------------------------------------------------------------
def mosque():
    p = Part()
    (p.r("Porch", 0, 0, 14, 3.6, "open", h=.6).r("Prayer hall", 0, 3.6, 14, 17.4, tall=True, h=5.4, floor="carpet").r("Wash room", 14, 10.4, 18.4, 17.4, floor="tile").r("Library", 14, 3.6, 18.4, 10.4, floor="carpet")
     .d("Porch", "out", x=7, side="S", leaf="arch", w=3.0, h=.6).d("Prayer hall", "Porch", x=5.6, rule="swings into the hall").d("Prayer hall", "Porch", x=8.4, hinge="hi", ang=70, rule="swings into the hall").d("Wash room", "Prayer hall", y=15.6).d("Library", "Prayer hall", y=6.0)
     .d("Wash room", "out", y=12.0, side="E").d("Library", "out", x=16.2, side="S"))
    p.w("Prayer hall", "W", 4, 1.0, 1.0, 3.6, "wood").w("Prayer hall", "N", [2.4, 11.6], 1.0, 1.0, 3.6, "wood").w("Prayer hall", "S", [2.2, 11.8], 1.0, 1.0, 3.6, "wood").w("Library", "E", 2, 1.0, .9, 2.3, "wood").w("Wash room", "N", 2, .7, 1.7, 2.3, "wood")
    return Plan("L01_mosque", "Lane 1 - Mosque", [floor("Ground floor", 0, 3.2, p, ext=.35, int_=.2)], public=False, note="mosque")


def town_hall():
    g, q = Part(), Part()
    (g.r("Lobby", 8, 0, 16, 7.4, floor="tile", tall=True).r("Hall W", 0, 5.0, 8, 7.4, "hall", "tile", tall=True).r("Hall E", 16, 5.0, 24, 7.4, "hall", "tile", tall=True).r("Records office", 0, 0, 8, 5.0, floor="tile", tall=True).r("Pay office", 16, 0, 24, 5.0, floor="tile", tall=True)
     .r("Stair W", 0, 7.4, 3.0, 13.4, "stair", floor="tile", stair=ST("N", 1.6)).r("Meeting", 3.0, 7.4, 10.0, 13.4, floor="tile", tall=True).r("Store", 10.0, 7.4, 14.0, 13.4, tall=True).r("WC", 14.0, 7.4, 18.0, 13.4, floor="tile", tall=True).r("Guard room", 18.0, 7.4, 21.0, 13.4, floor="tile", tall=True).r("Stair E", 21.0, 7.4, 24, 13.4, "stair", floor="tile", stair=ST("N", 1.6, "l")))
    (g.d("Lobby", "out", x=11.35, side="S", swing_out=True, ang=60, rule="public outside door swings out").d("Lobby", "out", x=12.65, side="S", swing_out=True, hinge="hi", rule="public outside door swings out").d("Lobby", "Hall W", leaf="arch", w=1.6, h=2.6).d("Lobby", "Hall E", leaf="arch", w=1.6, h=2.6)
     .d("Records office", "Hall W", x=4.0).d("Pay office", "Hall E", x=20.0).d("Hall W", "Stair W", x=1.5, leaf="arch", w=1.3, h=2.3).d("Hall E", "Stair E", x=22.5, leaf="arch", w=1.3, h=2.3).d("Meeting", "Hall W", x=5.5).d("Store", "Lobby", x=12.0).d("WC", "Hall E", x=17.0)
     .d("Guard room", "Hall E", x=19.5).d("Meeting", "Store", y=11.0).d("Store", "out", x=12.0, side="N", swing_out=True, rule="public outside door swings out"))
    g.w("Lobby", "S", [9.4, 14.6], 1.6, .5, 2.9, "alum").w("Records office", "S", 3, 1.4, .8, 2.6, "alum").w("Pay office", "S", 3, 1.4, .8, 2.6, "alum").w("Records office", "W", 1, 1.4, .8, 2.6, "alum").w("Pay office", "E", 1, 1.4, .8, 2.6, "alum").w("Meeting", "N", 2, 1.4, .8, 2.6, "alum").w("WC", "N", 2, .7, 1.7, 2.5, "alum").w("Guard room", "N", 1, 1.2, .8, 2.6, "alum")
    (q.r("Landing", 0, 5.0, 24, 7.4, "hall", "tile").r("Mayor's office", 0, 0, 7.4, 5.0, floor="carpet").r("Council room", 7.4, 0, 16.6, 5.0, floor="carpet").r("Open office", 16.6, 0, 24, 5.0, floor="carpet").r("Stair W", 0, 7.4, 3.0, 13.4, "stair", floor="tile", stair=ST("N", 1.6, top=True)).r("Radio room", 3.0, 7.4, 8.0, 13.4, floor="tile").r("Archive store", 8.0, 7.4, 14.0, 13.4)
     .r("Staff room", 14.0, 7.4, 21.0, 13.4, floor="tile").r("Stair E", 21.0, 7.4, 24, 13.4, "stair", floor="tile"))
    (q.d("Mayor's office", "Landing", x=5.6, ang=70).d("Council room", "Landing", x=9.0).d("Council room", "Landing", x=15.0, hinge="hi").d("Open office", "Landing", x=20.0).d("Landing", "Stair W", x=1.5, leaf="arch", w=1.3, h=2.3).d("Landing", "Stair E", x=22.5, leaf="arch", w=1.3, h=2.3).d("Radio room", "Landing", x=5.5).d("Archive store", "Landing", x=11.0).d("Staff room", "Landing", x=17.5)
     .d("Council room", "out", x=12.0, side="S", rule="balcony door swings into the room").o("balcony", 12.0, 0, "balcony", size=[6.4, 1.7]))
    q.w("Mayor's office", "S", 2, 1.4, .8, 2.4, "alum").w("Council room", "S", [9.2, 14.8], 1.6, .8, 2.4, "alum").w("Open office", "S", 2, 1.4, .8, 2.4, "alum").w("Mayor's office", "W", 1, 1.4, .8, 2.4, "alum").w("Open office", "E", 1, 1.4, .8, 2.4, "alum").w("Landing", "W", 1, 1.0, .8, 2.4, "alum").w("Landing", "E", 1, 1.0, .8, 2.4, "alum").w("Radio room", "N", 1, 1.4, .8, 2.4, "alum").w("Archive store", "N", 2, 1.4, .8, 2.4, "alum").w("Staff room", "N", 2, 1.4, .8, 2.4, "alum")
    t = Part().r("Stair W", 0, 7.4, 3.0, 13.4, "stair", floor="tile").d("Stair W", "out", y=8.4, side="E", swing_out=True, rule="roof exit swings onto the roof")
    return Plan("L01_town_hall", "Lane 1 - Town hall", [floor("Ground floor", 0, 3.6, g, ext=.35, int_=.2), floor("Floor 1", 3.6, 3.2, q, ext=.35, int_=.2), floor("Roof", 6.8, 2.6, t, ext=.35, int_=.2)], public=False, note="town hall")


def school():
    fl = []
    for k in range(2):
        p = Part()
        p.r("Corridor", 0, 0, 24.6, 2.4, "hall", "tile").r("Stair", 24.6, 0, 27.6, 6.4, "stair", floor="tile", stair=ST("N", 1.9) if k == 0 else None).r("Staff room" if k else "Office", 24.6, 6.4, 27.6, 9.6, floor="tile")
        for i in range(4):
            n = f"Classroom {k * 4 + i + 1}"
            x0 = 6.15 * i
            p.r(n, x0, 2.4, x0 + 6.15, 9.6, floor="tile").d(n, "Corridor", x=x0 + 1.0, ang=(70 if (i + k) % 3 == 0 else 0)).w(n, "N", 2, 1.8, .9, 2.4, "alum")
        p.d("Corridor", "Stair", y=1.2, side="E", leaf="arch", w=1.3, h=2.3).d("Staff room" if k else "Office", "Classroom " + str(k * 4 + 4), y=8.0)
        if k == 0:
            p.d("Corridor", "out", x=12.3, side="S", swing_out=True, ang=60, rule="public outside door swings out").d("Corridor", "out", side="W", swing_out=True, rule="public outside door swings out").w("Corridor", "S", [2.6, 5.8, 9.0, 15.6, 18.8, 22.0], 1.5, .9, 2.3, "alum")
        else:
            p.w("Corridor", "S", [2.6, 5.8, 9.0, 12.3, 15.6, 18.8, 22.0], 1.5, .9, 2.3, "alum").w("Corridor", "W", 1, 1.2, .9, 2.3, "alum")
        p.w("Stair", "E", [4.4], 1.2, .9, 2.3, "alum")
        fl.append(floor("Ground floor" if k == 0 else "Floor 1", 3.2 * k, 3.2, p, ext=.3, int_=.2))
    return Plan("L01_school", "Lane 1 - School", fl, public=False, note="school")


def police():
    g = Part()
    (g.r("Front desk", 4.6, 0, 10.4, 4.6, floor="tile").r("Hall", 4.6, 4.6, 7.0, 12.0, "hall", "tile").r("Office", 0, 0, 4.6, 4.6, floor="tile").r("Radio room", 0, 4.6, 4.6, 8.2, floor="tile").r("Armoury store", 0, 8.2, 4.6, 12.0).r("Cell 1", 10.4, 0, 13.6, 4.0, wall="cmu_white").r("Cell 2", 10.4, 4.0, 13.6, 8.0, wall="cmu_white")
     .r("Interview office", 7.0, 4.6, 10.4, 8.0, floor="tile").r("Bunk room", 7.0, 8.0, 13.6, 12.0, floor="tile"))
    (g.d("Front desk", "out", x=7.5, side="S", swing_out=True, rule="public outside door swings out", ang=70).d("Front desk", "Hall", x=5.8, leaf="arch", w=1.4, h=2.3).d("Office", "Front desk", y=2.3).d("Radio room", "Hall", y=6.4, ang=60).d("Armoury store", "Hall", y=10.0).d("Interview office", "Hall", y=6.2).d("Bunk room", "Hall", y=10.0)
     .d("Cell 1", "Front desk", y=2.0).d("Cell 2", "Interview office", y=6.2).d("Hall", "out", x=5.8, side="N"))
    g.w("Front desk", "S", [5.7, 9.3], 1.1, .9, 2.2, "grille").w("Office", "S", 1, 1.4, .9, 2.2, "grille").w("Radio room", "W", 1, 1.0, .9, 2.2, "grille").w("Cell 1", "E", 1, .6, 1.9, 2.4, "grille").w("Cell 2", "E", 1, .6, 1.9, 2.4, "grille").w("Bunk room", "N", 2, 1.1, .9, 2.2, "grille").w("Bunk room", "E", 1, 1.0, .9, 2.2, "grille")
    return Plan("L01_police", "Lane 1 - Police station", [floor("Ground floor", 0, 3.2, g, ext=.3, int_=.2)], public=False, note="police station")


if __name__ == "__main__":
    for f in (mosque, town_hall, school, police):
        p = f()
        bad = p.check()[0]
        print("PASS" if not bad else "FAIL", p.name, p.box, *bad[:6], sep="\n   " if bad else " ")
    for k in TYPES:
        good = [p for p in (make("t", k, i) for i in range(200)) if p]
        print(k, "good", len(good), "of 200 drafts,", len({(round(p.box[2], 2), round(p.box[3], 2)) for p in good}), "different sizes")
