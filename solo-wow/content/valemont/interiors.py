import bpy, numpy as np, math, os, sys
from mathutils import Vector, Matrix
from PIL import Image, ImageDraw, ImageFont
BLD=os.environ.get('BLD','GHB'); ONLY=os.environ.get('ONLY')
scn=bpy.context.scene; scn.render.engine='CYCLES'; scn.cycles.samples=int(os.environ.get('SPP','28')); scn.cycles.device='CPU'
scn.cycles.use_denoising=True; scn.render.resolution_x,scn.render.resolution_y=1280,800; scn.render.resolution_percentage=int(os.environ.get('PCT','100'))
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
w=bpy.data.worlds.new('w'); scn.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(0.40,0.42,0.58,1); w.node_tree.nodes['Background'].inputs[1].default_value=0.5
cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); scn.collection.objects.link(cam); scn.camera=cam; cam.data.clip_end=3000
MATS={}
def mat(name,c,emit=0.0,rough=0.8):
    if name in MATS: return MATS[name]
    m=bpy.data.materials.new(name); m.use_nodes=True; pb=m.node_tree.nodes['Principled BSDF']; pb.inputs['Base Color'].default_value=(*[x**2.2 for x in c],1); pb.inputs['Roughness'].default_value=rough
    if emit: pb.inputs['Emission Color'].default_value=(*[x**2.2 for x in c],1); pb.inputs['Emission Strength'].default_value=emit
    MATS[name]=m; return m
GOLD=(0.85,0.65,0.25); WOOD=(0.11,0.06,0.08); PURP=(0.32,0.06,0.42); DEEP=(0.22,0.04,0.30); QUILT=(0.42,0.10,0.52); LAV=(0.62,0.45,0.78); PINK=(0.80,0.48,0.66); IRON=(0.06,0.05,0.07)
PAL=[('WND_EXT',(0.62,0.38,0.95),2.0),('WINDOWS',(0.62,0.38,0.95),2.0),('ROOF',(0.30,0.11,0.42),0),('WOODROOF',(0.18,0.1,0.18),0),
('SUPPORTS',(0.10,0.08,0.10),0),('WOODTRIM',(0.10,0.08,0.10),0),('INT_TRIM',(0.10,0.07,0.09),0),('TRIM_02',(0.12,0.09,0.12),0),('TRIM',(0.22,0.20,0.25),0),
('INT_CEILING',(0.14,0.08,0.16),0),('CEILING',(0.14,0.08,0.16),0),('INT_FURNITURE',WOOD,0),('RUG',(0.4,0.05,0.35),0),('WROUGHT',IRON,0),('MINERAIL',IRON,0),
('INT_WALL',(0.27,0.25,0.30),0),('CELLAR',(0.20,0.18,0.21),0),('FLOOR',(0.18,0.12,0.16),0),('CANOPY',(0.38,0.06,0.45),0),('KNOB',GOLD,0)]
def stained():
    m=bpy.data.materials.new('stained'); m.use_nodes=True; nt=m.node_tree; pb=nt.nodes['Principled BSDF']
    vo=nt.nodes.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value=3.0
    tc=nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Object'],vo.inputs['Vector'])
    ramp=nt.nodes.new('ShaderNodeValToRGB'); el=ramp.color_ramp.elements
    el[0].color=(0.35,0.05,0.55,1); el[1].color=(0.75,0.25,0.95,1)
    e=el.new(0.35); e.color=(0.12,0.08,0.6,1); e=el.new(0.65); e.color=(0.85,0.1,0.45,1)
    sc=nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(vo.outputs['Color'],sc.inputs['Color']); nt.links.new(sc.outputs[0],ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'],pb.inputs['Emission Color']); nt.links.new(ramp.outputs['Color'],pb.inputs['Base Color']); pb.inputs['Emission Strength'].default_value=1.6
    return m
WIN=None
def pal(t):
    for k,c,e in PAL:
        if k in t: return c,e
    return (0.27,0.25,0.30),0
# ---- the checkered black-and-purple marble, the same as the entrance hall (4-yard tiles) ----
CK=bpy.data.materials.new('checker'); CK.use_nodes=True; nt=CK.node_tree; ck=nt.nodes.new('ShaderNodeTexChecker'); ck.inputs['Scale'].default_value=0.25
tc=nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Object'],ck.inputs['Vector'])
ck.inputs['Color1'].default_value=(0.02,0.018,0.025,1); ck.inputs['Color2'].default_value=(0.16,0.05,0.24,1)
nt.links.new(ck.outputs['Color'],nt.nodes['Principled BSDF'].inputs['Base Color']); nt.nodes['Principled BSDF'].inputs['Roughness'].default_value=0.25
def box(c,sz,m,name='box'):
    bpy.ops.mesh.primitive_cube_add(location=c); o=bpy.context.object; o.name=name; o.scale=sz; o.data.materials.append(m); return o
# ---------------- the building ----------------
d=np.load('/tmp/wmo/%s_mat.npz'%BLD); V=d['V']; F=d['F']; M=d['M']; T=[str(t) for t in d['T']]; G=d['G']; O=d['O']
if BLD=='GHA':
    from scipy.spatial import cKDTree
    c=V[F].mean(1); inner_=V[np.unique(F[~O])][:,:2]; near=cKDTree(inner_).query(c[:,:2])[0]<1.5
    side=np.array(['SIDEWALK' in T[m] for m in M]); keep=~(side|(O&~near&(c[:,2]<9.5)))
elif BLD=='TOWER':
    AX=np.array([-30.5,0.0]); c=V[F].mean(1); r=np.hypot(c[:,0]-AX[0],c[:,1]-AX[1])
    stairs=(G==2)&(c[:,2]<36)&(r<13); keep=((G==2)&~stairs)|(O&(c[:,2]>=32.4))
    keep&=~((c[:,2]<34.6)&(r<19.6)&~O)          # the old plank floor goes; a solid marble floor replaces it
else: keep=np.ones(len(F),bool)
keep&=~np.array([('INT_FURNITURE' in T[m]) or ('DEADMINESRUG' in T[m]) for m in M])
F=F[keep]; M=M[keep]; O=O[keep]
P=V[F]; nrm=np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]); ar=np.linalg.norm(nrm,axis=1); NZ=nrm[:,2]/(ar+1e-9); ZC=P[:,:,2].mean(1)
FLOORF=(~O)&(NZ>0.9)
UPT=P[(NZ>0.7)]; DNT=P[(NZ<-0.7)]
def _hit(tris,x,y):
    a,b,c_=tris[:,0],tris[:,1],tris[:,2]; v0=b[:,:2]-a[:,:2]; v1=c_[:,:2]-a[:,:2]; v2=np.array([x,y])-a[:,:2]
    den=v0[:,0]*v1[:,1]-v1[:,0]*v0[:,1]; den=np.where(np.abs(den)<1e-9,1e-9,den)
    u=(v2[:,0]*v1[:,1]-v1[:,0]*v2[:,1])/den; v=(v0[:,0]*v2[:,1]-v2[:,0]*v0[:,1])/den; ok=(u>=-1e-4)&(v>=-1e-4)&(u+v<=1+1e-4)
    return a[:,2]+u*(b[:,2]-a[:,2])+v*(c_[:,2]-a[:,2]), ok
