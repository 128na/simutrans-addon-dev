"""新交通（ami_guideway_*）の精細化のラウンド 1（#1730）。土台は屋根を両側にした版。"""
ROUND = "1"


def _way(col=0, n=3):
    """南北の直線を n 升並べる（奥の升から描く）"""
    return tuple((("ami_guideway_way", 0, col, 64 * k, -32 * k),) for k in range(n - 1, -1, -1))


def _station(n=3):
    """直線の上の途中の駅を n 升（奥の絵を全部、次に手前の絵）"""
    offs = [(64 * k, -32 * k) for k in range(n - 1, -1, -1)]
    return (_way(n=n) + (tuple(("ami_guideway_station", 0, 0, *o) for o in offs),)
            + (tuple(("ami_guideway_station", 1, 0, *o) for o in offs),))


WAY = ("ami_guideway_way", "ami_guideway_nopillar")
WAYCELLS = ({"stack": _way()}, ("ami_guideway_way", 0, 14), ("ami_guideway_way", 0, 18))
STCELLS = ({"stack": _station()},)
CARCELLS = tuple(("ami_guideway_car", 0, c) for c in (0, 1, 4, 5))

LEAVES = {
    "rut": {"label": "走行路の轍", "targets": WAY, "cells": WAYCELLS, "recommend": "3", "why": "中央の通路の縞に負けず、帯が読める",
            "cases": {"1": ("黒い帯", {"rut": "plain"}), "2": ("帯に濃い芯", {"rut": "core"}),
                      "3": ("帯＋通路の縞を弱める", {"rut": "core", "weakslat": True})}},
    "guide": {"label": "案内軌条の擦れ", "targets": WAY, "cells": WAYCELLS, "recommend": "1", "why": "当たり面の明るい線で軌条が読める",
              "cases": {"1": ("当たり面と油の線", {"guide": "shine"}), "2": ("脇の太い油の帯", {"guide": "oil"})}},
    "joint": {"label": "継ぎ目と雨だれ", "targets": WAY, "cells": WAYCELLS, "recommend": "1", "why": "等間隔の継ぎ目は模様にならない",
              "cases": {"1": ("横の継ぎ目", {"joint": "line"}), "2": ("継ぎ目と下の雨だれ", {"joint": "drip"})}},
    "brake": {"label": "駅の前後の制動の黒ずみ", "targets": ("ami_guideway_station",), "cells": STCELLS, "recommend": "1", "why": "轍より少し濃いほうが自然",
              "cases": {"1": ("薄め", {"brake": "light"}), "2": ("濃い", {"brake": "heavy"})}},
    "water": {"label": "桁の側面の水の跡", "targets": WAY, "cells": WAYCELLS, "recommend": "1", "why": "長さの違う細い筋は並びが目立たない",
              "cases": {"1": ("細い縦の筋", {"water": "thin"}), "2": ("下の縁の帯と継ぎ目下", {"water": "band"})}},
    "floor": {"label": "駅の床の材質", "targets": ("ami_guideway_station",), "cells": STCELLS, "recommend": "1", "why": "目地と点字の列で床と分かる",
              "cases": {"1": ("タイル目と点字", {"floor": "tile"}), "2": ("目地と踏み跡", {"floor": "wear"})}},
    "wall": {"label": "駅の壁と柵", "targets": ("ami_guideway_station",), "cells": STCELLS, "recommend": "2", "why": "柵が曇りガラスに見える",
             "cases": {"1": ("外の面の目地と雨だれ", {"wall": "joint"}), "2": ("柵を曇りガラス風", {"wall": "frost"})}},
    "roofmat": {"label": "屋根の材質", "targets": ("ami_guideway_station",), "cells": STCELLS, "recommend": "1", "why": "床の灰色と青みではっきり分かれる",
                "cases": {"1": ("青みの金属と折板の筋", {"roofmat": "blue"}), "2": ("明るい銀と軒の汚れ", {"roofmat": "silver"})}},
    "carroof": {"label": "車両の屋根", "targets": ("ami_guideway_car",), "cells": CARCELLS, "recommend": "1", "why": "空調の箱と筋が等倍で読める",
                "cases": {"1": ("大きい空調と筋", {"carroof": "ribs"}), "2": ("空調 2 つ", {"carroof": "units"})}},
    "under": {"label": "車両の床下", "targets": ("ami_guideway_car",), "cells": CARCELLS, "recommend": "1", "why": "足元の影で車両が浮かない",
              "cases": {"1": ("台車の影", {"under": "bogie"}), "2": ("裾の汚れ", {"under": "grime"})}},
    "pier": {"label": "柱の水の跡", "targets": ("ami_guideway_way",), "cells": (("ami_guideway_way", 0, 0),), "recommend": "1", "why": "柱の頭の下の筋",
             "cases": {"1": ("頭の下の雨筋", {"pier": True})}},
}


def apply(cfg, n, R, render):
    import guideway  # noqa: E402  bpy が要るので描くときに読む
    import guideway_station  # noqa: E402
    for key in list(cfg):
        guideway.OPT[key] = cfg[key]
        guideway_station.OPT[key] = cfg[key]
