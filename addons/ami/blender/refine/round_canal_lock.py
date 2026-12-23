"""精細化のラウンド（#1169）の、景観の運河の閘門（坂の堰）の描き分け。blender/refine/round.py が AMI_FAMILY=canal_lock のときに読む。

対象（round.py の FAMILIES の canal_lock）: ami_canal_scenic の坂のセル（行 1・5・9・13 の列 0〜3 が一段、5〜8 が二段）。平らなセルは変えない。
土台は今の本番（tools/blender/sheetlib/canal.py の _lock_gate・_lock_build）。案は LOCK_DETAIL の鍵で書く（鍵と帯の書き方は canal.py の
LOCK_DETAIL と _stained）。apply は、描く前に、このプロセスの中でだけ LOCK_DETAIL を案の値にする。
"""
import sys

ROUND = "1"

_S = "ami_canal_scenic"


def _stack(row, col):
    """奥の絵に手前の絵を重ねた坂のセル"""
    return {"stack": (((_S, row, col),), ((_S, row + 4, col),))}


# 一段・二段 × 扉の見える向き（列 0・5）と、扉の裏側の向き（列 3・8）
_CELLS = {"temperate": (_stack(1, 0), _stack(1, 3), _stack(1, 5), _stack(1, 8)),
          "snow": (_stack(9, 0), _stack(9, 3), _stack(9, 5), _stack(9, 8))}

_RUST, _RUST_DARK = (0.60, 0.25, 0.08), (0.10, 0.035, 0.02)
_WET, _ALGAE = (0.035, 0.05, 0.05), (0.06, 0.12, 0.10)
_FOAM = (0.80, 0.86, 0.90)
_GRIME = (0.12, 0.12, 0.10)
_SHADE = (0.10, 0.11, 0.13)
_BRIGHT = ((0.70, 0.70, 0.68), (0.80, 0.80, 0.77), 0.5)   # 色は直線の運河の壁（SCENIC_STYLE の wall_col）と同じ。発光は 0.6 より少し弱く
_THIN = (0.055, (0.55, 0.55, 0.53))

