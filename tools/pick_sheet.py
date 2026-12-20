"""精細化のラウンドで、観点ごとの案を選ぶ画面（画像を埋め込んだ 1 ファイルの HTML）を作る。

使い方: python -X utf8 tools/pick_sheet.py 入力.json 出力.html [--max-mb 8]

入力の JSON の形と、大きいときの分け方は tools/README.md の「部品ごとに選ぶ画面」。画像のパスは JSON のある場所から。
"""
import argparse
import base64
import io
import json
import re
import sys
from pathlib import Path

from PIL import Image, ImageChops

BASE_ID = "0"  # 土台のまま。案の id には使えない
DEFAULT_SCALE = 4
DEFAULT_MAX_MB = 8


class InputError(Exception):
    pass


def check_id(value, what):
    if not isinstance(value, str) or not value or re.search(r"[\s,=]", value):
        raise InputError(f"{what} の id は空白・「,」・「=」を含まない文字列にする: {value!r}")
    return value


def unique(ids, what):
    if len(ids) != len(set(ids)):
        raise InputError(f"{what} の id が重なっている: {ids}")


def check_scale(value, what):
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise InputError(f"{what} の scale は 1 以上の整数にする: {value!r}")


def parse_color(text):
    m = re.fullmatch(r"#([0-9a-fA-F]{6})", text or "")
    if not m:
        raise InputError(f"色は #rrggbb で書く: {text!r}")
    return tuple(int(m.group(1)[i:i + 2], 16) for i in (0, 2, 4))


def encode_image(spec, root, key_color):
    """画像の指定（パスか {path, crop}）を、切り抜いた PNG の data URI と大きさにする。"""
    if isinstance(spec, str):
        spec = {"path": spec}
    path = root / spec["path"]
    if not path.is_file():
        raise InputError(f"画像が無い: {path}")
    with Image.open(path) as im:
        im = im.convert("RGBA")
    if "crop" in spec:
        x, y, w, h = spec["crop"]
        if x < 0 or y < 0 or w <= 0 or h <= 0 or x + w > im.width or y + h > im.height:
            raise InputError(f"切り抜き {spec['crop']} が画像 {im.width}x{im.height} をはみ出す: {path}")
        im = im.crop((x, y, x + w, y + h))
    if key_color:
        r, g, b = ImageChops.difference(im.convert("RGB"), Image.new("RGB", im.size, key_color)).split()
        same = ImageChops.lighter(ImageChops.lighter(r, g), b).point(lambda v: 255 if v == 0 else 0)
        im.paste((0, 0, 0, 0), mask=same)
    buf = io.BytesIO()
    im.save(buf, "PNG", optimize=True)
    uri = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")
    return {"src": uri, "w": im.width, "h": im.height}


class Loader:
    def __init__(self, data, root):
        self.root = root
        self.key_color = parse_color(data["transparent"]) if data.get("transparent") else None
        self.axes = data.get("axes", [])
        unique([check_id(a["id"], "axes") for a in self.axes], "axes")
        check_scale(data.get("scale", DEFAULT_SCALE), "全体")
        keys = [""]
        for axis in self.axes:
            if not axis.get("label") or not axis.get("values"):
                raise InputError(f"axes {axis['id']} には label と 1 つ以上の values が要る")
            for v in axis["values"]:
                if not v.get("label"):
                    raise InputError(f"axes {axis['id']} の値には label が要る: {v!r}")
                if "scale" in v:
                    check_scale(v["scale"], f"axes {axis['id']} の値 {v['id']}")
            values = [check_id(v["id"], f"axes {axis['id']}") for v in axis["values"]]
            if any("/" in v or v == "path" for v in values):
                raise InputError(f"axes の値の id に「/」と「path」は使えない: {values}")
            unique(values, f"axes {axis['id']}")
            keys = [f"{k}/{v}" if k else v for k in keys for v in values]
        self.keys = keys
        self.cache = {}
        self.missing = 0

    def images(self, spec, where):
        """images の指定を {種類のキー: 画像} にする。指定が 1 つなら全部の種類で同じ画像を使う。"""
        if spec is None:
            return {}
        if isinstance(spec, str) or "path" in spec:
            spec = {k: spec for k in self.keys}
        unknown = sorted(set(spec) - set(self.keys))
        if unknown:
            raise InputError(f"{where}: axes に無い種類のキー {unknown}（使えるのは {self.keys}）")
        self.missing += len(self.keys) - len(spec)
        out = {}
        for key, one in spec.items():
            memo = json.dumps(one, sort_keys=True)
            if memo not in self.cache:
                self.cache[memo] = encode_image(one, self.root, self.key_color)
            out[key] = self.cache[memo]
        return out


