"""The finished card model (content/build_card_models.py) over the open chest, at six moments. render_card_model.py <chest folder> <card .m2> <faces folder> <out.png> [samples] [scale%]"""
import math, os, struct, sys
import numpy as np
D, CM2, FACES, OUTP = sys.argv[1:5]; HERE = os.path.dirname(os.path.abspath(__file__)); sys.argv = [sys.argv[0], OUTP] + sys.argv[5:7]; N_ = ''.join(c for c in os.path.basename(CM2)[:-3] if c.isdigit())
src = open(os.path.join(HERE, 'render_card_rise.py')).read(); a = src.index('def picmat('); b_ = src.index('FRONT, BACK ='); PIC = src[a:b_]
src = open(os.path.join(HERE, 'render_chest.py')).read().replace("H = os.path.dirname(os.path.abspath(__file__))", "H = HERE"); a, e = src.index('shell = shellmat()'), src.index('glow, pale ='); src = src[:a] + '#CHEST#\n' + src[e:]
mod = open(os.path.join(HERE, 'render_model.py')).read(); LOOK = 'DarkmoonChest'; exec(mod[mod.index('def load(path)'):mod.index("NEW = '''")]); NEW = mod[mod.index("NEW = '''") + 9:mod.index("'''\nsrc")]
NEW += PIC + '''
CARDM = load(CM2); MATS = [picmat(os.path.join(FACES, N_ + '.png')), picmat(os.path.join(FACES, 'back.png')), mat((1, .85, .5), .4, emit=2)]
def show(x, t):
    global C2
    C2 = chest(149, x, .1, -math.pi / 2); P = put(CARDM.pose(0, t), x, .1, 0, -math.pi / 2); P = P if P is not None else 0; ob = mesh(P, CARDM.F, MATS, CARDM.part, CARDM.UV)
'''
L = src.replace('#CHEST#', NEW).split('\n'); out = []
for l in L:
    if l.startswith(('crest(', 'up = np.array', 'B0, B1 =', 'card(', 'for _ in range(', 'for x, y, r_ in', 'for c_, pw in')): continue
    if l.startswith('C1 = chest'): l = 'for k, t in enumerate((.05, .11, .19, .34, .70, .96)): show(-5.0 + 2.0 * k, t)'
    if l.startswith('c = bpy.data.cameras'): l = l.replace('c.lens = 46', 'c.lens = 30').replace('(0, -5.6, 2.15)', '(0, -10.5, 2.6)').replace('(0, 0, .80)', '(0, 0, 1.4)')
    if l.startswith('    u_, v_ = np.linspace'): continue
    out.append(l)
src = '\n'.join(out).replace('S.render.resolution_x, S.render.resolution_y = 1400, 820', 'S.render.resolution_x, S.render.resolution_y = 2000, 700').replace('np.linspace(-6, 6, G)', 'np.linspace(-9, 9, G)'); exec(src)
