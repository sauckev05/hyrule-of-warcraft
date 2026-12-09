# M2 -> Blender: opens a Neli-style M2 (Neli<Look>.m2, or Vanessa made from it) as an editable Blender scene.
#   python3 blender_import.py <model.m2> <out.blend> [<folder with its .blp textures>]
# - 'Rig': an armature, one bone per M2 bone (b000, b001, ...), rest pose at the pivots with no rotation, so a pose bone's
#   location / rotation (quaternion) / scale are exactly the M2 keys;
# - one mesh per batch ('batch_00_Face', ...), skinned to the rig through vertex groups, with the file's normals and UVs;
# - one Action per sequence ('seq_00_aid0', ...), keys at the file's own times (30 frames a second, fractional frames);
# - everything else the file holds (lookups, colours, transparency, attachments, the portrait camera) is kept in the text
#   block 'm2_extra' and per-object properties, so blender_export.py writes the same file back.
import bpy, sys, os, json, base64, io, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import m2io
FPS = 30.0

def bname(i): return 'b%03d' % i

def channelbag(act):
    """the action's F-curve container (Blender 4.4+ layered actions; older ones keep act.fcurves)"""
    if hasattr(act, 'fcurves') and not hasattr(act, 'slots'): return act
    slot = act.slots[0] if len(act.slots) else act.slots.new('OBJECT', 'Rig')
    layer = act.layers[0] if len(act.layers) else act.layers.new('Layer')
    strip = layer.strips[0] if len(layer.strips) else layer.strips.new(type='KEYFRAME')
    return strip.channelbag(slot, ensure=True)

def tr_json(t):
    return dict(interp=t['interp'], gseq=t['gseq'], fmt=t['fmt'], seq=[[[k, (list(v) if hasattr(v, '__len__') else v)] for k, v in s] for s in t['seq']])

