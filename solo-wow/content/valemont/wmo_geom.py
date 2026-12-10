"""Edit a vanilla (v17) WMO group file: read every vertex/face array, remove faces, append new geometry as its own batch,
and write it back with the batch boxes, the group box and the (single-leaf) BSP updated. Also the root's MOGI/MOHD boxes.
The manor's groups are all-exterior batches, no MOCV, one BSP leaf (MOBN nFaces = all, MOBR = 0..n-1)."""
import struct, numpy as np

def _chunks(b, off, end):
    out = []
    while off + 8 <= end:
        t = b[off:off + 4][::-1].decode('latin1'); n = struct.unpack_from('<I', b, off + 4)[0]
        out.append((t, off + 8, n)); off += 8 + n
    return out

class Group:
    def __init__(self, path):
        b = open(path, 'rb').read(); top = _chunks(b, 0, len(b))
        self.pre = [(t, b[o:o + n]) for t, o, n in top if t != 'MOGP']          # MVER (before MOGP)
        t, o, n = next(c for c in top if c[0] == 'MOGP')
        self.hdr = bytearray(b[o:o + 0x44]); self.sub = []
        for t2, o2, n2 in _chunks(b, o + 0x44, o + n): self.sub.append([t2, b[o2:o2 + n2]])
        g = dict(self.sub)
        self.mopy = np.frombuffer(g['MOPY'], 'u1').reshape(-1, 2).copy()
        self.movi = np.frombuffer(g['MOVI'], '<u2').reshape(-1, 3).astype(np.int64)
        self.movt = np.frombuffer(g['MOVT'], '<f4').reshape(-1, 3).astype(np.float64)
        self.monr = np.frombuffer(g['MONR'], '<f4').reshape(-1, 3).astype(np.float64)
        self.motv = np.frombuffer(g['MOTV'], '<f4').reshape(-1, 2).astype(np.float64)
        self.moba = [list(struct.unpack_from('<6hIHHHBB', g['MOBA'], i * 24)) for i in range(len(g['MOBA']) // 24)]
        self.mobn = bytearray(g['MOBN'])
        assert len(self.mobn) == 16 and struct.unpack_from('<h', self.mobn, 2)[0] == -1, 'single-leaf BSP expected'
        tb, ib, eb, _ = struct.unpack_from('<HHHH', self.hdr, 0x28); assert tb == 0 and ib == 0 and eb == len(self.moba)

    # ---------------------------------------------------------------- queries
    def faces(self):
        """(n,3,3) triangle corners, material per face"""
        return self.movt[self.movi], self.mopy[:, 1]
    def flag_of(self, material):
        m = self.mopy[self.mopy[:, 1] == material, 0]
        return int(np.bincount(m).argmax()) if len(m) else 0x20

    # ---------------------------------------------------------------- edits
    def remove(self, mask):
        """make the masked faces degenerate (keeps every index range valid)"""
        self.movi[mask] = self.movi[mask][:, :1]

    def add(self, V, F, material, UV=None, N=None, flags=None):
        """append triangles (V: (k,3) local coords, F: (m,3) indices into V) as a new batch of `material`"""
        V = np.asarray(V, float); F = np.asarray(F, int)
        if N is None:
            N = np.zeros_like(V); P = V[F]; fn = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
            for k in range(3): np.add.at(N, F[:, k], fn)
            N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-9)
        if UV is None: UV = np.zeros((len(V), 2))
        base = len(self.movt); assert base + len(V) < 65535, 'too many vertices'
        self.movt = np.vstack([self.movt, V]); self.monr = np.vstack([self.monr, N]); self.motv = np.vstack([self.motv, UV])
        start = len(self.movi) * 3
        self.movi = np.vstack([self.movi, F + base])
        fl = self.flag_of(material) if flags is None else flags
        self.mopy = np.vstack([self.mopy, np.tile([fl, material], (len(F), 1)).astype('u1')])
        self.moba.append([0] * 6 + [start, len(F) * 3, base, base + len(V) - 1, 0, material])
        return base

    # ---------------------------------------------------------------- write
    def bbox(self):
        live = np.array([len(set(f)) == 3 for f in self.movi]); Vu = self.movt[np.unique(self.movi[live].ravel())]
        return Vu.min(0), Vu.max(0)
    def save(self, path):
        live = np.array([len(set(f)) == 3 for f in self.movi])
        for ba in self.moba:
            idx = self.movi.ravel()[ba[6]:ba[6] + ba[7]]
            if len(idx): ba[:6] = list(np.floor(self.movt[idx].min(0)).astype(int)) + list(np.ceil(self.movt[idx].max(0)).astype(int))
        lo, hi = self.bbox()
        struct.pack_into('<6f', self.hdr, 12, *lo, *hi)
        struct.pack_into('<HHHH', self.hdr, 0x28, 0, 0, len(self.moba), 0)
        nf = len(self.movi); struct.pack_into('<HI', self.mobn, 6, nf, 0)          # nFaces (u16) then faceStart (u32)
        assert nf < 65536
        new = {'MOPY': self.mopy.astype('u1').tobytes(), 'MOVI': self.movi.astype('<u2').tobytes(),
               'MOVT': self.movt.astype('<f4').tobytes(), 'MONR': self.monr.astype('<f4').tobytes(),
               'MOTV': self.motv.astype('<f4').tobytes(),
               'MOBA': b''.join(struct.pack('<6hIHHHBB', *ba) for ba in self.moba),
               'MOBN': bytes(self.mobn), 'MOBR': np.arange(nf, dtype='<u2').tobytes()}
        body = bytearray(self.hdr)
        for t, d in self.sub:
            d = new.get(t, d); body += t[::-1].encode('latin1') + struct.pack('<I', len(d)) + d
        out = bytearray()
        for t, d in self.pre: out += t[::-1].encode('latin1') + struct.pack('<I', len(d)) + d
        out += b'PGOM' + struct.pack('<I', len(body)) + body
        open(path, 'wb').write(out)
        return lo, hi

def update_root(src, dst, boxes):
    """boxes: {group index: (lo, hi)} -> MOGI entries and the MOHD box"""
    rb = bytearray(open(src, 'rb').read()); off = 0; allb = None; mohd = None
    while off + 8 <= len(rb):
        tag = rb[off:off + 4][::-1].decode('latin1'); n = struct.unpack_from('<I', rb, off + 4)[0]
        if tag == 'MOGI':
            for gi, (lo, hi) in boxes.items(): struct.pack_into('<6f', rb, off + 8 + gi * 32 + 4, *lo, *hi)
            allb = np.array([struct.unpack_from('<6f', rb, off + 8 + gi * 32 + 4) for gi in range(n // 32)])
        if tag == 'MOHD': mohd = off + 8
        off += 8 + n
    lo, hi = allb[:, :3].min(0), allb[:, 3:].max(0); struct.pack_into('<6f', rb, mohd + 36, *lo, *hi)
    open(dst, 'wb').write(rb); return lo, hi

def materials(root_path):
    """[(index, texture name)] of the root's MOMT"""
    b = open(root_path, 'rb').read(); tx = {}; mt = []
    for t, o, n in _chunks(b, 0, len(b)):
        if t == 'MOTX':
            i = 0
            while i < n:
                j = b.find(b'\0', o + i, o + n)
                if j < 0: break
                if j > o + i: tx[i] = b[o + i:j].decode('latin1')
                i = j - o + 1
        if t == 'MOMT': mt = [struct.unpack_from('<4I', b, o + k * 64)[3] for k in range(n // 64)]
    return [(k, tx.get(t, '').split('\\')[-1]) for k, t in enumerate(mt)]

# ---------------------------------------------------------------- shape helpers
def quad_strip(A, B, uv_a=None, uv_b=None):
    """two polylines of equal length -> vertices + faces of the strip between them (both windings: double-sided)"""
    A = np.asarray(A, float); B = np.asarray(B, float); n = len(A); V = np.vstack([A, B])
    F = []
    for i in range(n - 1):
        a0, a1, b0, b1 = i, i + 1, n + i, n + i + 1
        F += [(a0, b0, a1), (a1, b0, b1)]
    UV = None if uv_a is None else np.vstack([uv_a, uv_b])
    return V, np.array(F), UV

def two_sided(V, F, UV=None):
    """duplicate vertices with flipped faces so a thin wall/floor has both sides (WMO faces are one-sided for rendering)"""
    V = np.asarray(V, float); F = np.asarray(F, int); n = len(V)
    V2 = np.vstack([V, V]); F2 = np.vstack([F, F[:, ::-1] + n])
    UV2 = None if UV is None else np.vstack([UV, UV])
    return V2, F2, UV2
