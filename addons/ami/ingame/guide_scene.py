"""説明書の場面の図（release/guide/*.png のうち、手順の図でないもの。#1965）の、撮る場所・切り出す枠・名札の表と、描き込み。

撮り直しは ingame/guide.sh に図の名前を渡す（アドオンのディレクトリで）。このファイルは guide.sh と guide_scene.sh が呼ぶ:
    python -X utf8 ingame/guide_scene.py names                      図の名前を空白区切りで出す
    python -X utf8 ingame/guide_scene.py plan [名前...]             起動ごとに 1 行「組|NUT|画面|待つ秒|撮る指定 …」
    python -X utf8 ingame/guide_scene.py check <組> <敷いた返り値のログ>   敷けなかった所があれば終了コード 1
    python -X utf8 ingame/guide_scene.py draw <撮った画像のフォルダ> [名前...]  release/guide/ に書く

切り出す枠は、撮った画面の左上からの画素。画面の大きさと拡大率（ZOOM は gui.set_zoom の番号。3 が等倍）と組なので、変えたら測り直す。
敷き方（NUT）を変えると場面がずれるので、撮った画像を開いて、名札の指す先と画面の端を見る。
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ADDON = os.path.dirname(HERE)
OUT = os.path.join(ADDON, "release", "guide")


class Shot:
    """1 回の撮影。(x, y) は飛ぶタイル、month は撮る月（0 は進めない）、crop は切り出しの左上"""

    def __init__(self, sid, x, y, crop, zoom=3, month=0, snow=False):
        self.sid, self.x, self.y, self.crop, self.zoom, self.month, self.snow = sid, x, y, crop, zoom, month, snow


class Group:
    """1 回の起動で撮る図。images は {図の名前: (大きさ, [(Shot, 貼る左上, 切り出す大きさ)], 名札)}。
    wait は敷いてから撮るまでの秒（建設中の絵や、車両が着くのを待つ）。ignore は、敷けなくてよい行の正規表現"""

    def __init__(self, key, nut, screen, images, wait=0, ignore=None):
        self.key, self.nut, self.screen, self.images, self.wait, self.ignore = key, nut, screen, images, wait, ignore

    def shots(self, names):
        seen = {}
        for n, img in self.images.items():
            if n in names:
                for shot, _, _ in img.parts:
                    seen[shot.sid] = shot
        # 月は進む一方なので、月の順に。雪（降雪側に敷き足す）は最後
        return sorted(seen.values(), key=lambda s: (s.snow, s.month))


class Image_:
    def __init__(self, size, parts, labels=(), background=(255, 255, 255)):
        self.size, self.parts, self.labels, self.background = size, parts, list(labels), background


def one(size, shot, labels=()):
    return Image_(size, [(shot, (0, 0), size)], labels)


class Tag:
    """左下や右上の名札。box は図の画素の (左, 上, 右, 下)"""

    def __init__(self, box, text, size, fill=(0, 0, 0), color=(255, 255, 255), border=None, width=2, bold=False):
        self.box, self.text, self.size, self.fill, self.color = box, text, size, fill, color
        self.border, self.width, self.bold = border, width, bold


class Callout(Tag):
    """赤い枠の名札と、指す先の丸への線"""

    def __init__(self, box, text, point):
        super().__init__(box, text, 26, (255, 255, 255), (0, 0, 0), (140, 0, 30), 3, True)
        self.point = point


def groups():
    paddy_crop = (970, 548)
    seasons = (("春（4・5月）", 4, (0, 0), 158), ("夏（6～9月）", 7, (806, 0), 159), ("秋（10・11月）", 10, (0, 406), 186),
               ("冬（12～3月）", 12, (806, 406), 172))
    parts, labels = [], []
    for i, (text, month, at, w) in enumerate(seasons):
        parts.append((Shot("paddy_%d" % month, 178, 801, paddy_crop, month=month), at, (800, 400)))
        labels.append(Tag((at[0], at[1] + 366, at[0] + w, at[1] + 400), text, 22))
    parts.append((Shot("paddy_snow", 690, 801, paddy_crop, month=12, snow=True), (403, 812), (800, 400)))
    labels.append(Tag((403, 1178, 449, 1212), "雪", 22))
    onsen_labels = [
        Tag((0, 0, 1350, 56), "", 26, (255, 255, 255)),
        Tag((12, 10, 1030, 46), "温泉街と参道の完成の例（敷き方は readme の「温泉街の橋」「参道の鳥居」）", 28, (255, 255, 255), (0, 0, 0), bold=True),
        Callout((93, 297, 220, 334), "木の小橋", (222, 384)),
        Callout((503, 167, 574, 204), "旅館", (685, 351)),
        Callout((713, 247, 951, 283), "石段（2 段の坂）", (955, 441)),
        Callout((1053, 120, 1236, 156), "社殿と手水舎", (1265, 196)),
        Callout((1093, 397, 1276, 433), "朱塗りの鳥居", (1065, 341)),
        Callout((403, 657, 501, 693), "反り橋", (555, 551)),
    ]
    dark = (30, 30, 30)
    side_labels = [Tag((51, 519, 371, 563), "左下の側は「右」の版", 29, (255, 255, 255), (0, 0, 0), dark, bold=True),
                   Tag((810, 58, 1131, 103), "右上の側は「左」の版", 29, (255, 255, 255), (0, 0, 0), dark, bold=True)]
    return [
        # 建物が建ち上がり、列車とバスが置かれた後の絵にするので待つ
        Group("onsen", "ingame/mountain_resort_sample.nut", "3456x1944",
              {"onsen": Image_((1350, 896), [(Shot("onsen", 211, 201, (790, 400)), (0, 56), (1350, 840))], onsen_labels)},
              wait=150),
        Group("field", "ingame/field_sample.nut", "2400x1400",
              {"field": one((1400, 780), Shot("field", 312, 772, (532, 404), month=10))}),
        Group("paddy_hasa", "ingame/paddy_hasa_sample.nut", "2400x1400",
              {"paddy_hasa": one((1400, 750), Shot("paddy_hasa", 305, 705, (522, 350), month=10),
                                 [Tag((0, 716, 153, 750), "秋のはさ掛け", 20)])}),
        # 敷いた後は早送りになる。機体が駐機場に着いて止まるまで待つ
        Group("side_bridge_ew", "ingame/side_bridge_sample.nut", "2400x1400",
              {"side_bridge_ew": one((1260, 620), Shot("side_bridge_ew", 123, 507, (600, 460), zoom=2), side_labels)},
              wait=100),
        Group("dozo", "ingame/dozo_sample.nut", "2400x1400",
              {"dozo": one((1000, 380), Shot("dozo", 108, 309, (580, 540), month=10))}),
        Group("slope_house", "ingame/slope_house_sample.nut", "1600x1000",
              {"slope_house": one((800, 450), Shot("slope_house", 104, 303, (440, 320)))}, wait=90),
        Group("farmhouse", "ingame/farmhouse_sample.nut", "2400x1400",
              {"farmhouse": one((1000, 380), Shot("farmhouse", 108, 309, (524, 512), month=10))}),
        # tree083（pak128 の木）は、木なしの地図では公共事業者でないと植えられない（game.sh は 0 番のプレイヤーで流す）。
        # 図に写らない区画なので、置けなくてよい
        Group("cedar", "ingame/cedar_sample.nut", "2400x1400",
              {"cedar": one((1000, 467), Shot("cedar", 50, 731, (799, 438), zoom=5, month=10)),
               "cedar_snow": one((1000, 467), Shot("cedar_snow", 562, 731, (799, 438), zoom=5, month=10, snow=True))},
              ignore=r"^tree083 .*Trees disabled"),
        Group("paddy", "ingame/countryside_sample.nut", "2400x1400",
              {"paddy": Image_((1606, 1212), parts, labels)}),
    ]


def names():
    return [n for g in groups() for n in g.images]


def select(only):
    unknown = [n for n in only if n not in names()]
    if unknown:
        sys.exit("[guide] 知らない名前: %s\n使える名前: %s" % (" ".join(unknown), " ".join(names())))
    return set(only or names())


def plan(only):
    for g in groups():
        shots = g.shots(only)
        if shots:
            print("|".join([g.key, g.nut, g.screen, str(g.wait),
                            " ".join("%s:%d:%d:%d:%d:%d" % (s.sid, s.x, s.y, s.zoom, s.month, s.snow) for s in shots)]))


def check(key, log):
    """game.sh の返り値の行（{"result":"ok…"} か "check…"）を見る。game.sh は敷けなくても 0 で終わるので、ここで止める"""
    group = next(g for g in groups() if g.key == key)
    with open(log, encoding="utf-8", errors="replace") as f:
        results = [line for line in f if line.startswith('{"result"')]
    if not results:
        sys.exit("[guide] 敷いた返り値が無い: " + log)
    for line in results:
        value = line.split('"result":', 1)[1].strip().rstrip("}").strip('"')
        first, *rest = value.split("\\n")
        if first == "ok":
            continue
        bad = [r for r in rest if r and not (group.ignore and re.search(group.ignore, r))]
        if first != "check" or bad:
            sys.exit("[guide] 敷けなかった所がある（%s）: %s" % (key, "; ".join(bad[:10]) or value))


def draw_tag(d, tag):
    from guide import font  # 手順の図と同じ字（メイリオ）
    if isinstance(tag, Callout):
        x0, y0, x1, y1 = tag.box
        px, py = tag.point
        start = (min(max(px, x0 + 12), x1 - 12), y0 if py < y0 else y1)
        d.line([start, tag.point], fill=tag.border, width=3)
        d.ellipse([px - 7, py - 7, px + 7, py + 7], fill=tag.border, outline=(255, 255, 255), width=2)
    x0, y0, x1, y1 = tag.box
    d.rectangle([x0, y0, x1 - 1, y1 - 1], fill=tag.fill, outline=tag.border, width=tag.width)
    d.text(((x0 + x1) // 2, (y0 + y1) // 2), tag.text, font=font(tag.size, tag.bold), anchor="mm", fill=tag.color)


def draw(shots, only):
    from PIL import Image, ImageDraw
    os.makedirs(OUT, exist_ok=True)
    for g in groups():
        for name, img in g.images.items():
            if name not in only:
                continue
            sheet = Image.new("RGB", img.size, img.background)
            for shot, at, size in img.parts:
                with Image.open(os.path.join(shots, shot.sid + ".png")) as screen:
                    if "%dx%d" % screen.size != g.screen:
                        sys.exit("[guide] 画面の大きさが指定（%s）と違う: %s（%dx%d）" % ((g.screen, shot.sid) + screen.size))
                    x, y = shot.crop
                    if x + size[0] > screen.width or y + size[1] > screen.height:
                        sys.exit("[guide] 切り出す枠が画面の外: %s（画面 %dx%d）" % (shot.sid, screen.width, screen.height))
                    sheet.paste(screen.convert("RGB").crop((x, y, x + size[0], y + size[1])), at)
            d = ImageDraw.Draw(sheet)
            for tag in img.labels:
                draw_tag(d, tag)
            path = os.path.join(OUT, name + ".png")
            sheet.save(path, optimize=True)
            print("[guide] %s %dx%d %d B" % (os.path.relpath(path, ADDON), sheet.width, sheet.height, os.path.getsize(path)))


def main():
    cmd, args = sys.argv[1], sys.argv[2:]
    if cmd == "names":
        print(" ".join(names()))
    elif cmd == "plan":
        plan(select(args))
    elif cmd == "check":
        check(args[0], args[1])
    elif cmd == "draw":
        draw(args[0], select(args[1:]))
    else:
        sys.exit("[guide] 知らない指定: " + cmd)


if __name__ == "__main__":
    main()
