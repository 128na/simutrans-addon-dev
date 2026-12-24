"""ホームの上屋の試し（#1320）の合成。uwaya.py のシートと今の低いホームを、同じ場面・同じ倍率で並べる（python。Blender は要らない）。

    python -X utf8 addons/ami/blender/study/uwaya_scene.py
出力（addons/ami/work/1320/uwaya/）: scene_<案>_x1.png・_x3.png、compare_x1.png・compare_x3.png（今の絵と全案を縦に）、
    catenary_x2.png（pak128 の架線柱との重なり）、ns_x3.png（南北）、single_x3.png（単独のマス）、island_x3.png（島式）
架線は AMI の壁なしの版（src/ の ami_wall_rail_center_catenary。梁と線だけで、柱は無い）。柱との重なりは pak128 の classic_catenary と steel_gantry で見る。
色は本体と同じく 8 段きざみに落とす。車両は pak128 の物なので、画像はコミットしない。
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from station_scene import REFS, Scene  # noqa: E402

OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "work", "1320", "uwaya"))
NAMES = {None: "今: 低いホームだけ", "A": "案 A: Y 形の柱と V 字の屋根（地方の幹線の駅）", "B": "案 B: 折板の平たい上屋（都市の駅）", "C": "案 C: 待合所だけ（田舎の駅）"}
AMI_CAT = "ami_wall_rail_center_catenary.dat"
N = 7


def stop(sc, i, j, plan, axis, side, kind):
    """ホーム 1 マス。side は 1 = 奥、-1 = 手前。kind は uwaya.py の KINDS"""
    west, east = kind in ("single", "west"), kind in ("single", "east")
    if plan:
        sc.cell(i, j, os.path.join(OUT, f"uwaya_{plan}.png"), (0 if axis == "ew" else 2) + (side < 0), ("single", "west", "mid", "east").index(kind),
                layer="back" if side > 0 else "front")
    else:
        if axis == "ns":
            west, east = east, west
        sc.platform(i, j, (axis == "ew") + 2 * east + 4 * west + (8 if side < 0 else 0))


def catenary(sc, i, j, axis="ew", kind="ami"):
    if kind == "ami":
        sc.dat(i, j, AMI_CAT, f"backimage[{axis}]", "back")
        sc.dat(i, j, AMI_CAT, f"frontimage[{axis}]", "front")
    else:
        png = os.path.join(REFS, "pak128", "infrastructure", "catenary_all", kind + ".png")
        for row, layer in ((1, "back"), (0, "front")):
            sc.cell(i, j, png, row, 1 if axis == "ew" else 0, off=(0, 0), layer=layer, size=128)


def kind_of(i, a, b):
    return "single" if a == b else "west" if i == a else "east" if i == b else "mid"


def scene(plan, cat="ami", cars=True):
    """東西の複線と相対式のホーム（5 マス）。奥の線路に 2 両、手前の線路に 3 両"""
    sc = Scene(N, 2)
    for i in range(N):
        for j in (0, 1):
            sc.way(i, j)
            if 1 <= i <= 5:
                stop(sc, i, j, plan, "ew", 1 if j == 0 else -1, kind_of(i, 1, 5))
            if cat:
                catenary(sc, i, j, kind=cat)
    if cars:
        for i, j in ((3, 0), (4, 0), (2, 1), (3, 1), (4, 1)):
            sc.vehicle(i, j, "W")
    return sc


def scene_ns(plan):
    sc = Scene(2, 5)
    for j in range(5):
        for i in (0, 1):
            sc.way(i, j, "ns")
            if 1 <= j <= 3:
                stop(sc, i, j, plan, "ns", 1 if i == 0 else -1, {1: "east", 2: "mid", 3: "west"}[j])
            catenary(sc, i, j, "ns")
    sc.vehicle(0, 2, "N")
    sc.vehicle(1, 2, "N")
    return sc


def scene_single(plan):
    sc = Scene(3, 2)
    for i in range(3):
        for j in (0, 1):
            sc.way(i, j)
            catenary(sc, i, j)
    stop(sc, 1, 0, plan, "ew", 1, "single")
    stop(sc, 1, 1, plan, "ew", -1, "single")
    return sc


def scene_island(plan):
    """島式: 奥の線路の手前のホームと、手前の線路の奥のホームが背中合わせ"""
    sc = Scene(5, 2)
    for i in range(5):
        for j in (0, 1):
            sc.way(i, j)
            stop(sc, i, j, plan, "ew", -1 if j == 0 else 1, kind_of(i, 0, 4))
            catenary(sc, i, j)
    sc.vehicle(2, 0, "W")
    sc.vehicle(2, 1, "W")
    return sc


def shot(sc, zoom=1):
    """8 段きざみに落とした絵（どの案も同じ範囲）"""
    im = sc.render(os.path.join(OUT, "_tmp.png")).point(lambda v: v & 0xF8)
    im = im.crop((0, 90, im.width, im.height))   # 上の空き地を落とす
    return im.resize((im.width * zoom, im.height * zoom), Image.NEAREST)


def label(im, text, size):
    font = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", size)
    out = Image.new("RGB", (im.width, im.height + size + 10), (30, 32, 36))
    out.paste(im, (0, size + 10))
    ImageDraw.Draw(out).text((8, 2), text, font=font, fill=(240, 240, 240))
    return out


def stack(ims, across=False):
    if across:
        out = Image.new("RGB", (sum(m.width for m in ims), max(m.height for m in ims)), (30, 32, 36))
    else:
        out = Image.new("RGB", (max(m.width for m in ims), sum(m.height for m in ims)), (30, 32, 36))
    p = 0
    for m in ims:
        out.paste(m, (p, 0) if across else (0, p))
        p += m.width if across else m.height
    return out


def main():
    plans = [p for p in NAMES if p is None or os.path.exists(os.path.join(OUT, f"uwaya_{p}.png"))]
    for zoom, size in ((1, 15), (3, 30)):
        ims = [label(shot(scene(p), zoom), NAMES[p], size) for p in plans]
        stack(ims).save(os.path.join(OUT, f"compare_x{zoom}.png"))
        for p, im in zip(plans, ims):
            im.save(os.path.join(OUT, f"scene_{p or 'now'}_x{zoom}.png"))
    for name, make in (("ns", scene_ns), ("single", scene_single), ("island", scene_island)):
        stack([label(shot(make(p), 3), NAMES[p], 20) for p in plans], True).save(os.path.join(OUT, f"{name}_x3.png"))
    rows = []
    for cat, text in (("elec_classiccatenary", "pak128 classic_catenary"), ("elec_steelgantry", "pak128 steel_gantry")):
        rows.append(stack([label(shot(scene(p, cat), 2), f"{NAMES[p]} + {text}", 20) for p in plans if p], True))
    stack(rows).save(os.path.join(OUT, "catenary_x2.png"))
    os.remove(os.path.join(OUT, "_tmp.png"))


if __name__ == "__main__":
    main()
