"""ingame/median6_trial.py が撮った画面（work/1091/<SHOTS>/）を、見出しつきの 4 枚の見本に並べる（#1091）。addons/ami で流す。
出力: work/1091/1_now.jpg・2_plans.jpg・3_snow_dirs.jpg・4_junction.jpg"""
import os
import pathlib

from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent / "work" / "1091"
SRC = ROOT / os.environ.get("SHOTS", "shots")
FONT = "C:/Windows/Fonts/meiryo.ttc"
BAR = 34
PLAN = {"a": "A 低い生け垣だけ", "b": "B 低い生け垣＋丸い広葉樹（1 タイル 1 本）", "c": "C 並木（土の帯＋木、1 タイル 2 本）"}
S0 = {"ew": 127.7, "ns": 958.9}  # 分離帯の中心の画面の位置（東西は Y - X/2、南北は Y + X/2。--measure で路側線 2 本から出した）


def panel(name, w, h, k, text, center=(800, 500), marks=None, size=19):
    """画面の center のまわり w/k × h/k を最近傍で k 倍に。marks は [(横位置 v, 色, 字)]（道に沿う線を引く）"""
    im = Image.open(SRC / f"{name}.png").convert("RGB")
    x0, y0 = center[0] - w // k // 2, center[1] - h // k // 2
    im = im.crop((x0, y0, x0 + w // k, y0 + h // k)).resize((w // k * k, h // k * k), Image.NEAREST)
    out = Image.new("RGB", (w, h + BAR), (24, 26, 30))
    out.paste(im, (0, BAR))
    d = ImageDraw.Draw(out)
    d.text((8, 4), text, font=ImageFont.truetype(FONT, size), fill=(255, 255, 255))
    for v, col, t, at in marks or []:
        ns = name[-1] in "NS"
        s = S0["ns" if ns else "ew"] - 6.4 * v
        pts = []
        for px in (at, at + 170):
            fx = x0 + px / k
            fy = s - fx / 2 if ns else s + fx / 2
            pts.append((px, (fy - y0) * k + BAR))
        d.line(pts, fill=col, width=3)
        f = ImageFont.truetype(FONT, 18)
        tx, ty = pts[1][0] + 6, pts[1][1] - 12
        d.rectangle(d.textbbox((tx, ty), t, font=f), fill=(0, 0, 0))
        d.text((tx, ty), t, font=f, fill=col)
    return out


def grid(cols, panels, out, foot=None):
    w, h = panels[0].size
    rows = (len(panels) + cols - 1) // cols
    fh = 30 * len(foot or []) + (10 if foot else 0)
    im = Image.new("RGB", (cols * w + (cols - 1) * 6, rows * h + (rows - 1) * 6 + fh), (90, 90, 90))
    for i, p in enumerate(panels):
        im.paste(p, ((i % cols) * (w + 6), (i // cols) * (h + 6)))
    if foot:
        d = ImageDraw.Draw(im)
        d.rectangle((0, im.height - fh, im.width, im.height), fill=(24, 26, 30))
        for i, t in enumerate(foot):
            d.text((10, im.height - fh + 4 + 30 * i), t, font=ImageFont.truetype(FONT, 20), fill=(255, 230, 140))
    im.save(ROOT / out, quality=93)
    print(out, im.size)


GREEN, RED = (90, 255, 120), (255, 110, 90)
grid(2, [
    panel("summer_old_W", 800, 440, 2, "今の center_planter（東西）", marks=[(0, GREEN, "分離帯の中心", 90), (4.625, RED, "今の植栽の中心", 330)]),
    panel("summer_old_N", 800, 440, 2, "今の center_planter（南北）", marks=[(0, GREEN, "分離帯の中心", 90), (4.625, RED, "今の植栽の中心", 330)]),
    panel("summer_old_E", 800, 440, 2, "今の front_planter（東西）: 手前に側壁も立つ"),
    panel("summer_old_S", 800, 440, 2, "今の back_planter（南北）: 奥に側壁も立つ")], "1_now.jpg",
    ["測った値（タイル 1 辺 = 10、分離帯の中心 = 0）: 分離帯の半幅 1.685（芝 1.285）／ 路側線 3.37 ／ 今の植栽の帯 4.28〜4.98",
     "中心から 4.63（画面で約 30px）ずれて車線（3.37〜6.63）の中に立つ。端には道を横切る壁。twin は直線の絵が無く、置いても何も出ない"])
grid(2, [q for p in "abc" for q in (panel(f"summer_{p}x_W", 797, 470, 2, PLAN[p] + "・夏・東西"),
                                    panel(f"summer_{p}x_W", 797, 470, 4, PLAN[p][0] + " の拡大（2 倍寄り）"))], "2_plans.jpg")
grid(3, [q for p in "abc" for q in (panel(f"snow_{p}x_W", 530, 350, 2, f"{p.upper()} 雪・東西"), panel(f"snow_{p}x_N", 530, 350, 2, f"{p.upper()} 雪・南北"),
                                    panel(f"summer_{p}x_N", 530, 350, 2, f"{p.upper()} 夏・南北"))], "3_snow_dirs.jpg")
grid(2, [q for p in "abc" for q in (panel(f"summer_{p}x_JW", 797, 370, 2, f"{p.upper()}・X 右折車線の区画の手前で止める", (850, 520)),
                                    panel(f"summer_{p}y_JW", 797, 370, 2, f"{p.upper()}・Y 2 マス目まで先すぼまり", (850, 520)))]
     + [panel("snow_bx_JN", 797, 370, 2, "B・X 雪・南北", (750, 520)), panel("snow_by_JN", 797, 370, 2, "B・Y 雪・南北", (750, 520))], "4_junction.jpg")
