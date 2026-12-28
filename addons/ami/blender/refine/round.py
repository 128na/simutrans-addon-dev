"""精細化のラウンド（#56）の版を作る。名前は元の名前の末尾に _round<n> を付け、今の版と同じゲームに並べて比べる。

アドオンのディレクトリで:

    python -X utf8 blender/refine/round.py 0     # ラウンド 0（今の src/ をそのまま）の pak を作る（Blender を使わない）
    python -X utf8 blender/refine/round.py <n>   # 描いた絵（work/rounds/round<n>/src/）があれば、それから work/rounds/ami_round<n>.pak を作り直す
    python -X utf8 blender/refine/round.py <n> --write-record   # 記録の pak（git で追跡する rounds/ami_round<n>.pak）を作り直す

対象は在来線一式（ROUND_TARGETS）。描いた絵は work/rounds/round<n>/src/ に置き、src/・dist/ は変えない。
描かなかったシート（ラウンド 0 の全部、ラウンドで変えない絵）は src/ のものを使う。
dat は src/ のものを写し、ami_ で始まる名前を全部 _round<n> 付きにする（画像の参照・トンネルの way= も）。
ラウンド 8（2026-11-20）で、在来線のラウンド 7 の描き分けを render.py（と共有の sheetlib）に入れた。ラウンド 1〜7 の鍵と、それを描く
関数（_render・_trial_parts）は、入れる前の render.py に重ねる作りで、今の render.py に重ねると二重にかかるので、#351 で外した。
試した葉と決めた値は docs/records/2026-11-20_ami-refine-round<n>.md、外す前の設定と関数は a15b576 のこのファイルにある。
在来線の次のラウンドを回すときは、ほかの系統と同じく今の render.py を土台にした round_<系統>.py（ROUND_SETTINGS と apply）を足し、
FAMILIES の rail_ballast の module に名前を書く（鍵の検査と描く入口は module で分かれるので、ほかは変えなくてよい。今の render.py はまくらぎの間隔 render.SLEEPER_PITCH を描くときに読むので、間隔を変えるときはその値を書き換える。行き止まりと斜めは _sleeper_fit が辺から数え直す）。

系統（family）: 在来線一式のほかの系統は、環境変数 AMI_FAMILY で選ぶ（FAMILIES。既定は rail_ballast）。
系統ごとの描き分けは FAMILIES の module（blender/refine/round_<系統>.py）の ROUND_SETTINGS か LEAVES（観点 × 案。leaves.py の冒頭）と
apply(cfg, n, R, render)（render.py の設定の上に重ねる）。観点 × 案と選んだ組は combine.py でまとめて描く（#886）。
今は鍵を持たない系統は、共有の round_null.py を使う（#1076。足場の確かめの鍵 0null だけが描ける）。次のラウンドを回すときは
round_<系統>.py を足して module を書き換える。
module が None の系統（今は rail_ballast）は描き分けの鍵を持たず、描かずに pak を作る（ラウンド 0 など）ことだけができる。
描いた絵は work/rounds/<系統>/round<n>/src/、pak は work/rounds/ami_<系統>_round<n>.pak（rail_ballast だけは前からの名前のまま）。
--write-record を付けたときだけ rounds/ の同じ名前に作る（記録としてコミットする pak。確かめで流しても書き換わらない。#645）。

    AMI_FAMILY=airport AMI_ROUND=0null python -X utf8 ../../tools/blender/render_parallel.py --entry blender/refine/round.py <対象 ...>
    AMI_FAMILY=airport python -X utf8 blender/refine/round.py 0null
    AMI_FAMILY=airport python -X utf8 blender/refine/round.py --targets   # その系統の描く対象を出す
"""
import fnmatch
import importlib
import glob
import os
import re
import shutil
import subprocess
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_BLENDER = os.path.dirname(_HERE)  # 本番の描画（render.py・catalog.py など）
ROOT = os.path.dirname(_BLENDER)
sys.path.insert(0, _HERE)
import leaves as L  # noqa: E402

