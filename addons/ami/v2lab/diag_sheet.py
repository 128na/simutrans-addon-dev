"""diag_shots.py の画面から、斜めの幅の 3 案を並べた比較の画像を作る（#517）。

  python -X utf8 addons/ami/v2lab/diag_sheet.py

出力は v2lab/docs/diag_width_compare.png（上から: 縦の斜めの等倍、同じ所の境の 3 倍、横の斜めの境の 3 倍）。
"""
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
SHOTS = os.path.join(HERE, "work", "diag_shots")
LABELS = {"a": "(a) 実寸のまま", "b": "(b) 全部 1/√2", "c": "(c') 道床・まくらぎだけ 1/√2、レールは実寸"}
# 行: (見出し, 画面の名前の頭, 切り抜き, 拡大)
ROWS = [("画面で縦の斜め → 直線（等倍）", "v", (640, 260, 1060, 700), 1),
        ("同じ境の 3 倍", "v", (820, 510, 960, 620), 3),
        ("画面で横の斜め → 直線の境の 3 倍", "h", (1070, 285, 1210, 395), 3)]


def main():
    font = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 18)
    w, gap, head = 420, 12, 30
    heights = [(b[3] - b[1]) * z for _, _, b, z in ROWS]
    out = Image.new("RGB", (3 * w + 2 * gap, head + sum(h + head for h in heights)), (255, 255, 255))
    d = ImageDraw.Draw(out)
    for j, v in enumerate("abc"):
        d.text((j * (w + gap), 4), LABELS[v], fill=(0, 0, 0), font=font)
    y = head
    for (title, prefix, box, zoom), h in zip(ROWS, heights):
        d.text((0, y + 4), title, fill=(0, 0, 0), font=font)
        y += head
        for j, v in enumerate("abc"):
            im = Image.open(os.path.join(SHOTS, f"{prefix}_{v}.png")).convert("RGB").crop(box)
            out.paste(im.resize((im.width * zoom, im.height * zoom), Image.NEAREST), (j * (w + gap), y))
        y += h
    path = os.path.join(HERE, "docs", "diag_width_compare.png")
    out.save(path)
    print(path, out.size)


if __name__ == "__main__":
    main()
