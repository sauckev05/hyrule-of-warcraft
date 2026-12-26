-- Zelda of Warcraft: one armor type (build_armor_type.py). Mail and plate are one, subclass 3, which the client
-- names Armor; the armor comes from the item level, the slot and the quality alone. After every file that adds
-- items; the server runs it again when one of them changed.
-- the values before it, kept once (to go back: UPDATE item_template i JOIN zelda_armor_before b USING (entry)
-- SET i.armor = b.armor, i.subclass = b.subclass, and take this file away)
CREATE TABLE IF NOT EXISTS `zelda_armor_before` (PRIMARY KEY (`entry`)) AS
    SELECT `entry`, `armor`, `subclass` FROM `item_template` WHERE `class` = 4 AND `subclass` IN (3, 4);

UPDATE `item_template` SET `armor` = ROUND((CASE WHEN `ItemLevel` <= 1 THEN 45 WHEN `ItemLevel` <= 5 THEN 45 + 37 * (`ItemLevel` - 1) / 4 WHEN `ItemLevel` <= 10 THEN 82 + 40 * (`ItemLevel` - 5) / 5 WHEN `ItemLevel` <= 15 THEN 122 + 28 * (`ItemLevel` - 10) / 5 WHEN `ItemLevel` <= 25 THEN 150 + 45 * (`ItemLevel` - 15) / 10 WHEN `ItemLevel` <= 35 THEN 195 + 100 * (`ItemLevel` - 25) / 10 WHEN `ItemLevel` <= 45 THEN 295 + 122 * (`ItemLevel` - 35) / 10 WHEN `ItemLevel` <= 55 THEN 417 + 128 * (`ItemLevel` - 45) / 10 WHEN `ItemLevel` <= 65 THEN 545 + 141 * (`ItemLevel` - 55) / 10 WHEN `ItemLevel` <= 100 THEN 686 + 315 * (`ItemLevel` - 65) / 35 ELSE 1001 END) * (CASE `InventoryType` WHEN 1 THEN 0.8125 WHEN 3 THEN 0.75 WHEN 5 THEN 1.0 WHEN 6 THEN 0.5625 WHEN 7 THEN 0.875 WHEN 8 THEN 0.6875 WHEN 9 THEN 0.4375 WHEN 10 THEN 0.625 WHEN 20 THEN 1.0 END) * (CASE `Quality` WHEN 0 THEN 0.85 WHEN 1 THEN 0.93 WHEN 2 THEN 1.0 WHEN 3 THEN 1.12 WHEN 4 THEN 1.19 WHEN 5 THEN 1.25 ELSE 1 END))
 WHERE `class` = 4 AND `subclass` IN (3, 4) AND `InventoryType` IN (1, 3, 5, 6, 7, 8, 9, 10, 20);