def floor_at(x,y,zmax):
    z,ok=_hit(UPT,x,y); z=z[ok&(z<zmax)]; return float(z.max()) if len(z) else zmax-1.5
def ceil_at(x,y,zfloor):
    z,ok=_hit(DNT,x,y); z=z[ok&(z>zfloor+2.5)]; return float(z.min()) if len(z) else zfloor+9
def build(name,sel):
    Fs=F[sel]; Ms=M[sel].copy(); fl=FLOORF[sel]
    me=bpy.data.meshes.new(name); me.from_pydata(V.tolist(),[],Fs.tolist())
    global WIN
    for tx in T:
        if any(k in tx for k in ('WND_EXT','WINDOWS')):
            WIN=WIN or stained(); me.materials.append(WIN); continue
        c_,e=pal(tx); me.materials.append(mat('p_'+tx,c_,e))
    me.materials.append(CK); Ms[fl]=len(T)
    me.polygons.foreach_set('material_index',Ms.astype(int)); me.update(); ob=bpy.data.objects.new(name,me); scn.collection.objects.link(ob); return ob
WHOLE=build('bld',np.ones(len(F),bool))
if BLD=='TOWER':
    bpy.ops.mesh.primitive_cylinder_add(vertices=64,radius=19.8,depth=0.6,location=(-30.5,0,34.0)); t_=bpy.context.object; t_.name='towerfloor'; t_.data.materials.append(CK)
    bpy.ops.mesh.primitive_torus_add(major_radius=19.6,minor_radius=0.18,location=(-30.5,0,34.32)); bpy.context.object.data.materials.append(mat('goldtrim',GOLD,0,0.35))
    UPT=np.vstack([UPT,np.array([[[-30.5+20*math.cos(a),20*math.sin(a),34.3],[-30.5+20*math.cos(a+0.2),20*math.sin(a+0.2),34.3],[-30.5,0,34.3]] for a in np.arange(0,2*math.pi,0.2)])])
