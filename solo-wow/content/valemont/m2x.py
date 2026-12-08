import sys, struct, numpy as np
sys.path.insert(0,'/home/claude/hyrule-of-warcraft/solo-wow/tools'); import mpq
D='/mnt/user-data/uploads/New folder/SoloCraft 1.12.1/Data/'
ARCS=[mpq.Archive(D+'patch-2.MPQ'),mpq.Archive(D+'model.MPQ')]
NAMES=[n for n in ARCS[1].read('(listfile)').decode('latin1').split('\r\n') if n.lower().endswith('.m2')]
def find(stem):
    h=[n for n in NAMES if n.lower().endswith('\\'+stem.lower()+'.m2')]; return h[0] if h else None
def extract(path, out, b=None):
    if b is None: b=mpq.read_chain(ARCS,path)
    u=lambda o:struct.unpack_from('<II',b,o)
    nv,ov=u(0x44); V=np.array([struct.unpack_from('<3f',b,ov+i*48) for i in range(nv)])
    nt,ot=u(0x5C); tex=[]
    for i in range(nt):
        t,f,ln,no=struct.unpack_from('<IIII',b,ot+i*16); tex.append(b[no:no+ln].rstrip(b'\0').decode('latin1').upper().split('\\')[-1] if ln else 'TYPE%d'%t)
    nl,ol=u(0x94); tl=struct.unpack_from('<%dh'%nl,b,ol) if nl else ()
    vo=u(0x4C)[1]
    ni,oi=struct.unpack_from('<II',b,vo); ntr,otr=struct.unpack_from('<II',b,vo+8); ns,os_=struct.unpack_from('<II',b,vo+24); nu,ou=struct.unpack_from('<II',b,vo+32)
    idx=np.array(struct.unpack_from('<%dH'%ni,b,oi)); tri=np.array(struct.unpack_from('<%dH'%ntr,b,otr))
    subtex={}
    for i in range(nu):
        f=struct.unpack_from('<12H',b,ou+i*24); subtex.setdefault(f[2], tex[tl[f[8]]] if f[8]<len(tl) and tl[f[8]]>=0 else 'X')
    names=sorted(set(subtex.values())|{'X'}); F=[];M=[]
    for s in range(ns):
        f=struct.unpack_from('<10H',b,os_+s*32); i0,ic=f[4],f[5]
        t=tri[i0:i0+ic].reshape(-1,3); F.append(idx[t]); M+=[names.index(subtex.get(s,'X'))]*len(t)
    F=np.vstack(F); np.savez(out,V=V,F=F,M=np.array(M),T=np.array(names))
    u_=V[np.unique(F)]; return (u_.max(0)-u_.min(0)).round(2), names
if __name__=='__main__':
    for stem in sys.argv[1:]:
        p=find(stem)
        if p is None: print(stem,'NOT FOUND'); continue
        print(stem, *extract(p,'/tmp/wmo/props/%s.npz'%stem))
