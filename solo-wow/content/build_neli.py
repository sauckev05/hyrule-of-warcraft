"""Neli (Lady Nelisande Valemont) as a testing NPC in the Stormwind Keep garden.

- Her four looks (day, court, sneak, night) are custom models, Creature\\Neli\\Neli<Look>.m2, made by the
  Neli exporter outside this repo. They ship in their own patch-N.MPQ (mounted before patch-Z like any
  patch-?.MPQ); patch-Z gets their CreatureModelData (2401-2404) and CreatureDisplayInfo (17561-17564)
  rows, and the server's copies of those two DBCs are written beside it as server-*.dbc.
- Her solo animations ride stock emote ids (Emotes.dbc already maps each to the model's sequence), so
  the gossip plays them with a plain dbscript emote; sleeping is stand state 3 (SleepDown, Sleep, SleepUp).
- 027_neli_test.sql: the creature, her gossip menus (animations, outfits, bed) and a small test bed.

    build_neli.py                                   writes zelda-sql/027_neli_test.sql
    build_neli.py <patch-Z in> <server dbc dir> <neli model dir> <out dir>     writes patch-N.MPQ, patch-Z.MPQ, server-*.dbc
"""
import math, os
import struct
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools'))
from build_mastery import read_dbc, write_dbc, add_string     # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
SQL_OUT = os.path.join(HERE, 'zelda-sql', '027_neli_test.sql')

LOOKS = ['Day', 'Court', 'Sneak', 'Night']
MODEL_ID = {look: 2401 + i for i, look in enumerate(LOOKS)}        # CreatureModelData (the hero is 2400)
DISPLAY = {look: 17561 + i for i, look in enumerate(LOOKS)}        # CreatureDisplayInfo (the hero is 17560)
KID_MODEL = 80                                                     # HumanFemaleKid: sound, size class, collision

ENTRY = 191500
GUID = 9109001
BED_ENTRY = 191500
BED_GUID = 5409001
BED_DISPLAY = 3471            # DuskwoodBed: mattress top 0.85 at size 1
BED_SIZE = 0.642              # so 0.546 yd: the mattress her climb-into-bed animation sits on (BED_H in the exporter, as the manor's canopy bed)
MENU_MAIN, MENU_A, MENU_B, MENU_LOOK = 64900, 64901, 64902, 64903
TEXT = {MENU_MAIN: 909500, MENU_A: 909501, MENU_B: 909502, MENU_LOOK: 909503}
SCRIPT = 919500

# the Stormwind Keep garden (Tyrion and his guards stand at z 123.8)
HOME = (-8402.0, 458.0, 123.76, 3.8)
BED = (-8405.0, 470.0, 123.76)
BED_O = math.pi                 # the bed turned round: its headboard (+x) to the west
SLEEP_FACING = 3 * math.pi / 2  # she stands at its south side with her back to it, climbs in and lies with her head to the west
BED_SIDE = (BED[0] + 0.11 * BED_SIZE, BED[1] - (1.48 * BED_SIZE + 0.32), BED[2])   # the middle of the bed's south side, 0.32 out (BED_EDGE)

# (emote id, label): Emotes.dbc's animation for each emote is the sequence holding that move. The candy rides 92
# ONESHOT_EAT_NOSHEATHE (animation 199): the client always plays EmoteEat (7 -> 61) as an upper-body overlay, which never
# showed her closed eyes.
ANIMS_A = [(1, 'Talk'), (2, 'Bow your head'), (3, 'Wave'), (4, 'Curtsy'), (11, 'Laugh'), (21, 'Clap'),
           (24, 'Be shy'), (5, 'Gasp'), (6, 'Pout with arms crossed'), (18, 'Cry'), (14, 'Stomp angrily'),
           (15, 'Flinch, scared'), (25, 'Hand over a coin')]
ANIMS_B = [(92, 'Eat a candy'), (16, 'Kneel'), (17, 'Clutch your crescent'), (19, 'Peek from hiding'),
           (20, 'Pray'), (22, 'Sit on the ground'), (23, 'Play with your plush'), (66, 'Twirl like a ballerina'),
           (273, 'Sit on a chair'), (274, 'Hold your lantern (night look)')]
