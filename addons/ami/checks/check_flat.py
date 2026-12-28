"""のっぺりした面（濃淡の無い広い面）の割合を、dat が指すセルの全部で、夏と雪に分けて測る（#1735・#1743）。

    python -X utf8 addons/ami/checks/check_flat.py [--base <比べる先>] [--jobs N] [--values]

src/ の dat の絵のキー（icon・cursor は除く）が指すセルを 1 つずつ見る。季節はキーの最後の添字で分ける
（雪は、添字の最大が 1 の物の 1、4 の物の 4。ほかの季節は夏に入れる。夏と雪の両方から指すセルは夏）。
5x5 の窓が全部不透明（透明色でなく、アルファが 255）で、明るさの幅が 60 以下の所を「面」とし、
その中の標準偏差が 1.5 未満の窓の割合を「平らな面の割合」とする。シートと季節ごとにセルの窓を合わせて数え、
面が 1500 画素に満たないものは測らない。

- 夏の割合が 0.30 を超え、check_flat.txt に無いシートがあれば落ちる
- 0.15〜0.30 は名前を出すだけ。雪の割合も値を出すだけ
- 一覧に「直す」で載っているのに 0.30 以下になったシートは知らせる（落ちない）
- 「平ら 上限 <値>」のシートが上限を超えたら知らせる（落ちない）
- 一覧の行に理由が無い・「直す」に issue の番号が無い・載っているシートが無いときは落ちる

--base を付けると、比べる先から変わったシート（絵・dat・一覧の行）だけを測る（PR の CI と手元の早い確かめ）。
この検査のスクリプトか blender/check_lib.py が変わっていれば全部を測る。付けなければ全部（main の CI）。
しきい値の根拠と、この値で分からないことは docs/reference/pak-image-color.md の「広い面の濃淡の物差し」。
--values は、測った全部の値を出す。
"""
import argparse
import os
import re
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

AMI = Path(__file__).resolve().parents[1]
sys.path.append(str(AMI / "blender"))  # check_lib
from check_lib import cell_of, read_dats  # noqa: E402

SRC = AMI / "src"
LIST = Path(__file__).with_suffix(".txt")
STOP, LOOK = 0.30, 0.15
FACE_MIN = 1500
CELL = 256  # src/ は pak128（check_lib.CELL は環境変数 SHEET_PAK_SIZE で変わるので使わない）
KEY = (231, 255, 255)  # 透明色


def cells_of(src):
    """dat が指すセル -> ({シート名: [(行, 列, 雪か)]}, {dat のファイル名: {シート名}})"""
    snow, files = {}, {}
    for o in read_dats(str(src)):
        refs = []
        for key, value in o["keys"].items():
            cell = cell_of(value)
            if cell and key not in ("icon", "cursor"):
                index = re.findall(r"\[([^\]]*)\]", key)
                refs.append((cell, int(index[-1]) if len(index) >= 2 and index[-1].isdigit() else 0))
        last = max((season for _, season in refs), default=0)
        for cell, season in refs:
            is_snow = last in (1, 4) and season == last
            snow[cell] = snow.get(cell, True) and is_snow
            files.setdefault(os.path.basename(o["file"]), set()).add(cell[0])
    sheets = {}
    for (sheet, row, col), is_snow in sorted(snow.items()):
        sheets.setdefault(sheet, []).append((row, col, is_snow))
    return sheets, files