def load_tree(tree):
    """意味の木を {label, note, children} の一覧にする。節は文字列（葉）か {label, note?, children?}。"""
    if not tree:
        return []
    if isinstance(tree, str):
        raise InputError('tree は文字列でなく入れ子のデータで書く: {"label": "線路", "children": [{"label": "道床", "children": ["砕石"]}]}')

    def node(n):
        if isinstance(n, str):
            n = {"label": n}
        if not isinstance(n, dict) or not isinstance(n.get("label"), str) or not n["label"]:
            raise InputError(f"tree の節は文字列か、label を持つオブジェクトにする: {n!r}")
        unknown = sorted(set(n) - {"label", "note", "children"})
        if unknown:
            raise InputError(f"tree の節に知らないキー {unknown}（使えるのは label・note・children）: {n['label']}")
        children = n.get("children", [])
        note = n.get("note", "")
        if not isinstance(children, list) or not isinstance(note, str):
            raise InputError(f"tree の children は一覧、note は文字列にする: {n['label']}")
        return {"label": n["label"], "note": note, "children": [node(c) for c in children]}

    return [node(n) for n in (tree if isinstance(tree, list) else [tree])]


def load_items(data, loader):
    """入力を、画面の行（観点。select なら候補）の一覧にする。"""
    if data.get("mode", "pick") == "select":
        items = []
        for c in data["candidates"]:
            items.append({
                "id": check_id(c["id"], "candidates"), "label": c["label"], "note": c.get("note", ""),
                "recommend": bool(c.get("recommend")), "excluded": c.get("excluded", ""),
                "images": loader.images(c.get("images"), f"candidates {c['id']}"),
            })
        unique([i["id"] for i in items], "candidates")
        return items
    items = []
    for a in data["aspects"]:
        aid = check_id(a["id"], "aspects")
        options = [{"id": BASE_ID, "label": "土台（変えない）", "note": "",
                    "images": loader.images(a["base"], f"{aid} の base")}]
        for o in a["options"]:
            oid = check_id(o["id"], f"{aid} の options")
            if oid == BASE_ID:
                raise InputError(f"{aid}: 案の id の「{BASE_ID}」は土台のためのもの")
            options.append({"id": oid, "label": o.get("label", oid), "note": o.get("note", ""),
                            "images": loader.images(o["images"], f"{aid} の案 {oid}")})
        unique([o["id"] for o in options], f"{aid} の options")
        recommend = a.get("recommend")
        if recommend is not None and recommend not in [o["id"] for o in options]:
            raise InputError(f"{aid}: おすすめ {recommend!r} が案に無い")
        items.append({"id": aid, "label": a.get("label", aid), "note": a.get("note", ""),
                      "recommend": recommend, "why": a.get("why", ""), "options": options})
    unique([i["id"] for i in items], "aspects")
    return items


def render(data, items, part, parts):
    """1 ファイル分の HTML。画像は 1 回だけ持ち、行からは番号で引く。"""
    images = []
    index = {}

    def ref(table):
        out = {}
        for key, img in table.items():
            if img["src"] not in index:
                index[img["src"]] = len(images)
                images.append(img)
            out[key] = index[img["src"]]
        return out

    packed = []
    for item in items:
        item = dict(item)
        if "options" in item:
            item["options"] = [dict(o, images=ref(o["images"])) for o in item["options"]]
        else:
            item["images"] = ref(item["images"])
        packed.append(item)
    payload = {
        "title": data.get("title", "部品ごとに選ぶ"), "mode": data.get("mode", "pick"),
        "notes": data.get("notes", ""), "tree": load_tree(data.get("tree")),
        "scale": data.get("scale", DEFAULT_SCALE), "background": data.get("background", "#808080"),
        "axes": data.get("axes", []), "items": packed, "images": images, "part": part, "parts": parts,
    }
    # </script> で閉じないように「<」を逃がす
    text = json.dumps(payload, ensure_ascii=False).replace("<", "\\u003c")
    title = payload["title"].replace("&", "&amp;").replace("<", "&lt;")
    return TEMPLATE.replace("__TITLE__", title).replace("__DATA__", text)


