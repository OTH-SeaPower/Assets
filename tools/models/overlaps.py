"""Finds faces of a radar's models that lie in the same place and look the same way: the game can't tell which is in front, so they flicker.

    python tools/models/overlaps.py              lists what is new since overlaps_accepted.json; exit code 1 if any of it is less than 1 cm apart
    python tools/models/overlaps.py --all        lists all of it
    python tools/models/overlaps.py --accept     writes the list anew. Then say in "why" why each new entry may stay: the test fails without it

rothr.py and container.py look for overlaps too, after they have written their files. The limits are estimates: how exactly the game
tells depths apart isn't known. What is in front of what, and whether a player can see it, isn't looked at: that is what the list is for.
"""
import collections, json, math, os, sys
from common import FAR, Site, add, cross, mul, sub, unit

ACCEPTED = os.path.join(os.path.dirname(os.path.abspath(__file__)), "overlaps_accepted.json")
FAILS, WARNS = .0095, .0295      # metres apart. Just under 1 and 3 cm, so that a gap of exactly that much is on the same side on every computer
SMALLEST = .001                  # m2 that two faces share; less doesn't count
SAME_WAY = math.cos(math.radians(.5))
SQUARE = 8.0                     # metres: only faces in the same square of their plane are compared

dot = lambda a, b: a[0] * b[0] + a[1] * b[1] + a[2] * b[2]
Overlap = collections.namedtuple("Overlap", "a b area gap at")      # a and b: which of the faces; at: the middle of what they share

def shared(p, q):
    """The area two convex shapes share, and its middle. Both flat, their corners counter-clockwise."""
    for (ax, ay), (bx, by) in zip(q, q[1:] + q[:1]):
        side = [(bx - ax) * (y - ay) - (by - ay) * (x - ax) for x, y in p]
        out = []
        for i in range(len(p)):
            j = (i + 1) % len(p)
            if side[i] >= 0: out.append(p[i])
            if (side[i] >= 0) != (side[j] >= 0):
                t = side[i] / (side[i] - side[j])
                out.append((p[i][0] + t * (p[j][0] - p[i][0]), p[i][1] + t * (p[j][1] - p[i][1])))
        p = out
        if len(p) < 3: return 0, None
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1])) / 2
    return area, (sum(x for x, _ in p) / len(p), sum(y for _, y in p) / len(p))

