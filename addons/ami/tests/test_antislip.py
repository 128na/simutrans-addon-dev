"""急な坂の滑り止め舗装（#2105）。antislip.py を直してシートを描き直し忘れないこと"""
import sys
import unittest
from unittest import mock

import numpy as np

from test_sidewalk_weeds import ROUNDING_PIXELS, STUBS, TOOLS, specials
from test_worn_road import CELL, rgba


class AntislipSheetTest(unittest.TestCase):
    def test_committed_sheet_matches_the_current_code(self):
        """アイコンとカーソル（左上の 2 セル）は icons.py が描くので比べない"""
        with mock.patch.dict(sys.modules, {n: mock.MagicMock() for n in STUBS}), mock.patch.object(sys, "path", [TOOLS] + sys.path):
            import antislip
        out = antislip.make_sheet(rgba("ami_road_general").astype(np.uint8), specials()).astype(int)
        diff = (out != rgba("ami_mark_antislip")).any(-1)
        diff[:CELL, :2 * CELL] = False
        self.assertLessEqual(int(diff.sum()), ROUNDING_PIXELS, "描き直すと画素が変わる")


if __name__ == "__main__":
    unittest.main()
