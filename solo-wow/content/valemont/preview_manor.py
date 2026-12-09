"""Render Valemont Manor from the files actually written (WMO groups with their textures and UVs, the doodad list),
over the flattened island, to check the export before it goes into the game."""
import bpy, numpy as np, math, os, sys, json, struct, glob
from mathutils import Vector, Matrix
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, '/tmp/wmo'); import wmoread, m2x
M = json.load(open('/tmp/wmo/out/manor.json')); PL = M['plateau']
scn = bpy.context.scene; scn.render.engine = 'CYCLES'; scn.cycles.samples = int(os.environ.get('SPP', '24')); scn.cycles.use_denoising = True
scn.render.resolution_x, scn.render.resolution_y = 1280, 800; scn.render.resolution_percentage = int(os.environ.get('PCT', '100'))
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
w = bpy.data.worlds.new('w'); scn.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.45, 0.48, 0.62, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.9
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sun.data.energy = 3.2; sun.rotation_euler = (0.75, 0.15, -2.3); scn.collection.objects.link(sun)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); scn.collection.objects.link(cam); scn.camera = cam; cam.data.clip_end = 3000
TEXC = {}
def texmat(path, flags, blend):
    key = (path, flags, blend)
    if key in TEXC: return TEXC[key]
    m = bpy.data.materials.new(os.path.basename(path)); m.use_nodes = True; nt = m.node_tree; pb = nt.nodes['Principled BSDF']; pb.inputs['Roughness'].default_value = 0.85
    png = '/tmp/wmo/vm_tex/' + path.split('\\')[-1].rsplit('.', 1)[0] + '.png'
    if os.path.exists(png):
        im = nt.nodes.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(png); nt.links.new(im.outputs['Color'], pb.inputs['Base Color'])
        if blend: nt.links.new(im.outputs['Alpha'], pb.inputs['Alpha'])
        if flags & 1: nt.links.new(im.outputs['Color'], pb.inputs['Emission Color']); pb.inputs['Emission Strength'].default_value = 1.5
    else: pb.inputs['Base Color'].default_value = (0.25, 0.24, 0.27, 1)    # an original game texture (not recoloured): plain stone grey here
    TEXC[key] = m; return m
