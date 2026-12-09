# Blender -> M2: writes the scene blender_import.py made (after any edits) back as a vanilla M2.
#   python3 blender_export.py <scene.blend> <out.m2>
# Bones: the 'Rig' armature (order = bone property m2_index, new bones after them in creation order; pivot = head).
# Sequences: every Action with m2_aid (order = m2_index, new ones after; length = m2_dur_ms, or its last key).
# Keys: each pose bone's location / rotation_quaternion / scale keyframes, at their own times.
# Batches: every mesh with m2_batch (order = m2_batch), its vertices, triangles, UVs, normals and vertex-group weights
# (the four strongest bones). Everything else comes from the 'm2_extra' text block.
import bpy, sys, os, json, base64, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import m2io
FPS = 30.0

def fcurves(act):
    if hasattr(act, 'fcurves') and not hasattr(act, 'slots'): return list(act.fcurves)
    out = []
    for layer in act.layers:
        for strip in layer.strips:
            for slot in act.slots:
                cb = strip.channelbag(slot)
                if cb: out += list(cb.fcurves)
    return out

def tr_from_json(t):
    return dict(interp=t['interp'], gseq=t['gseq'], fmt=t['fmt'], seq=[[(k, tuple(v) if isinstance(v, list) else v) for k, v in s] for s in t['seq']])

