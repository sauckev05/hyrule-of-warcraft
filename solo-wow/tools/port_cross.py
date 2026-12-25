#!/usr/bin/env python3
"""Zelda of Warcraft: the Cross Cut, the dual-wield combo's finishing blow (both weapons at once, an X before the hero),
built from the model's own clips and added as sequence CROSS_ID; Benilla plays it for the combo's finisher (ZeldaSwingAnim
step 3) when both hands hold a weapon.

    port_cross.py <HumanMaleHero.m2 (with Guard Crush)> <out .m2>

Everything comes from the right hand's slash (Attack1H, 17, its first variation): its lunge, its right arm, and its right
arm's mirror image LAG_MS later for the left arm, so the arms pass each other; most of the spine's twist is taken out (TWIST of
it stays) so both shoulders swing alike. The clip keeps the slash's length and its event keys (the swoosh, the blow). The
approved render is solo-wow/tools/dual_render/render_dual_combo.py, option A (user, 2026-12-25).
"""
import math
import struct
import sys

sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
from port_flip import Skeleton, le, qnorm, slerp, vlerp, SEQ_SIZE, BONE_SIZE

CROSS_ID = 158
ATTACK_1H = 17
STEP_MS = 25
LAG_MS = 40
TWIST = 0.35
RIGHT_ARM, LEFT_ARM = 50, 49        # the upper arms' bones (children of the chest, 22)
SPINE = (20, 22)                    # the spine bones that turn the shoulders
EVENT_SIZE, EVENTS = 0x2c, 0x114


def mirror_q(q):
    return (-q[0], q[1], -q[2], q[3])


def mirror_v(v):
    return (v[0], -v[1], v[2])


