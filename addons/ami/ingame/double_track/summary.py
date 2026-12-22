"""#1103 の調べのまとめ画像 2 枚（長辺 1600px）を crops/ の等倍の切り出しから作る。"""
from PIL import Image, ImageDraw, ImageFont

W = 1600
F = "C:/Windows/Fonts/meiryo.ttc"
big, mid, small = ImageFont.truetype(F, 34), ImageFont.truetype(F, 24), ImageFont.truetype(F, 20)


def panel(name, box, scale):
    c = Image.open(f"crops/{name}_1x.png").convert("RGB").crop(box)
    return c.resize((c.width * scale, c.height * scale), Image.NEAREST)


def sheet(path, title, lead, rows):
    """rows: [(行の見出し, [(名前, 切り出し, 倍率, 説明)])]"""
    S = Image.new("RGB", (W, 2400), "white")
    d = ImageDraw.Draw(S)
    d.text((20, 10), title, font=big, fill="black")
    y = 62
    for line in lead:
        d.text((20, y), line, font=small, fill=(60, 60, 60))
        y += 30
    for head, items in rows:
        y += 12
        d.rectangle([0, y, W, y + 38], fill=(230, 236, 245))
        d.text((20, y + 4), head, font=mid, fill="black")
        y += 48
        x, h = 20, 0
        for name, box, scale, cap in items:
            p = panel(name, box, scale)
            S.paste(p, (x, y))
            for i, line in enumerate(cap.split("\n")):
                d.text((x, y + p.height + 4 + i * 26), line, font=small, fill="black")
            h = max(h, p.height + 8 + 26 * (cap.count("\n") + 1))
            x += p.width + 20
        y += h
    S.crop((0, 0, W, y + 12)).save(path, quality=92)
    print(path, W, y + 12)


HD = (20, 118, 230, 175)
sheet("summary_1_value.jpg", "#1103 調べ ① 値の比べ（1 マスに複線）",
      ["ピンクの線 = その値で 2 本の線路（レール）が来る位置。下の灰色の線路は今の 1 本の絵（本番の絵ではない）。",
       "値は OTRP の「車両の寄せ」（1/64 マス単位・相対の方式）。撮影は pak128 等倍、拡大は最近傍。"],
      [("画面で横向きの斜め（線路の間隔がいちばん詰まる向き）ですれ違う",
        [("o08_hdiagmeet", HD, 3, "値 8: 間隔 約8px。手前の列車が奥の窓まで隠す"),
         ("o13_hdiagmeet", HD, 3, "値 13: 間隔 約13px。かぶるのは屋根の裾だけ")]),
       ("直線の駅ですれ違う",
        [("o08_stM", (150, 120, 320, 230), 4, "値 8: 2 本に見えるが詰まる"),
         ("o13_stM", (150, 120, 320, 230), 4, "値 13: 列車の間に地面の帯が見える")]),
       ("画面で縦向きの斜め（値 13）",
        [("o13_diag", (0, 130, 130, 240), 4, "中心は線路の位置に合う\n（左右の平均の誤差は 0.3px 以内）")])])

sheet("summary_2_breaks.jpg", "#1103 調べ ② きれいに見える所・崩れる所（値 13）",
      ["直線・縦向きの斜め・1 段の坂は、車両が線路の位置に乗る（直線の中心のずれは測定で 0.7px 以内）。",
       "下は崩れる所。「絵で直す」の欄は本番の絵での対応の見込み（推測）。"],
      [("本体の作りで、絵では直せない",
        [("o13_hdiagmeet", (20, 118, 170, 175), 4, "横向きの斜め: 2 本の列車の描く順が\n車両ごとに入れ替わる"),
         ("o13_meet5", (20, 20, 150, 130), 4, "角（直線↔斜め）: 向きを変えた車両の\n後ろが対向の線路へ張り出す"),
         ("o13_curve1", (60, 100, 180, 200), 4, "角では車両が約6px（値8は約4px）\n跳ぶ（画素で測定）")]),
       ("絵で直す（複線専用の絵を描けば直る見込み）",
        [("o13_stA", (130, 110, 320, 220), 3, "ホーム: 奥の線路がホームに載る → 縁を下げる"),
         ("o13_portalE", (70, 60, 250, 190), 3, "坑口: 奥の線路が中の段に載る → 口を広げる")]),
       ("未確認: 橋・トンネルの中（スクリプトで敷くと寄せが入らず、手操作が要る）",
        [("o13_bridge", (170, 110, 320, 220), 3, "橋の上では車両が寄らず中央に戻る\n（スクリプトの敷き直しは橋を飛ばすため。\n本体の不具合ではない）")])])
