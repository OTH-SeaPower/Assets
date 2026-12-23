"""Builds both sites of the Russian 29B6 Container, in mods/rothr/container, and their unit files in mods/rothr/land_units.

MEASURED on satellite pictures (53.984 N 43.843 E and 53.883 N 43.993 E), to about 5 %:
  receiver: a triangle of three rows of masts, 7 m apart, 14 m towards the ends; walkway, roads, huts, the U-shaped main building
  transmitter: a star of three arms, one of them with two rows. A row has four groups of nine towers, 8, 24, 11 and 16 m apart from
  the middle outwards, and in front of each group's ends one more tower, with anchor blocks between those two
  directions: 95, 156, 216 and 276 degrees at both sites, which makes the published sector of 240 degrees around 186
PUBLISHED: 144 masts of 34 m in 1,300 m (radartutorial.eu, Wikipedia)
FROM PHOTOS: red and white bands, cross-arms on five levels, the lightning rods, the towers' proportions
ESTIMATED: heights of the towers (shadows give their proportions, the tallest is taken as 34 m), the wires, the backs of the buildings

A campaign keeps its land units only 740 m apart, so both are cut down in NUMBER, never in size: 63 of 144 masts in a row, 5 of 9 towers
in a group. z is the middle of the sector.
"""
import math, os, random
import make_models as m
import make_units
from make_models import GROUND, add, mix, pole, shelter, building

m.CELLS[:] = ["steel", "white", "green", "concrete", "red", "maroon", "asphalt", "soil",
              "wall", "pipe", "dark", "burnt", "scorched", "gravel", "vent", "wire"]
m.BASE.update(red=(176, 52, 44), maroon=(112, 40, 44), wall=(196, 204, 170), soil=(128, 104, 78), asphalt=(112, 108, 104))
m.ROUGH.update(red=10, maroon=9)

MASTS_END, MASTS_MID = 5, 53     # in a row: at 14 m on either end, at 7 m between them (real: about 14 and 116)
OUT = os.path.join(os.path.dirname(m.OUT), "container")
FAR = "_lod1"                    # what is shown past LOD_NM: posts for lattice masts, no cross-arms and hardly a wire
LOD_NM = 1.0
TOWERS = 5                       # in a group (real: 9)
BANDS = ((.4, "white"), (.6, "red"), (.8, "white"), (1, "red"))   # of a mast, from the ground up
GROUPS = ((8.1, 21), (24.3, 34), (11.3, 25), (15.8, 32))   # spacing and height, from the middle of the star outwards

class Site(m.Site):
    """Things can be built in a frame of their own: turned, and moved from the middle."""
    def __init__(self):
        super().__init__()
        self.frame = None

    def face(self, part, points, cell, uvs):
        if self.move: points = [self.move(p) for p in points]
        if self.frame:
            x0, z0, c, s = self.frame
            points = [(x0 + x * c + z * s, y, z0 - x * s + z * c) for x, y, z in points]
        keep, self.move = self.move, None
        super().face(part, points, cell, uvs)
        self.move = keep

    material = "container"

    def post(self, part, base, height, wide, full, y0=0.0):
        """A mast from afar: thinner than its lattice, which is mostly air."""
        cuts = [y0] + [share * full for share, _ in BANDS if y0 < share * full < height - .1] + [height]
        for lo, hi in zip(cuts, cuts[1:]):
            colour = next(c for share, c in BANDS if hi <= share * full + .01)
            self.tube(part, (base[0], base[1] + lo, base[2]), (base[0], base[1] + hi, base[2]), .15 + .05 * wide, cell=colour)

    def write(self, path, dx, dz):
        """As the ROTHR's, but corners and directions that come again are written once: these files are large."""
        with open(path, "w", newline="\n") as f:
            f.write(f"# Made by make_container.py\nmtllib {self.material}.mtl\nusemtl {self.material}\n")
            seen = {"v": {}, "vt": {}, "vn": {}}
            def number(kind, text):
                known = seen[kind]
                if text not in known:
                    known[text] = len(known) + 1
                    f.write(f"{kind} {text}\n")
                return known[text]
            for part, faces in self.faces.items():
                f.write(f"o {part}\n")
                for points, normal, uvs in faces:
                    n = number("vn", "%.3f %.3f %.3f" % normal)
                    corners = [f"{number('v', '%.5f %.5f %.5f' % ((p[0] - dx) / m.UNIT, p[1] / m.UNIT, (p[2] - dz) / m.UNIT))}/{number('vt', '%.4f %.4f' % t)}/{n}" for p, t in zip(points, uvs)]
                    f.write("f " + " ".join(corners) + "\n")

    def look(self, x, z, degrees):
        """From here on z points to `degrees`, clockwise from the middle of the sector, and 0, 0 is at x, z."""
        a = math.radians(degrees)
        self.frame = (x, z, math.cos(a), math.sin(a))

    def truss(self, part, base, height, wide, step, legs, full, y0=0.0, thick=.07):
        """A lattice mast in red and white. full: its height when whole; a broken piece goes from y0 to height."""
        self.post(part + FAR, base, height, wide, full, y0)
        r = wide / (2 * math.sin(math.pi / legs))
        turn = math.pi / legs
        at = lambda k, y: (base[0] + r * math.cos(turn + 2 * math.pi * k / legs), base[1] + y, base[2] + r * math.sin(turn + 2 * math.pi * k / legs))
        colour = lambda y: next(c for share, c in BANDS if y <= share * full + .01)
        cuts = [y0] + [share * full for share, _ in BANDS if y0 < share * full < height - .1] + [height]
        for lo, hi in zip(cuts, cuts[1:]):
            for k in range(legs): self.tube(part, at(k, lo), at(k, hi), thick, cell=colour(hi))
        n = max(1, round((height - y0) / step))
        for i in range(n):
            a, b = y0 + (height - y0) * i / n, y0 + (height - y0) * (i + 1) / n
            for k in range(legs): self.tube(part, at(k + i % 2, a), at(k + 1 - i % 2, b), thick * .55, cell=colour(b))

