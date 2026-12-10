import sys, os, shutil, bpy
sys.path.insert(0,'/home/claude/hyrule-of-warcraft/solo-wow/content/valemont'); sys.path.insert(0,'/tmp/vb')
import render_entrance as R, elevation as EL
texdir, prefix = sys.argv[-2], sys.argv[-1]
R.TEXDIR = texdir.rstrip('/') + '/'; shutil.rmtree('/tmp/vb/tex', ignore_errors=True)
from PIL import Image
def blp_png(name):
    b = name.replace('\\', '/').split('/')[-1]; p = R.TEXDIR + b
    if not os.path.exists(p): return None
    os.makedirs('/tmp/vb/tex', exist_ok=True); out = '/tmp/vb/tex/' + b.rsplit('.', 1)[0] + '.png'
    if not os.path.exists(out): Image.open(p).convert('RGB').save(out)
    return out
R.blp_png = blp_png
d='/tmp/el/in'; R._mat.clear(); R.reset()
for tx,ty in EL.TILES: R.terrain(d+'/World/Maps/Azeroth/Azeroth_%d_%d.adt'%(tx,ty),-8950,-9300,-880,-1200,tx,ty)
R.manor(d)
s=bpy.context.scene; s.render.resolution_x=1100; s.render.resolution_y=620
V={'stable':((-9215,-1088,74),(-9140,-1050,80),26),
   'hall':((-9235,-1010,82),(-9150,-1045,80),30),
   'house':((-9060,-1180,95),(-9070,-1080,78),30),
   'inside':((-9050,-1040,73.5),(-9030,-1040,71),55)}
for k,(loc,tgt,lens) in V.items():
    R.cam(loc,tgt,lens); s.render.filepath='%s_%s.png'%(prefix,k); bpy.ops.render.render(write_still=True)