def build(data, root, max_bytes):
    """HTML の一覧を返す。max_bytes を超えるときは、行の単位で分ける。"""
    if not isinstance(data, dict):
        raise InputError("入力の一番外はオブジェクト（{…}）にする")
    if not isinstance(data.get("title", ""), str):
        raise InputError("title は文字列にする")
    if data.get("mode", "pick") not in ("pick", "select"):
        raise InputError(f"mode は pick か select: {data.get('mode')!r}")
    loader = Loader(data, root)
    items = load_items(data, loader)
    if not items:
        raise InputError("aspects（select は candidates）が 1 つも無い")
    if loader.missing:
        print(f"[pick_sheet] 種類ごとの画像の欠け: {loader.missing}（画面では「この種類の絵なし」）")

    def size(group):
        return len(render(data, group, 1, 1).encode("utf-8"))

    groups = [[]]
    for item in items:
        if groups[-1] and size(groups[-1] + [item]) > max_bytes:
            groups.append([])
        groups[-1].append(item)
        if size(groups[-1]) > max_bytes:
            raise InputError(f"「{item['label']}」1 行だけで上限 {max_bytes} バイトを超える。crop で小さく切り出すか --max-mb を上げる")
    return [render(data, g, i + 1, len(groups)) for i, g in enumerate(groups)]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("input", type=Path)
    ap.add_argument("output", type=Path)
    ap.add_argument("--max-mb", type=float, default=DEFAULT_MAX_MB, help="1 ファイルの上限（MiB）。超えたら分ける")
    args = ap.parse_args(argv)
    try:
        data = json.loads(args.input.read_text(encoding="utf-8-sig"))
        pages = build(data, args.input.resolve().parent, int(args.max_mb * 1024 * 1024))
    except (InputError, KeyError, TypeError, AttributeError, ValueError, OSError) as e:
        what = f"入力にキー {e} が無い" if isinstance(e, KeyError) else str(e)
        print(f"[pick_sheet] {what}", file=sys.stderr)
        return 2
    args.output.parent.mkdir(parents=True, exist_ok=True)
    for i, page in enumerate(pages, 1):
        out = args.output if len(pages) == 1 else args.output.with_name(f"{args.output.stem}-{i}{args.output.suffix}")
        out.write_text(page, encoding="utf-8", newline="\n")
        print(f"[pick_sheet] {out.resolve()} {out.stat().st_size} バイト")
    return 0


