"""The Tabard of Endless Steel's skin: the Tabard of Flame's two textures (TABARD_A_08FIRESKULL_CHEST_TU_U.blp,
..._TL_U.blp) in gray steel - every colour taken to its brightness, with a slight cool tint, a little more
contrast, and the alpha kept. Written as TABARD_A_08STEELSKULL_CHEST_TU_M/_F.blp and _TL_M/_F.blp for patch-Z (option A, "dark steel").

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


def read_blp(b):
    """A palette BLP2 (compression 1) as RGBA, its 8-bit alpha read by hand (Pillow loses it)."""
    import struct
    from PIL import Image
    assert b[:4] == b'BLP2' and b[8] == 1, 'not a palette BLP2'
    adepth = b[9]
    w, h = struct.unpack('<II', b[12:20])
    off = struct.unpack('<16I', b[20:84])[0]
    pal = b[148:148 + 1024]
    n = w * h
    idx = b[off:off + n]
    alpha = b[off + n:off + 2 * n] if adepth == 8 else bytes([255]) * n
    px = bytearray()
    for i in range(n):
        k = idx[i] * 4
        px += bytes((pal[k + 2], pal[k + 1], pal[k], alpha[i]))
    return Image.frombytes('RGBA', (w, h), bytes(px))


def build(source_blp_bytes):
    sys.path.insert(0, HERE)
    import scarlet_horse
    return scarlet_horse.blp_raw1_alpha(recolor(read_blp(source_blp_bytes)))


# the patch-Z files: {path in the MPQ: source texture name in the export}
def patch_files(export_dir):
    out = {}
    for part, folder in (('TU', 'TorsoUpperTexture'), ('TL', 'TorsoLowerTexture')):
        for g in ('M', 'F'):
            src = os.path.join(export_dir, folder.upper(), 'TABARD_A_08FIRESKULL_CHEST_%s_%s.BLP' % (part, g))
            out['Item\\TextureComponents\\%s\\TABARD_A_08STEELSKULL_CHEST_%s_%s.blp' % (folder, part, g)] = \
                build(open(src, 'rb').read())
    return out


if __name__ == '__main__':
    from PIL import Image
    img = recolor(read_blp(open(sys.argv[1], 'rb').read()))
    img.save(sys.argv[2])
