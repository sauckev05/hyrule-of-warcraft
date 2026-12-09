# m2io: read and write Neli-style vanilla (v256) M2 models - the files build_m2.py wrote, and any model made from them
# (Vanessa on Neli's skeleton). Pure Python + numpy, no Blender. The model is a plain dict:
#   name, seqs (anim id, loops, speed, blend, duration, raw fields), seq_lookup, play_lookup,
#   bones (key id, flags, parent, pivot, T/R/S tracks), key_lookup, verts (structured array: p w j n uv uv2),
#   subs (per batch: vertex range, triangles, texture unit fields), textures, render_flags, colors, transparency,
#   lookups, bounds, attachments, attach_lookup, cameras (raw), camera_lookup.
# A track is {'interp', 'gseq', 'seq': [[(ms from sequence start, value), ...] for each sequence]}.
# save() lays the sequences end to end 500 ms apart (as build_m2.py did) and writes every block back in the same layout.
import struct, numpy as np

VDT = np.dtype([('p', '<f4', 3), ('w', 'u1', 4), ('j', 'u1', 4), ('n', '<f4', 3), ('uv', '<f4', 2), ('uv2', '<f4', 2)])


def _arr(b, o): return struct.unpack_from('<II', b, o)


def _track(b, o, n, fmt, seqs, scale=None):
    interp, gseq = struct.unpack_from('<Hh', b, o)
    nr, orr, nt, ot, nk, ok = struct.unpack_from('<6I', b, o + 4)
    ranges = [struct.unpack_from('<II', b, orr + 8 * k) for k in range(nr)]
    times = struct.unpack_from('<%dI' % nt, b, ot) if nt else ()
    sz = struct.calcsize(fmt)
    vals = [struct.unpack_from(fmt, b, ok + sz * k) for k in range(nk)]
    if n == 1: vals = [v[0] for v in vals]
    per = []
    for si, s in enumerate(seqs):
        keys = []
        if si < len(ranges) and nt:
            a, z = ranges[si]
            if a < nt:
                for k in range(a, min(z, nt - 1) + 1): keys.append((times[k] - s['start'], vals[k]))
        per.append(keys)
    return dict(interp=interp, gseq=gseq, seq=per, fmt=fmt)


