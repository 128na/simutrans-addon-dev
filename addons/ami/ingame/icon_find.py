"""icon_capture.sh が撮った道具のメニューの絵から、名前の物のボタンの位置（列・行）を探す（#1211）。

物の dat の icon=> が指すシートのセル（左上の 32px）と、メニューの絵のボタンを比べる。並びが変わっても追える。
見つからない・2 か所が同じくらい似ているときは、理由を出して 1 で終わる。

使い方（Blender で。アドオンのディレクトリで）:
  blender -b --factory-startup --python-exit-code 1 --python ingame/icon_find.py -- <メニューの絵のフォルダ> <名前:メニュー> ...
出力は 1 件ごとに「[find] 名前 メニュー 列 行」の行。名前は ami_ を除いた物の名前。メニューの絵は 2 倍の menu_<メニュー>.png。
"""
import glob
import os
import sys

import bpy
import numpy as np

ICON = 32
CELL = 256  # シートのセル（アイコンは左上の 32px）
MAX_DIFF = 0.002  # 同じ絵なら差は 0（screen_color）。これより違えば別の絵（目当てのボタンがメニューに無い）
MARGIN = 0.005    # 次に似ているボタンとの差がこれより小さければ、決められない


def load(path):
    """上の行から並ぶ RGBA（0〜1）"""
    img = bpy.data.images.load(os.path.abspath(path))
    w, h = img.size
    x = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(x)
    bpy.data.images.remove(img)
    return np.flipud(x.reshape(h, w, 4))


def screen_color(x):
    """ゲームの撮影の色にした値（pak は各色 5 ビットで持ち、撮影は下位を 0 で 8 ビットに戻す。同じ絵の差が 0 になる）"""
    return (np.round(x * 255).astype(np.int32) & 0xF8).astype(np.float32) / 255


def icon_refs():
    """物の名前 → (シート, 行, 列)。dat の icon=> の行から"""
    refs = {}
    for path in glob.glob(os.path.join("src", "*.dat")):
        name = ref = None
        with open(path, encoding="utf8") as f:
            for line in [*f, "---"]:
                line = line.strip()
                if line.startswith("-"):
                    if name and ref:
                        refs[name] = ref
                    name = ref = None
                elif line.lower().startswith("name="):
                    name = line[5:].strip()
                elif line.lower().startswith("icon=>"):
                    sheet, row, col = line[6:].strip().split(",")[0].rsplit(".", 2)
                    ref = (sheet, int(row), int(col))
    return refs


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    folder, wanted = args[0], [a.split(":") for a in args[1:]]
    refs, sheets, menus, failed, used = icon_refs(), {}, {}, [], {}
    for name, menu in wanted:
        if "ami_" + name not in refs:
            failed.append(f"{name}: src/*.dat に icon=> のある ami_{name} が無い")
            continue
        sheet, row, col = refs["ami_" + name]
        if sheet not in sheets:
            sheets[sheet] = load(os.path.join("src", sheet + ".png"))
        icon = sheets[sheet][row * CELL:row * CELL + ICON, col * CELL:col * CELL + ICON]
        # makeobj が透明にする色と、アルファの無いピクセルは比べない
        rgb = np.round(icon[..., :3] * 255).astype(int)
        opaque = (icon[..., 3] > 0.99) & ~np.all(rgb == (231, 255, 255), -1)
        if not opaque.any():
            failed.append(f"{name}: 比べる画素が無い（{sheet} の {row}.{col}）")
            continue
        if menu not in menus:
            menus[menu] = load(os.path.join(folder, f"menu_{menu}.png"))[::2, ::2]
        m = menus[menu]
        top = m.shape[0] % ICON  # タイトルの帯の高さ（窓の残りは 32px の倍数）
        want = screen_color(icon[..., :3])
        scores = sorted(
            (float(np.abs(m[top + r * ICON:top + (r + 1) * ICON, c * ICON:(c + 1) * ICON, :3] - want)[opaque].mean()), c, r)
            for r in range((m.shape[0] - top) // ICON) for c in range(m.shape[1] // ICON))
        best, second = scores[0], scores[1]
        if best[0] > MAX_DIFF or second[0] - best[0] < MARGIN:
            failed.append(f"{name}: menu_{menu}.png で決められない（1 位 {best[1]}:{best[2]} 差 {best[0]:.3f}、"
                          f"2 位 {second[1]}:{second[2]} 差 {second[0]:.3f}）")
            continue
        place = (menu, best[1], best[2])
        if place in used:
            failed.append(f"{name}: {used[place]} と同じ位置 {best[1]}:{best[2]}（menu_{menu}.png）")
            continue
        used[place] = name
        print(f"[find] {name} {menu} {best[1]} {best[2]} (差 {best[0]:.3f}、次 {second[0]:.3f})")
    for text in failed:
        print(f"[find] NG {text}")
    if failed:
        sys.exit(1)


main()
