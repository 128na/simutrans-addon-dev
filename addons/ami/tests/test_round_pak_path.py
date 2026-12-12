"""ラウンドの pak の場所（blender/refine/round.py の pak_path）を守る（#645）。Blender は使わない。

既定は git 管理外の work/rounds/ で、git で追跡する rounds/（記録）は record のときだけ。
"""
import os
import sys
import unittest
from unittest import mock

AMI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(AMI, "blender", "refine"))
with mock.patch.dict(os.environ, {"AMI_FAMILY": "rail_ballast"}):   # round.py は読み込み時に系統を読む
    import round as ami_round  # noqa: E402  組み込みの round と別の名前にする


class PakPathTest(unittest.TestCase):
    def rel(self, family, **kwargs):
        with mock.patch.object(ami_round, "FAMILY", family):
            return os.path.relpath(ami_round.pak_path("1", **kwargs), ami_round.ROOT).replace(os.sep, "/")

    def test_default_is_untracked_work_dir(self):
        self.assertEqual(self.rel("rail_ballast"), "work/rounds/ami_round1.pak")
        self.assertEqual(self.rel("road"), "work/rounds/ami_road_round1.pak")

    def test_record_is_tracked_rounds_dir(self):
        self.assertEqual(self.rel("rail_ballast", record=True), "rounds/ami_round1.pak")
        self.assertEqual(self.rel("road", record=True), "rounds/ami_road_round1.pak")


if __name__ == "__main__":
    unittest.main()
