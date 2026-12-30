"""What every radar's script shares: the texture, the shapes, the buildings and the unit files. Run rothr.py or container.py, not this.

Everything here is in metres, x across the site, y up, z the way the radar looks. An object "name_d" is the wreck of "name",
and "name_lod1" is what is shown from afar. The game levels the ground around a unit's origin, so each site is centred on it.

A radar's script has a Site with its cells, a function for each of its two sites, and calls build().
"""
import math, os, random, struct, sys, zlib

UNIT = 67.2                      # metres in one unit of the game
FT = 0.3048
FAR = "_lod1"                    # what is shown past a radar's "lod", in nm
MOD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "mod")

# ---- Texture: 4 x 4 cells of 256 pixels

CELL, GRID = 256, 4
COLOURS = {"steel": (150, 154, 156), "white": (205, 205, 200), "green": (58, 78, 52), "concrete": (150, 147, 140), "brick": (122, 76, 62),
           "roof": (196, 194, 188), "asphalt": (92, 92, 92), "soil": (118, 96, 70), "tan": (172, 154, 124), "pipe": (164, 178, 184),
           "dark": (34, 36, 38), "burnt": (38, 34, 31), "scorched": (62, 53, 44), "gravel": (142, 134, 120), "vent": (120, 124, 124), "wire": (92, 96, 100)}
ROUGH = {"soil": 46, "scorched": 40, "gravel": 34, "asphalt": 16, "concrete": 18, "burnt": 34, "roof": 12, "brick": 10}

