"""同じ見た目の部品の値を 1 か所に持ち、使うシートを一覧にする（#1617）。Blender は使わない。

値はここだけに置き、物ごとの違いは種類（キー）で残す。粗さ・粒・発光は使う側が決める。
部品ごとの使うシートは、アドオンの直下の shared_parts.json（コミットする。道具は tools/blender/part_users.py）。

- 描くとき（render_parallel.py）: core の材質の関数が note(材質の名前) を呼び、使った部品を <対象>.parts（SHEET_FILE_LOG の隣）に書く。
  一覧に無いシートが使ったら、その場で知らせる。
- 検査（tests/test_shared_parts.py。CI）: 値の要約（digest）が一覧の控えと違えば落ちる。控えは、使うシートを全部描き直すまで書き換わらない。

部品に形の関数を足すときは、digest に関数の ast.dump も入れる（今は値だけ）。
"""
import hashlib
import json
import os

# ---- 敷地の地面の雪（線形の RGB）
SITE_SNOW = {
    "shrine": (0.85, 0.85, 0.97),      # 神社の、踏まれていない敷地
    "onsen": (0.79, 0.815, 0.885),     # 温泉と足湯の敷地
    "trodden": (0.70, 0.75, 0.82),     # 車庫・駅舎・旅館・索道の、踏まれた庭
}

# ---- 駅舎・上屋と停留所の屋根
STATION_KAWARA = {"face": (0.150, 0.170, 0.200), "rib": (0.090, 0.103, 0.125), "cap": (0.255, 0.275, 0.305)}
STATION_FOLDED = {"face": (0.21, 0.222, 0.24), "rib": (0.34, 0.355, 0.375)}                      # 折板の平屋根（#1451）
STATION_SKYLIGHT = {"face": (0.42, 0.44, 0.46), "rib": (0.33, 0.35, 0.37), "edge": (0.20, 0.215, 0.235),   # 明かり取りの屋根（#1451）
                    "glass": (0.80, 0.90, 0.95), "glass_snow": (0.36, 0.47, 0.56)}
SHELTER_KAWARA = {"face": (0.20, 0.225, 0.26), "rib": (0.075, 0.087, 0.108), "cap": (0.36, 0.38, 0.41)}
SHELTER_FLAT = {"face": (0.50, 0.53, 0.55), "rib": (0.33, 0.355, 0.375)}                         # 停留所の平屋根の面と継ぎ目

# ---- 線路（地上の道床）と、桁・床の板の上の線路
TRACK = {"rail_side": (0.30, 0.19, 0.15), "snow_bed": (0.945, 0.945, 1.0)}   # レールの腹・雪をかぶった道床
DECK = {
    "sleeper": (0.16, 0.11, 0.07),          # まくらぎ（木）
    "sleeper_snow": (0.80, 0.84, 0.90),     # 雪をかぶったまくらぎ（水路の踏切）
    "rail_head": (0.92, 0.91, 0.88),        # レールの頭
    "rail_side": (0.25, 0.18, 0.13),        # レールの腹（さび）
    "turntable_snow": TRACK["snow_bed"],    # 転車台・遷車台の雪（隣の道床の雪と同じ。#1418）
}

# 部品 → (値, その値で描く材質の名前)。材質の名前は core の材質の関数に渡る物（depot_model の材質は "depot_" が付く）
_STATION = ["depot_st_kawara", "depot_st_kawara_rib", "depot_st_kawara_cap", "depot_st_city_folded_roof", "depot_st_city_folded_rib",
            "depot_st_city_skylight_roof", "depot_st_city_skylight_rib", "depot_st_city_skylight_edge", "depot_st_city_skylight_glass",
            "depot_st_city_skylight_glass_snow"]
_BUILDING = [f"station_{r}" for r in ("sk_roof", "sk_rib", "sk_edge", "sk_glass", "sk_glass_snow", "fo_roof", "fo_rib")]
_SHELTER = [f"depot_shelter_{n}" for n in ("kawara", "kawara_rib", "kawara_cap", "roof_a", "seam_a")]
_DECK = [f"{p}_{n}" for p in ("canal_crossing", "turntable") for n in ("sleeper", "sleeper_snow", "rail_side")]
PARTS = {
    "site_snow": ((SITE_SNOW,), ["depot_sh_snow_ground", "depot_onsen_snow_ground", "depot_snow_ground"]),
    "roof": ((STATION_KAWARA, STATION_FOLDED, STATION_SKYLIGHT, SHELTER_KAWARA, SHELTER_FLAT), _STATION + _BUILDING + _SHELTER),
    "deck_track": ((DECK,), _DECK + ["canal_crossing_rail", "turntable_rail", "turntable_snow"]),
}
LIST_NAME = "shared_parts.json"


def digest(part):
    """部品の値の要約（16 進 12 桁）"""
    return hashlib.sha256(repr(PARTS[part][0]).encode("utf8")).hexdigest()[:12]


def parts_of(material):
    return [p for p, (_, names) in PARTS.items() if material in names]


def load_list(addon):
    """アドオンの一覧 {部品: {"digest": …, "users": […]}}。無ければ None"""
    try:
        with open(os.path.join(addon, LIST_NAME), encoding="utf8") as f:
            return json.load(f)
    except OSError:
        return None


def part_log_path():
    """描いている対象の控え（<対象>.parts）。render_parallel.py の外では None"""
    log = os.environ.get("SHEET_FILE_LOG")
    return os.path.splitext(log)[0] + ".parts" if log else None


_target, _listed, _noted = None, None, set()


def begin(target, partial=False):
    """対象を描き始める（run_targets が呼ぶ）。partial は一部だけの描画（SHEET_ONLY・LAYOUT）で、描き直しに数えない"""
    global _target, _listed
    _noted.clear()
    _target, _listed = (None, None) if partial else (target, load_list(os.getcwd()))
    path = part_log_path()
    if _target and path:
        with open(path, "a", encoding="utf8") as f:
            f.write(f"drawn\t{_target}\n")


def note(material):
    """材質の関数が、作る・引くたびに呼ぶ"""
    if not _target:
        return
    for part in parts_of(material):
        if part in _noted:
            continue
        _noted.add(part)
        if _listed is not None and _target not in _listed.get(part, {}).get("users", []):
            print(f"[shared_parts] {_target} は共有の部品 {part} を使うが、{LIST_NAME} の一覧に無い。"
                  "tools/blender/part_users.py --update で足す", flush=True)
        path = part_log_path()
        if path:
            with open(path, "a", encoding="utf8") as f:
                f.write(f"part\t{_target}\t{part}\t{digest(part)}\n")
