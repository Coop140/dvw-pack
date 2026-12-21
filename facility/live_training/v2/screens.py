"""Lane maps for the start displays, drawn from the real building outlines and roads."""
import os
from PIL import Image, ImageDraw, ImageFont
from mathutils import Vector
from site_ground import LANES, gates, lane_matrix

F = "/usr/share/fonts/opentype/inter/Inter-%s.otf"
WHITE, GREY, DIM, BACK, ORANGE = "#E9E6DD", "#8E8F90", "#3A3C40", "#0F1012", "#FF6A0F"
# proposed runs: (name, what is in it)
RUNS = {1: (("STREET", "8 targets"), ("BLOCK SEARCH", "20 targets"), ("HOSTAGE", "random house"), ("NIGHT", "14 targets")),
        2: (("DOCK ENTRY", "8 targets"), ("FULL CLEAR", "16 targets"), ("HOSTAGE", "upstairs offices"), ("LIGHTS OUT", "12 targets")),
        3: (("GATE", "8 targets"), ("MAIN HOUSE", "14 targets"), ("FULL COMPOUND", "24 targets"), ("NIGHT RAID", "hostage")),
        4: (("ONE HOUSE", "random house"), ("HOUSE TO HOUSE", "18 targets"), ("HOSTAGE", "random house"), ("NIGHT", "12 targets")),
        5: (("ONE FLOOR", "8 targets"), ("LOBBY TO ROOF", "26 targets"), ("HOSTAGE", "random room"), ("POWER CUT", "16 targets")),
        6: (("FRONT DOOR", "10 targets"), ("FULL CLEAR", "18 targets"), ("CROWD", "20 civilians"), ("LIGHTS OUT", "10 targets")),
        7: (("ONE STAIRWELL", "8 targets"), ("BLOCK A", "20 targets"), ("HOSTAGE", "random flat"), ("NIGHT", "16 targets")),
        8: (("ONE COMPOUND", "8 targets"), ("VILLAGE SEARCH", "22 targets"), ("CAPTURE", "1 high value target"), ("NIGHT RAID", "18 targets")),
        9: (("HOUSE CLEAR", "6 targets"), ("DOWN AND OUT", "14 targets"), ("FULL LOOP", "24 targets"), ("NO LIGHTS", "14 targets")),
        10: (("FRONT OFFICE", "6 targets"), ("SHOP FLOOR", "14 targets"), ("FULL CLEAR", "20 targets"), ("NIGHT SHIFT", "14 targets")),
        11: (("DECK AND BRIDGE", "12 targets"), ("ENGINE ROOM", "10 targets"), ("FULL SHIP", "30 targets"), ("HOSTAGE", "crew cabins"))}


