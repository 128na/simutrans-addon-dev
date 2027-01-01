"""AMI の全部の物の一覧のページ（静的な HTML と絵）を、dat・シート・訳の表から作る（アドオンのディレクトリで。#1601）。

    python -X utf8 pack/lineup_page.py                 # work/lineup_page/ に index.html と img/ を作る
    python -X utf8 pack/lineup_page.py -o <フォルダ>    # 出す先を変える（CI は Pages に出すフォルダを渡す）
    python -X utf8 pack/lineup_page.py --check         # 一時のフォルダに作って確かめるだけ（check.sh）

dat の読み・種類の名前・費用・速度・pak の分け方は lineup.py（配る zip の ami_lineup.txt を作る物）を使う。物ごとの値はここに書かない。新しい dat は、手を入れずに載る。
pak の絞り込みの中身は build.py の KINDS・belongs から決め、選択肢の日本語（道路など）は release/readme.txt の「主な中身」の行から読む。
作るたびに、できた index.html を読み直して、src/ の dat の物が 1 つずつ全部あるかを確かめる（verify）。次は失敗にする:
一覧に出ない・二重に出る物、日本語か英語の名前の無い物、絵の無い（全部透明な）物、知らない obj・waytype の物。

絵は、icon= のある物はそのアイコンだけを切り出す。アイコンの無い物（ツールバーに自分の絵が出ない建物・踏切・車両）は、置いたときの絵（最初の向き・夏・踏切は開いた形）をタイルの並びに重ねて作る。
「メニュー」の欄は dat の obj・type・waytype・icon= などから決める（menu。pak128 の menuconf.tab の並び）。物ごとの表は持たない。
出すフォルダで消すのは、前に自分で作った絵（MADE に書いた名前）だけ。
色は tools/zoom_preview.py の計算（本体の処理の写し）で、昼の画面の色に直す。透明の色と半透明は、PNG の透明度にする。外の部品（CDN・フォント・解析）は使わない。
"""
import argparse
import collections
import concurrent.futures
import functools
import html
import json
import os
import re
import sys
import tempfile
import unicodedata

import numpy as np
from PIL import Image

import lineup
from build import KINDS as BUILD_KINDS, OLD_PAK, UNRELEASED, belongs
KINDS = tuple(k for k in BUILD_KINDS if k not in UNRELEASED)  # 一覧に出す pak（配らない pak は出さない。#1702）
from check_lib import CELL, DONOR_DAT, is_hidden_way

HERE = lineup.HERE
sys.path.append(os.path.join(HERE, "..", "..", "tools"))
import zoom_preview  # noqa: E402

EN_TAB = os.path.join(HERE, "release", "text", "en_ami.tab")
README = os.path.join(HERE, "release", "readme.txt")  # 「主な中身」の「ami_xxx.pak  中身：…」（か「中身（…」）の行を、pak の選択肢の日本語にする
PAK_LABELS = {OLD_PAK: "旧描画位置の線路"}  # readme.txt の「主な中身」に行の無い pak
APART = "別の zip（-old）"  # 旧描画位置の pak の物の印
TITLE = "AMI アドオン一覧"
RASTER = 128  # pak128 の 1 タイルの幅
NEVER = "2999"  # 引退しない（本体の既定の引退年）
GROUPS = {"way": "道（線路・道路など）", "bridge": "橋", "tunnel": "トンネル", "way-object": "道に重ねる物（架線・壁など）", "crossing": "踏切・平面交差",
          "building": "建物", "roadsign": "標識・信号", "vehicle": "車両", "ground_obj": "地面の置物"}  # 大きい絞り込み（dat の obj）
# dat の waytype → pak128 のツールバー（menuconf.tab）のメニューの呼び方。waytype の呼び方（lineup.WAYTYPES）とは違う
MENUS = {"track": "鉄道", "road": "道路", "tram_track": "路面軌道", "water": "船", "monorail_track": "モノレール", "maglev_track": "リニア",
         "narrowgauge_track": "ナローゲージ", "air": "航空機", "power": "特別建築物"}
