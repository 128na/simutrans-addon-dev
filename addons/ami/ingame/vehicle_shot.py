"""動いているゲームで、車両が決まったタイルに来た瞬間に撮る（車両と壁・架線・橋の重なりを見る。#428）。

先に、車両が走る見本を敷いておく（ingame/*_train.nut や、車両を出す見本の nut）。この道具は車両を作らない。
使い方（アドオンのディレクトリで。MCP_CLIENT は ingame/mcp_client.sh と同じ場所を見る）:
    python -X utf8 ingame/vehicle_shot.py --port 47200 --tile 23,26 --tile 30,26 --out work/vehicle
    python -X utf8 ingame/vehicle_shot.py --self-test

--tile x,y: 車両の先頭がこのタイルに来たら撮る（何個でも。角なら角のタイル、橋なら橋のタイル）。
撮り方: world.get_convoy_list() の車両の位置を見張り、--near タイル以内に近づいてきた車両がある間は
debug.set_game_speed(0)（等速の約 1/16。docs/reference/script-api.md）に落とし、タイルに乗ったら撮る。
撮った後もそのタイルに車両がいる絵だけを残す。終わったら等速に戻す。
画面は --out/<x>_<y>.png で、撮り直すと上書きする。--keep を付けると、画面があるタイルは撮らない（途中で止めた後の続き）。
--wait 秒で打ち切り、撮れなかったタイルがあれば終了コード 1。
車両の位置は先頭の 1 両の位置なので、後ろの車両がタイルを通るときは、先の方のタイルを指定する。
路面電車の車両は rail に入る。

--until x,y: 車両が物を抜け切るまでを連続で撮る（--tile は 1 つ）。--tile に来た車両（--until に近づく向きで入ってきた物）を
追い、遅くしたまま --interval 秒おきに撮って、車両の先頭が --until（またはそれより先）に着いたら終わる。後ろの車両まで抜けるように、
--until は物の先に取る（--tile と --until は直線の上に取る）。車両が消えるか向きがそれたら失敗。画面は --out/<x>_<y>_<番号>.png（--tile の座標。撮る前に同じ名前の前の回の絵は消す）。
画面の中心は --jump（無ければ --tile）で、撮る間は動かさない。
    python -X utf8 ingame/vehicle_shot.py --port 47200 --tile 20,26 --until 30,26 --jump 25,26 --out work/vehicle
"""
import argparse
import json
import os
import pathlib
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from catalog import load_client, run_squirrel  # noqa: E402

# 路面電車の車両の get_waytype は rail（tram は一致しない）
WAYTYPES = ("road", "rail", "water", "monorail", "maglev", "narrowgauge", "air")


def parse_tile(text):
    m = re.fullmatch(r"(\d+),(\d+)", text)
    if not m:
        raise argparse.ArgumentTypeError(f"--tile は x,y: {text}")
    return int(m.group(1)), int(m.group(2))


def poll_code(waytype):
    """車両ごとの「番号:x:y」を空白区切りで返す Squirrel"""
    skip = "" if waytype is None else f" if (c.get_waytype() != wt_{waytype}) {{ i++; continue; }}"
    return ('local out = ""; local i = 0; foreach (c in world.get_convoy_list()) {' + skip
            + ' local q = c.get_pos(); out += i + ":" + q.x + ":" + q.y + " "; i++; } return out;')


def parse_positions(text):
    return {int(i): (int(x), int(y)) for i, x, y in re.findall(r"(\d+):(\d+):(\d+)", text)}


def dist(a, b):
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


class Watch:
    """車両の位置の移り変わり。直前に居たタイルから見て近づいているかを数える"""

    def __init__(self):
        self.now, self.before = {}, {}

    def update(self, positions):
        for i, p in positions.items():
            if i in self.now and self.now[i] != p:
                self.before[i] = self.now[i]
        self.now = dict(positions)  # 居なくなった車両は残さない

    def hit(self, targets):
        """車両が今乗っているタイル（targets の順で最初）。無ければ None"""
        on = set(self.now.values())
        return next((t for t in targets if t in on), None)

    def approaching(self, targets, near):
        return any(dist(p, t) <= near and i in self.before and dist(p, t) < dist(self.before[i], t)
                   for i, p in self.now.items() for t in targets)


