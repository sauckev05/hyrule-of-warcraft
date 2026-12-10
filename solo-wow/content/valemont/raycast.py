import sys, numpy as np
sys.path.insert(0,'/home/claude/hyrule-of-warcraft/solo-wow/content/valemont'); import wmo_geom as G
CX,CY=-9124.162011439184,-1040.2726065515856
def load(d):
    T=[];GI=[];MI=[];FI=[]
    for gi in range(9):
        g=G.Group(d+'/World/wmo/Azeroth/Buildings/Valemont/ValemontManor_%03d.wmo'%gi); P,M=g.faces(); live=np.array([len(set(f))==3 for f in g.movi])
        T.append(P[live]); GI+= [gi]*int(live.sum()); MI+=list(M[live]); FI+=list(np.where(live)[0])
    return np.vstack(T),np.array(GI),np.array(MI),np.array(FI)
def cast(D,o,d,k=4):
    tri,gid,mid,fid=D; o=np.array(o,float); d=np.array(d,float); d/=np.linalg.norm(d)
    v0,v1,v2=tri[:,0],tri[:,1],tri[:,2]; e1=v1-v0; e2=v2-v0; p=np.cross(d,e2); det=(e1*p).sum(1)
    ok=np.abs(det)>1e-9; inv=np.where(ok,1/np.where(ok,det,1),0); s=o-v0; u=(s*p).sum(1)*inv; q=np.cross(s,e1); v=(q*d).sum(1)*inv; t=(e2*q).sum(1)*inv
    hit=ok&(u>=0)&(v>=0)&(u+v<=1)&(t>0.01); idx=np.where(hit)[0]; idx=idx[np.argsort(t[idx])]
    return [(round(float(t[i]),2), int(gid[i]), int(mid[i]), int(fid[i]), (o+d*t[i]).round(2).tolist()) for i in idx[:k]]
