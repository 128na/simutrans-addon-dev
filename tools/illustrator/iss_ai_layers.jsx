// iss の .ai を 1 つ開き、レイヤーの木（サブレイヤーまで再帰）と、レイヤーごとの絵を書き出す。
// Illustrator の ExtendScript（ES3。JSON オブジェクトは無い）。直接は流さず、
// tools/illustrator/export_iss_ai.ps1 が変数を決めた入口から $.evalFile で読む。
//
// 事前に決めておく変数（export_iss_ai.ps1 が作る入口の jsx が定義する）:
//   ISS_AI   開く .ai のパス（/ 区切り）
//   ISS_OUT  書き出し先のフォルダ（/ 区切り。無ければ作る）
//   ISS_MAXPX  PNG の長辺の上限（既定 4096）。収まらなければ縮小して、tree.json に倍率を残す
//   ISS_PDF  false なら PDF を書かない（PNG だけ。既定 true）
//
// 書き出す物（ISS_OUT の下）:
//   tree.json              ドキュメントの概要とレイヤーの木。各ノードの path は [最上位の番号, サブの番号, ...]
//   layer_<path>.png/.pdf  そのレイヤー「自身の物だけ」の絵（サブレイヤーは隠す）。path は 0-3 のように - でつなぐ
//   all.png                全レイヤーを表示した絵
// 絵はどれも、書き出す物の範囲（visibleBounds）にアートボード 0 を合わせてから書く（アートボードの外の物も写す）。
// .ai は保存しない（最後は必ず DONOTSAVECHANGES）。
//
// 最上位のレイヤーの pageItems は、サブレイヤーの中の物を含まず、空のことがある。
// 隠しレイヤーの中身を見るには、サブレイヤーを再帰でたどるしかない。
// 最上位のレイヤーだけを表示にしても、隠れたサブレイヤーは出ない。

if (typeof ISS_MAXPX === "undefined") { ISS_MAXPX = 4096; }
if (typeof ISS_PDF === "undefined") { ISS_PDF = true; }

app.userInteractionLevel = UserInteractionLevel.DONTDISPLAYALERTS;

var _log = [];

function jstr(s) {
  s = String(s);
  var out = "\"";
  for (var i = 0; i < s.length; i++) {
    var c = s.charAt(i), n = s.charCodeAt(i);
    if (c == "\"") out += "\\\"";
    else if (c == "\\") out += "\\\\";
    else if (c == "\n") out += "\\n";
    else if (c == "\r") out += "\\r";
    else if (c == "\t") out += "\\t";
    else if (n < 32) out += "\\u" + ("0000" + n.toString(16)).slice(-4);
    else out += c;
  }
  return out + "\"";
}

function jval(v, indent) {
  var pad = indent || "";
  if (v === null || v === undefined) return "null";
  if (typeof v === "string") return jstr(v);
  if (typeof v === "number") return isFinite(v) ? String(Math.round(v * 1000) / 1000) : "null";
  if (typeof v === "boolean") return v ? "true" : "false";
  var i, parts = [];
  if (v instanceof Array) {
    if (v.length === 0) return "[]";
    var simple = true;
    for (i = 0; i < v.length; i++) { if (typeof v[i] === "object" && v[i] !== null) simple = false; }
    if (simple) { for (i = 0; i < v.length; i++) parts.push(jval(v[i])); return "[" + parts.join(", ") + "]"; }
    for (i = 0; i < v.length; i++) parts.push(pad + "  " + jval(v[i], pad + "  "));
    return "[\n" + parts.join(",\n") + "\n" + pad + "]";
  }
  for (var k in v) { parts.push(pad + "  " + jstr(k) + ": " + jval(v[k], pad + "  ")); }
  if (parts.length === 0) return "{}";
  return "{\n" + parts.join(",\n") + "\n" + pad + "}";
}

function writeText(path, text) {
  var f = new File(path);
  f.encoding = "UTF-8";
  f.open("w");
  f.write(text);
  f.close();
}

// [left, top, right, bottom]（y は上が大きい）の和
function unionB(a, b) {
  if (a === null) return b === null ? null : b.slice(0);
  if (b === null) return a;
  return [Math.min(a[0], b[0]), Math.max(a[1], b[1]), Math.max(a[2], b[2]), Math.min(a[3], b[3])];
}

// pageItems の葉を型ごとに数え、範囲を取る（グループは中へ入る）
function scanItems(items, counts, box) {
  for (var p = 0; p < items.length; p++) {
    var it = items[p];
    var t = it.typename; // ExtendScript の型名は小文字の typename（typeName は undefined）
    if (t == "GroupItem") {
      counts.GroupItem = (counts.GroupItem || 0) + 1;
      scanItems(it.pageItems, counts, box);
    } else {
      counts[t] = (counts[t] || 0) + 1;
      try {
        var vb = it.visibleBounds;
        box.b = unionB(box.b, [vb[0], vb[1], vb[2], vb[3]]);
      } catch (e) { }
    }
  }
}

