"""weathered_concrete の「どの升に染みを置くか」の名前の表（#1731）。Blender を読まずに、ソースの定数だけを比べる。"""
import ast
import pathlib
import unittest

BLENDER = pathlib.Path(__file__).resolve().parents[1] / "blender"


def _assigned(file, name):
    for node in ast.parse((BLENDER / file).read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == name for t in node.targets):
            return node.value
    raise AssertionError(f"{file} に {name} が無い")


class StainedTiles(unittest.TestCase):
    def test_every_harbor_thing_gets_a_stain(self):
        """漁港の飾りは stains に作りの名前（gear_a など）を渡す。表に無い名前の升は、黙って無地になる"""
        words = ast.literal_eval(_assigned("weathered_concrete.py", "WET")) + ast.literal_eval(_assigned("weathered_concrete.py", "WHEELS"))
        kinds = {ast.literal_eval(v)[0] for v in _fishing_buildings().values()}
        self.assertIn("gear_a", kinds)
        self.assertEqual([], sorted(k for k in kinds if not any(w in k for w in words)))


def _fishing_buildings():
    """catalog.FISHING_BUILDINGS = {f"...{_n}": _v for _n, _v in {名前: (作り, 足元)}.items()} の中の辞書"""
    table = _assigned("catalog.py", "FISHING_BUILDINGS").generators[0].iter.func.value
    return dict(zip((ast.literal_eval(k) for k in table.keys), table.values))


if __name__ == "__main__":
    unittest.main()
