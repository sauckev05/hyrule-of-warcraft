-- Zelda of Warcraft: the card Blink (33, the mage tower's chest) out of Galahad's collection, so the chest can be opened again (user, 2026-12-31).
-- Applied once, at the next start of the server. It runs again only if this file is changed.
DELETE FROM `classiccharacters`.`zelda_card` WHERE `guid` = 1 AND `card` = 33;
UPDATE `classiccharacters`.`zelda_card_deck` SET `deck` = CONCAT('0', SUBSTRING(`deck`, 2)) WHERE `guid` = 1 AND `deck` LIKE '5%';
