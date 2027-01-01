"""1/2 の表示で細い柱が切れないようにする後処理（#2240・#2250）。

本体の 1/2 の表示は、2x2 に半透明の画素が 1 つでもあるとその画素だけを出すので、光の輪や影の中に立つ柱が消える
（docs/reference/pak-image-color.md の「足元の光の輪の中の細い柱は、1/2 で切れる」）。
"""


def clear_glow(im, solid):
    """im（RGBA。縦横が偶数で、偶数の座標がセルの偶数の座標）の、solid の画素がある 2x2 から半透明の画素を抜く"""
    h, w = solid.shape
    block = solid.reshape(h // 2, 2, w // 2, 2).any(axis=(1, 3)).repeat(2, 0).repeat(2, 1)
    a = im[..., 3]
    a[block & (a < 255)] = 0
