import bpy, numpy as np, math, os
from mathutils import Vector, Matrix
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
from skimage import measure
import sys; sys.path.insert(0,'/tmp/wmo'); import wmoread, m2x
from sources import SRC
EXTRA={}; FINFO={}; DOOD=[]; PIECES=[]
M2P={'canopy1':'World\\Azeroth\\Duskwood\\PassiveDoodads\\Trees\\DuskwoodTreeCanopy01.m2','eflower1':'World\\Azeroth\\Elwynn\\PassiveDoodads\\Detail\\ElwynnFlower01.m2',
'eflower2':'World\\Azeroth\\Elwynn\\PassiveDoodads\\Detail\\ElwynnFlower02.m2','fountain':'World\\Generic\\Human\\Passive Doodads\\Fountains\\StormwindFountain01.m2',
'lily':'World\\Azeroth\\SwampOSorrow\\PassiveDoodads\\Plants\\SwampofSorrowLilyPad01.m2','pflower':'World\\Dreaming\\PassiveDoodads\\Flowers\\DreamPurpleFlower01.m2',
'spooky1':'World\\Azeroth\\Duskwood\\PassiveDoodads\\Trees\\DuskwoodSpookyTree01.m2','spooky2':'World\\Azeroth\\Duskwood\\PassiveDoodads\\Trees\\DuskwoodSpookyTree02.m2',
'spooky3':'World\\Azeroth\\Duskwood\\PassiveDoodads\\Trees\\DuskwoodSpookyTree03.m2','tree6':'World\\Azeroth\\Duskwood\\PassiveDoodads\\Trees\\DuskwoodTree06.m2',
'tree7':'World\\Azeroth\\Duskwood\\PassiveDoodads\\Trees\\DuskwoodTree07.m2'}
_SRCC={}
def load_src(key):
    if key in _SRCC: return _SRCC[key]
    r,gs=wmoread.read(SRC[key]); f=wmoread.flat(r,gs)
    T=['COLLISION']*256
    for i in range(len(r['momt'])): T[i]=r['tex'](i)
    f['T']=T; f['momt']=r['momt']; _SRCC[key]=f; return f
def register(V,N,UV,F,P,O,G):
    EXTRA[id(V)]=dict(N=N,UV=UV,V=V)
    for i,(a,b,c) in enumerate(F): FINFO[(id(V),int(a),int(b),int(c))]=(int(P[i]),bool(O[i]),int(G[i]))
CHECKER_KEYS=set()
I=np.load('/tmp/island.npz'); H=I['H'].copy(); Wl=I['W']; big=I['big']; wet=I['wet']
S=533.3333/128
WX=lambda r: (32-48-r/128)*533.3333; WY=lambda c: (32-33-c/128)*533.3333
rr,cc=np.where(big); R0,R1,C0,C1=rr.min()-22,rr.max()+23,cc.min()-22,cc.max()+23
CX,CY=WX(rr.mean()),WY(cc.mean())
ring=wet&ndimage.binary_dilation(big,iterations=25)&~big
LEVEL=float(np.nanmedian(Wl[ring]))
# --- clear the hills: a flat plateau, easing back to the shore over ~5 cells (20 yd) ---
PLATEAU=LEVEL+4.5
dist=ndimage.distance_transform_edt(big)
blend=np.clip((dist-1)/5.0,0,1)
H=np.where(big, H*(1-blend)+PLATEAU*blend, H)
GARDEN=np.array([-72.0,58.0]); POND_R=13.0
_gx=np.array([[WX(r)-CX for r in range(384)]]).T; _gy=np.array([[WY(c)-CY for c in range(384)]])
_gd=np.hypot(_gx-GARDEN[0],_gy-GARDEN[1]); H=np.where(_gd<POND_R+2, H-3.0*np.clip((POND_R+2-_gd)/4,0,1), H)
scn=bpy.context.scene; scn.render.engine='CYCLES'; scn.cycles.samples=32; scn.cycles.device='CPU'; scn.render.resolution_x, scn.render.resolution_y=1280,800
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
w=bpy.data.worlds.new('w'); scn.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(0.40,0.42,0.58,1); w.node_tree.nodes['Background'].inputs[1].default_value=0.8
sun=bpy.data.objects.new('sun',bpy.data.lights.new('sun','SUN')); sun.data.energy=3.0; sun.data.angle=0.08; sun.rotation_euler=(0.85,0.15,-2.3); scn.collection.objects.link(sun)
cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam')); scn.collection.objects.link(cam); scn.camera=cam; cam.data.clip_end=3000
MATS={}
def mat(name,c,emit=0.0):
    if name in MATS: return MATS[name]
    m=bpy.data.materials.new(name); m.use_nodes=True; pb=m.node_tree.nodes['Principled BSDF']; pb.inputs['Base Color'].default_value=(*[x**2.2 for x in c],1); pb.inputs['Roughness'].default_value=0.8
    if emit: pb.inputs['Emission Color'].default_value=(*[x**2.2 for x in c],1); pb.inputs['Emission Strength'].default_value=emit
    MATS[name]=m; return m
h=H[R0:R1,C0:C1]; nr,nc=h.shape
xs=np.array([WX(r)-CX for r in range(R0,R1)]); ys=np.array([WY(c)-CY for c in range(C0,C1)])
VV=[(xs[i],ys[j],h[i,j]) for i in range(nr) for j in range(nc)]
FF=[(i*nc+j,i*nc+j+1,(i+1)*nc+j+1,(i+1)*nc+j) for i in range(nr-1) for j in range(nc-1)]
me=bpy.data.meshes.new('terrain'); me.from_pydata(VV,[],FF); [setattr(p,'use_smooth',True) for p in me.polygons]
me.materials.append(mat('grass',(0.21,0.31,0.13))); t=bpy.data.objects.new('terrain',me); scn.collection.objects.link(t)
bpy.ops.mesh.primitive_plane_add(size=1,location=((xs[0]+xs[-1])/2,(ys[0]+ys[-1])/2,LEVEL)); wp=bpy.context.object; wp.scale=(abs(xs[-1]-xs[0]),abs(ys[-1]-ys[0]),1)
wm=mat('water',(0.12,0.22,0.32)); wm.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=0.05; wp.data.materials.append(wm)
def ground(x,y):
    r=(32-48-(x+CX)/533.3333)*128; c=(32-33-(y+CY)/533.3333)*128
    return float(ndimage.map_coordinates(H,[[r],[c]],order=1)[0])
PAL=[('WND_EXT',(0.62,0.38,0.95),2.0),('WND_INT',(0.62,0.38,0.95),2.0),('WINDOWS',(0.62,0.38,0.95),2.0),('ROOF',(0.30,0.11,0.42),0),('SHINGLE',(0.30,0.11,0.42),0),('WOODROOF',(0.18,0.1,0.18),0),
('SUPPORTS',(0.10,0.08,0.10),0),('WOODTRIM',(0.10,0.08,0.10),0),('TRIM_02',(0.12,0.09,0.12),0),('TRIM',(0.22,0.20,0.25),0),('CANOPY',(0.38,0.06,0.45),0),
('BRICK',(0.27,0.13,0.31),0),('VINE',(0.15,0.3,0.12),0),('GREENHOUSEWOOD',(0.14,0.10,0.12),0),('RUG',(0.4,0.05,0.35),0),('COPPER',(0.42,0.18,0.58),0),
('WROUGHT',(0.05,0.05,0.06),0),('STREET',(0.27,0.26,0.29),0),('SIDEWALK',(0.30,0.29,0.32),0),('FLOOR',(0.25,0.18,0.22),0),('CEILING',(0.2,0.12,0.2),0),
('INT_WALL',(0.35,0.26,0.36),0),('WALL_06',(0.36,0.31,0.41),0),('FACE',(0.33,0.30,0.37),0),('DOOR',(0.12,0.08,0.1),0)]
def pal(t):
    for k,c,e in PAL:
        if k in t: return c,e
    return (0.29,0.27,0.32),0