class Game:
    def __init__(self, port, waytype):
        self.m, self.port, self.waytype, self.speed = load_client(), port, waytype, None

    def squirrel(self, code):
        text = run_squirrel(self.m, self.port, code, timeout=30)
        try:
            return str(json.loads(text)["result"])
        except (ValueError, KeyError, TypeError):
            raise SystemExit(f"[vehicle_shot] Squirrel が失敗した: {text[:300]}")

    def set_speed(self, speed):
        if speed != self.speed:
            if self.squirrel(f"debug.set_game_speed({speed}); return 1;") != "1":
                raise SystemExit("[vehicle_shot] ゲームの速さを替えられない")
            self.speed = speed

    def restore_speed(self):
        """控えている速さに関係なく等速を送る（遅くした命令の応答だけが切れると、控えは 1 のままになる）"""
        self.speed = None
        self.set_speed(1)

    def positions(self):
        return parse_positions(self.squirrel(poll_code(self.waytype)))

    def jump(self, tile, zoom):
        self.squirrel(f"gui.close_all_windows(); gui.set_zoom({zoom}); gui.jump(coord3d({tile[0]}, {tile[1]}, square_x({tile[0]}, {tile[1]}).get_ground_tile().z)); return 1;")

    def capture(self, path):
        sock = self.m.connect(["::1", "127.0.0.1"], self.port, 8.0)
        self.m.send(sock, {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
            "protocolVersion": "2024-11-05", "capabilities": {}, "clientInfo": {"name": "vehicle_shot", "version": "1"}}})
        self.m.send(sock, {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "capture_screen", "arguments": {}}})
        response = self.m.read_responses(sock, {1, 2}, 30)
        sock.close()
        self.m.save_capture(response[2], pathlib.Path(path))


def watch(game, targets, out, jump, zoom, near, wait, keep=False):
    """撮れなかったタイルの一覧を返す"""
    os.makedirs(out, exist_ok=True)

    def path_of(t):
        return os.path.join(out, f"{t[0]}_{t[1]}.png")

    left = list(targets)
    if keep:
        for t in targets:
            if os.path.isfile(path_of(t)):
                print(f"[vehicle_shot] 撮ってあるので飛ばす: {path_of(t)}")
                left.remove(t)
    state, end = Watch(), time.monotonic() + wait
    try:
        game.set_speed(1)
        while left and time.monotonic() < end:
            state.update(game.positions())
            tile = state.hit(left)
            if tile is None:
                game.set_speed(0 if state.approaching(left, near) else 1)
                time.sleep(0.1)
                continue
            game.set_speed(0)
            game.jump(jump or tile, zoom)
            tmp = path_of(tile) + ".tmp"
            time.sleep(0.5)
            game.capture(tmp)  # 飛んだ直後の 1 回目は前の場所の画面になることがあるので、撮り直す
            time.sleep(0.5)
            game.capture(tmp)
            state.update(game.positions())
            if tile in state.now.values():
                os.replace(tmp, path_of(tile))
                left.remove(tile)
                print(f"[vehicle_shot] {path_of(tile)}")
            else:
                os.remove(tmp)
                print(f"[vehicle_shot] 捨てた（撮る間にタイルを抜けた）: {tile[0]},{tile[1]}")
    finally:
        game.restore_speed()
    for t in left:
        if os.path.isfile(path_of(t)):
            print(f"[vehicle_shot] 前の実行の画面が残っている（今回は撮れていない）: {path_of(t)}")
    return left


