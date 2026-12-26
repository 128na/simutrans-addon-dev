"""試しの pak の dat を書く（#1532）。ゲームに置いて見るための物で、値は仮。使い方: python3 make_dat.py <シートのあるフォルダ>。
その後、そのフォルダで makeobj pak256 ropeway.pak ropeway.dat（セルが 256px なので pak256 を渡す）
車両の位置合わせ VEH は、ゲームの画面で索と合うように決めた値（記録の「ゲームでの下見」）。"""
import sys

OFF = "-64,-64"
HEAD = "copyright=AMI (CC BY 4.0)\nintro_year=1900\nintro_month=1\nretire_year=2999\nretire_month=1\n"
VEH = {"tram": {}, "cabin": {}}        # 向きごとの (x, y)。無い向きは OFF


def way(name, styp, cost, maint):
    s = f"obj=way\nname={name}\n{HEAD}waytype=monorail_track\ncost={cost}\nmaintenance={maint}\ntopspeed=45\nsystem_type={styp}\ndraw_as_ding=1\nicon=> tram.0.1\ncursor=way.0.0,{OFF}\n"
    ref = lambda c, w: f"way.{w}.{c},{OFF}"
    for w in (0, 1):
        cols = dict(ns=0, ew=1, s=2, e=3, n=4, w=5, sw=14, nw=15, ne=16, se=17, nse=0, nsw=0, new=1, sew=1, nsew=0)
        cols["-"] = 0
        for k, c in cols.items():
            s += f"image[{k}][{w}]={ref(c, w)}\n"
        for k in ("sw", "nw", "ne", "se"):
            s += f"diagonal[{k}][{w}]={ref(cols[k], w)}\n"
        for i, k in enumerate((12, 9, 3, 6)):
            s += f"imageup[{k}][{w}]={ref(6 + i, w)}\nimageup2[{k}][{w}]={ref(10 + i, w)}\n"
    return s + "------\n"


def pillar(kind, elev=False):
    """elev は高架の way 用（脚が 2 段下の地面まで届く。直線だけ描いた）"""
    sh = f"pillar_{kind}"
    s = f"obj=way-object\nname=ropeway_{sh}{'_elev' if elev else ''}\n{HEAD}waytype=monorail_track\nown_waytype=monorail_track\ncost=300000\nmaintenance=400\ntopspeed=999\nicon=> {sh}.0.0\ncursor={sh}.0.0,{OFF}\n"
    def put(key, c, off=OFF, word="image"):
        return f"back{word}{key}={sh}.0.{c},{off}\nfront{word}{key}={sh}.1.{c},{off}\n"
    if elev:
        return s + "".join(put(f"[{k}]", c) for k, c in dict(ns=12, n=12, s=12, ew=13, e=13, w=13).items()) + put("[-]", 12) + "------\n"
    for k, c in dict(ns=0, n=0, s=0, ew=1, e=1, w=1).items():
        s += put(f"[{k}]", c)
    s += put("[-]", 0)
    for i, k in enumerate((12, 9, 3, 6)):
        s += put(f"up[{k}]", 2 + i) + put(f"up2[{k}]", 6 + i)
    # 斜めの索はマスの中心を通らないので、支柱も索の真ん中へずらす（画面で横 32px か縦 16px）
    for k, (c, off) in dict(sw=(10, "-96,-64"), ne=(10, "-32,-64"), nw=(11, "-64,-80"), se=(11, "-64,-48")).items():
        s += put(f"[{k}]", c, off) + put(f"[{k}]", c, off, "diagonal")
    return s + "------\n"


def building(name, sheet, head, turn=0):
    """turn はシートの列をずらす数。駅舎は、本体が選ぶ向き 0 で入口が南になるように 2 ずらす"""
    s = f"obj=building\nname={name}\n{HEAD}{head}enables_pax=1\nlevel=2\nnoinfo=1\nnoconstruction=1\ndims=1,1,4\nneeds_ground=1\nicon=> {sheet}.1.0\ncursor={sheet}.1.0,{OFF}\n"
    for w in (0, 1):
        for k in range(4):
            s += f"backimage[{k}][0][0][0][0][{w}]={sheet}.{2 * w}.{(k + turn) % 4},{OFF}\nfrontimage[{k}][0][0][0][0][{w}]={sheet}.{2 * w + 1}.{(k + turn) % 4},{OFF}\n"
    return s + "------\n"


def vehicle(name, sheet, length, speed, seats, cost, run):
    s = f"obj=vehicle\nname={name}\n{HEAD}waytype=monorail_track\nengine_type=battery\nfreight=Passagiere\npayload={seats}\nspeed={speed}\npower=200\ngear=200\nweight=4\nlength={length}\ncost={cost}\nrunningcost={run}\n"
    s += "constraint[prev][0]=none\nconstraint[next][0]=none\n"
    for i, d in enumerate("n w s e nw sw se ne".split()):
        x, y = VEH[sheet].get(d, (-64, -64))
        s += f"emptyimage[{d}]={sheet}.0.{i},{x},{y}\n"
    return s + "------\n"


out = way("ropeway_cable", 0, 20000, 300) + way("ropeway_cable_elev", 1, 30000, 400) + pillar("tube") + pillar("truss") + pillar("tube", True) + pillar("truss", True)
out += building("ropeway_base", "base", "type=stop\nwaytype=monorail_track\ncost=2500000\nmaintenance=6000\n")
out += building("ropeway_summit", "summit", "type=stop\nwaytype=monorail_track\ncost=2500000\nmaintenance=6000\n")
out += building("ropeway_hall", "hall", "type=extension\ncost=1500000\nmaintenance=3000\n", 2)
out += vehicle("ropeway_tram", "tram", 8, 36, 101, 4500000, 90) + vehicle("ropeway_cabin", "cabin", 4, 20, 8, 600000, 15)
open(sys.argv[1] + "/ropeway.dat", "w", encoding="utf8").write(out)