def add_mesh(name,V,F,M,T,Mtx):
    if id(V) in EXTRA:
        ex=EXTRA[id(V)]; F=np.asarray(F); M=np.asarray(M)
        A=np.array(Mtx); Wv=V@A[:3,:3].T+A[:3,3]; Nm=np.linalg.inv(A[:3,:3]).T; Wn=ex['N']@Nm.T; Wn/=np.linalg.norm(Wn,axis=1,keepdims=True)+1e-9
        info=[FINFO[(id(V),int(a),int(b),int(c))] for a,b,c in F]
        PIECES.append(dict(name=name,key=name.rstrip('0123456789'),V=Wv,N=Wn,UV=ex['UV'],F=F,M=M,T=list(T),P=np.array([i[0] for i in info]),O=np.array([i[1] for i in info]),G=np.array([i[2] for i in info])))
        return None
    me=bpy.data.meshes.new(name); me.from_pydata(V.tolist(),[],F.tolist())
    for tx in T:
        c,e=pal(str(tx)); me.materials.append(mat('p_'+str(tx),c,e))
    me.polygons.foreach_set('material_index',M.astype(int)); me.update(); ob=bpy.data.objects.new(name,me); ob.matrix_world=Mtx; scn.collection.objects.link(ob); return ob
def floor_z(V,F):
    P=V[F]; n=np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]); ar=np.linalg.norm(n,axis=1); up=(n[:,2]/(ar+1e-9))>0.95
    z=P[:,:,2].mean(1); lo=V[np.unique(F)][:,2].min(); hi=V[np.unique(F)][:,2].max()
    sel=up&(z<lo+0.45*(hi-lo)); hist,edges=np.histogram(z[sel],bins=60,weights=ar[sel]); k=int(np.argmax(hist)); return (edges[k]+edges[k+1])/2
FRONT_FACING={}
def place(key,x,y,face_angle,label):
    S_=load_src(key); V=S_['V'].copy(); F=S_['F']; M=S_['M']; T=S_['T']; register(V,S_['N'],S_['UV'],F,S_['P'],S_['O'],S_['G'])
    u=V[np.unique(F)]; c=(u.min(0)+u.max(0))/2; fz=floor_z(V,F[M!=255])
    Mtx=Matrix.Translation((x,y,PLATEAU+0.2))@Matrix.Rotation(face_angle,4,'Z')@Matrix.Translation((-c[0],-c[1],-fz))
    add_mesh(key,V,F,M,T,Mtx); return u.max(0)-u.min(0)
# --- the covered courtyard: stone floor, gothic pillars, a purple hip roof with a violet lantern ---
CQ=28.0; CXc,CYc=0.0,0.0
bpy.ops.mesh.primitive_cube_add(location=(CXc,CYc,PLATEAU+0.1)); fl=bpy.context.object; fl.scale=(CQ,CQ,0.25); fl.data.materials.append(mat('cfloor',(0.24,0.22,0.27)))
for i in range(9):
    for side in range(4):
        tt=-CQ+i*(2*CQ/8)
        x,y=[(tt,CQ),(tt,-CQ),(CQ,tt),(-CQ,tt)][side]
        bpy.ops.mesh.primitive_cylinder_add(vertices=8,radius=0.9,depth=14,location=(CXc+x,CYc+y,PLATEAU+7)); bpy.context.object.data.materials.append(mat('pillar',(0.22,0.20,0.25)))
bpy.ops.mesh.primitive_cube_add(location=(CXc,CYc,PLATEAU+14.5)); b=bpy.context.object; b.scale=(CQ+1.5,CQ+1.5,0.8); b.data.materials.append(mat('beam',(0.10,0.08,0.10)))
bpy.ops.mesh.primitive_cone_add(vertices=4,radius1=(CQ+4)*1.414,radius2=7,depth=16,location=(CXc,CYc,PLATEAU+23.3),rotation=(0,0,math.pi/4)); r=bpy.context.object; r.data.materials.append(mat('p_ROOF',(0.30,0.11,0.42)))
bpy.ops.mesh.primitive_cylinder_add(vertices=8,radius=6,depth=5,location=(CXc,CYc,PLATEAU+33.5)); bpy.context.object.data.materials.append(mat('lantern',(0.62,0.38,0.95),1.5))
bpy.ops.mesh.primitive_cone_add(vertices=8,radius1=6.8,depth=9,location=(CXc,CYc,PLATEAU+40.5)); bpy.context.object.data.materials.append(mat('p_ROOF',(0.30,0.11,0.42)))
L=bpy.data.lights.new('in','POINT'); L.energy=2500; L.color=(0.8,0.6,1.0); lo_=bpy.data.objects.new('in',L); lo_.location=(CXc,CYc,PLATEAU+11); scn.collection.objects.link(lo_)

# --- the entrance hall: the courtyard closed in, a door on each side, rooms out to each building ---
def box(c,sz,m):
    bpy.ops.mesh.primitive_cube_add(location=c); o=bpy.context.object; o.scale=sz; o.data.materials.append(m); return o
