#!/usr/bin/env python3
"""Zelda of Warcraft: Guard Crush for the hero (the guard key with a two-hander), built from the model's own clips
and added as sequence CRUSH_ID; Benilla plays it through ZeldaSwingAnim step 12.

    port_crush.py <HumanMaleHero.m2 (with the Kneel Smash)> <out .m2>

The lower body (the root and every bone not under the lower spine, key bone SPINE_KEY) eases from the two-handed
ready stance into Shield Bash's lunge (its legs at LUNGE_FROM..LUNGE_TO of the clip); the upper body (the lower
spine and every bone under it) brings the two-hander up crosswise, the two-handed parry's block pose (Parry2H at
BRACE), and holds it through the ram; then both go back to Ready2H. The approved render is
solo-wow/tools/key2_render/render_guard_crush.py (the same blend). The lunge itself is the server's.
"""
import math
import struct
import sys

sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from port_flip import Skeleton, le, qmul, qnorm, slerp, vlerp, SEQ_SIZE, BONE_SIZE

CRUSH_ID = 157
READY_2H, PARRY_2H, SHIELD_BASH = 27, 22, 59
SPINE_KEY = 4
STEP_MS = 25
# the clip's beats (ms): brace and crouch, lunge, the ram held, recover
BRACE_END, LUNGE_END, HOLD_END, LENGTH = 150, 300, 450, 650
BRACE = 0.40                        # Parry2H: the blade crosswise before the hero
LUNGE_FROM, LUNGE_TO = 0.10, 0.21   # Shield Bash: the legs bending into the lunge, and its deepest step


def smooth(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def plan(t):
    """(lower: weight of Shield Bash over Ready2H, Shield Bash fraction), (upper: weight of the brace over Ready2H)"""
    if t <= BRACE_END:
        u = smooth(t / BRACE_END)
        return u, LUNGE_FROM, u
    if t <= LUNGE_END:
        u = smooth((t - BRACE_END) / (LUNGE_END - BRACE_END))
        return 1.0, LUNGE_FROM + (LUNGE_TO - LUNGE_FROM) * u, 1.0
    if t <= HOLD_END:
        return 1.0, LUNGE_TO, 1.0
    u = smooth((t - HOLD_END) / (LENGTH - HOLD_END))
    return 1.0 - u, LUNGE_TO, 1.0 - u


ATTACK_2H = 18                      # the sequence record copied for the new clip


def port(m2_path, out_path):
    m2 = bytearray(open(m2_path, 'rb').read())
    sk = Skeleton(bytes(m2))
    u32 = lambda o: le('<I', m2, o)[0]
    n_seq, o_seq = u32(0x1c), u32(0x20)
    n_bone, o_bone = u32(0x34), u32(0x38)
    seqs = [le('<HHII', m2, o_seq + k * SEQ_SIZE) for k in range(n_seq)]
    assert not any(s[0] == CRUSH_ID for s in seqs), 'the model already has Guard Crush'
    clip = lambda aid: next(s for s in seqs if s[0] == aid)
    ready, parry, bash = clip(READY_2H), clip(PARRY_2H), clip(SHIELD_BASH)
    spine = next(i for i, b in enumerate(sk.bones) if b['key'] == SPINE_KEY)
    upper = set()
    for i, b in enumerate(sk.bones):
        if i == spine or b['parent'] in upper:
            upper.add(i)
    start = (max(s[3] for s in seqs) // 1000 + 2) * 1000
    template = next(k for k, s in enumerate(seqs) if s[0] == ATTACK_2H)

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
        w_low, frac, w_up = plan(t)
        tb = (bash[3] - bash[2]) * frac
        tp = (parry[3] - parry[2]) * BRACE
        for i, b in enumerate(sk.bones):
            if i in upper:
                q = slerp(rot(b, ready, 0), rot(b, parry, tp), w_up)
                p = vlerp(tr(b, ready, 0), tr(b, parry, tp), w_up)
            else:
                q = slerp(rot(b, ready, 0), rot(b, bash, tb), w_low)
                p = vlerp(tr(b, ready, 0), tr(b, bash, tb), w_low)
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
    struct.pack_into('<HHII', rec, 0, CRUSH_ID, 0, start, start + LENGTH)
    struct.pack_into('<f', rec, 0x0c, 0.0)
    struct.pack_into('<hH', rec, 0x40, -1, n_seq)
    seq_blob.extend(rec)
    struct.pack_into('<II', m2, 0x1c, n_seq + 1, append(seq_blob))
    slot = n_seq

    n_look, o_look = u32(0x24), u32(0x28)
    look = list(le('<%dh' % n_look, m2, o_look))
    while len(look) <= CRUSH_ID:
        look.append(-1)
    look[CRUSH_ID] = slot
    struct.pack_into('<II', m2, 0x24, len(look), append(struct.pack('<%dh' % len(look), *look)))
    n_play, o_play = u32(0x2c), u32(0x30)
    play = [le('<HH', m2, o_play + 4 * k) for k in range(n_play)]
    while len(play) <= CRUSH_ID:
        play.append((len(play), 0))
    play[CRUSH_ID] = (CRUSH_ID, 0)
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
    print('guard crush: sequence %d at %d-%d (%d ms), %d upper-body bones; moving bones without a track: rot %s tr %s'
          % (CRUSH_ID, start, start + LENGTH, LENGTH, len(upper), no_rot, no_tr))


if __name__ == '__main__':
    port(*sys.argv[1:3])
