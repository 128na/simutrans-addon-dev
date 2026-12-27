"""手前の壁の裾に、下の絵の縁が線でのぞかないかの検査（#1287。線路は基盤の明るい線、道路は路面の黒い線・雪の白い点線）。check.sh が呼ぶ。Pillow と numpy を使う。

    python -X utf8 checks/check_wall_foot.py [src のディレクトリ]
    python -X utf8 checks/check_wall_foot.py --self-test

壁の絵は不透明度 250 以上の画素を残し、下の基盤の絵は 25 以上を残すので、壁の下の縁の半端な 1px で基盤の上面が出た。
直し（sheetlib の _lower_wall_foot。描き分けの wall_foot）で、手前の壁の下の面を pak128 の 1px 下げた。
数え方: 線路の壁の way-object（ami_wall_rail_*.dat）は同じ版の道床の基盤の way の上に、壁を絵に焼き込む超電導・チューブ式（ami_maglev_guideway_*・
ami_maglev_tube_*）は自分の image の上に、
道路の壁の way-object は高架の way の上にも（夏だけ。雪の高架の端は床の縁が帯で見える作り）、手前の絵（frontimage・frontdiagonal）を重ねる。手前の絵の列ごとの一番下の画素（架線などの暗い部品は除く。WALL_LUM）の 1 つ下（下の絵の画素）が、
壁の画素より BRIGHT_WALL 以上、さらに 1 つ下の画素より BRIGHT_BELOW 以上明るい列を数え、1 つのセルで MIN_COLUMNS 列以上なら失敗にする。
道路の壁（ami_wall_road_*.dat。車線の壁を含む）は、下の路面の縁が黒い線（雪の高架では白い点線）で出る。一般道路の基盤の way と
高架（夏だけ）の上に重ね（車線の壁は車線の道路の上。夏だけ。雪の車線の白い縁は雪の地面と見分けられない）、手前の絵の列ごとの一番下の画素の
1 つ下に、壁と ROAD_CONTRAST 以上違う下の絵の画素があり、そこから FRINGE_DEPTH px 以内で下の絵が切れる（外側の縁）列を数え、ROAD_MIN_COLUMNS 列以上なら
失敗にする。back_divider は手前の側が壁でなく分離帯の縁石とガードレールで、直した後も縁がのぞくので見ない（back_planter は植え込みが隠すので見る）。
山道のガードレールと落石防護柵（ami_wall_road_guardrail_*・rockfall_*。#1511）も、道路の壁と同じ数え方で裾を見る（行き止まりの角は見ない）。
道路の行き止まりの角（#1306）: 画面の左右の角で端の壁と側壁が出会う升（CORNERS）は、奥の絵と手前の絵を重ね、角の CORNER_WIDTH 列（壁が下の絵を
全部隠すはずの所）で、壁の外に路面の黒（WALL_LUM 未満）か雪の白（SNOW_LUM 以上）がある列を数え、pak128 の 1 列ぶんでもあれば失敗にする（back_divider も見る）。
見ていない物: 端の壁を 2px 下げていること（1px に戻しても通る。高架の行き止まりは上のとおり除く）、坂（frontimageup・frontimageup2）、
分岐の数字つきのキーと [-]、twin_catenary の壁。旧の描画位置の back・center は直す前の絵でも列が出ないので、戻っても落ちない。
線路・超電導・チューブの高架は見ない: 床の縁の明るい地覆が壁の裾に見える作り（#1328）。裾を下げる仕組み（wall_foot）は地上の基盤の版で見る。
"""
import functools
import os
import re
import sys

import numpy as np
from PIL import Image

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "blender"))  # check_lib
from check_lib import CELL, SCALE, SRC, TRANSPARENT, read_dats  # noqa: E402

