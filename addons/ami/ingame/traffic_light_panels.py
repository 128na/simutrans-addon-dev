"""信号機の見本（#824）の確認用の画像を作る（Pillow だけ。ゲームも Blender も使わない）。

    python -X utf8 ingame/traffic_light_panels.py <出力のフォルダ> <様式>=<シート>=<撮影のフォルダ> ...   （様式は v1（前）・jp_side（案 1）・jp_arm（案 2）。この順に行になる）

シート = work/only/<様式のシート>.png、撮影のフォルダ = ingame/traffic_light_sample.sh の OUT（様式ごと）。出力（パネルごとにラベル付き。ラベルは Pillow の既定の字体で日本語が出ないので英数字）:
    sheet_<様式>_i0-3.png・sheet_<様式>_i4-7.png  シートの 32 枚（行 = 状態の組 g0〜g3、列 = 向きの番号。タイルの菱形つき。等倍の 3 倍）
    game_<気候>_<組>.png            ゲームの画面。行 = 様式、列 = 十字 C・直線 A・角 NE（画面の中央を 2 倍）。気候は t = 温暖、s = 雪
    closeup_<気候>_g0.png           十字 C の寄り（4 倍）。列 = 様式
    game_yellow_<気候>.png          黄の十字（組 g3・g2。3 倍）。行 = 様式
"""
import os
import sys

from PIL import Image, ImageDraw

TRANSPARENT = (231, 255, 255)
CELL = 256


def cell_view(im, r, c, scale):
    box = (56, 30, 200, 164)
    bg = Image.new("RGBA", (CELL, CELL), (110, 150, 100, 255))
    ImageDraw.Draw(bg).polygon([(128, 96), (192, 128), (128, 160), (64, 128)], outline=(70, 100, 70, 255))
    src = im.crop((c * CELL, r * CELL, (c + 1) * CELL, (r + 1) * CELL)).convert("RGBA")
    px = src.load()
    for y in range(CELL):
        for x in range(CELL):
            if px[x, y][:3] == TRANSPARENT:
                px[x, y] = (0, 0, 0, 0)
    bg.alpha_composite(src)
    out = bg.crop(box).resize(((box[2] - box[0]) * scale, (box[3] - box[1]) * scale), Image.NEAREST).convert("RGB")
    ImageDraw.Draw(out).text((4, 4), f"g{r} idx{c}", fill=(255, 255, 0))
    return out


def grid(images, cols):
    w, h = images[0].size
    rows = (len(images) + cols - 1) // cols
    m = Image.new("RGB", (w * cols, h * rows))
    for i, im in enumerate(images):
        m.paste(im, ((i % cols) * w, (i // cols) * h))
    return m


def shot(path, label, box=(132, 250, 572, 520), k=2):
    im = Image.open(path).convert("RGB").crop(box)
    im = im.resize((im.width * k, im.height * k), Image.NEAREST)
    ImageDraw.Draw(im).text((4, 4), label, fill=(255, 255, 0))
    return im


LABEL = {"v1": "before(v1 vertical)", "jp_side": "plan1 jp_side", "jp_arm": "plan2 jp_arm"}


def main():
    out = sys.argv[1]
    styles = []
    for a in sys.argv[2:]:
        name, sheet, shots = a.split("=", 2)
        styles.append((name, sheet, shots))
    os.makedirs(out, exist_ok=True)
    for name, sheet, _ in styles:
        im = Image.open(sheet)
        for part, cols in (("i0-3", range(0, 4)), ("i4-7", range(4, 8))):
            grid([cell_view(im, r, c, 3) for r in range(4) for c in cols], 4).save(os.path.join(out, f"sheet_{name}_{part}.png"))
    names = {"t": "temperate", "s": "snow"}
    for p in "ts":
        for g, state in (("g0", "EW green"), ("g1", "NS green")):
            tiles = [shot(os.path.join(sh, f"{p}_{g}_{s}.png"), f"{LABEL[n]} {names[p]} {g} ({state}) {s}") for n, _, sh in styles for s in ("C", "A", "NE")]
            grid(tiles, 3).save(os.path.join(out, f"game_{p}_{g}.png"))
        grid([shot(os.path.join(sh, f"{p}_g0_C.png"), f"{LABEL[n]} {names[p]} g0 C", box=(192, 300, 452, 470), k=4) for n, _, sh in styles], len(styles)).save(os.path.join(out, f"closeup_{p}_g0.png"))
        grid([shot(os.path.join(sh, f"{p}_{g}_C.png"), f"{LABEL[n]} {names[p]} {g} ({s}) C", box=(192, 300, 452, 470), k=3)
              for n, _, sh in styles for g, s in (("g3", "NS yellow"), ("g2", "EW yellow"))], 2).save(os.path.join(out, f"game_yellow_{p}.png"))


if __name__ == "__main__":
    main()
