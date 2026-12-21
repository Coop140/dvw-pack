"""Curves for roads and streets."""
import numpy as np


def smooth(pts, n=10):
    """Catmull-Rom curve through the points."""
    p = [np.array(q, float) for q in pts]
    p = [2 * p[0] - p[1]] + p + [2 * p[-1] - p[-2]]
    out = []
    for i in range(1, len(p) - 2):
        for k in range(n):
            t = k / n
            a, b, c, d = p[i - 1], p[i], p[i + 1], p[i + 2]
            out.append(.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return [tuple(q) for q in out] + [tuple(p[-2])]


def offset(pts, d):
    out = []
    for i, p in enumerate(pts):
        a, b = np.array(pts[max(0, i - 1)]), np.array(pts[min(len(pts) - 1, i + 1)])
        t = (b - a) / (np.linalg.norm(b - a) + 1e-9)
        out.append((p[0] - t[1] * d, p[1] + t[0] * d))
    return out
