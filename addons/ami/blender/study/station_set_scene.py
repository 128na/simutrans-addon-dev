"""駅の試し（#1320）の、上屋・駅舎・跨線橋を組んだ 1 つの駅の場面。今の絵（低いホームだけ）と案を上下に並べる（python。Blender は要らない）。

    python -X utf8 addons/ami/blender/study/station_set_scene.py
シートは work/1320/game/（uwaya.py A・ekisha.py a・kosen.py B が書く。ゲームで建てる物と同じ）。出力は work/1320/station/ の
station_<summer|snow|night>_x1.png・_x3.png（上 = 今、下 = 案）、crop_*（見直し用の拡大）と、手前の車両の窓の見える割合（標準出力）。
ゲームで建てるためのセルの対応表 work/1320/game/cells.md も書く。

架線は pak128 の classic_catenary。AMI の在来線の架線は、柱が壁に付く版（ami_wall_rail_*_catenary）と、柱の無い梁だけの版（center）で、
壁の無い柱つきの版が無い。地面の絵と車両も pak128 の物なので、画像はコミットしない。夜は近似（station_scene.py）。
"""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from station_scene import HERE, REFS, Scene

WORK = os.path.normpath(os.path.join(HERE, "..", "..", "work", "1320"))
GAME, OUT = os.path.join(WORK, "game"), os.path.join(WORK, "station")
FONT = "C:/Windows/Fonts/meiryo.ttc"
N = 7                       # 線路の長さ（マス）
FAR, NEAR, HOUSE, ROAD = 0, 1, 2, 3      # 行: 奥の線路・手前の線路・駅舎・道路
AT_BRIDGE, AT_HOUSE = 4, 2
CAT = os.path.join(REFS, "pak128", "infrastructure", "catenary_all", "elec_classiccatenary.png")
SEASONS = (("summer", "夏", {}), ("snow", "雪", {"snow": True}), ("night", "夜", {"night": True}))


