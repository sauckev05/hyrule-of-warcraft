"""Read a vanilla (v17) WMO root and its group files out of the MPQ chain, with every vertex attribute."""
import sys, struct, numpy as np
sys.path.insert(0, '/home/claude/hyrule-of-warcraft/solo-wow/tools'); import mpq
D = '/mnt/user-data/uploads/New folder/SoloCraft 1.12.1/Data/'
ARCS = [mpq.Archive(D + 'patch-2.MPQ'), mpq.Archive(D + 'wmo.MPQ')]

def chunks(b, off=0, end=None):
    end = len(b) if end is None else end
    while off + 8 <= end:
        tag = b[off:off + 4][::-1].decode('latin1'); n = struct.unpack_from('<I', b, off + 4)[0]
        yield tag, b[off + 8:off + 8 + n]; off += 8 + n

def strtab(blob):
    out = {}; i = 0
    while i < len(blob):
        j = blob.find(b'\0', i)
        if j < 0: break
        if j > i: out[i] = blob[i:j].decode('latin1')
        i = j + 1
    return out

def read(path):
    b = mpq.read_chain(ARCS, path)
    if b is None: raise FileNotFoundError(path)
    root = {'path': path}
    for tag, p in chunks(b):
        if tag == 'MOHD':
            (root['nTex'], root['nGroups'], root['nPortals'], root['nLights'], root['nModels'], root['nDoodads'], root['nSets'],
             root['ambient'], root['wmoID']) = struct.unpack_from('<7I4sI', p)
            root['bbox'] = struct.unpack_from('<6f', p, 36)
        elif tag == 'MOTX': root['motx'] = strtab(p); root['motx_raw'] = p
        elif tag == 'MOMT':
            root['momt'] = [dict(zip(('flags', 'shader', 'blend', 'tex1', 'col1', 'flags1', 'tex2', 'col2', 'flags2', 'col3'),
                                     struct.unpack_from('<4I4sI I4sI4s', p, i * 64))) | {'raw': p[i * 64:i * 64 + 64]} for i in range(len(p) // 64)]
        elif tag == 'MOGI': root['mogi'] = [struct.unpack_from('<I6fi', p, i * 32) for i in range(len(p) // 32)]
        elif tag == 'MODN': root['modn'] = strtab(p)
        elif tag == 'MODD':
            root['modd'] = [struct.unpack_from('<I3f4ff4s', p, i * 40) for i in range(len(p) // 40)]
        elif tag == 'MODS': root['mods'] = [(p[i * 32:i * 32 + 20].split(b'\0')[0].decode('latin1'),) + struct.unpack_from('<3I', p, i * 32 + 20) for i in range(len(p) // 32)]
        elif tag == 'MOPV': root['mopv'] = np.frombuffer(p, '<f4').reshape(-1, 3)
        elif tag == 'MOPT': root['mopt'] = [struct.unpack_from('<HH4f', p, i * 20) for i in range(len(p) // 20)]
        elif tag == 'MOPR': root['mopr'] = [struct.unpack_from('<HHh2x', p, i * 8) for i in range(len(p) // 8)]
    root['tex'] = lambda m: root['motx'].get(root['momt'][m]['tex1'], '')
    stem = path[:-4]; groups = []
    for gi in range(root['nGroups']):
        gb = mpq.read_chain(ARCS, '%s_%03d.wmo' % (stem, gi))
        g = {'index': gi}
        for tag, p in chunks(gb):
            if tag != 'MOGP': continue
            (g['name'], g['dname'], g['flags']) = struct.unpack_from('<3I', p)
            g['bbox'] = struct.unpack_from('<6f', p, 12)
            g['portalStart'], g['portalCount'] = struct.unpack_from('<HH', p, 0x24)
            g['batchCounts'] = struct.unpack_from('<HHHH', p, 0x28)  # transBatch, intBatch, extBatch, pad
            g['fogs'] = p[0x30:0x34]; g['liquid'], g['uid'] = struct.unpack_from('<II', p, 0x34)
            g['hdr'] = p[:0x44]
            for t2, q in chunks(p, 0x44):
                if t2 == 'MOPY': g['mopy'] = np.frombuffer(q, 'u1').reshape(-1, 2)
                elif t2 == 'MOVI': g['movi'] = np.frombuffer(q, '<u2').reshape(-1, 3)
                elif t2 == 'MOVT': g['movt'] = np.frombuffer(q, '<f4').reshape(-1, 3)
                elif t2 == 'MONR': g['monr'] = np.frombuffer(q, '<f4').reshape(-1, 3)
                elif t2 == 'MOTV': g['motv'] = np.frombuffer(q, '<f4').reshape(-1, 2)
                elif t2 == 'MOCV': g['mocv'] = np.frombuffer(q, 'u1').reshape(-1, 4)
                elif t2 == 'MOBA': g['moba'] = [struct.unpack_from('<12xIHHHB B', q, i * 24) for i in range(len(q) // 24)]
                elif t2 == 'MODR': g['modr'] = np.frombuffer(q, '<u2')
                elif t2 == 'MOLR': g['molr'] = np.frombuffer(q, '<u2')
                elif t2 == 'MLIQ': g['mliq'] = q
        groups.append(g)
    return root, groups

def flat(root, groups):
    """All groups concatenated: positions, normals, uv, colour, faces, material, group, outdoor flag, mopy flags"""
    V = []; N = []; UV = []; C = []; F = []; M = []; G = []; O = []; P = []; base = 0
    for g in groups:
        v = g['movt']; n = len(v); V.append(v); N.append(g.get('monr', np.zeros_like(v)))
        UV.append(g.get('motv', np.zeros((n, 2), 'f4'))); C.append(g['mocv'] if 'mocv' in g else np.full((n, 4), 127, 'u1'))
        F.append(g['movi'].astype(int) + base); M.append(g['mopy'][:, 1]); P.append(g['mopy'][:, 0])
        G.append(np.full(len(g['movi']), g['index'])); O.append(np.full(len(g['movi']), bool(g['flags'] & 0x8))); base += n
    return dict(V=np.vstack(V), N=np.vstack(N), UV=np.vstack(UV), C=np.vstack(C), F=np.vstack(F), M=np.concatenate(M),
                G=np.concatenate(G), O=np.concatenate(O), P=np.concatenate(P))
