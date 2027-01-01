"""Concept: the new glow around a hidden chest, and the card that flies up out of it (user, 2026-12-31: "Yes, I want that").
render_card_rise.py <chest model folder> <faces folder> <card number> <out.png> [samples] [scale%]. Left: the glow; middle: the card comes out, turning; right: it stands in the air above the chest."""
import math, os, struct, sys
import numpy as np
D, FACES, CARD, OUTP = sys.argv[1:5]; HERE = os.path.dirname(os.path.abspath(__file__)); sys.argv = [sys.argv[0], OUTP] + sys.argv[5:7]
src = open(os.path.join(HERE, 'render_chest.py')).read().replace("H = os.path.dirname(os.path.abspath(__file__))", "H = HERE"); a, e = src.index('shell = shellmat()'), src.index('glow, pale ='); src = src[:a] + '#CHEST#\n' + src[e:]
mod = open(os.path.join(HERE, 'render_model.py')).read(); LOOK = 'DarkmoonChest'
exec(mod[mod.index('def load(path)'):mod.index("NEW = '''")]); NEW = mod[mod.index("NEW = '''") + 9:mod.index("'''\nsrc")]
NEW += '''
def auramat():
    m = bpy.data.materials.new('aura'); m.use_nodes = True; nt = m.node_tree; N, L = nt.nodes.new, nt.links.new; nt.nodes.clear(); o = N('ShaderNodeOutputMaterial'); add = N('ShaderNodeAddShader'); t = N('ShaderNodeBsdfTransparent'); em = N('ShaderNodeEmission'); em.inputs[0].default_value = (.50, .16, 1, 1)
    uv = N('ShaderNodeSeparateXYZ'); L(N('ShaderNodeUVMap').outputs[0], uv.inputs[0]); ns = N('ShaderNodeTexNoise'); ns.inputs['Scale'].default_value = 5; mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (2.2, .5, 1); L(N('ShaderNodeUVMap').outputs[0], mp.inputs[0]); L(mp.outputs[0], ns.inputs['Vector'])
    p = N('ShaderNodeMath'); p.operation = 'POWER'; iv = N('ShaderNodeMath'); iv.operation = 'SUBTRACT'; iv.inputs[0].default_value = 1; L(uv.outputs[1], iv.inputs[1]); L(iv.outputs[0], p.inputs[0]); p.inputs[1].default_value = 1.7
    k = N('ShaderNodeMath'); k.operation = 'MULTIPLY'; L(p.outputs[0], k.inputs[0]); L(ns.outputs[0], k.inputs[1]); g = N('ShaderNodeMath'); g.operation = 'MULTIPLY'; g.inputs[1].default_value = .50; fw = N('ShaderNodeLayerWeight'); fw.inputs[0].default_value = .5; fi = N('ShaderNodeMath'); fi.operation = 'SUBTRACT'; fi.inputs[0].default_value = 1; L(fw.outputs[1], fi.inputs[1]); fm = N('ShaderNodeMath'); fm.operation = 'MULTIPLY'; L(k.outputs[0], fm.inputs[0]); L(fi.outputs[0], fm.inputs[1]); L(fm.outputs[0], g.inputs[0]); L(g.outputs[0], em.inputs[1]); L(t.outputs[0], add.inputs[0]); L(em.outputs[0], add.inputs[1]); L(add.outputs[0], o.inputs[0]); return m
def aura(x, y, s, hgt):
    for r, h in ((.84, .72), (.90, .45), (.94, 1)):
        n = 40; V = [(x + r * s * math.cos(t), y + r * s * math.sin(t), k * h * hgt) for k in (0, 1) for t in np.linspace(0, 2 * math.pi, n + 1)]; mesh(V, [(j, j + 1, n + 2 + j, n + 1 + j) for j in range(n)], [AURA], None, np.array([(j / n, 1 - k) for k in (0, 1) for j in range(n + 1)]))
AURA = auramat()
def picmat(f):                                              # the picture lights itself, so it reads in the dark
    m = bpy.data.materials.new('card'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); o, e, t = nt.nodes.new('ShaderNodeOutputMaterial'), nt.nodes.new('ShaderNodeEmission'), nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f); e.inputs[1].default_value = 1.05; nt.links.new(t.outputs[0], e.inputs[0]); nt.links.new(e.outputs[0], o.inputs[0]); return m
FRONT, BACK = picmat(os.path.join(FACES, CARD + '.png')), picmat(os.path.join(FACES, 'back.png'))
def flycard(x, y, z, hgt, turn):                            # two pictures back to back
    w = hgt * 256 / 352; u = np.array((math.cos(turn), math.sin(turn), 0)); n = np.array((math.sin(turn), -math.cos(turn), 0)); V, F, UV = [], [], []
    for k, s in ((0, 1), (1, -1)):
        for a, c in ((-1, 0), (1, 0), (1, 1), (-1, 1)): V.append(np.array((x, y, z)) + s * a * w / 2 * u + (0, 0, c * hgt) + s * .006 * n); UV.append(((a + 1) / 2, 1 - c))
        F.append(tuple(range(k * 4, k * 4 + 4)))
    mesh(V, F, [FRONT, BACK], [0, 1], np.array(UV))
'''
src = src.replace('#CHEST#', NEW); L = src.split('\n'); out = []
for l in L:
    if l.startswith(('crest(', 'up = np.array', 'B0, B1 =', 'card(', 'for _ in range(14)')): continue
    if l.startswith('C1 = chest'): l = 'C1 = chest(147, -2.25, 0, -math.pi / 2 + .25); CM = chest(149, .05, .05, -math.pi / 2 + .05); C2 = chest(149, 2.35, .1, -math.pi / 2 - .22); aura(-2.25, 0, 1.1, 2.9)'
    if l.startswith('for c_, pw in'): l = 'ZM = CM([(0, 0, .30)])[0]; flycard(ZM[0], ZM[1] - .05, .62, .78, -.85); flycard(Z[0], Z[1] - .1, 1.55, .98, -.10)\n' + l.replace('((Z, 60), (Z + (0, -.1, .55), 26))', '((Z, 40), (ZM, 60), (ZM + (0, -.1, .55), 22), (Z + (0, -.25, 1.9), 9), (np.array((-2.3, 0, 2.0)), 22), (np.array((-2.3, -1.25, .35)), 9))')
    if l.startswith('for _ in range(26)'): l = l.replace('star((Z', 'B_ = (Z, ZM)[_ % 2]; star((B_').replace('Z[1]', 'B_[1]').replace('range(26)', 'range(70)').replace('2.0)', '2.7)')
    if l.startswith('for x, y, r_ in'): l = l.replace('(-3.1, .9, .55), (3.2, 1.0, .6)', '(-4.3, .9, .55), (4.3, 1.0, .6)').replace('(0, 1.45, .42), ', '').replace('(-2.75, -.6, .22), (2.95, -.75, .2), (.05, -.25, .13)', '(-1.15, -.5, .14), (3.9, -.75, .2)')
    if l.startswith('c = bpy.data.cameras'): l = l.replace('c.lens = 46', 'c.lens = 36').replace('(0, -5.6, 2.15)', '(0, -7.0, 2.3)').replace('(0, 0, .80)', '(0, 0, 1.18)')
    out.append(l)
src = '\n'.join(out); src = src.replace('S.render.resolution_x, S.render.resolution_y = 1400, 820', 'S.render.resolution_x, S.render.resolution_y = 1600, 820')
exec(src)
