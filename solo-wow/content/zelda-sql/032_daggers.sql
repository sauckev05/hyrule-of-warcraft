-- Zelda of Warcraft: disarm and dagger mode, stage 1 (2026-12-21). Applied at each server start, so every
-- statement can run again.
-- A new warrior starts at level 1 with only a dagger, in dagger mode: Battle Stance no longer comes with the
-- character (the server also skips it when the Arms skill would teach it, ZeldaSkipSkillSpell) - the warrior
-- trainers teach it from level 5, and only then can a weapon, shield or bow go on. Every warrior knows Daggers.
-- (The start outfit's sword, axe, mace and shield are skipped in code, ZeldaSkipStartItem.)

DELETE FROM `playercreateinfo_spell` WHERE `class` = 1 AND `Spell` = 2457;
INSERT IGNORE INTO `playercreateinfo_spell` (`race`, `class`, `Spell`, `Note`)
    SELECT DISTINCT `race`, 1, 1180, 'Daggers' FROM `playercreateinfo` WHERE `class` = 1;
DELETE FROM `playercreateinfo_action` WHERE `class` = 1 AND `type` = 0 AND `action` = 2457;

-- the starting dagger: Worn Dagger, once per race (it goes to the bags; the first login puts it in the dagger slot)
DELETE FROM `playercreateinfo_item` WHERE `class` = 1 AND `itemid` = 2092;
INSERT INTO `playercreateinfo_item` (`race`, `class`, `itemid`, `amount`)
    SELECT DISTINCT `race`, 1, 2092, 1 FROM `playercreateinfo` WHERE `class` = 1;

-- Battle Stance at every warrior trainer, from level 5, for 1 silver
DELETE FROM `npc_trainer` WHERE `spell` = 2457 AND `entry` IN
    (SELECT `Entry` FROM `creature_template` WHERE `TrainerType` = 0 AND `TrainerClass` = 1);
INSERT INTO `npc_trainer` (`entry`, `spell`, `spellcost`, `reqskill`, `reqskillvalue`, `reqlevel`)
    SELECT `Entry`, 2457, 100, 0, 0, 5 FROM `creature_template` WHERE `TrainerType` = 0 AND `TrainerClass` = 1;
