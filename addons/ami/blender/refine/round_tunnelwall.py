"""精細化のラウンド（#933）の、トンネルの内壁の描き分け。blender/refine/round.py が AMI_FAMILY=tunnelwall のときに読む。
round_roadside.py と同じ形（ROUND_SETTINGS と apply）。

対象（round.py の FAMILIES の tunnelwall）: 開削・シールドの内壁 14 物（ami_tunnel_*）。土台は今の本番（render.py が import 時に
tunnel_walls.register で登録した描き分け）。

案の書き方（スキル refine-rounds の「案と選んだ組の書き方」）: 観点ごとに _CASES に土台との差分を書き、鍵 "<観点>_<案>" は空の土台に
差分 1 つだけを載せる。差分は tunnel_walls.parts の opt（キーと既定は tunnel_walls.py の OPT_DEFAULT。既定は今の本番の値）で、
apply が 14 物の描き分けを tunnel_walls.register で作り直す（"parts" だけが変わる。ほかのキーは本番の登録と同じく写す）。

葉を足すときの注意（2026-12-19、このラウンドの下調べ）:
- 内壁の部品は render の import 時に作られ、寸法と材質を部品の中に閉じ込める。モジュールの定数を書き換えるだけでは効かないので、opt で渡して作り直す
- 材質は名前で bpy の材質を引き直すので、案の材質には本番と別の名前を付ける（tunnel_walls._skin が辞書から名前を作る）
- 新しい部品は _far（手前を向く壁は作らない）と seen_part（分岐・十字の斜めの経路を作らない）を通す。並べる物は _bent も
- シールドの継ぎ目の隙間 seg_gap は、直線の _segments と分岐の _shell の両方が使う。周の向きの継ぎ目 seg_split は直線の輪だけ
- 照明は描画で光らせる（emit）だけで、本体の夜に光る特殊色は使っていない
"""

TILE = 10.0  # sheetlib.core.TILE（ここは bpy の無いプロセスでも読むので import しない）
_CONC = dict(kind="tiled", rgb=(0.60, 0.60, 0.58), amp=0.10, grain=5.0, stain=0.07, stain_scale=0.35)  # 本番の CONC・SEG と同じ作り
_LIGHT = (0.70, 0.70, 0.68)
_ROAD_SKIN = dict(kind="noisy", amp=0.12, scale=25.0, rough=0.9)  # 道路の壁のコンクリートの肌（render.ROAD_CONCRETE。refine-picks の下敷き）
_LAMP = dict(kind="plain", rgb=(1.0, 0.90, 0.70), emit=3.0)


def _dim(rgb, f):
    return tuple(x * f for x in rgb)


ROUND_SETTINGS = {
    "0null": {},  # 作りの確かめ: 何も変えない（今の src/ と同じ絵になるか）
    "0rereg": {"rereg": True},  # 作りの確かめ: 既定の opt で描き分けを作り直す（apply の作り直しが本番と同じ絵になるか）
}

# 観点 → 案 → 土台との差分（tunnel_walls.parts の opt のキー）
_CASES = {
    # 1 壁面の肌: 道路の壁の ±12%・Scale 25 のまだらを下敷きにする
    "1skin": {
        "1": {"wall_skin": dict(_ROAD_SKIN, rgb=_CONC["rgb"])},                                   # 壁の本体だけ
        "2": {"wall_skin": dict(_ROAD_SKIN, rgb=_CONC["rgb"]), "light_skin": dict(_ROAD_SKIN, rgb=_LIGHT)},  # 柱・梁・縁石も
        "3": {"wall_skin": dict(_ROAD_SKIN, rgb=_dim(_CONC["rgb"], 0.85)),                       # 2 を 15% 暗く（地下の暗さに寄せる）
              "light_skin": dict(_ROAD_SKIN, rgb=_dim(_LIGHT, 0.85))},
    },
    # 2 暗所の見え
    "2vis": {
        "1": {"cap_skin": dict(kind="plain", rgb=(0.85, 0.85, 0.83)), "light_skin": dict(kind="plain", rgb=(0.85, 0.85, 0.83))},  # 縁（笠木・縁石・柱・梁）を明るく
        "2": {"wall_skin": dict(_CONC, emit=0.3), "light_skin": dict(kind="plain", rgb=_LIGHT, emit=0.3),                       # 全部をわずかに光らせて陰の面を底上げ
              "cap_skin": dict(kind="plain", rgb=(0.22, 0.22, 0.21), emit=0.3)},
        "3": {"wall_skin": dict(_CONC, rgb=_dim(_CONC["rgb"], 0.75)), "cap_skin": dict(kind="plain", rgb=(0.85, 0.85, 0.83)),  # 面を暗く、縁を明るく
              "light_skin": dict(kind="plain", rgb=(0.85, 0.85, 0.83))},
    },
    # 3 開削の柱と梁（開削だけに効く）
    "3post": {
        "1": {"post_half": 0.45, "post_depth": 0.5, "beam_out": 0.6},          # 太い柱・梁を前へ
        "2": {"post_pitch": TILE / 2, "post_half": 0.5, "post_depth": 0.5},   # 間隔を倍（タイルに 2 本）で太く
        "3": {"beam": False, "post_pitch": TILE / 8, "post_half": 0.18},      # 梁なし・細い柱を倍の数（タイルに 8 本）
    },
    # 4 シールドの継ぎ目（シールドだけに効く）
    "4seg": {
        "1": {"seg_gap": 0.30},                                                       # 隙間を広く
        "2": {"seg_gap": 0.08, "joint_skin": dict(kind="plain", rgb=(0.40, 0.40, 0.39))},  # 隙間を狭く・目地を明るく（線を弱める）
        "3": {"seg_split": 3, "seg_split_gap": 0.12},                                 # 周の向きにも 3 つに分ける（セグメントの升目）
    },
    # 5 照明の列（口を足して試す）
    "5lamp": {
        "1": {"lamp": dict(kind="spot", skin=_LAMP, z=0.62, size=0.25, half_len=0.30, pitch=TILE / 4, angle=30)},  # 柱ごと・輪ごとの灯具
        "2": {"lamp": dict(kind="strip", skin=_LAMP, z=0.62, size=0.16, angle=30)},                               # 連続の帯
        "3": {"lamp": dict(kind="spot", skin=_LAMP, z=0.62, size=0.35, half_len=0.55, pitch=TILE / 2, angle=30)},  # 大きく・間隔を倍
    },
    # 7 水染み・さびの筋（tiled_concrete_material の streak・grime・tint）
    "7streak": {
        "1": {"wall_skin": dict(_CONC, streak=0.20)},                                        # 暗い縦の筋
        "2": {"wall_skin": dict(_CONC, streak=0.20, grime=0.25, grime_z=(0.0, 1.0))},       # 筋＋足元の水染み
        "3": {"wall_skin": dict(_CONC, streak=0.25, tint=(1.0, 0.93, 0.84))},               # 筋＋さびの色み
    },
}

for _v, _cs in _CASES.items():
    for _c, _d in _cs.items():
        ROUND_SETTINGS[f"{_v}_{_c}"] = dict(_d)


def apply(cfg, n, R, render):
    if not cfg:
        return
    opt = {k: v for k, v in cfg.items() if k != "rereg"}
    render.tunnel_walls.register(render.catalog, render._p, opt)
