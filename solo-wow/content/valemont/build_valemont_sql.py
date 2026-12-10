"""Valemont Manor test content: a second Neli in her own bedroom at the manor (Stone Cairn Lake island, Elwynn), with the
same animation and outfit menus as the Stormwind test NPC, and bed scripts for her canopy bed there.
Writes zelda-sql/028_valemont_manor.sql."""
import os, sys, json, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(HERE))
import build_neli as N
SQL_OUT = os.path.join(os.path.dirname(HERE), 'zelda-sql', '028_valemont_manor.sql')
C = json.load(open(os.path.join(HERE, 'coords.json')))
DOORS = json.load(open(os.path.join(HERE, 'doors.json')))     # world positions of the front doors and the six passage doors
DOOR_DISPLAY = 7901                                            # ValemontPassageDoor (build_passage_door.py): MonestaryBossDoor in the manor's timber, no stud
FRONT_DISPLAY = 7900                                           # ValemontIronDoor (build_front_door.py): BlackRockIronDoor01 in the manor's own iron texture
DOOR_GUID = 5409010
ENTRY = 191501; GUID = 9109002
MENU_MAIN, MENU_A, MENU_B, MENU_LOOK = 64910, 64911, 64912, 64913
SCRIPT = 919600
HOME = tuple(C['neli']) + (math.pi / 2,)                        # in her room, facing the door to the hall
BED = C['bed']
HEAD = math.pi                                                   # the canopy bed's headboard points west (-X)
SLEEP_FACING = HEAD + math.pi / 2                                # as on the test bed: facing = headboard + 90 degrees
BED_SCALE = 0.6                                                   # a child's canopy bed (interiors.py): InnBedCanopy at 0.6
MATTRESS = 0.91 * BED_SCALE                                       # its mattress top, 0.546: BED_H of her climb-into-bed animation
SIDE = (BED[0], BED[1] - (2.2 / 0.85 * BED_SCALE + 0.32), BED[2])  # the middle of its south side, 0.32 out from the mattress (BED_EDGE)
TURN = (BED[0] + 2.7, BED[1] - 2.4, BED[2])                       # round the foot-end post on the way there and back