# ---------------- props ----------------
CACHE={}
def prop(key,x,y,z,scale,rot,colors,align='bottom',emit=None,skip=(),name=None,sx=None):
    d=np.load('/tmp/wmo/props/%s.npz'%key); Vp=d['V']; Fp=d['F']; Mp=d['M']; Tp=[str(t) for t in d['T']]
    if skip:
        kk=np.array([not any(k_ in Tp[m] for k_ in skip) for m in Mp]); Fp=Fp[kk]; Mp=Mp[kk]
    me=bpy.data.meshes.new(key); me.from_pydata(Vp.tolist(),[],Fp.tolist())
    for t in Tp:
        c_=next((v for k,v in colors.items() if k in t),colors.get('*',(0.3,0.3,0.32)))
        me.materials.append(mat('pr_%s_%s_%s'%(key,t,str(c_)),c_,(emit or {}).get(t,0)))
    me.polygons.foreach_set('material_index',Mp.astype(int)); me.update()
    u=Vp[np.unique(Fp)]; lo,hi=u.min(0),u.max(0); cx,cy=(lo[0]+hi[0])/2,(lo[1]+hi[1])/2
    zoff=-lo[2] if align=='bottom' else -hi[2]
    ob=bpy.data.objects.new(name or key,me); scn.collection.objects.link(ob)
    rot+= {'KarazahnBookshelfLarge':math.pi/2,'KarazahnBookshelfSmall':math.pi/2}.get(key,0.0)
    S=Matrix.Diagonal((scale*(sx or 1),scale,scale,1))
    ob.matrix_world=Matrix.Translation((x,y,z))@Matrix.Rotation(rot,4,'Z')@S@Matrix.Translation((-cx,-cy,zoff)); return ob
def put(key,x,y,lvl,scale,rot,colors,**kw):
    return prop(key,x,y,floor_at(x,y,lvl)+0.02,scale,rot,colors,**kw)
def light(x,y,z,e,c=(1.0,0.72,0.42),kind='POINT',size=1.0):
    L=bpy.data.lights.new('L',kind); L.energy=e; L.color=c
    if kind=='AREA': L.size=size
    o=bpy.data.objects.new('L',L); o.location=(x,y,z); scn.collection.objects.link(o); return o
def chandelier(x,y,lvl,scale=0.45,e=2500,drop=0.0):
    f=floor_at(x,y,lvl); c_=ceil_at(x,y,f); scale=min(scale,0.40*(c_-drop-f)/13.71)
    prop('KarazanChandelier_01',x,y,c_-drop,scale,0,{'CRYSTAL':(1.0,0.75,0.4),'SCONCE':(0.55,0.45,0.25)},align='top',emit={'KARAZAHNAMBERCRYSTAL02.BLP':3})
    light(x,y,max(f+2.5,min(c_-drop-13.71*scale-0.6,f+6.5)),e)
def fill(x,y,lvl,size,e):
    f=floor_at(x,y,lvl); c_=ceil_at(x,y,f); light(x,y,c_-0.6,e,(0.9,0.8,1.0),'AREA',size)
def banner(x,y,lvl,a,s=1.0):
    f=floor_at(x,y,lvl)
    prop('CrimsonBanner01',x,y,f+3.3*s,1.05*s,a,{'SCARLET':(0.32,0.06,0.42),'BEAM':(0.12,0.08,0.06)})
    bpy.ops.mesh.primitive_cylinder_add(vertices=20,radius=0.55*s,depth=0.06,location=(x+0.3*math.cos(a),y+0.3*math.sin(a),f+5.55*s),rotation=(0,math.pi/2,a))
    bpy.context.object.data.materials.append(mat('goldtrim',GOLD,0,0.35))
def painting(x,y,lvl,a,k=0,s=1.0):
    f=floor_at(x,y,lvl)
    prop(['Painting06','Painting10','Painting14','Painting15'][k%4],x,y,f+4.0,s,a,{'*':(0.42,0.32,0.25),'PAINT':(0.3,0.2,0.25),'MAN':(0.35,0.25,0.22),'FEMALE':(0.4,0.28,0.3)})
def rug(x,y,lvl,key='KarazahnRugPurple',s=1.0,a=0.0,gold=True):
    f=floor_at(x,y,lvl); prop(key,x,y,f+0.05,s,a,{'*':(0.36,0.07,0.46)})
