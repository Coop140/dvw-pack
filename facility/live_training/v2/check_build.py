"""Checks the finished Blender scene before anybody calls it done: names, glass, triangles and flicker.

Flicker: two faces that look the same way, less than 2 mm apart and lying over each other, fight in the game.
Every lane is checked in its own coordinates, so numbers stay exact far from the origin.
"""
import collections
import json
import re
import bpy
import numpy as np
from mathutils import Matrix
from coplanar import normals, overlaps
from site_ground import lane_matrix

MIN_AREA, MIN_FACE, SAME = .0008, .0015, .008           # square metres: smallest overlap that counts, smallest face worth checking, smallest overlap of one material
PLANTS = ("forest", "yard_", "bushes", "grass_", "weeds", "loose_stones", "bed_", "orn_")


def faces(me):
    """(first corner, corners, corner coordinates, material) of every polygon."""
    n = len(me.polygons)
    st, tot, mi = np.empty(n, np.int32), np.empty(n, np.int32), np.empty(n, np.int32)
    me.polygons.foreach_get("loop_start", st), me.polygons.foreach_get("loop_total", tot), me.polygons.foreach_get("material_index", mi)
    vi, co = np.empty(len(me.loops), np.int32), np.empty(len(me.vertices) * 3, np.float32)
    me.loops.foreach_get("vertex_index", vi), me.vertices.foreach_get("co", co)
    return st, tot, co.reshape(-1, 3)[vi].astype(np.float64), mi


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
    for c, q in sorted(by.items()):
        n = int(c[5:]) if c.startswith("lane_") else 0
        solid = [o for o in q if not o.name.startswith(PLANTS) and not o.modifiers]
        f = flicker(solid, lane_matrix(n).inverted() if n else Matrix.Identity(4)) if n or c == "dvw_facility" else []
        used = {o.data.name for o in q}
        rep["lanes"][c] = dict(objects=len(q), meshes=len(used), triangles_drawn=sum(tri[o.data.name] for o in q), triangles_stored=sum(tri[u] for u in used), flicker=len(f), flicker_two_materials=sum(x[2] != x[4] for x in f), worst=[list(x) for x in f[:60]],
                                biggest=sorted(((tri[o.data.name], o.name) for o in q), reverse=True)[:10])
        for x in f:
            pairs[tuple(sorted((re.sub(r"[_\d]+$", "", x[1]) + ":" + x[2], re.sub(r"[_\d]+$", "", x[3]) + ":" + x[4])))] += 1
    rep["pairs"] = [[n, *k] for k, n in pairs.most_common(80)]
    json.dump(rep, open(path, "w"), indent=1)
    for c, r in rep["lanes"].items():
        print(f"{c:14} {r['objects']:6} objects {r['meshes']:5} meshes  {r['triangles_drawn']:9,} triangles drawn  {r['triangles_stored']:9,} stored   flicker pairs {r['flicker']} ({r['flicker_two_materials']} with two materials)")
    print("name faults", len(rep["names"]), " glass faults", len(rep["glass"]), flush=True)
