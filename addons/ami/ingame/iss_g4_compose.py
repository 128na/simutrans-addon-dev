"""群 4 の画像: iss の .ai の隠しレイヤーの描き出しと、AMI のゲームの画面を左右に並べる（#447）。
使い方（アドオンのディレクトリで）: python -X utf8 ingame/iss_g4_compose.py <描き出しの置き場> <出力フォルダ>
<描き出しの置き場> には、先に tools/iss_ai_layers.py（リポジトリの根から）の次の 2 つで作った PNG を置く:
  render <iss_ai_layers>/util_intersection <置き場>/inter_fill.png --layers 1 --scale 0.5 --bg 60,70,80
  render <iss_ai_layers>/util_round_about2 <置き場>/ra2_plan.png --layers 2-0,2-1 --scale 0.6 --bg 60,70,80
出力: g4_intersection_fill_vs_ami.png（左が塗りの層の等角のセル、右が AMI の交差点）と g4_roundabout2_plan_iss.png（配置作成用の平面図だけ）。
"""

import sys

from PIL import Image


def main():
    sp, out = sys.argv[1], sys.argv[2]
    h = 700
    cells = (
        Image.open(f"{sp}/inter_fill.png").convert("RGB").crop((1010, 1080, 1530, 1870))
    )
    ami = Image.open("docs/marking187_temperate_X4.png").convert("RGB")
    a = cells.resize((round(cells.width * h / cells.height), h), Image.LANCZOS)
    b = ami.resize((round(ami.width * h / ami.height), h), Image.LANCZOS)
    sheet = Image.new("RGB", (a.width + b.width + 4, h), (255, 0, 255))
    sheet.paste(a, (0, 0))
    sheet.paste(b, (a.width + 4, 0))
    sheet.save(f"{out}/g4_intersection_fill_vs_ami.png")
    Image.open(f"{sp}/ra2_plan.png").convert("RGB").save(
        f"{out}/g4_roundabout2_plan_iss.png"
    )


main()