def fireplace(x,y,lvl,a,w=3.6):
    f=floor_at(x,y,lvl); ca,sa=math.cos(a),math.sin(a)
    o=box((x-0.5*ca,y-0.5*sa,f+2.6),(1.1 if abs(ca)>0.5 else w,w if abs(ca)>0.5 else 1.1,2.6),mat('fstone',(0.20,0.18,0.22)))
    box((x+0.15*ca,y+0.15*sa,f+1.3),(0.3 if abs(ca)>0.5 else 1.8,1.8 if abs(ca)>0.5 else 0.3,1.3),mat('firebox',(0.02,0.02,0.02)))
    box((x+0.35*ca,y+0.35*sa,f+0.5),(0.25 if abs(ca)>0.5 else 1.4,1.4 if abs(ca)>0.5 else 0.25,0.4),mat('fire',(1.0,0.45,0.1),12))
    box((x+0.7*ca,y+0.7*sa,f+5.3),(0.3 if abs(ca)>0.5 else w+0.5,w+0.5 if abs(ca)>0.5 else 0.3,0.25),mat('goldtrim',GOLD,0,0.35))
    light(x+2.2*ca,y+2.2*sa,f+1.4,700,(1.0,0.5,0.15)); return f
def candelabra(x,y,lvl,s=1.1): put('CandelabraTall01',x,y,lvl,s,0,{'*':(0.8,0.62,0.3)}); light(x,y,floor_at(x,y,lvl)+3.6*s/1.1,120,(1.0,0.7,0.4))
C_BED={'CANOPY':DEEP,'QUILT':QUILT,'BEAM':WOOD,'SUPPORT':WOOD,'WOOD':WOOD,'*':WOOD}
C_NELIBED={'CANOPY':LAV,'QUILT':PINK,'BEAM':(0.92,0.88,0.95),'SUPPORT':(0.92,0.88,0.95),'WOOD':(0.92,0.88,0.95),'*':(0.92,0.88,0.95)}
C_WOOD={'*':WOOD}; C_SHELF={'*':(0.20,0.10,0.10)}; C_CHAIR={'HIGHCHAIR':(0.30,0.06,0.38),'*':(0.28,0.07,0.34)}
C_WHITE={'*':(0.90,0.86,0.93)}
def neli(x,y,z,a):
    NI=np.load('/tmp/wmo/props/neli_idle.npz')
    for k in range(int(NI['n'])):
        P_=NI['p%d'%k]; I_=NI['i%d'%k].reshape(-1,3); tex,blend=str(NI['t%d'%k][0]).split('|')
        me=bpy.data.meshes.new('neli'); me.from_pydata(P_.tolist(),[],I_.tolist()); [setattr(p,'use_smooth',True) for p in me.polygons]
        uv=me.uv_layers.new(); lv=np.array([l.vertex_index for l in me.loops]); uvs=NI['uv%d'%k][lv].copy(); uvs[:,1]=1-uvs[:,1]; uv.data.foreach_set('uv',uvs.ravel())
        m=bpy.data.materials.new('nt'+tex+blend); m.use_nodes=True; ntn=m.node_tree; pb=ntn.nodes['Principled BSDF']
        im=ntn.nodes.new('ShaderNodeTexImage'); im.image=bpy.data.images.load('/tmp/neli_tex/'+tex+'.png'); ntn.links.new(im.outputs['Color'],pb.inputs['Base Color'])
        if blend!='Opaque': ntn.links.new(im.outputs['Alpha'],pb.inputs['Alpha'])
        me.materials.append(m); o=bpy.data.objects.new('neli',me); scn.collection.objects.link(o)
        o.matrix_world=Matrix.Translation((x,y,z))@Matrix.Rotation(a,4,'Z')
