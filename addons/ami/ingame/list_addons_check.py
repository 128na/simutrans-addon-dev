"""動いているゲームの MCP の道具 list_addons の一覧と dat を比べる（#2051）。ingame/beta_check.sh が敷く前に呼ぶ。

使い方（アドオンのディレクトリで）: python -X utf8 ingame/list_addons_check.py --port N [--dat-dir src] dist/ami_rail.pak ...
MCP_CLIENT は beta_check.sh と同じ（mcp_client.sh が決める）。

比べる物: 名前の抜け（dat にあるのに一覧に無い）・dat に無い ami_ の名前（古い pak を読んでいる）と、dat に書いたキーの値だけ
（値段 cost・維持費・速さ・導入年 intro_year/intro_month・引退年）。dat に無いキー（本体の既定や、建物の level からの計算になる値）は比べない。
換算（本体の network/mcp_tools.cc と makeobj の descriptor/writer/）:
    維持費は月の長さで換算した値で返る（simworld.h の scale_with_month_length）。ゲームの ticks_per_month から倍率を出す
    標識・信号の値段は dat の 100 倍（roadsign_writer.cc）
一覧に載らない種類（名所の建物 type=cur・踏切）と、意図してメニューに出さない物は、名前の抜けに数えない。敷けるか・絵が正しいかは見ない（beta_check.nut が敷いて見る）。
道具の無い実行ファイル（v64_2 以前）では、「見ていない」と出して 0 で終わる。CI の検査の版（ci.env の CHECK_SIM）には道具がある。
年代設定が有効な地図では、その年月に買える物しか返らないので 1 で終わる。
終了コード: 0 = 食い違いなし（か道具が無い）、1 = 食い違いがあるか、比べられなかった。
"""
import argparse
import collections
import json
import os
import sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # アドオンのディレクトリ
sys.path.insert(0, os.path.join(HERE, "pack"))
sys.path.insert(0, os.path.join(HERE, "blender"))
sys.path.insert(0, os.path.join(HERE, "ingame"))
import build  # noqa: E402
import catalog  # noqa: E402
import check_lib  # noqa: E402
import mcp_run  # noqa: E402  mcp_client.py の読み込み

LIST_TYPES = ("vehicle", "way", "wayobj", "sign", "bridge", "tunnel", "station", "depot")
OBJ_TYPES = {"vehicle": "vehicle", "way": "way", "way-object": "wayobj", "roadsign": "sign", "bridge": "bridge", "tunnel": "tunnel"}
STATION_BUILDINGS = ("stop", "extension", "harbour", "dock")
BASE_TICKS_PER_MONTH = 1 << 18  # 本体の scale_with_month_length の基準


class CannotCheck(Exception):
    """比べられなかった理由（失敗にする）"""


def list_type(keys):
    """dat の物が一覧のどの type に載るか。載らない種類（踏切・名所の建物など）は None"""
    obj = keys.get("obj", "").lower()
    if obj != "building":
        return OBJ_TYPES.get(obj)
    kind = keys.get("type", "").lower()
    if kind == "depot":
        return "depot"
    return "station" if kind in STATION_BUILDINGS else None


def is_hidden(keys):
    """意図してメニューに出さない物（icon の無い旧の道・支柱と、停留所の版に置き換わった付属の建物）"""
    legacy = "icon" not in keys and keys.get("name") in catalog.MENU_HIDDEN_BUILDINGS
    return legacy or check_lib.is_hidden_way(keys)


def read_items(dat_dir, paks):
    """dat_dir の dat の物を (ファイル名, 小文字のキーの dict) で返し、PAKS に入る物かの印を付ける: [(keys, expected)]。
    分岐の追加画像の提供用の dat は除く。pak の振り分けは beta_check.sh の敷く物の一覧と同じ（build.belongs）"""
    names = [os.path.basename(p) for p in paks]
    items = []
    for path in check_lib.dat_files(dat_dir):
        stem = os.path.basename(path)[:-4]
        expected = any(build.belongs(p, stem) for p in names)
        for pairs in check_lib.dat_blocks(path):
            keys = {k.strip().lower(): v.strip() for k, v in pairs}
            if keys:
                items.append((keys, expected))
    return items


def year_month(keys, prefix):
    """dat の intro_year・intro_month（retire も同じ）を一覧の形 "YYYY-MM" にする。年が無ければ None"""
    year = keys.get(prefix + "_year")
    if year is None:
        return None
    return "%04d-%02d" % (int(year), int(keys.get(prefix + "_month", 1)))


def expected_values(keys, ticks_per_month):
    """dat に書いたキーから、一覧が返すはずの {項目: 値} を作る"""
    kind = list_type(keys)
    want = {}
    if "cost" in keys:
        want["cost"] = int(keys["cost"]) * (100 if kind == "sign" else 1)
    maintenance = keys.get("maintenance", keys.get("station_maintenance") if keys.get("obj") == "building" else None)
    if maintenance is not None and kind != "sign":  # 標識の dat の maintenance は makeobj が読まない
        want["maintenance"] = int(maintenance) * ticks_per_month // BASE_TICKS_PER_MONTH
    if kind == "vehicle":
        if "speed" in keys:
            want["topspeed_kmh"] = int(keys["speed"])
        if "runningcost" in keys:
            want["running_cost"] = int(keys["runningcost"])
    elif kind in ("way", "wayobj", "bridge", "tunnel") and "topspeed" in keys:
        want["topspeed_kmh"] = int(keys["topspeed"])
    for prefix in ("intro", "retire"):
        value = year_month(keys, prefix)
        if value is not None:
            want[prefix] = value
    return want


