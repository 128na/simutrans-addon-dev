"""blender/refine/ の入口（round.py・calib.py・surface_calib.py）で描くときの順。本番の blender/render_after.py をそのまま使う
（tools/blender/render_order.py は入口の隣の render_after.py を読む）。"""
import importlib.util
import os
import sys

_BLENDER = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _BLENDER)  # render_after.py が読む catalog
_spec = importlib.util.spec_from_file_location("render_after_production", os.path.join(_BLENDER, "render_after.py"))
_module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_module)
AFTER = _module.AFTER