N,S_,E,W=math.pi/2,-math.pi/2,0.0,math.pi        # facing directions: north (+y), south, east (+x), west
LEVELS=[]; SHOTS=[]
# =====================================================================================
if BLD=='GHB':     # the main house
    G0,G1,BM=3.0,11.0,-4.0     # "below this height" probes for: ground floor, upper floor, cellar
    # --- library (ground, south-west wing) ---
    for xx in (-33.2,-29.6,-26.0): put('KarazahnBookshelfLarge',xx,-4.3,G0,0.95,N,C_SHELF)
    for yy in (-0.5,3.2): put('KarazahnBookshelfSmall',-36.0,yy,G0,0.95,E,C_SHELF)
    rug(-29.5,1.0,G0,'Scholme_PurpleRug',1.0,0)
    put('DwarvenTableOrnate01',-29.5,1.0,G0,1.0,0,C_WOOD)
    for dx,dy,aa in ((-2.3,0,E),(2.3,0,W)): put('GeneralChairHighEnd01',-29.5+dx,1.0+dy,G0,1.0,aa,C_CHAIR)
    put('Globe01',-25.0,-3.5,G0,1.3,W,{'DESK':(0.18,0.1,0.08),'*':(0.75,0.6,0.3)})
    put('FancyDesk01',-24.6,4.6,G0,1.1,W,C_WOOD); put('GeneralChairHighEnd01',-26.6,4.6,G0,1.0,E,C_CHAIR)
    chandelier(-29.5,1.0,G0,0.42,2200); fill(-29.5,1.0,G0,8,2500)
    # --- great parlour (ground, double height under the gallery) ---
    FY=30.0; fireplace(-27.0,FY-0.6,G0,S_,4.2)
    prop('GeneralBearSkinRug01',-27.0,FY-5.0,floor_at(-27,FY-5,G0)+0.03,0.9,0,{'*':(0.32,0.22,0.14)})
    for dx in (-3.6,3.6): put('IronForgeChair_ornate01',-27.0+dx,FY-7.5,G0,1.0,N,{'*':(0.22,0.1,0.14)})
    rug(-27.5,19.5,G0,'KarazahnRugPurple',0.9,0)
    put('StormWindBench01',-27.5,16.6,G0,1.1,N,{'*':(0.28,0.07,0.34)}); put('KarazahnTableSmall',-27.5,19.5,G0,0.9,0,C_WOOD)
    for dx in (-4.2,4.2): put('GeneralChairHighEnd01',-27.5+dx,19.5,G0,1.0,(E if dx<0 else W),C_CHAIR)
    for yy in (20.0,25.5): banner(-37.0,yy,G0,E,1.15)
    painting(-21.0,30.6,G0,S_,0,1.3); painting(-33.0,30.4,G0,S_,1,1.3)
    candelabra(-20.2,27.5,G0); candelabra(-34.5,27.0,G0)
    put('ArmorStand',-19.5,9.5,G0,1.2,W,{'*':(0.55,0.55,0.6)})
    chandelier(-28.0,22.0,G0,0.6,4000); fill(-28,20,G0,12,6000)
    # --- dining room (ground, east band, two steps down) ---
    for xx in (-7.0,-2.6): put('KarazahnTableBig',xx,24.6,G0,1.0,0,{'INSET':(0.30,0.06,0.38),'*':WOOD})
    for xx in (-8.6,-4.8,-1.0):
        put('GeneralChairHighEnd01',xx,22.4,G0,1.0,N,C_CHAIR); put('GeneralChairHighEnd01',xx,26.8,G0,1.0,S_,C_CHAIR)
    put('KarazahnThrone01',-11.0,24.6,G0,0.4,E,{'*':(0.30,0.06,0.38),'GOLD':GOLD}); put('GeneralChairHighEnd01',1.8,24.6,G0,1.0,W,C_CHAIR)
    for xx in (-12.0,-2.5): banner(xx,30.5,G0,S_,1.0)
    painting(-8.0,18.3,G0,N,2,1.1); painting(2.5,19.3,G0,N,3,1.1)
    for xx in (-12.5,4.5): candelabra(xx,20.5,G0)
    chandelier(-4.8,24.6,G0,0.5,3500); fill(-4.8,24.6,G0,10,5000)
    # --- master bedroom (upper, east) ---
    put('InnBedCanopy',-1.0,28.0,G1,1.0,S_,C_BED)
    for xx in (-4.6,2.6): candelabra(xx,29.2,G1,0.9)
    for yy in (21.5,25.0): put('DuskwoodWardrobe01',5.8,yy,G1,1.1,W,C_WOOD)
    put('NE_Dresser01',-11.0,28.2,G1,1.0,E,C_WOOD); put('NE_Screen01',-10.5,21.5,G1,1.0,E,{'*':(0.38,0.08,0.46)})
    rug(-1.0,22.6,G1,'Scholme_PurpleRug',1.0,0)
    put('KarazahnTableSmall',-6.0,22.2,G1,0.8,0,C_WOOD); put('GeneralChairHighEnd01',-6.0,24.4,G1,1.0,S_,C_CHAIR)
    banner(-8.0,30.8,G1,S_,0.9)
    chandelier(-2.0,24.5,G1,0.4,2600); fill(-2,24.5,G1,12,6000)
    # --- guest bedroom (upper, south-west wing) ---
    put('DuskwoodBed',-31.0,-3.3,G1,1.0,N,{'QUILT':QUILT,'*':WOOD}); put('DuskwoodWardrobe01',-25.6,-3.2,G1,1.0,W,C_WOOD)
    put('NE_Dresser01',-36.0,3.5,G1,0.95,E,C_WOOD); rug(-31.0,2.2,G1,'Scholme_PurpleRug',0.8,0)
    put('GeneralChairHighEnd01',-26.5,4.0,G1,1.0,W,C_CHAIR); candelabra(-35.5,-3.8,G1,0.9)
    chandelier(-31.0,1.0,G1,0.38,1800); fill(-31,1,G1,8,2500)
    # --- wine cellar ---
    for yy in (7.0,9.0,11.0,13.0,15.0,17.0,19.0): put('KarazahnBarrel02',-18.6,yy,BM,1.0,0,{'*':(0.26,0.14,0.10)})
    for xx in (-29.0,-26.5,-24.0,-21.5): put('KarazahnBarrel02',xx,6.0,BM,1.0,N,{'*':(0.26,0.14,0.10)})
    for (xx,yy) in ((-30,21),(-28.8,21),(-29.4,21)): put('KarazahnCrate01',xx,yy,BM,1.0,0,{'*':(0.25,0.18,0.12)})
    put('KarazahnTableSmall',-26.0,14.5,BM,1.0,0,C_WOOD); candelabra(-23,21,BM,0.9)
    light(-26,14,-3.0,900); fill(-26,13,BM,10,1500)
    LEVELS=[('Main house, ground floor: library, great parlour with fireplace, dining room',3.4,(-15,13),64),
            ('Main house, upper floor: master bedroom, guest bedroom, gallery',12.0,(-15,13),64),
            ('Main house, cellar: wine cellar',-3.8,(-26,13),30)]
    SHOTS=[('Dining room',(5.5,20.0,3.0),(-12,26,1.0),70),('Great parlour and fireplace',(-21,12.5,3.4),(-30,30,3.5),72),
           ('Master bedroom',(-10.0,20.0,13.0),(2,29,8.5),72),('Library',(-23.5,6.0,4.0),(-34,-4,2.0),74)]
