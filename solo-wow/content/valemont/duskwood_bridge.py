"""Valemont's front bridge becomes Duskwood's covered bridge (the one on the road to Westfall) (2026-12-11).
The Caer Darrow stone bridge (MODF uid 0x56A20001) had vanished in game after round 3: round 3's first furniture uid
was 0x56A20001 too, and the client keeps one set of ids for doodads and WMOs (manor_v3 now starts at 0x56A21000).
The user asked for the Duskwood bridge there instead: DuskwoodCoveredBridge.wmo (deck flat at local z 9.72, y +-31.9,
x +-6.7) spans from 5 yd inside the island's gate (CX-143) to 5 yd onto the little island (CX-207), deck level with the
walkway (69.98). It takes the stone bridge's MODF slot (same index, so the chunks' references stay), gets a fresh id,
and the chunks it now reaches get a reference. The stone bridge is recorded in removed/.
python3 duskwood_bridge.py <manor dir>   (edits World/Maps/Azeroth/Azeroth_33_49.adt in place)"""
import sys, os, json, struct, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import entrance as E

COVERED = E.B + 'Azeroth\\Collidable Doodads\\Duskwood\\CoveredBridge\\DuskwoodCoveredBridge.wmo'
OLD_UID = 0x56A20001
NEW = dict(path=COVERED, X=E.CX - 175.0, Y=E.CY, Z=69.98 - 9.72, phi=90.0, uid=0x56A20002)

def main(d):
    p = os.path.join(d, 'World', 'Maps', 'Azeroth', 'Azeroth_33_49.adt')
    b = open(p, 'rb').read(); top = E.top_chunks(b); get = lambda t: next(q for tg, q in top if tg == t)
    mwmo = bytearray(get('MWMO')); mwid = list(struct.unpack('<%dI' % (len(get('MWID')) // 4), get('MWID')))
    modf = get('MODF'); W = [bytearray(modf[i * 64:(i + 1) * 64]) for i in range(len(modf) // 64)]
    names = dict(E.strtab(bytes(mwmo)))
    slot = next(i for i, w in enumerate(W) if struct.unpack_from('<I', w, 4)[0] == OLD_UID)
    old = struct.unpack_from('<II3f3f3f3fHHHH', W[slot])
    record = dict(kind='WMO', model=names[mwid[old[0]]], uid=OLD_UID, X=round(E.C - old[4], 2), Y=round(E.C - old[2], 2),
                  Z=round(old[3], 2), rotation=list(old[5:8]), tile='33_49',
                  removed_by='duskwood_bridge.py: the front bridge replaced by the Duskwood covered bridge (2026-12-11)')
    o = len(mwmo); mwmo += COVERED.encode('latin1') + b'\0'; mwid.append(o)
    lo, hi = E.wmo_extent(NEW)
    corners = [E.adt_pos(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    cmin = np.min(corners, 0); cmax = np.max(corners, 0)
    W[slot] = bytearray(struct.pack('<II3f3f3f3fHHHH', len(mwid) - 1, NEW['uid'], *E.adt_pos(NEW['X'], NEW['Y'], NEW['Z']),
                                    0.0, (NEW['phi'] + 180.0) % 360.0, 0.0, *cmin, *cmax, 0, 0, 0, 0))
    out_m = []; added = 0
    for tg, q in top:
        if tg != 'MCNK': continue
        ch = E.Chunk(E.chunk_bytes('MCNK', q)); dr, wr = ch.refs()
        if lo[0] < ch.wx and hi[0] > ch.wx - E.CHUNK and lo[1] < ch.wy and hi[1] > ch.wy - E.CHUNK and slot not in wr:
            wr.append(slot); added += 1
        ch.set_refs(dr, wr); out_m.append(ch.bytes())
    newtop = {'MWMO': bytes(mwmo), 'MWID': struct.pack('<%dI' % len(mwid), *mwid), 'MODF': b''.join(bytes(w) for w in W)}
    out = bytearray(); pos = {}; mi = 0; mpos = []
    for tg, q in top:
        if tg == 'MCNK': mpos.append((len(out), len(out_m[mi]))); out += out_m[mi]; mi += 1; continue
        pos[tg] = len(out); out += E.chunk_bytes(tg, newtop.get(tg, q))
    mh = pos['MHDR'] + 8
    for k, tg in enumerate(['MCIN', 'MTEX', 'MMDX', 'MMID', 'MWMO', 'MWID', 'MDDF', 'MODF']):
        struct.pack_into('<I', out, mh + 4 + 4 * k, pos[tg] - mh if tg in pos else 0)
    mc = pos['MCIN'] + 8
    for k, (oo, n) in enumerate(mpos): struct.pack_into('<II', out, mc + 16 * k, oo, n)
    open(p, 'wb').write(out)
    json.dump(record, open(os.path.join(d, 'bridge_removed.json'), 'w'), indent=1)
    print('front bridge: %s -> DuskwoodCoveredBridge (slot %d, uid 0x%X), %d chunk refs added, ends at X %.1f / %.1f'
          % (record['model'].split('\\')[-1], slot, NEW['uid'], added, lo[0], hi[0]))

if __name__ == '__main__':
    main(sys.argv[1])
