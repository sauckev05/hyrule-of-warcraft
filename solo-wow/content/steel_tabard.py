"""The Tabard of Endless Steel's skin: the Tabard of Flame's two textures (TABARD_A_08FIRESKULL_CHEST_TU_U.blp,
..._TL_U.blp) in gray steel - every colour taken to its brightness, with a slight cool tint, a little more
contrast, and the alpha kept. Written as TABARD_A_08STEELSKULL_CHEST_TU_U.blp / _TL_U.blp for patch-Z.

    python3 steel_tabard.py FIRESKULL_TU.blp out.png        (a preview)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
TINT = (0.97, 1.0, 1.06)        # cool steel
CONTRAST = 1.15


def recolor(image):
    image = image.convert('RGBA')
    px = image.load()
    w, h = image.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            v = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
            v = min(1.0, max(0.0, (v - 0.5) * CONTRAST + 0.5))
            px[x, y] = tuple(min(255, int(v * t * 255 + 0.5)) for t in TINT) + (a,)
    return image


def build(source_blp_bytes):
    import io
    from PIL import Image
    sys.path.insert(0, HERE)
    import scarlet_horse
    return scarlet_horse.blp_raw1_alpha(recolor(Image.open(io.BytesIO(source_blp_bytes))))


if __name__ == '__main__':
    from PIL import Image
    img = recolor(Image.open(sys.argv[1]))
    img.save(sys.argv[2])