elif BLD=='GHA':   # Neli's wing
    L0,L1=2.0,11.0
    # --- playroom (lower, the entrance room from the passage) ---
    rug(0.5,0.5,L0,'KarazahnRugPurple',0.85,0)
    for (xx,yy,aa) in ((-1.0,2.6,S_),(2.4,-1.5,W),(-0.6,-2.0,N)): put('ragdoll01',xx,yy,L0,1.5,aa,{'*':(0.80,0.62,0.45)})
    put('KarazahnCrate01',5.2,-4.8,L0,1.1,W,{'*':(0.90,0.80,0.92)}); put('KarazahnCrate01',-3.3,-4.8,L0,1.1,0,{'*':(0.75,0.5,0.7)})
    put('KarazahnTableSmall',-2.0,4.6,L0,0.7,0,C_WHITE)
    for dx in (-1.6,1.6): put('ShadowfangChair01',-2.0+dx,4.6,L0,0.75,(E if dx<0 else W),{'*':(0.88,0.82,0.92)})
    for yy in (-4.5,5.2): candelabra(6.6,yy,L0,0.9)
    banner(0.5,-6.3,L0,N,0.9); banner(0.5,6.6,L0,S_,0.9)
    chandelier(0.5,0.5,L0,0.36,1800); fill(0.5,0.5,L0,8,2500)
    # --- classroom ---
    put('DwarvenTableOrnate01',-12.0,-2.8,L0,0.85,0,C_WOOD)
    for dx in (-2.0,2.0): put('ShadowfangChair01',-12.0+dx,-2.8,L0,0.85,(E if dx<0 else W),C_CHAIR)
    put('FancyDesk01',-12.0,4.6,L0,1.0,S_,C_WOOD); put('KarazahnBookshelfSmall',-8.2,3.0,L0,0.8,W,C_SHELF)
    put('Globe01',-8.6,-4.8,L0,1.2,W,{'DESK':(0.18,0.1,0.08),'*':(0.75,0.6,0.3)})
    chandelier(-12.5,0.5,L0,0.34,1600); fill(-12.5,0.5,L0,7,2200)
    # --- tea room ---
    put('DwarvenTableOrnate01',-15.0,15.0,L0,0.9,0,C_WHITE)
    for dy in (-1.2,1.2):
        for dx,aa in ((-1.7,E),(1.7,W)): put('ShadowfangChair01',-15.0+dx,15.0+dy,L0,0.8,aa,{'*':(0.88,0.82,0.92)})
    painting(-20.6,15.0,L0,E,1,1.0); candelabra(-19.6,10.5,L0,0.9); candelabra(-19.6,19.8,L0,0.9)
    chandelier(-15.0,15.0,L0,0.36,1700); fill(-15,15,L0,8,2200)
    # --- dressing room ---
    for yy in (24.5,28.0): put('DuskwoodWardrobe01',-19.8,yy,L0,1.0,E,{'*':(0.90,0.86,0.93)})
    put('NE_Dresser01',-8.4,27.0,L0,1.0,W,{'*':(0.90,0.86,0.93)}); put('NE_Screen01',-11.5,31.5,L0,1.0,S_,{'*':LAV})
    rug(-14.0,27.0,L0,'Scholme_PurpleRug',0.7,0); put('ShadowfangChair01',-10.5,24.0,L0,0.8,W,{'*':(0.88,0.82,0.92)})
    chandelier(-14.0,27.5,L0,0.34,1600); fill(-14,27.5,L0,7,2200)
    # --- Neli's bedroom (upper) ---
    put('InnBedCanopy',-24.0,27.5,L1,0.6,S_,C_NELIBED)                 # a child's canopy bed, its head still to the wall
    for xx in (-28.2,-19.8): candelabra(xx,28.6,L1,0.85)
    rug(-24.0,19.0,L1,'Scholme_PurpleRug',1.0,0)
    for yy in (23.0,26.4): put('DuskwoodWardrobe01',-15.0,yy,L1,1.0,W,{'*':(0.92,0.88,0.95)})
    put('NE_Dresser01',-33.0,24.5,L1,0.95,E,{'*':(0.92,0.88,0.95)}); put('KarazahnBookshelfSmall',-33.4,5.0,L1,0.75,E,{'*':(0.92,0.88,0.95)})
    put('KarazahnCrate01',-30.2,28.4,L1,1.1,0,{'*':(0.80,0.5,0.72)})
    # a tea party for the dolls
    put('KarazahnTableSmall',-24.0,8.5,L1,0.65,0,C_WHITE)
    for (dx,dy,aa) in ((-1.5,0,E),(1.5,0,W),(0,1.4,S_)):
        put('ShadowfangChair01',-24+dx,8.5+dy,L1,0.7,aa,{'*':(0.88,0.82,0.92)})
    for (dx,dy,aa) in ((-1.5,0,E),(1.5,0,W)): prop('ragdoll01',-24+dx,8.5+dy,floor_at(-24+dx,8.5+dy,L1)+0.75,1.2,aa,{'*':(0.80,0.62,0.45)})
    banner(-34.0,13.0 if False else 22.0,L1,E,0.9); banner(-24.0,-2.2,L1,N,0.9)
    neli(-24.5,15.5,floor_at(-24.5,15.5,L1)+0.05,S_+0.3)
    chandelier(-24.0,17.0,L1,0.42,2600); fill(-24,15,L1,12,4000)
    # --- the nanny's room and Neli's study nook ---
    put('DuskwoodBed',-9.6,6.0,L1,0.9,S_,{'QUILT':QUILT,'*':WOOD}); put('DuskwoodWardrobe01',-12.6,0.3,L1,0.9,E,C_WOOD)
    put('FancyDesk01',-32.6,8.0,L1,0.9,E,C_WHITE); put('ShadowfangChair01',-30.6,8.0,L1,0.8,W,{'*':(0.88,0.82,0.92)})
    light(-9.6,3.5,13,600)
    LEVELS=[("Neli's wing, lower floor: playroom (entrance), classroom, tea room, dressing room",2.4,(-7,13.5),68),
            ("Neli's wing, upper floor: Neli's bedroom with a doll tea party, the nanny's room, a study nook",11.0,(-18.5,14),56)]
    SHOTS=[("Neli's bedroom",(-17.5,4.0,12.0),(-26,26,7.0),74),('The playroom (entrance from the hall)',(4.6,-4.2,3.0),(-5,4.5,0.3),76),
           ('The tea room',(-11.0,10.0,3.6),(-17.5,19,0.2),74)]