def watch_through(game, start, until, out, jump, zoom, near, wait, interval=0.5):
    """start に来た車両が until に着くまで連続で撮る。書いた画面の一覧を返す。着く前に --wait が切れたら None"""
    os.makedirs(out, exist_ok=True)
    stem = f"{start[0]}_{start[1]}_"
    state, end = Watch(), time.monotonic() + wait
    target, shots = None, []
    try:
        game.set_speed(1)
        while target is None:
            if time.monotonic() >= end:
                return None
            state.update(game.positions())
            target = next((i for i, p in state.now.items() if p == start and i in state.before
                           and dist(state.before[i], until) > dist(p, until)), None)
            if target is None:
                game.set_speed(0 if state.approaching([start], near) else 1)
                time.sleep(0.1)
        for name in os.listdir(out):
            if re.fullmatch(re.escape(stem) + r"\d+\.png", name):
                os.remove(os.path.join(out, name))
        game.set_speed(0)
        game.jump(jump or start, zoom)
        time.sleep(0.5)
        # 飛んだ直後の 1 回目は前の場所の画面になることがあるので、捨てる
        tmp = os.path.join(out, stem + "first.tmp")
        game.capture(tmp)
        os.remove(tmp)
        while time.monotonic() < end:
            path = os.path.join(out, f"{stem}{len(shots):03d}.png")
            game.capture(path)
            shots.append(path)
            print(f"[vehicle_shot] {path}")
            state.update(game.positions())
            at = state.now.get(target)
            # 車両が消えた・until から start より遠ざかった（引き返した・曲がった）ら、抜けていないのでやめる
            if at is None or dist(at, until) > dist(start, until):
                break
            # 撮る間に until のタイルを飛び越えても、start から until より離れて until の側に居れば抜けたとみなす
            if dist(at, start) >= dist(until, start) and dist(at, until) < dist(start, until):
                path = os.path.join(out, f"{stem}{len(shots):03d}.png")
                game.capture(path)
                shots.append(path)
                print(f"[vehicle_shot] {path}")
                return shots
            time.sleep(interval)
    finally:
        game.restore_speed()
    return None


