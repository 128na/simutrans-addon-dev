"""AMI の pak を作る（アドオンのディレクトリで `python -X utf8 pack/build.py`）。

src/ の dat から、全部入りのまとめ（dist/ami.pak）と、種類別の pak を makeobj で作る:
    dist/ami_rail.pak   線路（ami_rail_*。車庫 ami_rail_depot を含む。路面軌道・道路の車庫も同じく種類の pak に入る）
    dist/ami_tram.pak   路面軌道（ami_tram*）
    dist/ami_road.pak   道路（ami_road_*。多車線と交差点の路面表示 ami_mark_*、停車枠の停留所 ami_stop_* も入る）
    dist/ami_monorail.pak モノレール（ami_monorail*。跨座式の way・高架・トンネル、懸垂式の way・高架、電化と車庫 ami_monorail_depot）
    dist/ami_maglev.pak   リニア（ami_maglev*。超電導・常電導・チューブ式の way・高架・トンネル、ガイド・チューブと車庫 ami_maglev_depot）
    dist/ami_power.pak    高圧の送電線（ami_power_*。地上の 5 種・橋・地下・見た目だけの変電設備。#1523）
    dist/ami_canal.pak    運河（ami_canal*。景観の運河と船の車庫 ami_canal_depot、谷川の way ami_ravine_*（#1512）。水面がマスいっぱいの ami_canal は配らない。#680・#1138）
    dist/ami_narrow.pak   狭軌（ami_narrow_*。地上の 30・60、60 のトンネルと車庫 ami_narrow_depot。#370）
    dist/ami_ropeway.pak ロープウェイ（ami_ropeway_*。索・支柱・駅・駅舎・ゴンドラ。#1513）。全部入りの ami.pak には入らない
    dist/ami_guideway.pak 新交通（ami_guideway_*。#1702）。全部入りの ami.pak には入らない
    dist/ami_extra.pak  付属（壁・橋脚・歩道・歩道の柵・踏切: ami_wall_*（歩道の柵 ami_wall_sidewalk_* と柵つきの電柱を含む）・ami_tunnel_*（トンネルの内壁）・ami_pier_*・ami_sidewalk*（電柱 ami_sidewalk_pole_* を含む）・ami_crossing_*・道路の電柱 ami_road_pole_*）
    dist/ami_scenery.pak 景観（盛土の way・建物・道路標識・斜張橋に見せる way・空港の道・料金所: ami_embankment_*・ami_sign_*・ami_stayed_*・ami_taxiway_*・ami_apron*・ami_runway_*・ami_tollgate_*・大型の駐機場と格納庫 ami_air_stop_*・ami_hangar_*・空港のターミナル・待合・管制塔 ami_airport_*・ami_control_tower・ヘリポート ami_heliport*・高架下の建物 ami_viaduct_*・河原の建物 ami_riverbed_*・岩の建物 ami_rock_*・草花の植え込み ami_flowerbed_*・低木の寄せ植え ami_shrubbery_*・木立 ami_grove_*・杉林 ami_cedar_*・田んぼ ami_paddy*・畑と茶畑 ami_field_*・ami_tea_field・和風の旅館 ami_ryokan_*・社殿と手水舎 ami_shrine_*・ami_chozuya_*・寺の本堂と鐘楼 ami_temple_*・町家と門前の店 ami_machiya_*・ami_shop_*・土蔵 ami_dozo_*・漁港の荷さばき場 ami_market_*・港の小さな灯台 ami_lighthouse_*・足湯と温泉の物 ami_footbath_*・ami_onsen_*・歩行者デッキのエレベーター棟 ami_deck_elevator_*・送迎の駐車場とタクシー待機場 ami_parking_*。歩行者デッキの灯 ami_sign_deck_lamp も ami_sign_* に入る）
    dist/ami_rail_old.pak 旧描画位置（SIS に合う）の線路と、その壁・架線・橋脚（catalog.is_old。#26・ADR 0011）。全部入りの ami.pak と、上の種類別の pak には入らない
dat が 1 つも無い種類の pak は作らない。makeobj は CPU の数まで並べて流し（#961）、全部を待ってから pak の順に結果を出す。
ami.pak は makeobj で作らず、種類別の pak の物を dat の順に並べ直してまとめる（makeobj で作るのと同じバイト列になる。いちばん長い makeobj が要らない。#1278）。
ami.pak に入る dat がどれかの種類の pak から漏れるときだけ、makeobj で作る。
makeobj の出力に WARNING か ERROR があれば、その pak の出力を見せて 1 で終わる（ACCEPTANCE 1-5）。
作った後、分岐の追加画像（Y字分岐・三方分岐。絵の番号 26〜35）を継ぎ足す: src/ex_donors.dat（blender/ami_dat.py が書く提供用の物）を
work/ex/donors.pak に作り、ex_graft.py で dist/ の各 pak の対象の物（線路・路面軌道・道路の way と架線つきの壁）へ写す。提供用の物は dist/ に入らない。
pak128 の dist/ には、compat.tab と、1 クリックで置くスクリプトツール dist/tool/<名前>/（script_tools/build_tools.py。#1923）も作る。
dat は先に blender/ami_dat.py で書き出す。画像（シート）は blender/render.py で描く。
dat が今の ami_dat.py の出力と違えば、組まずに止める（blender/dat_check.py。#952。SHEET_LAYOUT=1 は render.py が書く dat なので見ない）。
環境変数 SHEET_PAK_SIZE=256 を付けると、256 の pak を src256/ の dat・シートから dist256/ に作る（#266。makeobj の大きさは pak512。
catalog.SCALED_EXCLUDED の物を除く。分岐の追加画像は、提供用の dat が指すシートが全部ある（BUILD_SKIP_MISSING で欠けていない）ときだけ継ぎ足す）。pak128 の src/・dist/ には触れない。
BUILD_SKIP_MISSING=1 を付けると、絵のシート（PNG）が無い dat を組まない（256 の PNG は生活道路だけをコミットするので、CI はこれで絵のある物だけを組む。#261）。
--stage-sheeted <フォルダ> は、絵のシートが全部ある dat とそのシートをフォルダにコピーして終わる（check.sh の 256 の dat_linter 用）。
SHEET_LAYOUT=1 を付けると、work/layout/ のシートと dat から work/layout/dist/ に作る（レイアウト検証用モード。ADR 0005）。
"""
import collections
import concurrent.futures
import glob
import os
import re
import shutil
import subprocess
import sys