elif BLD=='TOWER':  # Lady Valemont's tower room
    L=40.0; CX_=-30.5
    put('InnBedCanopy',CX_-15.0,0.0,L,1.1,E,C_BED)
    for yy in (-4.8,4.8): candelabra(CX_-16.2,yy,L,1.1)
    rug(CX_-1.0,0.0,L,'KarazahnRugPurple',1.3,0)
    for k,a in enumerate((70,90,110)):
        r=16.6; aa=math.radians(a); put('KarazahnBookshelfLarge',CX_+r*math.cos(aa),r*math.sin(aa),L,1.0,aa+math.pi,C_SHELF)
    aa=math.radians(135); put('FancyDesk01',CX_+13.5*math.cos(aa),13.5*math.sin(aa),L,1.1,aa+math.pi,C_WOOD)
    put('GeneralChairHighEnd01',CX_+11.2*math.cos(aa),11.2*math.sin(aa),L,1.0,aa,C_CHAIR)
    put('Globe01',CX_-6.5,13.0,L,1.4,S_,{'DESK':(0.18,0.1,0.08),'*':(0.75,0.6,0.3)})
    aa=math.radians(-110); put('KarazahnThrone01',CX_+14.5*math.cos(aa),14.5*math.sin(aa),L,0.7,aa+math.pi,{'*':(0.30,0.06,0.38)})
    for da in (-25,25):
        b=math.radians(-110+da); put('GeneralChairHighEnd01',CX_+12.5*math.cos(b),12.5*math.sin(b),L,1.0,b+math.pi,C_CHAIR)
    put('KarazahnTableSmall',CX_+9.5*math.cos(aa),9.5*math.sin(aa),L,0.9,aa,C_WOOD)
    aa=math.radians(-150); put('NE_Dresser01',CX_+16.2*math.cos(aa),16.2*math.sin(aa),L,1.0,aa+math.pi,C_WOOD)
    aa=math.radians(-128); put('NE_Screen01',CX_+15.5*math.cos(aa),15.5*math.sin(aa),L,1.1,aa+math.pi/2,{'*':(0.38,0.08,0.46)})
    for a in (35,-35,145,-145):
        aa=math.radians(a); banner(CX_+18.9*math.cos(aa),18.9*math.sin(aa),L,aa+math.pi,1.2)
    for sy in (-1,1):
        put('MediumBrazierPurple01',CX_+15.5,sy*7.5,L,1.0,W,{'BRAZIER':(0.12,0.1,0.12),'WOOD':(0.2,0.12,0.08)},skip=('GLOW',))
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.7,location=(CX_+15.5,sy*7.5,34.3+3.4)); bpy.context.object.data.materials.append(mat('pflame',(0.75,0.35,1.0),8))
        light(CX_+15.5,sy*7.5,34.3+4.0,400,(0.75,0.4,1.0))
    chandelier(CX_,0.0,L,0.8,6000,drop=14.0); fill(CX_,0,L,20,9000)
    LEVELS=[("Lady Valemont's tower room: canopy bed, library wall, writing desk, audience seats, vanity",41.5,(CX_,0),44)]
    SHOTS=[('The tower room from the entrance',(CX_+16.5,-3.0,38.5),(CX_-14,1,35.5),78),('The bed and the library wall',(CX_+4.0,-13.0,37.5),(CX_-12,9,36.0),76),
           ('The audience seats and the vanity',(CX_-4.0,10.0,38.0),(CX_-6,-15,35.0),76)]