def compare(items, listed, ticks_per_month):
    """dat（read_items の返り値）と一覧（{type: [一覧の要素]}）を比べる。(食い違いの行の並び, 比べた数, 見ていない数の Counter)"""
    problems, unchecked, compared = [], collections.Counter(), 0
    found = {kind: {a["name"]: a for a in addons} for kind, addons in listed.items()}
    known = collections.defaultdict(set)
    for keys, expected in items:
        name, kind = keys.get("name", "?"), list_type(keys)
        if kind is None:
            if expected:
                unchecked["名所の建物" if keys.get("obj", "").lower() == "building" else keys.get("obj", "?")] += 1
            continue
        known[kind].add(name)
        if not expected:
            continue
        got = found.get(kind, {}).get(name)
        if got is None:
            if is_hidden(keys):
                unchecked["メニューに出さない物"] += 1
            else:
                problems.append(f"{kind} {name}: 一覧に無い")
            continue
        compared += 1
        for field, value in expected_values(keys, ticks_per_month).items():
            if got.get(field) != value:
                problems.append(f"{kind} {name}: {field} が dat からは {value}、ゲームは {got.get(field)}")
    for kind, addons in found.items():
        for name in sorted(addons):
            if name.startswith("ami_") and name not in known[kind]:
                problems.append(f"{kind} {name}: dat に無い物が一覧にある")
    return problems, compared, unchecked


class Game:
    """1 本の接続で MCP の道具を呼ぶ"""

    def __init__(self, client, port, timeout=120):
        self.client, self.timeout, self.next_id = client, timeout, 0
        self.sock = client.connect(["::1", "127.0.0.1"], port, 30)
        self.rpc("initialize", {"protocolVersion": "2024-11-05", "capabilities": {},
                                "clientInfo": {"name": "ami-list-addons-check", "version": "1"}})

    def rpc(self, method, params):
        self.next_id += 1
        self.client.send(self.sock, {"jsonrpc": "2.0", "id": self.next_id, "method": method, "params": params})
        responses = self.client.read_responses(self.sock, {self.next_id}, self.timeout)
        if self.next_id not in responses:
            raise CannotCheck(f"時間内にゲームの返事が無かった（{method}）")
        return responses[self.next_id]

    def tool_names(self):
        return [t["name"] for t in self.rpc("tools/list", {})["result"]["tools"]]

    def call(self, name, arguments):
        response = self.rpc("tools/call", {"name": name, "arguments": arguments})
        return self.client.content_text(response)

    def json_call(self, name, arguments):
        text = self.call(name, arguments)
        try:
            data = json.loads(text)
        except ValueError:
            raise CannotCheck(f"{name} の返事が JSON でない: {text[:200]}")
        if not isinstance(data, dict) or "error" in data:
            raise CannotCheck(f"{name} が失敗した: {text[:200]}")
        return data


def read_game(game):
    """ゲームから (ticks_per_month, {type: 一覧の要素}) を読む。道具が無ければ None"""
    if "list_addons" not in game.tool_names():
        return None
    text = game.call("run_squirrel", {"code": "return world.get_time().ticks_per_month;", "player_nr": 0})
    try:
        ticks = int(json.loads(text)["result"])
    except (ValueError, KeyError, TypeError):
        raise CannotCheck(f"月の長さを読めなかった: {text[:200]}")
    listed = {}
    for kind in LIST_TYPES:
        data = game.json_call("list_addons", {"type": kind})
        if data.get("use_timeline"):
            raise CannotCheck("年代設定が有効な地図では、買える物しか一覧に載らない。年代設定の無い保存データ（SAVE）で流す")
        listed[kind] = data["addons"]
    return ticks, listed


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--dat-dir", default=os.path.join(HERE, "src"))
    parser.add_argument("paks", nargs="+")
    args = parser.parse_args(argv)
    items = read_items(args.dat_dir, args.paks)
    if not any(expected for _, expected in items):
        print(f"[list] 比べる物が 0 件（{args.dat_dir} と pak を確かめる）")
        return 1
    try:
        game = Game(mcp_run.load_client(os.environ["MCP_CLIENT"]), args.port)
        read = read_game(game)
    except (CannotCheck, OSError, KeyError) as e:
        print(f"[list] 一覧を比べられなかった: {type(e).__name__}: {e}")
        return 1
    if read is None:
        print("[list] 見ていない: この実行ファイルの MCP に list_addons が無い（値段・維持費・速さ・導入年は比べていない）")
        return 0
    ticks, listed = read
    problems, compared, unchecked = compare(items, listed, ticks)
    print(f"[list] list_addons の一覧と dat を比べた: {compared} 件、食い違い {len(problems)} 件"
          f"（維持費の倍率 {ticks / BASE_TICKS_PER_MONTH:g}）")
    for line in problems:
        print(f"[list]   {line}")
    if unchecked:
        print("[list] 一覧で見ていない（敷く確かめで見る）: "
              + "、".join(f"{kind} {count} 件" for kind, count in sorted(unchecked.items())))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
