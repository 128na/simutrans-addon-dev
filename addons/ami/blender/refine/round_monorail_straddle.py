"""精細化のラウンド（#1067）の、跨座式モノレールの地上とトンネルの描き分け。blender/refine/round.py が AMI_FAMILY=monorail_straddle のときに読む。

対象（round.py の FAMILIES の monorail_straddle）: 地上の ami_monorail_straddle と、トンネル ami_monorail_straddle_tunnel（坑口は全部の線路の
トンネルと共有の tunnel_sheet。中の way は地上の描き分けの部品で描く）。高架の 3 版（ami_monorail_straddle_elev_*）には効かせない。
土台は今の本番（render.py の TRACK_PROFILES[MONORAIL_KEY] の track_parts〔sheetlib の monorail_parts.monorail_parts()〕と snow_skin〔MONO_SNOW_SKIN〕）。

apply(cfg, n, R, render): 描く前に、このプロセスの中でだけ地上の描き分け（TRACK_PROFILES[MONORAIL_KEY]）の部品・雪の材質を差し替える。
高架の 3 版の描き分けは render.py の import 時に地上の辞書を写して作った別の辞書（部品も別に作った物）なので、変わらない。
トンネルは描くときに地上の描き分けを写す（render._tunnel_profile）ので、中の way にも同じ差分が効く。
雪の絵だけに置く部品（B3 の a・b）は、sheetlib.sheetlib の assemble を包み、渡された材質の差し替え（skin）に桁の上面の雪が
あるときだけ形を作る（線路の描き分けは夏と雪で同じ部品の組を使い、雪だけの部品の口が無いため）。共有の sheetlib には口を足していない。

ラウンド 1（2026-12-21）は、ユーザーが B1・B3 とも「変えない」（B1=0,B3=0）を選んだので、本番（render.py・sheetlib）には何も入れていない。
本番に重ねても二重にかからない（本番に入れた物が無い）ので、LEAVES と apply はそのまま残した。記録
docs/records/2026-12-21_ami-canal-crossing-monorail-refine-round1.md の観点・案の表と評価がここの LEAVES を指すためと、次にモノレールの
上面・雪を回すときに、同じ足場から案を描き直せるようにするため。次のラウンドは ROUND を上げる。案の比べ画像を作った
canal_monorail_compare.py は、水路の踏切の LEAVES を外したので一緒に外した（コミット 5126acfe にある。round_canal_crossing.py の冒頭。そのファイルは #1076 で外し、冒頭の注記は docs/records/2026-12-21_ami-dead-round-leaves.md に写した）。
combine.py monorail_straddle で案を描き、選ぶ画面を作ることはできる。

寸法の目安（way-detail-measures.md 12 章）: 桁の幅 0.85（画面で約 6px。上面は南北の直線で高さ約 5 行）、上面の高さ 0.7（約 5.5px）。
上面の板は厚み 0.02。夏は暖かい明るい灰 0.72（まだら ±6.7%）、雪は MONO_SNOW_RGB（0.92・0.94・0.97）。

鍵（どれも無くてよい。案の差分として LEAVES に書く）:
    top    桁の上面（B1）: "wheel" 走行輪の通る 2 本のやや暗い帯 / "edge" 上面の両縁を明るく / "stain" 上面のしみ
    snow   桁の雪（B3）: "lip" 雪を縁で少し張り出す / "rim" 縁に灰を 1px 残す / "tone" 雪の色を地面の雪に寄せる
"""
import dataclasses
import importlib
import sys

ROUND = "1"

G = "ami_monorail_straddle"
T = "ami_monorail_straddle_tunnel"
_TARGETS = (G, T)
_CELLS = {"temperate": ((G, 0, 2), (G, 1, 0), {"stack": (((T, 0, 2),), ((T, 1, 2),))}),
          "snow": ((G, 4, 2), (G, 5, 0), {"stack": (((T, 2, 2),), ((T, 3, 2),))})}

