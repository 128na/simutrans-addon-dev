"""4 車線・6 車線どうしの中心の印「右左折の方向」（marking_turn.py。#850・#858）の形を守る。Blender は使わない。

check.sh が流す。手元では `python -X utf8 -m unittest discover -s addons/ami/tests -p "test_*.py"`。
期待は実装から導かず、marking.md の寸法（車線の境 5・右折帯 1.63・出る側の内の車線 3.315・中心の半分 10）と、規則の結果（頂点まで約 1.59。#900 で矢印を太くする前は 1.74）で直に書く。
"""
import math
import os
import sys
import unittest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
sys.path.insert(0, os.path.join(ROOT, "tools", "blender", "sheetlib"))
import marking_turn  # noqa: E402


def _convex(poly):
    sign = 0
    n = len(poly)
    for i in range(n):
        a, b, c = poly[i], poly[(i + 1) % n], poly[(i + 2) % n]
        cr = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
        if abs(cr) < 1e-12:
            continue
        s = 1 if cr > 0 else -1
        if sign and s != sign:
            return False
        sign = s
    return True


class MarkingTurnTest(unittest.TestCase):
    def setUp(self):
        self.f = marking_turn.figure()
        self.polys = self.f["frame"] + self.f["stripes"] + self.f["arrows"]

    def test_constants_match_arm_geometry(self):
        # 出る側の内の車線の中心 = 車線の境 5 と右折帯の縁 1.63 の中ほど
        self.assertAlmostEqual(marking_turn.Y_OUT, (5.0 + 1.63) / 2, places=2)
        self.assertEqual(marking_turn.H, 10.0)

    def test_every_piece_is_convex(self):
        # emit は凸の多角形だけを切り抜く
        for poly in self.polys:
            self.assertGreaterEqual(len(poly), 3)
            self.assertTrue(_convex(poly))

    def test_inside_center_square(self):
        h = marking_turn.H
        for poly in self.polys:
            for x, y in poly:
                self.assertLessEqual(abs(x), h)
                self.assertLessEqual(abs(y), h)

    def test_diamond_vertices(self):
        # 4 頂点は中心から同じ距離（約 1.59。#900 で矢印を太くして菱形が矢印から離れた。前は 1.74）で、90 度ずつ離れる（動線が左右対称でないので、軸から約 11 度回る）
        v = self.f["verts"]
        for p in v:
            self.assertAlmostEqual(math.hypot(*p), 1.59, delta=0.03)
        ang = sorted(math.degrees(math.atan2(p[1], p[0])) % 360 for p in v)
        for a, b in zip(ang, ang[1:] + [ang[0] + 360]):
            self.assertAlmostEqual(b - a, 90.0, delta=0.01)
        self.assertAlmostEqual(ang[0] % 90, 11.2, delta=0.5)

    def test_four_arrows_counter_clockwise(self):
        # 矢じり（各矢印の最後の板の先）から中心の向きが反時計回り（外積が正）
        heads = [p for p in self.f["arrows"] if len(p) == 3]
        self.assertEqual(len(heads), 4)
        for tri in heads:
            tip = tri[1]
            mid = ((tri[0][0] + tri[2][0]) / 2, (tri[0][1] + tri[2][1]) / 2)
            hx, hy = tip[0] - mid[0], tip[1] - mid[1]
            self.assertGreater(mid[0] * hy - mid[1] * hx, 0)

    def test_stripes_fill_diamond(self):
        # 縞は菱形の中いっぱい: 中心の 2 組（菱形の 4 つの象限にまたがる）と、東西の頂点の三角形 2 つ（図の「両端は三角形」）。中心について点対称
        stripes = self.f["stripes"]
        self.assertEqual(len(stripes), 6)
        quads = set()
        for poly in stripes:
            cx = sum(p[0] for p in poly) / len(poly)
            cy = sum(p[1] for p in poly) / len(poly)
            quads.add((cx > 0, cy > 0))
        self.assertEqual(len(quads), 4)
        self.assertEqual(sorted(len(p) for p in stripes).count(3), 2)

    def test_stripe_ends_inside_frame_band(self):
        _check_stripes_meet_frame(self, self.f)

    def test_frame_plates_convex_and_corners_filled(self):
        _check_frame(self, self.f)

    def test_arrow_clear_of_frame(self):
        # 矢印は枠の板（頂点のくさびも含む）から 0.45 以上離れる（規則は 0.5）
        arrows = self.f["arrows"]
        best = min(marking_turn._seg_dist(p, a[i], a[(i + 1) % len(a)]) for a in arrows for i in range(len(a)) for q in self.f["frame"] for p in q)
        self.assertGreaterEqual(best, 0.45)


def _circles(f):
    """枠の中心線の 4 つの円（中心は動線の円の中心を 90 度ずつ回した点、半径は動線の半径 + 寄せた量 d）"""
    turn = f["turn"]
    return [(marking_turn._rot(turn.C, k), turn.R + f["d"]) for k in range(4)]