def road(s, a, b, wide, cell, top):
    """A strip from a to b, both (x, z) in the current frame."""
    dx, dz = b[0] - a[0], b[1] - a[1]
    l = math.hypot(dx, dz); nx, nz = dz / l * wide / 2, -dx / l * wide / 2
    for part in ("site", "site_d"):
        p = [(a[0] - nx, a[1] - nz), (a[0] + nx, a[1] + nz), (b[0] + nx, b[1] + nz), (b[0] - nx, b[1] - nz)]
        n = max(1, round(l / 12))
        for i in range(n):
            q = [mix((p[0][0], top, p[0][1]), (p[3][0], top, p[3][1]), i / n), mix((p[0][0], top, p[0][1]), (p[3][0], top, p[3][1]), (i + 1) / n),
                 mix((p[1][0], top, p[1][1]), (p[2][0], top, p[2][1]), (i + 1) / n), mix((p[1][0], top, p[1][1]), (p[2][0], top, p[2][1]), i / n)]
            s.face(part, q, cell, [(0, 0), (0, 1), (min(1, wide / 12), 1), (min(1, wide / 12), 0)])
        for k in range(4):
            (x0, z0), (x1, z1) = p[k], p[(k + 1) % 4]
            s.face(part, [(x1, -2, z1), (x0, -2, z0), (x0, top, z0), (x1, top, z1)], "dark", [(0, 0), (1, 0), (1, 1), (0, 1)])

def yard(s, x0, x1, z0, z1, cell, top): road(s, ((x0 + x1) / 2, z0), ((x0 + x1) / 2, z1), x1 - x0, cell, top)

def hut(s, x, z, w, d, h=3.0, wall="white"):
    for part in ("site", "site_d"):
        s.box(part, x, 0, z, w + 1.2, GROUND + .1, d + 1.2, "concrete")
        s.box(part, x, GROUND, z, w, h if part == "site" else h * .55, d, wall if part == "site" else "burnt", "concrete" if part == "site" else "scorched", 4)

def main_building(s, rng, x, z, long, side, deep, h):
    """The U-shaped house with the dark red roof; it opens towards z."""
    building(s, rng, x, z, long, h, deep, "wall", 0, 5, True, "maroon")
    keep = s.frame
    X, Z, c, sn = keep if keep else (0, 0, 1, 0)
    for k in (-1, 1):     # the wings stand crosswise: a frame of their own, a quarter turn on
        wx, wz = x + k * (long / 2 - deep / 2), z + deep / 2 + side / 2
        s.frame = (X + wx * c + wz * sn, Z - wx * sn + wz * c, -sn, c)
        building(s, rng, 0, 0, side, h, deep, "wall", 0, 3, True, "maroon")
        s.frame = keep

