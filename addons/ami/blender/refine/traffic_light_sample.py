"""道路の信号機の見本のシートの入口（#824。見本のための試し描き。本番の render.py には入れていない）。

アドオンのディレクトリで:

    SHEET_ONLY=1 python -X utf8 ../../tools/blender/render_parallel.py --entry blender/refine/traffic_light_sample.py ami_sign_traffic_light[_jp_side|_jp_arm]

`SHEET_ONLY=1` のとき、シートは work/only/ami_sign_traffic_light.png に出て、src/ は変わらない（描画の並びは tools/blender/sheetlib/trafficlight3d.py）。
pak に組む・ゲームで撮るのは `blender/refine/traffic_light_pak.py <様式>` と `ingame/traffic_light_sample.sh`。
"""
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_BLENDER = os.path.dirname(_HERE)
sys.path.insert(0, os.path.join(_BLENDER, "..", "..", "..", "tools", "blender"))
sys.path.insert(0, _BLENDER)  # Blender の --python は、スクリプトのディレクトリを探す先に入れない

import sheetlib as R  # noqa: E402

SHEETS = {
    "ami_sign_traffic_light": lambda: R.trafficlight_sheet(R.sheet_path("ami_sign_traffic_light.png"), R.WORK),
    # 日本風の横配置の 2 案（歩行者用の灯器付き）。jp_side は柱の脇、jp_arm は腕で吊る
    "ami_sign_traffic_light_jp_side": lambda: R.trafficlight_sheet_jp(R.sheet_path("ami_sign_traffic_light_jp_side.png"), R.WORK, "jp_side"),
    "ami_sign_traffic_light_jp_arm": lambda: R.trafficlight_sheet_jp(R.sheet_path("ami_sign_traffic_light_jp_arm.png"), R.WORK, "jp_arm"),
}

if __name__ == "__main__":
    R.run_targets(SHEETS, list(SHEETS))