def self_test():
    """ゲームの代わりに、1 両がタイルを 1 つずつ進む偽物で、減速・撮影・打ち切りを確かめる"""
    import tempfile

    errors = []

    class Fake:
        def __init__(self, path, slip=False, vanish=None):
            self.path, self.step, self.speed, self.log, self.calls, self.slip = path, 0, None, [], 0, slip
            self.vanish = vanish  # このタイルに来たら車両が消える

        def set_speed(self, speed):
            if speed != self.speed:
                self.speed = speed
                self.log.append(("speed", speed, self.path[self.step]))

        def restore_speed(self):
            self.speed = None
            self.set_speed(1)

        def positions(self):
            p = self.path[self.step]
            self.calls += 1
            if self.speed == 1 or self.calls % 4 == 0:  # 遅くしている間は、4 回に 1 回だけ進む
                self.step = min(self.step + 1, len(self.path) - 1)
            return {} if p == self.vanish else {0: p}

        def jump(self, tile, zoom):
            self.log.append(("jump", tile))

        def capture(self, path):
            self.log.append(("capture", self.speed))
            if self.slip:  # 撮っている間に車両が通り過ぎる
                self.step = len(self.path) - 1
            with open(path, "w") as f:
                f.write("x")

    line = [(x, 5) for x in range(10, 21)]
    with tempfile.TemporaryDirectory() as d:
        shot = os.path.join(d, "16_5.png")
        fake = Fake(line)
        left = watch(fake, [(16, 5), (30, 5)], d, None, 3, 3, 4.0)
        if left != [(30, 5)] or not os.path.isfile(shot):
            errors.append(f"撮った物と残り: {left} {os.listdir(d)}")
        slowed = [e[2] for e in fake.log if e[0] == "speed" and e[1] == 0]
        if not slowed or not 3 >= dist(slowed[0], (16, 5)) > 0:
            errors.append(f"手前で遅くしていない: {slowed}")
        if [e[1] for e in fake.log if e[0] == "capture"] != [0, 0]:
            errors.append("遅くして 2 回撮っていない")
        # 最後の 1 つを撮ってすぐ抜けるときも、等速に戻す
        only = Fake(line)
        if watch(only, [(16, 5)], d, (15, 4), 3, 3, 4.0) != [] or only.speed != 1:
            errors.append(f"撮り終えて等速に戻していない: {only.speed}")
        if ("jump", (15, 4)) not in only.log:
            errors.append("--jump の場所へ飛んでいない")
        kept = Fake(line)
        if watch(kept, [(16, 5)], d, None, 3, 3, 1.0, keep=True) != [] or any(e[0] == "jump" for e in kept.log):
            errors.append("--keep なのに撮り直した")
    with tempfile.TemporaryDirectory() as d:
        gone = Fake(line, slip=True)
        left = watch(gone, [(16, 5)], d, None, 3, 3, 4.0)
        if left != [(16, 5)] or os.listdir(d) or not any(e[0] == "capture" for e in gone.log):
            errors.append(f"通り過ぎた画面を残した: {left} {os.listdir(d)}")
    with tempfile.TemporaryDirectory() as d:
        open(os.path.join(d, "13_5_999.png"), "w").close()
        through = Fake(line)
        shots = watch_through(through, (13, 5), (17, 5), d, (15, 4), 3, 0, 4.0, interval=0)  # near=0: 手前で遅くしない
        names = sorted(os.listdir(d))
        if not shots or names != [os.path.basename(p) for p in shots] or names[0] != "13_5_000.png":
            errors.append(f"--until の画面: {shots and len(shots)} {names}")
        captures = [e[1] for e in through.log if e[0] == "capture"]
        if through.speed != 1 or any(captures) or len(captures) != len(shots or []) + 1:
            errors.append(f"--until は遅くして撮り（1 回目は捨てる）、終わりに等速へ戻す: {captures}")
        if ("jump", (15, 4)) not in through.log:
            errors.append("--until で --jump の場所へ飛んでいない")
        if through.path[through.step] not in [(x, 5) for x in range(17, 21)]:
            errors.append(f"--until に着く前にやめた: {through.path[through.step]}")
    with tempfile.TemporaryDirectory() as d:
        # until のタイルを飛び越す車両も、抜けたら終わる
        skip = line[:7] + line[9:]
        if not watch_through(Fake(skip), (13, 5), (17, 5), d, None, 3, 3, 4.0, interval=0):
            errors.append("until を飛び越すと終わらない")
    back = line[:6] + [(x, 5) for x in range(14, 5, -1)]  # 15,5 で引き返す
    side = line[:5] + [(14, y) for y in range(6, 12)]  # 14,5 で横に曲がる
    for name, path, vanish in (("引き返した", back, None), ("横に曲がった", side, None), ("消えた", line, (15, 5))):
        with tempfile.TemporaryDirectory() as d:
            if watch_through(Fake(path, vanish=vanish), (13, 5), (17, 5), d, None, 3, 3, 4.0, interval=0) is not None:
                errors.append(f"--until: {name}車両を成功にした")
    with tempfile.TemporaryDirectory() as d:
        # until から遠ざかる向きの車両は撮らない（前の回の画面も消さない）
        open(os.path.join(d, "16_5_000.png"), "w").close()
        if watch_through(Fake(line), (16, 5), (12, 5), d, None, 3, 3, 0.5, interval=0) is not None or os.listdir(d) != ["16_5_000.png"]:
            errors.append("逆向きの車両を撮った")
    sent = []
    g = Game.__new__(Game)
    g.speed, g.squirrel = 1, lambda code: sent.append(code) or "1"
    g.restore_speed()
    if sent != ["debug.set_game_speed(1); return 1;"]:
        errors.append(f"控えが等速のとき、戻す命令を送っていない: {sent}")
    w = Watch()
    for p in [(10, 5), (11, 5), (12, 5)]:
        w.update({0: p})
    if w.approaching([(8, 5)], 5) or not w.approaching([(14, 5)], 3):
        errors.append("離れていく車両と近づく車両の見分け")
    w.update({})
    if w.hit([(12, 5)]) is not None:
        errors.append("居なくなった車両が残っている")
    if parse_positions('0:12:34 3:5:6 ') != {0: (12, 34), 3: (5, 6)}:
        errors.append("位置の読み")
    if "wt_rail" not in poll_code("rail") or "wt_" in poll_code(None):
        errors.append("waytype の絞り込み")
    if errors:
        sys.exit("[vehicle_shot] self-test 失敗: " + " / ".join(errors))
    print("[vehicle_shot] self-test ok")


