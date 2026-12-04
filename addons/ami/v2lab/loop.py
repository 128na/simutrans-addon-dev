"""1 本の手順（#495）: 保存した look.blend を描く → 後処理（縮める・切る・検査・シート・dat・makeobj）→（--game）ゲームで撮る。

  python -X utf8 addons/ami/v2lab/loop.py            … 速いループ（ゲームなし）。見る物は v2lab/work/view_cells.png・view_chain.png・view_scenes.png
  python -X utf8 addons/ami/v2lab/loop.py --game     … ゲームまで。見る物は v2lab/work/shots/ の PNG（直線・曲がり・1 タイル・斜め・分岐・近い斜め・坂。s_ は降雪側）
  python -X utf8 addons/ami/v2lab/loop.py --flat     … 平らな色で描いて寸法を測る（v2lab/work/check_flat.txt）

どこから流してもよい（パスはこのファイルの場所から決める）。段ごとの秒を出し、v2lab/work/loop_times.txt に足していく。
--game は、検証用のフォルダ（環境変数 GAME_DIR。必須）を写した addons/ami/work/game/<PORT>/ で、
pak256poc の地面（環境変数 PAKSET_SRC。必須。写さずにジャンクションにする）を読んで起動する。ポートは環境変数 PORT か --port で渡す（必須）。
addons/ami/ingame/game.sh で敷いて撮って閉じる。GAME_DIR には書き込まない。比べに今の AMI の 256 の在来線（addons/ami/dist256/ami_rail.pak）があれば一緒に入れる
（作り方は v2lab/README.md の「比べ相手」）。
"""
import argparse
import datetime
import os
import shutil
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

AMI = os.path.dirname(C.HERE)
BLENDER = os.environ.get("SHEET_BLENDER", "D:/bin/blender/blender.exe")
AMI256_PAK = os.path.join(AMI, "dist256", "ami_rail.pak")
SPOTS = ("ew:23:22 ns:28:20 ring:24:30 single:29:30 diag_v:33:23 diag_v2:47:23 diag_h:35:41 diag_h2:47:41 "  # gui.jump に渡す座標（撮って合わせた値。straight.nut の並びを変えたら合わせ直す）
         "t_nse:62:24 t_new:70:24 t_nsw:78:24 t_sew:86:24 cross:62:34 auto_n:70:34 auto_s:78:34 fix1:62:44 fix2:70:44 "
         "t_diag:80:44 t_bend_t:93:43 close2:104:24 close1:119:24 slope1:32:62 slope2:48:62")
# 降雪側は x + 256 の同じ並び（名前の前に s_）
SPOTS += " " + " ".join(f"s_{n}:{int(x) + 256}:{y}" for n, x, y in (s.split(":") for s in SPOTS.split()))
ZOOM = "3"  # 等倍（タイル 256px）。本体の拡大率の表（display/simgraph16.cc の zoom_num・zoom_den）で 3 が 1 倍、0 は 2 倍


def git_bash():
    """Git for Windows の bash（PATH の bash は WSL のことがある）。環境変数 GIT_BASH で替えられる"""
    if os.environ.get("GIT_BASH"):
        return os.environ["GIT_BASH"]
    g = shutil.which("git")
    d = os.path.dirname(g) if g else ""
    roots = []
    while d and os.path.dirname(d) != d:
        roots.append(d)
        d = os.path.dirname(d)
    roots.append(r"C:\Program Files\Git")
    for root in roots:
        for rel in ("bin", os.path.join("usr", "bin")):
            p = os.path.join(root, rel, "bash.exe")
            if os.path.exists(p):
                return p
    raise SystemExit("Git for Windows の bash が見つからない（環境変数 GIT_BASH で渡す）")


