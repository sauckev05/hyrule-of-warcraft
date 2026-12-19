#!/usr/bin/env python3
"""Zelda of Warcraft: Dash Step's trail - a blue copy of Intercept's/Charge's Spells\\ChargeTrail.m2 (from the
player's own model.MPQ), written as Spells\\ZeldaDashTrail.m2 for patch-Z. Only colours change: every particle
emitter's three colour keys (record +0x150/+0x154/+0x158, 0xAARRGGBB, alpha kept) and every ribbon's colour
track values (+0x24 M2Track<C3Vector>, RGB floats) are set to BLUE. The Zelda client (Benilla) swaps this model
in for ChargeTrail on Dash Step's spell (aura_visual / spell_visual ZELDA_DASH_STEP).

    blue_charge_trail.py <ChargeTrail.m2> <out ZeldaDashTrail.m2>
"""
import struct
import sys

BLUE = (0x3c, 0x9c, 0xff)


def recolor(data):
    b = bytearray(data)
    assert b[:4] == b'MD20'
    n, o = struct.unpack_from('<II', b, 0x13c)                # particle emitters, stride 0x1f8
    for i in range(n):
        e = o + i * 0x1f8
        for off in (0x150, 0x154, 0x158):
            a = struct.unpack_from('<I', b, e + off)[0] & 0xff000000
            struct.pack_into('<I', b, e + off, a | (BLUE[0] << 16) | (BLUE[1] << 8) | BLUE[2])
    n, o = struct.unpack_from('<II', b, 0x134)                # ribbons, stride 0xdc
    for i in range(n):
        t = o + i * 0xdc + 0x24
        vn, vo = struct.unpack_from('<II', b, t + 0x14)
        for k in range(vn):
            struct.pack_into('<3f', b, vo + k * 12, *(c / 255.0 for c in BLUE))
    return bytes(b)


if __name__ == '__main__':
    src, out = sys.argv[1:3]
    open(out, 'wb').write(recolor(open(src, 'rb').read()))
    print('blue charge trail:', out)
