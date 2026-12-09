import sys, os, struct, io
from PIL import Image
src, lvl, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]; os.makedirs(out, exist_ok=True)
def dds(w, h, fourcc, data):
    hdr = struct.pack('<4sI', b'DDS ', 124) + struct.pack('<IIIIII', 0x1007 | 0x80000, h, w, len(data), 0, 1) + bytes(44)
    hdr += struct.pack('<II4sIIIII', 32, 4, fourcc, 0, 0, 0, 0, 0) + struct.pack('<IIIII', 0x1000, 0, 0, 0, 0)
    return hdr + data
for fn in os.listdir(src):
    if not fn.lower().endswith('.blp'): continue
    b = open(os.path.join(src, fn), 'rb').read()
    enc, ad, at, mips = struct.unpack_from('<BBBB', b, 8); w, h = struct.unpack_from('<II', b, 12)
    offs = struct.unpack_from('<16I', b, 20); sizes = struct.unpack_from('<16I', b, 84)
    L = min(lvl, max(i for i in range(16) if sizes[i])); lw, lh = max(1, w >> L), max(1, h >> L)
    im = Image.open(io.BytesIO(dds(lw, lh, b'DXT1' if ad == 0 else b'DXT3', b[offs[L]:offs[L] + sizes[L]]))).convert('RGBA').resize((w, h), Image.BILINEAR)
    im.save(os.path.join(out, fn[:-4] + '.png'))
print('ok')