NO_TOOL = "なし"
# 本体は路面軌道の way-object と標識を、線路の物として読む（way_obj_reader.cc・roadsign_reader.cc）
AS_TRACK = ("way-object", "roadsign")
# pak128 の menuconf.tab に無い組み合わせ（今の dat には無い）。足したときは、メニューがあるように出さずに止める
NOT_IN_MENU = (("bridge", "tram_track"), ("tunnel", "tram_track"), ("way-object", "power"), ("roadsign", "power"))
PUBLIC = "公共事業者だけ"
MADE = "lineup_page_files.txt"  # 出すフォルダに置く、自分が作った絵の名前の一覧。次に作るときは、ここにある名前だけを消す
SPELLINGS = (("つり橋", "吊り橋"), ("吊橋", "吊り橋"))  # 検索の書き方の違い（左を右にそろえて比べる）
DESC = re.compile(r"(?:（AMI[。]?(.*)）|\(AMI[,;.]?(.*)\))", re.S)  # 空行の後の、説明つきの印
CELL_REF = re.compile(r"^>?\s*([\w\-]+)\.(\d+)\.(\d+)\s*(?:,\s*(-?\d+)\s*,\s*(-?\d+))?")
Item = collections.namedtuple("Item", "name ja en desc desc_en group kind menu public ways speed cost upkeep intro retire pak image size icon")


# ---------------------------------------------------------------- 絵
@functools.lru_cache(maxsize=4)  # 同じシートを続けて読む物がある（踏切・盛土の建物）
def sheet(path):
    with Image.open(path) as im:
        im.load()
        return im


def cell(src, ref):
    """dat のセルの参照 → (RGBA の配列, x, y)。x, y は位置合わせ"""
    m = CELL_REF.match(ref)
    if not m:
        raise ValueError(f"セルの参照でない: {ref}")
    im = sheet(os.path.join(src, m[1] + ".png"))
    top, left = int(m[2]) * CELL, int(m[3]) * CELL
    if left + CELL > im.width or top + CELL > im.height:
        raise ValueError(f"シートの外を指している: {ref}")
    return np.array(im.crop((left, top, left + CELL, top + CELL)).convert("RGBA")), int(m[4] or 0), int(m[5] or 0)


