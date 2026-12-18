"""Shared mannequin drawing for the key-2 (guard key) concept renders: the hero body (HumanMale.m2 with the
hero's geosets, dumped to /tmp/hm_dump.txt) posed from its own clips, seen three-quarter, with the weapons drawn
as blades from the hand attachments (right 104, left 105)."""
import os, sys, struct
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'earthbreaker_render'))
from kneel import *            # bones, seqs, subs, samp, qm, T, pose, seq_of, local, hybrid, UPPER, HAND_BONE, HAND_POS
from matplotlib.collections import PolyCollection
b = open('/tmp/HumanMale.m2', 'rb').read()
nv, ov = struct.unpack_from('<II', b, 0x4C); v = struct.unpack_from('<10I', b, ov)
gids = [struct.unpack_from('<H', b, v[7] + i * 32)[0] for i in range(v[6])]
KEEP = {0, 5, 101, 201, 301, 401, 501, 702, 1301, 903, 1002, 1102}
SHOW = [i for i, g in enumerate(gids) if g in KEEP]
V = np.concatenate([np.array(subs[i]['V']) for i in SHOW]); offs = np.cumsum([0] + [len(subs[i]['V']) for i in SHOW])
F = np.concatenate([np.array(subs[i]['I']).reshape(-1, 3) + offs[k] for k, i in enumerate(SHOW)])
J = V[:, 5:9].astype(int); W = V[:, 9:13]; hv = np.c_[V[:, :3], np.ones(len(V))]
L = np.array([0.45, -0.75, 0.5]); L /= np.linalg.norm(L)
RIGHT = (104, np.array([-0.0585, -0.4757, 0.9041]))
LEFT = (105, np.array([-0.0585, 0.471, 0.9041]))
TWO_HANDER = [(RIGHT, 1.75, 0.30)]
DUAL = [(RIGHT, 1.05, 0.18), (LEFT, 1.05, 0.18)]


def full(aid, t):
    """the whole body from one clip at t seconds"""
    return pose(seq_of(aid), t)


def dur(aid):
    return seqs[seq_of(aid)]['dur']


def draw_hero(ax, G, xoff=0.0, yoff=0.0, yaw=-30, weapons=TWO_HANDER, alpha=1.0, tint=(0.62, 0.62, 0.66), glow=None,
              z=3, ground=True):
    """yaw: degrees the hero turns from facing the viewer's left (side view = 0)"""
    P = np.zeros((len(V), 3))
    for j in range(4): P += W[:, j:j + 1] * np.einsum('nij,nj->ni', G[J[:, j]], hv)[:, :3]
    a = np.radians(yaw); R = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
    Q = P @ R.T; z0 = Q[:, 2].min() if ground else 0.0
    sx = Q[:, 0] + xoff; sy = Q[:, 2] - z0 + yoff; depth = Q[:, 1]
    tri = F[np.argsort(-depth[F].mean(1))]
    n = np.cross(Q[tri[:, 1]] - Q[tri[:, 0]], Q[tri[:, 2]] - Q[tri[:, 0]]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
    sh = 0.35 + 0.65 * np.clip(np.abs(n @ L), 0, 1)
    ax.add_collection(PolyCollection(np.stack([sx[tri], sy[tri]], -1), facecolors=np.clip(sh[:, None] * np.array(tint), 0, 1),
                                     edgecolors='none', alpha=alpha, zorder=z))
    tips = []
    for (bone, pos), blade, grip in weapons:
        h = G[bone] @ np.r_[pos, 1]; d = G[bone][:3, :3] @ np.array([1., 0, 0])
        hq = R @ h[:3]; dq = R @ d; hq[2] -= z0
        tip = hq + blade * dq; base_ = hq - grip * dq
        X = lambda p: p[0] + xoff; Y = lambda p: p[2] + yoff
        if glow:
            for w, al in ((16, 0.10), (10, 0.18), (6, 0.35)):
                ax.plot([X(hq), X(tip)], [Y(hq), Y(tip)], color=glow, lw=w, alpha=al * alpha, solid_capstyle='round', zorder=z + 1)
        ax.plot([X(hq), X(tip)], [Y(hq), Y(tip)], color='#d8dce2', lw=5 if blade > 1.3 else 4, alpha=alpha, solid_capstyle='round', zorder=z + 2)
        ax.plot([X(base_), X(hq + 0.08 * dq)], [Y(base_), Y(hq + 0.08 * dq)], color='#6b4a2a', lw=5.5, alpha=alpha, zorder=z + 3)
        tips.append((X(tip), Y(tip)))
    return tips