def counts(rgba):
    """1 セルの RGBA の配列 -> (平らな窓の数, 面の窓の数)"""
    # 背景は、透明色のシートと、アルファのシートの両方がある。アルファを見ないと、背景を平らな面に数える
    opaque = (rgba[..., :3] != KEY).any(-1) & (rgba[..., 3] == 255)
    ys, xs = np.nonzero(opaque.any(1))[0], np.nonzero(opaque.any(0))[0]
    if len(ys) == 0 or ys[-1] - ys[0] < 4 or xs[-1] - xs[0] < 4:
        return 0, 0
    box = slice(ys[0], ys[-1] + 1), slice(xs[0], xs[-1] + 1)  # 塗った所の外の窓は面にならない
    # 明るさ（3 色の平均）の代わりに 3 色の和 s を整数のまま使う。しきい値も 3 倍する（標準偏差 1.5 は、s の分散 20.25）。
    # どの値も int32 に収まる（25 * 二乗和の最大は 3.7 億）
    s = rgba[box][..., :3].sum(-1, dtype=np.int16)

    def win(a, op, dtype=None):
        """5x5 の窓ごとの op（縦と横に分けて畳む）"""
        rows = a[:-4].astype(dtype or a.dtype)
        for i in range(1, 5):
            op(rows, a[i:len(a) - 4 + i], out=rows)
        out = rows[:, :-4].copy()
        for i in range(1, 5):
            op(out, rows[:, i:rows.shape[1] - 4 + i], out=out)
        return out

    wide = s.astype(np.int32)
    total = win(wide, np.add)
    spread = win(wide * wide, np.add)
    spread *= 25
    spread -= total * total
    # 幅は「明るさ 60 以下」を float32 で比べる（ちょうど 60 の窓の丸めまで、しきい値を決めた測り方とそろえる）
    third = np.float32(3)
    narrow = win(s, np.maximum) / third - win(s, np.minimum) / third <= 60
    face = win(opaque[box], np.logical_and) & narrow
    return int((face & (spread < 20.25 * 625)).sum()), int(face.sum())


def shares(rgba, cells):
    """シートの RGBA と [(行, 列, 雪か)] -> (夏の割合, 雪の割合)。面が足りない側は None"""
    total = [[0, 0], [0, 0]]
    for row, col, is_snow in cells:
        flat, face = counts(rgba[row * CELL:(row + 1) * CELL, col * CELL:(col + 1) * CELL])
        total[is_snow][0] += flat
        total[is_snow][1] += face
    return tuple(flat / face if face >= FACE_MIN else None for flat, face in total)


def measure(task):
    path, cells = task
    with Image.open(path) as im:
        return (Path(path).stem, *shares(np.asarray(im.convert("RGBA")), cells))


def changed_sheets(base, files, entries):
    """比べる先から変わったシート名の集合。この検査が変わっていれば None（全部）"""
    def git(*args):
        return subprocess.run(["git", *args], cwd=AMI, capture_output=True, check=True).stdout.decode("utf-8")

    names = git("diff", "--name-only", "--no-renames", "--relative", base, "--", ".").split()
    names += git("ls-files", "--others", "--exclude-standard").split()
    if f"checks/{Path(__file__).name}" in names or "blender/check_lib.py" in names:
        return None
    out = set()
    for name in names:
        folder, _, leaf = name.rpartition("/")
        if folder == "src" and leaf.endswith(".png"):
            out.add(leaf[:-4])
        elif folder == "src" and leaf.endswith(".dat"):
            out |= files.get(leaf, set())
            if git("ls-tree", "--name-only", base, "--", name):  # 直す前の dat が指していたシートも（参照を外す・移すと割合が変わる）
                for line in git("show", f"{base}:./{name}").splitlines():
                    cell = cell_of(line.partition("=")[2])
                    if cell:
                        out.add(cell[0])
    if f"checks/{LIST.name}" in names:  # 行を足した・外した・変えたシート
        old, _ = read_list(git("show", f"{base}:./checks/{LIST.name}"))
        out |= {name for name in old.keys() | entries.keys() if old.get(name) != entries.get(name)}
    return out


def read_list(text):
    """一覧の中身 -> ({シート名: ("平ら"・"平ら 上限 0.35" か "直す #番号", 理由)}, 書き方の誤りの列)"""
    entries, errors = {}, []
    for no, line in enumerate(text.splitlines(), 1):
        if not line.strip() or line.startswith("#"):
            continue
        m = re.fullmatch(r"(\S+)\s+(平ら(?:\s+上限\s+0\.\d+)?|直す\s+#\d+)\s+(\S.*)", line.rstrip())
        if not m or (m[2] == "平ら" and m[3].startswith("上限")):  # 上限の書き間違いを、上限の無い例外にしない
            errors.append(f"{no} 行目の書き方が違う（「<シート> 平ら [上限 <値>] <理由>」か「<シート> 直す #<issue の番号> <理由>」）: {line}")
        elif m[1] in entries:
            errors.append(f"{no} 行目: {m[1]} が 2 回載っている")
        else:
            entries[m[1]] = (" ".join(m[2].split()), m[3])
    return entries, errors