LEAVES = {
    "rust": {"label": "1 扉のさびと水あか", "cells": _CELLS, "recommend": "a",
        "why": "桁から下へ細く垂れるので、扉が鋼に見えて重くならない。b は扉の赤が半分消える", "cases": {
        "a": ("縦のさび垂れ", {
            "door_stain_rust": ({"col": _RUST_DARK, "k": 0.60, "z": ("door_top", -0.5, -2.4), "noise": (2.6, 0.12, 0.50, 0.58, 3.0)},
                                {"col": _RUST, "k": 0.50, "z": ("door_top", -0.6, -2.8), "noise": (2.9, 0.12, 0.52, 0.60, 11.0)}),
            "masonry_stain_rust": ({"col": (0.42, 0.17, 0.06), "k": 0.30, "z": ("sill", 0.0, -1.6), "vmax": 3.94,
                                    "noise": (2.4, 0.12, 0.48, 0.56, 7.0)},)}),
        "b": ("下半分の水あかの帯", {
            "door_stain_rust": ({"col": (0.16, 0.18, 0.12), "k": 0.45, "z": ("door_low", 0.95, 1.35)},
                                {"col": (0.50, 0.50, 0.42), "k": 0.22, "z": ("door_low", 1.0, 1.4), "noise": (2.6, 0.5, 0.48, 0.58, 5.0)})}),
    }},
    "water": {"label": "2 水面と扉の境・漏水", "cells": _CELLS, "recommend": "a",
        "why": "扉が水に浸かって見え、台座と敷居の濡れた帯が 1 本につながる。b は動きが出るが、等倍では白が目立つ", "cases": {
        "a": ("水際の濡れた暗い帯", {
            "no_damp_water": True,
            "door_stain_water": ({"col": _WET, "k": 0.88, "z": ("water_lo", 0.55, 0.72)},),
            "masonry_stain_water": ({"col": _WET, "k": 0.88, "z": ("water", 0.55, 0.72), "vmax": 4.9},),
            "water_stain_water": ({"col": (0.01, 0.02, 0.04), "k": 0.60, "u": (-0.75, -1.3)},)}),
        "b": ("扉の下の白い漏れ", {
            "door_stain_water": ({"col": _FOAM, "k": 0.80, "z": ("door_low", 0.1, 0.9), "noise": (2.6, 0.10, 0.55, 0.62, 3.0)},),
            "masonry_stain_water": ({"col": (0.12, 0.15, 0.17), "k": 0.60, "z": ("sill", 0.0, -4.5), "vmax": 3.94, "noise": (1.5, 0.06, 0.40, 0.50, 3.0)},
                                    {"col": _FOAM, "k": 0.95, "z": ("sill", 0.0, -6.0), "vmax": 3.94, "noise": (2.6, 0.10, 0.54, 0.61, 3.0)}),
            "water_stain_water": ({"col": _FOAM, "k": 0.95, "u": (-0.9, -1.9), "noise": (2.2, 2.2, 0.40, 0.52, 9.0)},)}),
    }},
    "wall": {"label": "3 岸の壁の汚れ", "cells": _CELLS, "recommend": "a",
        "why": "直線の運河の染みと同じ濃さなので、台座と敷居が岸の壁とそろう。b は坂のタイルだけに雨だれが出て、隣の直線の壁と合わない", "cases": {
        "a": ("水際の染み（直線の運河と同じ）", {
            "no_damp_wall": True,
            "masonry_stain_wall": ({"col": _ALGAE, "k": 1.0, "z": ("water", 0.0, 1.2), "vmax": 4.9},)}),
        "b": ("暗い縦の雨だれ", {
            "wall_stain_wall": ({"col": _GRIME, "k": 0.50, "z": ("rim", -0.2, -2.0), "noise": (2.2, 0.10, 0.52, 0.62, 4.0)},),
            "masonry_stain_wall": ({"col": _GRIME, "k": 0.50, "z": ("deck", -0.1, -2.4), "noise": (2.2, 0.10, 0.52, 0.62, 4.0)},)}),
    }},
    "stone": {"label": "4 堰の壁を直線の壁に寄せる", "cells": _CELLS, "recommend": "c",
        "why": "a だけだと白い面に目地が強く出て、b だけだと灰色のまま。両方で直線の壁に一番近い", "cases": {
        "a": ("堰の側の壁を明るく", {"masonry_col": _BRIGHT}),
        "b": ("目地を薄く", {"joint": _THIN}),
        "c": ("明るく＋目地を薄く", {"masonry_col": _BRIGHT, "joint": _THIN}),
    }},
    "frame": {"label": "5 門枠の角と影", "cells": _CELLS, "recommend": "b",
        "why": "梁と柱の境が等倍でも読める。a は柱の片面だけ、c は等倍では縁が 1〜2px", "cases": {
        "a": ("柱の陰の面を濃く", {
            "pillar_stain_frame": ({"col": _SHADE, "k": 0.45, "shade": True},),
            "beam_stain_frame": ({"col": _SHADE, "k": 0.45, "shade": True},)}),
        "b": ("梁の下の影", {
            "pillar_stain_frame": ({"col": _SHADE, "k": 0.70, "z": ("beam", -0.35, -0.75)},),
            "beam_stain_frame": ({"col": _SHADE, "k": 0.55, "z": ("beam", 0.10, 0.18)},)}),
        "c": ("柱頭の縁取り", {"capital": True}),
    }},
    "hoist": {"label": "6 巻き上げ機の形", "cells": _CELLS, "recommend": "a",
        "why": "手すりより上に丸い車輪が出て、等倍でも巻き上げ機と読める。b は小屋 2 つに見える", "cases": {
        "a": ("車輪と上蓋", {"hoist": "wheels"}),
        "b": ("2 連の箱", {"hoist": "twin"}),
    }},
    "snow": {"label": "7 雪の積もり方", "cells": _CELLS, "recommend": "a",
        "why": "梁の上が白くなり、側面の灰色は残るので門の形が読める。b は台座も白くなり、雪の地面との境が弱い", "cases": {
        "a": ("梁と手すりの雪を厚く", {"snow": "beam"}),
        "b": ("壁の天端と台座にも", {"snow": "all"}),
    }},
}

_KEYS = ("door_stain_rust", "masonry_stain_rust", "door_stain_water", "masonry_stain_water", "water_stain_water", "no_damp_water",
         "wall_stain_wall", "masonry_stain_wall", "no_damp_wall", "masonry_col", "joint", "pillar_stain_frame", "beam_stain_frame",
         "capital", "hoist", "snow")


def apply(cfg, n, R, render):
    """このプロセスの中でだけ、閘門の描き分け（LOCK_DETAIL）を案の値にする。モジュールは sys.modules から引く（round_platform.py と同じ理由）"""
    mod = sys.modules["sheetlib.canal"]
    mod.LOCK_DETAIL.clear()
    mod.LOCK_DETAIL.update({key: cfg[key] for key in _KEYS if key in cfg})