# ---------------- the WMO, read back from disk ----------------
D = '/tmp/wmo/out/World/wmo/Azeroth/Buildings/Valemont/'
rb = open(D + 'ValemontManor.wmo', 'rb').read(); motx = {}; momt = []
for tag, p in wmoread.chunks(rb):
    if tag == 'MOTX': motx = wmoread.strtab(p)
    if tag == 'MOMT': momt = [struct.unpack_from('<III I', p, i * 64) for i in range(len(p) // 64)]
for f in sorted(glob.glob(D + 'ValemontManor_*.wmo')):
    gb = open(f, 'rb').read(); g = {}
    for tag, p in wmoread.chunks(gb):
        if tag != 'MOGP': continue
        for t2, q in wmoread.chunks(p, 0x44):
            if t2 == 'MOVT': g['v'] = np.frombuffer(q, '<f4').reshape(-1, 3)
            if t2 == 'MOVI': g['i'] = np.frombuffer(q, '<u2').reshape(-1, 3)
            if t2 == 'MOTV': g['uv'] = np.frombuffer(q, '<f4').reshape(-1, 2)
            if t2 == 'MOPY': g['py'] = np.frombuffer(q, 'u1').reshape(-1, 2)
            if t2 == 'MLIQ': g['liq'] = q
    keep = g['py'][:, 1] != 255; F = g['i'][keep]; mats = g['py'][keep, 1]
    me = bpy.data.meshes.new(os.path.basename(f)); me.from_pydata(g['v'].tolist(), [], F.tolist())
    uv = me.uv_layers.new(); lv = np.array([l.vertex_index for l in me.loops]); u = g['uv'][lv].copy(); u[:, 1] = 1 - u[:, 1]; uv.data.foreach_set('uv', u.ravel())
    used = sorted(set(mats.tolist())); rem = {m: i for i, m in enumerate(used)}
    for m in used: fl, sh, bl, t1 = momt[m]; me.materials.append(texmat(motx.get(t1, ''), fl, bl))
    me.polygons.foreach_set('material_index', np.array([rem[m] for m in mats]))
    me.update(); scn.collection.objects.link(bpy.data.objects.new('g', me))
    if 'liq' in g:
        xv, yv, xt, yt = struct.unpack_from('<4I', g['liq']); bx, by, bz = struct.unpack_from('<3f', g['liq'], 16); st = 533.3333 / 128
        tf = g['liq'][30 + xv * yv * 8:]; vv = [(bx + i * st, by + j * st, bz) for j in range(yv) for i in range(xv)]
        ff = [(j * xv + i, j * xv + i + 1, (j + 1) * xv + i + 1, (j + 1) * xv + i) for j in range(yt) for i in range(xt) if tf[j * xt + i] & 0xF != 0xF]
        wm = bpy.data.meshes.new('water'); wm.from_pydata(vv, [], ff); wmat = bpy.data.materials.new('water'); wmat.use_nodes = True
        wmat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.05, 0.12, 0.16, 1); wmat.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.05
        wm.materials.append(wmat); scn.collection.objects.link(bpy.data.objects.new('water', wm))
# ---------------- terrain (the flattened island, as the ADT step will make it) and the lake ----------------
from scipy import ndimage
I = np.load('/tmp/island.npz'); H = I['H'].copy(); big = I['big']
WX = lambda r: (32 - 48 - r / 128) * 533.3333; WY = lambda c: (32 - 33 - c / 128) * 533.3333
CX, CY = M['origin'][0], M['origin'][1]; dist = ndimage.distance_transform_edt(big); blend = np.clip((dist - 1) / 5.0, 0, 1)
H = np.where(big, H * (1 - blend) + PL * blend, H)
gx = np.array([[WX(r) - CX for r in range(384)]]).T; gy = np.array([[WY(c) - CY for c in range(384)]]); gd = np.hypot(gx - M['garden'][0], gy - M['garden'][1])
H = np.where(gd < M['pond_r'] + 2, H - 3.0 * np.clip((M['pond_r'] + 2 - gd) / 4, 0, 1), H)
rr, cc = np.where(big); R0, R1, C0, C1 = rr.min() - 22, rr.max() + 23, cc.min() - 22, cc.max() + 23; h = H[R0:R1, C0:C1]; nr, nc = h.shape
VV = [(WX(R0 + i) - CX, WY(C0 + j) - CY, h[i, j]) for i in range(nr) for j in range(nc)]
FF = [(i * nc + j, i * nc + j + 1, (i + 1) * nc + j + 1, (i + 1) * nc + j) for i in range(nr - 1) for j in range(nc - 1)]
me = bpy.data.meshes.new('terrain'); me.from_pydata(VV, [], FF); [setattr(p, 'use_smooth', True) for p in me.polygons]
gm = bpy.data.materials.new('grass'); gm.use_nodes = True; gm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.05, 0.09, 0.03, 1); me.materials.append(gm)
scn.collection.objects.link(bpy.data.objects.new('terrain', me))
bpy.ops.mesh.primitive_plane_add(size=900, location=(0, 0, M['level'])); bpy.context.object.data.materials.append(bpy.data.materials['water'] if 'water' in bpy.data.materials else gm)
# ---------------- the doodads, at the recorded origin / yaw / scale ----------------
NPZ = {}
def npz_for(path):
    if path in NPZ: return NPZ[path]
    out = '/tmp/wmo/pv_%d.npz' % len(NPZ)
    try: m2x.extract(path, out); NPZ[path] = np.load(out)
    except Exception as e: NPZ[path] = None
    return NPZ[path]
DCOL = {}
for d in M['doodads']:
    z = npz_for(d['path'])
    if z is None: continue
    key = d['path']
    if key not in DCOL:
        mm = bpy.data.materials.new('d'); mm.use_nodes = True; l = key.lower()
        col = (0.07, 0.09, 0.05) if 'tree' in l else (0.5, 0.2, 0.6) if 'flower' in l else (0.6, 0.45, 0.2) if any(k in l for k in ('candel', 'chandel')) else (0.25, 0.15, 0.12)
        mm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*col, 1); DCOL[key] = mm
    me = bpy.data.meshes.new('dd'); me.from_pydata(z['V'].tolist(), [], z['F'].tolist()); me.materials.append(DCOL[key])
    o = bpy.data.objects.new('dd', me); scn.collection.objects.link(o)
    o.matrix_world = Matrix.Translation(d['pos']) @ Matrix.Rotation(d['yaw'], 4, 'Z') @ Matrix.Diagonal((d['scale'],) * 3 + (1,))
DZ = np.load('/tmp/wmo/props/MonestaryBossDoor.npz'); dmat = bpy.data.materials.new('door'); dmat.use_nodes = True; dmat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.2, 0.08, 0.05, 1)
for d in M.get('doors', []):
    Z_ = np.load('/tmp/wmo/props/door_%s.npz' % d['model'].upper()) if d['model'] != 'MonestaryBossDoor' else DZ
    me = bpy.data.meshes.new('door'); me.from_pydata(Z_['V'].tolist(), [], Z_['F'].tolist()); me.materials.append(dmat)
    o = bpy.data.objects.new('door', me); scn.collection.objects.link(o); o.matrix_world = Matrix.Translation((d['x'], d['y'], d['z'])) @ Matrix.Rotation(d['yaw'], 4, 'Z') @ Matrix.Diagonal((d['scale'],) * 3 + (1,))
