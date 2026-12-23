"""Builds both ROTHR sites as .obj models with one shared texture, in mods/rothr/rothr. Run by make_units.py.

Laid out after the aerial photos in docs/Raytheon ROTHR data sheet (2004).pdf, with the sizes the Navy gave in the Federal
Register of 25 May 1994 and 24 July 1995: 34 towers of 71 to 125 ft with 34 poles, and pairs of 19 ft poles. The spacing of
the transmitter's towers and the sizes of the buildings are estimates from the photos.

Everything here is in metres, x across the site, y up, z the way the radar looks. An object "name_d" is the wreck of "name".
The game levels the ground around a unit's origin, so each site is centred on it.
"""
import math, os, random, struct, zlib

UNIT = 67.2                      # metres in one unit of the game
FT = 0.3048
PAIRS, PAIR_STEP = 93, 2580 / 372   # a quarter of the real 372 pairs: a campaign keeps its land units only 740 m apart
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "mods", "rothr", "rothr")

# ---- Texture: 4 x 4 cells of 256 pixels

CELLS = ["steel", "white", "green", "concrete", "brick", "roof", "asphalt", "soil",
         "tan", "pipe", "dark", "burnt", "scorched", "gravel", "vent", "wire"]
CELL, GRID = 256, 4
BASE = {"steel": (150, 154, 156), "white": (205, 205, 200), "green": (58, 78, 52), "concrete": (150, 147, 140), "brick": (122, 76, 62),
        "roof": (196, 194, 188), "asphalt": (92, 92, 92), "soil": (118, 96, 70), "tan": (172, 154, 124), "pipe": (164, 178, 184),
        "dark": (34, 36, 38), "burnt": (38, 34, 31), "scorched": (62, 53, 44), "gravel": (142, 134, 120), "vent": (120, 124, 124), "wire": (92, 96, 100)}
ROUGH = {"soil": 46, "scorched": 40, "gravel": 34, "asphalt": 16, "concrete": 18, "burnt": 34, "roof": 12, "brick": 10}