FRONT = re.compile(r"(frontimage|frontdiagonal)\[([a-z]+)\](?:\[([01])\])?")
VALUE = re.compile(r"([a-z0-9_]+)\.(\d+)\.(\d+),(-?\d+),(-?\d+)")
WALL = re.compile(r"ami_wall_rail_(old_)?(single|back|center|front)(_catenary)?$")
BRIGHT_WALL, BRIGHT_BELOW = 10, 20  # 明るさ（RGB の平均）の差
ROAD_WALL = re.compile(r"ami_wall_road_(single(_arc|_ell)?|(front|center)(_divider|_planter)?(_light)?|back(_planter(_light)?)?|lane_(front|back))$")
# 山道のガードレールと落石防護柵（#1511）。裾だけを見る。角は見ない: 行き止まりは道を塞がず端の支柱で止めるので、角の柱が無い
ROAD_GUARD = re.compile(r"ami_wall_road_((guardrail_(single(_arc|_ell)?|back|front))|(rockfall(_guardrail)?_(back|front)))$")
ROAD_BACK_DIVIDER = re.compile(r"ami_wall_road_(back_divider(_light)?)$")  # 角だけを見る
ROAD_CONTRAST = 30
FRINGE_DEPTH = 3  # 壁の下にのぞく縁の太さの上限（pak128 の px）。これより下まで下の絵が続く所は、内側の路面とみなして数えない
ROAD_MIN_COLUMNS = 24  # pak128 での列数。直した後は 0〜20（front の斜め nw）、直す前は 32 以上
CORNER_WIDTH = 6  # 角の柱を見る幅（描いた物の端から。pak128 の px）
SNOW_LUM = 200  # 角にのぞく雪の路肩の明るさの下限（壁の裾は 170 以下）
# 行き止まりのキー → (角が画面の右か, その角を作る側壁が手前か)
CORNERS = {"s": (True, True), "e": (False, True), "w": (True, False), "n": (False, False)}
WALL_LUM = 80  # 壁（コンクリート）の明るさの下限。架線の部品は暗い
# 高架の行き止まり（w・n）は見ない: 端の壁の外へ床の縁（雪では白い帯、旧描画位置では薄い点線）が出る作りで、壁を下げても残る（#1287）
ELEV_RIM_KEYS = ("w", "n")
MIN_COLUMNS = 8  # pak128 での列数。直す前の直線・斜めは 30 列以上、直した後は 0〜数列


def bright_columns(front, under):
    """front・under: セルの RGBA の配列（手前の壁・下の絵）。基盤が明るくのぞく列の数"""
    lum_f, lum_u = front[..., :3].mean(axis=2), under[..., :3].mean(axis=2)
    op_f, op_u = _opaque(front), _opaque(under)
    n = 0
    for x in np.nonzero(op_f.any(axis=0))[0]:
        y = np.nonzero(op_f[:, x])[0][-1]
        step = SCALE  # pak128 の 1px
        if y + 2 * step >= front.shape[0] or not (op_u[y + 1, x] and op_u[y + step + 1, x]):
            continue
        l0, l1, l2 = lum_f[y, x], lum_u[y + 1, x], lum_u[y + step + 1, x]
        n += bool(l0 >= WALL_LUM and l1 - l0 >= BRIGHT_WALL and l1 - l2 >= BRIGHT_BELOW)
    return n


def fringe_columns(front, under):
    """道路の壁の下に、下の絵の外側の縁（壁と色が違う）がのぞく列の数"""
    lum_f, lum_u = front[..., :3].mean(axis=2), under[..., :3].mean(axis=2)
    op_f, op_u = _opaque(front), _opaque(under)
    n = 0
    for x in np.nonzero(op_f.any(axis=0))[0]:
        y = np.nonzero(op_f[:, x])[0][-1]
        end = y + FRINGE_DEPTH * SCALE + 1
        if end >= front.shape[0] or not op_u[y + 1, x] or op_u[end, x]:
            continue
        n += bool(lum_f[y, x] >= WALL_LUM and abs(lum_u[y + 1, x] - lum_f[y, x]) >= ROAD_CONTRAST)
    return n


def corner_columns(back, front, under, right):
    """行き止まりの角の柱の下に、路面の黒い点か雪の白い点がのぞく列の数。back・front は壁の奥と手前の絵、right は画面の右の角か"""
    wall = _opaque(front) | _opaque(back)
    lum, op = under[..., :3].mean(axis=2), _opaque(under)
    drawn = np.nonzero((wall | op).any(axis=0))[0]  # 帯の道路（車線）の内側の角はタイルの中にあるので、描いた物の端から見る
    n = 0
    for i in range(CORNER_WIDTH * SCALE):
        x = drawn[-1] - i if right else drawn[0] + i
        seen = op[:, x] & ~wall[:, x]
        n += bool((seen & ((lum[:, x] < WALL_LUM) | (lum[:, x] >= SNOW_LUM))).any())
    return n


