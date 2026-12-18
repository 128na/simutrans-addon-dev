"""道路の信号機の見本の pak を作る（#824。Blender は使わない）。

アドオンのディレクトリで、見本のシートを描いた後に:

    python -X utf8 blender/refine/traffic_light_pak.py [v1|jp_side|jp_arm]   （既定 v1 = 縦配置の前の見本。jp_* = 横配置の作り直し）

work/only/<様式のシート>.png（traffic_light_sample.py が描く）を work/traffic_light/<様式>/ にコピーし、dat を書いて
work/traffic_light/<様式>/ami_traffic_light_sample.pak を makeobj で作る。dist/ や src/ は変えない（本番には入れていない見本）。
dat は 32 枚の絵（image[g*8+k]。g は状態の組、k は向きの番号。並びと意味は tools/blender/sheetlib/trafficlight3d.py の docstring と
docs/reference/way-addon.md の 13 章）。アイコン・カーソルは空のセル（本番では blender/icons.py が書く）。
"""
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
NAME = "ami_sign_traffic_light"
STYLES = {"v1": "ami_sign_traffic_light", "jp_side": "ami_sign_traffic_light_jp_side", "jp_arm": "ami_sign_traffic_light_jp_arm"}
STYLE = "v1"  # main() が引数で置き換える
SHEET = OUT = None
OFFSET = "-64,-32"  # AMI のほかの標識と同じ（sheetlib の ROAD_CY）
PAKSET = "pak256"   # pak128 のアドオンのセルは 256px（README の「画像は 256px セル」）


def dat_text():
    out = [
        f"# AMI: {NAME}（CC BY 4.0）。道路の信号機の見本（#824）。シートは blender/refine/traffic_light_sample.py が描く",
        "obj=roadsign", f"name={NAME}", "copyright=AMI (CC BY 4.0)", "waytype=road",
        "intro_year=1900", "intro_month=1", "retire_year=2999", "retire_month=1",
        "cost=500", "offset_left=14",
        f"icon=> {NAME}.4.0", f"cursor={NAME}.4.1,{OFFSET}",
    ]
    out += [f"image[{g * 8 + k}]={NAME}.{g}.{k},{OFFSET}" for g in range(4) for k in range(8)]
    return "\n".join(out) + "\n"


def main():
    global STYLE, SHEET, OUT
    STYLE = sys.argv[1] if len(sys.argv) > 1 else "v1"
    if STYLE not in STYLES:
        sys.exit(f"[traffic_light_pak] 様式は {sorted(STYLES)} のどれか")
    SHEET = os.path.join(ROOT, "work", "only", STYLES[STYLE] + ".png")
    OUT = os.path.join(ROOT, "work", "traffic_light", STYLE)
    if not os.path.isfile(SHEET):
        sys.exit(f"[traffic_light_pak] シートが無い: {SHEET}（先に traffic_light_sample.py を SHEET_ONLY=1 で描く）")
    os.makedirs(OUT, exist_ok=True)
    shutil.copy(SHEET, os.path.join(OUT, NAME + ".png"))
    with open(os.path.join(OUT, NAME + ".dat"), "w", encoding="utf8", newline="\n") as f:
        f.write(dat_text())
    pak = os.path.join(OUT, "ami_traffic_light_sample.pak")
    if os.path.exists(pak):
        os.remove(pak)
    r = subprocess.run(["makeobj", PAKSET, pak, NAME + ".dat"], cwd=OUT, capture_output=True)
    text = r.stdout.decode("utf8", errors="replace") + r.stderr.decode("utf8", errors="replace")
    print(text)
    if r.returncode != 0 or "ERROR" in text or "WARNING" in text or not os.path.isfile(pak) or os.path.getsize(pak) < 1000:
        sys.exit(f"[traffic_light_pak] makeobj が失敗か警告あり（{pak}）")
    print(f"[traffic_light_pak] {pak}")


if __name__ == "__main__":
    main()
