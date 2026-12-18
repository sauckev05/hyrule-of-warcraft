"""Frames of a hero clip from a neli_check dump of the built model (body geosets only), to check a new clip.
    check_clip.py <model.m2> <dump.txt> <anim id> <out.png> [ms,ms,...]"""
import sys, os, numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'content')); sys.path.insert(0, os.path.join(HERE, '..', 'heavy_blow_bodies'))
from hero.m2 import M2
from m2pose import pose, skin, seq
model, dump, aid, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
ids = [s['id'] for s in M2(model).subs]
KEEP = {0, 7, 101, 201, 301, 401, 501, 701, 1301}
bones, subs, seqs = [], [], []; cur = cs = None
for ln in open(dump):
    p = ln.split()
    if not p: continue
    k = p[0]
    if k == 'B': bones.append((int(p[2]), np.array(list(map(float, p[3:6])))))
    elif k == 'S': cur = dict(V=[], I=[]); subs.append(cur)
    elif k == 'V': cur['V'].append([float(x) for x in p[1:]])
    elif k == 'I': cur['I'] = [int(x) for x in p[1:]]
    elif k == 'Q': cs = dict(aid=int(p[2]), dur=float(p[4]), T={}, R={}, C={}); seqs.append(cs)
    elif k in ('T', 'R', 'C') and cs is not None:
        cs[k][int(p[1])] = [(float(kv.split(':')[0]), [float(x) for x in kv.split(':')[1].split(',')]) for kv in p[2:]]
sel = [i for i, g in enumerate(ids) if g in KEEP]
V = np.concatenate([np.array(subs[i]['V']) for i in sel]); offs = np.cumsum([0] + [len(subs[i]['V']) for i in sel])
F = np.concatenate([np.array(subs[i]['I']).reshape(-1, 3) + offs[k] for k, i in enumerate(sel)])
m = dict(bones=bones, seqs=seqs, V=V, F=F); si = seq(m, aid); dur = seqs[si]['dur']
fr = [int(x) for x in sys.argv[5].split(',')] if len(sys.argv) > 5 else [int(dur * 1000 * f) for f in np.linspace(0, 1, 7)]
L = np.array([0.45, -0.7, 0.55]); L /= np.linalg.norm(L)
a = np.radians(-40); Y = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
fig, axs = plt.subplots(1, len(fr), figsize=(3 * len(fr), 4.2))
for ax, t in zip(axs, fr):
    P = skin(m, pose(m, si, t / 1000 / dur)) @ Y.T
    tri = F[np.argsort(P[F][:, :, 1].mean(1))[::-1]]
    n = np.cross(P[tri[:, 1]] - P[tri[:, 0]], P[tri[:, 2]] - P[tri[:, 0]]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
    sh = 0.3 + 0.65 * np.abs(n @ L)
    ax.add_collection(PolyCollection(np.stack([P[tri][:, :, 0], P[tri][:, :, 2]], -1), facecolors=np.c_[sh * .6, sh * .62, sh * .68], edgecolors='none'))
    ax.plot([-2, 3], [0, 0], color='g'); ax.set_xlim(-1.2, 1.8); ax.set_ylim(-0.1, 2.3); ax.set_aspect('equal'); ax.axis('off'); ax.set_title('%d ms' % t)
fig.tight_layout(); fig.savefig(out, dpi=60)