def _opaque(a):
    return (a[..., 3] > 0) & ~np.all(a[..., :3] == TRANSPARENT, axis=2)


def road_unders(by_name, version):
    """道路の壁の版の下に置いて見る way と、見る季節"""
    if version.startswith("lane_"):
        return [(by_name.get("ami_road_expressway_" + version), ("0",))]
    return [(by_name.get("ami_road_general_base_single"), ("0", "1")), (by_name.get("ami_road_general_elev_single"), ("0",))]


def corners(objs):
    """(名前, キー, 奥のセル, 手前のセル, 下のセル, 右の角か) の並び。端の壁と側壁が画面の左右で出会う行き止まりだけ"""
    by_name = {o["name"]: o for o in objs}
    for o in objs:
        r = ROAD_WALL.match(o["name"]) or ROAD_BACK_DIVIDER.match(o["name"])
        if not r or r[1].startswith("center"):
            continue
        for k, (right, near) in CORNERS.items():
            if not r[1].startswith("single") and not r[1].startswith("lane_") and ("front" in r[1]) != near:
                continue
            walls = [VALUE.match(o["keys"].get(f"{image}[{k}]", "")) for image in ("backimage", "frontimage")]
            for under, seasons in road_unders(by_name, r[1]):
                for season in seasons if under else ():
                    u = VALUE.match(under["keys"].get(f"image[{k}][{season}]", ""))
                    if u and all(walls):
                        yield (o["name"], f"{under['name']} の行き止まり {k} の{'右' if right else '左'}の角 季節 {season}",
                               *((v[1], int(v[2]), int(v[3])) for v in (*walls, u)), right)


def pairs(objs):
    """(名前, キー, 手前のセル, 下のセル, 数える関数) の並び。セルは (シート, 行, 列)"""
    by_name = {o["name"]: o for o in objs}
    for o in objs:
        m = WALL.match(o["name"])
        r = ROAD_WALL.match(o["name"]) or ROAD_GUARD.match(o["name"])
        count = fringe_columns if r else bright_columns
        if r:
            unders = road_unders(by_name, r[1])
        elif m:
            old = "_old" if m[1] else ""
            unders = [(by_name.get(f"ami_rail_ballast{old}_base_{m[2]}"), ("0", "1")),
                      (by_name.get(f"ami_rail_ballast{old}_elev_{m[2]}"), ("0",))]
        elif o["name"].startswith(("ami_maglev_guideway_", "ami_maglev_tube_")) and o["obj"] == "way":
            unders = [(o, ("0", "1"))]
        else:
            continue
        for key, value in o["keys"].items():
            k, v = FRONT.fullmatch(key), VALUE.match(value)
            if not (k and v):
                continue
            image = "image" if k[1] == "frontimage" else "diagonal"
            for under, both in unders:
                if under is None:
                    continue
                if "_elev_" in under["name"] and (count is bright_columns or k[2] in ELEV_RIM_KEYS):
                    continue
                for season in (k[3],) if k[3] else both:  # 壁の way-object は季節を持たない。下の絵の季節を回す
                    u = VALUE.match(under["keys"].get(f"{image}[{k[2]}][{season}]", ""))
                    if u:
                        yield (o["name"], f"{under['name']} の {k[1]}[{k[2]}] 季節 {season}", (v[1], int(v[2]), int(v[3])),
                               (u[1], int(u[2]), int(u[3])), count)


