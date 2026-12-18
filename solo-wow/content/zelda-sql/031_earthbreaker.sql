-- Zelda of Warcraft: Earthbreaker's mound (Berserker Stance's charged attack, ZeldaCommands.cpp ZeldaEarthbreaker):
-- a harmless, unselectable creature wearing Ouro's Dirt Mound's look (entry 15712, AQ40), summoned along the strip
-- for 0.7 s each so the trail fades from the back. Applied by the server at startup; safe to apply again.
DELETE FROM `creature_template` WHERE `Entry` = 190990;
INSERT INTO `creature_template` (`Entry`,`Name`,`SubName`,`MinLevel`,`MaxLevel`,`DisplayId1`,`DisplayIdProbability1`,`Faction`,`Scale`,`CreatureType`,`InhabitType`,`RegenerateStats`,`NpcFlags`,`UnitFlags`,`SpeedWalk`,`SpeedRun`,`UnitClass`,`Rank`,`HealthMultiplier`,`PowerMultiplier`,`DamageMultiplier`,`ArmorMultiplier`,`ExperienceMultiplier`,`MeleeBaseAttackTime`,`RangedBaseAttackTime`,`EquipmentTemplateId`,`GossipMenuId`,`AIName`,`ScriptName`)
SELECT 190990,'Earthbreaker Mound','',1,1,`DisplayId1`,100,35,0.7,10,3,0,0,33555202,1.0,1.0,1,0,1.0,1.0,0.0,1.0,0,2000,2000,0,0,'',''
FROM `creature_template` WHERE `Entry` = 15712;