LEAVES = {
    "B1": {
        "label": "桁の上面（走行面）", "targets": _TARGETS, "cells": _CELLS, "recommend": "0",
        "why": "3 案とも等倍では「変えない」と見分けにくい（差の中央値 4〜6）。4 倍で効くのは b（両縁が明るく上面の輪郭がしまる）なので、変えるなら b",
        "evals": {"a": "走行輪の 2 本の暗い帯。4 倍では見えるが、等倍ではほとんど分からない",
                  "b": "両縁が明るく、上面の輪郭がしまる。分岐・十字でも縁の帯は経路の縁だけに出る",
                  "c": "しみが散る。等倍では差が出ない"},
        "cases": {"a": ("走行輪の 2 本の暗い帯", {"top": "wheel"}),
                  "b": ("上面の両縁を明るく", {"top": "edge"}),
                  "c": ("上面のしみ", {"top": "stain"})}},
    "B3": {
        "label": "桁の雪", "targets": _TARGETS, "cells": _CELLS, "recommend": "b",
        "why": "雪の上面の縁に灰が残り、雪の地面の上でも桁の形が消えない。c は桁が雪の地面に溶け、a は外形が変わる",
        "evals": {"a": "雪が縁で少し張り出す。外形が 1px 広がるが、等倍ではほとんど見えない",
                  "b": "雪の上面の両縁に灰の線が残り、桁の輪郭が読める",
                  "c": "雪が地面の雪の色に寄り、桁の上面が背景に溶ける"},
        "cases": {"a": ("雪を縁で少し張り出す", {"snow": "lip"}),
                  "b": ("縁に灰を 1px 残す", {"snow": "rim"}),
                  "c": ("雪の色を地面の雪に寄せる", {"snow": "tone"})}},
}

ROUND_SETTINGS = {}

# 寸法・色（案の差分の中身。記録に写す）
WHEEL = dict(u=0.20, w=0.12, k=0.72)      # 走行輪の帯: 中心からの位置・幅（1 本）・上面の色に掛ける倍率
EDGE = dict(w=0.10, k=1.22)               # 上面の縁の明るい帯: 幅・倍率（約 0.7px。縁の 1 列が明るくなる）
STAIN = dict(stain=0.30, stain_scale=1.0)  # しみ（tiled_concrete_material の stain。粒は約 1 単位 ≈ 7px）
LIP = dict(over=0.07, t=0.035)            # 雪の張り出し（片側）・厚み（上面の板の上に乗る）
RIM = 0.13                                # 縁に残す灰の幅（約 1px）
# 地面の雪（ゲームの画面で 224〜232, 224〜232, 240〜248。docs/1033_yard_shadow/128_snow_YG_x1.png・259_road_curves の雪の画面で数えた）
# に寄せる。今の上面の雪は 210,213,218 で暗く青みが少ない。色だけでは白の上限を超えるので、道路の雪（ROAD_SNOW の emit 0.15）と同じく底上げする
SNOW_TONE = dict(rgb=(0.93, 0.93, 1.0), emit=0.12)

IN = 0.05   # 縁の帯を桁の縁から内へ寄せる幅（縁ちょうどだと坂のセルで縁の画素の不透明度が変わり、形が土台とずれた。0.03 でも斜めの角で 1px 出た）

_KEYS = ("top", "snow")
_SNOW_NOW = {"on": False}


def _strips(path, k, spans, z0, z1):
    """経路に沿う帯（横の範囲 spans = [(u0, u1), …]。k は横幅の倍率）"""
    from sheetlib.core import merge, sweep
    return merge([sweep(path, [(a * k, z0), (b * k, z0), (b * k, z1), (a * k, z1)]) for a, b in spans])


