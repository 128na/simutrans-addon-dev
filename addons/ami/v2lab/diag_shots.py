"""斜めの幅の 3 案（#517）を描いて組み、1 台のゲームに diag.nut を敷いて撮る。

  python -X utf8 addons/ami/v2lab/diag_shots.py

環境変数 GAME_DIR・PAKSET_SRC・PORT は loop.py の --game と同じ（必須）。出力は v2lab/work/diag_shots/。
斜めの幅が決まったら、このファイルと diag.nut、common.py の案の切り替えは消す。
"""
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import loop as L  # noqa: E402

OUT = "v2lab/work/diag_shots"
# 名前:x:y（gui.jump に渡す座標。見たい所の中心に 2 を足した値）
SPOTS = " ".join(f"v_{v}:{x + 3}:24 h_{v}:{x + 4}:41" for v, x in (("a", 20), ("b", 32), ("c", 44)))


def main():
    for k in ("GAME_DIR", "PAKSET_SRC", "PORT"):
        if not os.environ.get(k):
            raise SystemExit(f"環境変数 {k} が要る")
    for v in "abc":
        subprocess.run([sys.executable, "-X", "utf8", os.path.join(L.C.HERE, "loop.py")],
                       env=dict(os.environ, V2_DIAG=v), check=True, stdout=subprocess.DEVNULL)
    paks = [f"v2lab/work/diag_{v}/ami_v2lab_rail_{v}.pak" for v in "abc"]
    env = dict(os.environ, PAKSET="pak256poc", GAME_ARGS="-screensize 1408x1120", GAME_WAIT="120",
               PAK=paks[0], EXTRA_PAKS=" ".join(paks[1:]), NUT="v2lab/diag.nut", OUT=OUT, SPOTS=SPOTS,
               WAIT="2", ZOOM=os.environ.get("ZOOM", L.ZOOM))
    bash = L.git_bash()
    log = os.path.join(L.C.HERE, "work")
    try:
        L.run([bash, "-o", "igncr", "ingame/game.sh"], os.path.join(log, "diag_start.log"), 400, env, L.AMI)
        L.run([bash, "-o", "igncr", "ingame/game.sh", "CAPTURE"], os.path.join(log, "diag_capture.log"), 200, env, L.AMI)
    finally:
        subprocess.run([bash, "-o", "igncr", "ingame/game.sh", "STOP"], cwd=L.AMI, env=env, capture_output=True, timeout=120)
    with open(os.path.join(log, "diag_start.log"), encoding="utf-8", errors="replace") as f:
        print(f.read()[-1500:])


if __name__ == "__main__":
    main()
