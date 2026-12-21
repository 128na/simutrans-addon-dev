"""#1090 の見本の試作（本番の部品・シート・dat には入れない）: 6 車線の腕の外の列の、左折バイパスの口 2 本を描いて pak にする。

  ami_mark_junction6_in_bp_p1090・ami_mark_junction6_out_bp_p1090（名前の末尾 _p1090 は試作の印。本番に入れるときは junction6_in_bp・_out_bp）。
  絵: junction6_in・junction6_out の腕（sheetlib/marking.py の _arm6_first・_arm6_second）の外の路側線を開け、4 車線の口（_arm4_mouth）と同じ
  口の弧・V 字・路面・雪の路肩を、6 車線の外のタイル（タイルの中心の V が ±10。4 車線は ±5）へ 5 だけずらして重ねる。外の路側線はどちらも
  タイルの中心から 3.37 なので、タイルの中で見た口の形は 4 車線の口と同じになり、斜めのマス（bypass_a・_b）はそのまま使える。
  セルの形は junction4_in_bp・_out_bp と同じ（T字 = 1 マス目の口 k=1、曲がり = 2 マス目の口 k=2。雪の絵は別の行）。入る側の k=1 の口は、
  路側寄りの車線 A の矢印を「直進」だけにする（左折はバイパスへ行く。4 車線の口と同じ考え。B・C は直進、右折車線は右折）。

アドオンのディレクトリ（addons/ami/）で:
    SHEET_ONLY=p1090 "$SHEET_BLENDER" -b --factory-startup --python-exit-code 1 --python blender/refine/bypass6_proto.py
        … シートを work/only/ に描く（src/ は変えない）
    python -X utf8 blender/refine/bypass6_proto.py --pak
        … work/only/ のシートと、junction4_in_bp・_out_bp の dat を写して名前を替えた dat から、work/1090/ami_bp6_p1090.pak を作る（Blender なし）
見本は ingame/left_turn_diag6_p1090.nut（この pak と dist/ami.pak を入れたゲームで敷く）。記録は docs/records/2026-12-22_ami-bypass-6x4-sample.md。
"""
import functools
import os
import shutil
import subprocess
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_BLENDER = os.path.dirname(_HERE)
ROOT = os.path.dirname(_BLENDER)
SUFFIX = "_p1090"
# 試作の種類 → (入る側か, 写す 4 車線の口の種類)
PROTO = {"junction6_in_bp": (True, "junction4_in_bp"), "junction6_out_bp": (False, "junction4_out_bp")}
PAK_DIR = os.path.join(ROOT, "work", "1090")


def _shifted(M, src, dv):
    """src（_Plan）の多角形を、横位置 v だけ dv ずらした写し（ぼかしの関数も包む）"""
    out = M._Plan()
    for name in M._PLAN_LAYERS + ("isles", "isle_tops", "snow_flats", "shoulders"):
        getattr(out, name).extend([[(u, v + dv) for u, v in pts] for pts in getattr(src, name)])
    out.snow_fades = [(lambda f: lambda d: [(u, v + dv) for u, v in f(d)])(f) for f in src.snow_fades]
    return out


def _merge(M, dst, src):
    for name in M._PLAN_LAYERS + ("isles", "isle_tops", "snow_flats", "shoulders", "snow_fades"):
        getattr(dst, name).extend(getattr(src, name))


def _open_edge(M, plan, mouth):
    """外の路側線（V = mouth × MARKING_W6_EDGE。タイルの端から端までの線）を外す"""
    e, v = M.LINE_W / 2 + 1e-6, mouth * M.MARKING_W6_EDGE
    plan.polys = [p for p in plan.polys if not all(abs(pv - v) <= e for _, pv in p)]


