"""textured Blender views of a manor dir: python3 rv.py <dir> <prefix> <view,view..>"""
import sys, os, shutil, json, bpy
sys.path.insert(0,'/home/claude/hyrule-of-warcraft/solo-wow/content/valemont'); sys.path.insert(0,'/tmp/vb')
import render_entrance as R, elevation as EL
from PIL import Image
d, prefix, which = sys.argv[-3], sys.argv[-2], sys.argv[-1].split(',')
R.TEXDIR = d + '/World/wmo/Azeroth/Buildings/Valemont/'; shutil.rmtree('/tmp/vb/tex', ignore_errors=True)
def blp_png(name):
    b = name.replace('\\', '/').split('/')[-1]; p = R.TEXDIR + b
    if not os.path.exists(p): return None
    os.makedirs('/tmp/vb/tex', exist_ok=True); out = '/tmp/vb/tex/' + b.rsplit('.', 1)[0] + '.png'
    if not os.path.exists(out): Image.open(p).convert('RGB').save(out)
    return out
R.blp_png = blp_png
R._mat.clear(); R.reset()
for tx,ty in EL.TILES: R.terrain(d+'/World/Maps/Azeroth/Azeroth_%d_%d.adt'%(tx,ty),-8950,-9620,-840,-1230,tx,ty)
R.manor(d)
extra = os.environ.get('EXTRA')
if extra: exec(open(extra).read())
s=bpy.context.scene; s.render.resolution_x=int(os.environ.get("RESX",1100)); s.render.resolution_y=int(os.environ.get("RESY",680))
V=json.load(open(os.environ.get("VIEWS","/tmp/v2/views_x.json")))
for k in which:
    loc,tgt,lens=V[k]; R.cam(loc,tgt,lens); s.render.filepath='%s_%s.png'%(prefix,k); bpy.ops.render.render(write_still=True)