# ---- The receiver

def receiver():
    s, rng = Site(), random.Random(296)
    steps = [14.0] * MASTS_END + [7.0] * (MASTS_MID - 1) + [14.0] * MASTS_END
    row = sum(steps); inner = (row / 2 + 14) / math.sqrt(3)          # the rows nearly meet at the corners
    xs = [-row / 2 + sum(steps[:i]) for i in range(len(steps) + 1)]
    for n, (out, faces) in enumerate(((90, 1), (-30, 1), (-150, -1))):          # the third row looks inwards, over the other two
        a = math.radians(out)
        s.look(inner * math.sin(a), inner * math.cos(a), out if faces > 0 else out + 180)
        p, up = f"antennas_{n + 1}", .02 * n
        road(s, (-row / 2 - 3, 1.2), (row / 2 + 3, 1.2), 1.8, "concrete", GROUND + up)
        inside, outside = -faces, faces
        long = lambda z: math.sqrt(3) * (inner + (z if faces > 0 else -z))
        zi, zo = 26 * inside, 13 * outside
        road(s, (-long(zi) + 8, zi), (long(zi) - 8, zi), 6, "asphalt", GROUND + .02 + up)
        road(s, (-row / 2 - 8, zo), (row / 2 + 8, zo), 5, "soil", GROUND + .03 + up)
        for x in xs:
            for part in (p, p + "_d"): s.box(part, x, 0, 0, 1.9, GROUND + .35, 1.9, "concrete")
            base = (x, GROUND + .3, 0)
            def mast(part, y0, y1):
                s.truss(part, base, y1, 1.1, 3.1, 3, 34, y0)
                for y in (7.5, 14, 20.5, 27, 33.6):
                    if y0 < y <= y1: s.tube(part, (x - 2, base[1] + y, .1), (x + 2, base[1] + y, .1), .05, cell="steel")
            mast(p, 0, 34)
            s.tube(p, (x, base[1] + 34, 0), (x, base[1] + 38, 0), .035, .02, cell="steel")
            s.box(p, x + .1, base[1], -1.1, .8, 1.3, .6, "steel", tile=2)
            fate, turn = rng.random(), rng.random() * 6.28
            if fate < .45:
                s.fallen(x, 0, base[1], math.radians(rng.uniform(83, 88)), turn); mast(p + "_d", 0, 34); s.move = None
            elif fate < .8:
                cut = 34 * rng.uniform(.2, .6)
                mast(p + "_d", 0, cut)
                s.fallen(x, 0, base[1], math.radians(rng.uniform(78, 86)), turn); mast(p + "_d", cut, 34); s.move = None
            else: mast(p + "_d", 0, 34)
        for x in range(-2, 3):               # huts between the row and the paved road
            x = x * 98 + 3.5
            hut(s, x, 15 * inside, 2.6, 6, 2.6, "green")
            road(s, (x, 11.5 * inside), (x, 1.2), 1.2, "concrete", GROUND + .05 + up)
    s.look(18, -8, -30)
    yard(s, -46, 46, -36, 46, "asphalt", GROUND - .05)
    main_building(s, rng, 0, -8, 73, 30, 14, 10)
    building(s, rng, -24, -29, 29, 5, 11, "wall", 0, 2, True, "maroon")
    yard(s, -84, -52, -10, 30, "gravel", GROUND - .02)
    hut(s, -62, 18, 10, 13, 4.5); hut(s, -75, 14, 8, 9, 4); hut(s, -74, -3, 6, 5, 3, "steel")
    road(s, (-49, -34), (-49, 92), 5, "asphalt", GROUND)
    s.frame = None
    c, sn = math.cos(math.radians(-30)), math.sin(math.radians(-30))
    at = lambda x, z: (18 + x * c + z * sn, -8 - x * sn + z * c)
    shapes = {"building": (*at(0, -8), 73, 12, 14, -30), "building_2": (*at(-29.5, 14), 14, 12, 30, -30), "building_3": (*at(29.5, 14), 14, 12, 30, -30),
              "shelters": (*at(-66, 13), 32, 5, 26, -30)}
    for n, out in enumerate((90, -30, -150)):
        a = math.radians(out)
        shapes["array" if n == 0 else f"array_{n + 1}"] = (inner * math.sin(a), inner * math.cos(a), row + 2, 34, 2.4, out % 180)
    return s, shapes

# ---- The transmitter

