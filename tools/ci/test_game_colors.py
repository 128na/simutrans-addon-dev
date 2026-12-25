"""tools/blender/game_colors.py（ゲームの色に落とした見た目と数字）の検査。pak256 の写し。MIT License。

Pillow と numpy が無い環境では飛ばす（CI の md-links は入れる）。
"""
import contextlib
import io
import os
import subprocess
import sys
import tempfile
import unittest

try:
    import numpy as np
    from PIL import Image
except ImportError:
    np = Image = None

if np:
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "blender"))
    import game_colors

CLEAR = (231, 255, 255)


def stripes(a, b, size=16):
    """縦の 1 画素おきに a と b"""
    rgb = np.empty((size, size, 3), np.uint8)
    rgb[:, 0::2], rgb[:, 1::2] = a, b
    return rgb


def read(rgb):
    buf = io.BytesIO()
    Image.fromarray(rgb).save(buf, "PNG")
    buf.seek(0)
    return game_colors.load(buf)


@unittest.skipUnless(np, "Pillow・numpy が無い")
class GameColorsTest(unittest.TestCase):
    def test_shades_inside_one_step_disappear(self):
        rgb, opaque = read(stripes((97, 97, 97), (102, 102, 102)))
        m = game_colors.measure(rgb, opaque)
        self.assertEqual((m["original"], m["game"], m["steps"]), (100.0, 0.0, {12: 100.0}))
        self.assertTrue(game_colors.is_flat(m))

    def test_shades_across_a_step_stay(self):
        rgb, opaque = read(stripes((95, 95, 95), (97, 97, 97)))
        m = game_colors.measure(rgb, opaque)
        self.assertEqual((m["game"], m["magenta"], m["green"]), (100.0, 0.0, 0.0))
        self.assertFalse(game_colors.is_flat(m))

    def test_color_casts(self):
        for color, want in (((48, 40, 48), (100.0, 0.0)), ((48, 40, 40), (100.0, 0.0)), ((40, 48, 40), (0.0, 100.0)),
                            ((48, 48, 40), (0.0, 0.0)), ((48, 48, 32), (0.0, 100.0))):
            rgb, opaque = read(stripes(color, color))
            m = game_colors.measure(rgb, opaque)
            self.assertEqual((m["magenta"], m["green"]), want, color)

    def test_surface_selection(self):
        rgb = stripes((60, 60, 60), (200, 200, 200))
        rgb[0] = CLEAR
        rgba = np.dstack([rgb, np.full(rgb.shape[:2], 255, np.uint8)])
        rgba[1, :, 3] = 0
        got, opaque = read(rgba)
        self.assertEqual(int(opaque.sum()), 14 * 16)
        self.assertEqual(int(game_colors.select(got, opaque, high=100).sum()), 14 * 8)
        self.assertEqual(int(game_colors.select(got, opaque, near="C8C8C8", tol=4).sum()), 14 * 8)
        self.assertEqual(int(game_colors.select(got, opaque, rect=(0, 2, 2, 2)).sum()), 4)
        self.assertEqual(int(game_colors.select(got, opaque, exclude=[(0, 0, 16, 8)]).sum()), 8 * 16)

    def test_one_color_is_not_marked_flat(self):
        rgb, opaque = read(stripes((97, 97, 97), (97, 97, 97)))
        self.assertFalse(game_colors.is_flat(game_colors.measure(rgb, opaque)))

    def test_differ_counts_only_pairs_inside_the_surface(self):
        rgb, opaque = read(stripes((97, 97, 97), (200, 200, 200)))
        self.assertEqual(game_colors.differ(rgb, game_colors.select(rgb, opaque, high=100)), 0.0)

    def test_spread_and_low(self):
        rgb, opaque = read(stripes((60, 60, 60), (200, 100, 100)))
        self.assertEqual(int(game_colors.select(rgb, opaque, spread=24).sum()), 16 * 8)
        self.assertEqual(int(game_colors.select(rgb, opaque, low=80).sum()), 16 * 8)

    def test_alpha(self):
        rgba = np.full((1, 4, 4), 100, np.uint8)
        rgba[0, :, 3] = (7, 8, 254, 255)
        rgb, opaque = read(rgba)
        self.assertEqual(opaque[0].tolist(), [False, False, False, True])
        self.assertEqual(tuple(rgb[0, 0]), CLEAR)
        self.assertEqual(tuple(rgb[0, 1]), (100, 100, 100))

    def test_survey_finds_only_lost_shades(self):
        def ramp(start):
            """8 px の中に 8 段階の濃淡"""
            return np.repeat((start + np.arange(16, dtype=np.uint8) % 8)[None, :, None], 16, axis=0).repeat(3, axis=2)

        self.assertEqual(game_colors.survey(*read(ramp(96)))[0], 16 * 16)  # 96〜103 は 1 段
        self.assertEqual(game_colors.survey(*read(ramp(100)))[0], 0)       # 100〜107 は 2 段にまたがる
        holed = ramp(96)
        holed[0, 0] = CLEAR
        self.assertEqual(game_colors.survey(*read(holed))[0], 16 * 16 - 64)  # 透明を含む升目は数えない


