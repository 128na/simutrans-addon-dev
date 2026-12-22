"""s_weg_search.nut（本体が橋・トンネルに選ぶ線路の確かめ。#1103）の前の用意。アドオンのディレクトリで流す。
  python -X utf8 ingame/double_track/s_weg_search.py drop <元の pak> <出す pak> [名前]   … 物を 1 つ除いた pak を書く（既定 ami_rail_ballast_double）
  python -X utf8 ingame/double_track/s_weg_search.py year <元の XML> <出す .sve> <年>    … XML の保存データの時代の設定を有効にし、年を変える（年 0 は無効のまま）
"""
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "pack"))


def drop(src, dest, name="ami_rail_ballast_double"):
    import ex_graft
    head, root = ex_graft.read_pak(src)
    keep = [n for n in root.children if ex_graft.name_of(n) != name]
    if len(keep) != len(root.children) - 1:
        sys.exit(f"{src}: {name} が {len(root.children) - len(keep)} 個ある（1 個のはず）")
    root.children = keep
    ex_graft.write_pak(dest, head, root)


def year(src, dest, y):
    with open(src, encoding="utf8", newline="") as f:
        text = f.read()
    # 設定の size_y の直後の <i8> 2 つが allow_player_change・use_timeline、次の <i16> が開始の年（dataobj/settings.cc の rdwr）
    text, a = re.subn(r"(</d1000>\s*<i32>\d+</i32>\s*<i32>\d+</i32>\s*<i8>\d</i8>\s*<i8>)\d(</i8>\s*<i16>\d+</i16>)",
                      lambda m: m[1] + ("1" if int(y) else "0") + m[2], text, count=1)
    b = 1
    if int(y):  # 設定の直後の ticks・last_month・last_year（simworld.cc の rdwr_gamestate）
        text, b = re.subn(r"(</einstellungen_t>\s*<i32>\d+</i32>\s*<i32>)\d+(</i32>\s*<i32>)\d+", lambda m: f"{m[1]}0{m[2]}{y}", text, count=1)
    if (a, b) != (1, 1):
        sys.exit(f"{src}: 書き換える所が見つからない（{a}, {b}）")
    with open(dest, "w", encoding="utf8", newline="") as f:
        f.write(text)


if __name__ == "__main__":
    {"drop": drop, "year": year}[sys.argv[1]](*sys.argv[2:])
