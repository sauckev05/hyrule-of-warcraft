"""cache the doodads near the manor and road as meshes for Blender: python3 dd_cache.py <dir> <out.json>"""
import sys, os, struct, json, numpy as np
sys.path.insert(0, '/home/claude/hyrule-of-warcraft/solo-wow/content/valemont')
import entrance as E, elevation as EL, m2x, mpq
from PIL import Image
TEXA = [mpq.Archive(m2x.D + n) for n in ('patch-2.MPQ', 'patch.MPQ', 'texture.MPQ') if __import__('os').path.exists(m2x.D + n)]
d, out = sys.argv[1], sys.argv[2]
X0, X1, Y0, Y1 = -8980, -9620, -840, -1230
def load(path):
    key = path.lower().replace('\\', '_').replace(' ', '_').rsplit('.', 1)[0]
    f = '/tmp/v2/dd/%s.npz' % key
    if os.path.exists(f): return f
    p = path.rsplit('.', 1)[0] + '.m2'
    try: b = mpq.read_chain(m2x.ARCS, p)
    except Exception: b = None
    if not b: return None
    u = lambda o: struct.unpack_from('<II', b, o)
    nv, ov = u(0x44); raw = [struct.unpack_from('<3f12x3f2f8x', b, ov + i * 48) for i in range(nv)]
    V = np.array([r[:3] for r in raw]); UV = np.array([r[6:8] for r in raw])
    nt, ot = u(0x5C); tex = []
    for i in range(nt):
        t, fl, ln, no = struct.unpack_from('<IIII', b, ot + i * 16)
        tex.append(b[no:no + ln].rstrip(b'\0').decode('latin1') if ln and t == 0 else None)
    nl, ol = u(0x94); tl = struct.unpack_from('<%dh' % nl, b, ol) if nl else ()
    vo = u(0x4C)[1]
    ni, oi = struct.unpack_from('<II', b, vo); ntr, otr = struct.unpack_from('<II', b, vo + 8); ns, os_ = struct.unpack_from('<II', b, vo + 24); nu, ou = struct.unpack_from('<II', b, vo + 32)
    idx = np.array(struct.unpack_from('<%dH' % ni, b, oi)); tri = np.array(struct.unpack_from('<%dH' % ntr, b, otr))
    sub = {}
    for i in range(nu):
        fu = struct.unpack_from('<12H', b, ou + i * 24); sub.setdefault(fu[2], tex[tl[fu[8]]] if fu[8] < len(tl) and tl[fu[8]] >= 0 else None)
    pngs = []; F = []; M = []
    for s in range(ns):
        fs = struct.unpack_from('<10H', b, os_ + s * 32); i0, ic = fs[4], fs[5]
        png = (sub.get(s) or '').split('\\')[-1].upper()
        if png not in pngs: pngs.append(png)
        t = tri[i0:i0 + ic].reshape(-1, 3); F.append(idx[t]); M += [pngs.index(png)] * len(t)
    np.savez(f, V=V, UV=UV, F=np.vstack(F), M=np.array(M), P=np.array(pngs))
    return f
inst = []
for tx, ty in EL.TILES:
    b = open(d + '/World/Maps/Azeroth/Azeroth_%d_%d.adt' % (tx, ty), 'rb').read(); top = E.top_chunks(b)
    names = dict(E.strtab(next(p for t, p in top if t == 'MMDX'))); mmid_b = next(p for t, p in top if t == 'MMID')
    mmid = struct.unpack('<%dI' % (len(mmid_b) // 4), mmid_b); mddf = next(p for t, p in top if t == 'MDDF')
    for i in range(len(mddf) // 36):
        q = struct.unpack_from('<II3f3fHH', mddf, i * 36); X, Y, Z = E.C - q[4], E.C - q[2], q[3]
        if not (X1 < X < X0 and Y1 < Y < Y0): continue
        f = load(names[mmid[q[0]]])
        if f: inst.append(dict(f=f, X=X, Y=Y, Z=Z, rot=q[5:8], s=q[8] / 1024, uid=q[1]))
json.dump(inst, open(out, 'w')); print(len(inst), 'instances', len(set(i['f'] for i in inst)), 'models')
