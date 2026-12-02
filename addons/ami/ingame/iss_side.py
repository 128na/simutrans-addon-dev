"""iss と AMI の撮った画面を左右に並べる（#447）。
使い方: python -X utf8 ingame/iss_side.py <撮影フォルダ> <出力 PNG> <名前>... [--crop x0,y0,x1,y1] [--scale n]
<撮影フォルダ>/iss_<名前>.png（左）と ami_<名前>.png（右）を、名前ごとに 1 行で縦に並べる。ラベルは付けない（左が iss、右が AMI）。
"""

import sys
from PIL import Image


def main():
    args = sys.argv[1:]
    crop = None
    scale = 1
    if "--crop" in args:
        i = args.index("--crop")
        crop = tuple(int(v) for v in args[i + 1].split(","))
        del args[i : i + 2]
    if "--scale" in args:
        i = args.index("--scale")
        scale = int(args[i + 1])
        del args[i : i + 2]
    src, out, names = args[0], args[1], args[2:]
    rows = []
    for n in names:
        pair = []
        for side in ("iss", "ami"):
            im = Image.open(f"{src}/{side}_{n}.png").convert("RGB")
            if crop:
                im = im.crop(crop)
            if scale != 1:
                im = im.resize((im.width * scale, im.height * scale), Image.NEAREST)
            pair.append(im)
        rows.append(pair)
    w = rows[0][0].width
    h = rows[0][0].height
    sheet = Image.new("RGB", (w * 2 + 4, (h + 4) * len(rows)), (255, 0, 255))
    for k, (a, b) in enumerate(rows):
        sheet.paste(a, (0, k * (h + 4)))
        sheet.paste(b, (w + 4, k * (h + 4)))
    sheet.save(out)
    print(out, sheet.size)


main()
