import json, math, numpy as np
_d=np.load('/home/claude/hyrule-of-warcraft/solo-wow/content/valemont/data/monastery_door.npz')
_m=R.mat_image('/tmp/v2/out/World/Generic/Valemont/ValemontPassageDoor.png')
for _dd in json.load(open(os.environ.get('DOORS_JSON', d+'/doors.json'))):
    if _dd['entry']!=191511: continue
    _c,_s=math.cos(_dd['yaw']),math.sin(_dd['yaw']); _V=_d['V']*_dd['scale']
    _W=np.c_[_V[:,0]*_c-_V[:,1]*_s+_dd['x'], _V[:,0]*_s+_V[:,1]*_c+_dd['y'], _V[:,2]+_dd['z']]
    R.mesh('door',_W,_d['F'],np.c_[_d['UV'][:,0],1-_d['UV'][:,1]],[_m],[0]*len(_d['F']))