def apply(cfg, n, R, render):
    opt = {k: cfg[k] for k in _KEYS if k in cfg}   # 鍵を呼ばれた時点で読む（leaves.Tracked が読まれない鍵を止める）
    if not opt:
        return
    importlib.import_module("sheetlib.monorail_parts")
    MP = sys.modules["sheetlib.monorail_parts"]
    S = sys.modules["sheetlib.sheetlib"]
    from sheetlib.core import Part, material, tiled_concrete_material
    tag = f"r{n}"
    prof = R.TRACK_PROFILES[render.MONORAIL_KEY]
    parts = list(prof["track_parts"])
    snow_skin = dict(prof["snow_skin"])   # 高架の 3 版と共有の辞書なので写して替える
    no_shadow = tuple(prof.get("junction_no_shadow", ()))
    W2 = MP.MONO_BEAM_W / 2
    top = MP.MONO_BEAM_TOP + MP.MONO_TOP_T
    beam = tuple(x * t for x, t in zip(MP.MONO_BEAM_RGB, MP.MONO_TINT))
    snow_mat = snow_skin["mono_top"]

    def add(name, mat, shape, snow_as=None, corridor=0.0):
        nonlocal no_shadow
        parts.append(Part(name, "rail", "bed", mat, shape, tall=True, thin=True, corridor=corridor))
        no_shadow += (name,)
        if snow_as is not None:
            snow_skin[name] = snow_as

    t = opt.get("top")
    if t == "wheel":
        rgb = tuple(x * WHEEL["k"] for x in beam)
        u, w = WHEEL["u"], WHEEL["w"]
        add("mono_top_wheel", (f"{tag}_mono_wheel", rgb, 0.9),
            lambda path, k: _strips(path, k, [(-u - w / 2, -u + w / 2), (u - w / 2, u + w / 2)], top, top + 0.004), snow_mat)
    elif t == "edge":
        rgb = tuple(min(1.0, x * EDGE["k"]) for x in beam)
        w = EDGE["w"]
        add("mono_top_edge", (f"{tag}_mono_edge", rgb, 0.9),
            lambda path, k: _strips(path, k, [(-W2 + IN, -W2 + IN + w), (W2 - IN - w, W2 - IN)], top, top + 0.004), snow_mat,
            corridor=W2)   # 分岐・十字では、ほかの経路の桁の上を横切る分を削る（縁でない所に縁の帯が出た）
    elif t == "stain":
        i = next(j for j, p in enumerate(parts) if p.name == "mono_top")
        mat = lambda: tiled_concrete_material(f"{tag}_mono_top_stain", MP.MONO_BEAM_RGB, MP.MONO_AMP, MP.MONO_GRAIN,  # noqa: E731
                                              stain=STAIN["stain"], stain_scale=STAIN["stain_scale"], rough=0.9, tint=MP.MONO_TINT)
        parts[i] = dataclasses.replace(parts[i], material=mat)

    s = opt.get("snow")
    if s in ("lip", "rim"):
        # 雪の絵だけに作る部品: assemble に渡された材質の差し替えに上面の雪（mono_top）があるときだけ形を作る
        orig = S.assemble

        def assemble(*a, **kw):
            skin = kw.get("skin")
            _SNOW_NOW["on"] = bool(skin) and "mono_top" in skin
            try:
                return orig(*a, **kw)
            finally:
                _SNOW_NOW["on"] = False
        S.assemble = assemble
        if s == "lip":
            o, th = LIP["over"], LIP["t"]
            add("mono_snow_lip", snow_mat,
                lambda path, k: _strips(path, k, [(-W2 - o, W2 + o)], top - 0.005, top + th) if _SNOW_NOW["on"] else None, snow_mat)
        else:
            add("mono_snow_rim", MP._M_MONO_TOP,
                lambda path, k: _strips(path, k, [(-W2 + IN, -W2 + IN + RIM), (W2 - IN - RIM, W2 - IN)], top, top + 0.004) if _SNOW_NOW["on"] else None,
                corridor=W2)
    elif s == "tone":
        snow_skin["mono_top"] = lambda: material(f"{tag}_mono_snow_tone", SNOW_TONE["rgb"], 0.9, emit=SNOW_TONE["emit"])

    prof["track_parts"] = tuple(parts)
    prof["snow_skin"] = snow_skin
    prof["junction_no_shadow"] = no_shadow