# 在来線一式の dat（src/ の名前）と、描く対象（render.py の SHEETS の名前）
ROUND_DATS = ("ami_rail_ballast", "ami_rail_ballast_base_*", "ami_rail_ballast_elev_*", "ami_rail_ballast_bridge",
              "ami_rail_ballast_tunnel", "ami_wall_rail_*", "ami_pier_rail", "ami_pier_rail_gate")
ROUND_TARGETS = (["ami_rail_ballast"] + [f"ami_rail_ballast_base_{v}" for v in ("single", "back", "center", "front")]
                 + [f"ami_wall_rail_{v}_catenary" for v in ("single", "back", "center", "front")]
                 + [f"ami_wall_rail_twin_catenary_{v}" for v in ("back", "front")]
                 + [f"ami_rail_ballast_elev_{v}" for v in ("single", "back", "center", "front")]
                 + ["ami_pier_rail", "ami_pier_rail_gate", "ami_rail_ballast_bridge", "ami_rail_ballast_tunnel"])

# 旧描画位置（SIS に合う。#26）の物は、ラウンドの対象にしない（glob の ami_wall_rail_*・ami_rail_slab_* などに合ってしまうため）。catalog.is_old と同じ
# 対象にしなくてよい理由（#1002）: 旧の描く設定は render.py が新の設定から導く（違いは基準面・持ち分と、行き止まりの道床・坑口の値）ので、
# 新に入れた設定は旧にも効く。本番に入れるときは、旧のシートも描き直す。
# 記録 docs/records/2026-12-20_ami-old-position-inherit.md
_OLD_NAME = re.compile(r"ami_(rail_[a-z]+_old(_|$)|wall_rail_old_|pier_rail_old)")


def _is_old(name):
    return _OLD_NAME.match(name) is not None


# 漁港まわりのコンクリートの系統（#1731）が描く対象
HARBOR = ("ami_quay_*", "ami_wave_stop*", "ami_lighthouse_*", "ami_market_*",
          *(f"ami_fishing_{k}" for k in ("net", "pots", "boxes", "wooden_boat", "boat", "kei_truck", "forklift", "banya", "gear_shed")),
          "ami_sidewalk_concrete",
          "ami_fire_station", "ami_ropeway_base", "ami_ropeway_summit", "ami_ropeway_hall")
