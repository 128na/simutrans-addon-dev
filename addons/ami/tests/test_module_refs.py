"""描くモジュールが、ほかのモジュールの無い名前を参照していないか（#1614）。

#1615 が onsen_bridge.py の SHADOW を消し、suspension_bridge.py の B.SHADOW が残って、描くと落ちた。描画は Blender が要るので CI で動かない。
ここでは import せず、AST だけを読む: `import X as B` の `B.名前` と `from X import 名前` について、X の一番外側で定義・代入・import される
名前にあるかを見る。関数の中の引数・局所変数が別名と同じ名前のときは、その関数の中を見ない。
sheetlib パッケージは __init__.py が globals().update で部品の名前を出すので、下の全部のモジュールの名前を合わせて見る（出す範囲は絞らない）。
素の名前の書き忘れは ruff の F821 が見る。

check.sh が流す。手元では `python -X utf8 -m unittest discover -s addons/ami/tests -p "test_module_refs.py"`。
"""
import ast
import glob
import os
import unittest

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
AMI = os.path.join(ROOT, "addons", "ami", "blender")
TOOLS = os.path.join(ROOT, "tools", "blender")
SHEETLIB = os.path.join(TOOLS, "sheetlib")


def sources():
    """モジュール名（import に書く名前）→ ファイル。sheetlib の中のモジュールは "sheetlib.名前"。"""
    out = {}
    for base, prefix in ((TOOLS, ""), (SHEETLIB, "sheetlib."), (AMI, ""), (os.path.join(AMI, "refine"), "refine.")):
        for path in glob.glob(os.path.join(base, "*.py")):
            stem = os.path.splitext(os.path.basename(path))[0]
            if stem == "__init__":
                out[prefix.rstrip(".")] = path
            elif prefix == "refine." and stem not in out:
                out[stem] = path          # refine/ の中では素の名前で import する（import leaves as L）。AMI の同じ名前があれば前置きを残す
            else:
                out[prefix + stem] = path
    return out


def _targets(node):
    if isinstance(node, ast.Name):
        yield node.id
    elif isinstance(node, (ast.Tuple, ast.List)):
        for e in node.elts:
            yield from _targets(e)
    elif isinstance(node, ast.Starred):
        yield from _targets(node.value)


