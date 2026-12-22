"""scrops/ の切り出しから、案 A・B を並べた比較画像（等倍と 3 倍の拡大）を 2 枚作る。"""
from PIL import Image, ImageDraw, ImageFont

F = ImageFont.truetype("C:/Windows/Fonts/meiryo.ttc", 22)
H = ImageFont.truetype("C:/Windows/Fonts/meiryob.ttc", 28)


def sheet(out, title, rows):
    w, rh = 1520, 276
    S = Image.new("RGB", (w, 84 + rh * len(rows)), "white")
    d = ImageDraw.Draw(S)
    d.text((10, 6), title, font=H, fill="black")
    d.text((10, 46), "案 A: 2 本の間も砂利", font=F, fill="black")
    d.text((770, 46), "案 B: 道床を分けて地面を見せる", font=F, fill="black")
    for i, (label, name, (zx, zy)) in enumerate(rows):
        y = 84 + i * rh
        d.text((10, y + 2), label, font=F, fill="black")
        for col, (a, b) in enumerate((("a", "as"), ("b", "bs"))):
            pre = b if name.startswith("snow:") else a
            n = name.split(":")[-1]
            c = Image.open(f"scrops/{pre}_{n}_1x.png").convert("RGB")
            x = col * 760 + 10
            S.paste(c, (x, y + 32))
            d.rectangle((x + zx, y + 32 + zy, x + zx + 137, y + 32 + zy + 79), outline=(255, 230, 0))
            S.paste(c.crop((zx, zy, zx + 138, zy + 80)).resize((414, 240), Image.NEAREST), (x + 326, y + 32))
    S.save(out, quality=92)
    print(out, S.size)


sheet("ami1103_sample_1.jpg", "#1103 複線の見本（値 13）: すれ違い（左が等倍、右が黄色の枠の 3 倍）", [
    ("直線（夏）", "straight", (30, 50)),
    ("直線（雪）", "snow:straight", (30, 50)),
    ("画面で横向きの斜め（列車の重なり順に注目）", "hdiag", (80, 110)),
    ("画面で縦向きの斜め", "diagV", (0, 120)),
    ("角（車両の張り出しと跳び）", "corner19", (108, 90)),
    ("2 段の坂", "slope2", (176, 110)),
])
sheet("ami1103_sample_2.jpg", "#1103 複線の見本: 分岐と、今の線路・壁・架線・基盤との重なり（直していない）", [
    ("T 字", "tee", (180, 40)),
    ("十字", "cross", (90, 90)),
    ("今の 1 本の線路への切り替わり", "joint", (90, 60)),
    ("奥の壁（左は架線なし・右は架線つき）", "wall1", (100, 70)),
    ("手前の壁と架線", "wall2", (150, 90)),
    ("今の基盤の版の線路への切り替わり", "base", (20, 30)),
])
