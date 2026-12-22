"""1 マスに 2 本の線路を描いた複線のバラスト軌道の見本（#1103）。本番の対象（catalog.py・render.py の SHEETS・src/・dist/）には入れない。

OTRP の車両の寄せの値 13（相対の方式。左側通行は -13）で走る列車の位置に、在来線（ami_rail_ballast）と同じ部品・材質で線路を 2 本描く。
    ami_rail_double_a  案 A: 2 本の間も砂利を続ける（1 つの広い道床）
    ami_rail_double_b  案 B: 道床を 2 本に分け、間に地面を見せる

使い方（アドオンのディレクトリで。出力は全部 <出力先> の下で、見本は work/1103/sample）:
    python -X utf8 blender/double_track_sample.py <出力先>            描く（Blender の枠を 1 つ取る）→ dat → pak（double.pak）
    python -X utf8 blender/double_track_sample.py <出力先> --no-render  シートはそのままで dat と pak だけ
"""
import math
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "..", "..", "tools", "blender")]

OFFSET = 13                    # 車両の寄せの値（1/64 マス）
NAMES = {"a": "ami_rail_double_a", "b": "ami_rail_double_b"}


def register():
    """見本の描き分けを TRACK_PROFILES に登録し、{シートの名前: 描く関数} を返す（Blender の中だけ）"""
    import dataclasses
    import render as A  # 在来線の部品と材質（読むだけ。SHEETS は使わない）
    R = A.R
    D = OFFSET / 64 * R.TILE  # 直線の、経路の中心から線路の中心まで

    def shifted(path, side):
        """経路 path を横（sweep の断面の u の向き）へ side × 寄せの量だけ動かす。斜めは、タイルの辺で直線と同じ点を通る D/√2
        （本体の vehicle_offset_defined_by_way と同じ量）。斜めは外側の線がタイルの対角線より長く残るので、両端を延ばす"""
        d = (path[-1] - path[0]).normalized()
        diag = abs(d.x) > 1e-3 and abs(d.y) > 1e-3
        n = type(d)((d.y, -d.x)) * (side * (D / math.sqrt(2) if diag else D))
        ext = d * (4.0 if diag else 0.0)
        return [path[0] + n - ext, path[-1] + n + ext]

    def twice(part, shape_of=None):
        """部品を 2 本の線路に 1 つずつ作る。shape_of(side) は side（±1）ごとの形（無ければ部品の形のまま）"""
        def shape(path, k):
            geos = [(shape_of(s) if shape_of else part.shape)(shifted(path, s), k) for s in (1, -1)]
            geos = [g for g in geos if g is not None]
            return R.merge(geos) if geos else None
        return dataclasses.replace(part, shape=shape)

    base = R.TRACK_PROFILES[A.catalog.RAIL_BALLAST.key]
    parts = {p.name: p for p in R.track_sheet_parts(base) if p.group in base["groups"]}
    foot, shoulder, top = A._BALLAST_BOTTOM, A.BALLAST_SHOULDER, A.EMBED_TOP - 0.001

    # 案 A: 外側ののり面は在来線と同じで、間は肩の高さのまま続く 1 つの道床。経路の中心に 1 つ作る
    wide = R.bed_to_edge([(-D - foot, 0.0), (D + foot, 0.0), (D + shoulder, top), (-D - shoulder, top)])

    def wide_shape(path, k):
        d = (path[-1] - path[0]).normalized()
        diag = abs(d.x) > 1e-3 and abs(d.y) > 1e-3
        return wide([path[0] - d * 4.0, path[-1] + d * 4.0] if diag else path, k)

    # 案 B: 内側の肩をまくらぎの端のすぐ外まで詰めて、間に地面を残す（外側は在来線と同じ）
    in_shoulder, in_foot = 1.08, 1.30

    def split(side):
        # side=+1 の線は、断面の u の負の向きが内側
        lo, hi = ((in_foot, in_shoulder), (foot, shoulder)) if side > 0 else ((foot, shoulder), (in_foot, in_shoulder))
        return R.bed_to_edge([(-lo[0], 0.0), (hi[0], 0.0), (hi[1], top), (-lo[1], top)])

    beds = {"a": dataclasses.replace(parts["ballast"], shape=wide_shape), "b": twice(parts["ballast"], split)}
    sheets = {}
    for key, name in NAMES.items():
        replace = {n: twice(p) for n, p in parts.items()}
        replace["ballast"] = beds[key]
        # 分岐・十字だけは、どちらの案も 2 本の道床の外側の肩までを凸包で埋める（経路が 6 本以上重なり、間の地面は細切れの三角になる）
        fills = {"ballast": (D + R.BED_FILLS["ballast"][0],) + tuple(R.BED_FILLS["ballast"][1:])}
        R.TRACK_PROFILES[name] = dict(base, sheet=name, label=key.upper(), replace=replace, bed_fills=fills, switches=False, ex_switches=False)
        sheets[name] = (lambda n: lambda: R.track_sheet(n))(name)
    return R, sheets


