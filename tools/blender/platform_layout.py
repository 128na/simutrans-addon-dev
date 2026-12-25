"""プラットホーム（OTRP の斜め・坂に建つ駅の建物。dims=1,1,112。AMI の ami_rail_platform。#691）の配置（layout）の番号の唯一の定義（Blender を使わない）。

描く側（sheetlib の rail_platform.py）は、どの基本形をどれだけ回すかを、dat を書く側（AMI の ami_dat.py）は、どの配置を手前の絵（frontimage）にするかを
ここから引く（sheet_rows.py と同じく、片方だけ直すと dat が別の層を指すため）。番号の意味は rail_platform.py の冒頭。

地図を 90 度回したときの番号は本体の obj/gebaeude.cc の rotate_layout（146〜190 行。OTRP-KUTAv6）を写した rotate_layout で求める。
28 の基本形を Z 軸のまわりに -90 度（北 → 東）ずつ回すと、全 112 が 1 回ずつ埋まる（platform_orbits が確かめる）。
"""
import math

PLATFORM_LAYOUTS = 112
_LAYOUT_ROTATE = (1, 8, 5, 10, 3, 12, 7, 14, 9, 0, 13, 2, 11, 4, 15, 6)  # gebaeude.cc の layout_rotate（平地の 16 配置）

# 28 の基本形: 平地（南北・奥の面）4、斜め（画面の縦・右岸）8、一段の坂 8、二段の坂 8
PLATFORM_BASES = (0, 2, 4, 6, *range(16, 24), 48, 50, 52, 54, 64, 66, 68, 70, 80, 82, 84, 86, 96, 98, 100, 102)


def rotate_layout(layout):
    """gebaeude.cc の rotate_layout の、dims=1,1,112 の generic_stop の分岐を写したもの"""
    if layout >= 48:
        group, flat = layout & 0xF0, layout & 0x0F
        new_flat = _LAYOUT_ROTATE[flat] % 48
        new_group = group if flat & 1 else group + (16 if group & 0x10 else -16)
        return new_group + new_flat
    if layout >= 16:
        vertical = (layout & 0x30) == 0x10
        inv = 0x30 | (8 if vertical else 1)
        if (layout & 6) in (2, 4) and vertical:
            inv |= 6
        return layout ^ inv
    return _LAYOUT_ROTATE[layout] % PLATFORM_LAYOUTS


def platform_orbits():
    """{layout: (基本形, 回す回数)}。基本形を Z 軸のまわりに -90 度 × 回数だけ回した絵がその layout"""
    out = {}
    for base in PLATFORM_BASES:
        layout = base
        for turn in range(4):
            if layout in out:
                raise SystemExit(f"[platform] layout {layout} が 2 回出る（基本形 {base} の {turn} 回目と {out[layout]}）")
            out[layout] = (base, turn)
            layout = rotate_layout(layout)
        if layout != base:
            raise SystemExit(f"[platform] 基本形 {base} が 4 回で戻らない（{layout}）")
    if sorted(out) != list(range(PLATFORM_LAYOUTS)):
        raise SystemExit(f"[platform] 埋まらない layout: {sorted(set(range(PLATFORM_LAYOUTS)) - set(out))}")
    return out


def rot(v, turn):
    """(x, y) を -90 度 × turn 回す（北 → 東。Blender の +x = 東、+y = 北）"""
    x, y = v
    for _ in range(turn % 4):
        x, y = y, -x
    return x, y


def base_across(base):
    """基本形の、way の中心からホームへ向かう向き（回す前）。斜めは右岸（北東）、平地・坂は西"""
    if 16 <= base < 48:
        return (1 / math.sqrt(2), 1 / math.sqrt(2))
    return (-1.0, 0.0)


def platform_is_front(layout, orbits=None):
    """手前の絵（frontimage）にする配置か。平地・坂は、回した後のホームの向きがカメラの側（x - y が正 = 画面の下）なら手前で、
    ビット 3 と一致することを確かめる。斜めは全部を奥の絵にする:
      - 画面の縦の斜め（16〜31）はホームが way の左右なので、向きで分けられない
      - 画面の横の斜めの手前の側（40〜47）も奥の絵にする。閉じた斜め（1 タイルに way が 2 本）で島式にすると、本体は北西の脚の台を先に、
        南東の脚の台を後に描き（obj/gebaeude.cc の display・display_after の is_back_leg_tile）、手前の絵は奥の絵の後に描くので、
        手前の絵にすると北西の脚の台（南東へ向く。40〜47）の外の縁の面が、南東の脚の台（北西へ向く。32〜39）の上面の上に 5px の帯で出る。
        奥の絵どうしなら、後に描く南東の脚の台が外の縁の面を隠す（#691）"""
    base, turn = (orbits or platform_orbits())[layout]
    x, y = rot(base_across(base), turn)
    depth = x - y
    if 16 <= layout < 48:
        if layout < 32:
            assert abs(depth) < 1e-6, (layout, depth)
        else:
            assert (depth > 0.5) == bool(layout & 8), (layout, base, turn, depth)
        return False
    front = depth > 0.5
    assert front == bool(layout & 8), (layout, base, turn, depth)
    return front


def canopy_lit(layout):
    """上屋つきのホームで、床に灯りの光が落ちる配置か（#1419）。灯具の無い、斜めの角の三角（基本形が偶数の斜め）だけ落ちない"""
    return not (16 <= layout < 48 and platform_orbits()[layout][0] % 2 == 0)


def canopy_split(layout):
    """上屋つきのホーム（#1354）で、奥の絵と手前の絵に分ける配置か。None = 分けない（低いホームと同じ 1 枚）。
      "roof"   二段の坂で北・西が高い奥のホーム（96〜103）。屋根だけを手前の絵にする。屋根まで奥の絵に入れると、高い端の屋根の上端が y17 より上に出て、
               本体が数える建物の高さが 3 段になり、平地の上屋の上にも高架を引けなくなる（本体は奥の絵だけを数える）。奥のホームの屋根は車両より上に写るので、
               車両の後に描いても車両を隠さない
      "canopy" 画面の横の斜めの手前の側（40〜47）。床は低いホームと同じ理由で奥の絵のまま、上屋を手前の絵にする。奥の絵に入れると、同じマスの車両だけが
               屋根の上に描かれ、隣のマスの車両は屋根の下になって、タイルごとに前後が入れ替わる"""
    if 96 <= layout < 104:
        return "roof"
    if 40 <= layout < 48:
        return "canopy"
    return None
