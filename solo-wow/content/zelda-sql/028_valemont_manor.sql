-- Zelda of Warcraft: Valemont Manor test (content/valemont/build_valemont_sql.py).
-- Neli in her bedroom at Valemont Manor, with her animation, outfit and bed menus. The bed is the canopy bed in her room.
-- Applied by the server at startup; safe to apply again.
DELETE FROM `creature` WHERE `id` = 191501;
DELETE FROM `creature_template` WHERE `Entry` = 191501;
DELETE FROM `gossip_menu` WHERE `entry` BETWEEN 64910 AND 64913;
DELETE FROM `gossip_menu_option` WHERE `menu_id` BETWEEN 64910 AND 64913;
DELETE FROM `dbscripts_on_gossip` WHERE `id` BETWEEN 919600 AND 919699;
DELETE FROM `gameobject` WHERE `id` IN (191510, 191511);
DELETE FROM `gameobject_addon` WHERE `guid` BETWEEN 5409010 AND 5409039;
DELETE FROM `gameobject_template` WHERE `entry` IN (191510, 191511);

INSERT INTO `gameobject_template` (`entry`,`type`,`displayId`,`name`,`faction`,`flags`,`size`,`data0`,`data1`,`data2`) VALUES
(191510,0,7900,'Valemont Manor Doors',0,0,0.895,0,0,0),
(191511,0,7901,'Valemont Manor Door',0,0,0.8,0,0,0);
INSERT INTO `gameobject` (`guid`,`id`,`map`,`spawnMask`,`position_x`,`position_y`,`position_z`,`orientation`,`rotation0`,`rotation1`,`rotation2`,`rotation3`,`spawntimesecsmin`,`spawntimesecsmax`) VALUES
(5409010,191510,0,1,-9153.106,-1040.596,70.313,0.0000,0,0,0.000000,1.000000,0,0),
(5409011,191511,0,1,-9093.293,-1040.154,70.250,3.2219,0,0,0.999194,-0.040145,0,0),
(5409012,191511,0,1,-9046.869,-1035.283,78.870,2.4834,0,0,0.946327,0.323210,0,0),
(5409013,191511,0,1,-9124.103,-1070.507,70.250,1.6240,0,0,0.725682,0.688031,0,0),
(5409014,191511,0,1,-9113.471,-1105.352,77.900,1.6200,0,0,0.724280,0.689506,0,0),
(5409015,191511,0,1,-9124.162,-1011.193,70.250,4.7124,0,0,0.707107,-0.707107,0,0),
(5409016,191511,0,1,-9124.162,-995.174,70.250,4.7124,0,0,0.707107,-0.707106,0,0);
INSERT INTO `gameobject_addon` (`guid`,`animprogress`,`state`,`StringId`) VALUES
(5409010,0,-1,0),
(5409011,0,-1,0),
(5409012,0,-1,0),
(5409013,0,-1,0),
(5409014,0,-1,0),
(5409015,0,-1,0),
(5409016,0,-1,0);   -- no despawn animation when a door shuts