import ex_graft

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # アドオンのディレクトリ
sys.path.insert(0, os.path.join(HERE, "blender"))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools", "blender"))
import catalog  # noqa: E402
import landmark_names  # noqa: E402  名所の建物の名前の対応表（#1823）
import dat_check  # noqa: E402
from donor_dat import DONOR_DAT as EX_DONORS  # noqa: E402  分岐の追加画像の提供用の dat の名前
import sheet_settings  # noqa: E402  pak の大きさ（SHEET_PAK_SIZE。既定は pak128）
import src_lock  # noqa: E402  check.sh・ami_dat.py と同時に走らないためのロック（#326）
# SHEET_LAYOUT=1 のときは、レイアウト検証用モードのシートと dat（render.py が work/layout/ に書く）から、
# work/layout/dist/ に pak を作る（ゲームで部品の配置と接合を見るため。src/・dist/ は変えない）
LAYOUT = os.environ.get("SHEET_LAYOUT") == "1"
SRC = os.path.join(HERE, "work", "layout") if LAYOUT else os.path.join(HERE, "src" + sheet_settings.SUFFIX)
DIST = os.path.join(SRC, "dist") if LAYOUT else os.path.join(HERE, "dist" + sheet_settings.SUFFIX)
PAKSET = sheet_settings.PAKSET  # セルの一辺（pak128 のゲームは 256px のセルとして切り出す = pak256。iss・blender-poc と同じ。256 の pak は pak512）

