"""The manor's own front doors: a copy of BlackRockIronDoor01.m2 (its Open/Close animations) that wears the Valemont iron
texture (front_door_paint.py), and a GameObjectDisplayInfo row for it in the client's DBC (patch-V) and the server's.
The new display copies 2752's sounds. Writes /tmp/wmo/vdoor/out/: the model, the BLP and both DBCs.
python3 build_front_door.py <server GameObjectDisplayInfo.dbc>"""
import os, sys, struct
sys.path.insert(0, '/home/claude/hyrule-of-warcraft/solo-wow/tools'); sys.path.insert(0, '/tmp/wmo')
import m2x, textures
from PIL import Image
DISPLAY = 7900; SRC_DISPLAY = 2752
MODEL = 'World\\Generic\\Valemont\\ValemontIronDoor'
OUT = '/tmp/wmo/vdoor/out/'; os.makedirs(OUT, exist_ok=True)

def model():
    b = bytearray(m2x.mpq.read_chain(m2x.ARCS, m2x.find('BlackRockIronDoor01')))
    nt, ot = struct.unpack_from('<II', b, 0x5C)
    name = (MODEL + '.blp').upper().encode() + b'\0'
    while len(b) % 16: b.append(0)
    off = len(b); b += name
    t, f, ln, no = struct.unpack_from('<IIII', b, ot)                    # texture 0: the door's own (texture 1 is a dust mote)
    assert b'BLACKROCKIRONDOOR01.BLP' in bytes(b[no:no + ln]), bytes(b[no:no + ln])
    struct.pack_into('<IIII', b, ot, t, f, len(name), off)
    return bytes(b)

def dbc_add(raw, strings):
    n, f, rs, ss = struct.unpack_from('<4I', raw, 4)
    rows = [bytearray(raw[20 + i * rs:20 + (i + 1) * rs]) for i in range(n)]; st = bytearray(raw[20 + n * rs:])
    ids = [struct.unpack_from('<I', r)[0] for r in rows]
    rows = [r for r, i in zip(rows, ids) if i != DISPLAY]
    src = next(r for r, i in zip(rows, ids) if i == SRC_DISPLAY)
    new = bytearray(src); so = len(st); st += (MODEL + '.mdx').encode() + b'\0'
    struct.pack_into('<II', new, 0, DISPLAY, so); rows.append(new)
    return b'WDBC' + struct.pack('<4I', len(rows), f, rs, len(st)) + b''.join(rows) + bytes(st)

if __name__ == '__main__':
    srv = open(sys.argv[1], 'rb').read()
    out = dbc_add(srv, None)
    open(OUT + 'GameObjectDisplayInfo.dbc', 'wb').write(out)          # the same table for the client (patch-V) and the server
    open(OUT + 'ValemontIronDoor.m2', 'wb').write(model())
    exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'front_door_paint.py')).read())
    open(OUT + 'ValemontIronDoor.blp', 'wb').write(textures.blp(Image.open('/tmp/wmo/vdoor/VM_IRONDOOR.png').convert('RGB'), alpha=False))
    print('front door: display %d, model %s.m2' % (DISPLAY, MODEL))
