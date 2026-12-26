-- Zelda of Warcraft: disarm and dagger mode, stage 1 (2026-12-21). Applied at each server start, so every
-- statement can run again.
-- A new warrior starts at level 1 with only a dagger, in dagger mode: Battle Stance no longer comes with the
-- character (the server also skips it when the Arms skill would teach it below level 5, ZeldaSkipSkillSpell) - it
-- comes by itself at level 5 (ZeldaDaggerUpdate), and only then can a weapon, shield or bow go on. Every warrior
-- knows Daggers.
-- (The start outfit's sword, axe, mace and shield are skipped in code, ZeldaSkipStartItem.)

DELETE FROM `playercreateinfo_spell` WHERE `class` = 1 AND `Spell` = 2457;
INSERT IGNORE INTO `playercreateinfo_spell` (`race`, `class`, `Spell`, `Note`)
    SELECT DISTINCT `race`, 1, 1180, 'Daggers' FROM `playercreateinfo` WHERE `class` = 1;
DELETE FROM `playercreateinfo_action` WHERE `class` = 1 AND `type` = 0 AND `action` = 2457;

-- the starting dagger: Worn Dagger, once per race (it goes to the bags; the first login puts it in the dagger slot)
DELETE FROM `playercreateinfo_item` WHERE `class` = 1 AND `itemid` = 2092;
INSERT INTO `playercreateinfo_item` (`race`, `class`, `itemid`, `amount`)
    SELECT DISTINCT `race`, 1, 2092, 1 FROM `playercreateinfo` WHERE `class` = 1;

-- Battle Stance is no longer a trainer's (first planned so, then learned by itself at level 5 - user, 2026-12-21):
-- the rows the first version added go
DELETE FROM `npc_trainer` WHERE `spell` = 2457 AND `entry` IN
    (SELECT `Entry` FROM `creature_template` WHERE `TrainerType` = 0 AND `TrainerClass` = 1);

-- Stage 3 (2026-12-25): a raid boss knocks the hero's weapon away; this is how it stands in the ground - Onyxia's Ancient
-- Heated Blade (179562, the Quel'Serrar quest) by look, but a plain object: nothing to click or loot, the hero takes
-- his weapon by touching it (ZeldaCommands.cpp, ZeldaRaidDisarmUpdate). A third bigger than hers, and the Zelda client
-- marks it with a glow, a ring, a pillar of light and an arrow while it can be taken (target/thrown_blade.rs).
DELETE FROM `gameobject_template` WHERE `entry` = 191520;
INSERT INTO `gameobject_template` (`entry`, `type`, `displayId`, `name`, `size`) VALUES (191520, 5, 4175, 'Your Weapon', 2.7);
