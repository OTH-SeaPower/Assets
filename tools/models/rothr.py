"""Builds both sites of the AN/TPS-71 ROTHR, in mod/assets/oth/rothr, and their unit files in mod/land_units.

Laid out after the aerial photos in docs/Raytheon ROTHR data sheet (2004).pdf, with the sizes the Navy gave in the Federal
Register of 25 May 1994 and 24 July 1995: 34 towers of 71 to 125 ft with 34 poles, and pairs of 19 ft poles. The spacing of
the transmitter's towers and the sizes of the buildings are estimates from the photos.

Facing where the radar looks (+z), +x is to the right in the game. Blender mirrors an .obj; view_in_blender.py turns it back.
Transmitter, from the photo "Transmit Site" on page 4 of the data sheet: the short array, for high frequencies, is to the right of
the tall one. The building and the shelters are behind the tall one, the shelters on the side of the short one.
Slabs, connecting pipes and `shapes` (the boxes that get hit) are placed by hand: move them along with what they belong to.
"""
import math, random
from common import FT, GROUND, UNIT, Site as Shapes, add, build, building, cross, mix, mul, pole, shelter, sub, unit

PAIRS, PAIR_STEP = 93, 2580 / 372   # a quarter of the real 372 pairs: a campaign keeps its land units only 740 m apart

RADAR = dict(name="rothr", unit="usa_radar_tps-71_", tag="AN/TPS-71 (ROTHR)", tacview="AN/TPS-71", nation="US", lod=None,
             areas=dict(Frontal=1110, Side=1297, Bottom=1653), volume=2924)

class Site(Shapes):
    material = "rothr"
    cells = ["steel", "white", "green", "concrete", "brick", "roof", "asphalt", "soil",
             "tan", "pipe", "dark", "burnt", "scorched", "gravel", "vent", "wire"]

    def write(self, path, dx, dz):
        """Every corner of every face by itself. common.py's way makes smaller files; this one stays so that the ROTHR's don't change."""
        self.number()
        with open(path, "w", newline="\n") as f:
            f.write(f"# Made by rothr.py\nmtllib {self.material}.mtl\nusemtl {self.material}\n")
            for part, faces in self.faces.items():
                f.write(f"o {part}\n")
                for points, normal, uvs in faces:
                    for p in points: f.write("v %.6f %.6f %.6f\n" % ((p[0] - dx) / UNIT, p[1] / UNIT, (p[2] - dz) / UNIT))
                    f.write("vn %.4f %.4f %.4f\n" % tuple(round(c, 4) + 0.0 for c in normal))      # + 0.0: no -0.0000, which differs between computers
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

def slab(s, x0, x1, z0, z1, cell, tile, rng, burns, top=GROUND):
    """Ground, and its wreck with burn marks."""
    for part in ("site", "site_d"):
        s.box(part, (x0 + x1) / 2, -2, (z0 + z1) / 2, x1 - x0, 2 + top, z1 - z0, cell, tile=60, lid=False)   # its sides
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
        for x, z, w, d in ((-95, -39, .6, 14), (-40, -39.4, .6, 13.2), (14.85, -32.5, 110.3, .6), (69.5, -22.725, .6, 18.95)): s.box(part, x, GROUND, z, w, .56, d, "pipe", tile=26)
    slab_z = -52
    for i in range(14): shelter(s, rng, -67.5 + i * 3.4, slab_z)
    building(s, rng, -93, -60, 24, 6, 25, "white", 4, 2)
    for i in range(3): shelter(s, rng, -60 + i * 5, -72, cell="pipe" if i == 1 else "green")
    shapes = {"building": (-93, -60, 24, 6.5, 25), "shelters": (-45.4, slab_z, 46.7, 3.2, 7),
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

if __name__ == "__main__": build(RADAR, Site, transmitter, receiver)
