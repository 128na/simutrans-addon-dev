"""祭りの場面の前後（左が前、右が後）を 1 枚に並べる。撮る台本は festival.nut。

使い方（addons/ami で）: python -X utf8 docs/2278/compose.py <撮影のフォルダ> <出力の png>
撮影のフォルダは day/・night/・snow/・half/ に before.png と after.png（1600×1000）を持つ。
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

BOX = (300, 200, 1540, 960)   # 等倍の切り抜き（参道の入口からやぐらまで）
BAND, GAP = 40, 12
ROWS = (("day", "昼・等倍"), ("night", "夜・等倍"), ("snow", "雪・等倍"), ("half", "昼・1/2"))


def crop(path, half):
    im = Image.open(path).convert("RGB")
    if not half:
        return im.crop(BOX)
    # 1/2 は画面の中心を軸に同じ範囲が半分になる
    return im.crop(tuple(c // 2 + o // 2 for c, o in zip(BOX, (800, 500, 800, 500))))


def main(src, out):
    font = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 24)
    w, h = BOX[2] - BOX[0], BOX[3] - BOX[1]
    heights = [BAND + (h // 2 if d == "half" else h) for d, _ in ROWS]
    sheet = Image.new("RGB", (w * 2 + GAP, sum(heights) + GAP * (len(ROWS) - 1)), "white")
    draw = ImageDraw.Draw(sheet)
    y = 0
    for (d, label), height in zip(ROWS, heights):
        for i, (name, when) in enumerate((("before", "祭りの前"), ("after", "祭りの後"))):
            x = i * (w + GAP)
            draw.text((x + 8, y + 4), f"{when}（{label}）", font=font, fill="black")
            pic = crop(os.path.join(src, d, name + ".png"), d == "half")
            sheet.paste(pic, (x + (w - pic.width) // 2, y + BAND))
        y += height + GAP
    sheet.save(out, optimize=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
