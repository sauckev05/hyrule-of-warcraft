-- Zelda of Warcraft: step 1 rules (build_rules.py). Applied by the server at startup; safe to apply again.
-- Zul'Gurub opens after the whole Battlegear of Heroism quest line
DELETE FROM `conditions` WHERE `condition_entry` BETWEEN 900020 AND 900034;
INSERT INTO `conditions` (`condition_entry`,`type`,`value1`,`value2`,`value3`,`value4`,`flags`,`comments`) VALUES
(900020,8,8912,0,0,0,0,'Zelda: rewarded 8912, An Earnest Proposition (Bracers of Heroism) (Alliance)'),
(900021,8,8920,0,0,0,0,'Zelda: rewarded 8920, An Earnest Proposition (Bracers of Heroism) (Horde)'),
(900022,-2,900020,900021,0,0,0,'Zelda: An Earnest Proposition (Bracers of Heroism), either faction'),
(900023,8,8937,0,0,0,0,'Zelda: rewarded 8937, Just Compensation (Belt and Gauntlets of Heroism) (Alliance)'),
(900024,8,8944,0,0,0,0,'Zelda: rewarded 8944, Just Compensation (Belt and Gauntlets of Heroism) (Horde)'),
(900025,-2,900023,900024,0,0,0,'Zelda: Just Compensation (Belt and Gauntlets of Heroism), either faction'),
(900026,8,8959,0,0,0,0,'Zelda: rewarded 8959, Anthion\'s Parting Words (Boots, Legplates and Spaulders of Heroism) (Alliance)'),
(900027,8,9022,0,0,0,0,'Zelda: rewarded 9022, Anthion\'s Parting Words (Boots, Legplates and Spaulders of Heroism) (Horde)'),
(900028,-2,900026,900027,0,0,0,'Zelda: Anthion\'s Parting Words (Boots, Legplates and Spaulders of Heroism), either faction'),
(900029,8,9006,0,0,0,0,'Zelda: rewarded 9006, Saving the Best for Last (Helm and Breastplate of Heroism) (Alliance)'),
(900030,8,9013,0,0,0,0,'Zelda: rewarded 9013, Saving the Best for Last (Helm and Breastplate of Heroism) (Horde)'),
(900031,-2,900029,900030,0,0,0,'Zelda: Saving the Best for Last (Helm and Breastplate of Heroism), either faction'),
(900032,-1,900022,900025,0,0,0,'Zelda: T0.5 bracers, belt and gauntlets'),
(900033,-1,900028,900031,0,0,0,'Zelda: T0.5 boots, legplates, spaulders, helm and breastplate'),
(900034,-1,900032,900033,0,0,0,'Zelda: the whole T0.5 quest line (Zul\'Gurub attunement)');
UPDATE `areatrigger_teleport` SET `condition_id` = 900034, `status_failed_text` = 'Zul\'Gurub stays closed until you have finished the Battlegear of Heroism quest line.' WHERE `id` = 3928;

-- one-handers that need a shield in the off hand
CREATE TABLE IF NOT EXISTS `zelda_shield_bound` (
  `entry` mediumint(8) unsigned NOT NULL,
  `comment` varchar(100) NOT NULL DEFAULT '',
  PRIMARY KEY (`entry`)
) ENGINE=MyISAM DEFAULT CHARSET=utf8 COMMENT='Zelda of Warcraft: weapons that need a shield';
DELETE FROM `zelda_shield_bound`;
INSERT INTO `zelda_shield_bound` (`entry`,`comment`) VALUES
(18348,'Quel\'Serrar'),
(11902,'Unfinished Sword of Mastery'),
(191001,'Sword of Mastery'),
(19019,'Thunderfury, Blessed Blade of the Windseeker');
UPDATE `item_template` SET `description` = TRIM(CONCAT('Requires a shield. ', REPLACE(REPLACE(`description`, 'Requires a shield. ', ''), 'Requires a shield.', ''))) WHERE `entry` IN (18348, 11902, 191001, 19019);