def write():
    L = ["""-- Zelda of Warcraft: Valemont Manor test (content/valemont/build_valemont_sql.py).
-- Neli in her bedroom at Valemont Manor, with her animation, outfit and bed menus. The bed is the canopy bed in her room.
-- Applied by the server at startup; safe to apply again."""]
    L.append("DELETE FROM `creature` WHERE `id` = %d;" % ENTRY)
    L.append("DELETE FROM `creature_template` WHERE `Entry` = %d;" % ENTRY)
    L.append("DELETE FROM `gossip_menu` WHERE `entry` BETWEEN %d AND %d;" % (MENU_MAIN, MENU_LOOK))
    L.append("DELETE FROM `gossip_menu_option` WHERE `menu_id` BETWEEN %d AND %d;" % (MENU_MAIN, MENU_LOOK))
    L.append("DELETE FROM `dbscripts_on_gossip` WHERE `id` BETWEEN %d AND %d;" % (SCRIPT, SCRIPT + 99))
    L.append("DELETE FROM `gameobject` WHERE `id` IN (191510, 191511);")
    L.append("DELETE FROM `gameobject_addon` WHERE `guid` BETWEEN %d AND %d;" % (DOOR_GUID, DOOR_GUID + 29))
    L.append("DELETE FROM `gameobject_template` WHERE `entry` IN (191510, 191511);")
    L.append('')
    # the doors: type 0, no lock, no auto-close (the core opens and closes 191510-191539 by hand, solocraft.patch)
    L.append("INSERT INTO `gameobject_template` (`entry`,`type`,`displayId`,`name`,`faction`,`flags`,`size`,`data0`,`data1`,`data2`) VALUES\n"
             "(191510,0,%d,'Valemont Manor Doors',0,0,0.895,0,0,0),\n(191511,0,%d,'Valemont Manor Door',0,0,0.8,0,0,0);" % (FRONT_DISPLAY, DOOR_DISPLAY))
    rows = []; addon = []
    for i, d in enumerate(DOORS):
        g = DOOR_GUID + i; yaw = d['yaw'] % (2 * math.pi)
        rows.append("(%d,%d,0,1,%.3f,%.3f,%.3f,%.4f,0,0,%.6f,%.6f,0,0)" % (g, int(d['entry']), d['x'], d['y'], d['z'], yaw, math.sin(yaw / 2), math.cos(yaw / 2)))
        addon.append("(%d,0,-1,0)" % g)
    L.append("INSERT INTO `gameobject` (`guid`,`id`,`map`,`spawnMask`,`position_x`,`position_y`,`position_z`,`orientation`,`rotation0`,`rotation1`,`rotation2`,`rotation3`,`spawntimesecsmin`,`spawntimesecsmax`) VALUES\n" + ',\n'.join(rows) + ';')
    L.append("INSERT INTO `gameobject_addon` (`guid`,`animprogress`,`state`,`StringId`) VALUES\n" + ',\n'.join(addon) + ';   -- no despawn animation when a door shuts')
    L.append('')
    L.append("INSERT INTO `creature_template` (`Entry`,`Name`,`SubName`,`MinLevel`,`MaxLevel`,`DisplayId1`,`DisplayIdProbability1`,`Faction`,`Scale`,`CreatureType`,`InhabitType`,`RegenerateStats`,`NpcFlags`,`UnitFlags`,`SpeedWalk`,`SpeedRun`,`UnitClass`,`Rank`,`HealthMultiplier`,`PowerMultiplier`,`DamageMultiplier`,`ArmorMultiplier`,`ExperienceMultiplier`,`MeleeBaseAttackTime`,`RangedBaseAttackTime`,`EquipmentTemplateId`,`GossipMenuId`,`AIName`,`ScriptName`) VALUES\n"
             "(%d,'Neli','Valemont Manor',10,10,%d,100,35,1.0,7,3,3,1,768,1.0,1.14286,1,0,1.0,1.0,1.0,1.0,0,2000,2000,0,%d,'','');" % (ENTRY, N.DISPLAY['Day'], MENU_MAIN))
    L.append("INSERT INTO `creature` (`guid`,`id`,`map`,`spawnMask`,`position_x`,`position_y`,`position_z`,`orientation`,`spawntimesecsmin`,`spawntimesecsmax`,`spawndist`,`MovementType`) VALUES\n"
             "(%d,%d,0,1,%.2f,%.2f,%.2f,%.4f,30,30,0,0);" % ((GUID, ENTRY) + HOME))
    L.append("INSERT INTO `gossip_menu` (`entry`,`text_id`,`script_id`,`condition_id`) VALUES\n" +
             ',\n'.join('(%d,%d,0,0)' % (m, N.TEXT[src]) for m, src in ((MENU_MAIN, N.MENU_MAIN), (MENU_A, N.MENU_A), (MENU_B, N.MENU_B), (MENU_LOOK, N.MENU_LOOK))) + ';')
    opts, scripts = [], []
    def opt(menu, idx, text, action_menu, script):
        opts.append("(%d,%d,0,'%s',0,1,1,%d,0,%d,0,0,'',0,0)" % (menu, idx, N.esc(text), action_menu, script))
    def step(sid, delay, cmd, datalong=0, flags=0, dataint=0, x=0.0, y=0.0, z=0.0, o=0.0, note=''):
        scripts.append("(%d,%d,0,%d,%d,0,0,0,0,%d,%d,0,0,0,0,%.2f,%.2f,%.2f,%.4f,0,0,'%s')" % (sid, delay, cmd, datalong, flags, dataint, x, y, z, o, N.esc('Zelda: Neli (manor) - ' + note)))
    opt(MENU_MAIN, 0, 'Show me your everyday animations.', MENU_A, 0)
    opt(MENU_MAIN, 1, 'Show me your special animations.', MENU_B, 0)
    opt(MENU_MAIN, 2, 'Change your outfit.', MENU_LOOK, 0)
    opt(MENU_MAIN, 3, 'Time for bed, Neli.', -1, SCRIPT + 50)
    opt(MENU_MAIN, 4, 'Wake up, sleepyhead.', -1, SCRIPT + 51)
    sid = SCRIPT + 1
    for menu, anims in ((MENU_A, N.ANIMS_A), (MENU_B, N.ANIMS_B)):
        for i, (emote, label) in enumerate(anims):
            opt(menu, i, label, menu, sid); step(sid, 0, 28, 0, note='stand up'); step(sid, 0, 1, emote, note=label); sid += 1
        opt(menu, len(anims), 'Back.', MENU_MAIN, 0)
    for i, (look, label) in enumerate(N.OUTFITS):
        opt(MENU_LOOK, i, label, MENU_LOOK, SCRIPT + 40 + i); step(SCRIPT + 40 + i, 0, 23, N.DISPLAY[look], flags=0x08, note='%s look' % look.lower())
    opt(MENU_LOOK, len(N.OUTFITS), 'Back.', MENU_MAIN, 0)
    # bed: walk round to the middle of the canopy bed's side, back to it; she climbs in and curls up to sleep; waking reverses it
    step(SCRIPT + 50, 0, 28, 0, note='stand up for bed')
    step(SCRIPT + 50, 0, 3, x=TURN[0], y=TURN[1], z=TURN[2], note='walk toward the bed')
    step(SCRIPT + 50, 4200, 3, x=SIDE[0], y=SIDE[1], z=SIDE[2], o=SLEEP_FACING, note='to the middle of its side')
    step(SCRIPT + 50, 6000, 3, o=SLEEP_FACING, note='back to the bed')
    step(SCRIPT + 50, 6400, 28, 3, note='climb into bed and sleep')
    step(SCRIPT + 51, 0, 28, 0, note='wake up and climb out')
    step(SCRIPT + 51, 3600, 3, x=TURN[0], y=TURN[1], z=TURN[2], note='round the foot of the bed')
    step(SCRIPT + 51, 5000, 3, dataint=1, note='walk back to her spot')
    step(SCRIPT + 51, 10500, 3, o=HOME[3], note='face the door again')
    L.append("INSERT INTO `gossip_menu_option` (`menu_id`,`id`,`option_icon`,`option_text`,`option_broadcast_text`,`option_id`,`npc_option_npcflag`,`action_menu_id`,`action_poi_id`,`action_script_id`,`box_coded`,`box_money`,`box_text`,`box_broadcast_text`,`condition_id`) VALUES\n" + ',\n'.join(opts) + ';')
    L.append("INSERT INTO `dbscripts_on_gossip` (`id`,`delay`,`priority`,`command`,`datalong`,`datalong2`,`datalong3`,`buddy_entry`,`search_radius`,`data_flags`,`dataint`,`dataint2`,`dataint3`,`dataint4`,`datafloat`,`x`,`y`,`z`,`o`,`speed`,`condition_id`,`comments`) VALUES\n" + ',\n'.join(scripts) + ';')
    open(SQL_OUT, 'w', newline='\n').write('\n'.join(L) + '\n'); print('wrote', SQL_OUT)
if __name__ == '__main__': write()
