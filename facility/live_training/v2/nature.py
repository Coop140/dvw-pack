"""Trees, bushes and grass, plus fast scattering with geometry nodes.

The trees here stand in for the game's own trees; positions are written to tree_spots.json.
"""
import math
import bpy
import numpy as np
from kit import add, coll, mat


def _mesh(name, v, f3, mats, mi):
    me = bpy.data.meshes.new(name)
    v, f = np.asarray(v, np.float32), np.asarray(f3, np.int32)
    me.vertices.add(len(v)), me.vertices.foreach_set("co", v.ravel())
    me.loops.add(f.size), me.loops.foreach_set("vertex_index", f.ravel())
    me.polygons.add(len(f)), me.polygons.foreach_set("loop_start", np.arange(0, f.size, f.shape[1], dtype=np.int32))
    me.polygons.foreach_set("material_index", np.asarray(mi, np.int32))
    for m in mats:
        me.materials.append(mat(m))
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.stack([v[f.ravel()][:, 0] + v[f.ravel()][:, 1], v[f.ravel()][:, 2]], -1).ravel())
    me.update(calc_edges=True)
    return me


class _Acc:
    def __init__(s):
        s.v, s.f, s.m, s.n = [], [], [], 0

    def tris(s, v, f, m):
        v, f = np.asarray(v, float).reshape(-1, 3), np.asarray(f, int)
        s.v.append(v), s.f.append(f + s.n), s.m.append(np.full(len(f), m))
        s.n += len(v)

    def limb(s, p, q, r0, r1, m=0, k=6):
        p, q = np.asarray(p, float), np.asarray(q, float)
        d = q - p
        d = d / (np.linalg.norm(d) + 1e-9)
        u = np.cross(d, (0, 0, 1.0) if abs(d[2]) < .95 else (1.0, 0, 0))
        u /= np.linalg.norm(u)
        w = np.cross(d, u)
        a = np.arange(k) * 2 * np.pi / k
        ring = np.cos(a)[:, None] * u + np.sin(a)[:, None] * w
        v = np.vstack([p + ring * r0, q + ring * r1])
        i = np.arange(k)
        j = (i + 1) % k
        s.tris(v, np.vstack([np.stack([i, j, j + k], -1), np.stack([i, j + k, i + k], -1)]), m)

    def leaves(s, c, d, up, ln, wd, m, fold=.22):
        """Pointed leaves creased along the middle: centre, direction, side vector."""
        ln, wd, i = ln[:, None], wd[:, None], np.arange(len(c)) * 6
        a, lift = c - d * ln / 2, np.cross(d, up) * wd * fold
        side = lambda t, w: a + d * ln * t + up * wd * w + lift
        s.tris(np.stack([a, side(.34, .5), side(.70, .34), a + d * ln, side(.70, -.34), side(.34, -.5)], 1).reshape(-1, 3),
               np.vstack([np.stack([i, i + j, i + j + 1], -1) for j in range(1, 5)]), m)

    def needles(s, c, d, up, ln, wd, m):
        """Thin diamond blades: centre, direction, side vector."""
        a, b = c - d * ln[:, None] / 2, c + d * ln[:, None] / 2
        l, r = c - up * wd[:, None] / 2, c + up * wd[:, None] / 2
        n = len(c)
        i = np.arange(n)
        s.tris(np.stack([a, r, b, l], 1).reshape(-1, 3), np.vstack([np.stack([i * 4, i * 4 + 1, i * 4 + 2], -1), np.stack([i * 4, i * 4 + 2, i * 4 + 3], -1)]), m)

    def mesh(s, name, mats):
        return _mesh(name, np.vstack(s.v), np.vstack(s.f), mats, np.concatenate(s.m))


def unit(a):
    return a / (np.linalg.norm(a, axis=-1, keepdims=True) + 1e-9)