def load(path_or_bytes):
    b = path_or_bytes if isinstance(path_or_bytes, (bytes, bytearray)) else open(path_or_bytes, 'rb').read()
    assert b[:4] == b'MD20' and struct.unpack_from('<I', b, 4)[0] == 256, 'not a v256 M2'
    m = {}
    nn, no = _arr(b, 0x08); m['name'] = b[no:no + nn - 1].decode()
    ns, so = _arr(b, 0x1C); seqs = []
    for i in range(ns):
        f = struct.unpack_from('<HHIIfIhHIII', b, so + i * 68); bounds = struct.unpack_from('<7f', b, so + i * 68 + 36); nx = struct.unpack_from('<hH', b, so + i * 68 + 64)
        seqs.append(dict(aid=f[0], sub=f[1], start=f[2], end=f[3], dur=(f[3] - f[2]) / 1000.0, speed=f[4], flags=f[5], loops=f[5] == 0,
                         freq=f[6], pad=f[7], rep=(f[8], f[9]), blend=f[10], bounds=bounds, next=nx))
    m['seqs'] = seqs
    n, o = _arr(b, 0x24); m['seq_lookup'] = list(struct.unpack_from('<%dh' % n, b, o)) if n else []
    n, o = _arr(b, 0x2C); m['play_lookup'] = [struct.unpack_from('<HH', b, o + 4 * i) for i in range(n)]
    nb, bo = _arr(b, 0x34); bones = []
    for i in range(nb):
        r = bo + i * 108; key, fl, par, sub = struct.unpack_from('<iIhH', b, r)
        bones.append(dict(key=key, flags=fl, parent=par, sub=sub, pivot=struct.unpack_from('<3f', b, r + 96),
                          T=_track(b, r + 12, 3, '<3f', seqs), R=_track(b, r + 40, 4, '<4f', seqs), S=_track(b, r + 68, 3, '<3f', seqs)))
    m['bones'] = bones
    n, o = _arr(b, 0x3C); m['key_lookup'] = list(struct.unpack_from('<%dh' % n, b, o)) if n else []
    nv, vo = _arr(b, 0x44); m['verts'] = np.frombuffer(b, VDT, nv, vo).copy()
    nviews, vw = _arr(b, 0x4C); assert nviews == 1
    ni, oi = _arr(b, vw); nt, ot = _arr(b, vw + 8); npr, opr = _arr(b, vw + 16)
    m['vlookup'] = np.frombuffer(b, '<u2', ni, oi).copy(); tris = np.frombuffer(b, '<u2', nt, ot).astype(np.int64)
    m['vprops'] = np.frombuffer(b, 'u1', 4 * npr, opr).copy().reshape(-1, 4)
    nsm, osm = _arr(b, vw + 24); ntu, otu = _arr(b, vw + 32); m['view_bones'] = struct.unpack_from('<I', b, vw + 40)[0]
    smr = [struct.unpack_from('<10H3f', b, osm + 32 * k) for k in range(nsm)]
    tus = [struct.unpack_from('<HHHHhHHHHHHH', b, otu + 24 * k) for k in range(ntu)]
    subs = []; cur = 0
    for k, s in enumerate(smr):                      # build_m2 wrote each batch's indices back to back, in submesh order
        cnt = s[5]; I = tris[cur:cur + cnt] - s[2]; cur += cnt
        subs.append(dict(mesh=s, unit=tus[k], v0=s[2], vn=s[3], tris=I.reshape(-1, 3)))
    assert len(tus) == len(smr), 'one texture unit per batch expected'
    m['subs'] = subs
    n, o = _arr(b, 0x54); m['colors'] = [dict(rgb=_track(b, o + 0x38 * i, 3, '<3f', seqs), alpha=_track(b, o + 0x38 * i + 0x1C, 1, '<h', seqs)) for i in range(n)]
    n, o = _arr(b, 0x5C); tex = []
    for i in range(n):
        t, f, ln, no_ = struct.unpack_from('<IIII', b, o + 16 * i); tex.append(dict(type=t, flags=f, name=b[no_:no_ + ln - 1].decode()))
    m['textures'] = tex
    n, o = _arr(b, 0x64); m['transparency'] = [_track(b, o + 0x1C * i, 1, '<h', seqs) for i in range(n)]
    for key, ofs, fmt in (('tex_replace', 0x7C, 'h'), ('bone_lookup', 0x8C, 'H'), ('tex_lookup', 0x94, 'H'), ('tu_lookup', 0x9C, 'H'),
                          ('trans_lookup', 0xA4, 'H'), ('uv_lookup', 0xAC, 'h'), ('attach_lookup', 0x10C, 'h'), ('camera_lookup', 0x12C, 'h')):
        n, o = _arr(b, ofs); m[key] = list(struct.unpack_from('<%d%s' % (n, fmt), b, o)) if n else []
    n, o = _arr(b, 0x84); m['render_flags'] = [struct.unpack_from('<HH', b, o + 4 * i) for i in range(n)]
    m['bounds'] = (struct.unpack_from('<7f', b, 0xB4), struct.unpack_from('<7f', b, 0xD0))
    n, o = _arr(b, 0x104); m['attachments'] = [dict(id=struct.unpack_from('<I', b, o + 48 * i)[0], bone=struct.unpack_from('<H', b, o + 48 * i + 4)[0],
                                                    pos=struct.unpack_from('<3f', b, o + 48 * i + 8)) for i in range(n)]
    n, o = _arr(b, 0x124); cams = []
    for i in range(n):
        c = o + 0x7c * i; raw = bytearray(b[c:c + 0x7c]); tr = []
        for off, vs in ((0x10, 36), (0x38, 36), (0x60, 12)):
            n_t, o_t, n_v, o_v = struct.unpack_from('<IIII', b, c + off + 12)
            tr.append((off, n_t, bytes(b[o_t:o_t + 4 * n_t]), n_v, bytes(b[o_v:o_v + vs * n_v])))
        cams.append(dict(raw=bytes(raw), tracks=tr))
    m['cameras'] = cams
    return m


