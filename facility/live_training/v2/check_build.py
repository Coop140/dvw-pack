"""Checks the finished Blender scene before anybody calls it done: names, glass, triangles and flicker.

Flicker: two faces that look the same way, less than 2 mm apart and lying over each other, fight in the game.
Every lane is checked in its own coordinates, so numbers stay exact far from the origin.
Floating: a prop that stands on nothing and touches nothing.
"""
import collections
import json
import re
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from coplanar import normals, overlaps
from site_ground import lane_matrix

MIN_AREA, MIN_FACE, SAME = .0008, .0015, .008           # square metres: smallest overlap that counts, smallest face worth checking, smallest overlap of one material
OWN = re.compile(r"L\d\d_|door_slot_|compound_gate")      # parts of a building, not props
PLANTS = ("forest", "yard_", "bushes", "grass_", "weeds", "loose_stones", "bed_", "orn_")


def faces(me):
    """(first corner, corners, corner coordinates, material) of every polygon."""
    n = len(me.polygons)
    st, tot, mi = np.empty(n, np.int32), np.empty(n, np.int32), np.empty(n, np.int32)
    me.polygons.foreach_get("loop_start", st), me.polygons.foreach_get("loop_total", tot), me.polygons.foreach_get("material_index", mi)
    vi, co = np.empty(len(me.loops), np.int32), np.empty(len(me.vertices) * 3, np.float32)
    me.loops.foreach_get("vertex_index", vi), me.vertices.foreach_get("co", co)
    return st, tot, co.reshape(-1, 3)[vi].astype(np.float64), mi


def ground_arrays():
    """World corners and triangles of the ground pieces."""
    out = []
    for o in bpy.data.collections["site"].objects:
        if o.type == "MESH" and not o.modifiers:
            me = o.data
            me.calc_loop_triangles()
            co, ix = np.empty(len(me.vertices) * 3, np.float32), np.empty(len(me.loop_triangles) * 3, np.int32)
            me.vertices.foreach_get("co", co), me.loop_triangles.foreach_get("vertices", ix)
            M = np.array(o.matrix_world, np.float64)
            out.append((co.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3], ix.reshape(-1, 3)))
    return out


def flicker(objs, inv):
    """[(overlap in square metres, object a, material a, object b, material b, where, facing)] for one lane."""
    cache, P, T, O, Mi = {}, [], [], [], []
    for k, o in enumerate(objs):
        me = o.data
        if me.name not in cache:
            st, tot, p, mi = faces(me)
            cache[me.name] = (tot, p, mi, np.linalg.norm(normals(st, tot, p), axis=1))
        tot, p, mi, size = cache[me.name]
        M = np.array(inv @ o.matrix_world, np.float64)
        big = size * abs(np.linalg.det(M[:3, :3])) ** (2 / 3) > MIN_FACE
        if big.any():
            P.append(p[np.repeat(big, tot)] @ M[:3, :3].T + M[:3, 3]), T.append(tot[big]), O.append(np.full(big.sum(), k)), Mi.append(mi[big])
    if not P:
        return []
    P, T, O, Mi = (np.concatenate(q) for q in (P, T, O, Mi))
    S = np.cumsum(T) - T
    N = normals(S, T, P)
    out = []
    for x, y, r in overlaps(S, T, P, N, MIN_AREA, MIN_FACE):
        a, b = objs[O[x]], objs[O[y]]
        ms = [(o.data.materials[m].name if o.data.materials else "none") for o, m in ((a, Mi[x]), (b, Mi[y]))]
        if (ms[0] == ms[1] and r < SAME) or (N[x][2] < -.9 * np.linalg.norm(N[x]) and (r < .02 or P[S[x]:S[x] + T[x], 2].mean() < .35)):
            continue                                                   # a sliver of one material, or an underside lying on the ground
        out.append((r, a.name, ms[0], b.name, ms[1], [round(float(t), 2) for t in P[S[x]:S[x] + T[x]].mean(0)], [round(float(t), 2) for t in N[x] / np.linalg.norm(N[x])]))
    return sorted(out, reverse=True)