def main():
    ap = argparse.ArgumentParser(
        description="動いているゲームで、車両の先頭が指定のタイルに来た瞬間に撮る。車両は先に走らせておく。",
        epilog="例: python -X utf8 ingame/vehicle_shot.py --port 47200 --tile 23,26 --waytype rail --out work/vehicle",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", type=int, help="ゲームの MCP のポート")
    ap.add_argument("--tile", action="append", type=parse_tile, help="撮るタイル x,y（何個でも）")
    ap.add_argument("--out", help="画面を書くフォルダ（<x>_<y>.png。撮り直すと上書き。--until は <x>_<y>_<番号>.png）")
    ap.add_argument("--keep", action="store_true", help="画面があるタイルは撮らない（途中で止めた後の続き）")
    ap.add_argument("--jump", type=parse_tile, help="画面の中心にするタイル x,y（既定は撮るタイル）")
    ap.add_argument("--zoom", type=int, default=3, help="gui.set_zoom の番号（既定 3 = 等倍）")
    ap.add_argument("--near", type=int, default=2,
                    help="何タイル以内に近づいたら遅くするか（既定 2。遅くすると約 1/16 になるので、遅い車両は 1、タイルを飛び越す速い車両は大きくする。車両が多いときに大きくすると、遅い間が続いて --wait の時間切れになる）")
    ap.add_argument("--waytype", choices=WAYTYPES, help="この種類の車両だけを見る（路面電車は rail）")
    ap.add_argument("--wait", type=float, default=600, help="打ち切るまでの秒（既定 600）")
    ap.add_argument("--until", type=parse_tile, help="--tile（1 つ）に来た車両が、このタイル x,y に着くまで連続で撮る（物の先に取る）")
    ap.add_argument("--interval", type=float, default=0.5, help="--until で撮る間隔の秒（既定 0.5。撮る時間は別）")
    ap.add_argument("--self-test", action="store_true", help="偽のゲームで、減速・撮影・打ち切りを確かめる")
    args = ap.parse_args()
    if args.self_test:
        self_test()
        return
    missing = [n for n in ("port", "tile", "out") if getattr(args, n) is None]
    if missing:
        ap.error("要る引数が無い: " + " ".join("--" + n for n in missing))
    if args.until:
        if len(args.tile) != 1 or args.keep or args.until == args.tile[0]:
            ap.error("--until は、違うタイルの --tile 1 つと使う（--keep は使えない）")
        shots = watch_through(Game(args.port, args.waytype), args.tile[0], args.until, args.out, args.jump, args.zoom,
                              args.near, args.wait, args.interval)
        if shots is None:
            sys.exit(f"[vehicle_shot] --until まで撮れなかった（時間切れ・車両が消えた・向きがそれた。途中の画面は --out に残る）: {args.tile[0][0]},{args.tile[0][1]} → {args.until[0]},{args.until[1]}")
        return
    left = watch(Game(args.port, args.waytype), args.tile, args.out, args.jump, args.zoom, args.near, args.wait, args.keep)
    if left:
        sys.exit("[vehicle_shot] 撮れなかった: " + " ".join(f"{x},{y}" for x, y in left))


if __name__ == "__main__":
    main()
