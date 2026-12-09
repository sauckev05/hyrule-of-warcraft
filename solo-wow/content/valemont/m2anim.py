"""Vanilla M2: skin a model at the first frame of a given animation id (147 Closed, 149 Opened)."""
import sys, struct, numpy as np
sys.path.insert(0,'/tmp/wmo'); import m2x
def qmat(q):
    x,y,z,w=q; n=np.sqrt(x*x+y*y+z*z+w*w) or 1; x,y,z,w=x/n,y/n,z/n,w/n
    return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
class M2:
    def __init__(s,path):
        b=s.b=m2x.mpq.read_chain(m2x.ARCS,path); u=lambda o:struct.unpack_from('<II',b,o)
        na,oa=u(0x1C); s.anims=[struct.unpack_from('<HHII',b,oa+i*68) for i in range(na)]
        nb,ob=u(0x34); s.bones=[]
        for i in range(nb):
            o=ob+i*108; kb,fl,par,sm=struct.unpack_from('<iIhH',b,o)
            tr=[struct.unpack_from('<Hh6I',b,o+12+k*28) for k in range(3)]
            piv=np.array(struct.unpack_from('<3f',b,o+96)); s.bones.append((par,tr,piv))
        nv,ov=u(0x44); s.V=np.array([struct.unpack_from('<3f',b,ov+i*48) for i in range(nv)])
        s.W=np.array([struct.unpack_from('<4B',b,ov+i*48+12) for i in range(nv)])/255.0
        s.I=np.array([struct.unpack_from('<4B',b,ov+i*48+16) for i in range(nv)])
    def val(s,track,ai,t,size,fmt,default):
        it,gs,nr,orr,nt,ot,nv,ov=track
        if nv==0: return default
        if nr and ai<nr:
            a,bb=struct.unpack_from('<II',s.b,orr+ai*8)
        else: a,bb=0,nv-1
        if bb<a: return default
        times=struct.unpack_from('<%dI'%nt,s.b,ot)
        best=a
        for k in range(a,bb+1):
            if times[k]<=t: best=k
        return np.array(struct.unpack_from(fmt,s.b,ov+best*size))
    def pose(s,anim_id,frac=0.0):
        ai=[i for i,a in enumerate(s.anims) if a[0]==anim_id]
        if not ai: return None
        ai=ai[0]; st,en=s.anims[ai][2],s.anims[ai][3]; t=st+(en-st)*frac
        Ms=[]
        for par,tr,piv in s.bones:
            T=s.val(tr[0],ai,t,12,'<3f',np.zeros(3)); R=s.val(tr[1],ai,t,16,'<4f',np.array([0,0,0,1.0])); S=s.val(tr[2],ai,t,12,'<3f',np.ones(3))
            M=np.eye(4); M[:3,:3]=qmat(R)*S; M[:3,3]=piv+T-(qmat(R)*S)@piv
            if par>=0: M=Ms[par]@M
            Ms.append(M)
        Ms=np.array(Ms) if Ms else np.zeros((0,4,4))
        out=np.zeros_like(s.V)
        if len(Ms)==0: return s.V.copy()
        for k in range(4):
            Mk=Ms[s.I[:,k]]; p=np.einsum('nij,nj->ni',Mk[:,:3,:3],s.V)+Mk[:,:3,3]; out+=p*s.W[:,k:k+1]
        return out
if __name__=='__main__':
    for stem in sys.argv[1:]:
        p=m2x.find(stem); m=M2(p)
        print(stem, 'anims',sorted({a[0] for a in m.anims}),'bones',len(m.bones))
        c=m.pose(147); o=m.pose(149) if m.pose(149) is not None else m.pose(148,0.999)
        if c is None: c=m.V
        d=np.linalg.norm(o-c,axis=1); print('  moved max %.2f  mean %.2f'%(d.max(),d.mean()), 'bbox open',(o.max(0)-o.min(0)).round(2),'closed',(c.max(0)-c.min(0)).round(2))
        np.savez('/tmp/wmo/anim/%s.npz'%stem,C=c,O=o)
def mesh(stem):
    """faces, uv and the texture (png path or None) of each face, from the first view"""
    import os
    from PIL import Image
    p=m2x.find(stem); b=m2x.mpq.read_chain(m2x.ARCS,p); u=lambda o:struct.unpack_from('<II',b,o)
    nv,ov=u(0x44); UV=np.array([struct.unpack_from('<2f',b,ov+i*48+32) for i in range(nv)])
    nt,ot=u(0x5C); tex=[]
    for i in range(nt):
        t,f,ln,no=struct.unpack_from('<IIII',b,ot+i*16); tex.append(b[no:no+ln].rstrip(b'\0').decode('latin1') if ln else None)
    nl,ol=u(0x94); tl=struct.unpack_from('<%dh'%nl,b,ol) if nl else ()
    vo=u(0x4C)[1]
    ni,oi=struct.unpack_from('<II',b,vo); ntr,otr=struct.unpack_from('<II',b,vo+8); ns,os_=struct.unpack_from('<II',b,vo+24); nu,ou=struct.unpack_from('<II',b,vo+32)
    idx=np.array(struct.unpack_from('<%dH'%ni,b,oi)); tri=np.array(struct.unpack_from('<%dH'%ntr,b,otr))
    subtex={}
    for i in range(nu):
        f=struct.unpack_from('<12H',b,ou+i*24)
        if f[8]<len(tl) and tl[f[8]]>=0: subtex.setdefault(f[2],tex[tl[f[8]]])
    F=[];T=[]; pngs={}
    for s_ in range(ns):
        f=struct.unpack_from('<10H',b,os_+s_*32); t=tri[f[4]:f[4]+f[5]].reshape(-1,3); F.append(idx[t])
        tp=subtex.get(s_)
        if tp and tp not in pngs:
            out='/tmp/wmo/anim/tex_%s.png'%tp.split('\\')[-1].rsplit('.',1)[0]
            try:
                if not os.path.exists(out):
                    import io; Image.open(io.BytesIO(m2x.mpq.read_chain(m2x.ARCS,tp))).convert('RGBA').save(out)
                pngs[tp]=out
            except Exception as e: print('tex fail',tp,e); pngs[tp]=None
        T+=[pngs.get(tp) if tp else None]*len(t)
    return np.vstack(F),UV,T