OUTFITS = [('Day', 'Wear your day dress'), ('Court', 'Wear your court look'), ('Sneak', 'Wear your sneaking look'),
           ('Night', 'Wear your night coat')]


def esc(s):
    return s.replace("'", "''")


def write_sql():
    L = []
    L.append("""-- Zelda of Warcraft: Neli (Lady Nelisande Valemont), a testing NPC in the Stormwind Keep garden
-- (build_neli.py). Her gossip plays each of her animations, changes her outfit, and sends her to a
-- test bed to sleep. Her models are displays %(d0)d-%(d3)d (client patch-Z and the server's DBCs).
-- Applied by the server at startup; safe to apply again.""" % dict(d0=DISPLAY['Day'], d3=DISPLAY['Night']))
    L.append("DELETE FROM `creature` WHERE `id` = %d;" % ENTRY)
    L.append("DELETE FROM `creature_template` WHERE `Entry` = %d;" % ENTRY)
    L.append("DELETE FROM `creature_model_info` WHERE `modelid` IN (%s);" % ', '.join(str(DISPLAY[k]) for k in LOOKS))
    L.append("DELETE FROM `gossip_menu` WHERE `entry` IN (%d, %d, %d, %d);" % (MENU_MAIN, MENU_A, MENU_B, MENU_LOOK))
    L.append("DELETE FROM `gossip_menu_option` WHERE `menu_id` IN (%d, %d, %d, %d);" % (MENU_MAIN, MENU_A, MENU_B, MENU_LOOK))
    L.append("DELETE FROM `npc_text` WHERE `ID` IN (%s);" % ', '.join(str(v) for v in TEXT.values()))
    L.append("DELETE FROM `dbscripts_on_gossip` WHERE `id` BETWEEN %d AND %d;" % (SCRIPT, SCRIPT + 99))
    L.append("DELETE FROM `gameobject` WHERE `id` = %d;" % BED_ENTRY)
    L.append("DELETE FROM `gameobject_template` WHERE `entry` = %d;" % BED_ENTRY)
    L.append('')
    L.append("INSERT INTO `creature_model_info` (`modelid`,`bounding_radius`,`combat_reach`,`SpeedWalk`,`SpeedRun`,`gender`,`modelid_other_gender`) VALUES\n" +
             ',\n'.join('(%d,0.25,1.0,1.0,1.14286,1,0)' % DISPLAY[k] for k in LOOKS) + ';')
    L.append("INSERT INTO `creature_template` (`Entry`,`Name`,`SubName`,`MinLevel`,`MaxLevel`,`DisplayId1`,`DisplayIdProbability1`,`Faction`,`Scale`,`CreatureType`,`InhabitType`,`RegenerateStats`,`NpcFlags`,`UnitFlags`,`SpeedWalk`,`SpeedRun`,`UnitClass`,`Rank`,`HealthMultiplier`,`PowerMultiplier`,`DamageMultiplier`,`ArmorMultiplier`,`ExperienceMultiplier`,`MeleeBaseAttackTime`,`RangedBaseAttackTime`,`EquipmentTemplateId`,`GossipMenuId`,`AIName`,`ScriptName`) VALUES\n"
             "(%d,'Neli','Animation Test',10,10,%d,100,35,1.0,7,3,3,1,768,1.0,1.14286,1,0,1.0,1.0,1.0,1.0,0,2000,2000,0,%d,'','');" % (ENTRY, DISPLAY['Day'], MENU_MAIN))
    L.append("INSERT INTO `creature` (`guid`,`id`,`map`,`spawnMask`,`position_x`,`position_y`,`position_z`,`orientation`,`spawntimesecsmin`,`spawntimesecsmax`,`spawndist`,`MovementType`) VALUES\n"
             "(%d,%d,0,1,%.2f,%.2f,%.2f,%.2f,30,30,0,0);" % ((GUID, ENTRY) + HOME))
    texts = {MENU_MAIN: "Hi! I''m Neli. Do you want to see me practice? Pick something and I''ll show you!",
             MENU_A: 'Everyday things. Watch closely!',
             MENU_B: 'My special ones. Some need a chair or a wall, so I brought my own.',
             MENU_LOOK: 'Which dress should I wear? Mother says a lady always dresses for the occasion.'}
    L.append("INSERT INTO `npc_text` (`ID`,`text0_0`,`text0_1`,`lang0`,`prob0`,`em0_0`,`em0_1`) VALUES\n" +
             ',\n'.join("(%d,'%s','%s',0,1,0,1)" % (TEXT[m], t, t) for m, t in texts.items()) + ';')
    L.append("INSERT INTO `gossip_menu` (`entry`,`text_id`,`script_id`,`condition_id`) VALUES\n" +
             ',\n'.join('(%d,%d,0,0)' % (m, TEXT[m]) for m in (MENU_MAIN, MENU_A, MENU_B, MENU_LOOK)) + ';')
    opts, scripts = [], []

    def opt(menu, idx, text, action_menu, script, icon=0):
        opts.append("(%d,%d,%d,'%s',0,1,1,%d,0,%d,0,0,'',0,0)" % (menu, idx, icon, esc(text), action_menu, script))

    def step(sid, delay, cmd, datalong=0, flags=0, dataint=0, x=0.0, y=0.0, z=0.0, o=0.0, note=''):
        scripts.append("(%d,%d,0,%d,%d,0,0,0,0,%d,%d,0,0,0,0,%.2f,%.2f,%.2f,%.4f,0,0,'%s')" % (
            sid, delay, cmd, datalong, flags, dataint, x, y, z, o, esc('Zelda: Neli - ' + note)))

    opt(MENU_MAIN, 0, 'Show me your everyday animations.', MENU_A, 0)
    opt(MENU_MAIN, 1, 'Show me your special animations.', MENU_B, 0)
    opt(MENU_MAIN, 2, 'Change your outfit.', MENU_LOOK, 0)
    opt(MENU_MAIN, 3, 'Time for bed, Neli.', -1, SCRIPT + 50)
    opt(MENU_MAIN, 4, 'Wake up, sleepyhead.', -1, SCRIPT + 51)
    sid = SCRIPT + 1
    for menu, anims in ((MENU_A, ANIMS_A), (MENU_B, ANIMS_B)):
        for i, (emote, label) in enumerate(anims):
            opt(menu, i, label, menu, sid)
            step(sid, 0, 28, 0, note='stand up')
            step(sid, 0, 1, emote, note=label)
            sid += 1
        opt(menu, len(anims), 'Back.', MENU_MAIN, 0)
    for i, (look, label) in enumerate(OUTFITS):
        opt(MENU_LOOK, i, label, MENU_LOOK, SCRIPT + 40 + i)
        step(SCRIPT + 40 + i, 0, 23, DISPLAY[look], flags=0x08, note='%s look' % look.lower())
    opt(MENU_LOOK, len(OUTFITS), 'Back.', MENU_MAIN, 0)
    bx, by, bz = BED
    step(SCRIPT + 50, 0, 28, 0, note='stand up for bed')
    sx, sy, sz = BED_SIDE
    step(SCRIPT + 50, 0, 3, x=sx, y=sy, z=sz, o=SLEEP_FACING, note='walk to the side of the bed')
    step(SCRIPT + 50, 5500, 3, o=SLEEP_FACING, note='back to the bed')
    step(SCRIPT + 50, 6000, 28, 3, note='climb into bed and sleep')
    step(SCRIPT + 51, 0, 28, 0, note='wake up and climb out')
    step(SCRIPT + 51, 3600, 3, dataint=1, note='walk back to her spot')
    step(SCRIPT + 51, 9000, 3, o=HOME[3], note='face the garden again')
    L.append("INSERT INTO `gossip_menu_option` (`menu_id`,`id`,`option_icon`,`option_text`,`option_broadcast_text`,`option_id`,`npc_option_npcflag`,`action_menu_id`,`action_poi_id`,`action_script_id`,`box_coded`,`box_money`,`box_text`,`box_broadcast_text`,`condition_id`) VALUES\n" +
             ',\n'.join(opts) + ';')
    L.append("INSERT INTO `dbscripts_on_gossip` (`id`,`delay`,`priority`,`command`,`datalong`,`datalong2`,`datalong3`,`buddy_entry`,`search_radius`,`data_flags`,`dataint`,`dataint2`,`dataint3`,`dataint4`,`datafloat`,`x`,`y`,`z`,`o`,`speed`,`condition_id`,`comments`) VALUES\n" +
             ',\n'.join(scripts) + ';')
    L.append("INSERT INTO `gameobject_template` (`entry`, `type`, `displayId`, `name`, `faction`, `flags`, `size`) VALUES (%d, 5, %d, 'Neli''s Test Bed', 0, 0, %.2f);" % (BED_ENTRY, BED_DISPLAY, BED_SIZE))
    L.append("INSERT INTO `gameobject` (`guid`, `id`, `map`, `spawnMask`, `position_x`, `position_y`, `position_z`, `orientation`, `rotation0`, `rotation1`, `rotation2`, `rotation3`, `spawntimesecsmin`, `spawntimesecsmax`) VALUES (%d, %d, 0, 1, %.2f, %.2f, %.2f, %.4f, 0, 0, %.6f, %.6f, 25, 25);" % ((BED_GUID, BED_ENTRY) + BED + (BED_O, math.sin(BED_O / 2), math.cos(BED_O / 2))))
    with open(SQL_OUT, 'w', newline='\n') as fh:
        fh.write('\n'.join(L) + '\n')
    print('wrote', SQL_OUT)


