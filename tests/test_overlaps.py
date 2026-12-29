"""Tests of tools/models/overlaps.py, and with it of every radar's models: python -m unittest discover tests"""
import math, os, sys, unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tools", "models"))
import overlaps, rothr

def found(make):
    """What overlaps in a site that `make` builds."""
    s = rothr.Site(); make(s)
    return overlaps.find([(points, normal) for faces in s.faces.values() for points, normal, _ in faces])

def tile(s, x, y, z, w=2, d=2, slope=0.0, far=0.0):
    """A square that looks up, or leans by `slope` around the x axis."""
    c, sn = math.cos(slope), math.sin(slope)
    turn = lambda x, y, z: (x + far, y * c + z * sn, z * c - y * sn)
    s.face("site", [turn(x, y, z + d), turn(x + w, y, z + d), turn(x + w, y, z), turn(x, y, z)], "soil", [(0, 0), (1, 0), (1, 1), (0, 1)])

class Find(unittest.TestCase):
    def test_same_plane(self):
        hit, = found(lambda s: (tile(s, 0, 0, 0), tile(s, 1.5, 0, 1)))
        self.assertAlmostEqual(hit.area, .5); self.assertAlmostEqual(hit.gap, 0)
        for a, b in zip(hit.at, (1.75, 0, 1.5)): self.assertAlmostEqual(a, b)

    def test_on_a_slope_and_far_out(self):
        for degrees in range(0, 90, 7):
            hits = found(lambda s: [tile(s, x, .002 * i, z, slope=math.radians(degrees), far=300) for i, (x, z) in enumerate(((0, 0), (1, 1)))])
            self.assertEqual(len(hits), 1, degrees); self.assertAlmostEqual(hits[0].gap, .002)

    def test_one_above_the_other(self):
        self.assertAlmostEqual(found(lambda s: (tile(s, 0, 0, 0), tile(s, 0, .02, 0)))[0].gap, .02)
        self.assertEqual(found(lambda s: (tile(s, 0, 0, 0), tile(s, 0, .03, 0))), [])

    def test_what_may_be(self):
        self.assertEqual(found(lambda s: (tile(s, 0, 0, 0), tile(s, 2, 0, 0))), [], "side by side")
        self.assertEqual(found(lambda s: (s.box("site", 0, 0, 0, 2, 2, 2, "soil"), s.box("site", 1, .5, .5, 2, 2, 2, "soil"))), [], "one box in another")
        self.assertEqual(found(lambda s: (s.box("site", 0, 0, 0, 2, 2, 2, "soil"), s.box("site", 2, 0, 0, 2, 1, 1, "soil"))), [], "back to back")

    def test_ring(self):
        self.assertEqual(found(lambda s: s.ring("site", 0, 0, 0, 20, 1, 10, .5, "concrete")), [])

    def test_the_corners_that_flickered(self):
        def four_walls(s):
            for x, z, w, d in ((0, 5, 20.5, .5), (0, -5, 20.5, .5), (10, 0, .5, 10), (-10, 0, .5, 10)): s.box("site", x, 0, z, w, 1, d, "concrete")
        self.assertGreaterEqual(len(found(four_walls)), 4)

class Accepted(unittest.TestCase):
    entry = dict(seen="near", apart="under 1 cm", faces=["a", "b"], pairs=2, area=1.0, why="")

    def test_only_what_is_new(self):
        key, known = overlaps.key_of(self.entry), [self.entry]
        for pairs, area, is_new in ((2, 1, False), (1, .5, False), (3, 1, True), (2, 1.5, True)):
            self.assertEqual(bool(overlaps.new({key: dict(pairs=pairs, area=area)}, known)), is_new, (pairs, area))
        self.assertTrue(overlaps.new({key: dict(pairs=2, area=1)}, []))

    def test_reasons(self):
        for name, entries in overlaps.accepted().items():
            for e in entries: self.assertTrue(e["why"].strip(), f"{name}: no reason for {overlaps.key_of(e)}")

class Models(unittest.TestCase):
    def test_no_new_overlaps(self):
        for name, site, far in overlaps.sites():
            with self.subTest(name):
                bad = overlaps.report(name, overlaps.new(overlaps.groups(site, far), overlaps.accepted().get(name, [])))
                self.assertEqual(bad, 0, "New overlaps, printed above. Fix them in the script, or see tools/models/overlaps.py")

if __name__ == "__main__": unittest.main()