def conifer(name, h, spread, seed, needle="needle", bare=.08, full=1.0):
    """Branches set on a spiral, each a drooping spray of needles. bare = part of the trunk without branches."""
    g, A = np.random.default_rng(seed), _Acc()
    lean = g.normal(0, .010, 2)
    ax = lambda z: np.array([lean[0] * z + .05 * math.sin(z * .6 + seed), lean[1] * z + .04 * math.cos(z * .5), z])
    for i in range(8):
        A.limb(ax(h * i / 8), ax(h * (i + 1) / 8), .017 * h * (1 - i / 8.6), .017 * h * (1 - (i + 1) / 8.6), 0, 8)
    nb = int(h * (1 - bare) * 15 * full)
    side_w = 1 + .22 * np.sin(np.arange(12) * 2.1 + seed)               # some sides grow fuller than others
    for i in range(nb):
        t = (i + g.random()) / nb
        z = h * (bare + (1 - bare) * t * .985)
        a = i * 2.39996 + g.normal(0, .3)
        R = spread * ((1 - t) ** .82 * min(1, .45 + 3.0 * t) if bare < .3 else math.sin(math.pi * min(1, .14 + .86 * t)) ** .7 * .9) * side_w[int(a * 12 / 6.2832) % 12]
        L = max(.16, R * g.uniform(.62, 1.10))
        d = np.array([math.cos(a), math.sin(a), 0.])
        drop = (-.16 - .30 * (1 - t) if bare < .3 else .16) + g.normal(0, .08)
        k = max(2, int(L / .24))
        s = np.linspace(.10, 1, k)
        p0 = ax(z)
        pts = p0 + d * (s * L)[:, None] + np.array([0, 0, 1.]) * (drop * s * L + .20 * L * s ** 3)[:, None]
        if L > .22:
            A.limb(p0, pts[-1], .010 + .008 * L, .004, 0, 3)
        side = np.array([-d[1], d[0], 0])
        m = 9
        for j in range(k):
            w = (.20 + min(.42, .34 * L) * (1.12 - s[j] * .55)) * g.uniform(.75, 1.25, m)
            sg = np.array([1, -1, .8, -.8, .5, -.5, .25, -.25, 0])
            dr = unit(d * g.uniform(.25, .95, m)[:, None] + side * (sg * g.uniform(.7, 1.1, m))[:, None] + np.array([0, 0, 1.]) * g.uniform(-.75, .22, m)[:, None])
            up = unit(np.cross(dr, np.array([0, 0, 1.]) + g.normal(0, .55, (m, 3))))
            for fan, size in ((0, 1), (.34, .82), (-.34, .82)):
                e = unit(dr + up * fan)
                A.needles(pts[j] + e * (w * size)[:, None] * .45, e, unit(up - dr * fan), w * size, .022 + .062 * w, 1)
    return A.mesh(name, ["bark", needle])


def broadleaf(name, h, spread, seed, leaf="leaf_oak", n_twig=2000, size=.125):
    """Forking limbs; every leaf sits on a twig that starts at the end of a limb."""
    g, A, per = np.random.default_rng(seed), _Acc(), 14
    tips = []

    def grow(p, d, L, r, lvl):
        k = 3
        for i in range(k):
            q = p + d * L / k
            A.limb(p, q, r * (1 - .25 * i / k), r * (1 - .25 * (i + 1) / k), 0, 7 if lvl < 2 else 4)
            p = q
            d = unit(d + g.normal(0, .10 + .05 * lvl, 3) + np.array([0, 0, .05]))
            if lvl >= 2:
                tips.append(p)
        if lvl >= 3 or r < .012:
            tips.append(p)
            return
        for i in range(int(g.integers(3, 5)) + (lvl == 0)):
            a, tilt = g.uniform(0, 6.28), g.uniform(.45, 1.0)
            e = unit(d * math.cos(tilt) + np.array([math.cos(a), math.sin(a), .12]) * math.sin(tilt))
            grow(p, e, L * (g.uniform(.92, 1.2) if lvl == 0 else g.uniform(.60, .84)), r * .60, lvl + 1)
    grow(np.array([0, 0, 0.]), np.array([0, 0, 1.]), h * .23, h * .017, 0)
    T = np.array(tips)
    p = T[g.integers(0, len(T), n_twig)]
    out = unit((p - T.mean(0)) * np.array([1, 1, .8]))
    e = unit(out * .8 + g.normal(0, .75, (n_twig, 3)) + np.array([0, 0, .12]))
    L = spread * g.uniform(.09, .20, n_twig)
    for a, b in zip(p, p + e * L[:, None]):
        A.limb(a, b, .007, .003, 0, 3)
    t = (np.arange(per) + g.uniform(0, .9, (n_twig, per))) / per
    base = (p[:, None] + e[:, None] * (L[:, None] * (.08 + .95 * t))[..., None]).reshape(-1, 3)
    ax, n = np.repeat(e, per, 0), n_twig * per
    d = unit(ax * .55 + unit(np.cross(ax, g.normal(0, 1, (n, 3)))) + np.array([0, 0, -.18]))
    ln = size * g.uniform(.7, 1.35, n)
    A.leaves(base + d * ln[:, None] * .55, d, unit(np.cross(d, g.normal(0, 1, (n, 3)))), ln, ln * g.uniform(.46, .66, n), 1)
    return A.mesh(name, ["bark", leaf])


