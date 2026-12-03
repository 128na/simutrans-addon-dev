"""寸法の設定（Blender を使わない。#496）。

環境変数 SHEET_DIMS に JSON のファイル（{"キー": 値（m）}）を渡すと、描く道具の寸法の定数をその値にする。
無いキー・環境変数が無いときは、定数を書いた所の値をそのまま使う（換算もしないので、絵は変わらない）。
キーの一覧と意味は tools/README.md の「寸法の設定」。

定数は import のときに決まるので、環境変数は sheetlib を import する前に入れる。効くのは Python のプロセス全体。
"""
import json
import math
import os

UNIT_M = 2.64  # 描く道具の 1 単位の長さ（m）。タイル 1 辺 = 10 単位 = 26.4m


def load(path):
    """設定のファイルを読んで {キー: 値（m）} にする。path が空なら空の辞書"""
    if not path:
        return {}
    with open(path, encoding="utf-8-sig") as f:
        values = json.load(f)
    if not isinstance(values, dict):
        raise SystemExit(f"[dims] {path}: キーと値（m）の組（JSON のオブジェクト）にする")
    bad = [k for k, v in values.items() if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v)]
    if bad:
        raise SystemExit(f"[dims] {path}: 値が数（m）でないキー: {' '.join(bad)}")
    return values


PATH = os.environ.get("SHEET_DIMS", "")
VALUES = load(PATH)
_READ = set()
# アドオンの入口だけが読むキー。ほかのアドオンの入口では読まれないが、綴りの違いではないので止めない（1 つの設定を共有できる）
ADDON_KEYS = frozenset({"rail.ladder_beam_in", "rail.ladder_beam_out", "bridge.road_girder_d"})  # AMI の blender/render.py

if VALUES:
    print(f"[dims] 寸法を差し替える: {PATH}（{len(VALUES)} 個）", flush=True)


def dim(key, default):
    """キー key の寸法（描く道具の単位）。設定に無ければ default（描く道具の単位）をそのまま返す"""
    _READ.add(key)
    return VALUES[key] / UNIT_M if key in VALUES else default


def check():
    """設定にあるのに、どの定数も読んでいないキーがあれば止める（綴りの違いが黙って無視されるのを防ぐ）。
    定数を全部読んだ後（描き分けの登録の後）に呼ぶ"""
    unknown = sorted(set(VALUES) - _READ - ADDON_KEYS)
    if unknown:
        raise SystemExit(f"[dims] {PATH}: どの寸法でもないキー（綴りを確かめる。一覧は tools/README.md）: {' '.join(unknown)}")