# =====================================================================================
try: ft=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',26)
except Exception: ft=None
imgs=[]
def shot(label,loc,tgt,fov,ortho=None):
    cam.location=loc; cam.rotation_euler=(Vector(tgt)-Vector(loc)).to_track_quat('-Z','Y').to_euler()
    if ortho: cam.data.type='ORTHO'; cam.data.ortho_scale=ortho; cam.rotation_euler=(0,0,0)
    else: cam.data.type='PERSP'; cam.data.angle=math.radians(fov)
    pth='/tmp/wmo/int_%s_%d.png'%(BLD,len(imgs)); scn.render.filepath=pth; bpy.ops.render.render(write_still=True)
    im=Image.open(pth).convert('RGB').resize((1280,800)); dr=ImageDraw.Draw(im); dr.rectangle((0,0,1280,40),fill=(20,15,25)); dr.text((12,6),label,fill=(255,255,255),font=ft); imgs.append(im); print('shot',label,flush=True)
for lab,loc,tgt,fov in SHOTS:
    if ONLY and ONLY!='persp': continue
    shot(lab,loc,tgt,fov)
sun=bpy.data.objects.new('sun',bpy.data.lights.new('sun','SUN')); sun.data.energy=2.0; sun.rotation_euler=(0.35,0.1,-2.3); scn.collection.objects.link(sun)
for lab,cut,ctr,osz in LEVELS:
    if ONLY and ONLY!='plan': continue
    WHOLE.hide_render=True
    cutob=build('cut',(ZC<cut)&~(O&(NZ>0.7)&(ZC<cut-4)))
    hidden=[]
    for o in scn.objects:
        if o.type in ('MESH','LIGHT') and o is not cutob and o is not WHOLE and o.matrix_world.translation.z>cut: o.hide_render=True; hidden.append(o)
    shot(lab,(ctr[0],ctr[1]+0.01,cut+200),(ctr[0],ctr[1],cut-5),0,osz)
    for o in hidden: o.hide_render=False
    bpy.data.objects.remove(cutob)
n=len(imgs); cols=2; rows=(n+1)//2
S=Image.new('RGB',(1280*cols,800*rows),(20,15,25))
for i,im in enumerate(imgs): S.paste(im,((i%cols)*1280,(i//cols)*800))
S.save('/tmp/wmo/interior_%s.png'%BLD); print('DONE',BLD)
