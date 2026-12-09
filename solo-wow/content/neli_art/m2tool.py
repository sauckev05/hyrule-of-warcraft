# Read Neli's vanilla (v256) M2 as build_m2.py writes it, and dump it in the game preview's format (what benilla's
# neli_check example printed): bones, batches with their vertices (rest pose, uv, joints, weights, normals), sequences
# and every bone's keys. usage: m2tool.py <model.m2> <dump.txt>
import struct, sys, numpy as np
RFB = {0: 'Opaque', 1: 'AlphaTest'}
def u32(b, o): return struct.unpack_from('<I', b, o)[0]
def arr(b, o): return struct.unpack_from('<II', b, o)
def load(path):
    b = open(path, 'rb').read(); assert b[:4] == b'MD20'
    ns, so = arr(b, 0x1C); seqs = []
    for i in range(ns):
        aid, sub, st, en, spd, fl = struct.unpack_from('<HHIIfI', b, so + i * 68); seqs.append(dict(aid=aid, start=st, end=en, dur=(en - st) / 1000.0, loops=fl == 0))
    nb, bo = arr(b, 0x34); bones = []
    def track(o, n):
        interp, gs = struct.unpack_from('<Hh', b, o); nr, orr, nt, ot, nk, ok = struct.unpack_from('<6I', b, o + 4)
        ranges = [struct.unpack_from('<II', b, orr + 8 * k) for k in range(nr)]; times = struct.unpack_from('<%dI' % nt, b, ot) if nt else ()
        vals = [struct.unpack_from('<%df' % n, b, ok + 4 * n * k) for k in range(nk)]
        return ranges, times, vals
    for i in range(nb):
        r = bo + i * 108; key, fl, par, _ = struct.unpack_from('<iIhH', b, r)
        bones.append(dict(key=key, flags=fl, parent=par, pivot=struct.unpack_from('<3f', b, r + 96), T=track(r + 12, 3), R=track(r + 40, 4), S=track(r + 68, 3)))
    nv, vo = arr(b, 0x44)
    V = np.frombuffer(b, dtype=np.dtype([('p', '<3f4'), ('w', 'u1', 4), ('j', 'u1', 4), ('n', '<3f4'), ('uv', '<2f4'), ('uv2', '<2f4')]), count=nv, offset=vo)
    _, vw = arr(b, 0x4C); ni, oi = arr(b, vw); nt_, ot_ = arr(b, vw + 8)
    lookup = np.frombuffer(b, '<u2', ni, oi); tris = np.frombuffer(b, '<u2', nt_, ot_)
    nsub, osub = arr(b, vw + 24); ntu, otu = arr(b, vw + 32)
    ntex, otex = arr(b, 0x5C); tex = []
    for i in range(ntex):
        t, f, ln, no = struct.unpack_from('<IIII', b, otex + 16 * i); tex.append(b[no:no + ln - 1].decode())
    nrf, orf = arr(b, 0x84); rf = [struct.unpack_from('<HH', b, orf + 4 * i) for i in range(nrf)]
    ntl, otl = arr(b, 0x94); tlook = struct.unpack_from('<%dH' % ntl, b, otl)
    ntr, otr = arr(b, 0x64); trl, otrl = arr(b, 0xA4); trlook = struct.unpack_from('<%dH' % trl, b, otrl)
    trans = [track(otr + 0x1C * i - 12, 1) if False else None for i in range(ntr)]
    def ttrack(o):
        nr, orr, nt, ot, nk, ok = struct.unpack_from('<6I', b, o + 4)
        ranges = [struct.unpack_from('<II', b, orr + 8 * k) for k in range(nr)]; times = struct.unpack_from('<%dI' % nt, b, ot) if nt else ()
        vals = [struct.unpack_from('<h', b, ok + 2 * k)[0] / 32767.0 for k in range(nk)]
        return ranges, times, vals
    trans = [ttrack(otr + 0x1C * i) for i in range(ntr)]
    subs = []
    for k in range(ntu):
        fl, sh, sm, sm2, ci, rfi, lay, opc, tli, tu2, tri, ani = struct.unpack_from('<HHHHhHHHHHHH', b, otu + 24 * k)
        _, _, v0, vn, i0, icnt = struct.unpack_from('<6H', b, osub + 32 * sm)
        flags, blend = rf[rfi]
        idx = tris[i0:i0 + icnt].astype(int) if False else None
        subs.append(dict(tex=tex[tlook[tli]], flags=flags, blend=blend, v0=v0, vn=vn, i0=i0, icnt=icnt, trans=trlook[tri], color=ci))
    # the 16-bit index start wraps for big models: take each batch's indices in order instead (build_m2 writes them back to back)
    pos = 0
    for s_ in sorted(subs, key=lambda s: s['i0']): pass
    cur = 0
    for s_ in subs:                                     # texture units are in submesh order, indices back to back
        s_['I'] = tris[cur:cur + s_['icnt']].astype(int) - s_['v0']; cur += s_['icnt']
    return dict(seqs=seqs, bones=bones, V=V, subs=subs, trans=trans, raw=b, vofs=vo)