def lane_screen(s, n, title, out):
    W, H, S = 1840, 920, 2
    im = Image.new("RGB", (W * S, H * S), BACK)
    d = ImageDraw.Draw(im)
    ft = lambda k, z: ImageFont.truetype(F % k, z * S)
    M = lane_matrix(n)
    inv = M.inverted()
    _, _, w, dp, *_ = LANES[n]
    k = min(1120 / (w + 8), 800 / (dp + 8))
    ox, oy = 610, 460
    q = lambda x, y: ((ox + x * k) * S, (oy - y * k) * S)
    hole = Image.new("L", im.size, 0)
    ImageDraw.Draw(hole).rectangle((40 * S, 50 * S, 1180 * S, 870 * S), fill=255)
    mp = Image.new("RGB", im.size, BACK)
    m = ImageDraw.Draw(mp)
    for g in range(-140, 150, 10):
        m.line([q(g, -140), q(g, 140)], fill="#191B1E", width=S), m.line([q(-140, g), q(140, g)], fill="#191B1E", width=S)
    for p, rw, _ in s.roads:
        pts = [inv @ Vector((*a, 0)) for a in p]
        if any(abs(a.x) < w / 2 + 12 and abs(a.y) < dp / 2 + 12 for a in pts):
            m.line([q(a.x, a.y) for a in pts], fill="#2C2E32", width=int(rw * k * S), joint="curve")
    m.rectangle([*q(-w / 2, dp / 2), *q(w / 2, -dp / 2)], outline="#55585C", width=2 * S)
    for name, T, plan in s.prints:
        if name.startswith(f"L{n:02d}") and not name.endswith("tunnels"):
            for r in plan.floors[0].rooms.values():
                c = [inv @ (T @ Vector((x, y, 0))) for x, y in ((r.x0, r.y0), (r.x1, r.y0), (r.x1, r.y1), (r.x0, r.y1))]
                m.polygon([q(a.x, a.y) for a in c], fill="#212327" if r.kind == "open" else "#3B3E43", outline=WHITE, width=2 * S)
    a, b, o = gates(n)
    for g, t, e in ((a, "ENTRY", 1), (b, "EXIT", 0)):
        x, y = q(*g)
        v = -1 if o[0] > 0 else 1
        u = 26 * S
        if o[0]:
            m.polygon([(x + v * u, y), (x - v * u * .2, y - u * .7), (x - v * u * .2, y + u * .7)] if e else [(x - v * u, y), (x + v * u * .2, y - u * .7), (x + v * u * .2, y + u * .7)], fill=ORANGE if e else WHITE)
            m.text((x + v * u * 1.35, y), t, font=ft("Bold", 24), fill=WHITE, anchor="lm" if v > 0 else "rm")
        else:                                                           # gate on the south side
            m.polygon([(x, y - u), (x - u * .7, y + u * .2), (x + u * .7, y + u * .2)] if e else [(x, y + u), (x - u * .7, y - u * .2), (x + u * .7, y - u * .2)], fill=ORANGE if e else WHITE)
            m.text((x + u * 1.1, y + u * .75), t, font=ft("Bold", 24), fill=WHITE, anchor="lm")
    im.paste(mp, (0, 0), hole)
    x = 1240
    d.text((x * S, 30 * S), f"{n:02d}", font=ft("ExtraBold", 180), fill=WHITE)
    d.rectangle((x * S, 262 * S, 1790 * S, 266 * S), fill=ORANGE)
    d.text((x * S, 284 * S), title.upper(), font=ft("ExtraBold", 46), fill=WHITE)
    for i, (t, u) in enumerate(RUNS[n]):
        y = 372 + i * 92
        on = i == 1
        d.rounded_rectangle((x * S, y * S, 1790 * S, (y + 78) * S), 8 * S, fill=WHITE if on else "#1A1C1F", outline=None if on else DIM, width=2 * S)
        c = "#121316" if on else WHITE
        d.text(((x + 24) * S, (y + 39) * S), str(i + 1), font=ft("ExtraBold", 38), fill=c, anchor="lm"), d.text(((x + 74) * S, (y + 39) * S), t, font=ft("Bold", 30), fill=c, anchor="lm")
        d.text((1770 * S, (y + 39) * S), u, font=ft("Medium", 22), fill="#3A3C40" if on else GREY, anchor="rm")
    d.text((x * S, 762 * S), "PICK A RUN. PRESS START.", font=ft("Bold", 24), fill=GREY)
    d.text((x * S, 800 * S), "BEST", font=ft("Bold", 24), fill=GREY), d.text(((x + 84) * S, 790 * S), "02:41.7", font=ft("ExtraBold", 44), fill=WHITE)
    d.text(((x + 310) * S, 800 * S), "LAST", font=ft("Bold", 24), fill=GREY), d.text(((x + 390) * S, 790 * S), "03:05.2", font=ft("ExtraBold", 44), fill=WHITE)
    os.makedirs(out, exist_ok=True)
    p = os.path.join(out, f"screen_L{n:02d}.png")
    im.resize((W, H), Image.LANCZOS).save(p)
    return p
