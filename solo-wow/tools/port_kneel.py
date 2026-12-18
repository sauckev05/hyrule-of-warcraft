#!/usr/bin/env python3
"""Zelda of Warcraft: Earthbreaker's Kneel Smash for the hero (Berserker Stance's charged attack), built from
the model's own clips and added as sequence KNEEL_ID; Benilla plays it through ZeldaSwingAnim step 11.

    port_kneel.py <HumanMaleHero.m2 (with port_flip's clips)> <out .m2>

The lower body (the root and every bone not under the lower spine, bone SPINE) comes from the stand-ready
two-hander pose (Ready2H) easing into the kneel (SpellKneelLoop); the upper body (the lower spine and every
bone under it) from the two-handed swing (Attack2H): raised overhead, then down, with the spine leaning
LEAN_DEG forward so the blade or hammer head bites into the ground at the smash. It holds, then rises back
to Ready2H. The approved render is solo-wow/tools/earthbreaker_render/render_kneel.py (the same blend).
"""
import math
import struct
import sys

sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from port_flip import Skeleton, le, qmul, qnorm, slerp, vlerp, SEQ_SIZE, BONE_SIZE

KNEEL_ID = 156
READY_2H, ATTACK_2H, SPELL_KNEEL_LOOP = 27, 18, 141
SPINE_KEY = 4                       # the lower spine: it and everything under it is the upper body
LEAN_DEG = 25.0
STEP_MS = 33
# the clip's beats (ms): raise the weapon, drop to the knee and smash, hold, rise
RAISE_END, SMASH_AT, HOLD_END, LENGTH = 200, 450, 1100, 1500
# Attack2H fractions: drawn overhead, and the downswing's bottom
SWING_RAISED, SWING_DOWN = 0.31, 0.62