# 和の建物の系統（#1747）が描く対象
WA = ("ami_shrine_wood", "ami_shrine_red", "ami_chozuya_wood", "ami_chozuya_red", "ami_footbath_pavilion", "ami_onsen_derrick", "ami_ryokan_copper")
# 系統 → pak に入れる dat（src/ の名前。glob）と描く対象（render.py の SHEETS の名前。glob）。
# pak には、見本が _round<n> の名前で引く物を全部入れる（描かなかったシートは src/ のものを写す）。
# 在来線の壁・架線・橋脚は rail_ballast のラウンドで描いた物で、rail_slab の pak には src/ のまま入れる（スラブ軌道の見本 sample.nut が引くため）。
FAMILIES = {
    "rail_ballast": {"dats": ROUND_DATS, "targets": ROUND_TARGETS, "module": None},
    "rail_slab": {"dats": ("ami_rail_slab", "ami_rail_slab_base_*", "ami_rail_slab_elev_*", "ami_rail_slab_bridge",
                           "ami_rail_slab_tunnel", "ami_wall_rail_*", "ami_pier_rail", "ami_pier_rail_gate"),
                  "targets": ("ami_rail_slab", "ami_rail_slab_*"), "module": "round_null"},
    "guideway": {"dats": ("ami_guideway_*",), "targets": ("ami_guideway_*",), "module": "round_null"},
    "tram": {"dats": ("ami_tram",), "targets": ("ami_tram",), "module": "round_null"},
    "road": {"dats": ("ami_road_*", "ami_wall_road_*", "ami_pier_road", "ami_sidewalk"),
             "targets": ("ami_road_*", "ami_wall_road_*", "ami_pier_road", "ami_sidewalk"), "module": "round_null"},
    # 第 4 弾の物（#256）: 幹線道路・円弧と L 字の道路・Y 字と三方分岐。道路一式（road と同じ対象）に、今の本番を土台にした汚しを重ねる
    "road4": {"dats": ("ami_road_*", "ami_wall_road_*", "ami_pier_road", "ami_sidewalk"),
              "targets": ("ami_road_*", "ami_wall_road_*", "ami_pier_road", "ami_sidewalk"), "module": "round_null"},
    # 第 3 弾の物（#197）: 路面表示（ami_mark_*）。一緒に試した運河は系統から外した（#680）
    "wave3": {"dats": ("ami_mark_*",), "targets": ("ami_mark_*",), "module": "round_null"},
    # 第 5 弾の物（#331）: 路面の色・黄色の中央線・交差点の中心の印（ami_mark_* の見本が _round<n> で引くので、路面表示は全部 pak に入れる）と
    # 転車台・遷車台。描くのは試す物だけ（ほかの路面表示は src/ のまま）
    "wave5": {"dats": ("ami_mark_*", "ami_rail_turntable"),
              "targets": ("ami_mark_paving_*", "ami_mark_center_yellow", "ami_rail_turntable"), "module": "round_null"},
    # 第 6 弾の物（#373）: 狭軌・リニア・ラウンドアバウト・盛土の建物と、溜めてあったモノレールの細部（跨座式の高架・懸垂式）
    "wave6": {"dats": ("ami_narrow_wood", "ami_narrow_ballast", "ami_narrow_ballast_tunnel", "ami_maglev_[bgt]*", "ami_mark_roundabout",
                       "ami_embankment_building*", "ami_monorail_straddle*", "ami_monorail_suspended*"),
              "targets": ("ami_narrow_*", "ami_maglev_*", "ami_mark_roundabout", "ami_embankment_building*", "ami_monorail_straddle*",
                          "ami_monorail_suspended*"), "module": "round_null"},
    # 歩道まわりの物（#874）: 歩道の種類・高架の歩道（ami_sidewalk_<舗装>・_elev）、生け垣・街路樹・電柱（ami_sidewalk_hedge_*・_tree_*・_pole_*）、
    # 歩道の柵と柵つきの電柱（ami_wall_sidewalk_*）。ami_sidewalk 本体（道路のラウンドで通した物）は入れない（描かず、pak にも入れない）。
    # 道路の電柱（ami_road_pole_*）と中央分離帯の植栽（ami_wall_road_*_planter）は、部品の関数を共有するが #874 の外なので入れない
    "sidewalk": {"dats": ("ami_sidewalk_*", "ami_wall_sidewalk_*"),
                 "targets": ("ami_sidewalk_*", "ami_wall_sidewalk_*"), "module": "round_null"},
    # 路面表示の「その後に足した」19 物（#873）: T 字の腕の役割・6 車線の T 字・中心の閉じた側・高速の本線の列だけの分岐合流・輪の 2 物目。
    # 見本が ami_mark_* を _round<n> の名前で引くので、路面表示は全部 pak に入れる（描くのは 19 物だけ。ほかは src/ のまま）
    "marking": {"dats": ("ami_mark_*",),
                "targets": tuple(f"ami_mark_{k}" for k in (
                    "expwy_a", "expwy_b", "expwy_c", "expwy_ramp_diverge", "expwy_ramp_merge", "junction2_tb", "junction2_ts",
                    "junction4_e", "junction4_in_t", "junction4_out_ts", "junction6_cl_e", "junction6_cl_n", "junction6_cl_s",
                    "junction6_cl_w", "junction6_e", "junction6_in_t", "junction6_in_tb", "junction6_m_tb", "roundabout_b")),
                "module": "round_null"},
    # 道路まわりの物（#875）: 中央分離帯・植栽の壁（ami_wall_road_<版>_divider・_planter。twin は絵を持たない）、道路の電柱（ami_road_pole_*）、
    # 板のある道路標識（ami_sign_<種>）。信号機（ami_sign_traffic_light）・横断歩道の標識（板が無い）・clear の壁・under・lane は入れない
    # 6 車線の分離帯の植栽（ami_wall_road_median_planter）は別の作り（median_plants.py。#1091）なので [!m] で外す
    "roadside": {"dats": ("ami_wall_road_*_divider", "ami_wall_road_[!m]*_planter", "ami_road_pole_*", "ami_sign_min_*", "ami_sign_one_way",
                          "ami_sign_speed_*", "ami_sign_stop"),
                 "targets": ("ami_wall_road_*_divider", "ami_wall_road_[!m]*_planter", "ami_road_pole_*", "ami_sign_min_*", "ami_sign_one_way",
                             "ami_sign_speed_*", "ami_sign_stop"), "module": "round_null"},
    # 在来線の種類違い（#922）: 弾性まくらぎ直結軌道・ラダー・木まくらぎ・FFU。描くのは 17 物（直結・ラダーは地上とトンネル、木は全部の版、FFU は地上とトンネル）。
    # 旧描画位置（_old）は描かない（pak には src/ のまま入れる。見本が引く壁・橋脚も同じ）。targets は glob にしない（_old などを拾う）
    "rail_variants": {"dats": ("ami_rail_concrete", "ami_rail_concrete_*", "ami_rail_ladder", "ami_rail_ladder_*", "ami_rail_wood",
                               "ami_rail_wood_*", "ami_rail_ffu", "ami_rail_ffu_tunnel", "ami_wall_rail_*", "ami_pier_rail", "ami_pier_rail_gate"),
                      "targets": ("ami_rail_concrete", "ami_rail_concrete_tunnel", "ami_rail_ladder", "ami_rail_ladder_tunnel", "ami_rail_wood",
                                  *(f"ami_rail_wood_{x}_{v}" for x in ("base", "elev") for v in ("single", "back", "center", "front")),
                                  "ami_rail_wood_bridge", "ami_rail_wood_tunnel", "ami_rail_ffu", "ami_rail_ffu_tunnel",
                                  # 選んだ組の段（2026-12-19）で足した: 直結・ラダーの基盤・高架・橋（ユーザーの決め「そろえる」。2a をここにも当てる）
                                  *(f"ami_rail_{t}_{x}_{v}" for t in ("concrete", "ladder") for x in ("base", "elev")
                                    for v in ("single", "back", "center", "front")),
                                  "ami_rail_concrete_bridge", "ami_rail_ladder_bridge"),
                      "module": "round_null"},
    # 踏切（#915）: 線路 × 道路の踏切（ami_crossing_road_<道路>）、狭軌 × 道路（ami_crossing_narrow_road_<道路>）、狭軌 × 線路（ami_crossing_narrow_rail）
    # の 9 枚と、それを引く dat 32 個（src/ の ami_crossing_* の全部。運河の踏切は配らなくなり src/ に無い。#680）。
    # 踏切は道路のシートを src/ から写す（sheetlib の crossing_sheet）ので、道路のシートは描かない
    "crossing": {"dats": ("ami_crossing_*",),
                 "targets": ("ami_crossing_road_*", "ami_crossing_narrow_road_*", "ami_crossing_narrow_rail"),
                 "module": "round_null"},
    # 空港（#934）: 大型の誘導路・路肩・エプロン 2 種・滑走路と路肩・滑走路の端の建物 2 種の 14 個（src/ の ami_taxiway_*・ami_apron*・ami_runway_*）
    "airport": {"dats": ("ami_taxiway_*", "ami_apron*", "ami_runway_*"),
                "targets": ("ami_taxiway_*", "ami_apron*", "ami_runway_*"), "module": "round_null"},
    # 料金所（#934）: 有人・ETC 専用 × 向かい合う 1 車線ずつ・同じ向き 2 車線の 4 個
    "tollgate": {"dats": ("ami_tollgate_*",), "targets": ("ami_tollgate_*",), "module": "round_null"},
    # トンネルの内壁（#933）: 開削・シールドの内壁 14 物（#688）。奥の壁だけ backimage。降雪の絵は無い
    "tunnelwall": {"dats": ("ami_tunnel_*",), "targets": ("ami_tunnel_*",), "module": "round_null"},
    # 斜張橋の飾り（#933）: 4 物（#382）。夏・雪 × 東西・南北 × 7 タイル
    "stayed": {"dats": ("ami_stayed_*",), "targets": ("ami_stayed_*",), "module": "round_null"},
    # 盛土（法面。#939）: 盛土の way（front・back と _closed・_pyramid）と盛土の建物（building・building_corner）。
    # どれも render.py の _emb_skin の法枠の材質を使うので、材質の案は建物にも同じにかかる
    "embankment": {"dats": ("ami_embankment_*",), "targets": ("ami_embankment_*",), "module": "round_null"},
    # 車庫・操車場・路面軌道の架線と石畳（#998）: 車庫 6 物（船の車庫は精細化の対象に入れていない）・操車場・路面軌道の架線・石畳の路面軌道。
    # 路面軌道（ami_tram）は描かず、架線の見本が引くので pak にだけ入れる
    "depot": {"dats": tuple(f"ami_{k}_depot" for k in ("rail", "tram", "road", "monorail", "maglev", "narrow"))
              + ("ami_rail_yard", "ami_tram", "ami_tram_stone", "ami_tram_catenary"),
              "targets": tuple(f"ami_{k}_depot" for k in ("rail", "tram", "road", "monorail", "maglev", "narrow"))
              + ("ami_rail_yard", "ami_tram_stone", "ami_tram_catenary"), "module": "round_null"},
    # 旅客ホーム（#1066）: 低いホーム ami_rail_platform（112 配置 × 夏・雪の 1 枚のシート）
    "platform": {"dats": ("ami_rail_platform",), "targets": ("ami_rail_platform",), "module": "round_null"},
    # 道路の信号機（#1065）: 左側通行用と右側通行用の 2 物（#824・#890）。roadside の系統には入れていない（板の標識と描く関数が別）
    "traffic_light": {"dats": ("ami_sign_traffic_light", "ami_sign_traffic_light_rhd"),
                      "targets": ("ami_sign_traffic_light", "ami_sign_traffic_light_rhd"), "module": "round_null"},
    # 水路の踏切（#1067）: 跳ね橋の 7 個（ami_crossing_<線路 4・道路 3>_canal）と、そのシート 4 枚（ami_crossing_canal_<rail|道路 3>）。
    # 奥の絵の下地の運河（ami_canal）と床の道路のシートは src/ から写す（canal_crossing.py）ので描かない。踏切（crossing）の系統とは別
    "canal_crossing": {"dats": ("ami_crossing_*_canal",), "targets": ("ami_crossing_canal_*",), "module": "round_null"},
    # 跨座式モノレールの地上とトンネル（#1067）: 桁の上面と雪だけを試す。高架の 3 版（ami_monorail_straddle_elev_*）は描かず、pak にも入れない
    "monorail_straddle": {"dats": ("ami_monorail_straddle", "ami_monorail_straddle_tunnel"),
                          "targets": ("ami_monorail_straddle", "ami_monorail_straddle_tunnel"), "module": "round_monorail_straddle"},
    # 景観の運河の閘門（坂のセル。#1169）: ami_canal_scenic の 1 枚。平らなセルは変えない
    "canal_lock": {"dats": ("ami_canal_scenic",), "targets": ("ami_canal_scenic",), "module": "round_null"},
    # 大型の駐機場と 3×3 の格納庫（#1057）: 駐機場・格納庫の建物・口の升の車庫の 3 物（#1046）
    "airport_large": {"dats": ("ami_air_stop_large", "ami_air_stop_large_bridge", "ami_hangar_3x3", "ami_hangar_3x3_bay"),
                      "targets": ("ami_air_stop_large", "ami_air_stop_large_bridge", "ami_hangar_3x3", "ami_hangar_3x3_bay"), "module": "round_null"},
    # 漁港まわり（#1731）: 岸壁と同じコンクリートの物（岸壁・胸壁・消波ブロックの停留所・灯台・漁港の飾り・荷さばき場・明るいコンクリートの舗装）と、
    # 消防車庫、ロープウェイの駅の内壁。草の版（_grass）はコンクリートの床を持たないので入れない。
    # 道路の属性の舗装（ami_sidewalk_concrete_road）は、舗装のシートの絵を使うので描かず、pak にだけ入れる。
    # ラウンド 1 で選んだ組は本番に入れた（weathered_concrete.py ほか。案は docs/records/2026-12-28_ami-harbor-refine-round1.md、
    # 案のコードは #1731 の PR のコミット "ami: add the harbor refine round (#1731)" の round_harbor.py）
    "harbor": {"dats": (*HARBOR, "ami_sidewalk_concrete_road"), "targets": HARBOR, "module": "round_null"},
    # 和の建物の屋根・朱塗り・雪（#1747）: 社殿・手水舎・四阿の足湯・櫓と、緑の屋根の旅館。木・瓦・石の質感（ラウンド 1。#1737）は本番に入っている
    "wa": {"dats": WA, "targets": WA, "module": "round_wa"},
}
FAMILY = os.environ.get("AMI_FAMILY", "rail_ballast")
if FAMILY not in FAMILIES:
    sys.exit(f"[round] AMI_FAMILY は {' '.join(FAMILIES)} のどれか: {FAMILY}")


