"""ingame/save_compare.py の比べ方（#1107）。ゲームは起動しない。"""
import contextlib
import io
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "ingame"))
import save_compare  # noqa: E402

BEFORE = "5:ami_tram=4;25:ami_sidewalk=2;\n5:ami_tram=2;37:tree=1;\n"


class CompareTest(unittest.TestCase):
    def test_same_in_other_chunks_and_order(self):
        failed, _ = save_compare.compare(BEFORE, "37:tree=1;25:ami_sidewalk=2;\r\n5:ami_tram=6;\n")
        self.assertFalse(failed)

    def test_lost_object_is_named(self):
        failed, lines = save_compare.compare(BEFORE, "5:ami_tram=6;37:tree=1;")
        self.assertTrue(failed)
        self.assertIn("無くなった: ami_sidewalk（種類 25、2 → 0）", lines)

    def test_replaced_object(self):
        failed, lines = save_compare.compare(BEFORE, "5:ami_tram=5;25:ami_sidewalk=2;5:cobble=1;37:tree=1;")
        self.assertTrue(failed)
        self.assertIn("減った: ami_tram（種類 5、6 → 5）", lines)
        self.assertIn("増えた: cobble（種類 5、0 → 1）", lines)

    def test_empty_before_fails(self):
        self.assertTrue(save_compare.compare("", "")[0])
        self.assertTrue(save_compare.compare("37:tree=1;", "37:tree=1;")[0])


class OtherChecksTest(unittest.TestCase):
    LIST = ("type              name          nodes  size\n"
            "way               ami_tram         15      100\n"
            "crossing          ami_crossing_x    7       50\n")
    LOG = "Message: obj_reader_t::read_file(): a.pak\n"

    def test_object_missing_from_new_pak(self):
        failed, lines = save_compare.check_paks(self.LIST, self.LIST.replace("ami_crossing_x", "ami_crossing_y"))
        self.assertTrue(failed)
        self.assertEqual(["新しい版の pak に無い: crossing ami_crossing_x"], lines)
        self.assertFalse(save_compare.check_paks(self.LIST, self.LIST)[0])
        self.assertTrue(save_compare.check_paks("", "")[0])

    def test_laid_item_not_counted(self):
        items = "way ami_tram\nway ami_rail\ncrossing ami_crossing_x\n"
        failed, lines = save_compare.check_items(items, "5:ami_tram=1;")
        self.assertTrue(failed)
        self.assertEqual(["敷いたのに数に入っていない: way ami_rail"], lines)

    def test_power_and_vehicle(self):
        before = "26:powerline@1,2,0=1;26:powerline@2,2,0=1;vehicle:ami_ropeway_tram=1;5:ami_tram=1;"
        items = "way ami_tram tram_track\nway ami_power_66 power\nvehicle ami_ropeway_tram monorail_track\n"
        self.assertFalse(save_compare.check_items(items, before)[0])
        self.assertFalse(save_compare.compare(before, before)[0])
        # 電線の 1 升・車両の 1 両が欠けると落ちる
        for lost in ("26:powerline@2,2,0=1;", "vehicle:ami_ropeway_tram=1;"):
            self.assertTrue(save_compare.compare(before, before.replace(lost, ""))[0])
        # 前から数に入っていないときは check_items が落とす
        for lost in ("26:powerline@1,2,0=1;26:powerline@2,2,0=1;", "vehicle:ami_ropeway_tram=1;"):
            failed, lines = save_compare.check_items(items, before.replace(lost, ""))
            self.assertTrue(failed)
            self.assertIn("敷いたのに数に入っていない", lines[0])
        # 電線の升が送電線の数より少ないと落ちる
        two = items + "way ami_power_500 power\n"
        self.assertFalse(save_compare.check_items(two, before)[0])
        self.assertTrue(save_compare.check_items(two, before.replace("26:powerline@2,2,0=1;", ""))[0])
        # 送電線でない way は、電線の升があっても名前で見る
        self.assertTrue(save_compare.check_items("way ami_rail track\n", before)[0])

    def test_log_warning(self):
        self.assertFalse(save_compare.check_log(self.LOG)[0])
        self.assertTrue(save_compare.check_log(self.LOG + "Warning: Unknown rail 'ami_tram'\n")[0])
        self.assertTrue(save_compare.check_log("")[0])

    def test_main_exit_code(self):
        def run(after="5:ami_tram=1;", items="way ami_tram\n", new_list=self.LIST, log=self.LOG):
            texts = ["5:ami_tram=1;", after, items, self.LIST, new_list, log]
            with tempfile.TemporaryDirectory() as d:
                paths = []
                for i, text in enumerate(texts):
                    paths.append(os.path.join(d, str(i)))
                    with open(paths[-1], "w", encoding="utf-8") as f:
                        f.write(text)
                with contextlib.redirect_stdout(io.StringIO()):
                    return save_compare.main(paths)

        self.assertEqual(0, run())
        # 4 つの確かめのどれか 1 つが外れても 1
        self.assertEqual(1, run(after="5:ami_tram=2;"))
        self.assertEqual(1, run(new_list=self.LIST.replace("ami_crossing_x", "ami_crossing_y")))
        self.assertEqual(1, run(items="way ami_rail\n"))
        self.assertEqual(1, run(log=self.LOG + "Warning: Unknown rail 'ami_tram'\n"))
        self.assertEqual(0, run(log=self.LOG + "Warning: other pak's object\n"))


if __name__ == "__main__":
    unittest.main()
