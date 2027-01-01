"""landmark_shots.sh が撮った画面を、ラベルを焼き込んで並べる（#2273）。

使い方: python -X utf8 ingame/landmark_compose.py <landmark_shots.sh の OUT>
画面は 1600x1000、等倍で飛んだタイルが中央に来る。足りない画面があれば、何も書かずに名前を出して終了コード 1。
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

TOWN_BOX = (350, 250, 1250, 750)
VILLAGE_BOX = (500, 350, 1300, 750)
DIRS_BOX = (350, 355, 1135, 755)  # 3 つ目の行（左下へ 128x64 ずつ）まで
HALF_BOX = (500, 300, 1100, 700)
BUS_BOX = (350, 280, 1130, 680)
TIMES = (("day", "昼"), ("snow", "雪"), ("night", "夜"))


def label(im, text):
    font = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 18)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, d.textlength(text, font=font) + 12, 28), fill=(0, 0, 0))
    d.text((6, 2), text, font=font, fill=(255, 255, 255))
    return im


def stack(images, vertical=True, gap=6):
    sizes = [i.size for i in images]
    w = max(s[0] for s in sizes) if vertical else sum(s[0] for s in sizes) + gap * (len(images) - 1)
    h = sum(s[1] for s in sizes) + gap * (len(images) - 1) if vertical else max(s[1] for s in sizes)
    out = Image.new("RGB", (w, h), (255, 255, 255))
    at = 0
    for im in images:
        out.paste(im, (0, at) if vertical else (at, 0))
        at += (im.height if vertical else im.width) + gap
    return out


def main(out):
    out = Path(out)
    missing = []

    def cut(rel, box, text, k=1):
        path = out / rel
        if not path.is_file():
            missing.append(rel)
            return Image.new("RGB", (1, 1))
        im = Image.open(path).convert("RGB").crop(box)
        if k != 1:
            im = im.resize((im.width * k, im.height * k), Image.NEAREST)
        return label(im, text)

    results = {}
    for name, title, box in (("town", "町家の通り", TOWN_BOX), ("village", "田園の里", VILLAGE_BOX)):
        results[name] = stack([stack([cut(f"{t}_before/{name}.png", box, f"{title}・{ja}・置く前"),
                                      cut(f"{t}_after/{name}.png", box, "置いた後")], False) for t, ja in TIMES])
    results["dirs"] = stack([cut(f"{t}_after/dirs.png", DIRS_BOX, f"向き 4 つ（左から 0〜3）・{ja}・2 倍", 2) for t, ja in TIMES])
    results["half"] = stack([cut(f"half/{n}.png", HALF_BOX, f"1/2・{ja}・置いた後") for n, ja in
                             (("town", "町家の通り"), ("village", "田園の里"), ("dirs", "向き"))], False)
    shots = sorted((out / "bus").glob("*.png"))
    if not shots:
        missing.append("bus/*.png")
    else:
        results["bus"] = stack([cut(f"bus/{p.name}", BUS_BOX, "手前をバスが通る") for p in shots])
    if missing:
        print("[landmark] 画面が足りない: " + " ".join(missing), file=sys.stderr)
        return 1
    for name, im in results.items():
        im.save(out / f"{name}.png")
        print(f"[landmark] {out / name}.png")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