# module が None の系統の描き分けの鍵（rail_ballast のラウンド 1〜7 は本番に入れたので #351 で外した。上の説明）
ROUND_SETTINGS = {}


def round_dir(n):
    if FAMILY == "rail_ballast":
        return os.path.join(ROOT, "work", "rounds", f"round{n}")
    return os.path.join(ROOT, "work", "rounds", FAMILY, f"round{n}")


def pak_path(n, record=False):
    """ラウンドの pak の場所。record のときだけ git で追跡する rounds/（記録）、ほかは git 管理外の work/rounds/"""
    name = f"ami_round{n}.pak" if FAMILY == "rail_ballast" else f"ami_{FAMILY}_round{n}.pak"
    return os.path.join(ROOT, *(("rounds",) if record else ("work", "rounds")), name)


def family_targets(names):
    """系統の描く対象（FAMILIES の targets の glob を、render.py の SHEETS の名前 names に当てる。並びは names の順）。"""
    pats = FAMILIES[FAMILY]["targets"]
    return [t for t in names if not _is_old(t) and any(fnmatch.fnmatchcase(t, p) for p in pats)]


def _settings(mod):
    """鍵 → 設定と、LEAVES から作った鍵。選んだ組は環境変数 AMI_PICKS（leaves.py。#886）。"""
    picks = os.environ.get("AMI_PICKS") if getattr(mod, "LEAVES", None) else None
    return L.settings(mod, picks)


