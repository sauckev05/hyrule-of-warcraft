import numpy as np, sys, struct
sys.argv=['x','none']
exec(open('pose.py').read().split("if __name__=='__main__':")[0])
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
b=open('/tmp/HumanMale.m2','rb').read()
nv,ov=struct.unpack_from('<II',b,0x4C); v=struct.unpack_from('<10I',b,ov)
gids=[struct.unpack_from('<H',b,v[7]+i*32)[0] for i in range(v[6])]
KEEP={0,5,101,201,301,401,501,702,1301,903,1002,1102}
SHOW=[i for i,g in enumerate(gids) if g in KEEP]
si=seq_of(57); dur=seqs[si]['dur']
V=np.concatenate([np.array(subs[i]['V']) for i in SHOW]); offs=np.cumsum([0]+[len(subs[i]['V']) for i in SHOW])
F=np.concatenate([np.array(subs[i]['I']).reshape(-1,3)+offs[k] for k,i in enumerate(SHOW)])
J=V[:,5:9].astype(int); W=V[:,9:13]; hv=np.c_[V[:,:3],np.ones(len(V))]
L=np.array([0.45,-0.75,0.5]); L/=np.linalg.norm(L)
def draw(ax, frac, tint, xoff, title, glow=False):
    G=pose(si,dur*frac); P=np.zeros((len(V),3))
    for j in range(4): P+=W[:,j:j+1]*np.einsum('nij,nj->ni',G[J[:,j]],hv)[:,:3]
    # 3/4 view: rotate so the model (facing +X) faces screen-right and a little toward the camera
    a=np.radians(-35); R=np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1]])
    Q=P@R.T
    sx=Q[:,0]+xoff; sy=Q[:,2]; depth=Q[:,1]
    tri=F[np.argsort(-depth[F].mean(1))]
    n=np.cross(Q[tri[:,1]]-Q[tri[:,0]],Q[tri[:,2]]-Q[tri[:,0]]); n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-9
    sh=0.35+0.65*np.clip(np.abs(n@L),0,1)
    base=np.array([0.62,0.62,0.66]); red=np.array([1.0,0.18,0.12])
    col=(base*(1-tint)+red*tint)
    cols=np.clip(sh[:,None]*col[None,:]*(1+0.35*tint),0,1)
    ax.add_collection(PolyCollection(np.stack([sx[tri],sy[tri]],-1),facecolors=cols,edgecolors='none'))
    h=G[HAND_BONE]@np.r_[HAND_POS,1]; d=G[HAND_BONE][:3,:3]@np.array([1.,0,0])
    hq=R@h[:3]; dq=R@d; tip=hq+1.25*dq; base_=hq-0.22*dq
    ax.plot([base_[0]+xoff,tip[0]+xoff],[base_[2],tip[2]],color='#d8dce2',lw=3.5,solid_capstyle='round',zorder=5)
    ax.plot([base_[0]+xoff,hq[0]+0.05*dq[0]+xoff],[base_[2],hq[2]+0.05*dq[2]],color='#6b4a2a',lw=4.5,zorder=6)
    if glow and tint>0:
        ax.add_patch(plt.Circle((xoff+0.1,1.1),1.15,color=(1,0.15,0.1),alpha=0.10*tint,zorder=0))
    ax.text(xoff+0.1,-0.42,title,ha='center',va='top',fontsize=8.5)
fig,ax=plt.subplots(figsize=(16,4.6))
frames=[(0.05,0.0,0.0,'0.0 s\ngrowl, the sword\nstarts to rise'),
        (0.30,0.33,0.25,'0.4 s\nsword drawn back,\ncreeping in, reddening'),
        (0.30,0.66,0.5,'0.8 s\nheld, redder'),
        (0.30,1.0,0.75,'1.2 s\nfull red:\nroll / jump / shield now!'),
        (0.52,1.0,1.35,'1.25 s\nthe lunge: the blow\nlands (or misses)'),
        (0.80,0.0,2.3,'after\nthe red fades;\nhis recovery')]
for k,(frac,tint,creep,title) in enumerate(frames):
    draw(ax,frac,tint,k*2.55+creep,title,glow=True)
ax.annotate("",xy=(17.3,0.9),xytext=(16.5,0.9),arrowprops=dict(arrowstyle="<-",color="#555"))
ax.text(17.5,0.9,'the hero\nis this way',fontsize=8,va='center',color='#555')
ax.plot([-1.2,18.5],[-0.02,-0.02],color='#55704a',lw=2)
ax.set_xlim(-1.3,18.6); ax.set_ylim(-1.1,2.6); ax.set_aspect('equal'); ax.axis('off')
ax.set_title("Van Cleef's heavy blow, step 4 (mannequin of his human male body; his own outfit and two swords in game)",fontsize=10)
fig.tight_layout(); fig.savefig('/tmp/jr/vancleef_windup.png',dpi=95)
