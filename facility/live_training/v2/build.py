"""Builds Live Training version 2 and takes the pictures.

python build.py --out DIR [--lanes 2,5] [--shots 05_front,02_air] [--size 1600x900] [--samples 64] [--save FILE.blend] [--check REPORT.json] [--fast]
Needs Blender's Python (bpy 5.2). Run textures.py first; LT_TEX points at its output folder.
"""
import argparse
import json
import math
import os
import shutil
import sys
import time
import bpy
from mathutils import Matrix, Vector
from shapely import affinity
from shapely.geometry import box
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import check_build
import dvw as D
import kit
import lanes as L
import nature
import render
import site_ground as SG
import site_plan
import town_lane
from screens import lane_screen
from shots import SHOTS

I = Matrix.Identity(4)


def facility(s, c, info, out):
    """What is the same in every lane: entry, start panel, exit, number slab, road fence and light lines. Returns their roof outlines."""
    roofs = []
    for n, d in info.items():
        M, (a, b, _) = SG.lane_matrix(n), SG.gates(n)
        _, _, w, dp, _, side, _ = SG.LANES[n]
        e = side == "e"
        face = {"e": 90, "w": -90, "s": 0}[side]
        D.portal(c, M, *a, face, n, d["name"], d.get("wing", True)), D.portal_exit(c, M, *b, face + 180, n)
        D.start_point(c, M, *d["start"], n, d["name"], lane_screen(s, n, d["name"], os.path.join(out, "screens")))
        x, y, t = d["start"]
        roofs += [affinity.translate(affinity.rotate(q, -SG.LANES[n][4] + r, origin=(0, 0)), *(M @ Vector((*p, 0)))[:2]) for q, r, p in ((box(-4.5, -3.1, 4.5, 2.5), t, (x, y)), (box(-3.8, -.6, 3.8, .6), face, a), (box(-3.8, -.6, 3.8, .6), face, b))]
        g = M @ Vector((*a, 0))
        if side == "s":                                # Mock Town: at the end of the main road, turn left
            D.slab(c, I, 127.6, -168.4, 0, n, d["name"], "<")
            continue
        D.slab(c, I, 136 + (-8.2 if e else 8.2), g.y + 5.5, 0, n, d["name"], "<" if e else ">")
        if not d.get("fenced"):
            q, i = (1 if e else -1) * w / 2, (1 if e else -1) * (w / 2 - 8)
            lo, hi = ((dp / 4 - 3.3, dp / 4 + 3.3), (3 * dp / 4 - 5.15, 3 * dp / 4 + 3.98)) if e else ((dp / 4 - 3.98, dp / 4 + 5.15), (3 * dp / 4 - 3.3, 3 * dp / 4 + 3.3))
            D.fence(c, [(i, -dp / 2), (q, -dp / 2), (q, dp / 2), (i, dp / 2)], M, gaps=[(1, *lo), (1, *hi)], name=f"L{n:02d}_road_fence")
    # light lines along the main road, open at every junction
    joins = {1: [(-298, 9.5)], -1: []}
    for p, _, dt in s.roads:
        if not dt and abs(p[-1][0] - 136) < .5 and -580 < p[-1][1] < -165:
            joins[1 if p[0][0] > 136 else -1].append((p[-1][1], 5.2))
    for sd in (1, -1):
        y, runs = -571 if sd > 0 else -590, []
        for j, r in sorted(joins[sd]):
            if j - r - y > 2:
                runs.append(((136 + sd * 5.2, y), (136 + sd * 5.2, j - r)))
            y = max(y, j + r)
        runs.append(((136 + sd * 5.2, y), (136 + sd * 5.2, -170)))
        D.light_rail(c, runs, sd, f"road_light_{'east' if sd > 0 else 'west'}")
    D.welcome_wall(c, I, 125.5, -298, 90)
    return roofs


def air(n):
    """Whole lane from the air, seen from its road side."""
    x, z, w, d, t, side, _ = SG.LANES[n]
    e = 1 if side == "e" else -1
    r = max(w, d * 1.35)
    return dict(lane=n, pos=(e * r * .55, -r * .78, r * .62), look=(0, -d * .04, 0), lens=28, mode="day")