def bush(name, r, seed, leaf="leaf_oak", n=2600, size=.07, box=False):
    g, A = np.random.default_rng(seed), _Acc()
    for i in range(14):
        a = g.uniform(0, 6.28)
        A.limb((0, 0, 0), (math.cos(a) * r * .6, math.sin(a) * r * .6, r * g.uniform(.6, 1.2)), .015, .004, 0, 3)
    p = unit(g.normal(0, 1, (n, 3))) * (g.uniform(.45, 1, n) ** .5)[:, None]
    if box:
        p = np.clip(p * 1.35, -.95, .95)
    p = p * (1 + .14 * np.sin(p[:, :1] * 5 + seed) + .12 * np.cos(p[:, 1:2] * 6))
    c = p * np.array([r, r, r * .72]) + np.array([0, 0, r * .70])
    d = unit(p + g.normal(0, .8, (n, 3)))
    A.leaves(c, d, unit(np.cross(d, g.normal(0, 1, (n, 3)))), size * g.uniform(.7, 1.5, n), size * .6 * g.uniform(.7, 1.3, n), 1)
    return A.mesh(name, ["bark", leaf])


def tuft(name, h, r, n, seed, m="grass_blade"):
    g = np.random.default_rng(seed)
    a, R = g.uniform(0, 6.28, n), r * np.sqrt(g.random(n))
    base = np.stack([np.cos(a) * R, np.sin(a) * R, np.zeros(n) - .02], -1)
    H = h * g.uniform(.45, 1.15, n)
    b = g.uniform(0, 6.28, n)
    out = np.stack([np.cos(b), np.sin(b), np.zeros(n)], -1)
    side = np.stack([-out[:, 1], out[:, 0], np.zeros(n)], -1) * (.0045 + .004 * g.random(n))[:, None]
    lean = g.uniform(.05, .55, n)[:, None]
    mid = base + out * lean * H[:, None] * .35 + np.array([0, 0, 1.]) * (H * .6)[:, None]
    tip = base + out * lean * H[:, None] * 1.1 + np.array([0, 0, 1.]) * H[:, None]
    v = np.stack([base - side, base + side, mid + side * .8, mid - side * .8, tip], 1).reshape(-1, 3)
    i = np.arange(n) * 5
    f = np.vstack([np.stack([i, i + 1, i + 2], -1), np.stack([i, i + 2, i + 3], -1), np.stack([i + 3, i + 2, i + 4], -1)])
    return _mesh(name, v, f, [m], np.zeros(len(f)))


def fountain(name, h, n, seed, spread=.62):
    """Clump of tall ornamental grass: arching blades with pale tips and a few plumes."""
    g = np.random.default_rng(seed)
    a, b = g.uniform(0, 6.28, n), g.uniform(0, 6.28, n)
    R = .10 * np.sqrt(g.random(n))
    base = np.stack([np.cos(a) * R, np.sin(a) * R, np.zeros(n) - .02], -1)
    out = np.stack([np.cos(b), np.sin(b), np.zeros(n)], -1)
    side = np.stack([-out[:, 1], out[:, 0], np.zeros(n)], -1)
    L, d = h * g.uniform(.55, 1.12, n), spread * h * g.uniform(.05, 1.0, n) ** 1.2
    plume = g.random(n) < .10
    w = np.where(plume, .0018, .0032) * g.uniform(.7, 1.3, n)
    V, F, mi = [], [], []
    T = np.array([0, .30, .58, .82, 1.0])
    for i in range(n):
        k = len(V)
        for t in T:
            c = base[i] + out[i] * d[i] * t ** 2.1 + np.array([0, 0, L[i] * (1.12 * t - .28 * t ** 3 * min(1, d[i] / h * 2))])
            ww = w[i] * (1 - .8 * t) if not plume[i] else (w[i] if t < .8 else .011 if t < .99 else .002)
            V += [c - side[i] * ww, c + side[i] * ww]
        for j in range(4):
            q = k + 2 * j
            F += [(q, q + 1, q + 3), (q, q + 3, q + 2)]
            mi += [(2 if j >= 2 else 1) if plume[i] else (1 if j >= 2 or i % 3 == 0 else 0)] * 2
    return _mesh(name, np.array(V), np.array(F), ["grass_blade", "grass_dry", "grass_plume"], np.array(mi))