def find(faces, gap=WARNS):
    """faces: (corners, direction) of each. All pairs that look the same way, less than `gap` apart, and share some area."""
    ways = collections.defaultdict(list)
    for i, (_, n) in enumerate(faces): ways[tuple(round(c * 50) for c in n)].append(i)
    found, seen = [], set()
    for way, members in ways.items():
        n = faces[members[0]][1]
        u = unit(cross(n, (0, 1, 0) if abs(n[1]) < .9 else (1, 0, 0))); v = cross(n, u)
        squares, flat = collections.defaultdict(list), {}
        for i in (i for a in (-1, 0, 1) for b in (-1, 0, 1) for c in (-1, 0, 1) for i in ways.get((way[0] + a, way[1] + b, way[2] + c), ())):
            corners = [(dot(p, u), dot(p, v)) for p in faces[i][0]]
            xs, ys, up = [c[0] for c in corners], [c[1] for c in corners], [dot(p, n) for p in faces[i][0]]
            flat[i] = corners, min(xs), max(xs), min(ys), max(ys), min(up), max(up)
            for x in range(int(min(xs) // SQUARE), int(max(xs) // SQUARE) + 1):
                for y in range(int(min(ys) // SQUARE), int(max(ys) // SQUARE) + 1): squares[x, y].append(i)
        for near in squares.values():
            near.sort(key=lambda i: flat[i][5])
            for k, i in enumerate(near):
                p, x0, x1, y0, y1, _, top = flat[i]
                for j in near[k + 1:]:
                    q, x2, x3, y2, y3, low, _ = flat[j]
                    if low > top + gap: break
                    if x0 >= x3 or x2 >= x1 or y0 >= y3 or y2 >= y1: continue
                    pair = min(i, j), max(i, j)
                    if pair in seen: continue
                    seen.add(pair)
                    if dot(faces[i][1], faces[j][1]) < SAME_WAY: continue
                    area, middle = shared(p, q)
                    if area < SMALLEST: continue
                    foot = add(mul(u, middle[0]), mul(v, middle[1]))
                    a, b = (dot(sub(faces[f][0][0], foot), faces[f][1]) / dot(n, faces[f][1]) for f in (i, j))      # how high each is there
                    if abs(a - b) <= gap: found.append(Overlap(*pair, area, abs(a - b), add(foot, mul(n, a))))
    return found

def shown(site, far):
    """The parts that the game shows at the same time."""
    states = {"near": lambda p: not p.endswith(("_d", FAR)), "wreck": lambda p: p.endswith("_d")}
    if far: states.update({"far": lambda p: p.endswith(FAR) and not p.endswith("_d" + FAR), "wreck far": lambda p: p.endswith("_d" + FAR)})
    return {state: [p for p in site.faces if fits(p)] for state, fits in states.items()}

def groups(site, far=False):
    """The overlaps of a site by when they are seen, how far apart they are and what made the two faces: the entries of the accepted list."""
    entries = {}
    for state, parts in shown(site, far).items():
        faces = [(points, normal) for p in parts for points, normal, _ in site.faces[p]]
        made = [f"{p}: {by}" for p in parts for by in site.made[p]]
        for o in find(faces):
            pair = sorted((made[o.a], made[o.b]))
            if state.endswith("far") and all(m.startswith("site") for m in pair): continue      # the same faces as from near
            key = state, "under 1 cm" if o.gap < FAILS else "1 to 3 cm", *pair
            e = entries.setdefault(key, dict(pairs=0, area=0, largest=o))
            e["pairs"] += 1; e["area"] += o.area
            if o.area > e["largest"].area: e["largest"] = o
    return entries

def accepted():
    with open(ACCEPTED, encoding="utf-8") as f: return json.load(f)

def key_of(entry): return entry["seen"], entry["apart"], *entry["faces"]

def new(entries, known):
    """Those of `entries` that aren't in the list, or are more or larger than there."""
    known = {key_of(k): k for k in known}
    return {key: e for key, e in entries.items()
            if key not in known or e["pairs"] > known[key]["pairs"] or e["area"] > known[key]["area"] * 1.01 + .01}

def report(name, entries):
    """Says what overlaps where, in metres from the script's middle. Returns how many entries are too close."""
    for (state, apart, a, b), e in sorted(entries.items(), key=lambda e: (e[0][1] != "under 1 cm", -e[1]["area"])):
        o = e["largest"]
        print(f"{'OVERLAP' if apart == 'under 1 cm' else 'warning'} {name}, {state}: {a} / {b}: {e['pairs']} pairs, {e['area']:.2f} m2; "
              f"the largest {o.gap * 1000:.0f} mm apart at x {o.at[0]:.2f}, y {o.at[1]:.2f}, z {o.at[2]:.2f}")
    return sum(key[1] == "under 1 cm" for key in entries)

def sites():
    """Every site, freshly built, without writing anything: its name, itself, and whether it has a version for afar."""
    import container, rothr
    for radar in (rothr, container):
        for half, make in (("tx", radar.transmitter), ("rx", radar.receiver)): yield f"{radar.RADAR['name']}_{half}", make()[0], bool(radar.RADAR["lod"])

def main(options):
    bad, known, lists = 0, accepted() if os.path.exists(ACCEPTED) else {}, {}
    for name, site, far in sites():
        entries, before = groups(site, far), known.get(name, [])
        if "--accept" in options:
            why = {key_of(k): k["why"] for k in before}
            lists[name] = [dict(seen=key[0], apart=key[1], faces=list(key[2:]), pairs=e["pairs"], area=math.ceil(e["area"] * 100) / 100, why=why.get(key, ""))
                           for key, e in sorted(entries.items())]
        else: bad += report(name, entries if "--all" in options else new(entries, before))
    if lists:
        with open(ACCEPTED, "w", encoding="utf-8", newline="\n") as f: f.write(json.dumps(lists, indent=1, ensure_ascii=False) + "\n")
    elif "--all" not in options: print(f"{bad} new overlaps less than 1 cm apart" if bad else "No new overlaps less than 1 cm apart")
    return 1 if bad and "--all" not in options else 0

if __name__ == "__main__": sys.exit(main(sys.argv[1:]))
