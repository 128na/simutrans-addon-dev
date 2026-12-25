"""試し 4: pak256 で起動し、保存データ（同梱の demo.sve）を開いて撮る。引数: pak256 のフォルダ・出力・ログ"""
import sys, time
from trial import Game
pak, out, log = sys.argv[1:4]
with Game(log, save=f"{pak}/demo.sve", pakset=pak, port=47630) as g:
    print(f"開くまで {g.wait():.1f}s")
    print(g.nut('return world.get_size().x + "x" + world.get_size().y;'))
    print(g.nut('local n=0; foreach (c in city_list_x()) { n++; } return "towns=" + n;'))
    g.nut("gui.close_all_windows(); gui.set_zoom(3); return 1;")
    time.sleep(1.5)
    g.shot(f"{out}/4_pak256.png")
