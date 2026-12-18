"""ami_place_auto の 1x3・3x1 の十字・T 字路（#823）を、ゲームで確かめる。

使い方（アドオンのディレクトリで。先に python -X utf8 pack/build.py で dist/ami.pak を作っておく）:
    GAME_DIR=<検証用のフォルダ> PORT=<ポート> python -X utf8 script_tools/verify_auto_1x3.py

規則表（auto_rules.py）の新しい 10 組（1x3・3x1 の十字と T 字路）ごとに、何も無い地面へ道路（中心の幅 × 高さと腕の向き）を敷き、
中心の北西以外のタイル（中心の中ほど・腕の端）をクリックして、決まる中心・景観が期待どおりか、置けるか（理由の文が出ないか）を見る。
手本が無い組み合わせなので、置いた表示を、基準の向き（キー 0）の置き方を回した形と、タイルごとの名前とつながる向きで比べる
（向きを回しても表示が同じ並びになること。自分自身を回した形との比べなので、クリックのずれの正しさや絵の見た目は保証しない。lane6_a/b は外の列として一緒に扱う）。
"""
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import verify as v  # noqa: E402
import verify_auto_user as u  # noqa: E402

ADDON = v.ADDON
# （腕の向きの和、中心の幅、中心の高さ）→ 期待する景観。基準の向き（景観が回らない置き方）は ids の最初
NEW = [
    ("15,1,3", "x26"), ("15,3,1", "x26"),
    ("14,1,3", "t62"), ("13,3,1", "t62"), ("11,1,3", "t62"), ("7,3,1", "t62"),
    ("14,3,1", "t26"), ("13,1,3", "t26"), ("11,3,1", "t26"), ("7,1,3", "t26"),
]
FIND = u.FIND


def road_tiles(mask, w, h, arm=4):
    """中心の矩形（北西が (0,0)）と、つながる向き（北 1・東 2・南 4・西 8）の辺の腕（長さ arm）の道路のタイル"""
    t = {(x, y) for x in range(w) for y in range(h)}
    for i in range(1, arm + 1):
        if mask & 1:
            t |= {(x, -i) for x in range(w)}
        if mask & 4:
            t |= {(x, h - 1 + i) for x in range(w)}
        if mask & 8:
            t |= {(-i, y) for y in range(h)}
        if mask & 2:
            t |= {(w - 1 + i, y) for y in range(h)}
    return t


def canon(dump, click, k):
    """置かれた表示を、クリックのタイルからの相対にして、k 回の 90 度の回しを戻した形（タイルの名前/つながる向き）にする"""
    out = {}
    for (x, y), m in dump.items():
        if m == "-":
            continue
        dx, dy = x - click[0], y - click[1]
        for _ in range((4 - k) % 4):
            dx, dy = -dy, dx
        # lane6_a・lane6_b は外の側で入れ替わる（回すと名前が変わる）ので、同じ「外の列」として比べる（a/b の割り当ては景観の outer()。t6.nut と同じ決め方で、ゲームの見た目は確かめていない）
        out[(dx, dy)] = turn_cl(v.rot_item(m, (4 - k) % 4), (4 - k) % 4).replace("lane6_a", "lane6_o").replace("lane6_b", "lane6_o")
    return out


def turn_cl(item, k):
    """閉じた側の 1 タイルの部品（junction6_cl_<向き>。#832）は、名前の向きの字も k 回 90 度回す（つながる向きを持たない 1 タイルなので、名前で向きが決まる）"""
    for _ in range(k):
        item = re.sub(r"junction6_cl_([nesw])", lambda m: "junction6_cl_" + "esw"["nes".index(m.group(1))] if m.group(1) != "w" else "junction6_cl_n", item)
    return item


def main():
    out = os.path.join(ADDON, "work", "script_tools_1x3")
    subprocess.run([sys.executable, "-X", "utf8", os.path.join(HERE, "build_tools.py"), "--out", out], check=True)
    tool = v.strip(open(os.path.join(out, "ami_place_auto", "tool.nut"), encoding="utf-8").read())
    rules = {}
    exec(open(os.path.join(HERE, "auto_rules.py"), encoding="utf-8").read(), rules)
    rules = rules["RULES"]
    env = dict(GAME_DIR=os.environ["GAME_DIR"], PORT=v.PORT, NUT="script_tools/empty.nut", PAK=os.environ.get("PAK", "dist/ami.pak"))
    v.sh(["ingame/game.sh"], env)
    ok = True
    base = {}
    try:
        for n, (key, scene) in enumerate(NEW):
            mask, w, h = (int(s) for s in key.split(","))
            name, k, ox, oy = rules[key]
            bx, by = 300 + 20 * (n % 10), 300 + 20 * (n // 10)
            tiles = road_tiles(mask, w, h)
            lay = v.mcp(u.lay_tiles(tiles, bx, by))
            if name != scene:
                print(f"[verify-auto-1x3] {key}: 景観が {name}（期待 {scene}）")
                ok = False
                continue
            # 中心の中ほどと、腕の端をクリックして、まだ何も置いていない所では中心・景観が合い、置けるか
            far = max(sorted(tiles), key=lambda p: abs(p[0]) + abs(p[1]))
            mid = (w // 2, h // 2)
            for what, (cx, cy) in (("中心の中ほど", mid), ("腕の端", far)):
                want = f"{bx},{by},{w},{h} {scene}"
                got = v.mcp(tool + FIND % (bx + cx, by + cy, bx + cx, by + cy))
                head = v.mcp(tool + f"\nreturn work(player_x(0), coord3d({bx + cx}, {by + cy}, 0), 0);") or "ok" if what == "中心の中ほど" else None
                same = got == want and (head is None or head == "ok")
                print(f"[verify-auto-1x3] {key} {what}: {'同じ' if same else '違う'}（道路 {lay[:20]}、決まった中心 {got}、期待 {want}、置く: {head}）")
                ok = ok and same
            d = v.parse(v.mcp(v.DUMP + f"return ami_dump({bx - 8}, {by - 8}, 22, 22, 0);"))
            got_tiles = {(x + bx - 8, y + by - 8): m for (x, y), (r, m) in d.items()}
            click = (bx + ox, by + oy)   # 規則表のずれ: クリックのタイルは中心の北西から (ox, oy)。景観のクリックの位置は景観ごとに固定
            # 景観のクリック（景観の座標の起点）が、規則表どおりの位置に当たるかは、基準の向きと同じ並びになることで見る
            c = canon(got_tiles, click, k)
            if scene not in base:
                base[scene] = (key, c)
                print(f"[verify-auto-1x3] {scene} の基準: {key}（{len(c)} タイル）")
            else:
                bk, bc = base[scene]
                bad = sorted(set(c.items()) ^ set(bc.items()))
                same = not bad
                print(f"[verify-auto-1x3] {key} の置き方 = 基準 {bk} を回した形: {'同じ' if same else '違う'}")
                if not same:
                    print("  差:", bad[:6])
                ok = ok and same
    finally:
        if not os.environ.get("KEEP"):
            v.sh(["ingame/game.sh", "STOP"], env)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