def day(rgba):
    """シートの画素 → 昼の画面の色の RGBA。透明の色 #E7FFFF はアルファ 0、夜に光る色は昼の色、半透明はそのまま半透明"""
    color, weight = zoom_preview.screen_colors(zoom_preview.encode(rgba), 0)
    out = np.dstack([zoom_preview.to_rgb(color), (weight * 255 // 32).astype(np.uint8)])
    out[weight == 0] = 0
    return out


def layers(o):
    """アイコンの無い物の、置いたときの絵 [(セルの参照, タイルの x, y の画素)]。下から重ねる順"""
    def refs(*keys):
        return [o[k] for k in keys if o.get(k, "-") != "-"]

    if o["obj"] == "crossing":
        return [(r, 0, 0) for r in refs("openimage[ns][0]", "front_openimage[ns][0]")]
    if o["obj"] == "vehicle":
        return [(r, 0, 0) for r in refs("emptyimage[w]")]
    if o["obj"] == "ground_obj":  # 海岸の角（#2218）。絵は坂ごとなので、池のへこみの 1 つを出す
        return [(r, 0, 0) for r in refs("image[13][0]")]
    if o["obj"] == "building":
        w, h = (int(v) for v in o["dims"].split(",")[:2])
        return [(r, (x - y) * RASTER // 2, (x + y) * RASTER // 4)
                for x, y in sorted(((x, y) for y in range(h) for x in range(w)), key=lambda t: (t[0] + t[1], t[1]))
                for r in refs(*(f"{side}image[0][{y}][{x}][0][0][0]" for side in ("back", "front")))]
    raise ValueError(f"{o['name']}: icon= が無く、代わりの絵の決め方も無い（obj={o['obj']}）。lineup_page.py の layers に足す")


def picture(o, src):
    """物の絵（余白を落とした RGBA の Image）と、アイコンか"""
    icon = "icon" in o
    parts = []
    for ref, tx, ty in [(o["icon"], 0, 0)] if icon else layers(o):
        art, x, y = cell(src, ref)
        parts.append((Image.fromarray(day(art)), 0 if icon else tx + x, 0 if icon else ty + y))
    if parts:
        left, top = min(p[1] for p in parts), min(p[2] for p in parts)
        size = max(p[1] for p in parts) - left + CELL, max(p[2] for p in parts) - top + CELL
        canvas = Image.new("RGBA", size)
        for im, x, y in parts:
            canvas.alpha_composite(im, (x - left, y - top))
        box = canvas.getchannel("A").getbbox()
        if box:
            return canvas.crop(box), icon
    raise ValueError(f"{o['name']}: 絵が無いか、全部透明")


# ---------------------------------------------------------------- 物
def read_tab(path):
    """lineup.tab_texts と同じ {dat の名前: (名前, 説明)}。空行（\\n\\n）のある訳は、その前を名前にする
    （説明の中に閉じ括弧があると、tab_texts は説明の後ろを名前に残す。#1824）"""
    with open(path, encoding="utf8") as f:
        text = f.read()
    out = lineup.tab_texts(text)
    lines = text.replace("\r\n", "\n").split("\n")[1:]
    for key, value in zip(lines[::2], lines[1::2]):
        head, sep, tail = value.partition("\\n\\n")
        if sep and head.strip():
            m = DESC.fullmatch(tail.strip())
            out[key] = (lineup.MARK.sub("", head), (m[1] or m[2] or "").strip() if m else tail.strip())
    return out


def waytypes(o):
    """waytype の呼び方。踏切は 2 つ、waytype の無い建物は空"""
    ways = [o[k] for k in ("waytype", "waytype[0]", "waytype[1]") if k in o]
    for w in ways:
        if w not in lineup.WAYTYPES:
            raise ValueError(f"{o['name']}: 知らない waytype（{w}）。lineup.py の WAYTYPES に足す")
    return tuple(lineup.WAYTYPES[w] for w in ways)


def menu(o):
    """物をどのメニューから建てるか → (呼び方, 公共事業者だけが建てられるか)。本体の fill_menu（waytype ごと。way は system_type ごと）と pak128 の menuconf.tab の決まり"""
    obj, kind, wt = o["obj"], o.get("type", ""), o.get("waytype", "")
    if obj == "crossing":
        return f"{NO_TOOL}（2 つの道を交差させると付く）", False
    if obj == "building" and kind == "cur":  # 名所は地図の編集ツールからだけ（menuconf.tab の普通の会社のメニューに無い）
        return "地図の編集ツールの「ランドマーク建設ツール」", True
    if obj == "building" and kind == "harbour":
        return "船（停留所の道具）", False
    if obj == "ground_obj":  # 本体の「地面の置物」の窓（pak128 の menuconf.tab の編集ツール）
        return "地図の編集ツールの地面の置物を置く道具", False
    if wt not in MENUS:
        raise ValueError(f"{o['name']}: メニューが決まらない（waytype={wt}）。lineup_page.py の menu に足す")
    if (obj, wt) in NOT_IN_MENU:
        raise ValueError(f"{o['name']}: pak128 のメニューに無い組み合わせ（obj={obj} waytype={wt}）。lineup_page.py の menu を見直す")
    place = MENUS["track" if wt == "tram_track" and obj in AS_TRACK else wt]
    if obj == "vehicle":
        return f"{place}の車庫で買う", False
    if obj == "way" and o.get("system_type") == str(lineup.catalog.UNDERGROUND_SYSTEM_TYPE):
        return f"{NO_TOOL}（トンネルの中に敷かれる）", False
    if "icon" not in o:  # アイコンの無い道具は作られない
        return NO_TOOL, False
    if obj == "way":
        return place, False
    if obj == "way-object":
        return f"{place}（重ねる道具）", False
    if obj == "bridge":
        return f"{place}（橋）", False
    if obj == "tunnel":
        return f"{place}（トンネル）", False
    if obj == "roadsign":
        signal = any(o.get(k) == "1" for k in ("is_signal", "is_presignal", "is_longblocksignal"))
        return f"{place}（{'信号' if signal else '標識'}の道具）", False
    if obj == "building" and kind == "depot":
        return f"{place}（車庫の道具）", False
    if obj == "building" and kind in ("stop", "extension"):
        return f"{place}（駅・停留所の道具）", False
    raise ValueError(f"{o['name']}: メニューが決まらない（obj={obj} type={kind}）。lineup_page.py の menu に足す")


def make_item(o, pak, ja, en, src, img_dir):
    """物 1 つの絵を書き、Item を返す。駄目な物は、その説明の文を返す（別のプロセスで流すので、例外にしない）"""
    try:
        return _make_item(o, pak, ja, en, src, img_dir)
    except ValueError as err:
        return str(err) if o["name"] in str(err) else f"{o['name']}: {err}"
    except (OSError, KeyError) as err:
        return f"{o['name']}: {type(err).__name__}: {err}"


def _make_item(o, pak, ja, en, src, img_dir):
    name = o["name"]
    if o.get("obj") not in GROUPS:
        raise ValueError(f"{name}: 知らない obj（{o.get('obj')}）。lineup_page.py の GROUPS に足す")
    for lang, tab in (("ja", ja), ("en", en)):
        if not tab.get(name, ("", ""))[0].strip():
            raise ValueError(f"{name}: release/text/{lang}_ami.tab に名前が無い")
    _, ja_name, kind, speed, cost, upkeep, intro = lineup.row(o, {name: ja[name][0]})
    ways = waytypes(o)  # 知らない waytype は、メニューより先にここで止める
    place, public = menu(o)
    im, icon = picture(o, src)
    im.save(os.path.join(img_dir, name + ".png"), optimize=True)
    return Item(name, ja_name, en[name][0], ja[name][1], en[name][1], o["obj"], kind, place, public, ways, speed, cost, upkeep, intro, o.get("retire_year", ""),
                pak, f"img/{name}.png", im.size, icon)


def collect(src, ja, en, img_dir):
    """全部の物（種類別の pak の順）。直す物を 1 回で分かるように、駄目な物を全部集めてから止まる"""
    todo = [(o, pak, {n: ja[n] for n in [o["name"]] if n in ja}, {n: en[n] for n in [o["name"]] if n in en}, src, img_dir)
            for pak in KINDS for o in lineup.pak_objs(pak[:-4], src)]
    jobs = min(os.cpu_count() or 1, 4)
    if jobs > 1 and len(todo) > 50:  # シートの PNG を解くのに時間がかかるので並べる
        with concurrent.futures.ProcessPoolExecutor(jobs) as pool:
            done = list(pool.map(make_item, *zip(*todo), chunksize=8))
    else:
        done = [make_item(*t) for t in todo]
    errors = [d for d in done if isinstance(d, str)]
    if errors:
        raise ValueError("\n  ".join(errors))
    return done


# ---------------------------------------------------------------- ページ
CSS = """
:root{color-scheme:light dark;--bg:#f6f7f5;--card:#fff;--fg:#1d2420;--sub:#5a655e;--line:#d5dbd6;--accent:#1d6b4a}
@media(prefers-color-scheme:dark){:root{--bg:#171b19;--card:#202623;--fg:#e8ece9;--sub:#a5b0a9;--line:#38413c;--accent:#7fcfa9}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.55 system-ui,"Hiragino Sans","Noto Sans JP","Yu Gothic UI",sans-serif}
header,main,footer{max-width:1360px;margin:auto;padding:16px}
h1{font-size:1.5rem;margin:0 0 4px}
p{margin:4px 0;color:var(--sub);max-width:75ch}
form{position:sticky;top:0;z-index:1;background:var(--bg);border-bottom:1px solid var(--line)}
form>div{max-width:1360px;margin:auto;padding:10px 16px;display:flex;flex-wrap:wrap;gap:8px;align-items:center}
input,select,button{font:inherit;color:inherit;background:var(--card);border:1px solid var(--line);border-radius:6px;padding:7px 10px;min-width:0}
input{flex:2 1 220px}select{flex:1 1 150px;max-width:300px}select[name=pak]{flex-basis:300px}
:focus-visible{outline:2px solid var(--accent);outline-offset:1px}
output{font-variant-numeric:tabular-nums;color:var(--sub);white-space:nowrap}
table{width:100%;border-collapse:collapse;background:var(--card)}
th,td{padding:8px 10px;border-bottom:1px solid var(--line);text-align:left;vertical-align:middle}
th{font-size:.85rem;color:var(--sub);white-space:nowrap}
.n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
.pic{width:112px;text-align:center}
.pic img{image-rendering:pixelated;vertical-align:middle}
.pic img.art{width:auto;height:auto;max-width:96px;max-height:96px;image-rendering:auto}
.ja{font-weight:600}
.en,code,.desc{display:block;font-size:.85rem;color:var(--sub);overflow-wrap:anywhere}
.desc{color:var(--fg)}
tr{scroll-margin-top:var(--bar,0px)}
tr:target{outline:2px solid var(--accent);outline-offset:-2px}
.kind,.menu{min-width:8em}
.mark{display:inline-block;font-size:.75rem;border:1px solid var(--accent);color:var(--accent);border-radius:4px;padding:0 6px;white-space:nowrap}
[hidden]{display:none!important}
#none{padding:32px 16px;text-align:center}
@media(max-width:820px){
form{position:static}
input,select,select[name=pak]{flex:1 1 100%;max-width:none}
table,tbody{display:block;background:none}
thead{display:none}
tr{display:grid;grid-template-columns:104px 1fr 1fr;gap:2px 12px;background:var(--card);border:1px solid var(--line);border-radius:8px;padding:12px;margin-bottom:10px}
td{border:0;padding:0;min-width:0}
td.kind,td.menu{min-width:0}
td[data-l=pak]{grid-column:2/-1}
td.pic{width:auto;grid-row:1/span 9;align-self:start}
td.name{grid-column:2/-1;margin-bottom:4px}
td[data-l]{text-align:left;white-space:normal;font-size:.9rem;overflow-wrap:anywhere}
td[data-l]::before{content:attr(data-l);display:block;font-size:.75rem;color:var(--sub)}
}
"""
# 検索は、全角と半角・大文字と小文字を分けずに、空白で区切った語を全部含む物を出す。絞り込みは URL の # の後ろではなく ? に残す（物への # のリンクと分ける）
JS = """
const f=document.forms[0],rows=[...document.querySelectorAll('tbody tr')],norm=s=>SPELLINGS.reduce((t,[a,b])=>t.replaceAll(a,b),s.normalize('NFKC').toLowerCase());
const keys=['q','group','kind','way','pak'];
const opts=[...f.kind.options];
function apply(save){
  const g=f.group.value;
  const chosen=f.kind.value;
  f.kind.replaceChildren(...opts.filter(o=>!o.value||!g||o.dataset.g.split(' ').includes(g)));
  f.kind.value=[...f.kind.options].some(o=>o.value===chosen)?chosen:'';
  const words=norm(f.q.value).split(/\\s+/).filter(Boolean),k=f.kind.value,w=f.way.value,p=f.pak.value;
  let n=0;
  for(const r of rows){
    const d=r.dataset,ok=(!g||d.g===g)&&(!k||d.k===k)&&(!w||d.w.split(' ').includes(w))&&(!p||d.p===p)&&words.every(x=>d.s.includes(x));
    r.hidden=!ok;n+=ok;
  }
  document.querySelector('output').textContent=n+' / '+rows.length+' 個';
  document.getElementById('none').hidden=n>0;
  if(save){
    const u=new URLSearchParams();
    for(const x of keys)if(f[x].value)u.set(x,f[x].value);
    history.replaceState(null,'',location.pathname+(u.size?'?'+u:''));
  }
}
const u=new URLSearchParams(location.search);
for(const x of keys)if(u.has(x)){f[x].value=u.get(x);if(f[x].selectedIndex<0)f[x].value='';}
f.addEventListener('input',()=>apply(true));
f.addEventListener('submit',e=>e.preventDefault());
f.addEventListener('reset',()=>setTimeout(()=>apply(true)));
f.hidden=false;
apply(false);
// パソコンの幅では検索欄が上に残るので、#名前 で開いた行がその下に来るように、欄の高さだけ余白を取る
function bar(){
  const sticky=getComputedStyle(f).position==='sticky';
  document.documentElement.style.setProperty('--bar',(sticky?f.offsetHeight:0)+'px');
}
function show(){
  bar();
  const r=location.hash&&document.getElementById(decodeURIComponent(location.hash.slice(1)));
  if(r)r.scrollIntoView();
}
addEventListener('resize',bar);
addEventListener('load',show);
show();
"""


def norm(s):
    s = unicodedata.normalize("NFKC", s).lower()
    for old, new in SPELLINGS:
        s = s.replace(old, new)
    return s


def pak_labels(path=README):
    """pak の名前 → 日本語の中身"""
    with open(path, encoding="utf8") as f:
        found = dict(re.findall(r"^[ \t]+(ami_\w+\.pak)[ \t]+([^：（\n]+)[：（]", f.read(), re.M))
    return {**found, **PAK_LABELS}


def tr(i):
    e = html.escape
    w, h = (i.size[0] * 2, i.size[1] * 2) if i.icon else i.size  # アイコンは 2 倍に拡大する
    data = {"g": i.group, "k": i.kind, "w": " ".join(i.ways), "p": i.pak, "s": norm(" ".join((i.ja, i.en, i.name, i.kind, i.menu, PUBLIC if i.public else "", i.desc, i.desc_en)))}
    desc = f'<span class="desc">{e(i.desc)}</span>' if i.desc else ""
    en = i.en + (f" ({i.desc_en})" if i.desc_en else "")
    cells = [f'<td class="pic"><img src="{e(i.image)}" width="{w}" height="{h}" alt="" loading="lazy"{"" if i.icon else " class=art"}></td>',
             f'<td class="name"><span class="ja">{e(i.ja)}</span>{desc}<span class="en" lang="en">{e(en)}</span><code>{e(i.name)}</code></td>']
    for label, value, cls in (
        ("種類", i.kind, "kind"), ("メニュー", i.menu, "menu"), ("waytype", "×".join(i.ways), ""),
        ("登場", i.intro + " 年" if i.intro else "", "n"), ("引退", "なし" if i.retire == NEVER else i.retire + " 年" if i.retire else "", "n"),
        ("購入費", i.cost and i.cost + " cr", "n"), ("維持費", i.upkeep and i.upkeep + " cr/月", "n"), ("最高速度", i.speed and i.speed + " km/h", "n"), ("pak", i.pak, ""),
    ):
        note = PUBLIC if i.public and label == "メニュー" else APART if i.pak == OLD_PAK and label == "pak" else ""
        mark = f' <span class="mark">{note}</span>' if note else ""
        cells.append(f'<td data-l="{label}"{f" class={cls}" if cls else ""}>{e(value) if value else "—"}{mark}</td>')
    return f'<tr id="{e(i.name)}" ' + " ".join(f'data-{k}="{e(v)}"' for k, v in data.items()) + ">" + "".join(cells) + "</tr>"


def render(items, labels):
    e = html.escape
    groups = collections.Counter(i.group for i in items)
    kinds, kind_groups = collections.Counter(i.kind for i in items), {}
    for i in items:
        kind_groups.setdefault(i.kind, set()).add(i.group)
    ways = collections.Counter(w for i in items for w in set(i.ways))
    group_opts = "".join(f'<option value="{g}">{e(label)}（{groups[g]}）</option>' for g, label in GROUPS.items() if groups[g])
    kind_opts = "".join(f'<option value="{e(k)}" data-g="{" ".join(sorted(kind_groups[k]))}">{e(k)}（{kinds[k]}）</option>' for k in sorted(kinds))
    way_opts = "".join(f'<option value="{w}">{w}（{ways[w]}）</option>' for w in lineup.WAYTYPES.values() if ways[w])
    paks = collections.Counter(i.pak for i in items)
    for p in paks:
        if p not in labels:
            raise ValueError(f"{p}: release/readme.txt の「主な中身」に行が無い（pak の絞り込みの日本語にする）")
    pak_opts = "".join(f'<option value="{p}">{p}：{e(labels[p])}（{paks[p]}）</option>' for p in KINDS if paks[p])
    head = "".join(f"<th{c}>{t}</th>" for t, c in (("絵", ""), ("名前", ""), ("種類", ""), ("メニュー", ""), ("waytype", ""), ("登場", " class=n"), ("引退", " class=n"),
                                                   ("購入費", " class=n"), ("維持費", " class=n"), ("最高速度", " class=n"), ("pak", "")))
    return f"""<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{TITLE}</title><link rel="icon" href="data:,"><style>{CSS}</style></head><body>
<header><h1>{TITLE}</h1>
<p>Simutrans（pak128）用のインフラアドオン集 AMI（AI Marunage Infrastructure）の全部の物、{len(items)} 個です。開発中の最新の定義（dat）から自動で作っているので、配布中の版にまだ無い物も載ります。</p>
<p><a href="gallery/">景観の見本（スクリーンショット集）</a></p>
</header>
<form hidden><div><input type="search" name="q" placeholder="名前で検索（例: 高架 スラブ）" aria-label="名前で検索">
<select name="group" aria-label="大きい種類"><option value="">すべての大きい種類</option>{group_opts}</select>
<select name="kind" aria-label="種類"><option value="">すべての種類</option>{kind_opts}</select>
<select name="way" aria-label="waytype"><option value="">すべての waytype</option>{way_opts}</select>
<select name="pak" aria-label="pak ファイル"><option value="">すべての pak</option>{pak_opts}</select>
<button type="reset">解除</button><output></output></div></form>
<main><table><thead><tr>{head}</tr></thead><tbody>
{chr(10).join(map(tr, items))}
</tbody></table><p id="none" hidden>当てはまる物がありません。</p></main>
<footer><p>waytype は、ゲームがどの道として扱うかです（歩道は船の道として作っているので「運河」になります）。踏切の最高速度は、waytype と同じ順です。「—」は、値が無いか、遊ぶときに意味を持たない値です。ロープウェイの車両は維持費の欄が「—」ですが、走行費は 1 km ごとに掛かります。</p>
<p>メニューは、pak128 のツールバーでの場所です（pak128.Japan などでは違ったり、出なかったりする物があります）。「{PUBLIC}」の物は、公共事業者のプレイヤーに切り替えて建てます。「{NO_TOOL}」の物は、道具がありません。</p>
<p>配布の zip には、種類ごとの pak が入っています。旧描画位置の {OLD_PAK} だけは -old の zip です。</p>
<p>種類に「（旧位置）」が付く物は、SIS など古いアドオンの線路につなぐための、レールを地面の高さに描く版です（配布は別の zip。今の版の線路とつなぐと、レールが数 px ずれて見えます）。</p>
<p>絵はツールバーのアイコンです。アイコンの無い建物・踏切・車両は、置いたときの絵を縮めて出しています（線路どうしの平面交差は、線路の上に重なる部分だけの絵です）。色は昼の画面の色です。</p>
<p>AMI は CC BY 4.0 で配布しています。</p></footer>
<script>const SPELLINGS={json.dumps(SPELLINGS, ensure_ascii=False)};{JS}</script></body></html>
"""


# ---------------------------------------------------------------- 確かめ
def dat_names(src):
    """src の dat の name= を全部（提供用の dat と、道具に出ない物〔check_lib.is_hidden_way〕を除く）。lineup.py の読みと pak の分け方を通さずに行を見るので、そこで落ちた物も分かる"""
    names = []
    for fname in sorted(os.listdir(src)):
        if fname.endswith(".dat") and fname != DONOR_DAT:
            with open(os.path.join(src, fname), encoding="utf8") as f:
                blocks = re.split(r"^---.*$", f.read(), flags=re.M)
            found, hidden = [], False
            for block in blocks:
                keys = {k.strip().lower(): v.strip() for k, v in (line.split("=", 1) for line in block.splitlines()
                                                                 if "=" in line and not line.lstrip().startswith("#"))}
                if is_hidden_way(keys):
                    hidden = True
                elif "name" in keys:
                    found.append(keys["name"])
            if not (found or hidden):
                found = [f"{fname}（name= が無い）"]
            names += found
    return names


def verify(src, out):
    """できたページの行と絵が、dat の物と 1 対 1 か。合わない物の説明を返す"""
    with open(os.path.join(out, "index.html"), encoding="utf8") as f:
        page = f.read()
    shown = [html.unescape(n) for n in re.findall(r'<tr id="([^"]*)"', page)]
    want = [n for n in dat_names(src) if not any(belongs(p, n) for p in UNRELEASED)]  # 配らない pak の物は一覧に出さない（#1702）
    errors = [f"{n}: dat にあるが、一覧に出ない" for n in sorted(set(want) - set(shown))]
    errors += [f"{n}: 一覧にあるが、dat に無い" for n in sorted(set(shown) - set(want))]
    errors += [f"{n}: 一覧に {c} 回出る" for n, c in sorted(collections.Counter(shown).items()) if c > 1]
    errors += [f"{s}: 絵のファイルが無い" for s in re.findall(r'<img src="([^"]*)"', page) if not os.path.isfile(os.path.join(out, s))]
    return errors if want else ["dat の物が 1 つも無い"]


def remove_made(out, names):
    """前に作った絵（MADE にある名前）を消してから、これから作る names を MADE に書く。ほかのファイルには触らない。
    先に書くので、途中で失敗しても、次に作るときに消せる"""
    listing = os.path.join(out, MADE)
    if os.path.isfile(listing):
        with open(listing, encoding="utf8") as f:
            for fname in f.read().splitlines():
                path = os.path.join(out, "img", fname)
                if re.fullmatch(r"[\w\-]+\.png", fname) and os.path.isfile(path):
                    os.remove(path)
    with open(listing, "w", encoding="utf8", newline="\n") as f:
        f.writelines(f"{n}\n" for n in names)


def build(out, src=lineup.SRC, ja_tab=lineup.JA_TAB, en_tab=EN_TAB, readme=README):
    """out に index.html と img/ を作って確かめる。前に作った絵は消す（無くなった物の絵を残さない）"""
    img_dir = os.path.join(out, "img")
    os.makedirs(img_dir, exist_ok=True)
    remove_made(out, [o["name"] + ".png" for pak in KINDS for o in lineup.pak_objs(pak[:-4], src)])
    items = collect(src, read_tab(ja_tab), read_tab(en_tab), img_dir)
    with open(os.path.join(out, "index.html"), "w", encoding="utf8", newline="\n") as f:
        f.write(render(items, pak_labels(readme)))
    errors = verify(src, out)
    if errors:
        raise ValueError("\n  ".join(errors))
    return items


def summary(items):
    groups = collections.Counter(i.group for i in items)
    return f"{len(items)} 個（" + "、".join(f"{label} {groups[g]}" for g, label in GROUPS.items() if groups[g]) + \
        f"）。アイコン {sum(i.icon for i in items)}、置いたときの絵 {sum(not i.icon for i in items)}"


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("-o", "--output", default=os.path.join(HERE, "work", "lineup_page"), help="出すフォルダ")
    ap.add_argument("--check", action="store_true", help="一時のフォルダに作って確かめるだけ（何も残さない）")
    a = ap.parse_args()
    try:
        if a.check:
            with tempfile.TemporaryDirectory() as d:
                print(f"[lineup_page] ok {summary(build(d))}")
        else:
            print(f"[lineup_page] {summary(build(a.output))} → {os.path.join(a.output, 'index.html')}")
    except ValueError as err:
        sys.exit(f"[lineup_page] 失敗:\n  {err}")


if __name__ == "__main__":
    main()