def view(q, s):
    """Where the camera of a picture stands and looks in the whole area, and its lens."""
    M = SG.lane_matrix(q["lane"]) if q.get("lane") else I
    if q.get("plan"):
        M = next(p[1] for p in s.prints if p[0] == q["plan"])
    return tuple(M @ Vector(q["pos"])), tuple(M @ Vector(q["look"])), q.get("lens", 28)


def save(path):
    """Saves the scene with its textures in a tex folder beside it and relative paths, so the folder can be moved."""
    tex = os.path.join(os.path.dirname(path), "tex")
    os.makedirs(tex, exist_ok=True)
    old = {i: bpy.path.abspath(i.filepath) for i in bpy.data.images if i.source == "FILE" and i.filepath}
    for i, f in old.items():
        shutil.copy(f, tex)
        i.filepath = "//tex/" + os.path.basename(f)
    bpy.ops.wm.save_as_mainfile(filepath=path, compress=True, relative_remap=False)
    for i, f in old.items():
        i.filepath = f


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="out"), ap.add_argument("--lanes", default="1,2,3,4,5,6,7,8,9,10,11"), ap.add_argument("--shots", default="")
    ap.add_argument("--size", default="1600x900"), ap.add_argument("--samples", type=int, default=64), ap.add_argument("--save", default=""), ap.add_argument("--fast", action="store_true"), ap.add_argument("--mode", default="")
    ap.add_argument("--pics", default=""), ap.add_argument("--check", default="")
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
    t0 = time.time()
    say = lambda *x: print(f"[{time.time() - t0:6.1f}s]", *x, flush=True)
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    a.out = os.path.abspath(a.out)
    os.makedirs(a.out, exist_ok=True)
    want = [q for q in a.shots.split(",") if q]
    shots = {q: SHOTS[q] if q in SHOTS else air(int(q[:2])) for q in want}
    nature.library()
    s = SG.Site(kit.coll("site"))
    s.network()
    say("plants and roads ready")
    info = {}
    for n in [int(q) for q in a.lanes.split(",") if q]:
        info[n] = (town_lane.lane01 if n == 1 else getattr(L, f"lane{n:02d}"))(s, kit.coll(f"lane_{n:02d}"))
        kit.LINES[:] = [(k, M or SG.lane_matrix(n), p) for k, M, p in kit.LINES]
        say("lane", n, info[n]["name"])
    s.trim_trees(facility(s, kit.coll("dvw_facility"), info, a.out))
    cams = []
    for q in shots.values():
        p = SG.lane_matrix(q["lane"]) @ Vector(q["pos"]) if q.get("lane") else Vector(q["pos"])
        k = SG.lane_matrix(q["lane"]) @ Vector(q["look"]) if q.get("lane") else Vector(q["look"])
        if p.z < 12 and q.get("grass", True):
            v = (k - p)
            v.z = 0
            v = v.normalized() if v.length > .1 else Vector((1, 0, 0))
            cams.append((p.x + v.x * 14, p.y + v.y * 14, 34, q.get("grass_n", 60000), p.x, p.y, math.atan2(v.y, v.x)))
    with open(os.path.join(a.out, "layout.json"), "w") as f:
        json.dump(site_plan.collect(s, info, SG.LANES, SG.gates, SG.lane_matrix), f, separators=(",", ":"))
    s.slabs()
    s.finish(a.out, cams, a.fast)
    SG.road_furniture(s)
    dg = sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH" and not o.hide_render)
    say("built", len(bpy.data.objects), "objects", len(bpy.data.meshes), "meshes", dg, "faces placed by hand")
    if a.check:
        check_build.run(a.check, s)
        say("checked", a.check)
    w, h = (int(v) for v in a.size.split("x"))
    if a.save:
        for name, q in SHOTS.items():                   # the file opens in daylight and has a camera for every picture
            if q.get("lane", 0) in (0, *info):
                render.camera(*view(q, s), name="cam_" + name)
        render.mode("day", w, h, a.samples)
        render.camera(*view(SHOTS["site_day"], s), name="cam_site_day")
        save(os.path.abspath(a.save))
        say("saved", a.save)
    for name, q in shots.items():
        render.mode(a.mode or q.get("mode", "dusk"), w, h, q.get("samples", a.samples), **q.get("light", {}))
        render.camera(*view(q, s))
        f = os.path.join(a.pics or a.out, name + (("_" + a.mode) if a.mode else "") + ".jpg")
        render.shoot(f)
        say("shot", f)


if __name__ == "__main__":
    main()
