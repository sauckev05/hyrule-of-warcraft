"""Concept picture: the goblin's camp at the Deadmines' beginning, on the real cave and with the game's own models (their
textures are not here, so the colours are by hand). render.py <out.png> <camera: azimuth from his face, distance, height, lens> [samples]"""
import sys,math,json,numpy as np
sys.path.insert(0,'/tmp/camp'); import scene as S, m2anim, m2x
import bpy
from mathutils import Vector
OUT,AZ,DIST,HI,LENS=sys.argv[1],*map(float,sys.argv[2:6]); SAMPLES=int(sys.argv[6]) if len(sys.argv)>6 else 48
camp=next(c for c in json.load(open('/home/claude/hyrule-of-warcraft/solo-wow/content/goblin_camps.json')) if c['dungeon']=='The Deadmines')['pieces']
gob=next(p for p in camp if p['kind']=='goblin'); C=np.array([gob['x'],gob['y'],gob['z']])
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=SAMPLES; sc.cycles.use_denoising=True; sc.cycles.max_bounces=5
sc.render.resolution_x,sc.render.resolution_y=1280,760; sc.view_settings.view_transform='Filmic'; sc.view_settings.exposure=0.55
w=bpy.data.worlds.new('w'); w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(0.05,0.06,0.09,1); w.node_tree.nodes['Background'].inputs[1].default_value=0.8; sc.world=w
mats={}
def mat(col,rough=0.85,metal=0.0,noise=0.0,scale=1.5,emit=0):
    k=(tuple(col),rough,metal,noise,scale,emit)
    if k in mats: return mats[k]
    m=bpy.data.materials.new(str(len(mats))); m.use_nodes=True; nt=m.node_tree; b=nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value=(*col,1); b.inputs['Roughness'].default_value=rough; b.inputs['Metallic'].default_value=metal
    if emit: b.inputs['Emission Color'].default_value=(*col,1); b.inputs['Emission Strength'].default_value=emit
    if noise:
        g=nt.nodes.new('ShaderNodeNewGeometry'); n=nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value=scale; n.inputs['Detail'].default_value=8
        r=nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position=0.3; r.color_ramp.elements[1].position=0.7
        r.color_ramp.elements[0].color=(*[c*(1-noise) for c in col],1); r.color_ramp.elements[1].color=(*[min(1,c*(1+noise)) for c in col],1)
        nt.links.new(g.outputs['Position'],n.inputs['Vector']); nt.links.new(n.outputs['Fac'],r.inputs[0]); nt.links.new(r.outputs[0],b.inputs['Base Color'])
        bu=nt.nodes.new('ShaderNodeBump'); bu.inputs['Strength'].default_value=0.35; nt.links.new(n.outputs['Fac'],bu.inputs['Height']); nt.links.new(bu.outputs[0],b.inputs['Normal'])
    mats[k]=m; return m
def mesh(name,V,F,ms,idx,smooth=False):
    me=bpy.data.meshes.new(name); me.from_pydata([tuple(map(float,v)) for v in V],[],[tuple(map(int,f)) for f in F]); me.update()
    for m in ms: me.materials.append(m)
    me.polygons.foreach_set('material_index',np.asarray(idx,'i'))
    if smooth: me.polygons.foreach_set('use_smooth',np.ones(len(F),bool))
    o=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(o); return o
def by_name(t):
    t=(t or '').lower()
    for keys,args in (
        (('fire','flame','glow','lava','coal'),dict(col=(1.0,0.35,0.05),emit=6)),
        (('anvil','iron','metal','chain','anchor','pipe','cap','rail'),dict(col=(0.20,0.20,0.22),rough=0.38,metal=0.8)),
        (('bellow','leather','rope'),dict(col=(0.30,0.16,0.07),noise=0.3,scale=6)),
        (('forge',),dict(col=(0.30,0.25,0.21),noise=0.45,scale=4)),
        (('ash',),dict(col=(0.06,0.055,0.05),noise=0.5,scale=8)),
        (('wood','plank','beam','crate','barrel','log','board','post','trim','support'),dict(col=(0.34,0.19,0.085),noise=0.45,scale=7)),
        (('floor','dirt','ground','sand','base'),dict(col=(0.27,0.19,0.12),noise=0.4,scale=2)),
        (('lantern','lamp','light'),dict(col=(1.0,0.6,0.2),emit=3))):
        if any(k in t for k in keys): return mat(**args)
    return mat(col=(0.27,0.215,0.17),noise=0.45,scale=1.2)
# the cave
sp=S.spawns(['036_32_32.vmtile']); b=next(v for v in sp.values() if v[0]=='Az_Deadmines_B.wmo')
root,gs=S.wmoread.read('World\\wmo\\Dungeon\\AZ_Deadmines\\AZ_Deadmines_B.wmo'); f=S.wmoread.flat(root,gs); W=S.world(f['V'],*b[1:])
F=f['F']; keep=(np.linalg.norm(W[F].mean(1)-C,axis=1)<34)&(f['M']!=255); F=F[keep]; M=f['M'][keep]
names=[root['tex'](m) for m in range(len(root['momt']))]; print(sorted({names[m].split('\\')[-1] for m in M}))
u=sorted(set(M)); mesh('cave',W-C,F,[by_name(names[m].split('\\')[-1]) for m in u],[u.index(m) for m in M])
# the cave's own things
R=S.rotm(b[2]); shown=0
def model(path,T,scale,name,smooth=True,color=None,V=None):
    d='/tmp/camp/%s.npz'%name
    try: m2x.extract(path,d)
    except Exception as e: print('no',path,e); return None
    z=np.load(d); V=z['V'] if V is None else V; P=(V*scale)@T[0].T+T[1]
    return mesh(name,P,z['F'],[(color or by_name)(str(t)) for t in z['T']],z['M'],smooth)
