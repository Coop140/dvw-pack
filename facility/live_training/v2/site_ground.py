"""The ground: road network, ditches, yards, painted ground masks, terrain mesh, trees and grass."""
import json
import math
import os
import bpy
import cv2
import numpy as np
from mathutils import Matrix, Vector
from shapely import STRtree, affinity
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union
import kit
from kit import MB, TR, add, coll, mat
import nature
import props as P
from site_smooth import offset, smooth
from textures import noise, ss

X0, X1, Y0, Y1 = -30.0, 345.0, -650.0, 30.0       # painted area, world metres
PX = .125                                          # metres per mask pixel
W, H = int((X1 - X0) / PX), int((Y1 - Y0) / PX)
STEP = 4                                           # terrain vertex every 0.5 m

# lane: centre x, centre z (south), width, depth, turn, road side, title
LANES = {1: (134, 84, 236, 144, 2.29, "s", "Mock Town"), 2: (52, 218, 74, 56, -10.31, "e", "Warehouse A"), 3: (212, 214, 82, 80, 9.17, "w", "Compound"),
         4: (64, 322, 112, 100, -4.58, "e", "Suburb"), 5: (208, 332, 72, 42, 12.61, "w", "Hotel"), 6: (204, 404, 62, 46, -11.46, "w", "Night Club"),
         7: (60, 430, 94, 68, 6.88, "e", "Apartments"), 8: (208, 486, 96, 60, -4.58, "w", "Village"), 9: (60, 512, 96, 70, -2.86, "e", "Tunnels"),
         10: (208, 552, 76, 56, 3.44, "w", "Warehouse B"), 11: (72, 590, 108, 40, -5.73, "e", "Ship")}
MAIN = [(136, -163.2), (136, -590)]
LOOP = [(136, -588), (136.3, -596), (139.5, -603.5), (146, -607.2), (152.6, -604), (154.6, -597), (151.4, -590.4), (145, -587.6), (139.6, -583), (136.6, -575)]
TOWN = [(72.3, -150.6), (72.2, -153.6), (72.1, -157.0), (73.3, -160.0), (76.6, -161.2), (90, -161.3), (136, -162.6), (172, -164.2), (184.6, -164.6), (188.6, -162.8), (190.0, -159.6), (190.2, -156.4), (190.3, -155.2)]    # out of the entry gate, past the end of the main road, into the exit gate
HQ = [(345, -282.6), (310, -282), (292.1, -282.2), (274.3, -282.1), (256.6, -279.9), (238.9, -277.5), (221.5, -280.6), (205.6, -288.7), (189.4, -296.2), (171.7, -298.1), (153.9, -298.1), (136, -298)]


# shared facility shades (dvw-facility-look): change them here
GROUND = {"grass": "#39411F", "lawn": "#3A4422", "earth": "#5E564B", "road": "#47474A", "track": "#55544F", "concrete": "#4E4B46"}        # concrete = the dirt that shows in joints and along slab edges


def lane_matrix(n):
    x, z, w, d, turn, side, _ = LANES[n]
    return TR(x, -z, 0, -turn)


def gates(n):
    """Lane-local gate points and the direction that points out of the lane."""
    _, _, w, d, _, side, _ = LANES[n]
    if side == "e":
        return (w / 2, d / 4), (w / 2, -d / 4), (1, 0)
    if side == "w":
        return (-w / 2, -d / 4), (-w / 2, d / 4), (-1, 0)
    return (-w / 4, -d / 2), (w / 4, -d / 2), (0, -1)