WALLM=mat('hallwall',(0.27,0.25,0.30)); DOOR=5.5; HW=14.0
def stained():
    m=MATS.get('p_WND_EXT') or mat('p_WND_EXT',(0.62,0.38,0.95),2.0); nt=m.node_tree; pb=nt.nodes['Principled BSDF']
    if 'glass' in nt.nodes: return m
    vo=nt.nodes.new('ShaderNodeTexVoronoi'); vo.name='glass'; vo.inputs['Scale'].default_value=3.0
    tc=nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tc.outputs['Object'],vo.inputs['Vector'])
    ramp=nt.nodes.new('ShaderNodeValToRGB'); el=ramp.color_ramp.elements
    el[0].color=(0.35,0.05,0.55,1); el[1].color=(0.75,0.25,0.95,1)
    e=el.new(0.35); e.color=(0.12,0.08,0.6,1); e=el.new(0.65); e.color=(0.85,0.1,0.45,1)
    hsv=nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(vo.outputs['Color'],hsv.inputs['Color']); nt.links.new(hsv.outputs[0],ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'],pb.inputs['Emission Color']); nt.links.new(ramp.outputs['Color'],pb.inputs['Base Color']); pb.inputs['Emission Strength'].default_value=2.2
    ed=nt.nodes.new('ShaderNodeMath'); ed.operation='LESS_THAN'; ed.inputs[1].default_value=0.06
    nt.links.new(vo.outputs['Distance'],ed.inputs[0]) if 'Distance' in vo.outputs else None
    return m
WIN=stained()
FRAME=mat('wframe',(0.08,0.06,0.08))
def gwin(Tm,w=2.2,h=4.6):
    """a gothic window on a wall: Tm puts x along the wall, y out of it (0 = the outer face), z up (0 = the sill)"""
    o=box((0,0,0),(1,1,1),FRAME); o.matrix_world=Tm@Matrix.Translation((0,0.12,h/2))@Matrix.Diagonal((w/2+0.35,0.12,h/2+0.35,1))
    o=box((0,0,0),(1,1,1),WIN); o.matrix_world=Tm@Matrix.Translation((0,0.27,h/2))@Matrix.Diagonal((w/2,0.05,h/2,1))
    o=box((0,0,0),(1,1,1),FRAME); o.matrix_world=Tm@Matrix.Translation((0,0.33,h/2))@Matrix.Diagonal((0.09,0.03,h/2,1))   # mullion
    vs=[(-w/2-0.35,0.0,h+0.35),(w/2+0.35,0.0,h+0.35),(0,0.0,h+0.35+w*0.75),(-w/2-0.35,0.24,h+0.35),(w/2+0.35,0.24,h+0.35),(0,0.24,h+0.35+w*0.75),
        (-w/2,0.3,h),(w/2,0.3,h),(0,0.3,h+w*0.6)]
    me_=bpy.data.meshes.new('arch'); me_.from_pydata(vs,[],[(0,1,2),(3,4,5),(0,1,4,3),(1,2,5,4),(2,0,3,5)]); me_.materials.append(FRAME)
    a_=bpy.data.objects.new('arch',me_); scn.collection.objects.link(a_); a_.matrix_world=Tm
    me2=bpy.data.meshes.new('archpane'); me2.from_pydata(vs[6:],[],[(0,1,2)]); me2.materials.append(WIN)
    a2=bpy.data.objects.new('archpane',me2); scn.collection.objects.link(a2); a2.matrix_world=Tm
for side in range(4):
    for sgn in (-1,1):
        a=DOOR+(CQ-DOOR)/2*1.0; ln=(CQ-DOOR)/2
        cx_,cy_=[(sgn*(DOOR+ln),CQ),(sgn*(DOOR+ln),-CQ),(CQ,sgn*(DOOR+ln)),(-CQ,sgn*(DOOR+ln))][side]
        sz=(ln,0.8,HW/2) if side<2 else (0.8,ln,HW/2)
        box((cx_,cy_,PLATEAU+HW/2),sz,WALLM)
        out_ang=[math.pi/2,-math.pi/2,0.0,math.pi][side]        # the wall's outward direction
        for k in (-0.6,0.0,0.6):                                # three tall gothic windows per stretch
            off=k*ln
            wx_,wy_=(cx_+off,cy_) if side<2 else (cx_,cy_+off)
            ox,oy=math.cos(out_ang),math.sin(out_ang)
            gwin(Matrix.Translation((wx_+ox*0.8,wy_+oy*0.8,PLATEAU+3.2))@Matrix.Rotation(out_ang-math.pi/2,4,'Z'),w=2.4,h=5.6)
    # the lintel over each door
    cx_,cy_=[(0,CQ),(0,-CQ),(CQ,0),(-CQ,0)][side]
    box((cx_,cy_,PLATEAU+HW-1.5),(DOOR,0.8,1.5) if side<2 else (0.8,DOOR,1.5),WALLM)
def room(p,q,width=12,height=10):
    p=np.array(p,float); q=np.array(q,float); v=q-p; L=float(np.linalg.norm(v)); a=math.atan2(v[1],v[0]); c=(p+q)/2
    for sgn in (-1,1):
        o=box((0,0,0),(L/2,0.6,height/2),WALLM); o.matrix_world=Matrix.Translation((c[0],c[1],PLATEAU+height/2))@Matrix.Rotation(a,4,'Z')@Matrix.Translation((0,sgn*width/2,0))@Matrix.Diagonal((L/2,0.6,height/2,1))
        for k in np.linspace(-L/2+3,L/2-3,max(1,int(L//7))):
            w_=box((0,0,0),(1,1,1),WIN); w_.matrix_world=Matrix.Translation((c[0],c[1],PLATEAU+height*0.55))@Matrix.Rotation(a,4,'Z')@Matrix.Translation((k,sgn*(width/2+0.35),0))@Matrix.Diagonal((1.0,0.3,2.4,1))
    bpy.ops.mesh.primitive_cone_add(vertices=4,radius1=1,depth=1); r=bpy.context.object; r.data.materials.append(mat('p_ROOF',(0.30,0.11,0.42)))
    r.matrix_world=Matrix.Translation((c[0],c[1],PLATEAU+height+3))@Matrix.Rotation(a,4,'Z')@Matrix.Rotation(math.pi/4,4,'Z')@Matrix.Diagonal((L/2*1.45,width/2*1.6,6,1))
    r.matrix_world=Matrix.Translation((c[0],c[1],PLATEAU+height+3))@Matrix.Rotation(a,4,'Z')@Matrix.Diagonal((L/2*1.05,width/2*1.3,6,1))@Matrix.Rotation(math.pi/4,4,'Z')
# south: the front entrance, a pair of tall doors under a portico
DOORW=mat('doorwood',(0.20,0.11,0.13)); IRON=mat('iron',(0.05,0.05,0.06)); GOLD=mat('gold',(0.85,0.65,0.25))
FX0=-CQ-0.95
DOORS=[]
DOORS.append(dict(model='BlackRockIronDoor01',x=-CQ-0.5,y=0.0,z=PLATEAU+0.35,yaw=0.0,scale=0.895,entry=191510,name='Valemont Manor Doors'))
# the square iron doors fill the doorway's height (9.85 yd); carved stone jambs with a dark casing close the rest of its 11 yd width
FDW=9.45*0.895/2; JST=mat('fstone',(0.30,0.27,0.33))
for sy in (-1,1):
    box((-CQ-0.3,sy*(FDW+DOOR)/2,PLATEAU+5.1),(1.1,(DOOR-FDW)/2,5.1),JST)                 # the jamb, the wall's full depth and a little proud
    box((-CQ-1.45,sy*(FDW+0.14),PLATEAU+5.15),(0.08,0.14,5.05),FRAME)                     # casing on the door edge
    box((-CQ-1.45,sy*(DOOR-0.14),PLATEAU+5.15),(0.08,0.14,5.05),FRAME)                    # casing on the outer edge
    box((-CQ-1.5,sy*(FDW+DOOR)/2,PLATEAU+0.35),(0.18,(DOOR-FDW)/2+0.1,0.35),JST)          # plinth
box((FX0-0.05,0,PLATEAU+10.6),(0.3,DOOR+0.3,0.4),FRAME)                                 # lintel trim over the doors
vs=[(FX0-0.2,-DOOR,PLATEAU+11.0),(FX0-0.2,DOOR,PLATEAU+11.0),(FX0-0.2,0,PLATEAU+13.6)]   # pointed head over the doors
me_=bpy.data.meshes.new('doorhead'); me_.from_pydata(vs,[],[(0,1,2)]); me_.materials.append(WIN); scn.collection.objects.link(bpy.data.objects.new('doorhead',me_))
PX=-CQ-7.0; PW=DOOR+3.0
for sy in (-1,1):
    bpy.ops.mesh.primitive_cylinder_add(vertices=10,radius=0.9,depth=12,location=(PX,sy*PW,PLATEAU+6)); bpy.context.object.data.materials.append(mat('pillar',(0.22,0.20,0.25)))
    box((PX/2-CQ/2-0.5,sy*PW,PLATEAU+12.5),((CQ+7)/2-CQ/2+0.6,0.6,0.6),FRAME)
box(((PX-CQ)/2,0,PLATEAU+12.4),(3.9,PW+0.8,0.5),WALLM)
vs=[(PX-1.2,-PW-1.5,PLATEAU+12.9),(PX-1.2,PW+1.5,PLATEAU+12.9),(-CQ,PW+1.5,PLATEAU+12.9),(-CQ,-PW-1.5,PLATEAU+12.9),(PX-1.2,0,PLATEAU+18.0),(-CQ,0,PLATEAU+18.0)]
me_=bpy.data.meshes.new('portico'); me_.from_pydata(vs,[],[(0,4,5,3),(1,4,5,2),(0,1,4)]); me_.materials.append(mat('p_ROOF',(0.30,0.11,0.42))); scn.collection.objects.link(bpy.data.objects.new('portico',me_))
box(((PX-CQ)/2,0,PLATEAU+0.25),(4.2,PW+1.5,0.25),mat('cfloor',(0.24,0.22,0.27)))
# --- the three buildings, each joined to the hall by a covered passage that runs right to its door ---
def prep(key,x,y,ang,keep=None,fz=None):
    S_=load_src(key); V=S_['V'].copy(); F=S_['F']; M=S_['M']; T=S_['T']; G=S_['G']; O=S_['O']
    register(V,S_['N'],S_['UV'],F,S_['P'],O,G)
    k=np.ones(len(F),bool) if keep is None else keep(V,F,M,T,G,O)
    k&=~np.array([('INT_FURNITURE' in T[m]) or ('DEADMINESRUG' in T[m]) for m in M])     # the old built-in furniture goes
    if key=='TOWER':                                                                    # the old plank floor goes too
        cc=V[F].mean(1); rr_=np.hypot(cc[:,0]-AX[0],cc[:,1]-AX[1]); k&=~((cc[:,2]<34.6)&(rr_<19.6)&~O)
    F=F[k]; M=M[k]; u=V[np.unique(F)]; c=(u.min(0)+u.max(0))/2
    if fz is None: fz=floor_z(V,F[M!=255])
    if key in ('GHB','GHA','TOWER'): CHECKER_KEYS.add(key)
    Mtx=Matrix.Translation((x,y,PLATEAU+0.2))@Matrix.Rotation(ang,4,'Z')@Matrix.Translation((-c[0],-c[1],-fz))
    return dict(key=key,V=V,F=F,M=M,T=T,Mtx=Mtx,fz=fz,G=G,O=O,c=c,ang=ang,xy=(x,y))
def world(b,p): return np.array((b['Mtx']@Vector(p))[:])
# Guild House A without its raised stone terrace (the walkway, its curved retaining wall and their trim)
def gha_keep(V,F,M,T,G,O):
    from scipy.spatial import cKDTree
    c=V[F].mean(1); inner=V[np.unique(F[~O])][:,:2]
    near=cKDTree(inner).query(c[:,:2])[0]<1.5
    side=np.array(['SIDEWALK' in T[m] for m in M])
    return ~(side | (O & ~near & (c[:,2]<9.5)))
# the mage tower: only its top room, set on the ground; no stairs, a solid floor instead
TOP=32.9; AX=np.array([-30.5,0.0])
def tower_keep(V,F,M,T,G,O):
    c=V[F].mean(1); r=np.hypot(c[:,0]-AX[0],c[:,1]-AX[1])
    stairs=(G==2)&(c[:,2]<36)&(r<13)
    return ((G==2)&~stairs) | (O&(c[:,2]>=TOP-0.5))
GHB=prep('GHB', CQ+30+18, 0, math.pi)
GHA=prep('GHA', 0, -(CQ+29+18), math.pi/2, gha_keep)
TOW=prep('TOWER', 0, CQ+27+8, -math.pi/2, tower_keep, fz=34.15)
door_B=world(GHB,(-14.8,7.3,0)); door_A=world(GHA,(8.2,0.4,0))
def wdir(b,v): w=b['Mtx'].to_3x3()@Vector((v[0],v[1],0)); w=np.array(w[:2]); return w/np.linalg.norm(w)
outB=wdir(GHB,(0.68,-0.73)); outA=wdir(GHA,(1.0,0.0)); print('door normals',outB.round(2),outA.round(2))
cT=world(TOW,(AX[0],AX[1],34.15)); dT=np.array([0,-1.0]); door_T=np.array([cT[0],cT[1],0])+np.r_[dT*17.5,0]
print('doors', door_B.round(1), door_A.round(1), door_T.round(1))
def bez(p0,p1,p2,p3,n=24):
    t=np.linspace(0,1,n)[:,None]; return (1-t)**3*p0+3*(1-t)**2*t*p1+3*(1-t)*t**2*p2+t**3*p3
def passage(start,out_dir,door,in_dir,width=10.0,height=9.0,inset=1.5):
    start=np.array(start,float); door=np.array(door[:2],float); out_dir=np.array(out_dir,float); in_dir=np.array(in_dir,float)
    d=np.linalg.norm(door-start)
    P=bez(start,start+out_dir*d*0.45,door-in_dir*d*0.45,door+in_dir*inset)
    # one continuous passage: two walls, a floor and a gable roof following the curve
    tg=np.gradient(P,axis=0); tg/=np.linalg.norm(tg,axis=1,keepdims=True); nm=np.c_[-tg[:,1],tg[:,0]]
    def strip(name,rows,material,faces_between):
        n=len(P); verts=[]; 
        for row in rows: verts+= [tuple(v) for v in row]
        faces=[]
        k=len(rows)
        for i in range(n-1):
            for (r0,r1) in faces_between: faces.append((r0*n+i, r0*n+i+1, r1*n+i+1, r1*n+i))
        me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces); me.materials.append(material); o=bpy.data.objects.new(name,me); scn.collection.objects.link(o); return o
    Z=lambda z: np.full((len(P),1),PLATEAU+z)
    for sgn in (-1,1):
        base=P+sgn*nm*(width/2); outer=P+sgn*nm*(width/2+0.7)
        strip('pw',[np.c_[base,Z(0)],np.c_[base,Z(height)],np.c_[outer,Z(height)],np.c_[outer,Z(0)]],WALLM,[(0,1),(1,2),(2,3)])
    strip('pf',[np.c_[P+nm*width/2,Z(0.3)],np.c_[P-nm*width/2,Z(0.3)]],mat('checker',(0.1,0.05,0.15)),[(0,1)])
    strip('prun',[np.c_[P+nm*2.2,Z(0.34)],np.c_[P-nm*2.2,Z(0.34)]],mat('runner',(0.30,0.05,0.36)),[(0,1)])
    strip('pgold',[np.c_[P+nm*2.55,Z(0.35)],np.c_[P+nm*2.2,Z(0.35)]],mat('goldtrim',(0.85,0.65,0.25)),[(0,1)])
    strip('pgold',[np.c_[P-nm*2.2,Z(0.35)],np.c_[P-nm*2.55,Z(0.35)]],mat('goldtrim',(0.85,0.65,0.25)),[(0,1)])
    fl=np.clip((np.arange(len(P))-(len(P)-7))/5.0,0,1)[:,None]*3.0
    strip('pr',[np.c_[P+nm*(width/2+1.6+fl),Z(height-0.4)],np.c_[P,Z(height+5)],np.c_[P-nm*(width/2+1.6+fl),Z(height-0.4)]],mat('p_ROOF',(0.30,0.11,0.42)),[(0,1),(1,2)])
    for i_ in (0,len(P)-1):                                  # gable walls close both ends of the roof
        q=P[i_]; nn=nm[i_]
        gv=[(*(q+nn*(width/2+0.7)),PLATEAU+height-0.4),(*q,PLATEAU+height+5),(*(q-nn*(width/2+0.7)),PLATEAU+height-0.4),
            (*(q-nn*(width/2+0.7)),PLATEAU+height-1.5),(*(q+nn*(width/2+0.7)),PLATEAU+height-1.5)]
        me_=bpy.data.meshes.new('gable'); me_.from_pydata(gv,[],[(0,1,2),(0,2,3,4)]); me_.materials.append(WALLM)
        o_=bpy.data.objects.new('gable',me_); scn.collection.objects.link(o_)
    cum=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]
    for sdist in np.arange(5.0,cum[-1]-9.0,6.0):                # a gothic window every 6 yards on both sides
        k_=int(np.searchsorted(cum,sdist))-1; k_=max(0,min(k_,len(P)-2)); a=P[k_]; v=P[k_+1]-P[k_]; ang=math.atan2(v[1],v[0])
        for sgn in (-1,1):
            gwin(Matrix.Translation((a[0],a[1],PLATEAU+2.2))@Matrix.Rotation(ang,4,'Z')@Matrix.Translation((0,sgn*(width/2+0.7),0))@Matrix.Rotation(0 if sgn>0 else math.pi,4,'Z'),w=1.8,h=3.8)
    return P,width,height
def carve(b,P,width,height):
    """open the building where the passage meets it: drop its faces inside the passage's footprint"""
    Wv=np.array([(b['Mtx']@Vector(v))[:] for v in b['V']]); c=Wv[b['F']].mean(1)
    seg_a=P[:-1]; seg_b=P[1:]; ab=seg_b-seg_a; L2=(ab**2).sum(1)
    t_raw=((c[:,None,:2]-seg_a[None])*ab[None]).sum(2)/L2[None]; t=np.clip(t_raw,0,1)
    dd=np.linalg.norm(c[:,None,:2]-(seg_a[None]+t[...,None]*ab[None]),axis=2); k=dd.argmin(1); dist=dd.min(1)
    past_end=(k==len(seg_a)-1)&(t_raw[np.arange(len(c)),k]>1.0)      # nothing beyond the passage's own end is opened
    roofy=np.array(['ROOF' in str(b['T'][m]) for m in b['M']])
    along=np.linalg.norm(c[:,:2]-P[-1],axis=1)>12           # walls the passage crosses on the way go entirely; at the door only the opening
    T3=Wv[b['F']]; edge=np.max(np.linalg.norm(T3-np.roll(T3,1,axis=1),axis=2),axis=1)
    nn=np.cross(T3[:,1]-T3[:,0],T3[:,2]-T3[:,0]); upf=(nn[:,2]/(np.linalg.norm(nn,axis=1)+1e-9)>0.7)&(c[:,2]<PLATEAU+1.5)
    cut=(dist<width/2+0.4)&~past_end&((c[:,2]<PLATEAU+height-1.0)|(~roofy&along&(c[:,2]<PLATEAU+25)))&~upf&(edge<12.0)   # floors and big faces stay
    b['F']=b['F'][~cut]; b['M']=b['M'][~cut]
dirB=np.array([math.cos(math.pi+0.6),math.sin(math.pi+0.6)])   # into the house's round entrance
PB=passage((CQ,0),(1,0),door_B,-outB,inset=float(os.environ.get("INSET_B","7.0")))
PA=passage((0,-CQ),(0,-1),np.array([10.75,-66.0,0.0]),np.array([0.0,-1.0]),inset=1.5)   # straight down onto the wing's front corners (x 5.75 and 15.75)
PT=passage((0,CQ),(0,1),door_T,-dT*-1,inset=float(os.environ.get("INSET_T","5.0")))
carve(GHB,*PB); carve(GHA,*PA); carve(TOW,*PT)
_DB=np.load('/tmp/wmo/props/door_BLACKROCKIRONDOOR01.npz'); _du=_DB['V'][np.unique(_DB['F'])]; DOOR_LO,DOOR_HI=_du.min(0),_du.max(0)
_f=DOORS[0]; _f['yaw']=0.0; _o=Matrix.Translation((_f['x'],_f['y'],_f['z']))@Matrix.Rotation(0.0,4,'Z')@Matrix.Diagonal((_f['scale'],)*3+(1,))@Vector((-(DOOR_LO[0]+DOOR_HI[0])/2,-(DOOR_LO[1]+DOOR_HI[1])/2,-DOOR_LO[2]))
_f['x'],_f['y'],_f['z']=_o.x,_o.y,_o.z                        # the front door centred in its doorway
def door_frame(P,width,height,q,label):
    """a wall across the passage at the point of P nearest q, with a doorway the passage door fills"""
    k=int(np.argmin(np.linalg.norm(P-np.array(q[:2]),axis=1))); k=min(max(k,1),len(P)-2)
    t=P[k+1]-P[k-1]; t/=np.linalg.norm(t); a=math.atan2(t[1],t[0]); c=P[k]
    sc=0.8; wd=(DOOR_HI[1]-DOOR_LO[1])*sc+0.1; hd=(DOOR_HI[2]-DOOR_LO[2])*sc+0.05
    Mf=Matrix.Translation((c[0],c[1],PLATEAU+0.3))@Matrix.Rotation(a,4,'Z')
    def fbox(cy,hy,cz,hz):
        o=box((0,0,0),(1,1,1),WALLM); o.matrix_world=Mf@Matrix.Translation((0,cy,cz))@Matrix.Diagonal((0.3,hy,hz,1))
    side=(width/2+0.7-wd/2)/2
    for sgn in (-1,1): fbox(sgn*(wd/2+side),side,height/2,height/2)          # the jambs
    fbox(0,width/2+0.7,(hd+height)/2,(height-hd)/2)                           # over the doorway
    for xo,fc in ((0.3,(0,1,2)),(-0.3,(0,2,1))):                               # the gable up to the roof ridge, both faces
        vs=[(xo,-(width/2+0.7),height-0.4),(xo,width/2+0.7,height-0.4),(xo,0,height+5)]
        me_=bpy.data.meshes.new('dgable'); me_.from_pydata(vs,[],[fc]); me_.materials.append(WALLM); o_=bpy.data.objects.new('dgable',me_); scn.collection.objects.link(o_); o_.matrix_world=Mf
    cx_,cy_=(DOOR_LO[0]+DOOR_HI[0])/2,(DOOR_LO[1]+DOOR_HI[1])/2
    org=Mf@Matrix.Rotation(math.pi,4,'Z')@Matrix.Diagonal((sc,sc,sc,1))@Vector((-cx_,-cy_,-DOOR_LO[2]))   # the carved face toward the hall / toward the passage
    DOORS.append(dict(model='MonestaryBossDoor',x=org.x,y=org.y,z=org.z,yaw=a+math.pi,scale=sc,entry=191511,name=label))
for (P_,w_,h_),hall_end,bld_end,nm_ in ((PB,(CQ+1.0,0.0),door_B,'Main House Door'),(PA,(0.0,-CQ-1.0),(10.75,-65.6),"Neli's Wing Door"),(PT,(0.0,CQ+1.0),door_T,"Tower Door")):
    door_frame(P_,w_,h_,hall_end,nm_+' (hall)'); door_frame(P_,w_,h_,bld_end,nm_)
for nm_,b_,P_ in (('B',GHB,PB),('A',GHA,PA)):
    Wv=np.array([(b_['Mtx']@Vector(v))[:] for v in b_['V'][np.unique(b_['F'])]]); print(nm_,'passage end',P_[0][-1].round(1),'building x %.1f..%.1f y %.1f..%.1f'%(Wv[:,0].min(),Wv[:,0].max(),Wv[:,1].min(),Wv[:,1].max()))
def seal(b,P,width,height):
    """close each side of the junction: a wall from the passage's side to the nearest remaining outer wall of the building, and a roof over the gap"""
    Wv=np.array([(b['Mtx']@Vector(v))[:] for v in b['V']]); keepF=b['F']
    vid=np.unique(keepF); pts=Wv[vid]; pts=pts[(pts[:,2]>PLATEAU+1)&(pts[:,2]<PLATEAU+height-1)]
    seg_a=P[:-1]; seg_b=P[1:]; ab=seg_b-seg_a; L2=(ab**2).sum(1)
    t=np.clip(((pts[:,None,:2]-seg_a[None])*ab[None]).sum(2)/L2[None],0,1)
    dist=np.linalg.norm(pts[:,None,:2]-(seg_a[None]+t[...,None]*ab[None]),axis=2).min(1)
    pts=pts[dist>width/2-0.2]
    e=P[-1]; d=P[-1]-P[-3]; d/=np.linalg.norm(d); n=np.array([-d[1],d[0]])
    corners=[]
    for sgn in (-1,1):
        best=None
        for back in np.linspace(0,8,17):                       # walk back along the side wall, find where it is nearest the building
            ps=e-d*back+sgn*n*width/2
            dd=np.linalg.norm(pts[:,:2]-ps,axis=1); k=int(dd.argmin())
            if best is None or dd[k]<best[0]: best=(dd[k],ps,pts[k,:2])
        _,ps,q=best; corners.append((ps,q))
        v=q-ps; L=float(np.linalg.norm(v))
        if L>0.3:
            ang=math.atan2(v[1],v[0]); c=(ps+q)/2
            o=box((0,0,0),(1,1,1),WALLM); o.matrix_world=Matrix.Translation((c[0],c[1],PLATEAU+height/2))@Matrix.Rotation(ang,4,'Z')@Matrix.Diagonal((L/2+0.5,0.6,height/2,1))
seal(GHB,*PB); seal(GHA,*PA); seal(TOW,*PT)
for b in (GHB,GHA,TOW): add_mesh(b['key'],b['V'],b['F'],b['M'],b['T'],b['Mtx'])
# the tower room's new solid floor, over the old stairwell
bpy.ops.mesh.primitive_cylinder_add(vertices=64,radius=19.8,depth=0.6,location=(cT[0],cT[1],PLATEAU+0.2+34.0-34.15)); bpy.context.object.data.materials.append(mat('checker',(0.1,0.05,0.15)))
place('STABLE', -(CQ+28), -30, math.pi/2, 'Stable')
place('GREEN', 42, -100, math.pi/2, 'Greenhouse')
place('CRYPT', 105, 62, math.pi, 'Family crypt')
# entrance walk from the courtyard to the gate
bpy.ops.mesh.primitive_cube_add(location=(-(CQ+60),0,PLATEAU+0.05)); p=bpy.context.object; p.scale=(60,4.5,0.2); p.data.materials.append(mat('cfloor',(0.24,0.22,0.27)))

_ERL=ndimage.distance_transform_edt(big)*S
_best=None
for _x in np.arange(60,150,3.0):
    for _y in np.arange(-120,120,3.0):
        r_=int((32-48-(_x+CX)/533.3333)*128); c_=int((32-33-(_y+CY)/533.3333)*128)
        sh=_ERL[r_,c_]
        bld=min(np.hypot(_x-px,_y-py)-rr for (px,py),rr in [((CQ+48,0),36),((0,-(CQ+47)),34),((0,CQ+45),32),((105,62),14),((42,-100),12)])
        sc=min(sh-12,bld)
        if _best is None or sc>_best[0]: _best=(sc,_x,_y)
LANDX,LANDY=_best[1],_best[2]; print('landing',_best)

# --- Onyxia's landing ground: a dark stone circle on the north-east lawn ---
bpy.ops.mesh.primitive_cylinder_add(vertices=48,radius=24,depth=0.3,location=(LANDX,LANDY,PLATEAU+0.1)); bpy.context.object.data.materials.append(mat('landing',(0.2,0.17,0.23)))
# --- the shore wall (Darkshire town hall wall), gate to the south ---
_W=load_src('WALL'); _g3=_W['G']==3; _vi=np.unique(_W['F'][_g3]); _rm=-np.ones(len(_W['V']),int); _rm[_vi]=np.arange(len(_vi))
DV=_W['V'][_vi]; DN=_W['N'][_vi]; DUV=_W['UV'][_vi]; DF=_rm[_W['F'][_g3]]; DM=_W['M'][_g3]; DP=_W['P'][_g3]; DO=_W['O'][_g3]; DT=_W['T']
cen=DV[DF].mean(1)
A=np.array([-66.6,-43.3]); B=np.array([-25.5,-74.9]); ax=(B-A)/np.linalg.norm(B-A); Lw=np.linalg.norm(B-A); nrm=np.array([-ax[1],ax[0]])
s=(cen[:,:2]-A)@ax; o=(cen[:,:2]-A)@nrm
seg=(s>4)&(s<Lw-4)&(np.abs(o)<4); post=np.linalg.norm(cen[:,:2]-A,axis=1)<4.5
def local(Fsel, origin, along):
    vid=np.unique(DF[Fsel]); remap=-np.ones(len(DV),int); remap[vid]=np.arange(len(vid))
    P=DV[vid]-np.array([origin[0],origin[1],0]); X=P[:,:2]@along; Y=P[:,:2]@np.array([-along[1],along[0]])
    R2=np.array([[along[0],along[1]],[-along[1],along[0]]]); Nn=DN[vid].copy(); Nn[:,:2]=Nn[:,:2]@R2.T
    NV=np.c_[X,Y,P[:,2]]; NF=remap[DF[Fsel]]; register(NV,Nn,DUV[vid],NF,DP[Fsel],DO[Fsel],np.full(Fsel.sum(),3))
    return NV, NF, DM[Fsel]
SV,SF,SM=local(seg,A,ax); SV-=np.array([4.0,0,0]); SL=Lw-8
PV,PF,PM=local(post,A,ax)
WALL_GROUND=6.3
inner=ndimage.binary_erosion(big,iterations=2)
cont=max(measure.find_contours(inner[R0:R1,C0:C1].astype(float),0.5),key=len)
pts=np.array([[WX(R0+p[0])-CX, WY(C0+p[1])-CY] for p in cont])
dd=np.r_[0,np.cumsum(np.linalg.norm(np.diff(pts,axis=0),axis=1))]
n=int(dd[-1]//24); sp=np.array([np.interp(np.linspace(0,dd[-1],n,endpoint=False),dd,pts[:,k]) for k in (0,1)]).T
mid=(sp+np.roll(sp,-1,axis=0))/2; gate=int(np.argmin(mid[:,0]+0.6*np.abs(mid[:,1])))
for k in range(n):
    p=sp[k]; q=sp[(k+1)%n]; v=q-p; ln=np.linalg.norm(v); a=math.atan2(v[1],v[0])
    add_mesh('post%d'%k,PV,PF,PM,DT,Matrix.Translation((p[0],p[1],ground(*p)-WALL_GROUND))@Matrix.Rotation(a,4,'Z'))
    if k==gate: continue
    zm=min(ground(*p),ground(*q),ground(*((p+q)/2)))
    add_mesh('seg%d'%k,SV,SF,SM,DT,Matrix.Translation((p[0],p[1],zm-WALL_GROUND))@Matrix.Rotation(a,4,'Z')@Matrix.Diagonal((ln/SL,1,1,1)))
gp=mid[gate]
bpy.ops.mesh.primitive_cube_add(location=(gp[0]-14,gp[1],LEVEL+1.2)); br=bpy.context.object; br.scale=(16,2.6,0.3); br.data.materials.append(mat('bridge',(0.14,0.10,0.10)))

# --- the garden and its little lake, where the servants' house was ---
bpy.ops.mesh.primitive_cylinder_add(vertices=48,radius=POND_R,depth=0.2,location=(GARDEN[0],GARDEN[1],PLATEAU-0.5)); bpy.context.object.data.materials.append(mat('water',(0.12,0.22,0.32)))
bpy.ops.mesh.primitive_torus_add(major_radius=POND_R+0.4,minor_radius=0.6,location=(GARDEN[0],GARDEN[1],PLATEAU-0.2)); bpy.context.object.data.materials.append(mat('cfloor',(0.24,0.22,0.27)))
rng=np.random.default_rng(7)
def m2(key,x,y,scale,rot,z=None,variant=None):
    zz=ground(x,y) if z is None else z
    DOOD.append(dict(path=M2P[key],pos=(float(x),float(y),float(zz)),yaw=float(rot),scale=float(scale),src='m2'))
def cardmat(name,c,density):
    if name in MATS: return MATS[name]
    m=bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; pb=nt.nodes['Principled BSDF']
    pb.inputs['Base Color'].default_value=(*[x**2.2 for x in c],1); pb.inputs['Roughness'].default_value=0.9
    nz=nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value=density; nz.inputs['Detail'].default_value=6
    cr=nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position=0.5; cr.color_ramp.elements[1].position=0.56
    nt.links.new(nz.outputs['Fac'],cr.inputs['Fac']); nt.links.new(cr.outputs['Color'],pb.inputs['Alpha']); MATS[name]=m; return m
FLOWER_COLS=[(0.75,0.15,0.55),(0.55,0.2,0.85),(0.9,0.85,0.95),(0.85,0.1,0.15)]
def m2mat(t,variant):
    if 'EYES' in t: return mat('eyes',(1.0,0.8,0.2),6.0)
    if 'TRUNK' in t or 'STALK' in t and 'DROOP' not in t: return mat('trunk',(0.17,0.13,0.12)) if 'STALK' not in t else mat('stalk',(0.12,0.25,0.1))
    if 'BRANCH' in t: return cardmat('branch',(0.15,0.12,0.11),9)
    if 'WEB' in t: return cardmat('web',(0.7,0.7,0.72),25)
    if 'LEAVES' in t or 'CANOPY' in t or 'BUSH' in t: return cardmat('leaves',(0.10,0.14,0.10),6)
    if 'LILY' in t: return mat('lily',(0.15,0.35,0.12))
    if 'FLOWER' in t and 'LEAF' not in t:
        c=FLOWER_COLS[variant or 0]; return mat('petal%d'%(variant or 0),c)
    if 'LEAF' in t or 'DROOP' in t: return mat('stalk',(0.12,0.25,0.1))
    if 'STORMWIND' in t: return mat('fstone',(0.55,0.53,0.58))
    return mat('misc',(0.3,0.3,0.32))
# flower beds in a ring around the lake, with four paths to the water
for k in range(int(os.environ.get('NFLOW','420'))):
    a=rng.uniform(0,2*math.pi); r=rng.uniform(POND_R+2,POND_R+20)
    if min(abs(((a+math.pi/4)%(math.pi/2))-math.pi/4),9)<0.12: continue
    x,y=GARDEN+np.array([math.cos(a),math.sin(a)])*r
    if rng.random()<0.25: m2('pflower',x,y,rng.uniform(0.035,0.05),rng.uniform(0,6.3),variant=1)
    else: m2('eflower%d'%rng.integers(1,3),x,y,rng.uniform(1.2,1.8),rng.uniform(0,6.3),variant=int(rng.integers(0,4)))
for k in range(9):
    a=rng.uniform(0,6.3); r=rng.uniform(2,POND_R-3); m2('lily',GARDEN[0]+math.cos(a)*r,GARDEN[1]+math.sin(a)*r,rng.uniform(0.4,0.6),rng.uniform(0,6.3),z=PLATEAU-0.35)
# --- two fountains at the start of the walk, inside the gate ---
FX=gp[0]+18
for sy in (-11,11): m2('fountain',FX,sy,1.0,0)   # mirrored about the walk's centre line (y = 0)
# --- Duskwood trees: a ring around the garden, and the rest of the island ---
TREES=[('spooky1',0.28,0.36),('spooky2',0.22,0.3),('spooky3',0.22,0.28),('tree6',0.32,0.42),('tree7',0.24,0.32),('canopy1',0.26,0.34)]
keep_out=[((CQ+48,0),42),((0,-(CQ+47)),38),((0,CQ+35),30),((CQ+10,0),14),((0,-(CQ+10)),14),((0,CQ+6),12),((LANDX,LANDY),26),((-(CQ+28),-30),20),((42,-100),16),((105,62),18),((0,0),CQ+8),((FX,0),18)]
def free(x,y,extra=0):
    if any(np.hypot(x-px,y-py)<r+extra for (px,py),r in keep_out): return False
    if abs(y-0)<14 and x<-CQ: return False                     # the walk
    r_=int((32-48-(x+CX)/533.3333)*128); c_=int((32-33-(y+CY)/533.3333)*128)
    return bool(_ER[r_,c_])
placed=[]
_ER=ndimage.binary_erosion(big,iterations=5)
for k in range(22):                                        # the garden's ring of trees
    a=k/22*2*math.pi+rng.uniform(-0.08,0.08); r=POND_R+26+rng.uniform(-2,3)
    x,y=GARDEN+np.array([math.cos(a),math.sin(a)])*r
    if abs(((a-math.atan2(-GARDEN[1],-GARDEN[0]))+math.pi)%(2*math.pi)-math.pi)<0.25: continue   # a gap toward the house
    if not free(x,y): continue
    key,s0,s1=TREES[rng.integers(0,len(TREES))]; m2(key,x,y,rng.uniform(s0,s1),rng.uniform(0,6.3)); placed.append((x,y))
keep_out.append(((GARDEN[0],GARDEN[1]),POND_R+30))
tries=0
while len(placed)<int(os.environ.get('NTREE','60')) and tries<6000:
    tries+=1; x,y=rng.uniform(-150,150),rng.uniform(-150,150)
    if not free(x,y): continue
    if any(np.hypot(x-px,y-py)<18 for px,py in placed): continue
    key,s0,s1=TREES[rng.integers(0,len(TREES))]; m2(key,x,y,rng.uniform(s0,s1),rng.uniform(0,6.3)); placed.append((x,y))
print('trees',len(placed))


# ================= the entrance hall's details, inside and out =================
F0=PLATEAU+0.35
_BB={}
def m2bbox(key):
    if key not in _BB:
        d=np.load('/tmp/wmo/props/%s.npz'%key); V=d['V']; F=d['F']; u=V[np.unique(F)]; _BB[key]=(u.min(0),u.max(0))
    return _BB[key]
SKIPPED=[]
NOT_DOODADS={'onyxia','Gargoyle','Shield_Crest_B_01'}     # creature/item models: their skins come from the creature/item tables, so as plain doodads they would render untextured
def doodad(key,x,y,z,scale,rot,align='bottom',Mw=None):
    if key in NOT_DOODADS: SKIPPED.append((key,x,y,z,scale,rot)); return
    lo,hi=m2bbox(key); cx,cy=(lo[0]+hi[0])/2,(lo[1]+hi[1])/2; zoff=-lo[2] if align=='bottom' else -hi[2]
    Ml=Matrix.Translation((x,y,z))@Matrix.Rotation(rot,4,'Z')@Matrix.Diagonal((scale,scale,scale,1))@Matrix.Translation((-cx,-cy,zoff))
    if Mw is not None: Ml=Mw@Ml
    o=Ml@Vector((0,0,0)); fw=Ml.to_3x3()@Vector((1,0,0))
    path=m2x.find(key); assert path, key
    DOOD.append(dict(path=path,pos=(o.x,o.y,o.z),yaw=math.atan2(fw.y,fw.x),scale=float(scale),src=key))
def banner_geo(x,y,zb,a,s,Mw=None):
    """a purple Valemont banner hung flat on a wall: cloth, a dark rod across the top; (x,y) on the wall face, a = facing"""
    w=3.23*s; h=4.61*s; ca,sa=math.cos(a),math.sin(a); tx,ty=-sa,ca; off=0.12
    q=[(x+ca*off-tx*w/2,y+sa*off-ty*w/2,zb),(x+ca*off+tx*w/2,y+sa*off+ty*w/2,zb),(x+ca*off+tx*w/2,y+sa*off+ty*w/2,zb+h),(x+ca*off-tx*w/2,y+sa*off-ty*w/2,zb+h)]
    me=bpy.data.meshes.new('banner'); me.from_pydata(q,[],[(0,1,2,3)]); uv=me.uv_layers.new(); uv.data.foreach_set('uv',[0,1, 1,1, 1,0, 0,0])
    me.materials.append(mat('banner',(0.32,0.06,0.42))); o=bpy.data.objects.new('banner',me); scn.collection.objects.link(o)
    if Mw is not None: o.matrix_world=Mw
    r=box((x+ca*0.25,y+sa*0.25,zb+h+0.12),(abs(tx)*(w/2+0.35)+abs(ca)*0.12,abs(ty)*(w/2+0.35)+abs(sa)*0.12,0.12),mat('beam',(0.10,0.08,0.10)))
    if Mw is not None: r.matrix_world=Mw@r.matrix_world
def prop(key,x,y,z,scale,rot,colors=None,align='bottom',emit=None,skip=()):
    if key=='CrimsonBanner01': return banner_geo(x,y,z,rot,scale/1.0)
    doodad(key,x,y,z,scale,rot,align)
# checkered black-and-purple marble floor
bpy.ops.mesh.primitive_plane_add(size=2*CQ-1.6,location=(0,0,F0+0.03)); fl=bpy.context.object
fm=bpy.data.materials.new('checker'); fm.use_nodes=True; nt=fm.node_tree; ck=nt.nodes.new('ShaderNodeTexChecker'); ck.inputs['Scale'].default_value=8
ck.inputs['Color1'].default_value=(0.02,0.018,0.025,1); ck.inputs['Color2'].default_value=(0.16,0.05,0.24,1)
nt.links.new(ck.outputs['Color'],nt.nodes['Principled BSDF'].inputs['Base Color']); nt.nodes['Principled BSDF'].inputs['Roughness'].default_value=0.25; fl.data.materials.append(fm)
# the runner from the front doors to the main house, gold-edged
box((0,0,F0+0.06),(CQ-1.2,2.2,0.05),mat('runner',(0.30,0.05,0.36)))
for sy in (-1,1): box((0,sy*2.35,F0+0.07),(CQ-1.2,0.18,0.05),mat('goldtrim',(0.85,0.65,0.25)))
# the black dragon statue on its pedestal, facing the doors
box((0,0,F0+0.9),(4.2,4.2,0.9),mat('pedestal',(0.16,0.14,0.18)))
box((0,0,F0+1.95),(3.6,3.6,0.15),mat('goldtrim',(0.85,0.65,0.25)))
prop('onyxia',0,0,F0+2.1,0.26,math.pi,{'*':(0.05,0.045,0.07)})
# chandeliers, each with a warm light
for cx_,cy_ in ((-13,-13),(-13,13),(13,-13),(13,13)):
    prop('KarazanChandelier_01',cx_,cy_,F0+13.8,0.55,0,{'CRYSTAL':(1.0,0.75,0.4),'SCONCE':(0.55,0.45,0.25)},align='top',emit={'KARAZAHNAMBERCRYSTAL02.BLP':3})
    L_=bpy.data.lights.new('ch','POINT'); L_.energy=6000; L_.color=(1.0,0.72,0.42); o_=bpy.data.objects.new('ch',L_); o_.location=(cx_,cy_,F0+8); scn.collection.objects.link(o_)
Lfill=bpy.data.lights.new('fill','AREA'); Lfill.energy=30000; Lfill.size=40; Lfill.color=(0.9,0.8,1.0); ofl=bpy.data.objects.new('fill',Lfill); ofl.location=(0,0,F0+13); scn.collection.objects.link(ofl)
# Valemont banners between the windows (purple, a gold crescent emblem); portraits on the north wall
def inner(side,off):
    """a point on the inner face of a hall wall stretch: (x, y, facing angle into the hall)"""
    if side==0: return off, CQ-0.9, -math.pi/2
    if side==1: return off, -CQ+0.9, math.pi/2
    if side==2: return CQ-0.9, off, math.pi
    return -CQ+0.9, off, 0.0
ln=(CQ-DOOR)/2
for side in range(4):
    for sgn in (-1,1):
        for k in (-0.3,0.3):
            off=sgn*(DOOR+ln)+k*ln
            x_,y_,a_=inner(side,off)
            if side==2:
                prop(['Painting06','Painting10','Painting14','Painting15'][int((sgn+1)+(k>0))],x_-0.2*math.cos(a_),y_,F0+5.5,1.35,a_,{'*':(0.42,0.32,0.25),'PAINT':(0.3,0.2,0.25),'MAN':(0.35,0.25,0.22),'FEMALE':(0.4,0.28,0.3)})
                continue
            if side==0 and sgn<0 and k<0: continue                  # the fireplace stands here
            prop('CrimsonBanner01',x_,y_,F0+4.2,1.45,a_,{'SCARLET':(0.32,0.06,0.42),'BEAM':(0.12,0.08,0.06)})
# the great fireplace on the west wall, chairs and a bearskin rug before it
FXc,FYc=-(DOOR+ln)-0.3*ln,CQ-1.6
box((FXc,FYc,F0+3.4),(4.6,1.3,3.4),mat('fstone',(0.20,0.18,0.22)))
box((FXc,FYc-1.2,F0+1.6),(2.4,0.3,1.6),mat('firebox',(0.02,0.02,0.02)))
box((FXc,FYc-1.0,F0+0.6),(1.8,0.25,0.5),mat('fire',(1.0,0.45,0.1),12))
box((FXc,FYc-1.4,F0+6.9),(5.2,0.4,0.35),mat('goldtrim',(0.85,0.65,0.25)))
box((FXc,FYc+0.2,F0+10.5),(3.2,1.0,3.5),mat('fstone',(0.20,0.18,0.22)))
Lf=bpy.data.lights.new('fire','POINT'); Lf.energy=900; Lf.color=(1.0,0.5,0.15); of=bpy.data.objects.new('fire',Lf); of.location=(FXc,FYc-3,F0+1.5); scn.collection.objects.link(of)
prop('GeneralBearSkinRug01',FXc,FYc-6,F0+0.02,0.9,0,{'*':(0.32,0.22,0.14)})
for dx in (-3.5,3.5): prop('IronForgeChair_ornate01',FXc+dx,FYc-8.5,F0,1.0,math.pi/2,{'*':(0.22,0.1,0.14)})
# armor stands by the front and main-house doors; candelabras by every passage door; planters in the corners
for xx in (-CQ+2.5,CQ-2.5):
    for sy in (-1,1): prop('ArmorStand',xx,sy*8.5,F0,1.25,(0 if xx<0 else math.pi),{'*':(0.55,0.55,0.6)})
for (xx,yy,aa) in ((CQ-2.2,0,math.pi),(0,-CQ+2.2,math.pi/2),(0,CQ-2.2,-math.pi/2)):
    for sg in (-1,1):
        ox,oy=(-math.sin(aa)*7.5*sg, math.cos(aa)*7.5*sg)
        prop('CandelabraTall01',xx+ox,yy+oy,F0,1.5,aa,{'*':(0.8,0.62,0.3)})
for sx in (-1,1):
    for sy in (-1,1): prop('StormwindPlanter',sx*(CQ-4.5),sy*(CQ-4.5),F0,0.8,0,{'*':(0.2,0.3,0.15)})
# benches under the east windows
for xx in (-(DOOR+ln),(DOOR+ln)): prop('StormWindBench01',xx,-CQ+2.2,F0,1.2,math.pi/2,{'*':(0.2,0.12,0.12)})
# the steward's desk, east of the doors
prop('KarazahnTableSmall',-14,-17,F0,1.2,math.pi/2,{'*':(0.18,0.1,0.12)})
# signs over the passage doors
def plaque(text,x,y,a):
    box((x,y,F0+12.3),(0.2,4.6,0.9) if abs(math.cos(a))>0.5 else (4.6,0.2,0.9),mat('plaque',(0.07,0.05,0.08)))
    ca,sa=math.cos(a),math.sin(a); tx,ty=-sa,ca; cx_,cy_=x+ca*0.23,y+sa*0.23; w=4.5; h=0.85
    q=[(cx_-tx*w,cy_-ty*w,F0+12.3-h),(cx_+tx*w,cy_+ty*w,F0+12.3-h),(cx_+tx*w,cy_+ty*w,F0+12.3+h),(cx_-tx*w,cy_-ty*w,F0+12.3+h)]
    me=bpy.data.meshes.new('plaquetext'); me.from_pydata(q,[],[(0,1,2,3)]); uv=me.uv_layers.new(); uv.data.foreach_set('uv',[0,1, 1,1, 1,0, 0,0])
    slug=''.join(ch for ch in text.lower() if ch.isalpha()); PLAQUES[slug]=text
    me.materials.append(mat('plaque_'+slug,(0.85,0.65,0.25))); scn.collection.objects.link(bpy.data.objects.new('plaquetext',me))
PLAQUES={}
plaque('Main House',CQ-1.0,0,math.pi); plaque("Neli's Wing",0,-CQ+1.0,math.pi/2); plaque("Lady Valemont's Tower",0,CQ-1.0,-math.pi/2)
# ---------- outside: the crest over the portico, purple braziers, buttresses, gargoyles ----------
prop('Shield_Crest_B_01',PX-1.4,0,PLATEAU+13.6,4.5,math.pi/2,{'*':(0.38,0.08,0.48)})
for sy in (-1,1):
    prop('MediumBrazierPurple01',PX-5,sy*(PW+3),PLATEAU+0.2,1.3,0,{'BRAZIER':(0.12,0.1,0.12),'WOOD':(0.2,0.12,0.08)},skip=('GLOW',))
    Lb=bpy.data.lights.new('br','POINT'); Lb.energy=500; Lb.color=(0.75,0.4,1.0); ob_=bpy.data.objects.new('br',Lb); ob_.location=(PX-5,sy*(PW+3),PLATEAU+5); scn.collection.objects.link(ob_)
for side in range(4):
    out_ang=[math.pi/2,-math.pi/2,0.0,math.pi][side]; ox,oy=math.cos(out_ang),math.sin(out_ang)
    for sgn in (-1,1):
        for k in (-0.3,0.3,-1.0,1.0):
            off=sgn*(DOOR+ln)+k*ln
            if abs(k)==1.0 and sgn*k>0: off=sgn*CQ               # the corners
            elif abs(k)==1.0: continue
            x_,y_=(off,0) if side<2 else (0,off)
            if side<2: y_=[CQ,-CQ][side]
            else: x_=[CQ,-CQ][side-2]
            o=box((x_+ox*1.6,y_+oy*1.6,PLATEAU+5.5),(0.8 if side>=2 else 0.7,0.7 if side>=2 else 0.8,5.5),WALLM)
            if side<2: o.scale=(0.7,1.2,5.5)
            else: o.scale=(1.2,0.7,5.5)
for sx in (-1,1):
    for sy in (-1,1): prop('Gargoyle',sx*(CQ+1.2),sy*(CQ+1.2),PLATEAU+HW+0.3,0.9,math.atan2(sy,sx),{'*':(0.18,0.16,0.2)})


# ================= the furnished rooms of the main house, Neli's wing and the tower =================
import rooms
for _B,_b in (('GHB',GHB),('GHA',GHA),('TOWER',TOW)): rooms.furnish(_B,_b,globals())
print('pieces',len(PIECES),'doodads',len(DOOD))
if __name__=='__main__' or True:
    import collections
    cnt=collections.Counter()
    for o in scn.objects:
        if o.type!='MESH': continue
        for m in o.data.materials: cnt[(m.name if m else None)]+=len(o.data.polygons)
    print('MATS',dict(cnt))
    print('SKIPPED',SKIPPED[:3],len(SKIPPED))
    print('piece keys',collections.Counter(p['key'] for p in PIECES))
