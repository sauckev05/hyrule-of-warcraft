"""The eight ghosts in their dungeons: see-through over a dark hall, a soft light around them, mist at the feet. ghost_sheet.py <folder of the cut-outs> <out.png>"""
import sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
D, OUT = sys.argv[1:3]; PW, PH, CAP = 600, 680, 92
L = [('Lothar', 'Lower Blackrock Spire', 'great sword', (115, 190, 255), (34, 15, 9)), ('Orgrim', 'Upper Blackrock Spire', 'great hammer', (255, 150, 70), (38, 14, 7)), ('Uther', 'Stratholme, Scarlet side', 'hammer and holy light', (255, 215, 110), (30, 12, 14)), ('Mograine', 'Stratholme, undead side', 'great sword', (255, 90, 70), (14, 20, 16)),
     ('Medivh', 'Scholomance', 'staff and magic', (190, 110, 255), (16, 14, 26)), ('Illidan', 'Dire Maul West', 'two curved blades', (120, 255, 95), (14, 22, 20)), ('Grom', 'Dire Maul East', 'great axe', (255, 70, 50), (17, 22, 12)), ('Durotan', 'Dire Maul North', 'axe and wolf', (130, 215, 255), (24, 18, 11))]
rng = np.random.default_rng(3); yy, xx = np.mgrid[0:PH, 0:PW].astype(np.float32)
def noise(s): n = rng.random((PH // s + 3, PW // s + 3)).astype(np.float32); return cv2.resize(n, (PW, PH), interpolation=cv2.INTER_CUBIC)
def hall(c):
    c = np.array(c, np.float32) * 1.5; g = np.clip(1.25 - np.abs(xx - PW / 2) / PW * 1.5, .25, 1)[..., None]; im = np.ones((PH, PW, 3), np.float32) * c * g
    for x in range(30, PW, 180):                            # pillars and the dark between them
        d = np.abs(xx - x); im *= (.55 + .45 * np.clip(d / 60, 0, 1))[..., None]; im += (np.exp(-((xx - x + 14) / 12) ** 2) * 9)[..., None]
    floor = yy > PH * .74; row = ((yy - PH * .74) ** .8 / 11).astype(int); im[floor] = (c * .95 * (1.05 + .25 * ((row + ((xx - PW / 2) / (40 + (yy - PH * .74) * .5)).astype(int)) % 2))[..., None] * g)[floor]
    return im * (.8 + .35 * (noise(6) * .5 + noise(40) * .5))[..., None]
sheet = Image.new('RGB', (PW * 4 + 50, (PH + CAP) * 2 + 100), (11, 12, 16)); dr = ImageDraw.Draw(sheet)
def font(n, b=False): return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf' % ('-Bold' if b else ''), n)
dr.text((20, 16), 'The ghosts of the eight heroes', font=font(38, True), fill=(235, 220, 170))
for k, (n, place, arm, glow, col) in enumerate(L):
    f = np.asarray(Image.open(f'{D}/{n}.png').convert('RGBA').resize((PW, int(PW * 860 / 760)), Image.LANCZOS), np.float32); f = f[:PH] if len(f) >= PH else np.pad(f, ((PH - len(f), 0), (0, 0), (0, 0)))
    a = f[..., 3:] / 255; c = f[..., :3] * a; g = np.array(glow, np.float32); im = hall(col)
    feet = np.nonzero(a[..., 0].max(1) > .5)[0].max(); halo = cv2.GaussianBlur(a[..., 0], (0, 0), 34); im += halo[..., None] * np.array((38, 84, 120), np.float32) + (halo ** 2)[..., None] * g * .18
    see = .70; low = np.clip((feet + 4 - yy) / 120, .35, 1)[..., None]; im = im * (1 - a * see * low) + c * see * low * 1.08
    im += cv2.GaussianBlur(np.clip(c - 120, 0, 255), (0, 0), 7) * .55
    mist = np.exp(-((yy - feet + 2) / 30) ** 2) * np.exp(-((xx - PW / 2) / 190) ** 2) * (.35 + .9 * noise(34)); im += (cv2.GaussianBlur(mist, (0, 0), 5))[..., None] * np.array((70, 130, 170), np.float32)
    for _ in range(26):                                     # a few lights that rise from him
        x, y = rng.normal(PW / 2, 110), rng.uniform(120, feet); im += (np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / rng.uniform(3, 9)) * rng.uniform(60, 170))[..., None] * (g / 255 * .5 + np.array((.3, .45, .5)))
    X, Y = 10 + (k % 4) * (PW + 10), 80 + (k // 4) * (PH + CAP + 10); sheet.paste(Image.fromarray(np.clip(im, 0, 255).astype('u1')), (X, Y))
    dr.text((X + 8, Y + PH + 8), n, font=font(30, True), fill=tuple(int(v * .6 + 100) for v in glow)); dr.text((X + 8, Y + PH + 48), f'{place}  -  {arm}', font=font(20), fill=(200, 196, 185))
sheet.save(OUT); print(sheet.size)