def keys_for(tr, si, seq):
    ranges, times, vals = tr
    if not times: return []
    if si < len(ranges):
        a, z = ranges[si]
        if z >= a and a < len(times): return [((times[k] - seq['start']) / 1000.0, vals[k]) for k in range(a, min(z, len(times) - 1) + 1)]
    return []
def dump(m, out):
    o = open(out, 'w')
    for i, bn in enumerate(m['bones']): o.write('B %d %d %g %g %g %d\n' % (i, bn['parent'], *bn['pivot'], bn['key']))
    for si, s in enumerate(m['subs']):
        bl = RFB.get(s['blend'], 'Blend'); two = 'true' if s['flags'] & 4 else 'false'
        o.write('S %d Some("%s") %s %s %d %d %s additive=%s\n' % (si, s['tex'].replace('\\', '\\\\'), bl, two, s['vn'], s['icnt'], 'true', 'true' if s['blend'] in (3, 4) else 'false'))
        V = m['V'][s['v0']:s['v0'] + s['vn']]
        for v in V: o.write('V %g %g %g %g %g %d %d %d %d %g %g %g %g %g %g %g\n' % (*v['p'], *v['uv'], *v['j'], *(v['w'] / 255.0), *v['n']))
        o.write('I ' + ' '.join(map(str, s['I'])) + '\n')
        tr = m['trans'][s['trans']]
        for q, sq in enumerate(m['seqs']):
            ks = keys_for(tr, q, sq)
            def at(t):
                if not ks: return 1.0
                if t <= ks[0][0]: return ks[0][1]
                for (t0, a), (t1, b_) in zip(ks, ks[1:]):
                    if t0 <= t <= t1: return a
                return ks[-1][1]
            o.write('A %d %d %s\n' % (si, q, ' '.join('%.3f' % at(sq['dur'] * k / 20) for k in range(21))))
    for q, sq in enumerate(m['seqs']):
        o.write('Q %d %d %d %g %s 0\n' % (q, sq['aid'], q, sq['dur'], 'true' if sq['loops'] else 'false'))
        for ch in 'TRC':
            for i, bn in enumerate(m['bones']):
                ks = keys_for(bn[{'T': 'T', 'R': 'R', 'C': 'S'}[ch]], q, sq)
                o.write('%s %d %s\n' % (ch, i, ' '.join('%g:%s' % (t, ','.join('%g' % x for x in v)) for t, v in ks)))
    o.close()
if __name__ == '__main__':
    m = load(sys.argv[1]); dump(m, sys.argv[2]); print('submeshes', len(m['subs']), 'bones', len(m['bones']), 'sequences', len(m['seqs']))