def stone(name, seed, m):
    """Loose gravel stone, about 2 units across."""
    g = np.random.default_rng(seed)
    p = (1 + 5 ** .5) / 2
    v = np.array([(-1, p, 0), (1, p, 0), (-1, -p, 0), (1, -p, 0), (0, -1, p), (0, 1, p), (0, -1, -p), (0, 1, -p), (p, 0, -1), (p, 0, 1), (-p, 0, -1), (-p, 0, 1)]) / 1.9
    f = np.array([(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)])
    return _mesh(name, v * g.uniform(.72, 1.22, (12, 1)) * (g.uniform(.9, 1.25), g.uniform(.75, 1.0), g.uniform(.5, .75)), f, [m], np.zeros(20))


def library():
    """Hidden collections with every plant shape; scatter() picks from them."""
    if bpy.data.collections.get("lib_pine"):
        return
    lib = coll("plant_library")
    lib.hide_render = True

    def group(name, meshes):
        c = coll(name, lib)
        for m in meshes:
            add(m, m.name, c)
    group("lib_pine", [conifer(f"pine_{i}", h, s, 10 + i, n, b) for i, (h, s, n, b) in enumerate(((13.5, 2.9, "needle", .07), (16.5, 3.3, "needle_blue", .10), (15.0, 2.9, "needle", .46), (18.5, 3.4, "needle", .52), (8.0, 2.2, "needle_blue", .04), (4.6, 1.6, "needle", .03)))])
    group("lib_oak", [broadleaf(f"oak_{i}", h, s, 40 + i, l, n) for i, (h, s, l, n) in enumerate(((8.5, 5.2, "leaf_oak", 2300), (7.0, 4.6, "leaf_light", 1900), (10.5, 6.2, "leaf_oak", 2900)))])
    group("lib_bush", [bush(f"bush_{i}", r, 60 + i, l) for i, (r, l) in enumerate(((.75, "leaf_oak"), (.55, "leaf_light"), (1.0, "leaf_oak"), (.45, "leaf_light")))])
    group("lib_grass", [tuft(f"tuft_{i}", h, r, n, 70 + i, m) for i, (h, r, n, m) in enumerate(((.20, .22, 60, "grass_blade"), (.28, .20, 50, "grass_blade"), (.16, .25, 70, "grass_dry"), (.34, .16, 40, "grass_dry"), (.24, .24, 64, "grass_blade")))])
    group("lib_tall", [fountain(f"orn_{i}", h, n, 90 + i, sp) for i, (h, n, sp) in enumerate(((1.05, 300, .60), (.80, 260, .75), (1.25, 320, .50)))])
    group("lib_stone", [stone(f"stone_{i}", 120 + i, m) for i, m in enumerate(("stone_dark", "stone_mid", "stone_mid", "stone_dark", "stone_pale"))])
    group("lib_weed", [tuft(f"weed_{i}", h, r, n, 80 + i, m) for i, (h, r, n, m) in enumerate(((.65, .22, 60, "grass_dry"), (.50, .25, 60, "grass_blade"), (.80, .18, 44, "grass_dry")))])