def _check_picks(mod, n):
    """選んだ組の鍵は、置き場の絵を描いた組（picks.txt）と違う AMI_PICKS で描く・組むと、前の組の絵が混ざるので止める"""
    text = os.environ.get("AMI_PICKS")
    if text is None or n != getattr(mod, "ROUND", None) or not getattr(mod, "LEAVES", None):
        return
    suffix = "256" if os.environ.get("SHEET_PAK_SIZE") == "256" else ""
    path = os.path.join(round_dir(n), f"picks{suffix}.txt")
    if os.path.isfile(path):
        with open(path, encoding="utf8") as f:
            drawn = f.read().strip()
        if drawn != L.picks_text(L.parse_picks(text, mod.LEAVES), mod.LEAVES):
            raise ValueError(f"AMI_PICKS（{text}）が描いてある組（{drawn}）と違う。違う組は combine.py {FAMILY} で描く")


def _render_family(n):
    """rail_ballast 以外の系統: blender/refine/round_<系統>.py の apply で render.py の設定に重ねてから描く。"""
    import render  # noqa: E402
    import sheetlib as R  # noqa: E402
    mod = importlib.import_module(FAMILIES[FAMILY]["module"])
    table, made = _settings(mod)
    _check_picks(mod, n)
    if n not in table:
        raise KeyError(f"系統 {FAMILY} に無いラウンドの鍵: {n}（選んだ組の鍵は AMI_PICKS が要る）")
    cfg = L.Tracked(table[n]) if n in made else table[n]
    mod.apply(cfg, n, R, render)
    if n in made and cfg.unread():   # 書き間違えた案が、土台と同じ絵になる前に止める
        raise ValueError(f"鍵 {n} の {cfg.unread()} を {FAMILIES[FAMILY]['module']}.apply が読まない")
    _run(n, R, render, family_targets(list(render.SHEETS)))


