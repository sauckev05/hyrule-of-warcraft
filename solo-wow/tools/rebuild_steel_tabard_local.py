"""Refresh an installed patch-Z.MPQ for the Tabard of Endless Steel: Spell.dbc / SpellVisual.dbc from
build_mastery (idempotent), the steel tabard's ItemDisplayInfo row (60310), and its four gray textures
made by steel_tabard.py from the Tabard of Flame's exported textures.

    python3 rebuild_steel_tabard_local.py <installed patch-Z.MPQ> <out patch-Z.MPQ> <export TEXTURECOMPONENTS dir>
"""
import os
import sys
import tempfile

sys.path.insert(0, '/home/claude/hyrule-of-warcraft/solo-wow/content')
sys.path.insert(0, '/home/claude/hyrule-of-warcraft/solo-wow/tools')
import mpq
import build_mastery as bm
import steel_tabard

src, out, export_dir = sys.argv[1], sys.argv[2], sys.argv[3]
a = mpq.Archive(src)
files = {}
for n in [l for l in a.read('(listfile)').decode('latin1').replace('\r', '').split('\n') if l]:
    if n != '(listfile)':
        files[n] = a.read(n)
tmp = tempfile.mkdtemp()
for key, fn in (('DBFilesClient\\Spell.dbc', bm.patch_spells), ('DBFilesClient\\SpellVisual.dbc', bm.patch_spell_visual)):
    p = os.path.join(tmp, key.split('\\')[-1])
    open(p, 'wb').write(files[key])
    files[key] = fn(p)
p = os.path.join(tmp, 'ItemDisplayInfo.dbc')
open(p, 'wb').write(files['DBFilesClient\\ItemDisplayInfo.dbc'])
f, rows, strings = bm.read_dbc(p)
bm.add_steel_tabard_display(rows, strings)
files['DBFilesClient\\ItemDisplayInfo.dbc'] = bm.write_dbc(f, rows, strings)
files.update(steel_tabard.patch_files(export_dir))
mpq.write_archive(out, files)
print('ok', len(files), os.path.getsize(out))