# ---------------- shots ----------------
try: ft = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 26)
except Exception: ft = None
shots = []; F0 = M['hall_floor']; CQ = M['cq']
def shot(label, loc, tgt, fov):
    cam.location = loc; cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); cam.data.angle = math.radians(fov)
    pth = '/tmp/wmo/pv_%d.png' % len(shots); scn.render.filepath = pth; bpy.ops.render.render(write_still=True)
    im = Image.open(pth).convert('RGB').resize((1280, 800)); dr = ImageDraw.Draw(im); dr.rectangle((0, 0, 1280, 40), fill=(20, 15, 25)); dr.text((12, 6), label, fill=(255, 255, 255), font=ft); shots.append(im)
L4 = bpy.data.lights.new('in4', 'POINT'); L4.energy = 2500; lo4 = bpy.data.objects.new('in4', L4); lo4.location = (10, -48, PL + 6); scn.collection.objects.link(lo4)
L5 = bpy.data.lights.new('in5', 'POINT'); L5.energy = 2500; lo5 = bpy.data.objects.new('in5', L5); lo5.location = (45, 6, PL + 6); scn.collection.objects.link(lo5)
L = bpy.data.lights.new('in', 'POINT'); L.energy = 9000; lo = bpy.data.objects.new('in', L); lo.location = (0, 0, F0 + 9); scn.collection.objects.link(lo)
Cc = json.load(open('/tmp/wmo/out/coords.json')); nx, ny, nz_ = Cc['neli'][0] - CX, Cc['neli'][1] - CY, Cc['neli'][2]; bx, by = Cc['bed'][0] - CX, Cc['bed'][1] - CY
L2 = bpy.data.lights.new('in2', 'POINT'); L2.energy = 4000; lo2 = bpy.data.objects.new('in2', L2); lo2.location = (nx - 3, ny, nz_ + 5); scn.collection.objects.link(lo2)
inside = [('Entrance hall', (-CQ + 3, 0.01, F0 + 2.4), (CQ, 0, F0 + 6.5), 78), ("Neli's bedroom (her spot and the canopy bed)", (nx + 7, ny + 3, nz_ + 3.0), (bx, by, nz_ + 1.0), 75)]
outside = [('From the gate (game files, real textures)', (-150, -60, PL + 40), (0, 0, PL), 60), ('Aerial, from the north-east', (190, 150, PL + 160), (0, 0, PL), 55)]
if os.environ.get('SHOTS') == 'doors':
    for s in [('Front entrance: the manor doors', (-CQ - 22, -6, PL + 5), (-CQ, 0, PL + 5), 55), ('Inside the hall: the doors to the passages (main house, Neli\'s wing)', (-8, 10, F0 + 3), (CQ, -8, F0 + 4), 80),
              ("Passage to Neli's wing: the runner back toward the hall door", (10.6, -60.5, PL + 2.6), (3.0, -28, PL + 3.2), 70), ("Passage to Neli's wing: the wing's door", (10.4, -50, PL + 2.6), (10.7, -70, PL + 3.6), 72), ('Passage to the main house, looking back at the hall door', (52, 9, PL + 2.6), (CQ, 0, PL + 3.5), 70), ('Passage to the tower: the tower door', (0.3, 31.5, PL + 2.6), (0, 50, PL + 3.6), 72)]: shot(*s)
elif os.environ.get('SHOTS') == 'junctionA':
    L3 = bpy.data.lights.new('in3', 'POINT'); L3.energy = 3000; lo3 = bpy.data.objects.new('in3', L3); lo3.location = (10.75, -58, PL + 6); scn.collection.objects.link(lo3)
    for s in [("Passage to Neli's wing, looking into the wing", (10.4, -56.5, PL + 2.4), (10.75, -80, PL + 2.0), 74), ("The join from outside (passage roof meets the wing)", (38, -42, PL + 22), (10.75, -66, PL + 4), 55)]: shot(*s)
else:
    for s in (outside + inside if os.environ.get('SHOTS', 'all') == 'all' else outside): shot(*s)
S = Image.new('RGB', (2560, 800 * ((len(shots) + 1) // 2)))
for i, im in enumerate(shots): S.paste(im, ((i % 2) * 1280, (i // 2) * 800))
S.save('/tmp/wmo/preview_manor.png'); print('DONE')