def main(src, out):
    bpy.ops.wm.open_mainfile(filepath=os.path.abspath(src))
    ex = json.loads(bpy.data.texts['m2_extra'].as_string()); rig = bpy.data.objects['Rig']; arm = rig.data
    bones = sorted(arm.bones, key=lambda b: (b.get('m2_index', 10 ** 6), list(arm.bones).index(b)))
    idx = {b.name: i for i, b in enumerate(bones)}
    acts = sorted([a for a in bpy.data.actions if 'm2_aid' in a], key=lambda a: (a.get('m2_index', 10 ** 6), a.name))
    seqs = []
    for a in acts:
        curves = fcurves(a); last = max((kp.co[0] for fc in curves for kp in fc.keyframe_points), default=0.0)
        dur = a['m2_dur_ms'] if 'm2_dur_ms' in a else int(round(last / FPS * 1000))
        seqs.append(dict(aid=int(a['m2_aid']), sub=int(a.get('m2_sub', 0)), dur=dur / 1000.0, speed=float(a.get('m2_speed', 0.0)), flags=int(a.get('m2_flags', 0)),
                         loops=bool(a.get('m2_loops', False)), freq=int(a.get('m2_freq', 32767)), pad=int(a.get('m2_pad', 0)), rep=tuple(a.get('m2_rep', (0, 0))),
                         blend=int(a.get('m2_blend', 250)), bounds=tuple(a.get('m2_bounds', (0, 0, 0, 0, 0, 0, 0))), next=tuple(a.get('m2_next', (-1, 0)))))
    # keys: per action, per bone channel, the keyframe times (frames -> ms) and the values there
    per_act = []
    for a in acts:
        d = {}
        for fc in fcurves(a):
            p = fc.data_path
            if not p.startswith('pose.bones["'): continue
            bn = p.split('"')[1]; ch = p.rsplit('.', 1)[1]
            d.setdefault((bn, ch), {})[fc.array_index] = fc
        per_act.append(d)
    mb = []
    for i, b in enumerate(bones):
        par = idx[b.parent.name] if b.parent else -1
        interp = list(b.get('m2_interp', [1, 1, 1])); gseq = list(b.get('m2_gseq', [-1, -1, -1]))
        tracks = {}
        for c, (ch, path, n_, fmt) in enumerate((('T', 'location', 3, '<3f'), ('R', 'rotation_quaternion', 4, '<4f'), ('S', 'scale', 3, '<3f'))):
            per = []
            for d in per_act:
                comp = d.get((b.name, path))
                if not comp: per.append([]); continue
                frames = sorted({round(kp.co[0], 6) for fc in comp.values() for kp in fc.keyframe_points})
                keys = []
                for f in frames:
                    vals = []
                    for k in range(n_):
                        fc = comp.get(k)
                        if fc is None: vals.append((1.0 if (path == 'scale' or (path == 'rotation_quaternion' and k == 0)) else 0.0)); continue
                        hit = [kp.co[1] for kp in fc.keyframe_points if abs(kp.co[0] - f) < 1e-6]
                        vals.append(hit[0] if hit else fc.evaluate(f))
                    if path == 'rotation_quaternion': vals = [vals[1], vals[2], vals[3], vals[0]]
                    keys.append((int(round(f / FPS * 1000)), tuple(float(np.float32(v)) for v in vals)))
                per.append(keys)
            tracks[ch] = dict(interp=interp[c], gseq=gseq[c], fmt=fmt, seq=per)
        mb.append(dict(key=int(b.get('m2_key', -1)), flags=int(b.get('m2_flags', 0)), parent=par, sub=int(b.get('m2_sub', 0)),
                       pivot=tuple(float(np.float32(x)) for x in b.head_local), T=tracks['T'], R=tracks['R'], S=tracks['S']))
    # geometry
    obs = sorted([o for o in bpy.data.objects if o.type == 'MESH' and 'm2_batch' in o], key=lambda o: o['m2_batch'])
    V = []; subs = [None] * len(obs); props = []
    vorder = sorted(range(len(obs)), key=lambda k: (int(round(obs[k]['m2_mesh'][2])) if 'm2_mesh' in obs[k] else 10 ** 9, k))   # vertices in the file's own order
    for k_ in vorder:
        o = obs[k_]
        me = o.data; v0 = len(V); nv = len(me.vertices)
        gname = {g.index: g.name for g in o.vertex_groups}
        uv = me.uv_layers['UVMap'].data; uv2 = me.uv_layers['UV2'].data if 'UV2' in me.uv_layers else None
        first = {}
        for l in me.loops: first.setdefault(l.vertex_index, l.index)
        try: cn = [tuple(c.vector) for c in me.corner_normals]
        except Exception: me.calc_normals_split(); cn = [tuple(l.normal) for l in me.loops]
        for v in me.vertices:
            ws = sorted(((g.weight, idx[gname[g.group]]) for g in v.groups if g.weight > 0 and gname[g.group] in idx), key=lambda x: -x[0])[:4]
            tot = sum(w for w, _ in ws) or 1.0
            q = [int(round(w / tot * 255)) for w, _ in ws]
            if q: q[0] += 255 - sum(q)
            js = [j for _, j in ws] + [0] * (4 - len(ws)); q += [0] * (4 - len(q))
            li = first.get(v.index, 0); u_ = uv[li].uv; u2 = uv2[li].uv if uv2 else (0.0, 0.0)
            V.append((tuple(v.co), tuple(q), tuple(js), cn[li] if cn else (0, 0, 1), (u_[0], 1 - u_[1]), (u2[0], 1 - u2[1])))
        tris = np.array([list(p.vertices) for p in me.polygons], np.int64)
        assert tris.shape[1] == 3, '%s: triangles only' % o.name
        mh = list(o['m2_mesh']); mh = [int(round(x)) for x in mh[:10]] + [float(x) for x in mh[10:]]
        subs[k_] = dict(mesh=mh, unit=[int(x) for x in o['m2_unit']], v0=v0, vn=nv, tris=tris)
        vp = list(o.get('m2_vprops', [])); props += vp if len(vp) == 4 * nv else [0] * (4 * nv)
    verts = np.zeros(len(V), m2io.VDT)
    for i, (p, w, j, n, u, u2) in enumerate(V): verts[i] = (p, w, j, n, u, u2)
    m = dict(name=ex['name'], seqs=seqs, seq_lookup=ex['seq_lookup'], play_lookup=[tuple(p) for p in ex['play_lookup']], bones=mb, key_lookup=ex['key_lookup'],
             verts=verts, vlookup=np.arange(len(V)) if len(ex['vlookup']) != len(V) else np.array(ex['vlookup']), vprops=np.array(props, 'u1').reshape(-1, 4),
             view_bones=len(mb), subs=subs, colors=[dict(rgb=tr_from_json(c['rgb']), alpha=tr_from_json(c['alpha'])) for c in ex['colors']],
             textures=ex['textures'], transparency=[tr_from_json(t) for t in ex['transparency']], tex_replace=ex['tex_replace'],
             render_flags=[tuple(r) for r in ex['render_flags']], bone_lookup=list(range(len(mb))) if len(ex['bone_lookup']) != len(mb) else ex['bone_lookup'],
             tex_lookup=ex['tex_lookup'], tu_lookup=ex['tu_lookup'], trans_lookup=ex['trans_lookup'], uv_lookup=ex['uv_lookup'],
             bounds=[tuple(b) for b in ex['bounds']], attachments=[dict(a, pos=tuple(a['pos'])) for a in ex['attachments']], attach_lookup=ex['attach_lookup'],
             camera_lookup=ex['camera_lookup'],
             cameras=[dict(raw=base64.b64decode(c['raw']), tracks=[(t[0], t[1], base64.b64decode(t[2]), t[3], base64.b64decode(t[4])) for t in c['tracks']]) for c in ex['cameras']])
    for s in m['subs']: s['mesh'][6] = len(mb)               # each batch may use every bone
    m2io.save(m, out); print('EXPORTED', src, '->', out, len(mb), 'bones', len(subs), 'batches', len(seqs), 'sequences', len(V), 'vertices')

if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    main(a[0], a[1])