def dat_text(name):
    """在来線の dat（src/ami_rail_ballast.dat）の名前とシートだけを替え、描かない分岐の絵（switch 画像）の行を除く"""
    import re
    with open(os.path.join(HERE, "..", "src", "ami_rail_ballast.dat"), encoding="utf8") as f:
        lines = f.read().splitlines()
    lines = [l for l in lines if not re.match(r"image\[[nsew]+[12]\]", l)]
    text = "\n".join(lines).replace("ami_rail_ballast", name)
    return text.replace("# AMI: ", f"# AMI の見本（#1103。車両の寄せ {OFFSET}）: ", 1) + "\n"


def main():
    args = [a for a in sys.argv[1:] if a != "--no-render"]
    if len(args) != 1:
        raise SystemExit(__doc__)
    out = os.path.abspath(args[0])
    src = os.path.join(out, "src")
    os.makedirs(src, exist_ok=True)
    import render_slots
    import sheet_settings
    if sheet_settings.SCALE != 1:
        raise SystemExit("[double] 見本は pak128 だけ（SHEET_PAK_SIZE を外す）")
    if "--no-render" not in sys.argv:
        if not sheet_settings.BLENDER:
            raise SystemExit(sheet_settings.BLENDER_HELP)
        slot = render_slots.acquire_wait(render_slots.SlotPool(sheet_settings.SLOT_DIR, sheet_settings.SLOTS), timeout=1800,
                                         report=lambda sec, total: print(f"[double] 枠待ち（合計 {total}、{sec} 秒）", flush=True))
        if slot is None:
            raise SystemExit("[double] Blender の枠が空かなかった")
        try:  # sheetlib は動かした場所の src/・work/ に書くので、出力先で動かす（アドオンの src/ に触れない）
            subprocess.run([sheet_settings.BLENDER, "-b", "--factory-startup", "--python-exit-code", "1", "--python", os.path.abspath(__file__),
                            "--", *NAMES.values()], cwd=out, check=True)
        finally:
            slot.release()
    for name in NAMES.values():
        with open(os.path.join(src, name + ".dat"), "w", encoding="utf8", newline="\n") as f:
            f.write(dat_text(name))
    r = subprocess.run(["makeobj", sheet_settings.PAKSET, os.path.join(out, "double.pak")] + [n + ".dat" for n in NAMES.values()],
                       cwd=src, capture_output=True, text=True, encoding="utf8", errors="replace")
    text = r.stdout + r.stderr
    print(text)
    if r.returncode or "warning" in text.lower() or "error" in text.lower():
        raise SystemExit("[double] makeobj が失敗か警告あり")
    print(f"[double] {os.path.join(out, 'double.pak')}")


if __name__ == "__main__":
    if "bpy" in sys.modules or "--python" in sys.argv:
        lib, targets = register()
        lib.run_targets(targets, list(targets))
    else:
        main()