class _Buf:
    def __init__(self): self.b = bytearray(0x144)
    def add(self, data, align=16):
        while len(self.b) % align: self.b.append(0)
        o = len(self.b); self.b += data; return o
    def put(self, ofs, fmt, *v): struct.pack_into(fmt, self.b, ofs, *v)


def save(m, path=None):
    H = _Buf()
    def arr(ofs, data, count):
        o = H.add(data) if count else 0; H.put(ofs, '<II', count, o)
    starts = []; cur = 0
    for s in m['seqs']:
        starts.append(cur); cur += int(round(s['dur'] * 1000)) + 500
    def wtrack(ofs, tr):
        fmt = tr['fmt']; H.put(ofs, '<Hh', tr['interp'], tr.get('gseq', -1))
        times, vals, ranges = [], [], []
        for si, keys in enumerate(tr['seq']):
            lo = len(times)
            for t, v in keys: times.append(starts[si] + int(t)); vals.append(v)
            ranges.append((lo, max(lo, len(times) - 1)))
        if not times:
            H.put(ofs + 4, '<6I', 0, 0, 0, 0, 0, 0); return
        ro = H.add(b''.join(struct.pack('<II', *r) for r in ranges)); to = H.add(struct.pack('<%dI' % len(times), *times))
        vo = H.add(b''.join(struct.pack(fmt, *(v if hasattr(v, '__len__') else (v,))) for v in vals))
        H.put(ofs + 4, '<6I', len(ranges), ro, len(times), to, len(vals), vo)
    H.b[0:8] = b'MD20' + struct.pack('<I', 256)
    nm = m['name'].encode() + b'\0'; arr(0x08, nm, len(nm)); H.put(0x10, '<I', 0); H.put(0x14, '<II', 0, 0)
    seqb = b''
    for i, s in enumerate(m['seqs']):
        st = starts[i]; en = st + int(round(s['dur'] * 1000))
        seqb += struct.pack('<HHIIfIhHIII', s['aid'], s.get('sub', 0), st, en, float(s['speed']), 0 if s['loops'] else 1, s.get('freq', 32767), s.get('pad', 0),
                            *s.get('rep', (0, 0)), s['blend'])
        seqb += struct.pack('<7f', *s['bounds']) + struct.pack('<hH', *s.get('next', (-1, 0)))
    arr(0x1C, seqb, len(m['seqs']))
    arr(0x24, struct.pack('<%dh' % len(m['seq_lookup']), *m['seq_lookup']), len(m['seq_lookup']))
    arr(0x2C, b''.join(struct.pack('<HH', *p) for p in m['play_lookup']), len(m['play_lookup']))
    nb = len(m['bones']); bo = H.add(bytes(108 * nb)); H.put(0x34, '<II', nb, bo)
    for i, bn in enumerate(m['bones']):
        r = bo + i * 108; H.put(r, '<iIhH', bn['key'], bn['flags'], bn['parent'], bn.get('sub', 0))
        wtrack(r + 12, bn['T']); wtrack(r + 40, bn['R']); wtrack(r + 68, bn['S']); H.put(r + 96, '<3f', *bn['pivot'])
    arr(0x3C, struct.pack('<%dh' % len(m['key_lookup']), *m['key_lookup']), len(m['key_lookup']))
    V = np.ascontiguousarray(m['verts'], dtype=VDT); arr(0x44, V.tobytes(), len(V))
    vw = H.add(bytes(44)); H.put(0x4C, '<II', 1, vw)
    lk = np.asarray(m['vlookup'], '<u2'); arr(vw + 0, lk.tobytes(), len(lk))
    allt = np.concatenate([(s['tris'].reshape(-1) + s['v0']).astype('<u2') for s in m['subs']]) if m['subs'] else np.zeros(0, '<u2')
    arr(vw + 8, allt.astype('<u2').tobytes(), len(allt))
    pr = np.asarray(m['vprops'], 'u1').reshape(-1); arr(vw + 16, pr.tobytes(), len(pr) // 4)
    smb = b''; tub = b''; i0 = 0
    for k, s in enumerate(m['subs']):
        f = list(s['mesh']); f[2] = s['v0']; f[3] = s['vn']; f[4] = i0 & 0xffff; f[5] = s['tris'].size
        smb += struct.pack('<10H3f', *f); i0 += s['tris'].size
        u = list(s['unit']); u[2] = k; u[3] = k; tub += struct.pack('<HHHHhHHHHHHH', *u)
    arr(vw + 24, smb, len(m['subs'])); arr(vw + 32, tub, len(m['subs'])); H.put(vw + 40, '<I', m['view_bones'])
    co = H.add(bytes(0x38 * len(m['colors']))); H.put(0x54, '<II', len(m['colors']), co if m['colors'] else 0)
    for i, c in enumerate(m['colors']): wtrack(co + 0x38 * i, c['rgb']); wtrack(co + 0x38 * i + 0x1C, c['alpha'])
    to = H.add(bytes(16 * len(m['textures']))); H.put(0x5C, '<II', len(m['textures']), to)
    for i, t in enumerate(m['textures']):
        nb_ = t['name'].encode() + b'\0'; no_ = H.add(nb_, 4); H.put(to + 16 * i, '<IIII', t['type'], t['flags'], len(nb_), no_)
    tro = H.add(bytes(0x1C * len(m['transparency']))); H.put(0x64, '<II', len(m['transparency']), tro)
    for i, t in enumerate(m['transparency']): wtrack(tro + 0x1C * i, t)
    arr(0x7C, struct.pack('<%dh' % len(m['tex_replace']), *m['tex_replace']), len(m['tex_replace']))
    arr(0x84, b''.join(struct.pack('<HH', *r) for r in m['render_flags']), len(m['render_flags']))
    for key, ofs, fmt in (('bone_lookup', 0x8C, 'H'), ('tex_lookup', 0x94, 'H'), ('tu_lookup', 0x9C, 'H'), ('trans_lookup', 0xA4, 'H'), ('uv_lookup', 0xAC, 'h')):
        arr(ofs, struct.pack('<%d%s' % (len(m[key]), fmt), *m[key]), len(m[key]))
    H.put(0xB4, '<7f', *m['bounds'][0]); H.put(0xD0, '<7f', *m['bounds'][1])
    ab = b''
    for a in m['attachments']: ab += struct.pack('<IHH3f', a['id'], a['bone'], 0, *a['pos']) + struct.pack('<Hh6I', 0, -1, 0, 0, 0, 0, 0, 0)
    arr(0x104, ab, len(m['attachments']))
    arr(0x10C, struct.pack('<%dh' % len(m['attach_lookup']), *m['attach_lookup']), len(m['attach_lookup']))
    if m['cameras']:
        c0 = H.add(bytes(0x7c * len(m['cameras']))); H.put(0x124, '<II', len(m['cameras']), c0)
        for i, c in enumerate(m['cameras']):
            co_ = c0 + 0x7c * i; H.b[co_:co_ + 0x7c] = c['raw']
            for off, n_t, tb, n_v, vb in c['tracks']:
                H.put(co_ + off + 4, '<II', 0, 0); t_ = H.add(tb) if n_t else 0; v_ = H.add(vb) if n_v else 0
                H.put(co_ + off + 12, '<IIII', n_t, t_, n_v, v_)
    arr(0x12C, struct.pack('<%dh' % len(m['camera_lookup']), *m['camera_lookup']), len(m['camera_lookup']))
    out = bytes(H.b)
    if path: open(path, 'wb').write(out)
    return out


def compare(a, b, eps=1e-5):
    """differences between two loaded models, as readable lines (empty = the same model)"""
    d = []
    norm = lambda v: v if isinstance(v, (str, int)) else [tuple(x) if hasattr(x, '__len__') else x for x in v]
    for k in ('name', 'seq_lookup', 'play_lookup', 'key_lookup', 'tex_replace', 'bone_lookup', 'tex_lookup', 'tu_lookup', 'trans_lookup',
              'uv_lookup', 'attach_lookup', 'camera_lookup', 'render_flags', 'view_bones'):
        if norm(a[k]) != norm(b[k]): d.append('header ' + k)
    if len(a['seqs']) != len(b['seqs']): d.append('sequence count')
    for i, (x, y) in enumerate(zip(a['seqs'], b['seqs'])):
        if (x['aid'], x['loops'], x['blend'], round(x['dur'], 3)) != (y['aid'], y['loops'], y['blend'], round(y['dur'], 3)): d.append('sequence %d' % i)
    if len(a['bones']) != len(b['bones']): d.append('bone count')
    def tdiff(p, q):
        for s1, s2 in zip(p['seq'], q['seq']):
            if len(s1) != len(s2): return True
            for (t1, v1), (t2, v2) in zip(s1, s2):
                if abs(t1 - t2) > 0 or np.abs(np.asarray(v1, float) - np.asarray(v2, float)).max() > eps: return True
        return p['interp'] != q['interp']
    for i, (x, y) in enumerate(zip(a['bones'], b['bones'])):
        if (x['key'], x['flags'], x['parent']) != (y['key'], y['flags'], y['parent']) or np.abs(np.subtract(x['pivot'], y['pivot'])).max() > eps: d.append('bone %d' % i)
        for ch in 'TRS':
            if tdiff(x[ch], y[ch]): d.append('bone %d %s keys' % (i, ch))
    va, vb = a['verts'], b['verts']
    if len(va) != len(vb): d.append('vertex count %d vs %d' % (len(va), len(vb)))
    else:
        for f, e in (('p', eps), ('n', 0.01), ('uv', eps)):            # Blender keeps custom normals to about 1e-3
            if np.abs(va[f] - vb[f]).max() > e: d.append('vertex ' + f)
        bad = 0                                        # skin weights: the same bones with the same weights (slot order among equal weights may differ)
        for x, y in zip(va, vb):
            if (x['w'] != y['w']).any() or (x['j'] != y['j']).any():
                px = sorted((int(j), int(w)) for j, w in zip(x['j'], x['w']) if w); py = sorted((int(j), int(w)) for j, w in zip(y['j'], y['w']) if w)
                if px != py: bad += 1
        if bad: d.append('vertex weights (%d vertices)' % bad)
    if len(a['subs']) != len(b['subs']): d.append('batch count')
    for i, (x, y) in enumerate(zip(a['subs'], b['subs'])):
        if (x['v0'], x['vn']) != (y['v0'], y['vn']) or x['tris'].shape != y['tris'].shape or (x['tris'] != y['tris']).any(): d.append('batch %d geometry' % i)
        if tuple(x['unit']) != tuple(y['unit']): d.append('batch %d texture unit' % i)
    if [t['name'] for t in a['textures']] != [t['name'] for t in b['textures']]: d.append('textures')
    for i, (x, y) in enumerate(zip(a['transparency'], b['transparency'])):
        if tdiff(x, y): d.append('transparency %d' % i)
    for i, (x, y) in enumerate(zip(a['colors'], b['colors'])):
        if tdiff(x['rgb'], y['rgb']) or tdiff(x['alpha'], y['alpha']): d.append('colour %d' % i)
    return d


if __name__ == '__main__':
    import sys
    m = load(sys.argv[1]); out = save(m); m2 = load(out); diff = compare(m, m2)
    print('%s: %d bones, %d sequences, %d vertices, %d batches; round trip %s' % (m['name'], len(m['bones']), len(m['seqs']), len(m['verts']), len(m['subs']), 'identical' if not diff else diff[:10]))
    print('bytes identical' if out == open(sys.argv[1], 'rb').read() else 'bytes differ (layout), content as above')
