"""多マスの建物のシートを、ゲームと同じ位置と順で 1 棟に合成する（#1921。見本・確かめ用。ゲームは起動しない）。

アドオンのフォルダ（addons/ami/）で:

    python -X utf8 checks/compose_building.py ami_hangar_3x3                  # 全部の向きを横に並べる → work/compose/ami_hangar_3x3.png
    python -X utf8 checks/compose_building.py ami_hangar_3x3 --layout 1 --snow --size 256 --out x.png

dat の dims と backimage・frontimage（高さ 0・コマ 0）を読み、タイル (x, y) を画面の ((x - y) * 64, (x + y) * 32)（256 は 2 倍）に、奥のタイルから
奥の絵 → 手前の絵の順に置く。dat の位置の値は、その大きさの画素のまま足す（src256/ の値は 2 倍で書かれている）。地面は単色。
"""
import argparse
import os
import re

from PIL import Image

import sweep_overlay as S

KEY = re.compile(r"^(back|front)image\[(\d+)\]\[(\d+)\]\[(\d+)\]\[(\d+)\]")
GAP = 8  # 向きどうしの間と、まわりの余白


def compose(d, layout, season):
    """建物 d（dat のキーと値）の向き layout を、背景が透明の画像にする"""
    keys = [m for m in (KEY.match(k) for k in d) if m and int(m.group(2)) == layout]
    if not keys:
        raise ValueError("向き %d の絵が無い" % layout)
    if any(int(m.group(5)) for m in keys):
        raise ValueError("高さが 2 段以上の絵は合成できない")  # AMI の建物に無い。黙って下の段だけを出さない
    dims = [int(v) for v in d.get("dims", "1,1").split(",")]
    w, h = (dims[1], dims[0]) if layout % 2 else (dims[0], dims[1])
    # 本体（makeobj）は、季節 1 の絵を 1 つでも持つ建物では、そのキーが無い升の雪の絵を空にする。持たない建物だけが夏の絵を使う
    snow = season and any(re.match(KEY.pattern + r"\[\d+\]\[1\]", k) for k in d)
    draws = []
    for x, y in sorted(((x, y) for x in range(w) for y in range(h)), key=lambda t: (t[0] + t[1], t[0])):
        for side in ("back", "front"):
            key = "%simage[%d][%d][%d][0][0]" % (side, layout, y, x)
            if snow and key + "[1]" not in d:
                continue
            ref = S.ref_of(d, key, 1 if snow else 0)
            if not ref:
                continue
            name, r, c, ox, oy = ref
            a = S.sheet(name)
            if a is None:
                raise ValueError("シートが無い: %s（%s）" % (name, S.SRC))
            cell = 256 * S.K
            part = a[r * cell:(r + 1) * cell, c * cell:(c + 1) * cell]
            draws.append((Image.fromarray(part), (x - y) * 64 * S.K + ox, (x + y) * 32 * S.K + oy))
    if not draws:
        raise ValueError("向き %d の絵が無い" % layout)
    cell = 256 * S.K
    x0, y0 = min(x for _, x, _ in draws), min(y for _, _, y in draws)
    out = Image.new("RGBA", (max(x for _, x, _ in draws) - x0 + cell, max(y for _, _, y in draws) - y0 + cell))
    for im, x, y in draws:
        out.alpha_composite(im, (x - x0, y - y0))
    return out.crop(out.getbbox())


def lineup(d, layouts, season):
    """向きを横に並べて、地面の色の上に置く（下の端をそろえる）"""
    ims = [compose(d, n, season) for n in layouts]
    out = Image.new("RGBA", (sum(i.width for i in ims) + GAP * (len(ims) + 1), max(i.height for i in ims) + GAP * 2), (*S.BG[season], 255))
    x = GAP
    for im in ims:
        out.alpha_composite(im, (x, out.height - GAP - im.height))
        x += im.width + GAP
    return out.convert("RGB")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("name", help="建物の名前（dat の name）")
    ap.add_argument("--layout", type=int, help="向き（既定は全部）")
    ap.add_argument("--snow", action="store_true")
    ap.add_argument("--size", type=int, choices=(128, 256), default=128)
    ap.add_argument("--out", help="既定 work/compose/<名前>.png")
    a = ap.parse_args()
    S.set_size(a.size)
    d = S.read_objs().get(a.name)
    if not d or d.get("obj") != "building":
        ap.error("建物が無い: " + a.name)
    layouts = [a.layout] if a.layout is not None else sorted({int(m.group(2)) for m in map(KEY.match, d) if m})
    out = a.out or os.path.join(S.AMI, "work", "compose", a.name + ".png")
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    try:
        lineup(d, layouts, int(a.snow)).save(out)
    except ValueError as e:
        ap.exit(1, "[compose_building] %s: %s\n" % (a.name, e))
    print(os.path.abspath(out))


if __name__ == "__main__":
    main()
