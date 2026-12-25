"""跨線橋の配置の形（bpy を使わないので、テストから読める。#1374）"""


def kind_of(layout, way=1):
    """配置の形: single = 橋と橋脚だけ、fold = 折り返し階段、plain = まっすぐ下りる階段"""
    if layout & 6 == 6:
        return "single"
    return "fold" if layout & (2 if way > 0 else 4) else "plain"      # ビット 2 = 南・東の端、4 = 北・西の端