@unittest.skipUnless(np, "Pillow・numpy が無い")
class CliTest(unittest.TestCase):
    """一時のリポジトリで、道具を通して流す"""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root, here = folder.name, os.getcwd()
        os.chdir(self.root)
        self.addCleanup(os.chdir, here)
        self.git("init", "-q")

    def git(self, *args):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false", *args],
                       cwd=self.root, check=True, capture_output=True)

    def save(self, name, rgb):
        Image.fromarray(rgb).save(os.path.join(self.root, name))

    def commit(self, name, rgb):
        self.save(name, rgb)
        self.git("add", ".")
        self.git("commit", "-qm", "c")

    def run_tool(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(game_colors.main(list(args)), 0)
        return out.getvalue()

    def test_compares_with_the_base_commit(self):
        self.commit("絵.png", stripes((95, 95, 95), (97, 97, 97)))
        self.save("絵.png", stripes((97, 97, 97), (102, 102, 102)))
        lines = self.run_tool("--base", "HEAD", "--size", "8").splitlines()
        self.assertIn("元 100% / ゲーム 100%", next(x for x in lines if "前:" in x))
        self.assertIn("元 100% / ゲーム 0%", next(x for x in lines if "今:" in x))
        with Image.open(os.path.join(self.root, "work", "game_colors", "絵.png")) as figure:
            self.assertEqual(figure.size, ((8 * 4 + 8) * 4 - 8, 8 + 8 + 8 * 4))
            # 左から 前の元・前のゲーム・今の元・今のゲームの、左上の 2 画素
            got = [[figure.getpixel((40 * i + x, 0))[0] for x in (0, 1)] for i in range(4)]
        self.assertEqual(got, [[95, 97], [88, 96], [97, 102], [96, 96]])

    def test_new_pictures_are_found_but_not_its_own_figures(self):
        self.commit("a.png", stripes((95, 95, 95), (97, 97, 97)))
        self.save("new.png", stripes((95, 95, 95), (97, 97, 97)))
        for _ in range(2):
            text = self.run_tool("--base", "HEAD")
            self.assertEqual(text.count(".png\n  今:"), 1, text)
            self.assertNotIn("前:", text)

    def test_brief_skips_same_pictures(self):
        self.commit("a.png", stripes((95, 95, 95), (97, 97, 97)))
        self.save("b.png", stripes((97, 97, 97), (102, 102, 102)))
        text = self.run_tool("a.png", "b.png", "--base", "HEAD", "--brief")
        self.assertNotIn("a.png:", text)
        self.assertIn("b.png: 隣と違う（元/ゲーム） （新規） 100/0%　★平ら", text)
        self.assertIn("基点と同じ絵 1 枚", text)

    def test_docs_pictures_are_not_picked_up(self):
        self.commit("a.png", stripes((95, 95, 95), (97, 97, 97)))
        os.makedirs(os.path.join(self.root, "docs"))
        self.save(os.path.join("docs", "x.png"), stripes((95, 95, 95), (97, 97, 97)))
        self.assertIn("見る絵が無い", self.run_tool("--base", "HEAD"))

    def test_icon_cells_are_left_out(self):
        rgb = np.full((256, 512, 3), 100, np.uint8)
        self.commit("a.png", rgb)
        self.write("a.icon_cells.txt", ["# 見出し", "x icon 0 1 0000"])
        self.assertIn("画素 65536・", self.run_tool("a.png", "--base", "HEAD"))
        self.assertIn("画素 131072・", self.run_tool("a.png", "--base", "HEAD", "--icons"))

    def write(self, name, lines):
        with open(os.path.join(self.root, name), "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")

    def snow(self):
        return {cell[1:] for cell, (snow, _) in game_colors.seasons([self.root]).items() if snow}

    def test_survey_tells_snow_from_summer(self):
        rgb = np.repeat((96 + np.arange(24, dtype=np.uint8) % 8)[None, :, None], 16, axis=0).repeat(3, axis=2)
        # 左上の (0, 0) は雪。行と列を取り違えると、割合が変わる
        self.write("a.dat", ["obj=way", "cell_size=8", "imageup[12][1]=a.0.0", "backstart[s][1]=> a.0.1,-4,-4",
                             "image[ns][0]=a.0.2", "image[ns][0]=a.1.0", "diagonal[ne][1]=a.1.1", "image[ew][0]=a.1.2"])
        self.commit("a.png", rgb)
        text = self.run_tool("--survey", "a.png", "--size", "8")
        self.assertIn("a.png\t384\t100%\t100%\t0%\t50%", text)
        self.assertRegex(text, "（夏の絵・コマの行 (0 列 2|1 列 0|1 列 2)）")

    def test_snow_numbers(self):
        def building(n, stem="b"):
            return [f"backimage[0][0][0][0][0][{s}]={stem}.{s}.0" for s in range(n)]

        for count, want in ((1, set()), (2, {1}), (3, {1}), (4, {2}), (5, {4})):
            self.write("a.dat", ["obj=building"] + building(count))
            self.assertEqual({row for row, _ in self.snow()}, want, count)
        self.write("a.dat", ["obj=tree"] + [f"image[1][{s}]=t.{s}.0" for s in range(5)])
        self.assertEqual(self.snow(), {(4, 0)})
        self.write("a.dat", ["obj=way", "image[-]=w.0.0", "image[ns][1]=w.0.1", "image[ns][0]=w.0.2", "image[ew][1]=w.0.2"])
        self.assertEqual(self.snow(), {(0, 1)})  # 夏も指すコマは雪にしない
        self.write("a.dat", ["obj=ground", "Image[0][1]=g.0.0", "-----", "obj=way", "#image[ns][1]=w.0.0"])
        self.assertEqual(self.snow(), set())
        self.write("a.dat", ["obj=way", "image[ns][1]=w.0.0", "-----", "obj=way", "cell_size=512", "image[ns][1]=x.0.0"])
        self.assertEqual({k[0]: size for k, (_, size) in game_colors.seasons([self.root]).items()}, {"w": 256, "x": 512})

    def test_survey_and_surface_options(self):
        rgb = np.repeat((96 + np.arange(16, dtype=np.uint8) % 8)[None, :, None], 16, axis=0).repeat(3, axis=2)
        self.commit("a.png", rgb)
        self.assertIn("a.png\t256\t100%", self.run_tool("--survey", "a.png"))
        self.assertIn("面の画素が無い", self.run_tool("a.png", "--base", "HEAD", "--max", "50"))


if __name__ == "__main__":
    unittest.main()
