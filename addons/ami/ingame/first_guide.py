"""配布の zip の「はじめての敷き方」の 1 頁（release/guide/first.png。#1497）を組む。撮り直しは ingame/first_guide.sh。

    python -X utf8 ingame/first_guide.py <撮った画像のフォルダ>
道具の名前は release/text/ja_ami.tab から引く（名前を変えたら撮り直す）。敷き方を変えたら、ここの文と docs/player-guide.md の
「はじめての敷き方」もそろえる。
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ADDON = os.path.dirname(HERE)
TEXTS = os.path.join(ADDON, "release", "text", "ja_ami.tab")
OUT = os.path.join(ADDON, "release", "guide", "first.png")
CROP = (450, 280, 1150, 700)  # 1600x900 の画面の中央を切り出す
W, H = CROP[2] - CROP[0], CROP[3] - CROP[1]
TEXT_H = 262  # 画像の下の説明の高さ
TITLE_H = 76
FONT = "C:/Windows/Fonts/meiryo.ttc"
BOLD = "C:/Windows/Fonts/meiryob.ttc"


def names():
    """ja_ami.tab の {物の名前: 日本語名（末尾の（AMI）を除く）}"""
    with open(TEXTS, encoding="utf8") as f:
        lines = [s.rstrip("\r\n") for s in f]
    return {lines[i]: lines[i + 1].replace("\\n", "").removesuffix("（AMI）") for i in range(len(lines) - 1) if lines[i].startswith("ami_")}


def wrap(d, font, text, width):
    """text を画像の幅 width に収まる行に分ける（日本語は字の単位で折る。行の先頭に「、」「。」「」」は置かない）"""
    lines, cur = [], ""
    for ch in text:
        if d.textlength(cur + ch, font=font) > width and ch not in "、。」）":
            lines.append(cur)
            cur = ""
        cur += ch
    return lines + [cur]


def panels(n):
    def t(key):
        return "「%s」" % n[key]

    return [
        ("track", "1. 複線の線路",
         ["奥（北か西）: %s" % t("ami_rail_ballast_base_back"),
          "手前（南か東）: %s の順に、" % t("ami_rail_ballast_base_front"),
          "隣り合う 2 列に引く。",
          "同じ所に %s と" % t("ami_wall_rail_back_catenary"),
          "%s を重ねる（電化される）。" % t("ami_wall_rail_front_catenary"),
          "アイコンの字は、奥が「後」、手前が「前」。",
          "「基盤」は、コンクリートの床と壁を重ねる線路の版。"],
         [((0.79, 0.12), "奥（北）"), ((0.14, 0.74), "手前（南）")]),
        ("crossing", "2. 踏切",
         ["線路を敷いた後に、道路（%s など）を" % t("ami_road_local"),
          "横切らせて引く。踏切は自動で付く。"], []),
        ("station", "3. 駅（平らな直線。ホームは OTRP のみ）",
         ["2 本の線路の同じ区間で、壁を「鉄道 架線の撤去」で外し、",
          "%s を張る" % t("ami_wall_rail_center_catenary"),
          "（途中に張ると架線だけになる）。",
          "奥の線を西の端から建て、次に手前の線を建てる。",
          "西の端は %s、" % t("ami_rail_footbridge"),
          "続くマスは %s。" % t("ami_rail_platform_canopy"),
          "%s はホームの隣の空き地に建てる。" % t("ami_rail_station")], []),
        ("viaduct", "4. 高架（2 本の線のそれぞれで）",
         ["1. 地形の道具で、1 段の坂を 2 マス続けて 2 段上げる。",
          "2. %s などで坂の上まで引く。" % t("ami_rail_ballast_base_back"),
          "3. 坂の上の次のマスから %s を引く。" % t("ami_rail_ballast_elev_back"),
          "4. 基盤の版で、坂の上のマスから高架の最初の 1 マスまで引く。",
          "手前の線は（手前）。壁は坂と高架に重ね、下の地面に",
          "%s（路面軌道のメニュー）を敷く。" % t("ami_pier_rail")], []),
        ("road", "5. 幹線道路（4 車線）",
         ["奥: %s" % t("ami_road_trunk_base_back"),
          "手前: %s の順に引く。" % t("ami_road_trunk_base_front"),
          "壁は %s と %s。" % (t("ami_wall_road_back"), t("ami_wall_road_front_divider")),
          "交差点の手前で分離帯を止めたら、止めた所から",
          "%s を続けて引く。" % t("ami_wall_road_clear").replace("。壁の隣に置いて端の壁を隠す", "")], []),
    ]


def main(argv):
    src = argv[0]
    font, head, title = ImageFont.truetype(FONT, 19), ImageFont.truetype(BOLD, 26), ImageFont.truetype(BOLD, 34)
    rows = 3
    page = Image.new("RGB", (W * 2, TITLE_H + (H + TEXT_H) * rows), "white")
    d = ImageDraw.Draw(page)
    d.text((16, 14), "AMI のはじめての敷き方", font=title, fill="black")
    items = panels(names())
    for i, (key, caption, lines, tags) in enumerate(items):
        x, y = (i % 2) * W, TITLE_H + (i // 2) * (H + TEXT_H)
        page.paste(Image.open(os.path.join(src, key + ".png")).convert("RGB").crop(CROP), (x, y))
        for (fx, fy), label in tags:
            p = (x + int(W * fx), y + int(H * fy))
            box = d.textbbox(p, label, font=head, anchor="mm")
            d.rectangle((box[0] - 6, box[1] - 4, box[2] + 6, box[3] + 4), fill="black")
            d.text(p, label, font=head, fill="yellow", anchor="mm")
        d.text((x + 12, y + H + 6), caption, font=head, fill="black")
        rows_ = [part for line in lines for part in wrap(d, font, line, W - 28)]
        if H + 44 + len(rows_) * 29 > H + TEXT_H:
            sys.exit(f"[first_guide] {caption} の説明が枠の高さを超える: {len(rows_)} 行")
        for j, line in enumerate(rows_):
            d.text((x + 12, y + H + 44 + j * 29), line, font=font, fill="black")
        d.rectangle((x, y, x + W - 1, y + H + TEXT_H - 1), outline=(150, 150, 150))
    x, y = W, TITLE_H + 2 * (H + TEXT_H)
    tips = ["線を引くときは、Ctrl を押しながら引く。",
            "1 マスだけ敷くときは、Ctrl を押しながら同じマスを",
            "2 回クリックする（OTRP は、先に設定の",
            "「prohibit one tile way」のチェックを外す）。",
            "（奥）（手前）は、南北の線なら西が奥・東が手前、",
            "東西の線なら北が奥・南が手前。",
            "画面の右上が北。",
            "壁は Ctrl を押さずに重ねる。",
            "道具は、線路は鉄道のメニュー、道路は道路のメニュー。",
            "ほかの敷き方と注意は、zip の ami_readme.txt と、",
            "公開の「敷き方の詳しい説明」の頁。"]
    d.text((x + 24, y + 24), "覚えておくこと", font=head, fill="black")
    for j, line in enumerate(tips):
        d.text((x + 24, y + 80 + j * 34), line, font=font, fill="black")
    d.rectangle((x, y, x + W - 1, y + H + TEXT_H - 1), outline=(150, 150, 150))
    page.save(OUT, optimize=True)
    print(OUT, page.size)


if __name__ == "__main__":
    main(sys.argv[1:])
