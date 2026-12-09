# Neli's mouth, closed: the face paint's lips repainted soft and shut - no dark parting line and no pale gleam between
# the lips (which read as a mouth a little open in the game). Writes face_tex_white_nb_closed.png from face_tex_white_nb.png.
import math, numpy as np
from PIL import Image, ImageDraw, ImageFilter
import face_tex as ft
from face_tex import px, L, layer, comp
SRC = '/home/claude/neli/face_tex_white_nb.png'; OUT = '/home/claude/neli/face_tex_white_nb_closed.png'
img = Image.open(SRC).convert('RGBA')
MW, UPH, LOH = 0.0158, 0.0016, 0.0021
mz = 0.9905 + 0.002; mw = MW
# clear the old lips (their painted box, well past the blur)
x0, y0 = px(-mw - 0.005, mz + 0.0065); x1, y1 = px(mw + 0.005, mz - 0.0075)
a = np.asarray(img).copy(); box = a[int(y0):int(y1), int(x0):int(x1)]
edge = np.concatenate([box[0, :, 3], box[-1, :, 3], box[:, 0, 3], box[:, -1, 3]])
print('box', int(x0), int(y0), int(x1), int(y1), 'edge alpha max', edge.max())
# keep whatever faint paint was under the lips' surroundings: fade the box out only where the old mouth was
old = np.zeros(a.shape[:2], np.float32)
lay = layer(); d = ImageDraw.Draw(lay)
up = [px(t * mw, mz + UPH * (1 - t * t) ** 0.6 + 0.0009 * (UPH / 0.0026) * math.cos(t * math.pi * 2) * (1 - abs(t))) for t in [k / 20 - 1 for k in range(41)]]
lo = [px(t * mw * 0.88, mz - LOH * (1 - t * t) ** 0.7) for t in [1 - k / 20 for k in range(41)]]
d.polygon(up + lo, fill=(255, 255, 255, 255))
_k = int(L(0.0022)) | 1
m = np.asarray(lay.filter(ImageFilter.MaxFilter(_k)).filter(ImageFilter.GaussianBlur(L(0.0008))))[..., 3].astype(np.float32) / 255
m = np.clip(m * 1.3, 0, 1)
a[..., 3] = (a[..., 3] * (1 - m)).astype(np.uint8)
img = Image.fromarray(a, 'RGBA')
# the new lips: a little smaller, closed - upper lip a touch darker, lower lip soft, a gentle seam only a shade deeper
cw, UP2, LO2 = mw * 0.90, UPH * 0.95, LOH * 0.85
clayer = lambda c: Image.new('RGBA', (ft.R, ft.R), (*c, 0))          # transparent in the lip's own colour, so its blurred edge has no dark fringe
lay = clayer((200, 104, 112)); d = ImageDraw.Draw(lay)
seam = lambda t: mz + 0.00025 * (abs(t) ** 2) - 0.0001                      # the corners lift the slightest bit: a calm mouth
up = [px(t * cw, seam(t) + UP2 * (1 - t * t) ** 0.65 + 0.0006 * math.cos(t * math.pi * 2) * (1 - abs(t)) * (UP2 / 0.0026)) for t in [k / 20 - 1 for k in range(41)]]
mid = [px(t * cw, seam(t)) for t in [1 - k / 20 for k in range(41)]]
d.polygon(up + mid, fill=(200, 104, 112, 200))
img = comp(img, lay, blur=L(0.0006))
lay = clayer((214, 118, 124)); d = ImageDraw.Draw(lay)
lo = [px(t * cw * 0.86, seam(t) - LO2 * (1 - t * t) ** 0.7) for t in [1 - k / 20 for k in range(41)]]
mid2 = [px(t * cw * 0.86, seam(t)) for t in [k / 20 - 1 for k in range(41)]]
d.polygon(mid2 + lo, fill=(214, 118, 124, 175))
img = comp(img, lay, blur=L(0.0007))
lay = clayer((168, 86, 92)); d = ImageDraw.Draw(lay)
d.line([px(t * cw * 0.94, seam(t)) for t in [k / 20 - 1 for k in range(41)]], fill=(158, 78, 86, 150), width=max(2, int(L(0.0004))))
img = comp(img, lay, blur=L(0.0003))
img.save(OUT); print('WROTE', OUT)
x0, y0 = px(-0.024, 0.999); x1, y1 = px(0.024, 0.984)
row = []
for path in (SRC, OUT):
    c = Image.open(path).crop((int(x0), int(y0), int(x1), int(y1)))
    bg = Image.new('RGBA', c.size, (240, 217, 198, 255)); row.append(Image.alpha_composite(bg, c).convert('RGB'))
s = Image.new('RGB', (row[0].width, row[0].height * 2 + 8), (255, 255, 255)); s.paste(row[0], (0, 0)); s.paste(row[1], (0, row[0].height + 8)); s.save('/tmp/mouth_closed_tex.png')