def patch_model_data(data):
    f, rows, strings = read_dbc_bytes(data)
    assert f == 16, f
    rows = [r for r in rows if r[0] not in MODEL_ID.values()]
    kid = next(r for r in rows if r[0] == KID_MODEL)
    for look in LOOKS:
        row = list(kid)
        row[0] = MODEL_ID[look]
        row[2] = add_string(strings, 'Creature\\Neli\\Neli%s.mdx' % look)
        rows.append(row)
    return write_dbc(f, sorted(rows, key=lambda r: r[0]), strings)


def patch_display_info(data):
    f, rows, strings = read_dbc_bytes(data)
    assert f == 12, f
    rows = [r for r in rows if r[0] not in DISPLAY.values()]
    for look in LOOKS:
        # model, no sound, no extra, scale 1, opaque, no skins (the textures are named in the model), size class 1
        rows.append([DISPLAY[look], MODEL_ID[look], 0, 0, struct.unpack('<I', struct.pack('<f', 1.0))[0], 255, 0, 0, 0, 1, 0, 0])
    return write_dbc(f, sorted(rows, key=lambda r: r[0]), strings)


def read_dbc_bytes(data):
    magic, n, f, rs, ss = struct.unpack('<4s4I', data[:20])
    assert magic == b'WDBC' and rs == f * 4
    rows = [list(struct.unpack('<%dI' % f, data[20 + i * rs:20 + (i + 1) * rs])) for i in range(n)]
    return f, rows, bytearray(data[20 + n * rs:])