def scatter(name, lib, pts, scale, idx, c, seed=0):
    """Instances of a library collection on points (n x 3) without making one object each."""
    pts = np.asarray(pts, np.float32).reshape(-1, 3)
    n = len(pts)
    if not n:
        return
    g = np.random.default_rng(seed)
    me = bpy.data.meshes.new(name)
    me.vertices.add(n), me.vertices.foreach_set("co", pts.ravel())
    for k, t, v in (("scl", "FLOAT", np.asarray(scale, np.float32)), ("rot", "FLOAT", g.uniform(0, 6.283, n).astype(np.float32)), ("idx", "INT", np.asarray(idx, np.int32))):
        me.attributes.new(k, t, "POINT").data.foreach_set("value", np.broadcast_to(v, n).copy())
    o = add(me, name, c)
    ng = bpy.data.node_groups.get("scatter_" + lib)
    if not ng:
        ng = bpy.data.node_groups.new("scatter_" + lib, "GeometryNodeTree")
        ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
        ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
        N, L = ng.nodes, ng.links
        gi, go, ip, ci, cx = N.new("NodeGroupInput"), N.new("NodeGroupOutput"), N.new("GeometryNodeInstanceOnPoints"), N.new("GeometryNodeCollectionInfo"), N.new("ShaderNodeCombineXYZ")

        def attr(k, t):
            a = N.new("GeometryNodeInputNamedAttribute")
            a.data_type = t
            a.inputs["Name"].default_value = k
            return next(s for s in a.outputs if s.enabled and s.name == "Attribute")
        ci.inputs["Collection"].default_value = bpy.data.collections[lib]
        ci.inputs["Separate Children"].default_value = ci.inputs["Reset Children"].default_value = True
        ip.inputs["Pick Instance"].default_value = True
        L.new(gi.outputs[0], ip.inputs["Points"]), L.new(ci.outputs[0], ip.inputs["Instance"])
        L.new(attr("idx", "INT"), ip.inputs["Instance Index"]), L.new(attr("rot", "FLOAT"), cx.inputs["Z"])
        L.new(cx.outputs[0], ip.inputs["Rotation"]), L.new(attr("scl", "FLOAT"), ip.inputs["Scale"]), L.new(ip.outputs[0], go.inputs[0])
    o.modifiers.new("scatter", "NODES").node_group = ng
    return o


def backdrop(x0, x1, y0, y1, c, seed=5):
    """Scenery for the pictures only: treetops from the edge of the planted forest to low hills on the horizon.

    x0..y1 = where the planted forest can still be seen through; the carpet starts there at treetop height.
    """
    g = np.random.default_rng(seed)
    side = np.concatenate([np.stack([a, b], -1) for a, b in (
        (np.arange(x0, x1, 4.0), np.full(len(np.arange(x0, x1, 4.0)), y0)), (np.full(len(np.arange(y0, y1, 4.0)), x1), np.arange(y0, y1, 4.0)),
        (np.arange(x1, x0, -4.0), np.full(len(np.arange(x1, x0, -4.0)), y1)), (np.full(len(np.arange(y1, y0, -4.0)), x0), np.arange(y1, y0, -4.0)))])
    mid = np.array([(x0 + x1) / 2, (y0 + y1) / 2])
    out = unit((side - mid) / np.array([x1 - x0, y1 - y0]))
    d = [0.0]
    while d[-1] < 6500:
        d.append(d[-1] + 3.6 + d[-1] * .035)
    d, n = np.array(d), len(side)
    p = side[None] + out[None] * d[:, None, None]
    x, y = p[..., 0], p[..., 1]
    hill = lambda k, a: np.sin(x / k + a) * np.cos(y / k * .83 + a * 1.7) + .5 * np.sin(x / k * 2.3 + y / k * 1.4 + a * 3) + .25 * np.cos(x / k * 4.7 - y / k * 5.1 + a)
    far = np.clip((d - 350) / 2600, 0, 1)[:, None] ** 1.3
    z = 9.5 + g.uniform(-3.2, 3.2, x.shape) * np.clip(1.2 - d / 5200, .35, 1)[:, None] + far * (105 + 74 * hill(620, 1.1) + 62 * hill(1500, 4.0))
    z += np.clip((d - 3600) / 2900, 0, 1)[:, None] ** 1.6 * (330 + 60 * hill(900, 2.2))     # a last ridge closes the horizon
    z[0] = 2.0
    v = np.stack([x, y, z], -1).reshape(-1, 3)
    a, i = np.meshgrid(np.arange(len(d) - 1) * n, np.arange(n), indexing="ij")
    j = (i + 1) % n
    q = np.stack([a + i, a + n + i, a + n + j, a + j], -1).reshape(-1, 4)
    return add(_mesh("treetops", v, np.vstack([q[:, :3], q[:, [0, 2, 3]]]), ["treetops"], np.zeros(2 * len(q))), "treetops", c)