TEMPLATE = r"""<!DOCTYPE html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
<style>
body { margin: 0; padding: 12px; font-family: sans-serif; background: #1e1e1e; color: #eee; }
h1 { font-size: 18px; margin: 0 0 8px; }
p.notes { white-space: pre-wrap; color: #ccc; }
ul.tree { background: #2a2a2a; color: #ccc; padding: 8px; margin: 0 0 12px; font-size: 14px; line-height: 1.6em; }
ul.tree, ul.tree ul { list-style: none; }
ul.tree ul { margin: 0; padding: 0 0 0 0.6em; }
ul.tree li li { position: relative; padding-left: 1.4em; }
ul.tree li li::before { content: ""; position: absolute; left: 0; top: 0; bottom: 0; border-left: 1px solid #888; }
ul.tree li li:last-child::before { bottom: auto; height: 0.8em; }
ul.tree li li::after { content: ""; position: absolute; left: 0; top: 0.8em; width: 1.1em; border-top: 1px solid #888; }
ul.tree small { color: #999; margin-left: 0.8em; }
.bar { position: sticky; top: 0; z-index: 2; background: #1e1e1e; padding: 6px 0; border-bottom: 1px solid #555; }
.bar label, .bar .axis { margin-right: 12px; font-size: 13px; }
button, select { font: inherit; background: #333; color: #eee; border: 1px solid #777; border-radius: 4px; padding: 2px 8px; cursor: pointer; }
button.on { background: #2b6cb0; border-color: #90cdf4; }
.out { display: flex; gap: 8px; margin-top: 6px; }
.out textarea { flex: 1; height: 1.6em; font: 14px monospace; background: #111; color: #9f9; border: 1px solid #555; resize: vertical; }
.pending { font-size: 12px; color: #fbd38d; min-height: 1em; }
.scroll { overflow: auto; }
table { border-collapse: separate; border-spacing: 6px; }
th { text-align: left; vertical-align: top; font-weight: normal; }
th.row { min-width: 10em; max-width: 18em; position: sticky; left: 0; background: #1e1e1e; }
th b { display: block; }
th small, td small, .why { display: block; font-size: 12px; color: #bbb; }
td { vertical-align: top; }
.cell { display: block; text-align: left; padding: 4px; border: 3px solid #444; border-radius: 6px; background: #2a2a2a; }
.cell.picked { border-color: #48bb78; background: #22402c; }
.cell .name { display: block; font-size: 13px; margin-bottom: 2px; }
.badge { background: #d69e2e; color: #111; border-radius: 3px; padding: 0 4px; font-size: 11px; margin-left: 4px; }
.pic { display: inline-block; line-height: 0; }
.pic img { image-rendering: pixelated; }
.none { display: inline-block; font-size: 12px; color: #999; padding: 12px; }
.excluded th b { color: #aaa; }
</style>
</head>
<body>
<h1 id="title"></h1>
<p class="notes" id="notes"></p>
<ul class="tree" id="tree" hidden></ul>
<div class="bar">
  <div id="controls"></div>
  <div class="out"><textarea id="result" readonly aria-label="選んだ組"></textarea><button id="copy">写す</button></div>
  <div class="pending" id="pending"></div>
</div>
<div class="scroll"><table id="table"></table></div>
<script>
"use strict";
const DATA = __DATA__;
const select = DATA.mode === "select";
const picked = {};                       // pick: 観点の id → 案の id
const checked = new Set();               // select: 候補の id
const view = DATA.axes.map(a => a.values[0].id);
let scale = 0;                           // 0 = 入力の指定どおり
const pictures = [];                     // {box, img, table}

function el(tag, attrs, ...children) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) node[k] = v;
  node.append(...children.filter(c => c !== null));
  return node;
}

function currentScale() {
  if (scale) return scale;
  let s = DATA.scale;
  DATA.axes.forEach((a, i) => { const v = a.values.find(v => v.id === view[i]); if (v.scale) s = v.scale; });
  return s;
}

function currentBackground() {
  let c = DATA.background;
  DATA.axes.forEach((a, i) => { const v = a.values.find(v => v.id === view[i]); if (v.background) c = v.background; });
  return c;
}

// 画像の 1 画素が画面の整数個の画素になるように、表示の拡大率（devicePixelRatio）で割る
function redraw() {
  const key = view.join("/");
  const k = currentScale() / (window.devicePixelRatio || 1);
  for (const p of pictures) {
    const n = p.table[key];
    p.box.replaceChildren();
    p.box.style.background = "";
    if (n === undefined) {
      if (Object.keys(p.table).length) p.box.append(el("span", {className: "none", textContent: "この種類の絵なし"}));
      continue;
    }
    const info = DATA.images[n];
    const img = el("img", {src: info.src, alt: p.alt});
    img.style.width = info.w * k + "px";
    img.style.height = info.h * k + "px";
    p.box.style.background = currentBackground();
    p.box.append(img);
  }
}

function picture(table, alt) {
  const box = el("span", {className: "pic"});
  pictures.push({box, table, alt});
  return box;
}

function badge() { return el("span", {className: "badge", textContent: "おすすめ"}); }

function output() {
  let text, pending;
  if (select) {
    text = DATA.items.filter(i => checked.has(i.id)).map(i => i.id).join(",");
    pending = checked.size ? "" : "まだ何も選んでいない";
  } else {
    text = DATA.items.filter(i => picked[i.id] !== undefined).map(i => i.id + "=" + picked[i.id]).join(",");
    const rest = DATA.items.filter(i => picked[i.id] === undefined).map(i => i.label);
    pending = rest.length ? "未選択（書かない＝土台のまま）: " + rest.join("、") : "";
  }
  document.getElementById("result").value = text;
  document.getElementById("copy").textContent = "写す";
  document.getElementById("pending").textContent = pending;
  for (const node of document.querySelectorAll("[data-item]")) {
    const on = select ? checked.has(node.dataset.item) : picked[node.dataset.item] === node.dataset.option;
    if (node.type === "checkbox") node.checked = on;
    else { node.classList.toggle("picked", on); node.setAttribute("aria-pressed", on); }
  }
}

function buildPick(table) {
  for (const item of DATA.items) {
    const head = el("th", {className: "row", scope: "row"}, el("b", {textContent: item.label}));
    if (item.label !== item.id) head.append(el("small", {textContent: item.id}));
    if (item.note) head.append(el("small", {textContent: item.note}));
    if (item.why) head.append(el("small", {textContent: "おすすめの理由: " + item.why}));
    const row = el("tr", {}, head);
    for (const o of item.options) {
      const name = el("span", {className: "name", textContent: o.id + ": " + o.label});
      if (item.recommend === o.id) name.append(badge());
      const cell = el("button", {type: "button", className: "cell"}, name,
                      picture(o.images, item.label + " " + o.label));
      if (o.note) cell.append(el("small", {textContent: o.note}));
      cell.dataset.item = item.id;
      cell.dataset.option = o.id;
      cell.onclick = () => {
        if (picked[item.id] === o.id) delete picked[item.id];
        else picked[item.id] = o.id;
        output();
      };
      row.append(el("td", {}, cell));
    }
    table.append(row);
  }
}

function buildSelect(table) {
  const groups = [["候補", DATA.items.filter(i => !i.excluded)], ["外した物（付け直せる）", DATA.items.filter(i => i.excluded)]];
  for (const [title, items] of groups) {
    if (!items.length) continue;
    table.append(el("tr", {}, el("th", {colSpan: 2}, el("b", {textContent: title}))));
    for (const item of items) {
      const box = el("input", {type: "checkbox"});
      box.dataset.item = item.id;
      box.onchange = () => { box.checked ? checked.add(item.id) : checked.delete(item.id); output(); };
      const name = el("b", {}, box, " " + item.id + ": " + item.label);
      if (item.recommend) name.append(badge());
      const head = el("th", {className: "row"}, el("label", {}, name));
      if (item.note) head.append(el("small", {textContent: item.note}));
      if (item.excluded) head.append(el("small", {textContent: "外した理由: " + item.excluded}));
      table.append(el("tr", {className: item.excluded ? "excluded" : ""}, head,
                      el("td", {}, picture(item.images, item.label))));
    }
  }
}

function treeNode(node) {
  const li = el("li", {}, node.label);
  if (node.note) li.append(el("small", {textContent: node.note}));
  if (node.children.length) li.append(el("ul", {}, ...node.children.map(treeNode)));
  return li;
}

function buildControls() {
  const controls = document.getElementById("controls");
  DATA.axes.forEach((axis, i) => {
    const group = el("span", {className: "axis"}, axis.label + ": ");
    for (const v of axis.values) {
      const b = el("button", {type: "button", textContent: v.label, className: v.id === view[i] ? "on" : ""});
      b.onclick = () => {
        view[i] = v.id;
        for (const other of group.querySelectorAll("button")) other.classList.toggle("on", other === b);
        redraw();
      };
      group.append(b);
    }
    controls.append(group);
  });
  const zoom = el("select", {}, el("option", {value: 0, textContent: "指定どおり"}));
  for (const n of [1, 2, 3, 4, 6, 8, 10]) zoom.append(el("option", {value: n, textContent: "×" + n}));
  zoom.onchange = () => { scale = Number(zoom.value); redraw(); };
  controls.append(el("label", {}, "拡大: ", zoom));
  const all = el("button", {type: "button", textContent: "残りをおすすめで埋める"});
  all.onclick = () => {
    for (const i of DATA.items) {
      if (select) { if (i.recommend) checked.add(i.id); }
      else if (i.recommend !== null && picked[i.id] === undefined) picked[i.id] = i.recommend;
    }
    output();
  };
  const clear = el("button", {type: "button", textContent: "全部外す"});
  clear.onclick = () => { checked.clear(); for (const k of Object.keys(picked)) delete picked[k]; output(); };
  controls.append(all, " ", clear);
}

document.getElementById("title").textContent = DATA.title + (DATA.parts > 1 ? "（" + DATA.part + "/" + DATA.parts + "）" : "");
document.getElementById("notes").textContent = DATA.notes +
  (DATA.parts > 1 ? "\n大きいので " + DATA.parts + " ファイルに分けた。各ファイルの 1 行を「,」でつないで答える。" : "");
if (DATA.tree.length) { const t = document.getElementById("tree"); t.hidden = false; t.append(...DATA.tree.map(treeNode)); }
buildControls();
(select ? buildSelect : buildPick)(document.getElementById("table"));
document.getElementById("copy").onclick = () => {
  const box = document.getElementById("result");
  const button = document.getElementById("copy");
  const fallback = () => { box.select(); button.textContent = document.execCommand("copy") ? "写した" : "選んだので Ctrl+C"; };
  if (navigator.clipboard) navigator.clipboard.writeText(box.value).then(() => { button.textContent = "写した"; }, fallback);
  else fallback();
};
window.addEventListener("resize", redraw);
redraw();
output();
</script>
</body>
</html>
"""


if __name__ == "__main__":
    sys.exit(main())
