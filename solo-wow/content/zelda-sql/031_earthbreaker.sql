-- Zelda of Warcraft: Earthbreaker's mound (Berserker Stance's charged attack, ZeldaCommands.cpp ZeldaEarthbreaker):
-- an invisible, harmless, unselectable body (the Invisible Stalker, display 11686, as Ouro's own Dirt Mound is),
-- summoned along the strip for 0.9 s each; each plays Ouro's Quake look (visual only), so the dirt bursts out of
-- the ground along the trail and fades from the back. Applied by the server at startup; safe to apply again.
DELETE FROM `creature_template` WHERE `Entry` = 190990;
INSERT INTO `creature_template` (`Entry`,`Name`,`SubName`,`MinLevel`,`MaxLevel`,`DisplayId1`,`DisplayIdProbability1`,`Faction`,`Scale`,`CreatureType`,`InhabitType`,`RegenerateStats`,`NpcFlags`,`UnitFlags`,`SpeedWalk`,`SpeedRun`,`UnitClass`,`Rank`,`HealthMultiplier`,`PowerMultiplier`,`DamageMultiplier`,`ArmorMultiplier`,`ExperienceMultiplier`,`MeleeBaseAttackTime`,`RangedBaseAttackTime`,`EquipmentTemplateId`,`GossipMenuId`,`AIName`,`ScriptName`) VALUES
(190990,'Earthbreaker Mound','',1,1,11686,100,35,1.0,10,3,0,0,33555202,1.0,1.0,1,0,1.0,1.0,0.0,1.0,0,2000,2000,0,0,'','');
