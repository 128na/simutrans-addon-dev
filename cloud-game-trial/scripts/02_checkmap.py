"""試し 2: 公開済みの検証マップを開いて撮る。引数: zip を開けたフォルダ（cm・ami）・出力のフォルダ・ログ・[旧描画位置の pak]"""
import sys, time
from trial import Game
dl, out, log = sys.argv[1:4]
# 名前, x, y（index.tsv。降雪側は snow_x）
SPOTS = [("rail_truss_bridge", 47, 50), ("road_general", 125, 57), ("elev_expressway", 333, 57), ("building_station", 333, 50), ("crossing_road_general", 294, 127),
         ("snow_crossing_road_general", 806, 127), ("snow_building_canopy", 832, 50)]
with Game(log, save=f"{dl}/cm/ami_checkmap_v1_10.sve", addon_dir=f"{dl}/ami/pak128", extra_paks=sys.argv[4:], port=47610, conf=["fontname = font/m+10r.bdf"]) as g:
    print(f"開くまで {g.wait():.1f}s")
    print("地図", g.nut('return world.get_size().x + "x" + world.get_size().y + " " + world.get_time().ticks;'))
    for n, x, y in SPOTS:
        t = time.monotonic()
        r = g.jump(x + 4, y + 3, 3)  # 札は組の左上なので、組の真ん中へ寄せて等倍で撮る
        time.sleep(0.7)
        g.shot(f"{out}/2_{n}.png")
        print(f"{n} {x},{y} jump={r} {time.monotonic() - t:.2f}s")