def judge(rows, entries, sheets):
    """(測った [(シート名, 夏, 雪)], 一覧, ある全部のシート名) -> (落とす文の列, 知らせる文の列)"""
    errors, notes = [], []
    summer = {name: v for name, v, _ in rows}
    for name, value in sorted(summer.items(), key=lambda x: -(x[1] or 0)):
        if value is not None and value > STOP and name not in entries:
            errors.append(
                f"{name}: のっぺりした面の割合 {value:.3f} が {STOP:.2f} を超える。面に意味のある濃淡（継ぎ目・汚れ・材質の粒）を描くか、"
                f"平らでよい理由を {LIST.name} に書く（値を通すためだけの一律の粒は足さない）")
    for name, (kind, _) in entries.items():
        if name not in sheets:
            errors.append(f"{name}: {LIST.name} に載っているシートを、src/ の dat が指していない。行を消すか名前を直す")
        elif kind.startswith("直す") and name in summer and (summer[name] is None or summer[name] <= STOP):
            notes.append(f"{name}: {STOP:.2f} 以下になった（{'面が足りない' if summer[name] is None else f'{summer[name]:.3f}'}）。"
                         f"{LIST.name} の「{kind}」の行を外す")
        elif "上限" in kind and (summer.get(name) or 0) > float(kind.split()[-1]):
            notes.append(f"{name}: 「平ら」の例外の上限 {kind.split()[-1]} を超えた（{summer[name]:.3f}）。平らでよいままかを等倍で見る")
    return errors, notes


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base", help="比べる先（git）。変わったシートだけを測る")
    parser.add_argument("--jobs", type=int, default=max(1, min(8, os.cpu_count() or 1)))
    parser.add_argument("--values", action="store_true", help="測った全部の値を出す")
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    sheets, files = cells_of(SRC)
    if not sheets:
        print(f"ERROR: {SRC} の dat がセルを指していない")
        return 1
    entries, errors = read_list(LIST.read_text(encoding="utf-8"))
    only = changed_sheets(args.base, files, entries) if args.base else None
    tasks = [(str(SRC / f"{name}.png"), cells) for name, cells in sheets.items() if only is None or name in only]
    if only is not None:
        print(f"{args.base} から変わった {len(tasks)} 枚だけを測る（全部は main の CI と、--base を付けない実行）")
    with ProcessPoolExecutor(args.jobs) as pool:
        rows = list(pool.map(measure, tasks, chunksize=1))
    if args.values:
        for name, summer, snow in rows:
            print(name, *("-" if v is None else f"{v:.4f}" for v in (summer, snow)), sep="\t")
    for i, season in ((1, "夏"), (2, "雪")):
        measured = [(r[i], r[0]) for r in rows if r[i] is not None]
        look = sorted((x for x in measured if LOOK < x[0] <= STOP), reverse=True)
        over = sorted((x for x in measured if x[0] > STOP), reverse=True)
        print(f"{season}: 測った {len(measured)}/{len(rows)} 枚、{STOP:.2f} 超 {len(over)}、{LOOK:.2f}〜{STOP:.2f} {len(look)}")
        if look:
            print(f"  {LOOK:.2f}〜{STOP:.2f}（落とさない。等倍の画面で見る）: " + ", ".join(f"{n} {v:.2f}" for v, n in look))
        if over and season == "雪":
            print(f"  {STOP:.2f} 超（雪は落とさない）: " + ", ".join(f"{n} {v:.2f}" for v, n in over))
    more, notes = judge(rows, entries, sheets)
    ci = bool(os.environ.get("GITHUB_ACTIONS"))
    for note in notes:
        print(f"{'::warning::' if ci else '知らせ: '}{note}")
    for error in errors + more:
        print(f"ERROR: {error}")
    return 1 if errors or more else 0


if __name__ == "__main__":
    sys.exit(main())