def _run(n, R, render, targets):
    import sheetlib.sheetlib as S  # noqa: E402
    import sheetlib.cells as C  # noqa: E402
    import sheetlib.core as K  # noqa: E402
    import sheet_settings  # noqa: E402
    S.SRC = os.path.join(round_dir(n), "src" + sheet_settings.SUFFIX)
    # 一時ファイルもラウンドごとに分ける（同じ対象を別のラウンドで同時に描くと、work/ の同じ名前の一時ファイルを取り合う）
    # R.WORK は、車庫などの建物のシートを入口（render.py）が描くときに引く
    for m in (K, C, S, R):
        m.WORK = K.cell_dir(os.path.join(round_dir(n), "tmp" + sheet_settings.SUFFIX))
    os.makedirs(K.WORK, exist_ok=True)
    R.run_targets({k: v for k, v in render.SHEETS.items() if k in targets}, list(targets))


def _graft_ex(out, out_src, suffix, bases):
    """ラウンドの pak に、分岐の追加画像（ex 画像。絵の番号 26〜35）を継ぎ足す（build.py の graft_ex と同じ。#256）。
    src/ex_donors.dat の提供用の物のうち、この pak に入れた物（bases。suffix 抜きの名前）のものだけを、名前に suffix を付けて作る"""
    sys.path.insert(0, os.path.join(ROOT, "pack"))
    sys.path.insert(0, os.path.join(ROOT, "..", "..", "tools", "blender"))
    import ex_graft  # noqa: E402
    from donor_dat import DONOR_DAT, DONOR_SUFFIX  # noqa: E402
    with open(os.path.join(ROOT, "src", DONOR_DAT), encoding="utf8") as f:
        blocks = re.split(r"(?m)^(?=obj=)", f.read())
    keep = []
    for b in blocks:
        m = re.search(r"(?m)^name=(\S+?)" + re.escape(DONOR_SUFFIX) + r"\s*$", b)
        if b.startswith("obj=") and m and m[1] in bases:
            keep.append(re.sub(r"\b(ami_[a-z0-9_]+?)(?=\.\d|\b)", lambda mm: mm[1] + suffix, b)
                        .replace(DONOR_SUFFIX + suffix, suffix + DONOR_SUFFIX))
    if not keep:
        return 0
    name = "donors_ex.dat"
    with open(os.path.join(out_src, name), "w", encoding="utf8", newline="\n") as f:
        f.write("".join(keep))
    pak = os.path.join(out_src, "donors_ex.pak")
    r = subprocess.run(["makeobj", "pak256", pak, name], cwd=out_src, capture_output=True, text=True, encoding="utf8", errors="replace")
    if r.returncode != 0 or any("warning" in x.lower() or "error" in x.lower() for x in (r.stdout + r.stderr).splitlines()):
        print(r.stdout + r.stderr)
        sys.exit("[round] 提供用の pak が失敗か警告あり")
    _, root = ex_graft.read_pak(pak)
    donors = {n: node for n, node in ex_graft.objects(root).items() if n.endswith(DONOR_SUFFIX)}
    done = ex_graft.graft(out, donors)
    if len(done) != len(donors):
        sys.exit(f"[round] 継ぎ足す対象 {len(donors)} 個のうち {len(done)} 個にしか継ぎ足せなかった")
    return len(done)