def transmitter():
    s, rng, shapes = Site(), random.Random(297), {}
    start = 62.0
    rows = ((90, 40, 0, 1), (-90, 40, 0, -1), (-30, 0, -120, 1), (30, 0, 120, -1))  # looks to, beside its arm's axis, the arm, order along x
    for n, (looks, beside, arm, way) in enumerate(rows):
        a = math.radians(arm)
        # x runs along the arm, outwards when way is -1: a quarter turn from where the row looks
        s.look(0, 0, looks)
        c, sn = math.cos(math.radians(looks)), math.sin(math.radians(looks))
        ax, az = math.sin(a), math.cos(a)
        out = round(ax * c - az * sn, 6)     # the arm's direction along this frame's x: 1 or -1
        out = 1 if out > 0 else -1
        p, x = f"antennas_{n + 1}", start
        ends = []
        for g, (gap, height) in enumerate(GROUPS):
            first = x; xs = [first + i * gap for i in range(TOWERS)]; x = xs[-1] + 8
            ends.append((first, xs[-1]))
            back = [(out * u, beside) for u in xs]
            front = [(out * (first + gap * .55), beside + 8), (out * (xs[-1] - gap * .3), beside + 8)]
            blocks = [(out * u, beside + 8) for u in xs[1:-1]] if gap > 10 else []
            for u, z in back + front:
                base = (u, GROUND + .6, z)
                for part in (p, p + "_d"): s.box(part, u, 0, z, 4.6, GROUND + .6, 4.6, "concrete", tile=5)
                s.truss(p, base, height, 2.6, 2.9, 4, height, thick=.1)
                s.tube(p, (u, base[1] + height, z), (u, base[1] + height + 2.5, z), .04, .02, cell="steel")
                fate, turn = rng.random(), rng.random() * 6.28
                if fate < .45:
                    s.fallen(u, z, base[1], math.radians(rng.uniform(82, 87)), turn); s.truss(p + "_d", base, height, 2.6, 2.9, 4, height, thick=.1); s.move = None
                elif fate < .8:
                    cut = height * rng.uniform(.25, .6)
                    s.truss(p + "_d", base, cut, 2.6, 2.9, 4, height, thick=.1)
                    s.fallen(u, z, base[1], math.radians(rng.uniform(76, 84)), turn); s.truss(p + "_d", base, height, 2.6, 2.9, 4, height, cut, .1); s.move = None
                else: s.truss(p + "_d", base, height, 2.6, 2.9, 4, height, thick=.1)
            y = GROUND + .6
            for (u0, z0), (u1, z1) in zip(back, back[1:]):         # between two towers: ropes above and below, and flat dipoles on three levels
                for part in (p, p + FAR): s.tube(part, (u0, y + height - .3, z0), (u1, y + height - .3, z1), .06, cell="wire")
                s.tube(p, (u0, y + height * .3, z0), (u1, y + height * .3, z1), .05, cell="wire")
                mid = (u0 + u1) / 2
                s.tube(p, (mid, y + 2.5, z0), (mid, y + height - .3, z0), .045, cell="wire")
                for share in (.45, .65, .85):
                    r = gap * .36
                    for d in (-.35, .35): s.tube(p, (mid - r, y + height * share + d, z0), (mid + r, y + height * share + d, z0), .04, cell="wire")
            (u0, z0), (u1, z1) = front
            s.tube(p, (u0, y + height - .3, z0), (u1, y + height - .3, z1), .06, cell="wire")
            for u, z in blocks:
                for part in (p, p + "_d"): s.box(part, u, 0, z, 3, GROUND + .3, 1.8, "concrete", tile=4)
                s.tube(p, (u, y + height - .3, z), (u, y, z), .045, cell="wire")
        far, up = ends[-1][1], .02 * n
        px, pz = out * (start + far) / 2, beside + 4
        shapes["array" if n == 0 else f"array_{n + 1}"] = (px * c + pz * sn, -px * sn + pz * c, far - start + 5, 34, 12, looks % 180)
        # the feeder on its trestle behind the towers, the concrete road before them, the dirt road behind
        for part in ("site", "site_d"): s.box(part, out * (start + far) / 2, GROUND + 1.4, beside - 3.2, far - start, .35, .5, "pipe", tile=26)
        for u in range(int(start), int(far), 9):
            for part in ("site", "site_d"): s.box(part, out * u, 0, beside - 3.2, .25, GROUND + 1.4, .25, "steel", tile=2)
        road(s, (out * (start - 18), beside + 16), (out * (far + 6), beside + 16), 5, "concrete", GROUND + up)
        if beside == 0: road(s, (out * (start - 18), -27), (out * (far + 6), -27), 6, "gravel", GROUND + up)
        road(s, (out * (start - 6), beside + 1), (out * (far + 6), beside + 1), 20, "soil", GROUND - .06 + up)
        # the transmitters: a green container for each span of the third group, a cooler beside it
        third = ends[2]
        for i in range(5):
            u = out * (third[0] + 3 + i * 9)
            shelter(s, rng, u, beside - 14, 2.5, 9)
            s.box("site", u + 3.4, GROUND, beside - 11, 2.2, 1.8, 3, "vent", tile=2); s.box("site_d", u + 3.4, GROUND, beside - 11, 2.2, .8, 3, "burnt", tile=2)
        hut(s, out * (ends[1][0] + 40), beside - 15, 7, 7, 3.4)
        hut(s, out * (ends[3][0] + 50), beside - 15, 7, 7, 3.4)
    s.frame = None
    road(s, (0, 22), (0, 318), 6, "gravel", GROUND + .1)                       # down the middle of the double arm
    yard(s, -40, 40, -44, 30, "gravel", GROUND - .02)
    main_building(s, rng, 0, -30, 52, 26, 13, 9)
    for z in (14, 27): hut(s, -30, z, 16, 10, 5, "steel")
    for x in (24, 33): hut(s, x, 22, 6, 7, 3.2)
    shapes.update(building=(0, -30, 52, 11, 13, 0), building_2=(-19.5, -10.5, 13, 11, 26, 0), building_3=(19.5, -10.5, 13, 11, 26, 0), shelters=(-30, 20.5, 17, 5.5, 24, 0))
    return s, shapes