-- pieces that carry extra armor keep their share of it
UPDATE `item_template` SET `armor` = ROUND(`armor` * 1.08) WHERE `entry` IN (190731) AND `class` = 4 AND `subclass` IN (3, 4) AND `InventoryType` IN (1, 3, 5, 6, 7, 8, 9, 10, 20);
UPDATE `item_template` SET `armor` = ROUND(`armor` * 1.09) WHERE `entry` IN (18718, 19693) AND `class` = 4 AND `subclass` IN (3, 4) AND `InventoryType` IN (1, 3, 5, 6, 7, 8, 9, 10, 20);
UPDATE `item_template` SET `armor` = ROUND(`armor` * 1.10) WHERE `entry` IN (1717, 3844, 4815, 6459, 6460, 7688, 7963, 9409, 11606, 12641, 15141, 16574, 19509, 20056, 20476, 20477, 20478, 22410, 190703, 190713, 190715) AND `class` = 4 AND `subclass` IN (3, 4) AND `InventoryType` IN (1, 3, 5, 6, 7, 8, 9, 10, 20);
UPDATE `item_template` SET `armor` = ROUND(`armor` * 1.12) WHERE `entry` IN (19822) AND `class` = 4 AND `subclass` IN (3, 4) AND `InventoryType` IN (1, 3, 5, 6, 7, 8, 9, 10, 20);
UPDATE `item_template` SET `armor` = ROUND(`armor` * 1.13) WHERE `entry` IN (20039, 20710) AND `class` = 4 AND `subclass` IN (3, 4) AND `InventoryType` IN (1, 3, 5, 6, 7, 8, 9, 10, 20);
UPDATE `item_template` SET `armor` = ROUND(`armor` * 1.14) WHERE `entry` IN (6731, 20184, 21706) AND `class` = 4 AND `subclass` IN (3, 4) AND `InventoryType` IN (1, 3, 5, 6, 7, 8, 9, 10, 20);
UPDATE `item_template` SET `armor` = ROUND(`armor` * 1.19) WHERE `entry` IN (12557, 21503) AND `class` = 4 AND `subclass` IN (3, 4) AND `InventoryType` IN (1, 3, 5, 6, 7, 8, 9, 10, 20);
UPDATE `item_template` SET `armor` = ROUND(`armor` * 1.20) WHERE `entry` IN (7922, 7930, 18503) AND `class` = 4 AND `subclass` IN (3, 4) AND `InventoryType` IN (1, 3, 5, 6, 7, 8, 9, 10, 20);
UPDATE `item_template` SET `armor` = ROUND(`armor` * 1.21) WHERE `entry` IN (6742) AND `class` = 4 AND `subclass` IN (3, 4) AND `InventoryType` IN (1, 3, 5, 6, 7, 8, 9, 10, 20);
UPDATE `item_template` SET `armor` = ROUND(`armor` * 1.22) WHERE `entry` IN (7933, 18521, 19694) AND `class` = 4 AND `subclass` IN (3, 4) AND `InventoryType` IN (1, 3, 5, 6, 7, 8, 9, 10, 20);
UPDATE `item_template` SET `armor` = ROUND(`armor` * 1.23) WHERE `entry` IN (8198, 12610, 12633, 15413, 18690, 18861) AND `class` = 4 AND `subclass` IN (3, 4) AND `InventoryType` IN (1, 3, 5, 6, 7, 8, 9, 10, 20);
UPDATE `item_template` SET `armor` = ROUND(`armor` * 1.24) WHERE `entry` IN (11605) AND `class` = 4 AND `subclass` IN (3, 4) AND `InventoryType` IN (1, 3, 5, 6, 7, 8, 9, 10, 20);
UPDATE `item_template` SET `armor` = ROUND(`armor` * 1.25) WHERE `entry` IN (9625, 12613, 19148) AND `class` = 4 AND `subclass` IN (3, 4) AND `InventoryType` IN (1, 3, 5, 6, 7, 8, 9, 10, 20);
UPDATE `item_template` SET `armor` = ROUND(`armor` * 1.26) WHERE `entry` IN (12611) AND `class` = 4 AND `subclass` IN (3, 4) AND `InventoryType` IN (1, 3, 5, 6, 7, 8, 9, 10, 20);
UPDATE `item_template` SET `armor` = ROUND(`armor` * 1.27) WHERE `entry` IN (7934) AND `class` = 4 AND `subclass` IN (3, 4) AND `InventoryType` IN (1, 3, 5, 6, 7, 8, 9, 10, 20);
UPDATE `item_template` SET `armor` = ROUND(`armor` * 1.28) WHERE `entry` IN (190836) AND `class` = 4 AND `subclass` IN (3, 4) AND `InventoryType` IN (1, 3, 5, 6, 7, 8, 9, 10, 20);
UPDATE `item_template` SET `armor` = ROUND(`armor` * 1.29) WHERE `entry` IN (12614) AND `class` = 4 AND `subclass` IN (3, 4) AND `InventoryType` IN (1, 3, 5, 6, 7, 8, 9, 10, 20);
UPDATE `item_template` SET `armor` = ROUND(`armor` * 1.30) WHERE `entry` IN (17013) AND `class` = 4 AND `subclass` IN (3, 4) AND `InventoryType` IN (1, 3, 5, 6, 7, 8, 9, 10, 20);
UPDATE `item_template` SET `armor` = ROUND(`armor` * 1.32) WHERE `entry` IN (11604, 12612, 17014) AND `class` = 4 AND `subclass` IN (3, 4) AND `InventoryType` IN (1, 3, 5, 6, 7, 8, 9, 10, 20);
UPDATE `item_template` SET `armor` = ROUND(`armor` * 1.35) WHERE `entry` IN (6907, 18383) AND `class` = 4 AND `subclass` IN (3, 4) AND `InventoryType` IN (1, 3, 5, 6, 7, 8, 9, 10, 20);
UPDATE `item_template` SET `armor` = ROUND(`armor` * 1.37) WHERE `entry` IN (190832) AND `class` = 4 AND `subclass` IN (3, 4) AND `InventoryType` IN (1, 3, 5, 6, 7, 8, 9, 10, 20);
UPDATE `item_template` SET `armor` = ROUND(`armor` * 1.40) WHERE `entry` IN (7921, 13502) AND `class` = 4 AND `subclass` IN (3, 4) AND `InventoryType` IN (1, 3, 5, 6, 7, 8, 9, 10, 20);
UPDATE `item_template` SET `armor` = ROUND(`armor` * 1.42) WHERE `entry` IN (11927) AND `class` = 4 AND `subclass` IN (3, 4) AND `InventoryType` IN (1, 3, 5, 6, 7, 8, 9, 10, 20);
UPDATE `item_template` SET `armor` = ROUND(`armor` * 1.43) WHERE `entry` IN (7919) AND `class` = 4 AND `subclass` IN (3, 4) AND `InventoryType` IN (1, 3, 5, 6, 7, 8, 9, 10, 20);
UPDATE `item_template` SET `armor` = ROUND(`armor` * 1.44) WHERE `entry` IN (13955) AND `class` = 4 AND `subclass` IN (3, 4) AND `InventoryType` IN (1, 3, 5, 6, 7, 8, 9, 10, 20);
UPDATE `item_template` SET `armor` = ROUND(`armor` * 1.49) WHERE `entry` IN (11703) AND `class` = 4 AND `subclass` IN (3, 4) AND `InventoryType` IN (1, 3, 5, 6, 7, 8, 9, 10, 20);
UPDATE `item_template` SET `armor` = ROUND(`armor` * 1.51) WHERE `entry` IN (17734, 18351) AND `class` = 4 AND `subclass` IN (3, 4) AND `InventoryType` IN (1, 3, 5, 6, 7, 8, 9, 10, 20);
UPDATE `item_template` SET `armor` = ROUND(`armor` * 1.61) WHERE `entry` IN (18712) AND `class` = 4 AND `subclass` IN (3, 4) AND `InventoryType` IN (1, 3, 5, 6, 7, 8, 9, 10, 20);

UPDATE `item_template` SET `subclass` = 3 WHERE `class` = 4 AND `subclass` = 4;

-- no Plate Mail to learn at level 40 any more
DELETE FROM `npc_trainer` WHERE `spell` = 7109;
DELETE FROM `npc_trainer_template` WHERE `spell` = 7109;
-- a new warrior no longer starts with Leather (cloaks still need Cloth, which the client names Cloaks)
DELETE FROM `playercreateinfo_spell` WHERE `class` = 1 AND `Spell` = 9077;
UPDATE `playercreateinfo_skills` SET `classMask` = `classMask` & ~1 WHERE `skill` = 414 AND `classMask` & 1;
