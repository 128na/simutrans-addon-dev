"""lane_shapes_survey.nut で撮った画像（<フォルダ>/<x|f|b>_<形>.png）の中央を切り出し、形ごとに 元の高速道路 | 手前側 | 奥側 を並べた 1 枚にする（#1088）。
使い方: python -X utf8 ingame/lane_shapes_sheet.py <撮ったフォルダ> <出力 png> [切り出しの幅 高さ]"""
import os
import sys
from PIL import Image, ImageDraw

src, out = sys.argv[1], sys.argv[2]
cw, ch = (int(sys.argv[3]), int(sys.argv[4])) if len(sys.argv) > 4 else (260, 170)
which = sys.argv[5] if len(sys.argv) > 5 else "all"
names = [f"M{m:02d}" for m in range(16)] + ["C", "S1", "S2", "S3", "S4"]
if which != "all":
    a, b = map(int, which.split(":"))
    names = names[a:b]
NAMES = {"M00": "no link", "M01": "N", "M02": "E", "M03": "N+E (curve)", "M04": "S", "M05": "N+S", "M06": "E+S (curve)", "M07": "N+E+S (T)",
         "M08": "W", "M09": "N+W (curve)", "M10": "E+W", "M11": "N+E+W (T)", "M12": "S+W (curve)", "M13": "N+S+W (T)", "M14": "E+S+W (T)", "M15": "cross",
         "C": "diagonal", "S1": "slope NS 1", "S2": "slope EW 1", "S3": "slope NS 2", "S4": "slope EW 2"}
KINDS = os.environ.get("KINDS", "xfb")  # x=元の高速道路・f=手前側・b=奥側（s・t は SIS の 1lane の F・B）
cols = 1  # 1 形が 1 行（元の高速道路 | 手前側 | 奥側）
rows = len(names)
W = cols * len(KINDS) * cw
H = rows * (ch + 16)
img = Image.new("RGB", (W, H), "white")
d = ImageDraw.Draw(img)
for k, n in enumerate(names):
    r, c = divmod(k, cols)
    for j, w in enumerate(KINDS):
        im = Image.open(f"{src}/{w}_{n}.png").convert("RGB")
        iw, ih = im.size
        box = (322 - cw // 2, 385 - ch // 2, 322 + cw // 2, 385 + ch // 2)  # 撮った場所のタイルは、画像の (322, 395) あたりに出る（ゲームの表示の中心は画面の下寄り）
        img.paste(im.crop(box), ((c * len(KINDS) + j) * cw, r * (ch + 16) + 16))
    d.text((c * len(KINDS) * cw + 4, r * (ch + 16) + 2), f"{n} {NAMES[n]}   [ex | front | back]", fill="black")
img.save(out)
print(out, img.size)