def _pack(n, record=False):
    suffix = f"_round{n}"
    drawn = os.path.join(round_dir(n), "src")
    out_src = os.path.join(round_dir(n), "pak_src")
    shutil.rmtree(out_src, ignore_errors=True)
    os.makedirs(out_src)
    rename = lambda text: re.sub(r"\b(ami_[a-z0-9_]+?)(?=\.\d|\b)", lambda m: m[1] + suffix, text)
    dats = sorted({p for g in FAMILIES[FAMILY]["dats"] for p in glob.glob(os.path.join(ROOT, "src", g + ".dat"))
                   if not _is_old(os.path.basename(p)[:-4])})
    sheets = set()
    names = []
    for d in dats:
        with open(d, encoding="utf8") as f:
            text = f.read()
        sheets |= set(re.findall(r"=\s*>?\s*(ami_[a-z0-9_]+)\.\d", text))
        base = os.path.basename(d)[:-4] + suffix
        with open(os.path.join(out_src, base + ".dat"), "w", encoding="utf8", newline="\n") as f:
            f.write(rename(text))
        names.append(base + ".dat")
    for s in sorted(sheets):
        src = os.path.join(drawn, s + ".png")
        if str(n) == "0" or not os.path.exists(src):
            src = os.path.join(ROOT, "src", s + ".png")
        shutil.copy(src, os.path.join(out_src, s + suffix + ".png"))
    out = pak_path(n, record)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    r = subprocess.run(["makeobj", "pak256", out, *names], cwd=out_src, capture_output=True, text=True,
                       encoding="utf8", errors="replace")
    text = r.stdout + r.stderr
    if r.returncode != 0 or any("warning" in line.lower() or "error" in line.lower() for line in text.splitlines()):
        print(text)
        sys.exit(f"[round] makeobj が失敗か警告あり: {out}")
    bases = {nm[:-len(suffix + ".dat")] for nm in names}
    n_ex = _graft_ex(out, out_src, suffix, bases)
    print(f"[round] {out}: {len(names)} dat, {len(sheets)} シート, 分岐の追加画像 {n_ex} 個")


