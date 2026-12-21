"""Runs the DVW plan rules on every building. Prints PASS or each broken rule."""
import sys
import buildings


def all_plans():
    return [p for f in buildings.ALL for p in (lambda v: v if isinstance(v, list) else [v])(f())]


if __name__ == "__main__":
    only = sys.argv[1:]
    fails = 0
    for p in all_plans():
        if only and not any(o in p.name for o in only):
            continue
        bad, nd, ns = p.check()
        fails += len(bad)
        rooms = sum(len(f.rooms) for f in p.floors)
        print(f"{'PASS' if not bad else 'FAIL'}  {p.name}: {len(p.floors)} levels, {rooms} rooms, {nd} swing doors, {ns} stair flights checked")
        for b in bad:
            print("   ", b)
    print("rule breaks:", fails)