class Solid:
    """Everything of one lane in one search tree, so a ray can tell which object it meets first."""

    def __init__(s, objs, ground):
        s.names, s.verts, V, F, n, start = [o.name for o in objs], {}, [], [], 0, [0]
        tri = {}
        for o in objs:
            me = o.data
            if me.name not in tri:
                me.calc_loop_triangles()
                co, ix = np.empty(len(me.vertices) * 3, np.float32), np.empty(len(me.loop_triangles) * 3, np.int32)
                me.vertices.foreach_get("co", co), me.loop_triangles.foreach_get("vertices", ix)
                tri[me.name] = co.reshape(-1, 3).astype(np.float64), ix.reshape(-1, 3)
            co, ix = tri[me.name]
            M = np.array(o.matrix_world, np.float64)
            v = co @ M[:3, :3].T + M[:3, 3]
            s.verts[o.name] = v
            V.append(v), F.append(ix + n), start.append(start[-1] + len(ix))
            n += len(v)
        lo, hi = np.concatenate(V)[:, :2].min(0) - 3, np.concatenate(V)[:, :2].max(0) + 3
        for v, ix in ground:                                          # only the ground under this lane
            ix = ix[((v[ix[:, 0], :2] > lo) & (v[ix[:, 0], :2] < hi)).all(1)]
            V.append(v), F.append(ix + n)
            n += len(v)
        s.start = np.array(start)
        s.tree = BVHTree.FromPolygons(np.concatenate(V).tolist(), np.concatenate(F).tolist(), all_triangles=True)

    def owner(s, i):
        """Object that triangle i belongs to; the ground counts as one more object."""
        return min(int(np.searchsorted(s.start, i, "right")) - 1, len(s.names))

    def beyond(s, k, p, d, far):
        """(object, distance) of the first face that is not object k's own, or None."""
        p, d, gone = Vector(p), Vector(d), 0
        while gone < far:
            hit, _, i, r = s.tree.ray_cast(p, d, far - gone)
            if hit is None:
                return None
            gone += r + 1e-4
            if s.owner(i) != k:
                return s.owner(i), gone
            p = hit + d * 1e-4
        return None

    def touches(s, k, reach):
        """Objects within reach of object k: looked for at its feet, its furthest points and 40 corners in between."""
        v = s.verts[s.names[k]]
        c, low = v.mean(0), v[v[:, 2] < v[:, 2].min() + .01]
        ends = [f(v[:, a]) for a in range(3) for f in (np.argmin, np.argmax)]
        feet = [low[i] + (c - low[i]) * (.02, .02, 0) for i in {low[:, 0].argmin(), low[:, 0].argmax(), low[:, 1].argmin(), low[:, 1].argmax()}]
        found = {s.owner(i) for p in feet + [v[i] for i in {*ends, *range(0, len(v), max(1, len(v) // 40))}] for _, _, i, _ in s.tree.find_nearest_range(Vector(p), reach)}
        for f in feet:                                                # feet pushed into the ground
            q = s.beyond(k, f, (0, 0, 1), .7)
            found |= {q[0]} if q else set()
        return found - {k}, feet


def floating(solid, reach=.04):
    """[(gap to the next surface below in metres, object)] for props that hang in the air, alone or as a group."""
    held = {k for k, n in enumerate(solid.names) if OWN.match(n)} | {len(solid.names)}
    wait = {k: solid.touches(k, reach) for k in range(len(solid.names)) if k not in held}
    grown = True
    while grown:
        new = {k for k, (t, _) in wait.items() if k not in held and t & held}
        held, grown = held | new, bool(new)
    out = []
    for k, (_, feet) in wait.items():
        if k not in held:
            g = [q[1] for q in (solid.beyond(k, f, (0, 0, -1), 30) for f in feet) if q]
            out.append((round(min(g, default=99), 3), solid.names[k]))
    return sorted(out, reverse=True)


def run(path, s):
    rep = {"lanes": {}, "names": [], "glass": []}
    objs = [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render]
    tri = {}
    for me in bpy.data.meshes:
        n = np.empty(len(me.polygons), np.int32)
        me.polygons.foreach_get("loop_total", n)
        tri[me.name] = int((n - 2).sum())
    for kind in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.collections):
        rep["names"] += [f"{q.name}: numbered copy" for q in kind if re.search(r"\.\d{3}$", q.name)]
    rep["names"] += [f"{o.name}: door or leaf in a name" for o in objs if re.search("door|leaf", o.name, re.I) and not o.name.startswith("door_slot_")]
    rep["glass"] = [o.name for o in objs if any(m and m.name.startswith("glass") for m in o.data.materials) and "glass" not in o.name and not o.name.startswith("door_slot_")]
    by = collections.defaultdict(list)
    for o in objs:
        by[o.users_collection[0].name].append(o)
    pairs = collections.Counter()
    bpy.context.view_layer.update()
    ground = ground_arrays()
    for c, q in sorted(by.items()):
        n = int(c[5:]) if c.startswith("lane_") else 0
        solid = [o for o in q if not o.name.startswith(PLANTS) and not o.modifiers]
        f = flicker(solid, lane_matrix(n).inverted() if n else Matrix.Identity(4)) if n or c == "dvw_facility" else []
        used = {o.data.name for o in q}
        loose = floating(Solid(solid, ground)) if n or c == "dvw_facility" else []
        rep["lanes"][c] = dict(objects=len(q), meshes=len(used), triangles_drawn=sum(tri[o.data.name] for o in q), triangles_stored=sum(tri[u] for u in used), flicker=len(f), flicker_two_materials=sum(x[2] != x[4] for x in f), floating=loose, worst=[list(x) for x in f[:60]],
                                biggest=sorted(((tri[o.data.name], o.name) for o in q), reverse=True)[:10])
        for x in f:
            pairs[tuple(sorted((re.sub(r"[_\d]+$", "", x[1]) + ":" + x[2], re.sub(r"[_\d]+$", "", x[3]) + ":" + x[4])))] += 1
    rep["pairs"] = [[n, *k] for k, n in pairs.most_common(80)]
    json.dump(rep, open(path, "w"), indent=1)
    for c, r in rep["lanes"].items():
        print(f"{c:14} {r['objects']:6} objects {r['meshes']:5} meshes  {r['triangles_drawn']:9,} triangles drawn  {r['triangles_stored']:9,} stored   flicker pairs {r['flicker']} ({r['flicker_two_materials']} with two materials)  floating {len(r['floating'])}")
    print("name faults", len(rep["names"]), " glass faults", len(rep["glass"]), flush=True)