def smooth(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def plan(t):
    """lower-body kneel weight, Attack2H fraction, lean (deg), and how far the upper body has gone back to Ready2H"""
    if t <= RAISE_END:
        return 0.0, SWING_RAISED * smooth(t / RAISE_END), 0.0, 0.0
    if t <= SMASH_AT:
        u = smooth((t - RAISE_END) / (SMASH_AT - RAISE_END))
        return u, SWING_RAISED + (SWING_DOWN - SWING_RAISED) * u, LEAN_DEG * u, 0.0
    if t <= HOLD_END:
        return 1.0, SWING_DOWN, LEAN_DEG, 0.0
    u = smooth((t - HOLD_END) / (LENGTH - HOLD_END))
    return 1.0 - u, SWING_DOWN, LEAN_DEG * (1 - u), u


def port(m2_path, out_path):
    m2 = bytearray(open(m2_path, 'rb').read())
    sk = Skeleton(bytes(m2))
    u32 = lambda o: le('<I', m2, o)[0]
    n_seq, o_seq = u32(0x1c), u32(0x20)
    n_bone, o_bone = u32(0x34), u32(0x38)
    seqs = [le('<HHII', m2, o_seq + k * SEQ_SIZE) for k in range(n_seq)]
    assert not any(s[0] == KNEEL_ID for s in seqs), 'the model already has the Kneel Smash'
    clip = lambda aid: next(s for s in seqs if s[0] == aid)
    ready, swing, kneel = clip(READY_2H), clip(ATTACK_2H), clip(SPELL_KNEEL_LOOP)
    spine = next(i for i, b in enumerate(sk.bones) if b['key'] == SPINE_KEY)
    upper = set()
    for i, b in enumerate(sk.bones):
        if i == spine or b['parent'] in upper:
            upper.add(i)
    start = (max(s[3] for s in seqs) // 1000 + 2) * 1000
    template = next(k for k, s in enumerate(seqs) if s[0] == ATTACK_2H)
    a = math.radians(LEAN_DEG)

    # a track's keys for a sequence are its range (first, last key); they may lie outside the sequence's own
    # time window (a loop clip sharing its keys with the clip around it), so interpolate at the absolute time
    seq_index = {s: k for k, s in reversed(list(enumerate(seqs)))}

    def track(bone, off, seq, t, default, lerp, fmt):
        tr_ = o_bone + bone * BONE_SIZE + off
        if le('<h', m2, tr_ + 2)[0] != -1:
            return default
        n_r, o_r = u32(tr_ + 4), u32(tr_ + 8)
        k = seq_index[seq]
        if k >= n_r:
            return default
        lo, hi = le('<II', m2, o_r + 8 * k)
        n_t = u32(tr_ + 0x0c)
        if n_t == 0 or hi < lo or hi >= n_t:
            return default
        o_t, o_v = u32(tr_ + 0x10), u32(tr_ + 0x18)
        size = struct.calcsize(fmt)
        keys = [(le('<I', m2, o_t + 4 * j)[0], le(fmt, m2, o_v + size * j)) for j in range(lo, hi + 1)]
        at = seq[2] + t
        if at <= keys[0][0]:
            return keys[0][1]
        for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
            if t0 <= at <= t1:
                return lerp(v0, v1, (at - t0) / ((t1 - t0) or 1))
        return keys[-1][1]

    def rot(b, s, t):
        return track(sk.bones.index(b), 0x28, s, t, (0.0, 0.0, 0.0, 1.0), slerp, '<4f')

    def tr(b, s, t):
        return track(sk.bones.index(b), 0x0c, s, t, (0.0, 0.0, 0.0), vlerp, '<3f')

    times = list(range(0, LENGTH, STEP_MS)) + [LENGTH]
    rot_keys = {i: [] for i in range(n_bone)}
    tr_keys = {i: [] for i in range(n_bone)}
    for t in times:
        w, frac, lean, back = plan(t)
        ts = (swing[3] - swing[2]) * frac
        for i, b in enumerate(sk.bones):
            if i in upper:
                q = rot(b, swing, ts)
                p = tr(b, swing, ts)
                if back:
                    q = slerp(q, rot(b, ready, 0), back)
                    p = vlerp(p, tr(b, ready, 0), back)
                if i == spine and lean:
                    la = math.radians(lean) / 2
                    q = qnorm(qmul(q, (0.0, math.sin(la), 0.0, math.cos(la))))   # pitch forward about Y
            else:
                q = slerp(rot(b, ready, 0), rot(b, kneel, 0), w)
                p = vlerp(tr(b, ready, 0), tr(b, kneel, 0), w)
            rot_keys[i].append((start + t, qnorm(q)))
            tr_keys[i].append((start + t, p))

    def append(blob):
        while len(m2) % 16:
            m2.append(0)
        off = len(m2)
        m2.extend(blob)
        return off

    seq_blob = bytearray(m2[o_seq:o_seq + n_seq * SEQ_SIZE])
    rec = bytearray(m2[o_seq + template * SEQ_SIZE:o_seq + (template + 1) * SEQ_SIZE])
    struct.pack_into('<HHII', rec, 0, KNEEL_ID, 0, start, start + LENGTH)
    struct.pack_into('<f', rec, 0x0c, 0.0)
    struct.pack_into('<hH', rec, 0x40, -1, n_seq)
    seq_blob.extend(rec)
    struct.pack_into('<II', m2, 0x1c, n_seq + 1, append(seq_blob))
    slot = n_seq

    n_look, o_look = u32(0x24), u32(0x28)
    look = list(le('<%dh' % n_look, m2, o_look))
    while len(look) <= KNEEL_ID:
        look.append(-1)
    look[KNEEL_ID] = slot
    struct.pack_into('<II', m2, 0x24, len(look), append(struct.pack('<%dh' % len(look), *look)))
    n_play, o_play = u32(0x2c), u32(0x30)
    play = [le('<HH', m2, o_play + 4 * k) for k in range(n_play)]
    while len(play) <= KNEEL_ID:
        play.append((len(play), 0))
    play[KNEEL_ID] = (KNEEL_ID, 0)
    struct.pack_into('<II', m2, 0x2c, len(play), append(b''.join(struct.pack('<HH', *p) for p in play)))

    def extend_track(track, new_keys, fmt):
        gseq = le('<h', m2, track + 2)[0]
        n_r, o_r = u32(track + 4), u32(track + 8)
        n_t, o_t = u32(track + 0x0c), u32(track + 0x10)
        o_v = u32(track + 0x18)
        if gseq != -1 or n_t == 0:
            return False
        size = struct.calcsize(fmt)
        ts = list(le('<%dI' % n_t, m2, o_t))
        out_v = bytearray(m2[o_v:o_v + n_t * size])
        ranges = [le('<II', m2, o_r + 8 * k) for k in range(n_r)]
        while len(ranges) < n_seq + 1:
            ranges.append((0, 0))
        lo = len(ts)
        for t, v in new_keys:
            ts.append(t)
            out_v.extend(struct.pack(fmt, *v))
        ranges[slot] = (lo, len(ts) - 1)
        struct.pack_into('<II', m2, track + 0x0c, len(ts), append(struct.pack('<%dI' % len(ts), *ts)))
        struct.pack_into('<II', m2, track + 0x14, len(ts), append(bytes(out_v)))
        struct.pack_into('<II', m2, track + 4, len(ranges), append(b''.join(struct.pack('<II', *r) for r in ranges)))
        return True

    holds_s = [(start, (1.0, 1.0, 1.0)), (start + LENGTH, (1.0, 1.0, 1.0))]
    no_rot, no_tr = [], []
    for i in range(n_bone):
        b = o_bone + i * BONE_SIZE
        if not extend_track(b + 0x0c, tr_keys[i], '<3f') and any(v != (0.0, 0.0, 0.0) for _, v in tr_keys[i]):
            no_tr.append(i)
        if not extend_track(b + 0x28, rot_keys[i], '<4f') and any(v != (0.0, 0.0, 0.0, 1.0) for _, v in rot_keys[i]):
            no_rot.append(i)
        extend_track(b + 0x44, holds_s, '<3f')
    open(out_path, 'wb').write(m2)
    print('kneel smash: sequence %d at %d-%d (%d ms), %d upper-body bones; moving bones without a track: rot %s tr %s'
          % (KNEEL_ID, start, start + LENGTH, LENGTH, len(upper), no_rot, no_tr))


if __name__ == '__main__':
    port(*sys.argv[1:3])