function readLayer(L, path) {
  var counts = {}, box = { b: null };
  scanItems(L.pageItems, counts, box);
  var node = {
    path: path.join("-"),
    name: L.name,
    visible: L.visible,
    locked: L.locked,
    printable: L.printable,
    own_items: L.pageItems.length,
    own_counts: counts,
    own_bounds: box.b,
    children: []
  };
  var total = L.pageItems.length, tb = box.b;
  for (var j = 0; j < L.layers.length; j++) {
    var c = readLayer(L.layers[j], path.concat([j]));
    node.children.push(c);
    total += c.total_items;
    tb = unionB(tb, c.total_bounds);
  }
  node.total_items = total;
  node.total_bounds = tb;
  return node;
}

// 全レイヤー（サブレイヤーも再帰で）の表示を v にする
function setAll(layers, v) {
  for (var i = 0; i < layers.length; i++) {
    layers[i].visible = v;
    setAll(layers[i].layers, v);
  }
}

function exportPics(doc, base, box, pdf) {
  var res = {};
  try { doc.artboards.setActiveArtboardIndex(0); } catch (e0) { }
  var ab = doc.artboards[0];
  var saved = ab.artboardRect;
  var fitted = false;
  if (box !== null) {
    var m = 2;
    try {
      ab.artboardRect = [box[0] - m, box[1] + m, box[2] + m, box[3] - m];
      fitted = true;
    } catch (e) { _log.push("artboard fit failed: " + e); }
  }
  var r = ab.artboardRect;
  var w = r[2] - r[0], h = r[1] - r[3];
  var scale = 100;
  var longest = Math.max(w, h);
  if (longest * scale / 100 > ISS_MAXPX) scale = ISS_MAXPX / longest * 100;
  res.artboard_fitted = fitted;
  res.artboard_rect = [r[0], r[1], r[2], r[3]];
  res.png_scale_percent = Math.round(scale * 1000) / 1000;
  try {
    var o = new ExportOptionsPNG24();
    o.antiAliasing = true; o.transparency = true; o.artBoardClipping = fitted;
    o.horizontalScale = scale; o.verticalScale = scale;
    doc.exportFile(new File(base + ".png"), ExportType.PNG24, o);
    res.png = true;
  } catch (e2) { res.png = false; _log.push("png failed " + base + ": " + e2); }
  if (pdf && ISS_PDF) {
    // PDF で書く。Illustrator の SVG は隠したレイヤーも中に残す（display:none。PyMuPDF は従わず全部描く）。
    // PDF は隠したレイヤーを書かないので、PyMuPDF で読める
    try {
      var s = new PDFSaveOptions();
      s.preserveEditability = false;
      s.generateThumbnails = false;
      s.viewAfterSaving = false;
      s.acrobatLayers = false;
      s.artboardRange = "1";
      doc.saveAs(new File(base + ".pdf"), s);
      res.pdf = true;
    } catch (e3) { res.pdf = false; _log.push("pdf failed " + base + ": " + e3); }
  }
  try { ab.artboardRect = saved; } catch (e4) { }
  return res;
}

function exportNode(doc, node) {
  if (node.own_items > 0) {
    var p = [];
    var parts = node.path.split("-");
    for (var i = 0; i < parts.length; i++) p.push(parseInt(parts[i], 10));
    // 全部隠し、対象とその祖先だけを表示にする（対象のサブレイヤーは隠したまま）
    setAll(doc.layers, false);
    var cur = doc.layers[p[0]];
    cur.visible = true;
    for (var d = 1; d < p.length; d++) { cur = cur.layers[p[d]]; cur.visible = true; }
    node.export = exportPics(doc, ISS_OUT + "/layer_" + node.path, node.own_bounds, true);
  }
  for (var c = 0; c < node.children.length; c++) exportNode(doc, node.children[c]);
}

(function () {
  var outDir = new Folder(ISS_OUT);
  if (!outDir.exists) outDir.create();
  var doc = null;
  var info = { source: ISS_AI };
  try {
    doc = app.open(new File(ISS_AI));
    info.artboards = [];
    for (var a = 0; a < doc.artboards.length; a++) {
      var r = doc.artboards[a].artboardRect;
      info.artboards.push({ name: doc.artboards[a].name, rect: [r[0], r[1], r[2], r[3]] });
    }
    info.totals = {
      layers: doc.layers.length,
      pathItems: doc.pathItems.length,
      groupItems: doc.groupItems.length,
      compoundPathItems: doc.compoundPathItems.length,
      textFrames: doc.textFrames.length,
      symbolItems: doc.symbolItems.length,
      rasterItems: doc.rasterItems.length,
      placedItems: doc.placedItems.length
    };
    info.layers = [];
    for (var i = 0; i < doc.layers.length; i++) info.layers.push(readLayer(doc.layers[i], [i]));
    // 書き出しの前に木を書く（途中で止まっても木は残る）
    writeText(ISS_OUT + "/tree.json", jval(info) + "\n");
    for (var k = 0; k < info.layers.length; k++) exportNode(doc, info.layers[k]);
    // 全部表示
    setAll(doc.layers, true);
    var ab0 = null;
    for (var q = 0; q < info.layers.length; q++) ab0 = unionB(ab0, info.layers[q].total_bounds);
    info.all = exportPics(doc, ISS_OUT + "/all", ab0, false);
  } catch (e) {
    _log.push("ERR " + e + " (line " + e.line + ")");
  }
  if (doc !== null) {
    try { doc.close(SaveOptions.DONOTSAVECHANGES); } catch (e5) { _log.push("close failed " + e5); }
  }
  info.errors = _log;
  writeText(ISS_OUT + "/tree.json", jval(info) + "\n");
})();
