import numpy as np, sys
sys.argv=['x','none']
exec(open('pose.py').read().split("if __name__=='__main__':")[0])
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
si=seq_of(58); dur=seqs[si]['dur']
VZ=5.0; G_=19.29; FLIGHT=2*VZ/G_; D=6.0; POSE=0.42; DRAW=0.3; RELEASE=FLIGHT-0.2
def clip_t(t):
    if t<=DRAW: return POSE*dur*t/DRAW
    if t<=RELEASE: return POSE*dur
    return min(dur, POSE*dur+(t-RELEASE))
def body(t):
    tt=min(t,FLIGHT); return np.array([-D*tt/FLIGHT, 0, VZ*tt-0.5*G_*tt*tt])
fig,ax=plt.subplots(figsize=(13,4.2))
times=[0.0,0.15,0.3,0.42,FLIGHT,FLIGHT+0.22]
cols=plt.cm.Greys(np.linspace(0.35,0.85,len(times)))
for k,t in enumerate(times):
    G=pose(si,clip_t(t)); V=np.concatenate([np.array(x['V']) for x in subs]); J=V[:,5:9].astype(int); W=V[:,9:13]
    offs=np.cumsum([0]+[len(x['V']) for x in subs]); hv=np.c_[V[:,:3],np.ones(len(V))]; P=np.zeros((len(V),3))
    for j in range(4): P+=W[:,j:j+1]*np.einsum('nij,nj->ni',G[J[:,j]],hv)[:,:3]
    off=body(t); off[0]=-off[0]  # hero faces +x in model; leap goes to screen-left => mirror: screen x = -P.x
    F=np.concatenate([np.array(x['I']).reshape(-1,3)+offs[i] for i,x in enumerate(subs)])
    sx=-P[:,0]-D*min(t,FLIGHT)/FLIGHT + 9 - 0.0; sy=P[:,2]+body(t)[2]
    sx=sx- k*0.0
    depth=P[:,1]; tri=F[np.argsort(depth[F].mean(1))]
    c=cols[k]; ax.add_collection(PolyCollection(np.stack([sx[tri],sy[tri]],-1),facecolors=[c],edgecolors='none',alpha=0.9))
    h=G[HAND_BONE]@np.r_[HAND_POS,1]; d=G[HAND_BONE][:3,:3]@np.array([1.,0,0]); tip=h[:3]+1.3*d; base=h[:3]-0.25*d
    X=lambda p:-p[0]-D*min(t,FLIGHT)/FLIGHT+9; Y=lambda p:p[2]+body(t)[2]
    ax.plot([X(base),X(tip)],[Y(base),Y(tip)],color='#4a7fb5' if t<RELEASE else '#c0392b',lw=3,solid_capstyle='round')
    lab='%.2fs'%t + ('\nheld' if DRAW<t<=RELEASE else '') + ('\nLAND: x2 hit' if abs(t-FLIGHT)<1e-6 else '') + ('\nslash into\nthe ground' if t>FLIGHT+0.1 else '')
    ax.text(X(h[:3]), -0.55, lab, ha='center', fontsize=8)
# enemy dummy
ax.add_patch(plt.Rectangle((1.2,0),0.9,2.1,color='#b9823f',alpha=0.5)); ax.text(1.65,2.25,'enemy',ha='center',fontsize=8)
ax.plot([0.5,11],[0,0],color='#55704a',lw=2)
ax.set_xlim(0.5,11);ax.set_ylim(-0.8,3.4);ax.set_aspect('equal');ax.axis('off')
ax.set_title('Jump Attack (locked on, forward + 5): leap ~6 yd, sword raised overhead in the air (blue), downward slash released 0.2 s before landing (red)',fontsize=9)
fig.tight_layout(); fig.savefig('/tmp/jr/jump_attack_arc.png',dpi=90)