def texture():
    rng = random.Random(1)
    n = 64
    noise = [[rng.random() for _ in range(n)] for _ in range(n)]
    def smooth(x, y, step):        # tiles across a cell
        k = CELL // step
        fx, fy = x / step, y / step
        i, j = int(fx), int(fy)
        a, b = fx - i, fy - j
        p = lambda u, v: noise[v % k % n][u % k % n]
        return (p(i, j) * (1 - a) + p(i + 1, j) * a) * (1 - b) + (p(i, j + 1) * (1 - a) + p(i + 1, j + 1) * a) * b
    rows = [bytearray(CELL * GRID * 3) for _ in range(CELL * GRID)]
    for c, name in enumerate(CELLS):
        cx, cy, r = c % GRID * CELL, c // GRID * CELL, ROUGH.get(name, 7)
        for y in range(CELL):
            row, coarse = rows[cy + y], [smooth(x, y, 32) for x in range(0, CELL, 4)]
            for x in range(CELL):
                d = (coarse[x // 4] - .5) * r * .55 + (rng.random() - .5) * r
                if name in ("green", "tan", "white"): d += (10 if x % 16 < 8 else -10) if name != "white" else (4 if x % 32 < 30 else -22)
                elif name == "brick" and (y % 16 < 2 or (x + (y // 16 % 2) * 16) % 32 < 2): d += 34
                elif name == "soil" and (x % 64 < 1 or y % 64 < 1): d += 26      # the wire mesh of the ground screen
                elif name == "vent" and y % 16 < 7: d -= 46
                elif name == "wall" and 88 < x < 168 and 70 < y < 166: d -= 0 if x in (127, 128) or y < 74 or y > 162 else 125      # a window
                elif name in ("concrete", "roof") and (x % 128 < 2 or y % 128 < 2): d -= 26
                i = (cx + x) * 3
                for k in range(3): row[i + k] = max(0, min(255, int(BASE[name][k] + d)))
    return rows

def png(path, rows, width, channels):
    def chunk(kind, data): return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, len(rows), 8, {3: 2, 4: 6}[channels], 0, 0, 0))
                + chunk(b"IDAT", zlib.compress(b"".join(b"\0" + bytes(r) for r in rows), 9)) + chunk(b"IEND", b""))

# ---- Geometry

sub = lambda a, b: (a[0] - b[0], a[1] - b[1], a[2] - b[2])
add = lambda a, b: (a[0] + b[0], a[1] + b[1], a[2] + b[2])
mul = lambda a, k: (a[0] * k, a[1] * k, a[2] * k)
cross = lambda a, b: (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
length = lambda a: math.sqrt(a[0] ** 2 + a[1] ** 2 + a[2] ** 2)
unit = lambda a: mul(a, 1 / length(a))
mix = lambda a, b, t: add(a, mul(sub(b, a), t))

def mtl(folder, name):
    """For Blender and the like. The game skips the lines about it in the .obj and goes by the .ini."""
    with open(os.path.join(folder, name + ".mtl"), "w", newline="\n") as f: f.write(f"newmtl {name}\nKd 1 1 1\nKs 0 0 0\nmap_Kd {name}.png\n")

class Site:
    material = "rothr"

    def __init__(self):
        self.faces, self.move = {}, None

    def face(self, part, points, cell, uvs):
        """Corners in the order that puts the front on the side of cross(b - a, c - a)."""
        if self.move: points = [self.move(p) for p in points]
        normal = cross(sub(points[1], points[0]), sub(points[2], points[0]))
        if length(normal) < 1e-9: return
        c, pad = CELLS.index(cell), 6 / CELL
        at = lambda t: pad + t * (1 - 2 * pad)
        uvs = [((c % GRID + at(u)) / GRID, 1 - (c // GRID + 1 - at(v)) / GRID) for u, v in uvs]
        self.faces.setdefault(part, []).append((points, unit(normal), uvs))

    def panel(self, part, corner, u, v, cell, tile):
        """A flat rectangle, cut into tiles so its texture repeats."""
        lu, lv = length(u), length(v)
        nu, nv = max(1, math.ceil(lu / tile - .25)), max(1, math.ceil(lv / tile - .25))
        for i in range(nu):
            for j in range(nv):
                p = lambda a, b: add(corner, add(mul(u, a / nu), mul(v, b / nv)))
                self.face(part, [p(i, j), p(i + 1, j), p(i + 1, j + 1), p(i, j + 1)], cell,
                          [(0, 0), (min(1, lu / nu / tile), 0), (min(1, lu / nu / tile), min(1, lv / nv / tile)), (0, min(1, lv / nv / tile))])

    def box(self, part, x, y, z, w, h, d, side, top=None, tile=6.0):
        """Centred on x and z, standing on y. No underside."""
        x0, x1, z0, z1 = x - w / 2, x + w / 2, z - d / 2, z + d / 2
        up = (0, h, 0)
        self.panel(part, (x1, y, z1), (0, 0, -d), up, side, tile)
        self.panel(part, (x0, y, z0), (0, 0, d), up, side, tile)
        self.panel(part, (x0, y, z1), (w, 0, 0), up, side, tile)
        self.panel(part, (x1, y, z0), (-w, 0, 0), up, side, tile)
        self.panel(part, (x0, y + h, z1), (w, 0, 0), (0, 0, -d), top or side, tile)

    def tube(self, part, a, b, ra, rb=None, sides=3, cell="steel", cap=False):
        rb = ra if rb is None else rb
        w = unit(sub(b, a))
        u = unit(cross(w, (0, 1, 0) if abs(w[1]) < .9 else (1, 0, 0)))
        v = cross(w, u)
        ring = lambda c, r: [add(c, add(mul(u, r * math.cos(t)), mul(v, r * math.sin(t)))) for t in (2 * math.pi * k / sides for k in range(sides))]
        p, q = ring(a, ra), ring(b, rb)
        for k in range(sides):
            n = (k + 1) % sides
            self.face(part, [p[k], p[n], q[n], q[k]], cell, [(.4, .1), (.6, .1), (.6, .9), (.4, .9)])
        if cap: self.face(part, q, cell, [(.5 + .1 * math.cos(2 * math.pi * k / sides), .5 + .1 * math.sin(2 * math.pi * k / sides)) for k in range(sides)])

    def lattice(self, part, base, height, y0=0.0, cell="steel"):
        """A three-legged lattice tower, 1 m wide."""
        legs = [(math.cos(t) * .58, math.sin(t) * .58) for t in (math.pi / 2, math.pi * 7 / 6, math.pi * 11 / 6)]
        at = lambda leg, y: (base[0] + legs[leg % 3][0], base[1] + y, base[2] + legs[leg % 3][1])
        for leg in range(3): self.tube(part, at(leg, y0), at(leg, height), .085, cell=cell)
        steps = max(1, round((height - y0) / 1.9))
        ys = [y0 + (height - y0) * k / steps for k in range(steps + 1)]
        for k in range(steps):
            for leg in range(3): self.tube(part, at(leg + k % 2, ys[k]), at(leg + 1 - k % 2, ys[k + 1]), .045, cell=cell)

    def fallen(self, x, z, y, lean, turn):
        """From here on, things lean over by `lean` around a point on the ground, towards `turn`."""
        c, s, ct, st = math.cos(lean), math.sin(lean), math.cos(turn), math.sin(turn)
        def move(p):
            px, py, pz = p[0] - x, p[1] - y, p[2] - z
            a, b = px * ct + pz * st, -px * st + pz * ct    # a: along the fall
            a, py = a * c + py * s, -a * s + py * c
            return (a * ct - b * st + x, max(py, -.3) + y, a * st + b * ct + z)
        self.move = move

    def bounds(self):
        ps = [p for faces in self.faces.values() for f in faces for p in f[0]]
        return [(min(p[k] for p in ps), max(p[k] for p in ps)) for k in range(3)]

    def write(self, path, dx, dz):
        with open(path, "w", newline="\n") as f:
            f.write(f"# Made by make_models.py\nmtllib {self.material}.mtl\nusemtl {self.material}\n")
            n = 0
            for part, faces in self.faces.items():
                f.write(f"o {part}\n")
                for points, normal, uvs in faces:
                    for p in points: f.write("v %.6f %.6f %.6f\n" % ((p[0] - dx) / UNIT, p[1] / UNIT, (p[2] - dz) / UNIT))
                    f.write("vn %.4f %.4f %.4f\n" % normal)
                    for t in uvs: f.write("vt %.5f %.5f\n" % t)
                for i, (points, _, _) in enumerate(faces):
                    k = self._first[part][i]
                    f.write("f " + " ".join(f"{k[0] + j}/{k[0] + j}/{k[1]}" for j in range(len(points))) + "\n")

    def number(self):
        self._first, v, n = {}, 1, 1
        for part, faces in self.faces.items():
            self._first[part] = []
            for points, _, _ in faces:
                self._first[part].append((v, n)); v += len(points); n += 1

GROUND = .25                     # top of the slabs above the levelled terrain; they reach 2 m down

def slab(s, x0, x1, z0, z1, cell, tile, rng, burns, top=GROUND):
    """Ground, and its wreck with burn marks."""
    for part in ("site", "site_d"):
        s.box(part, (x0 + x1) / 2, -2, (z0 + z1) / 2, x1 - x0, 2 + top - .02, z1 - z0, cell, "dark", 60)   # its sides
        nx, nz = max(1, round((x1 - x0) / tile)), max(1, round((z1 - z0) / tile))
        for i in range(nx):
            for j in range(nz):
                s.panel(part, (x0 + (x1 - x0) * i / nx, top, z0 + (z1 - z0) * (j + 1) / nz), ((x1 - x0) / nx, 0, 0), (0, 0, -(z1 - z0) / nz),
                        cell, max((x1 - x0) / nx, (z1 - z0) / nz))
    for i in range(burns):
        r = min(rng.uniform(4, 11), (z1 - z0) * .3)
        x, z = rng.uniform(x0 + r * 1.3, x1 - r * 1.3), rng.uniform(z0 + r * 1.3, z1 - r * 1.3)
        wobble = [rng.uniform(.75, 1.25) for _ in range(14)]
        for size, y, burn in ((1, .04, "scorched"), (.5, .08, "burnt")):
            edge = [(x + r * size * wobble[k] * math.cos(-2 * math.pi * k / 14), top + y + i * .002, z + r * size * wobble[k] * math.sin(-2 * math.pi * k / 14)) for k in range(14)]
            for k in range(14): s.face("site_d", [(x, top + y + i * .002, z), edge[k], edge[(k + 1) % 14]], burn, [(.5, .5), (.2, .9), (.8, .9)])

def building(s, rng, x, z, w, h, d, wall, vents, doors, pitched=False, roof="white"):
    p, y = "site", GROUND
    if pitched:
        s.box(p, x, y, z, w, h, d, wall, "dark")
        rise, o = d * .16, .5
        for side in (1, -1):
            a, b = (x - side * (w / 2 + o), y + h - .15, z + side * (d / 2 + o)), (x + side * (w / 2 + o), y + h - .15, z + side * (d / 2 + o))
            s.panel(p, a, sub(b, a), (0, rise, -side * (d / 2 + o)), roof, 8)
            g = x + side * w / 2
            s.face(p, [(g, y + h, z + side * d / 2), (g, y + h, z - side * d / 2), (g, y + h + rise * .97, z)], wall, [(0, 0), (1, 0), (.5, .3)])
    else:
        s.box(p, x, y, z, w, h, d, wall, "roof")
        for a, b, c, e in ((x, z + d / 2, w + .5, .5), (x, z - d / 2, w + .5, .5), (x + w / 2, z, .5, d), (x - w / 2, z, .5, d)):
            s.box(p, a, y + h - .3, b, c, .9, e, "concrete")
        for i in range(vents):
            s.box(p, x + (rng.random() - .5) * w * .7, y + h, z + (rng.random() - .5) * d * .7, 2.4, 1.5, 1.8, "vent", tile=2.4)
    for i in range(doors):
        s.panel(p, (x - w / 2 + (i + .5) * w / doors - 1.1, y, z + d / 2 + .06), (2.2, 0, 0), (0, 2.6, 0), "dark", 4)
    # The wreck: what is left of the walls, around rubble.
    p = "site_d"
    for ax, az, ux, uz, n in ((x - w / 2, z + d / 2, 1, 0, w), (x - w / 2, z - d / 2, 1, 0, w), (x - w / 2, z - d / 2, 0, 1, d), (x + w / 2, z - d / 2, 0, 1, d)):
        parts = max(3, round(n / 4))
        for i in range(parts):
            t = (i + .5) * n / parts
            s.box(p, ax + ux * t, y, az + uz * t, n / parts if ux else .4, h * rng.choice((.12, .2, .35, .5, .8)), n / parts if uz else .4, rng.choice((wall, "burnt")), "burnt")
    s.box(p, x, y, z, w * .92, .5, d * .92, "burnt", "scorched")
    for i in range(int(w * d / 30)):
        k = .8 + rng.random() * 2.2
        s.fallen(x, z, y, 0, rng.random() * 6.28)
        s.box(p, x + (rng.random() - .5) * min(w, d) * .8, y + .2, z + (rng.random() - .5) * min(w, d) * .8, k * 1.6, k * .5, k, rng.choice(("concrete", "burnt", "burnt", wall)))
    s.move = None

def shelter(s, rng, x, z, w=2.5, d=6.1, cell="green"):
    """A 20-foot equipment shelter on blocks, with its air conditioner at one end."""
    y, h = GROUND, 2.5
    for part in ("site", "site_d"):
        hit = part == "site_d" and rng.random() < .7
        if hit: s.fallen(x, z, y, rng.uniform(-.12, .12), rng.random() * 6.28)
        paint = "burnt" if hit else cell
        s.box(part, x, y, z, w * .8, .35, d * .9, "dark")
        s.box(part, x, y + .35, z, w, h * (rng.uniform(.5, .9) if hit else 1), d, paint, paint, 4)
        if not hit: s.box(part, x, y + 1.2, z - d / 2 - .4, 1.5, 1.2, .8, "vent", tile=1.6)
        s.move = None

def pole(s, part, x, z, height, r, cell, y=GROUND):
    s.tube(part, (x, y, z), (x, y + height, z), r, r * .7, 5, cell, cap=True)

# ---- The transmitter: two arrays end to end, a tall one for low frequencies and a short one for high

def transmitter():
    s, rng = Site(), random.Random(71)
    count, front = 17, 40.0      # towers in each array; both rows of poles stand at z = front
    low = dict(x=-72.0, step=12.5, tower=125 * FT, pole=11.0, back=front - 48)
    high = dict(x=108.0, step=7.5, tower=71 * FT, pole=8.0, back=front - 28)
    slab(s, -190, 182, -34, 50, "soil", 14, rng, 26)
    slab(s, -128, -2, -80, -34, "gravel", 14, rng, 6, GROUND - .03)
    for a in (low, high):
        xs = [a["x"] + (i - (count - 1) / 2) * a["step"] for i in range(count)]
        top, z0, tall, small = a["tower"], a["back"], a["tower"] * .985, a["pole"]
        p = "antennas"
        for x in xs:
            for part in (p, p + "_d"):
                s.box(part, x, 0, z0, 2, GROUND + .4, 2, "concrete")
                s.box(part, x, 0, front, 1.1, GROUND + .3, 1.1, "concrete")
            s.lattice(p, (x, GROUND, z0), top)
            pole(s, p, x, front, small, .17, "white")
            for k in (1, .62): s.tube(p, (x, GROUND + top * k, z0), (x, 0, z0 - top * .62), .045, cell="wire")
        for x, out in ((xs[0], -1), (xs[-1], 1)):       # the ends are held sideways too
            for k in (1, .62): s.tube(p, (x, GROUND + top * k, z0), (x + out * top * .5, 0, z0 - top * .1), .045, cell="wire")
            s.tube(p, (x, GROUND + small, front), (x + out * small * .8, 0, front), .04, cell="wire")
        s.tube(p, (xs[0], tall, z0), (xs[-1], tall, z0), .05, cell="wire")
        s.tube(p, (xs[0], small, front), (xs[-1], small, front), .045, cell="wire")
        for x in (m + a["step"] / 2 for m in xs[:-1]):  # sixteen curtains, each a log-periodic antenna looking along z
            hi, lo = (x, tall, z0), (x, small, front)
            sag = lambda t: add(mix(hi, lo, t), (0, -2.2 * math.sin(math.pi * t) * top / 38, 0))
            for i in range(6): s.tube(p, sag(i / 6), sag((i + 1) / 6), .045, cell="wire")
            for y in (2.4, 2.9): s.tube(p, (x, y, z0 + 1.5), (x, y, front - 1), .04, cell="wire")
            t, gap = .04, .15
            while t < .98:
                y = sag(t)
                s.tube(p, (x, 2.4, y[2]), y, .035, cell="wire")
                t, gap = t + gap, gap * .84
                if gap < .03: break
            for part in ("site", "site_d"): s.box(part, x, GROUND, (z0 - 26 + z0) / 2 + 1, .35, .35, 26, "pipe", tile=26)
        for part in ("site", "site_d"): s.box(part, (xs[0] + xs[-1]) / 2, GROUND, z0 - 25, xs[-1] - xs[0], .5, .5, "pipe", tile=26)
        # The wreck: towers down or snapped, a few left standing, no wires in the air.
        p = "antennas_d"
        for i, x in enumerate(xs):
            fate, turn = rng.random(), rng.uniform(.2, 2.9) * rng.choice((1, -1))
            if fate < .5:
                s.fallen(x, z0, GROUND, math.radians(rng.uniform(84, 88)), turn)
                s.lattice(p, (x, GROUND, z0), top)
                s.move = None
            elif fate < .85:
                cut = top * rng.uniform(.25, .6)
                s.lattice(p, (x, GROUND, z0), cut)
                s.fallen(x, z0, GROUND, math.radians(rng.uniform(80, 86)), turn)
                s.lattice(p, (x, GROUND, z0), top - cut)
                s.move = None
            else: s.lattice(p, (x, GROUND, z0), top)
            if rng.random() < .6: s.fallen(x, front, GROUND, math.radians(rng.uniform(70, 88)), rng.random() * 6.28)
            pole(s, p, x, front, small, .17, rng.choice(("white", "burnt")))
            s.move = None
    # The feed lines run from the transmitters, one shelter to each pair of antennas, beside the building.
    for part in ("site", "site_d"):
        for x, z, w, d in ((-95, -39, .6, 14), (-40, -39, .6, 14), (15, -32.5, 110, .6), (69.5, -23, .6, 19.5)): s.box(part, x, GROUND, z, w, .5, d, "pipe", tile=26)
    slab_z = -52
    for i in range(14): shelter(s, rng, -104 + i * 3.4, slab_z)
    building(s, rng, -34, -60, 24, 6, 25, "white", 4, 2)
    for i in range(3): shelter(s, rng, -112 + i * 5, -72, cell="pipe" if i == 1 else "green")
    shapes = {"building": (-34, -60, 24, 6.5, 25), "shelters": (-81.9, slab_z, 46.7, 3.2, 7),
              "array": (low["x"], low["back"], 16 * low["step"] + 2, low["tower"], 3), "array_2": (high["x"], high["back"], 16 * high["step"] + 2, high["tower"], 3)}
    return s, shapes

# ---- The receiver: one long line of pole pairs, each pair with a receiver of its own

def receiver():
    s, rng = Site(), random.Random(72)
    row, half = 30.0, (PAIRS - 1) * PAIR_STEP / 2
    slab(s, -half - 6, half + 6, row - 8, row + 8, "soil", 16, rng, 24)
    slab(s, -80, 84, -52, 14, "asphalt", 16, rng, 9, GROUND - .03)
    for part in ("site", "site_d"): s.box(part, 0, GROUND + .55, row, 2 * half + 4, .3, .45, "pipe", tile=26)
    for i in range(PAIRS):
        x = -half + i * PAIR_STEP
        for part in ("antennas", "antennas_d"):
            s.box(part, x, GROUND, row, .4, .3, 4.6, "steel", tile=4)
            for z in (row - 2.1, row + 2.1):
                s.box(part, x, 0, z, .9, GROUND + .4, .9, "concrete", tile=4)
                if part == "antennas_d" and rng.random() < .62:
                    s.fallen(x, z, GROUND + .3, math.radians(rng.uniform(25, 88)), rng.random() * 6.28)
                    pole(s, part, x, z, 19 * FT, .12, rng.choice(("steel", "burnt")), GROUND + .3)
                    s.move = None
                else: pole(s, part, x, z, 19 * FT, .12, "steel", GROUND + .3)
    for x in (-half * .66, 0, half * .66): shelter(s, rng, x, row - 5.8, 4, 2.6)
    building(s, rng, -38, -30, 46, 6.5, 30, "brick", 7, 3)
    building(s, rng, 60, -38, 36, 4.5, 14, "tan", 0, 3, pitched=True)
    for i in range(17): shelter(s, rng, -70 + i % 9 * 6.5, 7 if i < 9 else -3, cell="white" if i in (3, 12) else "green")
    # Its tracks went to the operations centre by satellite: a dish beside the building.
    x, z = 14, -34
    s.box("site", x, GROUND, z, 3, 1.2, 3, "concrete")
    s.box("site_d", x, GROUND, z, 3, 1.2, 3, "concrete")
    s.tube("site", (x, 1.2, z), (x, 4.4, z), .5, .35, 6, "white")
    hub, look = (x, 5.2, z), unit((-.35, .75, -.55))
    u = unit(cross(look, (0, 1, 0))); v = cross(look, u)
    ring = lambda r, up: [add(add(hub, mul(look, up)), add(mul(u, r * math.cos(t)), mul(v, r * math.sin(t)))) for t in (2 * math.pi * k / 14 for k in range(14))]
    rings = [ring(.3, 0), ring(1.6, .35), ring(3, 1.2)]
    for a, b in zip(rings, rings[1:]):
        for k in range(14):
            q = [a[k], a[(k + 1) % 14], b[(k + 1) % 14], b[k]]
            s.face("site", q, "white", [(.2, .2), (.8, .2), (.8, .8), (.2, .8)])
            q = [sub(c, mul(look, .04)) for c in q]          # its back, 4 cm behind
            s.face("site", q[::-1], "white", [(.2, .2), (.8, .2), (.8, .8), (.2, .8)])
    s.tube("site", add(hub, mul(look, .2)), add(hub, mul(look, 2.4)), .08, cell="steel")
    shapes = {"building": (-38, -30, 46, 7, 30), "building_2": (60, -38, 36, 6, 14), "shelters": (-44, 2, 56, 3.2, 17), "array": (0, row, 2 * half + 1, 19 * FT + .5, 5)}
    return s, shapes

def build():
    """Writes the models and returns, per site, its size and boxes for the unit files, in units of the game."""
    os.makedirs(OUT, exist_ok=True)
    rows = texture()
    png(os.path.join(OUT, "rothr.png"), rows, CELL * GRID, 3)
    png(os.path.join(OUT, "rothr_spec.png"), [bytes((30, 30, 32, 70)) * 64] * 64, 64, 4)      # dull everywhere
    with open(os.path.join(OUT, "rothr_mat.ini"), "w", newline="\n") as f:
        f.write("[Shader]\nPath=Marmoset/Bumped Specular IBL\n\n[Textures]\n_MainTex=rothr/rothr.png\n_SpecTex=rothr/rothr_spec.png\n")
    mtl(OUT, "rothr")
    sites = {}
    for name, make in (("tx", transmitter), ("rx", receiver)):
        s, shapes = make()
        (x0, x1), (y0, y1), (z0, z1) = s.bounds()
        dx, dz = (x0 + x1) / 2, (z0 + z1) / 2
        s.number()
        s.write(os.path.join(OUT, f"rothr_{name}.obj"), dx, dz)
        boxes = {k: tuple(v / UNIT for v in (x - dx, GROUND + h / 2, z - dz, w, h, d)) for k, (x, z, w, h, d) in shapes.items()}
        sites[name] = dict(width=(x1 - x0) / UNIT, depth=(z1 - z0) / UNIT, boxes=boxes)
        print(f"rothr_{name}: {x1 - x0:.0f} x {z1 - z0:.0f} m, {y1:.1f} m tall;", ", ".join(f"{p} {sum(len(f[0]) - 2 for f in fs):,} triangles" for p, fs in s.faces.items()))
    return sites

if __name__ == "__main__": build()