RADAR = dict(tag="29B6 Container", tacview="29B6 Container", folder="container", model="container", nation="Soviet", lod=LOD_NM,
             areas=dict(Frontal=3400, Side=3400, Bottom=4100), volume=11500)

def build():
    """Writes the models and returns, per site, its size, boxes and parts, in units of the game."""
    os.makedirs(OUT, exist_ok=True)
    m.png(os.path.join(OUT, "container.png"), m.texture(), m.CELL * m.GRID, 3)
    m.mtl(OUT, "container")
    with open(os.path.join(OUT, "container_mat.ini"), "w", newline="\n") as f:       # dull everywhere, like the ROTHR
        f.write("[Shader]\nPath=Marmoset/Bumped Specular IBL\n\n[Textures]\n_MainTex=container/container.png\n_SpecTex=rothr/rothr_spec.png\n")
    sites = {}
    for name, make in (("tx", transmitter), ("rx", receiver)):
        s, shapes = make()
        for part in ("site", "site_d"): s.faces[part + FAR] = s.faces[part]
        (x0, x1), (y0, y1), (z0, z1) = s.bounds()
        dx, dz = (x0 + x1) / 2, (z0 + z1) / 2
        reach = max(math.hypot(p[0] - dx, p[2] - dz) for faces in s.faces.values() for f in faces for p in f[0])
        s.write(os.path.join(OUT, f"container_{name}.obj"), dx, dz)
        boxes = {k: (*(v / m.UNIT for v in (x - dx, GROUND + h / 2, z - dz, w, h, d)), turn) for k, (x, z, w, h, d, turn) in shapes.items()}
        parts = [p for p in s.faces if p.startswith("antennas") and not p.endswith(("_d", FAR))]
        sites[name] = dict(width=(x1 - x0) / m.UNIT, depth=(z1 - z0) / m.UNIT, boxes=boxes, parts=parts)
        count = lambda end: sum(len(f[0]) - 2 for p, fs in s.faces.items() if p.endswith(end) for f in fs)
        far, wreck, wreck_far = count(FAR) - count("_d" + FAR), count("_d"), count("_d" + FAR)
        print(f"container_{name}: {x1 - x0:.0f} x {z1 - z0:.0f} m, {y1:.1f} m tall, {reach:.0f} m to its farthest corner; triangles near {count('') - far - wreck - wreck_far:,}, far {far:,}, wreck {wreck:,} and {wreck_far:,}")
    return sites

if __name__ == "__main__":
    for name, site in build().items(): make_units.write({name: site}, "wp_radar_29b6_", dict(RADAR, parts=site["parts"]))