def port(m2_path, out_path):
    m2 = bytearray(open(m2_path, 'rb').read())
    sk = Skeleton(bytes(m2))
    u32 = lambda o: le('<I', m2, o)[0]
    n_seq, o_seq = u32(0x1c), u32(0x20)
    n_bone, o_bone = u32(0x34), u32(0x38)
    seqs = [le('<HHII', m2, o_seq + k * SEQ_SIZE) for k in range(n_seq)]
    assert not any(s[0] == CROSS_ID for s in seqs), 'the model already has the Cross Cut'
    template = next(k for k, s in enumerate(seqs) if s[0] == ATTACK_1H)
    slash = seqs[template]
    length = slash[3] - slash[2]
    start = (max(s[3] for s in seqs) // 1000 + 2) * 1000

    def limb(root):
        out = set()
        for i, b in enumerate(sk.bones):
            if i == root or b['parent'] in out:
                out.add(i)
        return out

    def depth(i):
        n = 0
        while i >= 0:
            n, i = n + 1, sk.bones[i]['parent']
        return n

    right, left = limb(RIGHT_ARM), limb(LEFT_ARM)
    pair = {}
    for i in left:
        want = mirror_v(sk.bones[i]['pivot'])
        gap = lambda j: math.dist(sk.bones[j]['pivot'], want)
        best = min((j for j in right if depth(j) == depth(i)), key=gap, default=None)
        if best is not None and gap(best) < 0.02:
            pair[i] = best                              # a bone without a twin keeps the slash's own keys

    def track(bone, off, t, default, lerp, fmt):
        tr_ = o_bone + bone * BONE_SIZE + off
        if le('<h', m2, tr_ + 2)[0] != -1 or template >= u32(tr_ + 4):
            return default
        lo, hi = le('<II', m2, u32(tr_ + 8) + 8 * template)
        n_t = u32(tr_ + 0x0c)
        if n_t == 0 or hi < lo or hi >= n_t:
            return default
        o_t, o_v = u32(tr_ + 0x10), u32(tr_ + 0x18)
        size = struct.calcsize(fmt)
        keys = [(le('<I', m2, o_t + 4 * j)[0], le(fmt, m2, o_v + size * j)) for j in range(lo, hi + 1)]
        at = slash[2] + t
        if at <= keys[0][0]:
            return keys[0][1]
        for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
            if t0 <= at <= t1:
                return lerp(v0, v1, (at - t0) / ((t1 - t0) or 1))
        return keys[-1][1]

    rot = lambda i, t: track(i, 0x28, t, (0.0, 0.0, 0.0, 1.0), slerp, '<4f')
    tr = lambda i, t: track(i, 0x0c, t, (0.0, 0.0, 0.0), vlerp, '<3f')
    times = list(range(0, length, STEP_MS)) + [length]
    rot_keys = {i: [] for i in range(n_bone)}
    tr_keys = {i: [] for i in range(n_bone)}
    for t in times:
        late = max(0, t - LAG_MS)
        for i in range(n_bone):
            if i in pair:
                q, p = mirror_q(rot(pair[i], late)), mirror_v(tr(pair[i], late))
            else:
                q, p = rot(i, t), tr(i, t)
                if i in SPINE:
                    q = slerp(q, mirror_q(q), (1 - TWIST) / 2)
            rot_keys[i].append((start + t, qnorm(q)))
            tr_keys[i].append((start + t, p))

    def append(blob):
        while len(m2) % 16:
            m2.append(0)
        off = len(m2)
        m2.extend(blob)
        return off

    slot = n_seq
    seq_blob = bytearray(m2[o_seq:o_seq + n_seq * SEQ_SIZE])
    rec = bytearray(seq_blob[template * SEQ_SIZE:(template + 1) * SEQ_SIZE])
    struct.pack_into('<HHII', rec, 0, CROSS_ID, 0, start, start + length)
    struct.pack_into('<H', rec, 0x14, 32767)            # the only variation: always this one
    struct.pack_into('<hH', rec, 0x40, -1, n_seq)
    seq_blob.extend(rec)
    struct.pack_into('<II', m2, 0x1c, n_seq + 1, append(seq_blob))

    n_look, o_look = u32(0x24), u32(0x28)
    look = list(le('<%dh' % n_look, m2, o_look))
    while len(look) <= CROSS_ID:
        look.append(-1)
    look[CROSS_ID] = slot
    struct.pack_into('<II', m2, 0x24, len(look), append(struct.pack('<%dh' % len(look), *look)))
    n_play, o_play = u32(0x2c), u32(0x30)
    play = [le('<HH', m2, o_play + 4 * k) for k in range(n_play)]
    while len(play) <= CROSS_ID:
        play.append((len(play), 0))
    play[CROSS_ID] = (CROSS_ID, 0)
    struct.pack_into('<II', m2, 0x2c, len(play), append(b''.join(struct.pack('<HH', *p) for p in play)))

    def ranges_with(track_, new_range):
        n_r, o_r = u32(track_ + 4), u32(track_ + 8)
        ranges = [le('<II', m2, o_r + 8 * k) for k in range(n_r)]
        while len(ranges) < n_seq + 1:
            ranges.append((0, 0))
        ranges[slot] = new_range
        struct.pack_into('<II', m2, track_ + 4, len(ranges), append(b''.join(struct.pack('<II', *r) for r in ranges)))

    def extend_track(track_, new_keys, fmt):
        n_t, o_t, o_v = u32(track_ + 0x0c), u32(track_ + 0x10), u32(track_ + 0x18)
        if le('<h', m2, track_ + 2)[0] != -1 or n_t == 0:
            return False
        size = struct.calcsize(fmt)
        ts = list(le('<%dI' % n_t, m2, o_t)) + [t for t, _ in new_keys]
        vals = bytes(m2[o_v:o_v + n_t * size]) + b''.join(struct.pack(fmt, *v) for _, v in new_keys)
        struct.pack_into('<II', m2, track_ + 0x0c, len(ts), append(struct.pack('<%dI' % len(ts), *ts)))
        struct.pack_into('<II', m2, track_ + 0x14, len(ts), append(vals))
        ranges_with(track_, (n_t, len(ts) - 1))
        return True

    ones = [(start, (1.0, 1.0, 1.0)), (start + length, (1.0, 1.0, 1.0))]
    no_rot, no_tr = [], []
    for i in range(n_bone):
        b = o_bone + i * BONE_SIZE
        if not extend_track(b + 0x0c, tr_keys[i], '<3f') and any(max(map(abs, v)) > 1e-5 for _, v in tr_keys[i]):
            no_tr.append(i)
        if not extend_track(b + 0x28, rot_keys[i], '<4f') and any(abs(v[3]) < 0.99999 for _, v in rot_keys[i]):
            no_rot.append(i)
        extend_track(b + 0x44, ones, '<3f')

    # the slash's events (the swoosh, the grunt, the blow) at the same moments
    rung = []
    for e in range(u32(EVENTS)):
        ev = u32(EVENTS + 4) + e * EVENT_SIZE
        t_ = ev + 0x18                                  # interpolation, global sequence, ranges, times
        n_t, o_t = u32(t_ + 0x0c), u32(t_ + 0x10)
        if le('<h', m2, t_ + 2)[0] != -1 or n_t == 0:
            continue
        ts = list(le('<%dI' % n_t, m2, o_t))
        mine = [start + t - slash[2] for t in ts if slash[2] <= t <= slash[3]]
        if mine:
            struct.pack_into('<II', m2, t_ + 0x0c, n_t + len(mine),
                             append(struct.pack('<%dI' % (n_t + len(mine)), *ts, *mine)))
            ranges_with(t_, (n_t, n_t + len(mine) - 1))
            rung.append((bytes(m2[ev:ev + 4]).decode(), mine[0] - start))
    open(out_path, 'wb').write(m2)
    print('cross cut: sequence %d at %d-%d (%d ms), %d mirrored bones of %d; moving bones without a track: rot %s tr %s; events %s'
          % (CROSS_ID, start, start + length, length, len(pair), len(left), no_rot, no_tr, rung))


if __name__ == '__main__':
    port(*sys.argv[1:3])
