"""短い間だけ続く状態（信号の黄は約 2 秒）を、その状態のうちに撮る（#892・#878）。

動いているゲームの MCP に 1 本の接続をつないだまま、状態を読む run_squirrel を繰り返し、目当ての状態になったらすぐ capture_screen で撮り、
撮った後にもう一度読む。撮った後も目当ての状態なら採用し、切り替わっていたら撮り直す。1 回ごとに python やスクリプトを起動し直さないので、
読んでから撮り終えるまでが数百ミリ秒に収まる。

使い方（アドオンのディレクトリで。ゲームは ingame/game.sh で起動して見本を敷いてある）:
  python -X utf8 ingame/state_shot.py --port 47300 --probe <状態を読む nut> --target 2 --out <出力のフォルダ> --tag g3 \\
      --spot t_g3_C:26:37 [--spot 名前:x:y …] [--zoom 3] [--wait 0.3] [--tries 20]
  probe は「state=<整数>」を含む文字列を返す squirrel（ticks=… があれば記録に残す）。--spot は 名前:x:y（撮る場所。複数なら 1 回の中で順に飛んで撮る）。
出力: <OUT>/<名前>.png と、標準出力に 1 回ごとの行（target=… tag=… try=… before=… after=… ms=… spots=[…]）。
終了コード: 0 = 撮れた、1 = 状態が来なかった・撮り終えるまで状態が変わらない回が無かった。
"""
import argparse
import importlib.util
import os
import pathlib
import re
import subprocess
import sys
import time


def load_client():
    p = os.environ.get("MCP_CLIENT")
    if not p:
        common = subprocess.run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"], capture_output=True, text=True).stdout.strip()
        repo = os.path.dirname(common)
        p = os.path.join(os.path.dirname(repo), "simutrans", ".agents", "skills", "simutrans-mcp-gui-debug", "scripts", "mcp_client.py")
    spec = importlib.util.spec_from_file_location("mcp_client", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


class Session:
    """MCP の接続を 1 本つないだまま、run_squirrel と capture_screen を送る"""

    def __init__(self, m, port):
        self.m = m
        self.sock = m.connect(["::1", "127.0.0.1"], port, 8.0)
        self.next_id = 1
        self.call(None, "initialize", {"protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "state_shot", "version": "1"}})

    def call(self, _, method, params, timeout=30.0):
        i = self.next_id
        self.next_id += 1
        self.m.send(self.sock, {"jsonrpc": "2.0", "id": i, "method": method, "params": params})
        resp = self.m.read_responses(self.sock, {i}, timeout)
        if i not in resp:
            raise SystemExit(f"[state_shot] 応答が無い: {method}")
        return resp[i]

    def squirrel(self, code):
        r = self.call(None, "tools/call", {"name": "run_squirrel", "arguments": {"code": code, "player_nr": 0}})
        return self.m.content_text(r)

    def capture(self, path):
        r = self.call(None, "tools/call", {"name": "capture_screen", "arguments": {}})
        self.m.save_capture(r, pathlib.Path(path))

    def close(self):
        self.sock.close()


def jump_code(x, y, zoom):
    return f"gui.close_all_windows(); gui.set_zoom({zoom}); gui.jump(coord3d({x}, {y}, square_x({x}, {y}).get_ground_tile().z)); return 1;"


def read_state(s, probe):
    text = s.squirrel(probe)
    m = re.search(r"state=(-?\d+)", text)
    return (int(m.group(1)) if m else None), text


def shoot(s, probe, target, tag, spots, out, zoom, wait, tries, give_up):
    """目当ての状態のうちに spots を撮る。(成功か, 行の一覧) を返す"""
    lines = []
    one = len(spots) == 1
    if one:  # 1 か所だけなら、先に飛んでおけば、撮る直前の読みの後に飛ばなくて済む
        s.squirrel(jump_code(spots[0][1], spots[0][2], zoom))
        time.sleep(wait)
    for n in range(1, tries + 1):
        end = time.monotonic() + give_up
        st = None
        while time.monotonic() < end:
            st, text = read_state(s, probe)
            if st == target:
                break
            if st is None:
                raise SystemExit(f"[state_shot] probe が state=<整数> を返さない: {text}")
            time.sleep(0.01)
        if st == target:
            time.sleep(0.05)  # 切り替わった直後の再描画を待つ（撮った後の読み直しで、状態が保たれたかを確かめる）
        if st != target:
            lines.append(f"target={target} tag={tag} 状態が来なかった")
            print(lines[-1], flush=True)
            return False, lines
        t0 = time.monotonic()
        for name, x, y in spots:
            if not one:
                s.squirrel(jump_code(x, y, zoom))
                time.sleep(wait)
            s.capture(os.path.join(out, name + ".png"))
        after, text = read_state(s, probe)
        ms = int((time.monotonic() - t0) * 1000)
        line = f"target={target} tag={tag} try={n} before={st} after={after} ms={ms} probe=[{text}] spots=[{' '.join(f'{a}:{b}:{c}' for a, b, c in spots)}]"
        lines.append(line)
        print(line, flush=True)  # 途中で止まっても、そこまでの回が残るように 1 回ごとに出す
        if after == target:
            return True, lines
    lines.append(f"target={target} tag={tag} 撮り終えるまで状態が変わらない回が無かった")
    print(lines[-1], flush=True)
    return False, lines


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--probe", required=True, help="状態を読む squirrel のファイル（state=<整数> を含む文字列を返す）")
    ap.add_argument("--target", type=int, required=True)
    ap.add_argument("--tag", default="")
    ap.add_argument("--out", required=True)
    ap.add_argument("--spot", action="append", required=True, help="名前:x:y")
    ap.add_argument("--zoom", type=int, default=3)
    ap.add_argument("--wait", type=float, default=0.3, help="飛んでから撮るまでの待ち（秒）")
    ap.add_argument("--tries", type=int, default=20)
    ap.add_argument("--give-up", type=float, default=45.0, help="状態が来るのを待つ上限（秒）。信号の周期（約 37 秒）より長くする")
    a = ap.parse_args()
    spots = []
    for sp in a.spot:
        n, x, y = sp.split(":")
        spots.append((n, int(x), int(y)))
    probe = pathlib.Path(a.probe).read_text(encoding="utf-8").replace("\r", "")
    os.makedirs(a.out, exist_ok=True)
    s = Session(load_client(), a.port)
    try:
        ok, lines = shoot(s, probe, a.target, a.tag, spots, a.out, a.zoom, a.wait, a.tries, a.give_up)
    finally:
        s.close()
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