KINDS = {
    "ami_rail.pak": ("ami_rail_",),
    "ami_tram.pak": ("ami_tram",),
    "ami_road.pak": ("ami_road_", "ami_mark_", "ami_stop_"),  # 路面表示（#187）は道路と組で使うので道路に入れる
    "ami_monorail.pak": ("ami_monorail",),  # 跨座式（#113。ADR 0008）・懸垂式（#116）のモノレールと電化。車庫 ami_monorail_depot も入る
    "ami_power.pak": ("ami_power_",),  # 高圧の送電線（#1523。ADR 0055）
    "ami_canal.pak": ("ami_canal", "ami_ravine_"),  # 運河（#114。ADR 0008）。船の車庫 ami_canal_depot と谷川の way（#1512）も入る
    "ami_maglev.pak": ("ami_maglev",),  # リニア（#371。ADR 0017）。ガイドと車庫 ami_maglev_depot も入る
    "ami_narrow.pak": ("ami_narrow_",),  # 狭軌（#370）。トンネルと車庫 ami_narrow_depot も入る
    "ami_extra.pak": ("ami_wall_", "ami_tunnel_", "ami_pier_", "ami_sidewalk", "ami_crossing_"),  # 踏切（#111）は線路・道路と組で使うので付属に入れる
    "ami_scenery.pak": ("ami_embankment_", "ami_sign_", "ami_stayed_", "ami_taxiway_", "ami_apron", "ami_runway_", "ami_tollgate_",
                        "ami_air_stop_", "ami_hangar_", "ami_airport_", "ami_control_tower", "ami_ground_", "ami_fire_", "ami_heliport", "ami_viaduct_", "ami_riverbed_", "ami_rock_", "ami_deck_elevator_", "ami_parking_", "ami_flowerbed_", "ami_shrubbery_", "ami_grove_", "ami_cedar_", "ami_paddy", "ami_field_", "ami_tea_field", "ami_ryokan_", "ami_quay_", "ami_wave_", "ami_lighthouse_", "ami_fishing_", "ami_shrine_", "ami_chozuya_", "ami_temple_", "ami_machiya_", "ami_dozo_", "ami_farmhouse_", "ami_shop_", "ami_market_", "ami_footbath_", "ami_onsen_",
                        # 群の語を付けて新しく作る名所の建物（改名した物は、描く側の名前で上の頭に当たる。#1823）
                        "ami_farm_", "ami_nature_", "ami_port_", "ami_town_", "ami_flora_", "ami_plaza_", "ami_embank_", "ami_civic_"),  # 景観（ADR 0008。盛土 #123・道路標識 #122。盛土の建物 #372。斜張橋に見せる way #382。空港の道 #689・ADR 0025）
    "ami_ropeway.pak": ("ami_ropeway_",),  # 斜面を登るロープウェイ（#1513。ADR 0056）。全部入りの ami.pak に入れない（要らない人が外せる）
    "ami_guideway.pak": ("ami_guideway_",),  # 新交通（#1702・#1703）。全部入りの ami.pak に入れない（要らない人が外せる）
    "ami_rail_old.pak": (),  # 旧描画位置の線路・壁・架線・橋脚（#26。ADR 0011）。名前の頭でなく catalog.is_old で決める（belongs）
}
OLD_PAK = "ami_rail_old.pak"
SEPARATE_PAKS = (OLD_PAK, "ami_ropeway.pak", "ami_guideway.pak")  # 全部入りの ami.pak に入れない pak
UNRELEASED = ()  # 作るが、配る zip には入れない pak（release.py。そろう前の新しい pak を外すときに名前を入れる。#1702）


def belongs(pak, name):
    """物 name（dat の名前）が pak に入るか。旧描画位置の物（catalog.is_old）は ami_rail_old.pak だけに入り、全部入りの ami.pak と
    種類別の pak（名前の頭 KINDS）には入らない。pak は拡張子付き（ami.pak は全部入り）"""
    name = landmark_names.drawn_name(name)  # 名所の建物は、群の語の無い名前（dat のファイル名）で pak を決める（#1823）
    if pak == OLD_PAK:
        return catalog.is_old(name)
    if catalog.is_old(name):
        return False
    if pak == "ami.pak" and name.startswith(KINDS["ami_ropeway.pak"] + KINDS["ami_guideway.pak"]):
        return False
    if name in catalog.ROAD_POLES:  # 道路の電柱（#662）は名前の頭が道路と同じだが、歩道の電柱と同じく付属に入れる
        return pak in ("ami.pak", "ami_extra.pak")
    return pak == "ami.pak" or name.startswith(KINDS[pak])


EX_WORK = os.path.join(SRC, "dist", "ex") if LAYOUT else os.path.join(HERE, "work", "ex")


def makeobj(out, dats, dist=DIST):
    """makeobj を 1 回流し、(成否, 出す文) を返す。並べて流すので、ここでは出力せず、止まりもしない"""
    cmd = ["makeobj", PAKSET, os.path.join(dist, out)] + [os.path.basename(d) for d in dats]
    r = subprocess.run(cmd, cwd=SRC, capture_output=True, text=True, encoding="utf8", errors="replace")
    text = r.stdout + r.stderr
    bad = [l for l in text.splitlines() if "warning" in l.lower() or "error" in l.lower()]
    if r.returncode != 0 or bad:
        return False, f"{text}\n[build] {out}: makeobj が失敗か警告あり"
    return True, f"[build] {out}: {len(dats)} dat"