def main(src, out, texdir=None):
    m = m2io.load(src)
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    for a in list(bpy.data.actions): bpy.data.actions.remove(a)
    scn = bpy.context.scene; scn.render.fps = int(FPS)
    # ---- armature
    arm = bpy.data.armatures.new('Rig'); rig = bpy.data.objects.new('Rig', arm); scn.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT')
    eb = []
    for i, bn in enumerate(m['bones']):
        e = arm.edit_bones.new(bname(i)); p = bn['pivot']; e.head = p; e.tail = (p[0], p[1] + 0.02, p[2]); e.roll = 0.0; eb.append(e)
    for i, bn in enumerate(m['bones']):
        if bn['parent'] >= 0: eb[i].parent = eb[bn['parent']]; eb[i].use_connect = False
    bpy.ops.object.mode_set(mode='OBJECT')
    for i, bn in enumerate(m['bones']):
        b = arm.bones[bname(i)]; b['m2_index'] = i; b['m2_key'] = bn['key']; b['m2_flags'] = bn['flags']; b['m2_sub'] = bn['sub']
        b['m2_interp'] = [bn[c]['interp'] for c in 'TRS']; b['m2_gseq'] = [bn[c]['gseq'] for c in 'TRS']
        rig.pose.bones[bname(i)].rotation_mode = 'QUATERNION'
    # ---- textures (decoded for viewing; the file keeps its own .blp names)
    imgs = {}
    if texdir:
        from PIL import Image
        for t in m['textures']:
            fn = t['name'].split('\\')[-1]; p = os.path.join(texdir, fn)
            if os.path.exists(p):
                png = os.path.join(os.path.dirname(os.path.abspath(out)), 'textures', fn[:-4] + '.png'); os.makedirs(os.path.dirname(png), exist_ok=True)
                Image.open(p).convert('RGBA').save(png); imgs[t['name']] = bpy.data.images.load(png)
    # ---- one mesh per batch
    V = m['verts']
    for k, s in enumerate(m['subs']):
        u = s['unit']; tex = m['textures'][m['tex_lookup'][u[8]]]['name']; page = tex.split('\\')[-1][:-4].split('_')[-1]
        vv = V[s['v0']:s['v0'] + s['vn']]
        me = bpy.data.meshes.new('batch_%02d_%s' % (k, page)); me.from_pydata(vv['p'].tolist(), [], s['tris'].tolist()); me.update()
        uvl = me.uv_layers.new(name='UVMap'); lv = np.array([l.vertex_index for l in me.loops]); uvs = vv['uv'][lv].astype(np.float64).copy(); uvs[:, 1] = 1 - uvs[:, 1]
        uvl.data.foreach_set('uv', uvs.ravel())
        uv2 = me.uv_layers.new(name='UV2'); u2 = vv['uv2'][lv].astype(np.float64).copy(); u2[:, 1] = 1 - u2[:, 1]; uv2.data.foreach_set('uv', u2.ravel())
        for pl in me.polygons: pl.use_smooth = True
        n = vv['n'].astype(np.float64); n = n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-12)
        me.normals_split_custom_set_from_vertices(n.tolist())
        ob = bpy.data.objects.new(me.name, me); scn.collection.objects.link(ob); ob.parent = rig
        mod = ob.modifiers.new('Rig', 'ARMATURE'); mod.object = rig
        used = sorted({int(j) for row in zip(vv['j'], vv['w']) for j, w in zip(*row) if w > 0})
        groups = {j: ob.vertex_groups.new(name=bname(j)) for j in used}
        for vi, (js, ws) in enumerate(zip(vv['j'], vv['w'])):
            for j, w in zip(js, ws):
                if w > 0: groups[int(j)].add([vi], w / 255.0, 'ADD')
        ob['m2_batch'] = k; ob['m2_mesh'] = list(s['mesh']); ob['m2_unit'] = list(u); ob['m2_texture'] = tex
        rf = m['render_flags'][u[5]]; ob['m2_render_flags'] = rf[0]; ob['m2_blend'] = rf[1]
        ob['m2_vprops'] = m['vprops'][s['v0']:s['v0'] + s['vn']].ravel().tolist()
        mat = bpy.data.materials.new('%s_rf%d' % (page, u[5])); mat.use_nodes = True
        if tex in imgs:
            nt = mat.node_tree; t_ = nt.nodes.new('ShaderNodeTexImage'); t_.image = imgs[tex]; pb = nt.nodes['Principled BSDF']
            nt.links.new(t_.outputs['Color'], pb.inputs['Base Color'])
            if rf[1] >= 1: nt.links.new(t_.outputs['Alpha'], pb.inputs['Alpha'])
        me.materials.append(mat)
    # ---- one action per sequence
    rig.animation_data_create()
    for si, sq in enumerate(m['seqs']):
        act = bpy.data.actions.new('seq_%02d_aid%d' % (si, sq['aid'])); act.use_fake_user = True
        for key in ('aid', 'speed', 'blend', 'flags', 'freq', 'pad', 'sub'): act['m2_' + key] = sq[key]
        act['m2_index'] = si; act['m2_dur_ms'] = int(round(sq['dur'] * 1000)); act['m2_loops'] = sq['loops']
        act['m2_bounds'] = list(sq['bounds']); act['m2_rep'] = list(sq['rep']); act['m2_next'] = list(sq['next'])
        for i, bn in enumerate(m['bones']):
            pbn = 'pose.bones["%s"]' % bname(i)
            for ch, path, n_, fix in (('T', 'location', 3, None), ('R', 'rotation_quaternion', 4, 'q'), ('S', 'scale', 3, None)):
                keys = bn[ch]['seq'][si]
                if not keys: continue
                cb = channelbag(act); curves = [cb.fcurves.new(pbn + '.' + path, index=c) for c in range(n_)]
                for c, fc in enumerate(curves):
                    fc.keyframe_points.add(len(keys))
                    for kk, (t, v) in enumerate(keys):
                        val = (v[3], v[0], v[1], v[2])[c] if fix == 'q' else v[c]
                        kp = fc.keyframe_points[kk]; kp.co = (t / 1000.0 * FPS, val); kp.interpolation = 'LINEAR' if bn[ch]['interp'] == 1 else 'CONSTANT'
                    fc.update()
    extra = dict(name=m['name'], seq_lookup=m['seq_lookup'], play_lookup=[list(p) for p in m['play_lookup']], key_lookup=m['key_lookup'],
                 vlookup=m['vlookup'].tolist(), view_bones=m['view_bones'], textures=m['textures'], render_flags=[list(r) for r in m['render_flags']],
                 colors=[dict(rgb=tr_json(c['rgb']), alpha=tr_json(c['alpha'])) for c in m['colors']], transparency=[tr_json(t) for t in m['transparency']],
                 tex_replace=m['tex_replace'], bone_lookup=m['bone_lookup'], tex_lookup=m['tex_lookup'], tu_lookup=m['tu_lookup'],
                 trans_lookup=m['trans_lookup'], uv_lookup=m['uv_lookup'], bounds=[list(b) for b in m['bounds']], attachments=[dict(a, pos=list(a['pos'])) for a in m['attachments']],
                 attach_lookup=m['attach_lookup'], camera_lookup=m['camera_lookup'],
                 cameras=[dict(raw=base64.b64encode(c['raw']).decode(), tracks=[[off, n_t, base64.b64encode(tb).decode(), n_v, base64.b64encode(vb).decode()] for off, n_t, tb, n_v, vb in c['tracks']]) for c in m['cameras']])
    txt = bpy.data.texts.new('m2_extra'); txt.write(json.dumps(extra))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(out))
    print('IMPORTED', src, '->', out, len(m['bones']), 'bones', len(m['subs']), 'batches', len(m['seqs']), 'sequences')

if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    main(a[0], a[1], a[2] if len(a) > 2 else None)