INSERT INTO `creature_template` (`Entry`,`Name`,`SubName`,`MinLevel`,`MaxLevel`,`DisplayId1`,`DisplayIdProbability1`,`Faction`,`Scale`,`CreatureType`,`InhabitType`,`RegenerateStats`,`NpcFlags`,`UnitFlags`,`SpeedWalk`,`SpeedRun`,`UnitClass`,`Rank`,`HealthMultiplier`,`PowerMultiplier`,`DamageMultiplier`,`ArmorMultiplier`,`ExperienceMultiplier`,`MeleeBaseAttackTime`,`RangedBaseAttackTime`,`EquipmentTemplateId`,`GossipMenuId`,`AIName`,`ScriptName`) VALUES
(191501,'Neli','Valemont Manor',10,10,17561,100,35,1.0,7,3,3,1,768,1.0,1.14286,1,0,1.0,1.0,1.0,1.0,0,2000,2000,0,64910,'','');
INSERT INTO `creature` (`guid`,`id`,`map`,`spawnMask`,`position_x`,`position_y`,`position_z`,`orientation`,`spawntimesecsmin`,`spawntimesecsmax`,`spawndist`,`MovementType`) VALUES
(9109002,191501,0,1,-9126.45,-1126.28,77.71,1.5708,30,30,0,0);
INSERT INTO `gossip_menu` (`entry`,`text_id`,`script_id`,`condition_id`) VALUES
(64910,909500,0,0),
(64911,909501,0,0),
(64912,909502,0,0),
(64913,909503,0,0);
INSERT INTO `gossip_menu_option` (`menu_id`,`id`,`option_icon`,`option_text`,`option_broadcast_text`,`option_id`,`npc_option_npcflag`,`action_menu_id`,`action_poi_id`,`action_script_id`,`box_coded`,`box_money`,`box_text`,`box_broadcast_text`,`condition_id`) VALUES
(64910,0,0,'Show me your everyday animations.',0,1,1,64911,0,0,0,0,'',0,0),
(64910,1,0,'Show me your special animations.',0,1,1,64912,0,0,0,0,'',0,0),
(64910,2,0,'Change your outfit.',0,1,1,64913,0,0,0,0,'',0,0),
(64910,3,0,'Time for bed, Neli.',0,1,1,-1,0,919650,0,0,'',0,0),
(64910,4,0,'Wake up, sleepyhead.',0,1,1,-1,0,919651,0,0,'',0,0),
(64911,0,0,'Talk',0,1,1,64911,0,919601,0,0,'',0,0),
(64911,1,0,'Bow your head',0,1,1,64911,0,919602,0,0,'',0,0),
(64911,2,0,'Wave',0,1,1,64911,0,919603,0,0,'',0,0),
(64911,3,0,'Curtsy',0,1,1,64911,0,919604,0,0,'',0,0),
(64911,4,0,'Laugh',0,1,1,64911,0,919605,0,0,'',0,0),
(64911,5,0,'Clap',0,1,1,64911,0,919606,0,0,'',0,0),
(64911,6,0,'Be shy',0,1,1,64911,0,919607,0,0,'',0,0),
(64911,7,0,'Gasp',0,1,1,64911,0,919608,0,0,'',0,0),
(64911,8,0,'Pout with arms crossed',0,1,1,64911,0,919609,0,0,'',0,0),
(64911,9,0,'Cry',0,1,1,64911,0,919610,0,0,'',0,0),
(64911,10,0,'Stomp angrily',0,1,1,64911,0,919611,0,0,'',0,0),
(64911,11,0,'Flinch, scared',0,1,1,64911,0,919612,0,0,'',0,0),
(64911,12,0,'Hand over a coin',0,1,1,64911,0,919613,0,0,'',0,0),
(64911,13,0,'Back.',0,1,1,64910,0,0,0,0,'',0,0),
(64912,0,0,'Eat a candy',0,1,1,64912,0,919614,0,0,'',0,0),
(64912,1,0,'Kneel',0,1,1,64912,0,919615,0,0,'',0,0),
(64912,2,0,'Clutch your crescent',0,1,1,64912,0,919616,0,0,'',0,0),
(64912,3,0,'Peek from hiding',0,1,1,64912,0,919617,0,0,'',0,0),
(64912,4,0,'Pray',0,1,1,64912,0,919618,0,0,'',0,0),
(64912,5,0,'Sit on the ground',0,1,1,64912,0,919619,0,0,'',0,0),
(64912,6,0,'Play with your plush',0,1,1,64912,0,919620,0,0,'',0,0),
(64912,7,0,'Twirl like a ballerina',0,1,1,64912,0,919621,0,0,'',0,0),
(64912,8,0,'Sit on a chair',0,1,1,64912,0,919622,0,0,'',0,0),
(64912,9,0,'Hold your lantern (night look)',0,1,1,64912,0,919623,0,0,'',0,0),
(64912,10,0,'Back.',0,1,1,64910,0,0,0,0,'',0,0),
(64913,0,0,'Wear your day dress',0,1,1,64913,0,919640,0,0,'',0,0),
(64913,1,0,'Wear your court look',0,1,1,64913,0,919641,0,0,'',0,0),
(64913,2,0,'Wear your sneaking look',0,1,1,64913,0,919642,0,0,'',0,0),
(64913,3,0,'Wear your night coat',0,1,1,64913,0,919643,0,0,'',0,0),
(64913,4,0,'Back.',0,1,1,64910,0,0,0,0,'',0,0);
INSERT INTO `dbscripts_on_gossip` (`id`,`delay`,`priority`,`command`,`datalong`,`datalong2`,`datalong3`,`buddy_entry`,`search_radius`,`data_flags`,`dataint`,`dataint2`,`dataint3`,`dataint4`,`datafloat`,`x`,`y`,`z`,`o`,`speed`,`condition_id`,`comments`) VALUES
(919601,0,0,28,0,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli (manor) - stand up'),
(919601,0,0,1,1,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli (manor) - Talk'),
(919602,0,0,28,0,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli (manor) - stand up'),
(919602,0,0,1,2,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli (manor) - Bow your head'),
(919603,0,0,28,0,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli (manor) - stand up'),
(919603,0,0,1,3,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli (manor) - Wave'),
(919604,0,0,28,0,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli (manor) - stand up'),
(919604,0,0,1,4,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli (manor) - Curtsy'),
(919605,0,0,28,0,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli (manor) - stand up'),
(919605,0,0,1,11,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli (manor) - Laugh'),
(919606,0,0,28,0,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli (manor) - stand up'),
(919606,0,0,1,21,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli (manor) - Clap'),
(919607,0,0,28,0,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli (manor) - stand up'),
(919607,0,0,1,24,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli (manor) - Be shy'),
(919608,0,0,28,0,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli (manor) - stand up'),
(919608,0,0,1,5,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli (manor) - Gasp'),
(919609,0,0,28,0,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli (manor) - stand up'),
(919609,0,0,1,6,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli (manor) - Pout with arms crossed'),
(919610,0,0,28,0,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli (manor) - stand up'),
(919610,0,0,1,18,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli (manor) - Cry'),
(919611,0,0,28,0,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli (manor) - stand up'),
(919611,0,0,1,14,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli (manor) - Stomp angrily'),
(919612,0,0,28,0,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli (manor) - stand up'),
(919612,0,0,1,15,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli (manor) - Flinch, scared'),
(919613,0,0,28,0,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli (manor) - stand up'),
(919613,0,0,1,25,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli (manor) - Hand over a coin'),
(919614,0,0,28,0,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli (manor) - stand up'),
(919614,0,0,1,92,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli (manor) - Eat a candy'),
(919615,0,0,28,0,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli (manor) - stand up'),
(919615,0,0,1,16,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli (manor) - Kneel'),
(919616,0,0,28,0,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli (manor) - stand up'),
(919616,0,0,1,17,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli (manor) - Clutch your crescent'),
(919617,0,0,28,0,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli (manor) - stand up'),
(919617,0,0,1,19,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli (manor) - Peek from hiding'),
(919618,0,0,28,0,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli (manor) - stand up'),
(919618,0,0,1,20,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli (manor) - Pray'),
(919619,0,0,28,0,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli (manor) - stand up'),
(919619,0,0,1,22,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli (manor) - Sit on the ground'),
(919620,0,0,28,0,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli (manor) - stand up'),
(919620,0,0,1,23,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli (manor) - Play with your plush'),
(919621,0,0,28,0,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli (manor) - stand up'),
(919621,0,0,1,66,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli (manor) - Twirl like a ballerina'),
(919622,0,0,28,0,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli (manor) - stand up'),
(919622,0,0,1,273,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli (manor) - Sit on a chair'),
(919623,0,0,28,0,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli (manor) - stand up'),
(919623,0,0,1,274,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli (manor) - Hold your lantern (night look)'),
(919640,0,0,23,17561,0,0,0,0,8,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli (manor) - day look'),
(919641,0,0,23,17562,0,0,0,0,8,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli (manor) - court look'),
(919642,0,0,23,17563,0,0,0,0,8,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli (manor) - sneak look'),
(919643,0,0,23,17564,0,0,0,0,8,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli (manor) - night look'),
(919650,0,0,28,0,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli (manor) - stand up for bed'),
(919650,0,0,3,0,0,0,0,0,0,0,0,0,0,0,-9135.75,-1128.18,77.71,0.0000,0,0,'Zelda: Neli (manor) - walk toward the bed'),
(919650,4200,0,3,0,0,0,0,0,0,0,0,0,0,0,-9138.45,-1127.65,77.71,4.7124,0,0,'Zelda: Neli (manor) - to the middle of its side'),
(919650,6000,0,3,0,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,4.7124,0,0,'Zelda: Neli (manor) - back to the bed'),
(919650,6400,0,28,3,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli (manor) - climb into bed and sleep'),
(919651,0,0,28,0,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli (manor) - wake up and climb out'),
(919651,3600,0,3,0,0,0,0,0,0,0,0,0,0,0,-9135.75,-1128.18,77.71,0.0000,0,0,'Zelda: Neli (manor) - round the foot of the bed'),
(919651,5000,0,3,0,0,0,0,0,0,1,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli (manor) - walk back to her spot'),
(919651,10500,0,3,0,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,1.5708,0,0,'Zelda: Neli (manor) - face the door again');