def build(patch_in, server_dbc, model_dir, out_dir):
    import mpq
    os.makedirs(out_dir, exist_ok=True)
    arc = mpq.Archive(patch_in)
    names = [n for n in arc.read('(listfile)').decode().split('\r\n') if n]
    files = {n: arc.read(n) for n in names}
    files = {n: d for n, d in files.items() if not n.lower().startswith('creature\\neli\\')}
    neli = {'Creature\\Neli\\' + fn: open(os.path.join(model_dir, fn), 'rb').read()
            for fn in sorted(os.listdir(model_dir)) if fn.lower().endswith(('.m2', '.blp'))}
    mpq.write_archive(os.path.join(out_dir, 'patch-N.MPQ'), neli)
    files['DBFilesClient\\CreatureModelData.dbc'] = patch_model_data(files['DBFilesClient\\CreatureModelData.dbc'])
    files['DBFilesClient\\CreatureDisplayInfo.dbc'] = patch_display_info(files['DBFilesClient\\CreatureDisplayInfo.dbc'])
    mpq.write_archive(os.path.join(out_dir, 'patch-Z.MPQ'), files)
    for name, fn in (('CreatureModelData', patch_model_data), ('CreatureDisplayInfo', patch_display_info)):
        with open(os.path.join(out_dir, 'server-%s.dbc' % name), 'wb') as fh:
            fh.write(fn(open(os.path.join(server_dbc, name + '.dbc'), 'rb').read()))
    print('neli: patch-N with %d files, patch-Z with %d' % (len(neli), len(files)))


if __name__ == '__main__':
    write_sql()
    if len(sys.argv) == 5:
        build(*sys.argv[1:])