def _check_stripes_meet_frame(tc, f):
    # 縞の板の角はすべて枠の中心線の上（縞が枠につながる）。辺の上の点は、枠の中心線から外へ枠の半幅を越えない（枠の帯の下に隠れる）
    circles = _circles(f)
    half = marking_turn.LINE_W / 2
    for poly in f["stripes"]:
        for p in poly:
            tc.assertLess(min(abs(math.hypot(p[0] - c[0], p[1] - c[1]) - r) for c, r in circles), 1e-6)
        for i in range(len(poly)):
            a, b = poly[i], poly[(i + 1) % len(poly)]
            for j in range(21):
                u = j / 20
                x, y = a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u
                for c, r in circles:
                    tc.assertLessEqual(r - math.hypot(x - c[0], y - c[1]), half)


def _check_frame(tc, f):
    # 枠の板はすべて凸。外形の点を角に持つ板（頂点の外側のくさび）は 4 つ（菱形の頂点だけ）
    for q in f["frame"]:
        tc.assertTrue(_convex(q))
    outline = set(f["outline"])
    wedges = [q for q in f["frame"] if q[0] in outline]
    tc.assertEqual(len(wedges), 4)
    corners = sorted(min(range(4), key=lambda k: math.dist(q[0], f["verts"][k])) for q in wedges)
    tc.assertEqual(corners, [0, 1, 2, 3])
    for q in wedges:
        tc.assertLess(min(math.dist(q[0], v) for v in f["verts"]), 1e-9)


class MarkingTurnSixLaneTest(unittest.TestCase):
    """6 車線（#858）の寸法（中心の半分 15、入る側 -1.685、出る側 5.0）。縞が枠につながり、板が凸で、標示が中央のタイルの内に収まる"""

    def setUp(self):
        self.f = marking_turn.figure(6)
        self.polys = self.f["frame"] + self.f["stripes"] + self.f["arrows"]

    def test_constants_match_arm_geometry(self):
        # 入る側の右折車線 = 分離帯のタイルの入る側の半分（V 0〜3.37）の中心。出る側の内の車線 = 路側線 3.37 と 6.63 の中ほど
        h, x_in, y_out = marking_turn.LANES[6]
        self.assertEqual(h, 15.0)
        self.assertAlmostEqual(x_in, -3.37 / 2, places=2)
        self.assertAlmostEqual(y_out, (3.37 + 6.63) / 2, places=2)

    def test_pieces_convex(self):
        for poly in self.polys:
            self.assertTrue(_convex(poly))

    def test_inside_center_tile(self):
        # 中央のタイル（1 辺 10）に収まる
        for poly in self.polys:
            for x, y in poly:
                self.assertLessEqual(abs(x), 5.0)
                self.assertLessEqual(abs(y), 5.0)

    def test_diamond_vertices(self):
        # 規則の結果: 頂点まで約 1.96（4 車線は 1.59。#900 の前は 2.15・1.74）、90 度ずつ離れる
        for p in self.f["verts"]:
            self.assertAlmostEqual(math.hypot(*p), 1.96, delta=0.05)

    def test_vertices_ninety_apart_and_rotated(self):
        # 頂点は 90 度ずつ離れ、腕の軸から約 7 度回る（4 車線は約 11 度）
        ang = sorted(math.degrees(math.atan2(p[1], p[0])) % 360 for p in self.f["verts"])
        for a, b in zip(ang, ang[1:] + [ang[0] + 360]):
            self.assertAlmostEqual(b - a, 90.0, delta=0.01)
        self.assertAlmostEqual(ang[0] % 90, 7.1, delta=0.5)

    def test_four_arrows_counter_clockwise(self):
        heads = [p for p in self.f["arrows"] if len(p) == 3]
        self.assertEqual(len(heads), 4)
        for tri in heads:
            tip = tri[1]
            mid = ((tri[0][0] + tri[2][0]) / 2, (tri[0][1] + tri[2][1]) / 2)
            hx, hy = tip[0] - mid[0], tip[1] - mid[1]
            self.assertGreater(mid[0] * hy - mid[1] * hx, 0)

    def test_arrow_clear_of_frame(self):
        arrows = self.f["arrows"]
        best = min(marking_turn._seg_dist(p, a[i], a[(i + 1) % len(a)]) for a in arrows for i in range(len(a)) for q in self.f["frame"] for p in q)
        self.assertGreaterEqual(best, 0.45)

    def test_stripes_fill_diamond(self):
        # 4 つの象限にまたがり、両端の三角が 2 つ。6 車線は縞の頂点数が 3・3・4・4・5・5（五角形が出る）
        stripes = self.f["stripes"]
        self.assertEqual(len(stripes), 6)
        quads = {(sum(p[0] for p in poly) > 0, sum(p[1] for p in poly) > 0) for poly in stripes}
        self.assertEqual(len(quads), 4)
        self.assertEqual(sorted(len(p) for p in stripes), [3, 3, 4, 4, 5, 5])

    def test_stripe_ends_inside_frame_band(self):
        _check_stripes_meet_frame(self, self.f)

    def test_frame_corners_filled(self):
        _check_frame(self, self.f)


class FigureKeyTest(unittest.TestCase):
    def test_default_is_four_lane(self):
        # 車線の数を渡さない呼び出しは 4 車線の形
        self.assertIs(marking_turn.figure(), marking_turn.figure(4))


if __name__ == "__main__":
    unittest.main()
