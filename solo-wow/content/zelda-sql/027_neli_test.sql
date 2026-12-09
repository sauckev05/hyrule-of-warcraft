-- Zelda of Warcraft: Neli (Lady Nelisande Valemont), a testing NPC in the Stormwind Keep garden
-- (build_neli.py). Her gossip plays each of her animations, changes her outfit, and sends her to a
-- test bed to sleep. Her models are displays 17561-17564 (client patch-Z and the server's DBCs).
-- Applied by the server at startup; safe to apply again.
DELETE FROM `creature` WHERE `id` = 191500;
DELETE FROM `creature_template` WHERE `Entry` = 191500;
DELETE FROM `creature_model_info` WHERE `modelid` IN (17561, 17562, 17563, 17564);
DELETE FROM `gossip_menu` WHERE `entry` IN (64900, 64901, 64902, 64903);
DELETE FROM `gossip_menu_option` WHERE `menu_id` IN (64900, 64901, 64902, 64903);
DELETE FROM `npc_text` WHERE `ID` IN (909500, 909501, 909502, 909503);
DELETE FROM `dbscripts_on_gossip` WHERE `id` BETWEEN 919500 AND 919599;
DELETE FROM `gameobject` WHERE `id` = 191500;
DELETE FROM `gameobject_template` WHERE `entry` = 191500;

INSERT INTO `creature_model_info` (`modelid`,`bounding_radius`,`combat_reach`,`SpeedWalk`,`SpeedRun`,`gender`,`modelid_other_gender`) VALUES
(17561,0.25,1.0,1.0,1.14286,1,0),
(17562,0.25,1.0,1.0,1.14286,1,0),
(17563,0.25,1.0,1.0,1.14286,1,0),
(17564,0.25,1.0,1.0,1.14286,1,0);
INSERT INTO `creature_template` (`Entry`,`Name`,`SubName`,`MinLevel`,`MaxLevel`,`DisplayId1`,`DisplayIdProbability1`,`Faction`,`Scale`,`CreatureType`,`InhabitType`,`RegenerateStats`,`NpcFlags`,`UnitFlags`,`SpeedWalk`,`SpeedRun`,`UnitClass`,`Rank`,`HealthMultiplier`,`PowerMultiplier`,`DamageMultiplier`,`ArmorMultiplier`,`ExperienceMultiplier`,`MeleeBaseAttackTime`,`RangedBaseAttackTime`,`EquipmentTemplateId`,`GossipMenuId`,`AIName`,`ScriptName`) VALUES
(191500,'Neli','Animation Test',10,10,17561,100,35,1.0,7,3,3,1,768,1.0,1.14286,1,0,1.0,1.0,1.0,1.0,0,2000,2000,0,64900,'','');
INSERT INTO `creature` (`guid`,`id`,`map`,`spawnMask`,`position_x`,`position_y`,`position_z`,`orientation`,`spawntimesecsmin`,`spawntimesecsmax`,`spawndist`,`MovementType`) VALUES
(9109001,191500,0,1,-8402.00,458.00,123.76,3.80,30,30,0,0);
INSERT INTO `npc_text` (`ID`,`text0_0`,`text0_1`,`lang0`,`prob0`,`em0_0`,`em0_1`) VALUES
(909500,'Hi! I''m Neli. Do you want to see me practice? Pick something and I''ll show you!','Hi! I''m Neli. Do you want to see me practice? Pick something and I''ll show you!',0,1,0,1),
(909501,'Everyday things. Watch closely!','Everyday things. Watch closely!',0,1,0,1),
(909502,'My special ones. Some need a chair or a wall, so I brought my own.','My special ones. Some need a chair or a wall, so I brought my own.',0,1,0,1),
(909503,'Which dress should I wear? Mother says a lady always dresses for the occasion.','Which dress should I wear? Mother says a lady always dresses for the occasion.',0,1,0,1);
INSERT INTO `gossip_menu` (`entry`,`text_id`,`script_id`,`condition_id`) VALUES
(64900,909500,0,0),
(64901,909501,0,0),
(64902,909502,0,0),
(64903,909503,0,0);
INSERT INTO `gossip_menu_option` (`menu_id`,`id`,`option_icon`,`option_text`,`option_broadcast_text`,`option_id`,`npc_option_npcflag`,`action_menu_id`,`action_poi_id`,`action_script_id`,`box_coded`,`box_money`,`box_text`,`box_broadcast_text`,`condition_id`) VALUES
(64900,0,0,'Show me your everyday animations.',0,1,1,64901,0,0,0,0,'',0,0),
(64900,1,0,'Show me your special animations.',0,1,1,64902,0,0,0,0,'',0,0),
(64900,2,0,'Change your outfit.',0,1,1,64903,0,0,0,0,'',0,0),
(64900,3,0,'Time for bed, Neli.',0,1,1,-1,0,919550,0,0,'',0,0),
(64900,4,0,'Wake up, sleepyhead.',0,1,1,-1,0,919551,0,0,'',0,0),
(64901,0,0,'Talk',0,1,1,64901,0,919501,0,0,'',0,0),
(64901,1,0,'Bow your head',0,1,1,64901,0,919502,0,0,'',0,0),
(64901,2,0,'Wave',0,1,1,64901,0,919503,0,0,'',0,0),
(64901,3,0,'Curtsy',0,1,1,64901,0,919504,0,0,'',0,0),
(64901,4,0,'Laugh',0,1,1,64901,0,919505,0,0,'',0,0),
(64901,5,0,'Clap',0,1,1,64901,0,919506,0,0,'',0,0),
(64901,6,0,'Be shy',0,1,1,64901,0,919507,0,0,'',0,0),
(64901,7,0,'Gasp',0,1,1,64901,0,919508,0,0,'',0,0),
(64901,8,0,'Pout with arms crossed',0,1,1,64901,0,919509,0,0,'',0,0),
(64901,9,0,'Cry',0,1,1,64901,0,919510,0,0,'',0,0),
(64901,10,0,'Stomp angrily',0,1,1,64901,0,919511,0,0,'',0,0),
(64901,11,0,'Flinch, scared',0,1,1,64901,0,919512,0,0,'',0,0),
(64901,12,0,'Hand over a coin',0,1,1,64901,0,919513,0,0,'',0,0),
(64901,13,0,'Back.',0,1,1,64900,0,0,0,0,'',0,0),
(64902,0,0,'Eat a candy',0,1,1,64902,0,919514,0,0,'',0,0),
(64902,1,0,'Kneel',0,1,1,64902,0,919515,0,0,'',0,0),
(64902,2,0,'Clutch your crescent',0,1,1,64902,0,919516,0,0,'',0,0),
(64902,3,0,'Peek from hiding',0,1,1,64902,0,919517,0,0,'',0,0),
(64902,4,0,'Pray',0,1,1,64902,0,919518,0,0,'',0,0),
(64902,5,0,'Sit on the ground',0,1,1,64902,0,919519,0,0,'',0,0),
(64902,6,0,'Play with your plush',0,1,1,64902,0,919520,0,0,'',0,0),
(64902,7,0,'Twirl like a ballerina',0,1,1,64902,0,919521,0,0,'',0,0),
(64902,8,0,'Sit on a chair',0,1,1,64902,0,919522,0,0,'',0,0),
(64902,9,0,'Hold your lantern (night look)',0,1,1,64902,0,919523,0,0,'',0,0),
(64902,10,0,'Back.',0,1,1,64900,0,0,0,0,'',0,0),
(64903,0,0,'Wear your day dress',0,1,1,64903,0,919540,0,0,'',0,0),
(64903,1,0,'Wear your court look',0,1,1,64903,0,919541,0,0,'',0,0),
(64903,2,0,'Wear your sneaking look',0,1,1,64903,0,919542,0,0,'',0,0),
(64903,3,0,'Wear your night coat',0,1,1,64903,0,919543,0,0,'',0,0),
(64903,4,0,'Back.',0,1,1,64900,0,0,0,0,'',0,0);
INSERT INTO `dbscripts_on_gossip` (`id`,`delay`,`priority`,`command`,`datalong`,`datalong2`,`datalong3`,`buddy_entry`,`search_radius`,`data_flags`,`dataint`,`dataint2`,`dataint3`,`dataint4`,`datafloat`,`x`,`y`,`z`,`o`,`speed`,`condition_id`,`comments`) VALUES
(919501,0,0,28,0,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli - stand up'),
(919501,0,0,1,1,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli - Talk'),
(919502,0,0,28,0,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli - stand up'),
(919502,0,0,1,2,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli - Bow your head'),
(919503,0,0,28,0,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli - stand up'),
(919503,0,0,1,3,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli - Wave'),
(919504,0,0,28,0,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli - stand up'),
(919504,0,0,1,4,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli - Curtsy'),
(919505,0,0,28,0,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli - stand up'),
(919505,0,0,1,11,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli - Laugh'),
(919506,0,0,28,0,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli - stand up'),
(919506,0,0,1,21,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli - Clap'),
(919507,0,0,28,0,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli - stand up'),
(919507,0,0,1,24,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli - Be shy'),
(919508,0,0,28,0,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli - stand up'),
(919508,0,0,1,5,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli - Gasp'),
(919509,0,0,28,0,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli - stand up'),
(919509,0,0,1,6,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli - Pout with arms crossed'),
(919510,0,0,28,0,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli - stand up'),
(919510,0,0,1,18,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli - Cry'),
(919511,0,0,28,0,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli - stand up'),
(919511,0,0,1,14,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli - Stomp angrily'),
(919512,0,0,28,0,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli - stand up'),
(919512,0,0,1,15,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli - Flinch, scared'),
(919513,0,0,28,0,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli - stand up'),
(919513,0,0,1,25,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli - Hand over a coin'),
(919514,0,0,28,0,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli - stand up'),
(919514,0,0,1,92,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli - Eat a candy'),
(919515,0,0,28,0,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli - stand up'),
(919515,0,0,1,16,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli - Kneel'),
(919516,0,0,28,0,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli - stand up'),
(919516,0,0,1,17,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli - Clutch your crescent'),
(919517,0,0,28,0,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli - stand up'),
(919517,0,0,1,19,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli - Peek from hiding'),
(919518,0,0,28,0,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli - stand up'),
(919518,0,0,1,20,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli - Pray'),
(919519,0,0,28,0,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli - stand up'),
(919519,0,0,1,22,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli - Sit on the ground'),
(919520,0,0,28,0,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli - stand up'),
(919520,0,0,1,23,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli - Play with your plush'),
(919521,0,0,28,0,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli - stand up'),
(919521,0,0,1,66,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli - Twirl like a ballerina'),
(919522,0,0,28,0,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli - stand up'),
(919522,0,0,1,273,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli - Sit on a chair'),
(919523,0,0,28,0,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli - stand up'),
(919523,0,0,1,274,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli - Hold your lantern (night look)'),
(919540,0,0,23,17561,0,0,0,0,8,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli - day look'),
(919541,0,0,23,17562,0,0,0,0,8,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli - court look'),
(919542,0,0,23,17563,0,0,0,0,8,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli - sneak look'),
(919543,0,0,23,17564,0,0,0,0,8,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli - night look'),
(919550,0,0,28,0,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli - stand up for bed'),
(919550,0,0,3,0,0,0,0,0,0,0,0,0,0,0,-8404.93,468.73,123.76,4.7124,0,0,'Zelda: Neli - walk to the side of the bed'),
(919550,5500,0,3,0,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,4.7124,0,0,'Zelda: Neli - back to the bed'),
(919550,6000,0,28,3,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli - climb into bed and sleep'),
(919551,0,0,28,0,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli - wake up and climb out'),
(919551,3600,0,3,0,0,0,0,0,0,1,0,0,0,0,0.00,0.00,0.00,0.0000,0,0,'Zelda: Neli - walk back to her spot'),
(919551,9000,0,3,0,0,0,0,0,0,0,0,0,0,0,0.00,0.00,0.00,3.8000,0,0,'Zelda: Neli - face the garden again');
INSERT INTO `gameobject_template` (`entry`, `type`, `displayId`, `name`, `faction`, `flags`, `size`) VALUES (191500, 5, 3471, 'Neli''s Test Bed', 0, 0, 0.64);
INSERT INTO `gameobject` (`guid`, `id`, `map`, `spawnMask`, `position_x`, `position_y`, `position_z`, `orientation`, `rotation0`, `rotation1`, `rotation2`, `rotation3`, `spawntimesecsmin`, `spawntimesecsmax`) VALUES (5409001, 191500, 0, 1, -8405.00, 470.00, 123.76, 3.1416, 0, 0, 1.000000, 0.000000, 25, 25);
