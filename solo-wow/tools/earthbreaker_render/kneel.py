"""Kneel Smash pose builder: the hero's lower body from a kneel clip, the upper body (bone 20, the spine, and
everything under it) from the two-handed swing - the clip the game will play is built the same way."""
import numpy as np, sys, os, struct
HERE = os.path.dirname(os.path.abspath(__file__))
_argv = sys.argv; sys.argv = ['x', 'none']
_cwd = os.getcwd(); os.chdir(os.path.join(HERE, '..', 'jump_attack_render'))
exec(open('pose.py').read().split("if __name__=='__main__':")[0])
os.chdir(_cwd); sys.argv = _argv
UPPER = set()
for i, (par, piv) in enumerate(bones):
    if i == 20 or par in UPPER:
        UPPER.add(i)


def local(s, i, t):
    par, piv = bones[i]
    tt = np.array(samp(s['T'].get(i), t, [0, 0, 0])); r = samp(s['R'].get(i), t, [0, 0, 0, 1]); sc = samp(s['C'].get(i), t, [1, 1, 1])
    R = np.eye(4); R[:3, :3] = qm(*r) @ np.diag(sc)
    return T(piv + tt) @ R @ T(-piv)


def hybrid(low, tl, up, tu, blend=1.0, stand=None, ts=0.0, lean=0.0):
    """lower body from clip `low` at tl (blended from `stand` at ts by `blend`), upper body from `up` at tu"""
    sl, su = seqs[seq_of(low)], seqs[seq_of(up)]
    ss = seqs[seq_of(stand)] if stand is not None else None
    G = []
    for i, (par, piv) in enumerate(bones):
        if i in UPPER:
            M = local(su, i, tu)
            if i == 20 and lean:                                  # the upper body leans forward into the smash
                a = np.radians(lean); Ry = np.eye(4)
                Ry[:3, :3] = [[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]]
                M = M @ T(piv) @ Ry @ T(-piv)
        else:
            M = local(sl, i, tl)
            if ss is not None and blend < 1.0:
                M = (1 - blend) * local(ss, i, ts) + blend * M      # small-angle blend, good enough for a render
        G.append(G[par] @ M if par >= 0 else M)
    return np.array(G)
