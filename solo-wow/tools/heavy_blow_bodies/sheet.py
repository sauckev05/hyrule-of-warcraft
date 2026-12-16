import sys, numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from m2pose import *
rows=[('Bear',[16,55,118,176,178]),('Wolf',[16,118,130]),('Raptor',[16]),('MountainGiant',[16,107]),('ElementalEarth',[16]),('GolemStone',[16,124]),('DragonOnyxia',[16,181,180,74]),('Scorpion',[16,118]),('Tarantula',[16,53])]
want=sys.argv[1:] or [r[0] for r in rows]
L=np.array([0.4,-0.7,0.6]);L/=np.linalg.norm(L)
for name,aids in rows:
    if name not in want: continue
    m=load(f'/tmp/crx/{name}.txt'); fr=np.linspace(0,1,9)
    fig,axs=plt.subplots(len(aids),9,figsize=(18,2.2*len(aids)),squeeze=False)
    for r,aid in enumerate(aids):
        si=seq(m,aid)
        for c,f in enumerate(fr):
            P=skin(m,pose(m,si,f)); F=m['F']; ax=axs[r][c]
            tri=F[np.argsort(P[F][:,:,1].mean(1))[::-1]]
            n=np.cross(P[tri[:,1]]-P[tri[:,0]],P[tri[:,2]]-P[tri[:,0]]);n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-9
            sh=0.3+0.65*np.abs(n@L)
            ax.add_collection(PolyCollection(np.stack([P[tri][:,:,0],P[tri][:,:,2]],-1),facecolors=np.c_[sh*.6,sh*.62,sh*.68],edgecolors='none'))
            ax.set_xlim(P[:,0].min()-0.3,P[:,0].max()+0.3); ax.set_ylim(P[:,2].min()-0.2,P[:,2].max()+0.2)
            ax.set_aspect('equal'); ax.axis('off'); ax.set_title(f'{aid} {f:.3f}',fontsize=7)
    fig.tight_layout(); fig.savefig(f'/tmp/crx/sheet_{name}.png',dpi=55); plt.close(fig)
    print(name)