if __name__ == "__main__":
    try:
        import bpy  # noqa: F401
    except ImportError:
        import argparse
        ap = argparse.ArgumentParser(
            prog="round.py", allow_abbrev=False, description="精細化のラウンドの pak を作る（Blender を使わない）。系統は環境変数 AMI_FAMILY（既定 rail_ballast）。")
        ap.add_argument("rounds", nargs="*", metavar="鍵", help="ラウンドの鍵（ROUND_SETTINGS の鍵。例: 0・1sh）。並べると順に pak を作る")
        ap.add_argument("--targets", action="store_true", help="その系統の描く対象を出す（pak は作らない）")
        ap.add_argument("--write-record", action="store_true", help="記録の pak（git で追跡する rounds/）を作り直す（既定は work/rounds/）")
        ap.add_argument("--pak-path", action="store_true", help="鍵の pak の場所（アドオンからの相対）を出す（pak は作らない）")
        args = ap.parse_args()
        if args.pak_path:
            for key in args.rounds:
                print(os.path.relpath(pak_path(key, args.write_record), ROOT).replace(os.sep, "/"))
        elif args.targets:
            if args.rounds:
                ap.error("--targets には鍵を渡さない")
            sys.path.insert(0, _HERE)
            names = [os.path.basename(p)[:-4] for p in sorted(glob.glob(os.path.join(ROOT, "src", "*.png")))]
            print(" ".join(ROUND_TARGETS if FAMILY == "rail_ballast" else family_targets(names)))
        else:
            if not args.rounds:
                ap.error("鍵を 1 つ以上渡す")
            # 案の鍵は "<n>_<観点>_<案>"（スキル refine-rounds の「案と選んだ組の書き方」）なので _ も通す（#873）
            bad = [k for k in args.rounds if not re.fullmatch(r"[0-9A-Za-z_]+", k)]
            if bad:
                ap.error("鍵の形でない引数: " + " ".join(bad))
            # 綴り違い（abc など）で空の名前の pak を作らない: 系統の ROUND_SETTINGS の鍵、ラウンド 0、描いた絵のあるラウンドだけ受ける
            sys.path.insert(0, _HERE)
            mod = FAMILIES[FAMILY]["module"]
            known = set(ROUND_SETTINGS if mod is None else _settings(importlib.import_module(mod))[0])
            unknown = [k for k in args.rounds if k != "0" and k not in known and not os.path.isdir(os.path.join(round_dir(k), "src"))]
            if unknown:
                ap.error(f"系統 {FAMILY} に無いラウンドの鍵: " + " ".join(unknown))
            for key in args.rounds:
                if mod is not None:
                    _check_picks(importlib.import_module(mod), key)
                _pack(key, args.write_record)
    else:
        sys.path.insert(0, _HERE)
        sys.path.insert(0, _BLENDER)
        sys.path.insert(0, os.path.join(ROOT, "..", "..", "tools", "blender"))
        if FAMILIES[FAMILY]["module"] is None:
            sys.exit(f"[round] {FAMILY} の描き分けの鍵は無い（#351 で外した。冒頭の説明）")
        _render_family(os.environ["AMI_ROUND"])