def makeobj_all(jobs):
    """jobs（makeobj の引数の並び）を CPU の数まで並べて流す。makeobj は作業の場所（SRC）に何も書かないので、共有してよい（#961）。
    出力は混ざらないように全部を待ってから jobs の順に出し、1 つでも失敗か警告があれば、その pak の名前を出して止まる"""
    with concurrent.futures.ThreadPoolExecutor(os.cpu_count() or 1) as pool:
        results = list(pool.map(lambda job: makeobj(*job), jobs))
    for _, text in results:
        print(text)
    failed = [job[0] for job, (ok, _) in zip(jobs, results) if not ok]
    if failed:
        sys.exit(f"[build] makeobj が失敗か警告あり: {' '.join(failed)}")


def assemble(out, parts, dats, dist=DIST):
    """dist の pak parts の物を、dats の name の順に並べ直して 1 つの pak out にまとめる。
    物の名前の集まりが dats の name= と合わなければ（欠け・重なり）止まる"""
    names = []
    for dat in dats:
        with open(dat, encoding="utf8") as f:
            names += re.findall(r"^name=(.*?)\s*$", f.read(), re.M)
    order = {name: i for i, name in enumerate(names)}
    nodes = []
    for part in parts:
        head, root = ex_graft.read_pak(os.path.join(dist, part))
        nodes += root.children
    have, want = collections.Counter(map(ex_graft.name_of, nodes)), collections.Counter(names)
    if have != want:
        sys.exit(f"[build] {out}: 種類別の pak の物が dat の name と合わない（足りない {sorted(want - have)[:10]}・余り {sorted(have - want)[:10]}）")
    root.children = sorted(nodes, key=lambda n: order[ex_graft.name_of(n)])
    ex_graft.write_pak(os.path.join(dist, out), head, root)
    print(f"[build] {out}: {len(dats)} dat（種類別の pak を並べ直してまとめた）")


def sheet_names(dat):
    """dat が指す絵のシートの名前（`<シート>.<行>.<列>` の <シート>）"""
    with open(dat, encoding="utf8") as f:
        return set(re.findall(r"=\s*>?\s*([A-Za-z0-9_\-]+)\.\d+\.\d+", f.read()))


def has_sheets(dat):
    """dat が指す絵のシート（<シート>.png）が、全部 SRC にあるか"""
    return all(os.path.exists(os.path.join(SRC, n + ".png")) for n in sheet_names(dat))


def stage_sheeted(dest):
    """絵のシートが全部ある dat と、そのシートを dest にコピーする（check.sh が 256 の dat_linter を絵のある物だけに掛けるため。#261）"""
    os.makedirs(dest, exist_ok=True)
    n = 0
    for dat in sorted(glob.glob(os.path.join(SRC, "ami_*.dat"))):
        if not has_sheets(dat):
            continue
        for src in [dat] + [os.path.join(SRC, n + ".png") for n in sheet_names(dat)]:
            shutil.copy(src, os.path.join(dest, os.path.basename(src)))
        n += 1
    print(f"[build] シートのある dat {n} 個を {dest} にコピーした")