def main(src):
    if not os.path.isdir(src):
        raise SystemExit(f"dat のフォルダが無い: {src}")
    skip = bool(os.environ.get("CHECK_SKIP_MISSING"))
    errors, checked = [], 0

    # シートは 1 バイトのまま、使った直近の分だけ持つ（全部を int で持つと 20 GB になり、CI が落ちた）
    @functools.lru_cache(maxsize=8)
    def sheet(s):
        with Image.open(os.path.join(src, s + ".png")) as im:
            return np.asarray(im.convert("RGBA"))

    def cell(c):
        s, r, col = c
        return sheet(s)[r * CELL:(r + 1) * CELL, col * CELL:(col + 1) * CELL].astype(int)

    def ready(name, key, cells):
        missing = [c[0] for c in cells if not os.path.isfile(os.path.join(src, c[0] + ".png"))]
        if missing and not skip:
            errors.append(f"{name} {key}: シートが無い {missing}")
        return not missing

    objs = read_dats(src)
    for name, key, f, u, count in sorted(pairs(objs), key=lambda p: (p[3][0], p[2][0])):
        if not ready(name, key, (f, u)):
            continue
        checked += 1
        n = count(cell(f), cell(u))
        if n >= (ROAD_MIN_COLUMNS if count is fringe_columns else MIN_COLUMNS) * SCALE:
            errors.append(f"{name} {key}: 手前の壁の裾に下の絵がのぞく列が {n}")
    checked_corners = 0
    for name, key, b, f, u, right in sorted(corners(objs), key=lambda p: (p[4][0], p[2][0])):
        if not ready(name, key, (b, f, u)):
            continue
        checked_corners += 1
        n = corner_columns(cell(b), cell(f), cell(u), right)
        if n >= SCALE:  # pak128 の 1 列ぶん（256 の 1 列だけの残りは見逃す）
            errors.append(f"{name} {key}: 角の柱の下に路面の縁がのぞく列が {n}")
    if not (checked and checked_corners) and not skip:
        errors.append("比べた組が 0（dat の名前かキーを確かめる）")
    for e in errors:
        print("[wall_foot] " + e)
    print(f"[wall_foot] {checked} 組と行き止まりの角 {checked_corners} 組を比べた。失敗 {len(errors)}")
    return 1 if errors else 0


def self_test():
    """作った絵で、明るい線があると数え、無いと数えないことを確かめる"""
    front = np.zeros((32, 32, 4), int)
    front[4:20] = (100, 100, 100, 255)  # 壁: 下端は y=19
    under = np.zeros((32, 32, 4), int)
    under[16:28] = (90, 90, 90, 255)
    assert bright_columns(front, under) == 0
    under[20] = (170, 170, 170, 255)  # 壁のすぐ下に明るい 1px
    assert bright_columns(front, under) == 32
    front[20] = (100, 100, 100, 255)  # 壁を 1px 下げると隠れる
    assert bright_columns(front, under) == 0
    under = np.zeros((32, 32, 4), int)
    under[16:21] = (30, 30, 30, 255)  # 路面の縁が壁の 1px 下で終わる
    front[20] = 0
    assert fringe_columns(front, under) == 32
    under[21] = (30, 30, 30, 255)  # 2px の縁も数える
    assert fringe_columns(front, under) == 32
    under[21] = 0
    front[20] = (100, 100, 100, 255)
    assert fringe_columns(front, under) == 0
    back, front, under = (np.zeros((32 * SCALE, 32 * SCALE, 4), int) for _ in range(3))
    e = 24 * SCALE  # タイルの右の端
    front[4:20, 8 * SCALE:e - 4] = (100, 100, 100, 255)  # 手前の長い壁
    back[4:17, e - 4:e - 1] = (100, 100, 100, 255)  # 角の柱: 下端は y=16。右の端の 1 列は壁が無い
    under[17:19, 8 * SCALE:e] = (30, 30, 30, 255)
    assert corner_columns(back, front, under, True) == 4
    assert corner_columns(back, front, under, False) == 0  # 左の角は手前の壁が隠す
    under[under[..., 3] > 0] = (225, 225, 225, 255)  # 雪の路肩
    assert corner_columns(back, front, under, True) == 4
    back[17:19, e - 4:e - 1] = (100, 100, 100, 255)  # 柱を下げても、端の 1 列は残る
    assert corner_columns(back, front, under, True) == 1
    back[17:19, e - 1] = (100, 100, 100, 255)
    assert corner_columns(back, front, under, True) == 0
    under[19:24, 8 * SCALE:e] = (150, 150, 150, 255)  # 高架の床の縁（コンクリート）は数えない
    assert corner_columns(back, front, under, True) == 0
    print("[wall_foot] self-test ok")
    return 0


if __name__ == "__main__":
    sys.exit(self_test() if "--self-test" in sys.argv[1:] else main(sys.argv[1] if len(sys.argv) > 1 else SRC))