def _arm6_mouth(M, draw, mouth, plan, snow=False):
    """6 車線の腕の絵（draw）の外の路側線を開け、4 車線の口を外のタイルへずらして重ねる"""
    arm = M._Plan()
    draw(arm)
    _open_edge(M, arm, mouth)
    _merge(M, plan, arm)
    m4 = M._Plan()
    M._arm4_mouth(m4, mouth, snow)
    _merge(M, plan, _shifted(M, m4, mouth * (M.MARKING_W6_TILE - M.MARKING_W4_LANE)))


def _jobs(M, kind):
    """junction4_in_bp・_out_bp（marking.py の _extra_jobs の _ARM4_MOUTH）と同じセルと向きで、横位置を 6 車線の外の列にする"""
    inbound = PROTO[kind][0]
    mouth = 1 if inbound else -1
    v6 = mouth * M.MARKING_W6_TILE
    first = functools.partial(M._arm6_first, turns=("straight", "straight", "straight") if inbound else ("straight_left", "straight", "straight"))
    jobs = {}
    for rc, c in M.MARKING_CURVES.items():
        p, q = (M._DIRS[x] for x in c)
        side = (lambda d: (-d[1], d[0])) if inbound else (lambda d: (d[1], -d[0]))
        a = p if side(p) == q else q
        jobs[rc] = (functools.partial(_arm6_mouth, M, M._arm6_second, mouth), a, v6, None)
    for rc, mm in M.MARKING_TEES.items():
        mx, my = M._DIRS[mm]
        jobs[rc] = (functools.partial(_arm6_mouth, M, first, mouth), (my, -mx) if inbound else (-my, mx), v6, None)
    return jobs


def draw_sheets():
    sys.path.insert(0, _BLENDER)
    import render  # noqa: E402  SHEETS と材質（本番と同じ値で描く）
    import marking_kinds as MK  # noqa: E402
    from sheetlib import marking as M  # noqa: E402
    R = render.R
    for kind, (_, base) in PROTO.items():
        MK.KINDS[kind] = MK.KINDS[base]._replace(label=MK.KINDS[base].label + "6")
    MK.SNOW_KINDS = frozenset(MK.SNOW_KINDS | set(PROTO))
    M.MARKING_KINDS = tuple(MK.KINDS)
    M._NEW_ONLY = M._NEW_ONLY + tuple(PROTO)
    old = M._extra_jobs
    M._extra_jobs = lambda kind: _jobs(M, kind) if kind in PROTO else old(kind)
    sheets = {}
    for kind in PROTO:
        name = "ami_mark_" + kind + SUFFIX
        sheets[name] = functools.partial(R.marking_sheet, name, kind, label=render.MARKING_LABEL, snow=render.ROAD_SNOW, slush=render.MARKING_SLUSH,
                                         arrow=render.MARKING_ARROW_STYLE, boundary_w=render.MARKING_BOUNDARY_W, paving=render.MARKING_PAVING,
                                         line=render.MARKING_LINE_WORN, thick_line=render.MARKING_LINE_CHIP)
    R.run_targets(sheets, list(sheets))


def build_pak():
    """work/only/ のシートと、4 車線の口の dat の名前を替えた dat から pak を作る（makeobj。セルは 256px なので pak256。worker-ami.md）"""
    os.makedirs(PAK_DIR, exist_ok=True)
    dats = []
    for kind, (_, base) in PROTO.items():
        name, src = "ami_mark_" + kind + SUFFIX, "ami_mark_" + base
        shutil.copy(os.path.join(ROOT, "work", "only", name + ".png"), os.path.join(PAK_DIR, name + ".png"))
        with open(os.path.join(ROOT, "src", src + ".dat"), encoding="utf-8") as f:
            text = f.read().replace(src, name)
        path = os.path.join(PAK_DIR, name + ".dat")
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        dats.append(os.path.basename(path))
    pak = "ami_bp6" + SUFFIX + ".pak"
    subprocess.run(["makeobj", "pak256", pak] + dats, cwd=PAK_DIR, check=True)
    print(os.path.join(PAK_DIR, pak))


if __name__ == "__main__":
    if "--pak" in sys.argv:
        build_pak()
    else:
        draw_sheets()
