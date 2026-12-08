"""The furnished rooms of the three buildings (from interiors.py), placed in the building's own frame and carried into the manor by its matrix."""
import numpy as np, math, textwrap, bpy
from mathutils import Matrix, Vector
SRC_TXT=open('/tmp/wmo/interiors.py').read()
def section(name):
    a=SRC_TXT.index({'GHB':"if BLD=='GHB':     # the main house",'GHA':"elif BLD=='GHA':   # Neli's wing",'TOWER':"elif BLD=='TOWER':  # Lady Valemont's tower room"}[name]); a=SRC_TXT.index('\n',a)+1
    b=SRC_TXT.index('    LEVELS=',a); body=SRC_TXT[a:b]
    body='\n'.join(l for l in body.split('\n') if 'primitive_uv_sphere_add' not in l and 'neli(' not in l)
    return textwrap.dedent(body)
GOLD=(0.85,0.65,0.25); WOOD=(0.11,0.06,0.08); PURP=(0.32,0.06,0.42); DEEP=(0.22,0.04,0.30); QUILT=(0.42,0.10,0.52); LAV=(0.62,0.45,0.78); PINK=(0.80,0.48,0.66); IRON=(0.06,0.05,0.07)
C_BED={}; C_NELIBED={}; C_WOOD={}; C_SHELF={}; C_CHAIR={}; C_WHITE={}
N,S_,E,W=math.pi/2,-math.pi/2,0.0,math.pi
def furnish(B, b, env):
    """B: 'GHB'|'GHA'|'TOWER'; b: the prep() dict (local V, kept F/M, Mtx); env: build_manor's globals (doodad, banner_geo, box, mat)"""
    V=b['V']; F=b['F'][b['M']!=255]; P=V[F]; n=np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]); ar=np.linalg.norm(n,axis=1); NZ=n[:,2]/(ar+1e-9)
    UPT=P[NZ>0.7]; DNT=P[NZ<-0.7]
    if B=='TOWER':
        UPT=np.vstack([UPT,np.array([[[-30.5+20*math.cos(a),20*math.sin(a),34.3],[-30.5+20*math.cos(a+0.2),20*math.sin(a+0.2),34.3],[-30.5,0,34.3]] for a in np.arange(0,2*math.pi,0.2)])])
    def _hit(tris,x,y):
        a,b_,c_=tris[:,0],tris[:,1],tris[:,2]; v0=b_[:,:2]-a[:,:2]; v1=c_[:,:2]-a[:,:2]; v2=np.array([x,y])-a[:,:2]
        den=v0[:,0]*v1[:,1]-v1[:,0]*v0[:,1]; den=np.where(np.abs(den)<1e-9,1e-9,den)
        u=(v2[:,0]*v1[:,1]-v1[:,0]*v2[:,1])/den; v=(v0[:,0]*v2[:,1]-v2[:,0]*v0[:,1])/den; ok=(u>=-1e-4)&(v>=-1e-4)&(u+v<=1+1e-4)
        return a[:,2]+u*(b_[:,2]-a[:,2])+v*(c_[:,2]-a[:,2]), ok
    def floor_at(x,y,zmax):
        z,ok=_hit(UPT,x,y); z=z[ok&(z<zmax)]; return float(z.max()) if len(z) else zmax-1.5
    def ceil_at(x,y,zf):
        z,ok=_hit(DNT,x,y); z=z[ok&(z>zf+2.5)]; return float(z.min()) if len(z) else zf+9
    Mw=b['Mtx']
    def prop(key,x,y,z,scale,rot,colors=None,align='bottom',emit=None,skip=(),name=None,sx=None):
        rot+= {'KarazahnBookshelfLarge':math.pi/2,'KarazahnBookshelfSmall':math.pi/2}.get(key,0.0)
        env['doodad'](key,x,y,z,scale,rot,align,Mw=Mw)
    def put(key,x,y,lvl,scale,rot,colors=None,**kw): prop(key,x,y,floor_at(x,y,lvl)+0.02,scale,rot,colors,**kw)
    def light(*a,**k): pass
    def fill(*a,**k): pass
    def chandelier(x,y,lvl,scale=0.45,e=2500,drop=0.0):
        f=floor_at(x,y,lvl); c_=ceil_at(x,y,f); scale=min(scale,0.40*(c_-drop-f)/13.71)
        prop('KarazanChandelier_01',x,y,c_-drop,scale,0,align='top')
    def banner(x,y,lvl,a,s=1.0):
        f=floor_at(x,y,lvl); env['banner_geo'](x,y,f+3.3*s,a,1.05*s,Mw=Mw)
    def painting(x,y,lvl,a,k=0,s=1.0):
        f=floor_at(x,y,lvl); prop(['Painting06','Painting10','Painting14','Painting15'][k%4],x,y,f+4.0,s,a)
    def rug(x,y,lvl,key='KarazahnRugPurple',s=1.0,a=0.0,gold=True):
        f=floor_at(x,y,lvl); prop(key,x,y,f+0.05,s,a)
    def box(c,sz,m,name='box'):
        o=env['box'](c,sz,m); o.matrix_world=Mw@o.matrix_world; return o
    mat=env['mat']
    def fireplace(x,y,lvl,a,w=3.6):
        f=floor_at(x,y,lvl); ca,sa=math.cos(a),math.sin(a); X_=abs(ca)>0.5
        box((x-0.5*ca,y-0.5*sa,f+2.6),(1.1 if X_ else w,w if X_ else 1.1,2.6),mat('fstone',(0.20,0.18,0.22)))
        box((x+0.15*ca,y+0.15*sa,f+1.3),(0.3 if X_ else 1.8,1.8 if X_ else 0.3,1.3),mat('firebox',(0.02,0.02,0.02)))
        box((x+0.35*ca,y+0.35*sa,f+0.5),(0.25 if X_ else 1.4,1.4 if X_ else 0.25,0.4),mat('fire',(1.0,0.45,0.1),12))
        box((x+0.7*ca,y+0.7*sa,f+5.3),(0.3 if X_ else w+0.5,w+0.5 if X_ else 0.3,0.25),mat('goldtrim',GOLD))
        return f
    def candelabra(x,y,lvl,s=1.1): put('CandelabraTall01',x,y,lvl,s,0)
    def neli(*a,**k): pass
    ns=dict(globals()); ns.update(dict(put=put,prop=prop,light=light,fill=fill,chandelier=chandelier,banner=banner,painting=painting,rug=rug,box=box,mat=mat,
            fireplace=fireplace,candelabra=candelabra,neli=neli,floor_at=floor_at,ceil_at=ceil_at,bpy=bpy,math=math,np=np))
    exec(section(B),ns)
