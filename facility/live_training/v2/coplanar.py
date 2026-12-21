"""Finds and removes faces that lie on top of each other. Those flicker in the game."""
import numpy as np
import shapely

GAP = .002                                             # closer than this in the same plane = the same place


def normals(st, tot, p):
    """Area vector of every polygon (its length is the area). p = corners one after the other."""
    owner = np.repeat(np.arange(len(st)), tot)
    first = p[st][owner]
    last = np.zeros(len(p), bool)
    last[st + tot - 1] = True
    nxt = np.where(last, st[owner], np.arange(len(p)) + 1)
    c = np.cross(p - first, p[nxt] - first)
    return np.stack([np.bincount(owner, c[:, k], len(st)) for k in range(3)], 1) / 2


def overlaps(st, tot, p, n, min_area=4e-4, min_face=2e-4):
    """Pairs (i, j, area) with i < j of faces that look the same way in the same plane and cover each other."""
    big = np.flatnonzero(np.linalg.norm(n, axis=1) > min_face)
    if len(big) < 2:
        return []
    N = n[big] / np.linalg.norm(n[big], axis=1)[:, None]
    d = (N * p[st[big]]).sum(1)
    T = tot[big]
    own = np.repeat(np.arange(len(big)), T)
    corner = np.repeat(st[big], T) + np.arange(len(own)) - np.repeat(np.cumsum(T) - T, T)
    q = p[corner]
    found = {}
    for shift in (0, .5):                              # two sets of layers, so no pair is split by a layer edge
        key = np.concatenate([np.floor(N * 400 + .137), np.floor(d / (2 * GAP) + shift)[:, None]], 1).astype(np.int64)
        _, first, gid, cnt = np.unique(key, axis=0, return_index=True, return_inverse=True, return_counts=True)
        gid = gid.ravel()
        ids = np.flatnonzero(cnt[gid] > 1)
        if not len(ids):
            continue
        u, v = axes(N[first][gid])
        at = (cnt[gid] > 1)[own]
        w, c = own[at], q[at]
        num = np.zeros(len(big), np.int64)
        num[ids] = np.arange(len(ids))
        flat = np.stack([(c * u[w]).sum(1) + gid[w] * 4000.0, (c * v[w]).sum(1)], 1)       # every layer in its own place on one sheet
        poly = shapely.make_valid(shapely.polygons(shapely.linearrings(flat, indices=num[w])))
        i, j = shapely.STRtree(poly).query(poly, predicate="intersects")
        i, j = i[i < j], j[i < j]
        a = shapely.area(shapely.intersection(poly[i], poly[j]))
        for x, y, r in zip(big[ids[i[a > min_area]]], big[ids[j[a > min_area]]], a[a > min_area]):
            found[int(x), int(y)] = float(r)
    dist = dict(zip(big.tolist(), d.tolist()))
    return [(i, j, r) for (i, j), r in found.items() if abs(dist[i] - dist[j]) < GAP]


def axes(n):
    """Two directions in the plane of each normal."""
    u = np.cross(np.where(np.abs(n[:, 2:]) < .9, [[0, 0, 1.0]], [[1.0, 0, 0]]), n)
    u /= np.linalg.norm(u, axis=1)[:, None]
    return u, np.cross(n, u)


def clean(parts):
    """Cut the hidden part out of every face that another one covers. parts = [(v, f, uv, mi)], one entry per mesh.

    Inside a mesh the later face stays. Between meshes the upper floor keeps its floors, the lower one its walls.
    """
    v, uv, mi = ([q for p in parts for q in p[k]] for k in (0, 2, 3))
    size = [len(q) for p in parts for q in p[1]]
    of = [k for k, p in enumerate(parts) for _ in p[1]]
    if len(size) < 2:
        return parts
    p, tot = np.array(v, np.float64), np.array(size)
    st = np.cumsum(tot) - tot
    n = normals(st, tot, p)
    over = {}
    for i, j, _ in overlaps(st, tot, p, n, 1e-5, 1e-5):
        if of[i] != of[j] and abs(n[i][2]) < .9 * np.linalg.norm(n[i]):
            i, j = j, i
        over.setdefault(i, []).append(j)
    if not over:
        return parts
    out = [([], [], [], []) for _ in parts]

    def put(k, pts, uvs):
        V, F, U, I = out[of[k]]
        F.append(tuple(range(len(V), len(V) + len(pts))))
        V.extend(pts), U.extend(uvs), I.append(mi[k])
    for k in range(len(size)):
        a, b = int(st[k]), int(st[k] + tot[k])
        if k not in over:
            put(k, v[a:b], uv[a:b])
            continue
        e, g = (x[0] for x in axes((n[k] / np.linalg.norm(n[k]))[None]))
        o = p[a]
        flat = lambda q: np.stack([(q - o) @ e, (q - o) @ g], 1)
        shape = lambda q: shapely.make_valid(shapely.Polygon(flat(p[st[q]:st[q] + tot[q]])))
        left = shape(k).difference(shapely.union_all([shape(j).buffer(1e-5, join_style="mitre") for j in over[k]]))
        A = np.concatenate([flat(p[a:b]), np.ones((b - a, 1))], 1)
        W = np.linalg.lstsq(A, np.array(uv[a:b], np.float64), rcond=None)[0]             # the texture stays where it was
        for q in getattr(left, "geoms", [left]):
            if q.geom_type != "Polygon" or q.area < 1e-6 or q.buffer(-2e-5).is_empty:
                continue
            whole = not q.interiors and q.convex_hull.area - q.area < 1e-9
            for t in [q] if whole else shapely.constrained_delaunay_triangles(q).geoms:
                c = np.array(shapely.geometry.polygon.orient(t).exterior.coords[:-1])
                put(k, [tuple(x) for x in (o + c[:, :1] * e + c[:, 1:] * g).tolist()], [tuple(x) for x in (np.concatenate([c, np.ones((len(c), 1))], 1) @ W).tolist()])
    return out
