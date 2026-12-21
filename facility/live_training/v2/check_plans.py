"""Runs the DVW plan rules on every building, the 129 of the Mock Town included. Prints PASS or each broken rule.

python check_plans.py [part of a name ...]
"""
import sys
import buildings
import town_plots


def all_plans():
    """Plans of lanes 2 to 11."""
    return [p for f in buildings.ALL for p in (lambda v: v if isinstance(v, list) else [v])(f())]


def town_plans():
    """Plans of lane 1, the Mock Town."""
    return [h.plan for h in town_plots.load().houses]


if __name__ == "__main__":
    only = sys.argv[1:]
    fails, total = 0, [0, 0, 0, 0]
    for p in all_plans() + town_plans():
        if only and not any(o in p.name for o in only):
            continue
        bad, nd, ns = p.check()
        fails += len(bad)
        rooms = sum(len(f.rooms) for f in p.floors)
        total = [a + b for a, b in zip(total, (1, rooms, nd, ns))]
        print(f"{'PASS' if not bad else 'FAIL'}  {p.name}: {len(p.floors)} levels, {rooms} rooms, {nd} swing doors, {ns} stair flights checked")
        for b in bad:
            print("   ", b)
    print("{} buildings, {} rooms, {} swing doors, {} stair flights. Rule breaks: {}".format(*total, fails))