def run(cmd, log, timeout, env=None, cwd=None):
    """出力はファイルに向ける（ゲームの子がパイプを握るのを避ける）"""
    with open(log, "w", encoding="utf-8", errors="replace") as f:
        p = subprocess.Popen(cmd, cwd=cwd, env=env, stdout=f, stderr=subprocess.STDOUT)
        try:
            rc = p.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True)
            p.wait()
            rc = 124
    if rc != 0:
        with open(log, encoding="utf-8", errors="replace") as f:
            print("".join(f.readlines()[-15:]))
        raise SystemExit(f"[loop] 失敗（rc={rc}）: {' '.join(cmd)}。ログ: {log}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--game", action="store_true", help="ゲームで敷いて撮る")
    ap.add_argument("--flat", action="store_true", help="平らな色で描いて寸法を測る（ゲームには進まない）")
    ap.add_argument("--port", type=int, default=int(os.environ["PORT"]) if os.environ.get("PORT") else None,
                    help="ゲームの MCP のポート（--game のとき必須。作業ごとに割り当てられた範囲の中）")
    ap.add_argument("--only", default="", help="描くセルを絞る（名前の前の部分をカンマで。例: d_）。他のセルは前の回の絵を使う")
    o = ap.parse_args()
    if o.game and not o.flat:
        missing = [n for n, v in (("GAME_DIR", os.environ.get("GAME_DIR")), ("PAKSET_SRC", os.environ.get("PAKSET_SRC")),
                                  ("PORT（または --port）", o.port)) if not v]
        if missing:
            raise SystemExit("[loop] --game には次が要る: " + "、".join(missing) + "（v2lab/README.md の「必要なもの」）")
    os.makedirs(C.WORK, exist_ok=True)
    # 前の回の材質・光の書き出しを残す（今の回と比べて、何を変えたかを見る）
    dump = os.path.join(C.WORK, "look_dump.json")
    if os.path.exists(dump) and not o.flat:
        shutil.copyfile(dump, os.path.join(C.WORK, "look_dump_prev.json"))
    times = []
    t_all = time.time()

    def step(name, fn):
        t = time.time()
        fn()
        times.append((name, time.time() - t))
        print(f"[loop] {name}: {times[-1][1]:.1f} 秒")

    blend_mtime = datetime.datetime.fromtimestamp(os.path.getmtime(C.LOOK_BLEND)).strftime("%H:%M:%S")
    print(f"[loop] {C.LOOK_BLEND}（保存 {blend_mtime}）を描く。保存していない変更は入らない")
    rargs = ["--"] + (["--flat"] if o.flat else []) + (["--only", o.only] if o.only else [])
    step("描く（Blender）", lambda: run([BLENDER, "-b", C.LOOK_BLEND, "--python-exit-code", "1", "--python",
                                       os.path.join(C.HERE, "render_tile.py")] + rargs,
                                      os.path.join(C.WORK, "render.log"), 600))
    pargs = ["--flat"] if o.flat else []
    step("後処理・makeobj", lambda: run([sys.executable, "-X", "utf8", os.path.join(C.HERE, "post.py")] + pargs,
                                    os.path.join(C.WORK, "post.log"), 300))
    with open(os.path.join(C.WORK, "check_flat.txt" if o.flat else "check.txt"), encoding="utf-8") as f:
        print(f.read().rstrip())

    if o.game and not o.flat:
        env = dict(os.environ, PAKSET="pak256poc", PORT=str(o.port),
                   GAME_ARGS="-screensize 1408x1120", GAME_WAIT="120",
                   NUT="v2lab/straight.nut", OUT="v2lab/work/shots", SPOTS=SPOTS, WAIT="2", ZOOM=os.environ.get("ZOOM", ZOOM))
        v2pak = "v2lab/work/" + C.SHEET + ".pak"
        if os.path.exists(AMI256_PAK):
            env["PAK"], env["EXTRA_PAKS"] = "dist256/ami_rail.pak", v2pak
        else:
            print("[loop] 今の AMI の 256 の pak（dist256/ami_rail.pak）が無いので、v2 だけを敷く")
            env["PAK"] = v2pak
        bash = git_bash()
        game = os.path.join("ingame", "game.sh").replace("\\", "/")
        try:
            step("ゲームの起動と敷設", lambda: run([bash, "-o", "igncr", game], os.path.join(C.WORK, "game_start.log"), 400, env, AMI))
            step("撮る", lambda: run([bash, "-o", "igncr", game, "CAPTURE"], os.path.join(C.WORK, "game_capture.log"),
                                      max(120, 6 * len(SPOTS.split())), env, AMI))  # 1 か所 2.4 秒ほど
        finally:
            t = time.time()
            subprocess.run([bash, "-o", "igncr", game, "STOP"], cwd=AMI, env=env, capture_output=True, timeout=120)
            times.append(("閉じる", time.time() - t))
        with open(os.path.join(C.WORK, "game_start.log"), encoding="utf-8", errors="replace") as f:
            lines = f.read().strip().splitlines()
        print("[loop] 敷設: " + (lines[-1] if lines else "（ログが空）"))
        print("[loop] 撮った絵: " + os.path.join(C.WORK, "shots"))

    total = time.time() - t_all
    line = (datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S") + "\t" + ("flat" if o.flat else "game" if o.game else "fast")
            + "\t" + "\t".join(f"{n}={s:.1f}" for n, s in times) + f"\t合計={total:.1f}")
    with open(os.path.join(C.WORK, "loop_times.txt"), "a", encoding="utf-8") as f:
        f.write(line + "\n")
    print(f"[loop] 合計 {total:.1f} 秒")


if __name__ == "__main__":
    main()