def qm(q): return m2anim.qmat(q)
def around(V): return np.array([[-1,0,0],[0,-1,0],[0,0,1.]])@V
lamps=[]
for d in root['modd']:
    p=np.array(d[1:4]); wp=S.world(p[None],*b[1:])[0]
    if np.linalg.norm(wp-C)>22: continue
    path=root['modn'].get(d[0]&0xffffff,''); path=path.rsplit('.',1)[0]+'.m2'
    A=np.diag([-1,-1,1.])@R@qm(d[4:8])
    if model(path,(A,wp-C),d[8],'d%d'%shown): shown+=1
    if any(k in path.lower() for k in('lantern','torch','lamp')): lamps.append(wp-C); print(path,(wp-C).round(1))
print(shown,'things of the cave')
def rz(a): return np.array([[math.cos(a),-math.sin(a),0],[math.sin(a),math.cos(a),0],[0,0,1.]])
MODEL=dict(forge='Tradeskill_Forge_01',anvil='Tradeskill_Anvil_01',bonfire='OrcBonFire',crate='Crate01',barrel='Barrel02')
SIZE=dict(forge=0.80,anvil=0.85,bonfire=0.55,crate=1.0,barrel=1.0); CEN=dict(forge=(0.80,0.46),anvil=(-0.25,0),bonfire=(-0.14,-0.09),crate=(0,0),barrel=(0,0.02))
def light(p,e,col,r=0.25):
    l=bpy.data.lights.new('l','POINT'); l.energy=e; l.color=col; l.shadow_soft_size=r; o=bpy.data.objects.new('l',l); o.location=p; bpy.context.collection.objects.link(o)
def flame(p,h,r,seed):
    rng=np.random.default_rng(seed)
    for k in range(9):
        a=rng.uniform(0,6.28); q=np.array(p)+[r*.55*math.cos(a)*rng.uniform(0,1),r*.55*math.sin(a)*rng.uniform(0,1),0]; hh=h*rng.uniform(.5,1); rr=r*rng.uniform(.25,.45); V=[];F=[]
        n=8; L=7
        for i in range(L):
            t=i/(L-1); rad=rr*(math.sin(math.pi*min(1,t*1.0+.18))**.8)*(1-t)**.55; off=.18*h*math.sin(t*3+seed+k)*t
            for j in range(n): V.append(q+[rad*math.cos(j*6.283/n)+off*.6,rad*math.sin(j*6.283/n)+off*.4,t*hh])
        for i in range(L-1):
            for j in range(n): F.append((i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j))
        o=mesh('flame',V,F,[mat((1.0,0.42,0.03),emit=1.5) if k%3==0 else mat((1.0,0.13,0.0),emit=1.5)],[0]*len(F),True); o.visible_shadow=False
for p in camp:
    P=np.array([p['x'],p['y'],p['z']])-C; k=p['kind']; T=rz(p['o'])
    if k=='goblin': continue
    cx,cy=CEN[k]; P=P-T@np.array([cx*SIZE[k],cy*SIZE[k],0]); model(m2x.find(MODEL[k]),(T,P),SIZE[k],k)
    if k=='bonfire': Q=np.array([p['x'],p['y'],p['z']])-C; flame(Q+[0,0,.3],2.1,.8,3); light(Q+[0,0,1.25],260,(1,.52,.2))
    if k=='forge':
        V=np.load('/tmp/camp/forge.npz'); print('forge mats',V['T'])
        q=np.array([p['x'],p['y'],p['z']])-C+T@np.array([.55,-.1,0]); light(q+[0,0,1.05],70,(1,.4,.12),.15)
# the goblin
path=m2x.find('Goblin'); g=m2anim.M2(path); V=g.pose(0,0.3); z=(m2x.extract(path,'/tmp/camp/gob.npz'),np.load('/tmp/camp/gob.npz'))[1]; F=z['F']
Gc=V[F].mean(1); rest=g.V[F].mean(1)
idx=[]
for c in rest:
    x,y,h=c
    if h>1.0 or (abs(y)>.33) : idx.append(0)
    elif h>.62: idx.append(1)
    elif h>.18: idx.append(2)
    else: idx.append(3)
pts=(V*0.9)@rz(gob['o']).T
mesh('goblin',pts,F,[mat((0.20,0.42,0.10),.6),mat((0.42,0.20,0.07),.7),mat((0.13,0.13,0.20),.8),mat((0.10,0.06,0.04),.6)],idx,True)
for l in lamps: light(l,60,(1,.65,.35))
# the picture
a=gob['o']+math.radians(AZ); cam=bpy.data.cameras.new('c'); cam.lens=LENS; cam.clip_start=.1; o=bpy.data.objects.new('c',cam); bpy.context.collection.objects.link(o)
o.location=(DIST*math.cos(a),DIST*math.sin(a),HI); tgt=Vector((0.35*math.cos(gob['o']),0.35*math.sin(gob['o']),1.15)); o.rotation_euler=(tgt-o.location).to_track_quat('-Z','Y').to_euler(); sc.camera=o
fl=bpy.data.lights.new('fill','AREA'); fl.energy=160; fl.size=5; fl.color=(.65,.75,1); fo=bpy.data.objects.new('fill',fl); fo.location=(o.location.x*.8,o.location.y*.8,HI+1.5); fo.rotation_euler=(tgt-fo.location).to_track_quat('-Z','Y').to_euler(); bpy.context.collection.objects.link(fo)
sc.render.filepath=OUT; bpy.ops.render.render(write_still=True)
