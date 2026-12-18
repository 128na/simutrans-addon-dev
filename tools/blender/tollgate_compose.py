"""料金所の見本（tollgate_sample.py の出力）を、ラベル付きの比べの画像にまとめる（#690）。

使い方（アドオンのディレクトリで）: python -X utf8 ../../tools/blender/tollgate_compose.py
入力: work/tollgate/<気候>/<版>_<面>.png。出力: work/tollgate/案<A|B>_<気候>.png（最近傍で 3 倍）。
案 A = road の way-object（道路の軸ごとに 1 枚。南北・東西。同じ向きの 2 車線は札の面が固定）、
案 B = roadsign（向き 4 枚。同じ向きの 2 車線は向きで札の面を選べる）。
"""
import os

from PIL import Image, ImageDraw, ImageFont

D = os.path.join(os.getcwd(), "work", "tollgate")
Z = 3
VARIANTS = [("staffed_opposite", "有人・1 車線ずつ"), ("staffed_same", "有人・同じ向き 2 車線"),
            ("etc_opposite", "ETC 専用・1 車線ずつ"), ("etc_same", "ETC 専用・同じ向き 2 車線")]
FACE = {"south": "南の面", "north": "北の面", "east": "東の面", "west": "西の面"}
FONT = ImageFont.truetype("C:/Windows/Fonts/YuGothM.ttc", 22)
SMALL = ImageFont.truetype("C:/Windows/Fonts/YuGothM.ttc", 18)


def bbox_all():
    box = None
    for cl in ("temperate", "snow"):
        for v, _ in VARIANTS:
            for f in FACE:
                b = Image.open(os.path.join(D, cl, f"{v}_{f}.png")).convert("RGBA").getbbox()
                box = b if box is None else (min(box[0], b[0]), min(box[1], b[1]), max(box[2], b[2]), max(box[3], b[3]))
    pad = 4
    return (box[0] - pad, box[1] - pad, box[2] + pad, box[3] + pad)


def sheet(plan, faces, climate, crop, out):
    cw, ch = (crop[2] - crop[0]) * Z, (crop[3] - crop[1]) * Z
    top, left = 70, 250
    W, H = left + cw * len(faces), top + ch * len(VARIANTS)
    bg = (214, 214, 214) if climate == "temperate" else (150, 160, 176)
    img = Image.new("RGB", (W, H), bg)
    dr = ImageDraw.Draw(img)
    dr.text((8, 6), f"案 {plan}（{'道路の way-object' if plan == 'A' else 'roadsign'}）・{'温暖' if climate == 'temperate' else '雪'}。1 マスは 256px のセルの最近傍 {Z} 倍", fill=(0, 0, 0), font=FONT)
    for c, (face, label) in enumerate(faces):
        dr.text((left + c * cw + 6, 40), label, fill=(0, 0, 0), font=SMALL)
    for r, (v, vlabel) in enumerate(VARIANTS):
        dr.text((8, top + r * ch + ch // 2 - 10), vlabel, fill=(0, 0, 0), font=SMALL)
        for c, (face, _) in enumerate(faces):
            im = Image.open(os.path.join(D, climate, f"{v}_{face}.png")).convert("RGBA").crop(crop)
            im = im.resize((cw, ch), Image.NEAREST)
            tile = Image.new("RGBA", im.size, bg + (255,))
            tile.alpha_composite(im)
            img.paste(tile.convert("RGB"), (left + c * cw, top + r * ch))
            dr.rectangle([left + c * cw, top + r * ch, left + (c + 1) * cw - 1, top + (r + 1) * ch - 1], outline=(120, 120, 120))
    img.save(out)
    print(out, img.size)


crop = bbox_all()
for climate in ("temperate", "snow"):
    # 案 A: way-object。道路の軸ごとに 1 枚（南北の道路は南の面に札、東西の道路は東の面に札。同じ向きの 2 車線は、この向きだけ）
    sheet("A", [("south", "南北の道路（札: 南の面）"), ("east", "東西の道路（札: 東の面）")], climate, crop,
          os.path.join(D, f"案A_{climate}.png"))
    sheet("B", [(f, f"向き: 札は{FACE[f]}") for f in FACE], climate, crop, os.path.join(D, f"案B_{climate}.png"))
