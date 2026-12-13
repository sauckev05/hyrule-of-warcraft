import numpy as np, sys, os
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
DUMP='/tmp/hm_dump.txt'
bones,subs,seqs=[],[],[];cur=None;cs=None
for ln in open(DUMP):
    p=ln.split()
    if not p: continue
    if p[0]=='B': bones.append((int(p[2]),np.array(list(map(float,p[3:6])))))
    elif p[0]=='S': cur=dict(V=[],I=[]); subs.append(cur)
    elif p[0]=='V': cur['V'].append([float(x) for x in p[1:]])
    elif p[0]=='I': cur['I']=[int(x) for x in p[1:]]
    elif p[0]=='Q': cs=dict(aid=int(p[2]),dur=float(p[4]),T={},R={},C={}); seqs.append(cs)
    elif p[0] in 'TRC':
        ks=[]
        for kv in p[2:]:
            t,v=kv.split(':'); ks.append((float(t),[float(x) for x in v.split(',')]))
        cs[p[0]][int(p[1])]=ks
def samp(keys,t,d):
    if not keys: return d
    if t<=keys[0][0]: return keys[0][1]
    for (t0,a),(t1,b) in zip(keys,keys[1:]):
        if t0<=t<=t1:
            u=(t-t0)/max(1e-9,t1-t0)
            if len(a)==4:
                a_=np.array(a);b_=np.array(b)
                if a_.dot(b_)<0:b_=-b_
                q=a_+(b_-a_)*u; return list(q/np.linalg.norm(q))
            return [x+(y-x)*u for x,y in zip(a,b)]
    return keys[-1][1]
def qm(x,y,z,w):
    return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
def T(v): M=np.eye(4); M[:3,3]=v; return M
def pose(si,t):
    s=seqs[si];G=[]
    for i,(par,piv) in enumerate(bones):
        tt=np.array(samp(s['T'].get(i),t,[0,0,0]));r=samp(s['R'].get(i),t,[0,0,0,1]);sc=samp(s['C'].get(i),t,[1,1,1])
        R=np.eye(4);R[:3,:3]=qm(*r)@np.diag(sc)
        M=T(piv+tt)@R@T(-piv)
        G.append(G[par]@M if par>=0 else M)
    return np.array(G)
SKIP=set()
def seq_of(aid): return next(i for i,s in enumerate(seqs) if s['aid']==aid)
HAND_BONE, HAND_POS = 104, np.array([-0.0585,-0.4757,0.9041])
def draw(ax, si, t, axis, title, view=(1,0)):
    G=pose(si,t); V=np.concatenate([np.array(x['V']) for x in subs]); J=V[:,5:9].astype(int); W=V[:,9:13]
    offs=np.cumsum([0]+[len(x['V']) for x in subs])
    hv=np.c_[V[:,:3],np.ones(len(V))]; P=np.zeros((len(V),3))
    for j in range(4): P+=W[:,j:j+1]*np.einsum('nij,nj->ni',G[J[:,j]],hv)[:,:3]
    F=np.concatenate([np.array(x['I']).reshape(-1,3)+offs[k] for k,x in enumerate(subs) if k not in SKIP])
    # camera: looking from the hero's side: view axis (side = -Y looks at the right side)
    vx,vy=view   # screen x = dot(P, right), y = z
    right=np.array([vy,-vx,0.0]) if False else np.array([-vy,vx,0.0])
    fwd=np.array([vx,vy,0.0])
    sx=P@np.array([fwd[1],-fwd[0],0]); sy=P[:,2]; depth=P@fwd
    tri=F[np.argsort(-depth[F].mean(1))]
    n=np.cross(P[tri[:,1]]-P[tri[:,0]],P[tri[:,2]]-P[tri[:,0]]); n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-9
    shade=0.35+0.6*np.clip(np.abs(n@np.array([0.5,-0.6,0.62])),0,1)
    pc=PolyCollection(np.stack([sx[tri],sy[tri]],-1),facecolors=[(0.62*c,0.66*c,0.72*c) for c in shade],edgecolors='none')
    ax.add_collection(pc)
    h=G[HAND_BONE]@np.r_[HAND_POS,1]; d=G[HAND_BONE][:3,:3]@axis
    tip=h[:3]+1.3*d
    hx=lambda p:p@np.array([fwd[1],-fwd[0],0])
    ax.plot([hx(h[:3]-0.25*d),hx(tip)],[h[2]-0.25*d[2],tip[2]],color='#c8ccd2',lw=4,solid_capstyle='round')
    ax.plot([hx(h[:3]-0.25*d),hx(h[:3]+0.05*d)],[h[2]-0.25*d[2],h[2]+0.05*d[2]],color='#6b4a2a',lw=5)
    ax.set_xlim(-1.6,1.6);ax.set_ylim(-0.4,2.6);ax.set_aspect('equal');ax.axis('off');ax.set_title(title,fontsize=9)
if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='axes':
        si=seq_of(27); fig,axs=plt.subplots(1,6,figsize=(15,3.4))
        for ax,(nm,a) in zip(axs,[('+x',[1,0,0]),('-x',[-1,0,0]),('+y',[0,1,0]),('-y',[0,-1,0]),('+z',[0,0,1]),('-z',[0,0,-1])]):
            draw(ax,si,0.3,np.array(a,float),'Ready2H '+nm,view=(0,-1))
        fig.savefig('/tmp/jr/axes.png',dpi=80)
    if mode=='swing':
        aid=int(sys.argv[2]); ax_=np.array(eval(sys.argv[3]),float); si=seq_of(aid); d=seqs[si]['dur']
        fs=[float(x) for x in sys.argv[4].split(',')]
        fig,axs=plt.subplots(1,len(fs),figsize=(2.6*len(fs),3.6))
        for ax,f in zip(axs,fs): draw(ax,si,d*f,ax_,'%d @ %.2f'%(aid,f),view=(0,-1))
        fig.savefig('/tmp/jr/swing_%d.png'%aid,dpi=80)