class Site:
    def __init__(s, c):
        s.c = c
        z = lambda: np.zeros((H, W), np.uint8)
        s.gravel, s.dirt, s.conc, s.track, s.lawn, s.solid, s.hole, s.lanes = z(), z(), z(), z(), z(), z(), z(), z()
        s.roads, s.trees, s.bushes, s.keep, s.prints = [], [], [], z(), []
        s.pads, s.holes = [], []                       # concrete: (frame, shape in that frame, centre line or None); holes in the ground
        for n in LANES:
            _, _, w, d, *_ = LANES[n]
            s.poly(lane_matrix(n), [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)], "lanes")

    def _w(s, M, pts):
        return [tuple((M @ Vector((x, y, 0)))[:2]) for x, y in pts] if M is not None else list(pts)

    def _px(s, pts):
        return np.round((np.array(pts) - (X0, Y0)) / PX * 16).astype(np.int32).reshape(-1, 1, 2)

    def poly(s, M, pts, *layers, v=255):
        q = s._px(s._w(M, pts))
        for l in layers:
            cv2.fillPoly(getattr(s, l), [q], v, cv2.LINE_AA, 4)
        if "conc" in layers:
            s.pads.append((M, Polygon(pts), None))
        if "hole" in layers:
            s.holes.append(Polygon(s._w(M, pts)))

    def rect(s, M, x0, y0, x1, y1, *layers, v=255):
        s.poly(M, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], *layers, v=v)

    def line(s, M, pts, w, *layers, v=255):
        q = s._px(s._w(M, pts))
        for l in layers:
            cv2.polylines(getattr(s, l), [q], False, v, max(1, round(w / PX)), cv2.LINE_AA, 4)
        if "conc" in layers:
            p = LineString(pts)
            s.pads.append((M, p.buffer(w / 2, cap_style="flat", join_style="mitre"), p))

    def road(s, M, pts, w, kind="gravel", tracks=True, curve=True, ditch=False):
        """Gravel (or dirt) road with worn wheel tracks."""
        p = s._w(M, smooth(pts) if curve and len(pts) > 2 else pts)
        s.roads.append((p, w, ditch))
        s.line(None, p, w, kind, "keep")
        s.line(None, p, w + 5, "keep")
        if tracks:
            for o in ((-.85, .85) if w < 7 else (-w * .34, -w * .14, w * .14, w * .34)):
                s.line(None, offset(p, o), .55, "track")

    def plan(s, M, plan, pad=.0):
        """Footprint of a building: no grass, no trees."""
        x0, y0, x1, y1 = plan.box
        s.prints.append((plan.name, M.copy(), plan))
        s.rect(M, x0 - .15, y0 - .15, x1 + .15, y1 + .15, "solid"), s.rect(M, x0 - 2, y0 - 2, x1 + 2, y1 + 2, "keep")
        if pad:
            s.rect(M, x0 - pad, y0 - pad, x1 + pad, y1 + pad, "conc")

    def tree(s, M, x, y, kind="oak", i=0, sc=1.0):
        q = M @ Vector((x, y, 0))
        s.trees.append((q.x, q.y, kind, i, sc))

    def bush(s, M, x, y, i=0, sc=1.0):
        q = M @ Vector((x, y, 0))
        s.bushes.append((q.x, q.y, i, sc))

    def slabs(s, top=.018, joint=.012):
        """Every concrete pad and walk as a real slab with crisp edges and joints, one mesh per lane."""
        done, mbs, holes = [], {}, unary_union(s.holes)
        turn = lambda q, m: affinity.affine_transform(q, [m[0][0], m[0][1], m[1][0], m[1][1], m[0][3], m[1][3]])
        for M, shape, path in s.pads:
            M = M or Matrix.Identity(4)
            x0, y0, x1, y1 = shape.bounds
            cuts = []
            if path:                                   # a walk: one joint across every 1.5 m
                n = max(1, round(path.length / 1.5))
                for i in range(1, n):
                    a, b = path.interpolate(path.length * i / n - .05), path.interpolate(path.length * i / n + .05)
                    dx, dy = (b.x - a.x) * 60, (b.y - a.y) * 60
                    cuts.append(LineString([(a.x - dy, a.y + dx), (a.x + dy, a.y - dx)]))
            else:                                      # a pad: panels of about 3 m, narrow strips of 1.6 m
                size = lambda long, across: long / max(1, round(long / (1.6 if across < 2.4 < long else 3.0)))
                sx, sy = size(x1 - x0, y1 - y0), size(y1 - y0, x1 - x0)
                cuts += [LineString([(x0 + sx * i, y0 - 1), (x0 + sx * i, y1 + 1)]) for i in range(1, round((x1 - x0) / sx))]
                cuts += [LineString([(x0 - 1, y0 + sy * i), (x1 + 1, y0 + sy * i)]) for i in range(1, round((y1 - y0) / sy))]
            w = turn(shape.difference(unary_union(cuts).buffer(joint / 2, cap_style="flat")) if cuts else shape, M)
            w = w.difference(unary_union([q for q in done if q.intersects(w)] + [holes]))
            done.append(turn(shape, M).buffer(joint, join_style="mitre"))
            if w.is_empty:
                continue
            c = w.representative_point()
            n = next((n for n, q in LANES.items() if max(abs(v) / (d / 2 + 6) for v, d in zip(lane_matrix(n).inverted() @ Vector((c.x, c.y, 0)), q[2:4])) < 1), 0)
            mbs.setdefault(n, MB()).slab(turn(w, lane_matrix(n).inverted()) if n else w, -.12, top, "dvw_walk")
        for n, mb in mbs.items():
            add(mb.mesh(f"L{n:02d}_walks"), f"L{n:02d}_walks", kit.coll(f"lane_{n:02d}") if n else s.c, lane_matrix(n) if n else None)

    def trim_trees(s, roofs=()):
        """Keep crowns out of houses and roofs: a tree shrinks to the room it has, or goes when that is too little."""
        nature.library()
        reach = {}
        for kind, lib in (("oak", "lib_oak"), ("pine", "lib_pine")):
            for i, o in enumerate(sorted(bpy.data.collections[lib].objects, key=lambda o: o.name)):
                v = np.empty(len(o.data.vertices) * 3, np.float32)
                o.data.vertices.foreach_get("co", v)
                reach[kind, i] = float(np.percentile(np.hypot(v[::3], v[1::3]), 96))
        solid = list(roofs)
        for _, M, plan in s.prints:
            g = unary_union([box(r.x0, r.y0, r.x1, r.y1).buffer(.15, join_style="mitre") for f in plan.floors if f.z > -.5 for r in f.rooms.values() if r.kind != "open"])
            solid += [Polygon(s._w(M, q.exterior.coords[:-1])) for q in getattr(g, "geoms", [g])]
        near, kept, cut = STRtree(solid), [], 0
        for x, y, kind, i, sc in s.trees:
            p = Point(x, y)
            d = min((solid[k].distance(p) for k in near.query(p, predicate="dwithin", distance=9)), default=9)
            k = min(sc, (d + .2) / reach[kind, i])
            if d > .45 and k > max(.34, sc * .45):
                kept.append((x, y, kind, i, round(k, 2)))
                cut += k < sc
        print("planted trees", len(s.trees), "made smaller", cut, "dropped", len(s.trees) - len(kept))
        s.trees = kept
        s.bushes = [q for q in s.bushes if not len(near.query(Point(*q[:2]), predicate="dwithin", distance=.3 * q[3]))]

    # ---- roads that link the lanes ---------------------------------------------------------
    def network(s):
        s.road(None, MAIN, 9, ditch=True, curve=False), s.road(None, TOWN, 6.5), s.road(None, HQ, 9, ditch=True), s.road(None, LOOP, 5.5)
        for n in LANES:
            M = lane_matrix(n)
            for g in gates(n)[:2]:
                o = gates(n)[2]
                a = M @ Vector((*g, 0))
                d = (M.to_3x3() @ Vector((*o, 0)))
                if n > 1:                              # the Mock Town road runs through both of its gates already
                    # leave the gate square, then meet the main road square
                    side = 1 if o[0] > 0 else -1
                    gap = abs(136 - a.x)
                    k = min(gap * .42, 7)
                    s.road(None, [(a.x - d.x * 3, a.y - d.y * 3), (a.x, a.y), (a.x + d.x * k, a.y + d.y * k), (136 - side * 6.4, a.y + d.y * gap * .55), (136, a.y + d.y * gap * .55)], 5)

    # ---- terrain ---------------------------------------------------------------------------
    def finish(s, out, cams=(), fast=False):
        n = lambda seed, lo, hi, b=1.2, k=4: cv2.resize(noise(H // k, W // k, seed, lo, hi, b).astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)
        small = lambda a, sg: cv2.resize(cv2.GaussianBlur(cv2.resize(a, (W // 2, H // 2), interpolation=cv2.INTER_AREA), (0, 0), sg / PX / 2), (W, H), interpolation=cv2.INTER_LINEAR).astype(np.float32) / 255
        rag = n(5, 40, 900, .7, 2) - .5
        wide = n(6, 4, 60, 1.1) - .5
        gr = small(s.gravel, .55)
        gravel = ss(.36, .62, gr + rag * .42 + wide * .10)
        dirt = ss(.34, .66, small(s.dirt, .9) + rag * .55 + wide * .25)
        verge = ss(.02, .40, small(s.gravel, 1.5) + rag * .35) * (1 - gravel) * .75
        dirt = np.maximum(dirt, verge)
        patch = ss(.70, .86, n(8, 10, 200, 1.1) + rag * .2) * .55 * (s.lawn < 128)
        dirt = np.maximum(dirt, patch)
        track = small(s.track, .16) * (.55 + .9 * n(9, 6, 120, 1.0)) * gravel
        conc = cv2.GaussianBlur(s.conc, (0, 0), .8).astype(np.float32) / 255
        lawn = small(s.lawn, .3)
        os.makedirs(out, exist_ok=True)
        j = lambda *a: (np.clip(np.dstack(a), 0, 1) * 255).astype(np.uint8)[::-1]
        cv2.imwrite(os.path.join(out, "ground_a.png"), j(conc, dirt, gravel), [cv2.IMWRITE_PNG_COMPRESSION, 1])
        cv2.imwrite(os.path.join(out, "ground_b.png"), j(np.zeros_like(lawn), lawn, track), [cv2.IMWRITE_PNG_COMPRESSION, 1])
        s.g, s.d_, s.k_ = gravel, dirt, conc
        # heights
        h, w = H // STEP + 1, W // STEP + 1
        gy, gx = np.mgrid[0:h, 0:w]
        wx, wy = X0 + gx * PX * STEP, Y0 + gy * PX * STEP
        z = np.zeros((h, w))
        rolling = cv2.resize((noise(H // 16, W // 16, 31, 1, 14, 1.5) - .5).astype(np.float32), (w, h)) * .9
        inlane = cv2.resize(cv2.GaussianBlur(cv2.resize(s.lanes, (w, h), interpolation=cv2.INTER_AREA), (0, 0), 5), (w, h)).astype(float) / 255
        edge = np.minimum.reduce([gx, gy, w - 1 - gx, h - 1 - gy]) * PX * STEP
        z += rolling * np.clip(1 - inlane * 1.6, 0, 1) * np.clip(edge / 12, 0, 1)
        dist = lambda items: s._dist(items, h, w)
        others = [(p, wd) for p, wd, dt in s.roads if not dt]
        d_o = dist(others)
        flat = ss(4.5, .5, d_o)
        z *= 1 - flat
        for p, wd, dt in s.roads:
            if dt:
                d = s._dist([(p, 0)], h, w)
                near = ss(14, 7.5, d)
                z *= 1 - near
                r = np.where(d < wd / 2, .09 - .036 * d, 0) + np.where((d >= wd / 2) & (d < 9), -.075, 0) * ss(8.8, 5.2, d)
                dip = -.50 * ss(wd / 2 + .5, wd / 2 + 1.75, d) * ss(wd / 2 + 4.3, wd / 2 + 2.5, d) * ss(2.6, 4.4, d_o)
                z = np.where(d < 9, r + dip, z)
        s.z = z
        s._mesh(z, h, w)
        s._ground_mat(out)
        s._plants(cams, fast, out)

    def _dist(s, items, h, w):
        m = np.full((h, w), 255, np.uint8)
        for p, wd in items:
            q = np.round((np.array(p) - (X0, Y0)) / (PX * STEP) * 16).astype(np.int32).reshape(-1, 1, 2)
            cv2.polylines(m, [q], False, 0, max(1, round(wd / (PX * STEP))), cv2.LINE_8, 4)
        return cv2.distanceTransform(m, cv2.DIST_L2, 5) * PX * STEP

    def height(s, x, y):
        i, j = (y - Y0) / (PX * STEP), (x - X0) / (PX * STEP)
        h, w = s.z.shape
        i, j = np.clip(i, 0, h - 1.001), np.clip(j, 0, w - 1.001)
        a, b = np.floor(i).astype(int), np.floor(j).astype(int)
        f, g = i - a, j - b
        return s.z[a, b] * (1 - f) * (1 - g) + s.z[a + 1, b] * f * (1 - g) + s.z[a, b + 1] * (1 - f) * g + s.z[a + 1, b + 1] * f * g

    def _mesh(s, z, h, w):
        gy, gx = np.mgrid[0:h, 0:w]
        v = np.stack([X0 + gx * PX * STEP, Y0 + gy * PX * STEP, z], -1).reshape(-1, 3).astype(np.float32)
        hole = cv2.resize(cv2.erode(s.hole, np.ones((3, 3), np.uint8)), (w - 1, h - 1), interpolation=cv2.INTER_AREA) > 40
        i = (gy[:-1, :-1] * w + gx[:-1, :-1])[~hole]
        f = np.stack([i, i + 1, i + w + 1, i + w], -1).astype(np.int32)
        me = bpy.data.meshes.new("ground")
        me.vertices.add(len(v)), me.vertices.foreach_set("co", v.ravel())
        me.loops.add(f.size), me.loops.foreach_set("vertex_index", f.ravel())
        me.polygons.add(len(f)), me.polygons.foreach_set("loop_start", np.arange(0, f.size, 4, dtype=np.int32))
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", v[f.ravel()][:, :2].ravel())
        me.update(calc_edges=True), me.shade_smooth()
        me.materials.append(bpy.data.materials.new("ground_mix"))
        add(me, "ground", s.c)
        mb = MB()
        far = 5000
        for a in ((-far, Y1, far, far), (-far, -far, far, Y0), (-far, Y0, X0, Y1), (X1, Y0, far, Y1)):
            mb.face([(a[0], a[1], 0), (a[2], a[1], 0), (a[2], a[3], 0), (a[0], a[3], 0)], "grass")
        me = mb.mesh("ground_far")
        me.materials.clear(), me.materials.append(bpy.data.materials["ground_mix"])
        add(me, "ground_far", s.c)

    def _ground_mat(s, out):
        m = bpy.data.materials["ground_mix"]
        m.use_nodes = True
        N, L = m.node_tree.nodes, m.node_tree.links
        b = N["Principled BSDF"]
        b.inputs["Roughness"].default_value, b.inputs["Specular IOR Level"].default_value = .95, .15
        uv = N.new("ShaderNodeUVMap")

        def img(name, sx, sy, data=False, path=None, off=(0, 0)):
            t, mp = N.new("ShaderNodeTexImage"), N.new("ShaderNodeMapping")
            if path:
                t.image = bpy.data.images.load(path, check_existing=True)
                t.image.colorspace_settings.name = "Non-Color"
                t.extension = "EXTEND"
            else:
                t.image = kit._img(name, data)
            mp.inputs["Scale"].default_value, mp.inputs["Location"].default_value = (sx, sy, 1), (*off, 0)
            L.new(uv.outputs[0], mp.inputs[0]), L.new(mp.outputs[0], t.inputs[0])
            return t.outputs[0]

        def mix(a, b_, f, kind="MIX"):
            x = N.new("ShaderNodeMix")
            x.data_type, x.blend_type = "RGBA", kind
            for sock, val in (("Factor", f), ("A", a), ("B", b_)):
                if hasattr(val, "links"):
                    L.new(val, x.inputs[sock] if sock == "Factor" else next(i for i in x.inputs if i.name == sock and i.type == "RGBA"))
                elif sock == "Factor":
                    x.inputs[0].default_value = val
                else:
                    next(i for i in x.inputs if i.name == sock and i.type == "RGBA").default_value = (*val, 1)
            return next(o for o in x.outputs if o.type == "RGBA")
        sep = []
        for f in ("ground_a.png", "ground_b.png"):
            c = img(None, 1 / (X1 - X0), 1 / (Y1 - Y0), path=os.path.join(out, f), off=(-X0 / (X1 - X0), -Y0 / (Y1 - Y0)))
            q = N.new("ShaderNodeSeparateColor")
            L.new(c, q.inputs[0])
            sep.append(q.outputs)
        G_, D_, C_ = sep[0][0], sep[0][1], sep[0][2]
        T_, LW = sep[1][0], sep[1][1]
        tl = lambda n, k=1.0: (1 / kit.TILE[n][0] * k, 1 / kit.TILE[n][1] * k)
        gt, gd = img("grass_col.png", *tl("grass")), img("dirt_col.png", *tl("dirt"))
        gv, gv2, gc = img("gravel_col.png", *tl("gravel", 1.5)), img("dirt_col.png", *tl("dirt", 1.7)), img("concrete_col.png", *tl("concrete"))
        to = lambda src, tex, h, k: mix(src, tuple(v * k / a for v, a in zip(kit.lin(h), kit.MEAN[tex])), 1.0, "MULTIPLY")
        wild, mown = to(gt, "grass", GROUND["grass"], 1.45), to(gt, "grass", GROUND["lawn"], 1.45)
        col = mix(mix(wild, mown, LW), to(gd, "dirt", GROUND["earth"], .95), D_)
        road = mix(to(gv, "gravel", GROUND["road"], 1.75), to(gv2, "dirt", GROUND["road"], 1.7), .30)
        worn = mix(to(gv2, "dirt", GROUND["track"], 1.2), to(gv, "gravel", GROUND["track"], 1.2), .35)
        col = mix(col, mix(road, worn, T_), G_)
        col = mix(col, to(gc, "concrete", GROUND["concrete"], 1.0), C_)
        geo = N.new("ShaderNodeNewGeometry")
        for sc, lo, hi in ((.045, .80, 1.18), (.55, .90, 1.10)):
            nz, mr, vm = N.new("ShaderNodeTexNoise"), N.new("ShaderNodeMapRange"), N.new("ShaderNodeVectorMath")
            nz.inputs["Scale"].default_value, nz.inputs["Detail"].default_value = sc, 4
            mr.inputs[1].default_value, mr.inputs[2].default_value, mr.inputs[3].default_value, mr.inputs[4].default_value = .3, .7, lo, hi
            vm.operation = "SCALE"
            L.new(geo.outputs["Position"], nz.inputs["Vector"]), L.new(nz.outputs["Fac"], mr.inputs[0]), L.new(col, vm.inputs[0]), L.new(mr.outputs[0], vm.inputs["Scale"])
            col = vm.outputs[0]
        L.new(col, b.inputs["Base Color"])
        rn, rr = N.new("ShaderNodeTexNoise"), N.new("ShaderNodeMapRange")          # sealed concrete shines, worn tracks a little
        rn.inputs["Scale"].default_value, rn.inputs["Detail"].default_value = .8, 5
        rr.inputs[1].default_value, rr.inputs[2].default_value, rr.inputs[3].default_value, rr.inputs[4].default_value = .35, .65, .13, .34
        L.new(geo.outputs["Position"], rn.inputs["Vector"]), L.new(rn.outputs["Fac"], rr.inputs[0])
        f1, f2 = N.new("ShaderNodeMix"), N.new("ShaderNodeMix")
        f1.inputs[2].default_value, f1.inputs[3].default_value = .95, .66
        L.new(T_, f1.inputs[0]), L.new(C_, f2.inputs[0]), L.new(f1.outputs[0], f2.inputs[2]), L.new(rr.outputs[0], f2.inputs[3]), L.new(f2.outputs[0], b.inputs["Roughness"])
        sp = N.new("ShaderNodeMix")
        sp.inputs[2].default_value, sp.inputs[3].default_value = .15, .5
        L.new(C_, sp.inputs[0]), L.new(sp.outputs[0], b.inputs["Specular IOR Level"])
        ng, nd, nc, ns = img("gravel_nrm.png", *tl("gravel", 1.5), True), img("dirt_nrm.png", *tl("dirt"), True), img("concrete_nrm.png", *tl("concrete"), True), img("grass_nrm.png", *tl("grass"), True)
        nn = mix(mix(mix(ns, nd, D_), mix(ng, nd, T_), G_), nc, C_)
        nm = N.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = .9
        L.new(nn, nm.inputs["Color"]), L.new(nm.outputs[0], b.inputs["Normal"])

    # ---- plants ----------------------------------------------------------------------------
    def sample(s, layer, x, y):
        i = np.clip(((y - Y0) / PX).astype(int), 0, H - 1)
        j = np.clip(((x - X0) / PX).astype(int), 0, W - 1)
        return layer[i, j]

    def _plants(s, cams, fast, out):
        nature.library()
        g = np.random.default_rng(77)
        c = coll("plants")
        inside = lambda x, y: (x > X0) & (x < X1) & (y > Y0) & (y < Y1)
        keep = cv2.dilate(s.keep, np.ones((9, 9), np.uint8))
        lane = cv2.dilate(s.lanes, np.ones((25, 25), np.uint8))
        corr = lambda x, y: (y > -300) & (y < -262) & (x > 150)
        # forest outside the plot, thinner belts between the lanes
        k = 9000 if fast else 42000
        x, y = g.uniform(-260, 540, k), g.uniform(-880, 250, k)
        out_ = ((x < -3) | (x > 275) | (y > 4) | (y < -622)) & ~((np.abs(np.interp(x, [q[0] for q in HQ[::-1]], [q[1] for q in HQ[::-1]]) - y) < 11) & (x > 130))
        fx, fy = x[out_], y[out_]
        k = 9000
        x, y = g.uniform(-3, 275, k), g.uniform(-622, 4, k)
        ok = (s.sample(keep, x, y) < 60) & (s.sample(lane, x, y) < 60)
        clump = noise(170, 70, 44, 2, 14, 1.0)[np.clip((-y / 4).astype(int), 0, 169), np.clip((x / 4).astype(int), 0, 69)]
        ok &= g.random(k) < ss(.35, .75, clump) * .42 + .03
        bx, by = x[ok], y[ok]
        tx, ty = np.concatenate([fx, bx]), np.concatenate([fy, by])
        # keep trunks apart
        sel, grid = [], {}
        for i in range(len(tx)):
            a, b = int(tx[i] // 3.2), int(ty[i] // 3.2)
            if any((tx[i] - tx[j]) ** 2 + (ty[i] - ty[j]) ** 2 < 8.5 for u in (-1, 0, 1) for v in (-1, 0, 1) for j in grid.get((a + u, b + v), ())):
                continue
            grid.setdefault((a, b), []).append(i), sel.append(i)
        tx, ty = tx[sel], ty[sel]
        tz = np.where(inside(tx, ty), s.height(tx, ty), 0)
        idx = g.choice([0, 1, 2, 3, 4, 5], len(tx), p=[.26, .22, .2, .14, .12, .06])
        scl = g.uniform(.78, 1.18, len(tx))
        nature.scatter("forest", "lib_pine", np.stack([tx, ty, tz], -1), scl, idx, c, 1)
        nature.backdrop(-232, 512, -852, 222, coll("backdrop"))
        near = inside(tx, ty)
        spots = [{"x": round(float(a), 2), "y": round(float(b), 2), "kind": "pine", "scale": round(float(d), 2)} for a, b, d, e in zip(tx, ty, scl, near) if e]
        for kind, lib in (("oak", "lib_oak"), ("pine", "lib_pine")):
            t = [q for q in s.trees if q[2] == kind]
            if t:
                a = np.array([(q[0], q[1], float(s.height(np.array(q[0]), np.array(q[1])))) for q in t])
                nature.scatter("yard_" + kind, lib, a, [q[4] for q in t], [q[3] for q in t], c, 2)
                spots += [{"x": round(q[0], 2), "y": round(q[1], 2), "kind": kind, "scale": q[4]} for q in t]
        json.dump(spots, open(os.path.join(out, "tree_spots.json"), "w"), separators=(",", ":"))
        # bushes and undergrowth
        k = 2600
        x, y = g.uniform(-25, 290, k), g.uniform(-640, 20, k)
        ok = (s.sample(s.keep, x, y) < 60) & (s.sample(lane, x, y) < 60) & (g.random(k) < .5)
        a = np.array([(q[0], q[1]) for q in s.bushes]).reshape(-1, 2)
        bx, by = np.concatenate([x[ok], a[:, 0]]), np.concatenate([y[ok], a[:, 1]])
        nature.scatter("bushes", "lib_bush", np.stack([bx, by, s.height(bx, by)], -1), np.concatenate([g.uniform(.6, 1.5, ok.sum()), [q[3] for q in s.bushes]]), np.concatenate([g.integers(0, 4, ok.sum()), [q[2] for q in s.bushes]]).astype(int), c, 3)
        # grass: everywhere thin, thick where a camera stands
        bare = np.maximum.reduce([s.g, s.d_ * .82, s.k_, s.solid.astype(np.float32) / 255])
        pts = [(g.uniform(-20, 285, 60000 if fast else 210000), g.uniform(-630, 12, 60000 if fast else 210000))]
        for cx, cy, r, n, *_ in cams:
            a, q = g.uniform(0, 6.283, n), r * g.random(n) ** .62
            pts.append((cx + np.cos(a) * q, cy + np.sin(a) * q))
        x, y = np.concatenate([p[0] for p in pts]), np.concatenate([p[1] for p in pts])
        ok = inside(x, y)
        x, y = x[ok], y[ok]
        b = s.sample(bare, x, y)
        ok = g.random(len(x)) > b * 1.25 + .02
        x, y, b = x[ok], y[ok], b[ok]
        lw = s.sample(s.lawn, x, y) > 128
        verge = cv2.dilate(cv2.resize(np.maximum(s.keep, s.lanes), (W // 8, H // 8), interpolation=cv2.INTER_AREA), np.ones((13, 13), np.uint8))   # cut short along roads and lanes
        cut = verge[np.clip(((y - Y0) / PX / 8).astype(int), 0, H // 8 - 1), np.clip(((x - X0) / PX / 8).astype(int), 0, W // 8 - 1)] > 60
        idx = np.where(lw | cut, g.choice([0, 0, 4, 1], len(x)), g.choice([0, 1, 2, 3, 4], len(x), p=[.30, .28, .12, .08, .22]))
        sc = np.where(lw, g.uniform(.28, .48, len(x)), np.where(cut, g.uniform(.34, .62, len(x)), g.uniform(.55, 1.15, len(x))) * (1 - .35 * b))
        nature.scatter("grass_tufts", "lib_grass", np.stack([x, y, s.height(x, y)], -1), sc, idx, c, 4)
        ok = ~lw & ~cut & (g.random(len(x)) < .030)
        nature.scatter("weeds", "lib_weed", np.stack([x[ok], y[ok], s.height(x[ok], y[ok])], -1), g.uniform(.55, 1.1, ok.sum()), g.integers(0, 3, ok.sum()), c, 5)
        for i, (*_, px, py, aim) in enumerate(cams):       # loose stones on the gravel in front of a camera
            k = 130000
            a, q = aim + g.uniform(-.95, .95, k), .5 + 17 * g.random(k) ** 1.45
            x, y = px + np.cos(a) * q, py + np.sin(a) * q
            ok = inside(x, y)
            x, y = x[ok], y[ok]
            ok = g.random(len(x)) < np.clip(s.sample(s.g, x, y) * 1.3 - .45, 0, 1) * (1 - .8 * (s.sample(s.track, x, y) > 128)) * (s.sample(s.solid, x, y) < 60) * (s.sample(s.hole, x, y) < 20) * (s.sample(s.k_, x, y) < .3)
            x, y = x[ok], y[ok]
            sc = .0045 + .0125 * g.random(len(x)) ** 2.2
            nature.scatter(f"loose_stones_{i}", "lib_stone", np.stack([x, y, s.height(x, y) + sc * .25], -1), sc, g.integers(0, 5, len(x)), c, 6 + i)
        print("trees", len(tx) + len(s.trees), "bushes", len(bx), "grass", len(x))


def road_furniture(s):
    """Culverts, poles along the main road, junction signs."""
    mb = MB()
    M0 = Matrix.Identity(4)
    for p, wd, dt in s.roads:
        if dt:
            continue
        end = p[-1]
        if abs(end[0] - 136) > .5 or end[1] > -165 or end[1] < -580:
            continue
        side = 1 if p[0][0] > 136 else -1
        for dy in (-1, 1):
            x, y = 136 + side * 6.65, end[1] + dy * 3.7
            mb.box(x - .95, y - .11, -.62, x + .95, y + .11, .10, "concrete")
            for i in range(14):
                a, b = 2 * math.pi * i / 14, 2 * math.pi * (i + 1) / 14
                mb.face([(x, y + dy * .115, -.33), (x + .24 * math.cos(a), y + dy * .115, -.33 + .24 * math.sin(a)), (x + .24 * math.cos(b), y + dy * .115, -.33 + .24 * math.sin(b))], "black", (0, dy, 0))
                mb.face([(x + .24 * math.cos(a), y + dy * .117, -.33 + .24 * math.sin(a)), (x + .24 * math.cos(b), y + dy * .117, -.33 + .24 * math.sin(b)), (x + .29 * math.cos(b), y + dy * .117, -.33 + .29 * math.sin(b)), (x + .29 * math.cos(a), y + dy * .117, -.33 + .29 * math.sin(a))], "concrete_new", (0, dy, 0))
    add(mb.mesh("culverts"), "culverts", s.c)