def stop_on_stale_dat():
    """SRC の dat が今の ami_dat.py の出力と違えば、流すコマンドを出して止まる（古い dat の pak を組まない。#952）"""
    try:
        report = dat_check.stale(SRC, sheet_settings.PAK_SIZE)
    except RuntimeError as e:
        sys.exit(f"[build] {e}")
    if report:
        print("\n".join(report[:40] + ([f"（ほか {len(report) - 40} 行）"] if len(report) > 40 else [])))
        # ami_dat.py は dat を消さないので、名前を変えた・消した物の dat は手で消す
        extra = "（「あるが生成されない」の dat は、ami_dat.py では消えないので消す）" if any("生成されない" in l for l in report) else ""
        env = f"SHEET_PAK_SIZE={sheet_settings.PAK_SIZE} " if sheet_settings.SCALE != 1 else ""
        sys.exit(f"[build] {os.path.basename(SRC)}/ の dat が今の blender/ami_dat.py の出力と違う。アドオンのディレクトリで "
                 f"{env}python -X utf8 blender/ami_dat.py を流してから組む{extra}"
                 + (f"（PowerShell は $env:SHEET_PAK_SIZE=\"{sheet_settings.PAK_SIZE}\" を付ける）" if env else ""))


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "--stage-sheeted":
        stage_sheeted(sys.argv[2])
        return
    if not LAYOUT:
        stop_on_stale_dat()
    os.makedirs(DIST, exist_ok=True)
    with open(os.path.join(DIST, "compat.tab"), "w", encoding="ascii", newline="") as f:
        f.write(landmark_names.compat_tab())  # CI の成果物 ami-pak に入れる（配る zip の分は release.py が作る。#1823）
    if not LAYOUT and sheet_settings.SCALE == 1:  # スクリプトツールも成果物 ami-pak に入れる（中身は release.py --check-tools で照らす。#1923）
        subprocess.run([sys.executable, "-X", "utf8", os.path.join(HERE, "script_tools", "build_tools.py"), "--out", os.path.join(DIST, "tool")], check=True)
    dats = sorted(glob.glob(os.path.join(SRC, "ami_*.dat")))
    if os.environ.get("BUILD_SKIP_MISSING"):
        # 256 の PNG は dat と生活道路だけをコミットする（#261）ので、CI は絵のある物だけを組む。全部のシートを描いた手元では付けない
        n = len(dats)
        dats = [d for d in dats if has_sheets(d)]
        print(f"[build] BUILD_SKIP_MISSING: シートの無い {n - len(dats)} 個の dat は組まない")
    if not dats:
        sys.exit("[build] src/ に ami_*.dat が無い（先に blender/ami_dat.py）")
    stem = lambda d: os.path.splitext(os.path.basename(d))[0]
    everything = [d for d in dats if belongs("ami.pak", stem(d))]
    jobs = []
    for out in KINDS:
        part = [d for d in dats if belongs(out, stem(d))]
        if part:
            jobs.append((out, part))
    kinds = [job for job in jobs if job[0] not in SEPARATE_PAKS]
    assembled = bool(everything) and set(everything) == {d for job in kinds for d in job[1]}
    if not assembled:  # どの種類の pak にも入らない dat があるときは、ami.pak も makeobj で作る
        jobs.insert(0, ("ami.pak", everything))
    outs = ["ami.pak"] + [job[0] for job in jobs if job[0] != "ami.pak"]
    # 分岐の追加画像は線路・路面軌道・道路の物の継ぎ足し。256 の PNG をコミットしない CI（BUILD_SKIP_MISSING）は、
    # 提供用の dat が指すシートが欠けているので継ぎ足さない（全部のシートを描いた手元では継ぎ足す。#261）
    ex_ok = not os.environ.get("BUILD_SKIP_MISSING") or has_sheets(os.path.join(SRC, EX_DONORS))
    if ex_ok:
        donors_dat = os.path.join(SRC, EX_DONORS)
        if not os.path.exists(donors_dat):
            sys.exit(f"[build] {donors_dat} が無い（先に blender/ami_dat.py）")
        os.makedirs(EX_WORK, exist_ok=True)
        jobs.insert(0, ("donors.pak", [donors_dat], EX_WORK))  # 時間のかかる物から始める
    makeobj_all(jobs)
    if assembled:
        assemble("ami.pak", [job[0] for job in kinds], everything)
    if ex_ok:
        graft_ex(outs)


def graft_ex(outs):
    """分岐の追加画像を継ぎ足す。pak ごとに、名前で当たる提供用の物が全部写ったことと、継ぎ足した絵の中身（ex_graft.check_ex）を確かめる"""
    _, root = ex_graft.read_pak(os.path.join(EX_WORK, "donors.pak"))
    donors = {n: node for n, node in ex_graft.objects(root).items() if n.endswith(ex_graft.DONOR_SUFFIX)}
    for out in outs:
        path = os.path.join(DIST, out)
        done = ex_graft.graft(path, donors)
        print(f"[build] {out}: 分岐の追加画像を {len(done)} 個に継ぎ足した")
        want = [n for n in donors if belongs(out, n[:-len(ex_graft.DONOR_SUFFIX)])]
        if len(done) != len(want):
            sys.exit(f"[build] {out}: 継ぎ足す対象 {len(want)} 個のうち {len(done)} 個にしか継ぎ足せなかった")
        problems = ex_graft.check_ex(path)
        if problems:
            sys.exit(f"[build] {out}: 継ぎ足した絵がおかしい\n" + "\n".join(problems))


if __name__ == "__main__":
    with src_lock.hold("build.py"):  # check.sh・ami_dat.py と重ならないように（#326）
        main()