def station(plan, canopy=True, cars=True, catenary=True, **kw):
    sc = Scene(N, 4, ground=True, **kw)
    snow = int(sc.snow)
    for i in range(N):
        sc.way(i, FAR)
        sc.way(i, NEAR)
        sc.way(i, ROAD, name="ami_road_local")
        for j, face in ((FAR, 0), (NEAR, 8)):
            if catenary:
                sc.cell(i, j, CAT, 1, 1, off=(0, 0), layer="back", size=128)
                sc.cell(i, j, CAT, 0, 1, off=(0, 0), layer="front", size=128)
            if not 1 <= i <= N - 2:
                continue
            layout = 1 | (4 if i == 1 else 0) | (2 if i == N - 2 else 0) | face
            if plan and i == AT_BRIDGE:
                for row, layer in enumerate(("back", "front")):
                    sc.cell(i, j, os.path.join(GAME, "kosen.png"), 2 * snow + row, layout, layer=layer)
            elif plan and canopy:
                sc.cell(i, j, os.path.join(GAME, "uwaya.png"), snow, layout, layer="front" if face else "back")
            else:
                sc.platform(i, j, layout)
    if plan:
        sc.cell(AT_HOUSE, HOUSE, os.path.join(GAME, "ekisha.png"), snow, 0)
    if cars:
        # 半マスおきに連ねた 1 本の列車。前の車両ほど東
        for k in range(5):
            sc.vehicle(3 + k // 2, FAR, "W", shift=(32 * (k % 2), 16 * (k % 2)))
        for k in range(5):
            sc.vehicle(2 + k // 2, NEAR, "W", shift=(32 * (k % 2), 16 * (k % 2)))
    return sc


def shot(sc):
    im = sc.render(os.path.join(OUT, "_tmp.png"))
    return im.crop((132, 98, im.width - 4, im.height - 62))    # 駅が大きく写る範囲


def crops(name, im, zoom=6):
    """見直し用: 4 つに切った拡大"""
    w, h = im.width // 2, im.height // 2
    for k in range(4):
        x, y = (k % 2) * w, (k // 2) * h
        im.crop((x, y, x + w, y + h)).resize((w * zoom, h * zoom), Image.NEAREST).save(os.path.join(OUT, f"crop_{name}_{k + 1}.png"))


def label(im, text, zoom):
    bar = 22 * zoom
    out = Image.new("RGB", (im.width * zoom, im.height * zoom + bar), (30, 32, 36))
    out.paste(im.resize((im.width * zoom, im.height * zoom), Image.NEAREST), (0, bar))
    ImageDraw.Draw(out).text((8 * zoom, zoom), text, font=ImageFont.truetype(FONT, 14 * zoom), fill=(245, 245, 245))
    return out


def stack(ims):
    out = Image.new("RGB", (max(i.width for i in ims), sum(i.height for i in ims)))
    y = 0
    for im in ims:
        out.paste(im, (0, y))
        y += im.height
    return out


def window_ratio():
    """手前の列車の窓（青い画素）と側面が、上屋でどれだけ残るか。架線を外し、上屋のマスだけに 1 両ずつ置いて数える"""
    def row(plan, cars):
        sc = Scene(3, 1)
        for i in range(3):
            sc.way(i, 0)
            if plan:
                sc.cell(i, 0, os.path.join(GAME, "uwaya.png"), 0, 9, layer="front")
            if cars:
                for h in (0, 1):
                    sc.vehicle(i, 0, "W", shift=(32 * h, 16 * h))
        return np.array(sc.render(os.path.join(OUT, "_tmp.png"))).astype(int)

    bare, car = row(False, False), row(False, True)
    top = row(True, True)
    hull = (bare != car).any(axis=2)
    blue = hull & (car[..., 2] > car[..., 0] + 40)
    keep = (top == car).all(axis=2)
    print(f"[窓] 青い窓の画素 {int((blue & keep).sum())} / {int(blue.sum())}、車両の全部の画素 {int((hull & keep).sum())} / {int(hull.sum())}")


def checks():
    """見直し用: 南北の線路の駅（check_ns_*）、駅舎の 4 向き（check_house_*）、上屋の端・単独・島式（check_canopy_*）"""
    for key, _, kw in SEASONS[:2]:
        snow = int(bool(kw))
        sc = Scene(4, 6, ground=True, **kw)
        for j in range(6):
            for i, face in ((0, 0), (1, 8)):
                sc.way(i, j, "ns")
                for row, layer in ((1, "back"), (0, "front")):
                    sc.cell(i, j, CAT, row, 0, off=(0, 0), layer=layer, size=128)
                layout = (2 if j == 5 else 0) | (4 if j == 0 else 0) | face
                if j == 2:
                    for row, layer in enumerate(("back", "front")):
                        sc.cell(i, j, os.path.join(GAME, "kosen.png"), 2 * snow + row, layout, layer=layer)
                else:
                    sc.cell(i, j, os.path.join(GAME, "uwaya.png"), snow, layout, layer="front" if face else "back")
            sc.way(3, j, "ns", name="ami_road_local")
            if j in (3, 4):
                for i in (0, 1):
                    sc.vehicle(i, j, "N")
        sc.cell(2, 4, os.path.join(GAME, "ekisha.png"), snow, 1)
        sc.render(os.path.join(OUT, f"check_ns_{key}.png"), zoom=3)
        sc = Scene(8, 1, ground=True, **kw)
        for k in range(4):
            sc.cell(2 * k, 0, os.path.join(GAME, "ekisha.png"), snow, k)
        sc.render(os.path.join(OUT, f"check_house_{key}.png"), zoom=3)
        sc = Scene(7, 2, ground=True, **kw)
        for i in range(7):
            for j, face in ((0, 8), (1, 0)):          # 島式（背中合わせ）と、単独のマス
                sc.way(i, j)
                layout = 1 | face | (6 if i in (0, 6) else (4 if i == 1 else 0) | (2 if i == 5 else 0))
                sc.cell(i, j, os.path.join(GAME, "uwaya.png"), snow, layout, layer="front" if face else "back")
        sc.render(os.path.join(OUT, f"check_canopy_{key}.png"), zoom=3)


def write_cells():
    """ゲームで建てるときのセルの対応表（game/cells.md）。シートに絵があるかも確かめる"""
    import sys
    sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..", "..", "..", "tools", "blender")))
    from platform_layout import platform_is_front

    def cell(sheet, row, col):
        im = Image.open(os.path.join(GAME, sheet)).convert("RGBA").crop((col * 256, row * 256, col * 256 + 256, row * 256 + 256))
        a = np.array(im)
        full = (a[..., 3] > 0) & (a[..., :3] != (231, 255, 255)).any(axis=2)
        return f"({row}, {col})" if full.any() else "なし"

    def name(layout):
        cut = [t for bit, t in ((2, "南・東"), (4, "北・西")) if layout & bit]
        return f"{'東西' if layout & 1 else '南北'}・{'手前' if layout & 8 else '奥'}・{'と'.join(cut) + 'の端が切れる' if cut else '両端が続く'}"

    out = ["# 駅の試し（#1320）のセルの対応表", "",
           "- どのシートも 1 セル 256px、pak128。表の値は（行, 列）で、dat では `<シート>.<行>.<列>,-64,-96`（オフセットはどれも同じ）",
           "- 夏は dat の季節の番号 0、雪は 1。キーは `backimage[layout][0][0][0][0][季節]`・`frontimage[…]`（ami_rail_platform.dat と同じ形）",
           "- どの絵にも低いホームの床が入っている（ami_rail_platform と重ねない）。平地の 0〜15 だけ",
           "- 夜に光る特殊色（窓 #57656F、灯り・戸 #E3E3FF）と会社の色（帯・駅名の板）はシートに入っている",
           "- kosen.png だけ RGBA。橋が地面に落とす影が、奥の絵の黒の半透明（A = 88）。ほかの 2 枚は #E7FFFF が透明の RGB", "",
           "## uwaya.png（上屋。16 列 × 2 行）", "", "layout 0〜7 は backimage だけ、8〜15 は frontimage だけ。", "",
           "| layout | 向き | 絵 | 夏 | 雪 |", "|---|---|---|---|---|"]
    for lay in range(16):
        kind = "frontimage" if platform_is_front(lay) else "backimage"
        out.append(f"| {lay} | {name(lay)} | {kind} | {cell('uwaya.png', 0, lay)} | {cell('uwaya.png', 1, lay)} |")
    out += ["", "## kosen.png（跨線橋。16 列 × 4 行）", "", "どの layout も backimage と frontimage の両方が要る。1 マスで線路 1 本分（橋の半分）。向かい合うホームに 2 マス並べると、タイルの境でつながる。",
            "橋は、東西の線路ではマスの西の側、南北の線路では北の側にある。向かいのマスも同じ側なので、ずらさずに建てる。", "",
            "| layout | 向き | 夏 backimage | 夏 frontimage | 雪 backimage | 雪 frontimage |", "|---|---|---|---|---|---|"]
    for lay in range(16):
        out.append(f"| {lay} | {name(lay)} | " + " | ".join(cell("kosen.png", r, lay) for r in range(4)) + " |")
    out += ["", "## ekisha.png（駅舎。4 列 × 2 行）", "", "backimage だけ。1 マス。向きは車庫の layout と同じ回し方（0 から順に 90 度ずつ）。", "",
            "| layout | 入口の向き | 駅（ホーム）の側 | 夏 | 雪 |", "|---|---|---|---|---|"]
    for lay, (door, side) in enumerate((("南", "北"), ("東", "西"), ("北", "南"), ("西", "東"))):
        out.append(f"| {lay} | {door} | {side} | {cell('ekisha.png', 0, lay)} | {cell('ekisha.png', 1, lay)} |")
    with open(os.path.join(GAME, "cells.md"), "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(out) + "\n")


def main():
    os.makedirs(OUT, exist_ok=True)
    window_ratio()
    for key, name, kw in SEASONS:
        pair = [(f"今: 低いホームだけ（{name}）", shot(station(False, **kw))), (f"案: 上屋・駅舎・跨線橋（{name}）", shot(station(True, **kw)))]
        for zoom in (1, 3):
            stack([label(im, text, zoom) for text, im in pair]).save(os.path.join(OUT, f"station_{key}_x{zoom}.png"))
        crops(key, pair[1][1])
    checks()
    write_cells()
    os.remove(os.path.join(OUT, "_tmp.png"))


if __name__ == "__main__":
    main()