def texture(cells, colours, rough):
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
    for c, name in enumerate(cells):
        cx, cy, r = c % GRID * CELL, c // GRID * CELL, rough.get(name, 7)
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
                for k in range(3): row[i + k] = max(0, min(255, int(colours[name][k] + d)))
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
    """What a radar's model is built of. Each radar has its own, with its cells."""
    material, cells = None, None     # its name and the 16 cells of its texture

    def __init__(self):
        self.faces, self.move = {}, None
        self.made = {}               # by part, what made each of its faces, for overlaps.py: "building concrete"

    def face(self, part, points, cell, uvs):
        """Corners in the order that puts the front on the side of cross(b - a, c - a)."""
        if self.move: points = [self.move(p) for p in points]
        normal = cross(sub(points[1], points[0]), sub(points[2], points[0]))
        if length(normal) < 1e-9: return
        c, pad = self.cells.index(cell), 6 / CELL
        at = lambda t: pad + t * (1 - 2 * pad)
        uvs = [((c % GRID + at(u)) / GRID, 1 - (c // GRID + 1 - at(v)) / GRID) for u, v in uvs]
        self.faces.setdefault(part, []).append((points, unit(normal), uvs))
        by = sys._getframe(1)
        while by.f_code.co_name in ("face", "panel", "box", "ring", "tube"): by = by.f_back
        self.made.setdefault(part, []).append(f"{by.f_code.co_name} {cell}")

    def panel(self, part, corner, u, v, cell, tile):
        """A flat rectangle, cut into tiles so its texture repeats."""
        lu, lv = length(u), length(v)
        nu, nv = max(1, math.ceil(lu / tile - .25)), max(1, math.ceil(lv / tile - .25))
        for i in range(nu):
            for j in range(nv):
                p = lambda a, b: add(corner, add(mul(u, a / nu), mul(v, b / nv)))
                self.face(part, [p(i, j), p(i + 1, j), p(i + 1, j + 1), p(i, j + 1)], cell,
                          [(0, 0), (min(1, lu / nu / tile), 0), (min(1, lu / nu / tile), min(1, lv / nv / tile)), (0, min(1, lv / nv / tile))])

    def box(self, part, x, y, z, w, h, d, side, top=None, tile=6.0, lid=True):
        """Centred on x and z, standing on y. No underside; lid=False leaves out the top, for a box that something covers."""
        x0, x1, z0, z1 = x - w / 2, x + w / 2, z - d / 2, z + d / 2
        up = (0, h, 0)
        self.panel(part, (x1, y, z1), (0, 0, -d), up, side, tile)
        self.panel(part, (x0, y, z0), (0, 0, d), up, side, tile)
        self.panel(part, (x0, y, z1), (w, 0, 0), up, side, tile)
        self.panel(part, (x1, y, z0), (-w, 0, 0), up, side, tile)
        if lid: self.panel(part, (x0, y + h, z1), (w, 0, 0), (0, 0, -d), top or side, tile)

    def ring(self, part, x, y, z, w, h, d, thick, cell):
        """Four walls centred on the edges of a w x d rectangle. They meet at the corners without sharing any."""
        for side in (1, -1):
            self.box(part, x, y, z + side * d / 2, w + thick, h, thick, cell)
            self.box(part, x + side * w / 2, y, z, thick, h, d - thick, cell)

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
        """Corners and directions that come again are written once: these files are large."""
        with open(path, "w", newline="\n") as f:
            f.write(f"# Made by {self.material}.py\nmtllib {self.material}.mtl\nusemtl {self.material}\n")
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
                    corners = [f"{number('v', '%.5f %.5f %.5f' % ((p[0] - dx) / UNIT, p[1] / UNIT, (p[2] - dz) / UNIT))}/{number('vt', '%.4f %.4f' % t)}/{n}" for p, t in zip(points, uvs)]
                    f.write("f " + " ".join(corners) + "\n")

GROUND = .25                     # top of the slabs above the levelled terrain; they reach 2 m down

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
        s.ring(p, x, y + h - .3, z, w, .9, d, .5, "concrete")
        placed, own = [], random.Random(f"{x} {z}")     # its own dice, so that another try moves nothing else
        for i in range(vents):
            at, tries = ((rng.random() - .5) * w * .7, (rng.random() - .5) * d * .7), 0
            while any(abs(at[0] - a) < 2.6 and abs(at[1] - b) < 2.0 for a, b in placed):
                at, tries = ((own.random() - .5) * w * .7, (own.random() - .5) * d * .7), tries + 1
                if tries > 1000: raise ValueError(f"No room for {vents} vents on a roof of {w} x {d} m")
            placed.append(at)
            s.box(p, x + at[0], y + h, z + at[1], 2.4, 1.5, 1.8, "vent", tile=2.4)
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

# ---- The unit files

def models(name, radar):
    lods = "LODLevels=1\nLOD1Distance={}".format(radar["lod"]) if radar["lod"] else "LODLevels=0"
    s = f"""[Models]
{lods}
ResourcesFolder=assets/oth/{radar["name"]}/
ResourcesRoot={radar["name"]}_{name}.obj
ResourcesMesh=site
ResourcesMaterial={radar["name"]}_mat.ini

[Submodels]
"""
    names = [p.capitalize() for p in radar["parts"]]
    s += "".join(f"SubModel{i + 1}={n}\n" for i, n in enumerate(names))
    return s + "".join(f"\n[{n}]\nMesh={p}\nMaterial={radar['name']}_mat.ini\n" for n, p in zip(names, radar["parts"]))

def unit_file(name, site, radar):
    """site: its size and boxes in units of the game, a box being x, y, z, width, height, depth and how far it is turned, if it is."""
    boxes = {k: (*b, 0)[:7] for k, b in site["boxes"].items()}
    arrays = [k for k in boxes if k.startswith("array")]
    others = [k for k in boxes if not k.startswith("array")]
    coll = lambda names: ",".join("coll_" + n for n in names)
    at = lambda k: "{:.4f},{:.4f},{:.4f}".format(*boxes[k][:3])
    main = [k for k in others if k.startswith("building")]
    # Fires burn on the ground at these spots; left to itself the game lights them in the middle of each box, up in the air.
    spot = lambda b, t: (b[0] + b[3] * t * math.cos(math.radians(b[6])), b[2] - b[3] * t * math.sin(math.radians(b[6])))
    fires = lambda names, spots: "|".join("{:.4f},0.01,{:.4f}".format(*spot(boxes[k], t)) for k in names for t in spots)
    # The encyclopedia puts both units under their shared EncyclopediaTag.
    # VisualIdentificationRange, nm: the naked eye sees a site from the air at 0.9 of it broadside and half of that end-on, so 27 is 12 nm at the least.
    # No radar among the sensors: in battle both are buildings, like the game's own COBRA DANE. AN/TPS-71 is still in sensors.ini.
    # Role=Radar: attackers prefer it to other land targets.
    # DatalinkTier=0: no connection. Without it the game takes a radar with no year of service for one on a group exchange network.
    s = f"""# Generated by {radar["name"]}.py.
[General]
UnitType=LandUnit
EncyclopediaTag={radar["tag"]}
LandUnitSubType=Radar
DatalinkTier=0
DefaultCameraDistance=5
MinCameraDistanceForeAft=0.4
MinCameraDistanceBroadside=0.4
CameraPivotHeight=0.1
MaskVegetation=True
ArmorType=None
DamagePoints=40
FrontalArea={radar["areas"]["Frontal"]}
SideArea={radar["areas"]["Side"]}
BottomArea={radar["areas"]["Bottom"]}
Volume={radar["volume"]}

[Tacview]
Name={radar["tacview"]}
Tag=Ground+AntiAircraft

[AI]
UnitScoreValue=500
Role=Radar

[SensorData]
VisualIdentificationRange=27
IRSignature=Small
RCS=Medium

[ControlSystem]
Collider={coll(main)}
Integrity=20
FiresPositions={fires(main, [0])}

[SensorSystems]
NumberOfSensorSystems=1

[SensorSystem1]
Type=Visual
SystemName=Optics
Mount=Dummy
MountPosition=0,0.255,0
ModuleType=Bridge
"""
    s += f"""
[HitZones]
NumberOfHitZones=3
[HitZone1]
SystemName=MainBuilding
Collider={coll(main)}
Integrity=20
FiresPositions={fires(main, [0])}
[HitZone2]
SystemName=AuxBuilding
Collider=coll_shelters
Integrity=5
FiresPositions={fires(["shelters"], [-.25, .3])}
[HitZone3]
SystemName=AntennaArray
Collider={coll(arrays)}
Integrity=15
FiresPositions={fires(arrays, [-.35, .3])}

[TargetingData]
NumberOfTargetPoints=3
TargetPointPosition1={at('array')}
TargetPointAssociatedSystems1=HitZone3
TargetPointPriority1=High
TargetPointPosition2={at('building')}
TargetPointAssociatedSystems2=HitZone1
TargetPointPriority2=Medium
TargetPointPosition3={at('shelters')}
TargetPointAssociatedSystems3=HitZone2
TargetPointPriority3=Medium

{models(name, radar)}
[Particles]
SmallFireEffectClass=NatoRadarFire
ModerateFireEffectClass=NatoRadarFire
SevereFireEffectClass=NatoRadarFire
SecondaryExplosionEffect=effects/explosions/emitters/missile_hit_ship
SecondaryExplosionEffectPosition={at('building')}
KillExplosionEffect=effects/explosions/emitters/bomb_hit_ground_large
KillExplosionEffectPosition={at('building')}

[Colliders]
UseKinematicCollision=False
NumberOfColliders={len(boxes) + 1}
"""
    s += "".join(f"Collider{i + 1}=coll_{k}\n" for i, k in enumerate([*boxes, "selection"]))
    for k, (x, y, z, w, h, d, turn) in [*boxes.items(), ("selection", (0, 0, 0, site["width"], .01, site["depth"], 0))]:
        s += f"\n[coll_{k}]\nCollider=Box\nPosition={x:.4f},{y:.4f},{z:.4f}\nRotation=0,{turn:g},0\nScale={w:.4f},{h:.4f},{d:.4f}\n"
    return s

# ---- All of it

def build(radar, site, transmitter, receiver, colours={}, rough={}):
    """Writes a radar's texture, its two models and their unit files."""
    name = radar["name"]
    folder, shared = os.path.join(MOD, "assets", "oth", name), os.path.join(MOD, "assets", "oth", "shared")
    os.makedirs(folder, exist_ok=True)
    os.makedirs(shared, exist_ok=True)
    png(os.path.join(folder, name + ".png"), texture(site.cells, {**COLOURS, **colours}, {**ROUGH, **rough}), CELL * GRID, 3)
    png(os.path.join(shared, "dull_spec.png"), [bytes((30, 30, 32, 70)) * 64] * 64, 64, 4)      # dull everywhere, for every radar
    with open(os.path.join(folder, name + "_mat.ini"), "w", newline="\n") as f:
        f.write(f"[Shader]\nPath=Marmoset/Bumped Specular IBL\n\n[Textures]\n_MainTex=assets/oth/{name}/{name}.png\n_SpecTex=assets/oth/shared/dull_spec.png\n")
    mtl(folder, name)
    import overlaps              # here, as it needs this file itself
    known, bad = overlaps.accepted(), 0
    for half, make in (("tx", transmitter), ("rx", receiver)):
        s, shapes = make()
        if radar["lod"]:
            for part in ("site", "site_d"): s.faces[part + FAR], s.made[part + FAR] = s.faces[part], s.made[part]
        (x0, x1), (y0, y1), (z0, z1) = s.bounds()
        dx, dz = (x0 + x1) / 2, (z0 + z1) / 2
        s.write(os.path.join(folder, f"{name}_{half}.obj"), dx, dz)
        # Its size and boxes for the unit file, in units of the game
        boxes = {k: (*(v / UNIT for v in (x - dx, GROUND + h / 2, z - dz, w, h, d)), *turn) for k, (x, z, w, h, d, *turn) in shapes.items()}
        parts = [p for p in s.faces if p.startswith("antennas") and not p.endswith(("_d", FAR))]
        text = unit_file(half, dict(width=(x1 - x0) / UNIT, depth=(z1 - z0) / UNIT, boxes=boxes), dict(radar, parts=parts))
        base = os.path.join(MOD, "land_units", radar["unit"] + half)
        with open(base + ".ini", "w", encoding="utf-8", newline="\n") as f: f.write(text)
        with open(base + "_variants.ini", "w", newline="\n") as f:
            f.write(f"[General]\nAllVariantsAreOfSameNation=True\nNumberOfVariants=0\n\n[Default]\nNation={radar['nation']}\n")
        count = lambda end: sum(len(f[0]) - 2 for p, fs in s.faces.items() if p.endswith(end) for f in fs)
        far, wreck, wreck_far = count(FAR), count("_d"), count("_d" + FAR)
        reach = max(math.hypot(p[0] - dx, p[2] - dz) for faces in s.faces.values() for f in faces for p in f[0])
        print(f"{name}_{half}: {x1 - x0:.0f} x {z1 - z0:.0f} m, {y1:.1f} m tall, {reach:.0f} m to its farthest corner; triangles near {count('') - far - wreck:,}, far {far - wreck_far:,}, wreck {wreck:,} and {wreck_far:,}")
        bad += overlaps.report(f"{name}_{half}", overlaps.new(overlaps.groups(s, bool(radar["lod"])), known.get(f"{name}_{half}", [])))
    if bad: raise SystemExit("The files are written, but faces overlap: see OVERLAP above, and overlaps.py")
