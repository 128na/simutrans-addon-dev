"""のっぺりした面（濃淡の無い広い面）の割合を、src/ の全部のシートで測る（#1735）。

    python -X utf8 addons/ami/checks/check_flat.py [--jobs N] [--values]

シートの左上 1600x1000 で、5x5 の窓が全部不透明（透明色でなく、アルファが 255）で、明るさの幅が 60 以下の所を
「面」とし、その中の標準偏差が 1.5 未満の窓の割合を「平らな面の割合」とする。明るさの平均が 190 を超える面は
「雪」に分ける（白いコンクリートも入ることがある）。面が 1500 画素に満たないシートは測らない。

- 夏の割合が 0.30 を超え、check_flat.txt に無いシートがあれば落ちる
- 0.15〜0.30 は名前を出すだけ。雪の割合も値を出すだけ
- 一覧に「直す」で載っているのに 0.30 以下になったシートは知らせる（落ちない）
- 一覧の行に理由が無い・「直す」に issue の番号が無い・載っているシートが無いときは落ちる

しきい値の根拠と、この値で分からないことは docs/reference/pak-image-color.md の「広い面の濃淡の物差し」。
--values は、測った全部の値を出す。
"""
import argparse
import os
import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

AMI = Path(__file__).resolve().parents[1]
SRC = AMI / "src"
LIST = Path(__file__).with_suffix(".txt")
STOP, LOOK = 0.30, 0.15
KEY = (231, 255, 255)  # 透明色


def shares(rgba):
    """RGBA の配列 -> (夏の割合, 雪の割合)。面が足りない側は None"""
    rgba = rgba[:1000, :1600]
    # 背景は、透明色のシートと、アルファのシートの両方がある。アルファを見ないと、背景を平らな面に数える
    opaque = (rgba[..., :3] != KEY).any(-1) & (rgba[..., 3] == 255)
    ys, xs = np.nonzero(opaque.any(1))[0], np.nonzero(opaque.any(0))[0]
    if len(ys) == 0 or ys[-1] - ys[0] < 4 or xs[-1] - xs[0] < 4:
        return (None, None)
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
    snow, flat = total > 190 * 75, spread < 20.25 * 625
    return tuple(float(flat[k].mean()) if k.sum() >= 1500 else None for k in (face & ~snow, face & snow))


def measure(path):
    with Image.open(path) as im:
        return (Path(path).stem, *shares(np.asarray(im.convert("RGBA"))))


def read_list(text):
    """一覧の中身 -> ({シート名: ("平ら" か "直す #番号", 理由)}, 書き方の誤りの列)"""
    entries, errors = {}, []
    for no, line in enumerate(text.splitlines(), 1):
        if not line.strip() or line.startswith("#"):
            continue
        m = re.fullmatch(r"(\S+)\s+(平ら|直す\s+#\d+)\s+(\S.*)", line.rstrip())
        if not m:
            errors.append(f"{no} 行目の書き方が違う（「<シート> 平ら <理由>」か「<シート> 直す #<issue の番号> <理由>」）: {line}")
        elif m[1] in entries:
            errors.append(f"{no} 行目: {m[1]} が 2 回載っている")
        else:
            entries[m[1]] = (" ".join(m[2].split()), m[3])
    return entries, errors


def judge(rows, entries):
    """([(シート名, 夏, 雪)], 一覧) -> (落とす文の列, 知らせる文の列)"""
    errors, notes = [], []
    summer = {name: v for name, v, _ in rows}
    for name, value in sorted(summer.items(), key=lambda x: -(x[1] or 0)):
        if value is not None and value > STOP and name not in entries:
            errors.append(
                f"{name}: のっぺりした面の割合 {value:.3f} が {STOP:.2f} を超える。面に意味のある濃淡（継ぎ目・汚れ・材質の粒）を描くか、"
                f"平らでよい理由を {LIST.name} に書く（値を通すためだけの一律の粒は足さない）")
    for name, (kind, _) in entries.items():
        if name not in summer:
            errors.append(f"{name}: {LIST.name} に載っているシートが src/ に無い。行を消すか名前を直す")
        elif kind.startswith("直す") and (summer[name] is None or summer[name] <= STOP):
            notes.append(f"{name}: {STOP:.2f} 以下になった（{'面が足りない' if summer[name] is None else f'{summer[name]:.3f}'}）。"
                         f"{LIST.name} の「{kind}」の行を外す")
    return errors, notes


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--jobs", type=int, default=max(1, min(8, os.cpu_count() or 1)))
    parser.add_argument("--values", action="store_true", help="測った全部の値を出す")
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    files = sorted(str(p) for p in SRC.glob("*.png"))
    if not files:
        print(f"ERROR: {SRC} にシートが無い")
        return 1
    with ProcessPoolExecutor(args.jobs) as pool:
        rows = list(pool.map(measure, files, chunksize=4))
    entries, errors = read_list(LIST.read_text(encoding="utf-8"))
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
    more, notes = judge(rows, entries)
    ci = bool(os.environ.get("GITHUB_ACTIONS"))
    for note in notes:
        print(f"{'::warning::' if ci else '知らせ: '}{note}")
    for error in errors + more:
        print(f"ERROR: {error}")
    return 1 if errors or more else 0


if __name__ == "__main__":
    sys.exit(main())
