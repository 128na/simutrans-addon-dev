"""精細化のラウンドの、記録の下書きと比べ画像（#950）。Blender は使わない（combine.py が呼ぶ）。

記録の下書きは docs/records/<日付>_ami-<系統>-refine-round<n>.md。道具が書き直すのは BEGIN から END までの間だけで、
ほかの欄（案ごとの評価・選んだ組・落とした案など）は、作った後は触らない。
"""
import glob
import os
import re

BEGIN = "<!-- combine:begin 道具（combine.py）が書き直す。手で書き足さない -->"
END = "<!-- combine:end -->"


def record_path(records_dir, family, n, today):
    """その系統・ラウンドの下書き。前の日に作った物があれば、それ。"""
    slug = f"ami-{family.replace('_', '-')}-refine-round{n}"
    found = sorted(glob.glob(os.path.join(records_dir, f"????-??-??_{slug}.md")))
    return found[-1] if found else os.path.join(records_dir, f"{today}_{slug}.md")


def auto_block(family, n, leaves, targets, picks, base, times):
    lines = [BEGIN, "", f"- 系統: `{family}`（`addons/ami/blender/refine/`）。ラウンドの番号: {n}", f"- 土台のコミット: {base}", "",
             "| 観点 | 鍵 | 案 | 土台との差分 | 描いた対象 |", "|---|---|---|---|---|"]
    for vid, leaf in leaves.items():
        for cid, (label, diff) in leaf["cases"].items():
            text = repr(diff).replace("|", "\\|")
            lines.append(f"| {vid}（{leaf['label']}） | `{n}_{vid}_{cid}` | {label} | `{text}` | {' '.join(targets[vid])} |")
    lines += ["", "実行したコマンド（`addons/ami/` で）:", "", "```", f"python -X utf8 blender/refine/combine.py {family}"]
    if picks is not None:
        lines.append(f'python -X utf8 blender/refine/combine.py {family} "{picks}"')
    lines.append("```")
    if times:
        lines += ["", *(f"- {t}" for t in times)]
    lines += ["", END]
    return "\n".join(lines)


def _new_record(family, n, leaves, block, today):
    rows = [f"| {vid} | {cid} | {case[0]} | | |" for vid, leaf in leaves.items() for cid, case in leaf["cases"].items()]
    picks = [f"| {vid} | | | |" for vid in leaves]
    return "\n".join([
        f"# 作業ログ: {family} の精細化のラウンド {n}", "", f"（{today}）", "",
        "## 目的 / 発端", "", "## 意味の木", "", "## 観点と案", "",
        "## 案ごとの評価", "", "| 観点 | 案 | 名前 | 良い所 | 悪い所（欠陥・くどさ・そろい） |", "|---|---|---|---|---|", *rows, "",
        "## 選んだ組", "", "ユーザーの言葉（日付つき。言い換えない）:", "", "## 落とした案と理由", "",
        "| 観点 | 選んだ案 | 落とした案 | 理由 |", "|---|---|---|---|", *picks, "",
        "## 評価の表（前のラウンドと比べて）", "",
        "| 観点 | ① 欠陥 | ② 写実 | ③ くどさ | ④ そろい |", "|---|---|---|---|---|", *(f"| {vid}（組） | | | | |" for vid in leaves), "",
        "## 分かったこと（事実）", "", "## 推測・未確認事項", "",
        "## 確かめに使ったコマンド", "", block, "", "## 結果どうしたか", ""])


def write_record(path, family, n, leaves, block, today):
    """下書きを作るか、道具が持つ範囲だけを書き直す。(したこと, 知らせ) を返す。"""
    if not os.path.isfile(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf8", newline="\n") as f:
            f.write(_new_record(family, n, leaves, block, today))
        return "作った", []
    with open(path, encoding="utf8", newline="") as f:
        text = f.read()
    start, end = text.find(BEGIN), text.find(END)
    if start < 0 or end < start:
        return "触らなかった", [f"{path} に道具が書く範囲の印が無い（前のラウンドの記録なら ROUND を上げる）"]
    with open(path, "w", encoding="utf8", newline="") as f:
        f.write(text[:start] + block + text[end + len(END):])
    outside = text[:start] + text[end + len(END):]
    missing = [f"{vid}={cid}" for vid, leaf in leaves.items() for cid in leaf["cases"]
               if not re.search(rf"^\| {re.escape(vid)} \| {re.escape(cid)} \|", outside, re.M)]
    return "書き直した", [f"評価の表に行の無い案（手で足す）: {', '.join(missing)}"] if missing else []


def compare_image(panels, background, scale):
    """panels = [(ラベル, セルを並べた RGBA の絵か None)] を、ラベルを焼き込んで横に並べる。

    全部の絵に共通の、描いた所を囲む範囲を切り出し、最近傍で scale 倍（整数）にする。None は「描かれていない」の欄。
    """
    from PIL import Image, ImageChops, ImageDraw
    cleared = []
    for label, im in panels:
        if im is not None:
            key = ImageChops.difference(im.convert("RGB"), Image.new("RGB", im.size, (0xE7, 0xFF, 0xFF))).split()
            diff = ImageChops.lighter(ImageChops.lighter(key[0], key[1]), key[2]).point(lambda v: 0 if v == 0 else 255)
            im = im.copy()
            im.putalpha(ImageChops.darker(im.getchannel("A"), diff))
        cleared.append((label, im))
    boxes = [im.getchannel("A").getbbox() for _, im in cleared if im is not None]
    boxes = [b for b in boxes if b]
    box = (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))
    w, h = (box[2] - box[0]) * scale, (box[3] - box[1]) * scale
    probe = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    w = max(w, max(int(probe.textlength(label)) * 2 + 8 for label, _ in cleared))
    head, gap = 28, 8
    out = Image.new("RGB", (w * len(cleared) + gap * (len(cleared) - 1), head + h), (30, 30, 30))
    for i, (label, im) in enumerate(cleared):
        x = i * (w + gap)
        text = Image.new("RGB", (w // 2, head // 2), (30, 30, 30))
        ImageDraw.Draw(text).text((2, 1), label, fill=(255, 255, 255))
        out.paste(text.resize((text.width * 2, head), Image.NEAREST), (x, 0))
        if im is None:
            continue
        tile = im.crop(box)
        tile = tile.resize((tile.width * scale, tile.height * scale), Image.NEAREST)
        panel = Image.new("RGBA", (w, h), background)
        panel.alpha_composite(tile, (0, 0))
        out.paste(panel.convert("RGB"), (x, head))
    return out
