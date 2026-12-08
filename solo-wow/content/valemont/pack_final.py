import sys, os, json, glob, hashlib, shutil
sys.path.insert(0,'/home/claude/hyrule-of-warcraft/solo-wow/tools'); import mpq
m=json.load(open('/tmp/wmo/out/manor.json')); files={}
for f in sorted(glob.glob('/tmp/wmo/out/World/wmo/Azeroth/Buildings/Valemont/*.wmo')):
    files['World\\wmo\\Azeroth\\Buildings\\Valemont\\'+os.path.basename(f)]=open(f,'rb').read()
for t in m['textures']: files[t]=open('/tmp/wmo/vm_tex/'+t.split('\\')[-1],'rb').read()
for f in sorted(glob.glob('/tmp/wmo/out/World/Maps/Azeroth/*.adt')):
    files['World\\Maps\\Azeroth\\'+os.path.basename(f)]=open(f,'rb').read()
O='/mnt/user-data/outputs/manor_install/'; os.makedirs(O,exist_ok=True)
mpq.write_archive(O+'patch-V.MPQ',files)
# server: new height tiles, navmesh stubs (no navmesh on the island tiles: moves go straight, at the scripted heights), backups
U='/mnt/user-data/uploads/New folder/AzerothSolo/server/data/'
for n in ('0004833','0004834','0004933','0004934'):
    shutil.copy('/tmp/wmo/out/server/maps/%s.map'%n, O+'%s.map'%n)
    shutil.copy(U+'maps/%s.map'%n, O+'%s.map.before-manor'%n)
    shutil.copy(U+'mmaps/%s.mmtile'%n, O+'%s.mmtile.before-manor'%n)
    open(O+'%s.mmtile'%n,'wb').write(b'VALEMONT: navmesh off on this tile\0'.ljust(64,b'\0'))
shutil.copy('/home/claude/hyrule-of-warcraft/solo-wow/content/zelda-sql/028_valemont_manor.sql', O+'028_valemont_manor.sql')
for f in sorted(os.listdir(O)): print(f, os.path.getsize(O+f), hashlib.md5(open(O+f,'rb').read()).hexdigest()[:8])
print(len(files),'files in the patch')