def top_names(tree):
    """モジュールの一番外側の名前（if・for・try・with の中も。関数・クラスの中は見ない）と、global 宣言の名前"""
    names, todo = set(), list(tree.body)
    while todo:
        s = todo.pop()
        if isinstance(s, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.add(s.name)
            continue
        if isinstance(s, (ast.Import, ast.ImportFrom)):
            names.update((a.asname or a.name).split(".")[0] for a in s.names)
        elif isinstance(s, ast.Assign):
            for t in s.targets:
                names.update(_targets(t))
        elif isinstance(s, (ast.AnnAssign, ast.AugAssign, ast.For, ast.AsyncFor)):
            names.update(_targets(s.target))
        elif isinstance(s, (ast.With, ast.AsyncWith)):
            for i in s.items:
                if i.optional_vars:
                    names.update(_targets(i.optional_vars))
        todo.extend(c for c in ast.iter_child_nodes(s) if isinstance(c, (ast.stmt, ast.excepthandler, ast.match_case)))
    for n in ast.walk(tree):
        if isinstance(n, ast.Global):
            names.update(n.names)
        elif isinstance(n, ast.NamedExpr):
            names.update(_targets(n.target))
    return names


def _module(name, level, module_name, mods):
    """import の書き方（level は相対の段）から、手元のモジュール名。外のモジュールは None"""
    if level:
        package = module_name if module_name == "sheetlib" else module_name.rpartition(".")[0]
        name = ".".join(p for p in (package, name) if p)
    return name if name in mods else None


def _locals(func):
    """関数の引数と、中で代入する名前（中の関数の分は数えない）"""
    a = func.args
    names = {x.arg for x in (*a.posonlyargs, *a.args, *a.kwonlyargs, a.vararg, a.kwarg) if x}
    todo = list(func.body) if isinstance(func.body, list) else [func.body]
    while todo:
        n = todo.pop()
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.add(n.name)
            continue
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
            names.add(n.id)
        todo.extend(ast.iter_child_nodes(n))
    return names


def missing_refs(texts):
    """モジュール名 → ソースの文字列 の辞書から、無い名前の参照を "モジュール:行: 参照" の一覧で返す"""
    trees = {m: ast.parse(t) for m, t in texts.items()}
    names = {m: top_names(t) for m, t in trees.items()}
    if "sheetlib" in names:
        names["sheetlib"] = set().union(*(v for m, v in names.items() if m == "sheetlib" or m.startswith("sheetlib.")))
        names["sheetlib"].update(m.split(".", 1)[1] for m in trees if m.startswith("sheetlib."))
    aliases = {}
    for m, tree in trees.items():
        found = aliases[m] = {}
        for n in ast.walk(tree):
            if isinstance(n, ast.Import):
                for a in n.names:
                    if a.name in trees and (a.asname or "." not in a.name):
                        found[a.asname or a.name] = a.name
            elif isinstance(n, ast.ImportFrom):
                base = _module(n.module or "", n.level, m, trees)
                prefix = base if base else ("sheetlib" if n.level and m.startswith("sheetlib") and not n.module else None)
                for a in n.names:
                    sub = f"{prefix}.{a.name}" if prefix else None
                    if sub in trees:
                        found[a.asname or a.name] = sub
    # よそのモジュールから `B.名前 = …` と足す名前も、あるものとする
    for m, tree in trees.items():
        for n in ast.walk(tree):
            if isinstance(n, ast.Attribute) and isinstance(n.ctx, ast.Store) and isinstance(n.value, ast.Name):
                if n.value.id in aliases[m]:
                    names[aliases[m][n.value.id]].add(n.attr)
    out = []
    for m, tree in trees.items():
        found = aliases[m]
        todo = [(tree, frozenset())]
        while todo:
            node, shadowed = todo.pop()
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
                shadowed = shadowed | _locals(node)
            elif isinstance(node, ast.ImportFrom):
                base = _module(node.module or "", node.level, m, trees)
                for a in node.names:
                    if base and a.name != "*" and a.name not in names[base] and f"{base}.{a.name}" not in trees:
                        out.append(f"{m}:{node.lineno}: from {base} import {a.name}")
            elif isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
                alias = node.value.id
                if alias in found and alias not in shadowed and not node.attr.startswith("__") and node.attr not in names[found[alias]]:
                    out.append(f"{m}:{node.lineno}: {alias}.{node.attr}（{found[alias]} に無い）")
            todo.extend((c, shadowed) for c in ast.iter_child_nodes(node))
    return sorted(out)


def _read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


class ModuleRefsTest(unittest.TestCase):
    def test_no_missing_names(self):
        texts = {m: _read(p) for m, p in sources().items()}
        self.assertIn("suspension_bridge", texts)
        self.assertIn("sheetlib.core", texts)
        self.assertIn("leaves", texts)
        self.assertEqual(missing_refs(texts), [])

    def test_finds_a_removed_name(self):
        """吊り橋の誤り（使う側の定義を消して、温泉街の橋の無い名前を参照する）を、実物のソースに入れると落ちる"""
        texts = {m: _read(p) for m, p in sources().items()}
        broken = texts["suspension_bridge"].replace('m.add("s", SHADOW,', 'm.add("s", B.SHADOW,')
        self.assertNotEqual(broken, texts["suspension_bridge"])
        texts["suspension_bridge"] = broken
        got = missing_refs(texts)
        self.assertEqual(len(got), 1, got)
        self.assertIn("B.SHADOW", got[0])

    def test_forms(self):
        texts = {"a": "X = 1\nif X:\n    Y = 2\n", "sheetlib": "from . import core\n", "sheetlib.core": "Z = 3\n",
                 "b": "import a\nimport a as q\nimport sheetlib as R\nfrom sheetlib import core\nfrom a import X, NG\n"
                      "a.X, q.Y, R.Z, R.core, core.Z\na.NO1\nq.NO2\nR.NO3\ncore.NO4\ndef f(q):\n    q.anything\n"}
        got = missing_refs(texts)
        self.assertEqual(len(got), 5, got)
        for part in ("a.NO1", "q.NO2", "R.NO3", "core.NO4", "from a import NG"):
            self.assertTrue(any(part in g for g in got), (part, got))


if __name__ == "__main__":
    unittest.main()
