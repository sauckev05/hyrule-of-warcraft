"""Zelda of Warcraft: the Sword of Mastery.

Linken's Sword of Mastery (the reward of Linken's quests, item 11902) becomes the epic *Unfinished
Sword of Mastery*: Quel'Serrar's blade with a blue glow instead of its green one. Like Jang'thraze
and Sang'thraze becoming Sul'thraze, using it while carrying Quel'Serrar forges the two into the
legendary *Sword of Mastery* (191001): the look of the Grand Marshal's Longsword, 138-207 damage at
2.90 speed, +25 to every stat, 2% hit and 2% critical strike with melee attacks and spells (heals
included), a holy strike that burns the enemy for 150-300 and heals the wielder as much, and about
a 15% chance per swing of two extra attacks.

Writes
  - zelda-sql/006_mastery.sql: the spells (spell_template) and the two swords (item_template)
  - patch-Z.MPQ (when given the client's ItemDisplayInfo.dbc and Spell.dbc): the blue-glow look
    and the new spells' names and tooltips, for the client's Data folder (both clients load it)

The client patch also clears the target aura state of Execute, so the client lets it be pressed on
any target; the server still asks for the target under 20% health, or full rage (Zelda.FullRageExecute).

usage: build_mastery.py [<ItemDisplayInfo.dbc> <Spell.dbc> <output patch-Z.MPQ> [<shard icon .blp>]]
  (the shard icon is Interface\\Icons\\INV_Enchant_ShardGlimmeringLarge.blp from interface.MPQ)
  (the two .dbc files may come from the client's MPQs or from an existing patch-Z.MPQ)
"""

import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))

UNFINISHED = 11902          # Linken's Sword of Mastery
QUEL_SERRAR = 18348
MASTERY = 191001            # the Sword of Mastery
GRAND_MARSHAL_LONGSWORD = 12584

QUEL_SERRAR_LOOK = 30994    # Quel'Serrar's ItemDisplayInfo
UNFINISHED_LOOK = 60101     # the same with a blue glow
BLUE_GLOW = 42              # ItemVisuals: the blue glow of Azuresong Mageblade and Glacial Blade
MASTERY_LOOK = 31966        # Grand Marshal's Longsword

STR, AGI, STA, INT, SPI = 4, 3, 7, 5, 6
# the Scarlet Warhorse (Cold Words in the Downs' reward, story.py): the paladin warhorse in the level 40
# set's crimson and gold (scarlet_horse.py), a 150% mount
SCARLET_HORSE_LOOK = 17549          # CreatureDisplayInfo, after the stock 17548
SCARLET_HORSE_TEXTURE = 'ZeldaScarletWarHorse'
SCARLET_HORSE_NPC = 191160          # the ridden creature, from Riding Horse (Warhorse) 9158
SCARLET_HORSE_SPELL = 40019
SCARLET_HORSE_ITEM = 191161         # the reins, from the Black War Steed Bridle 18241
# the Darkmoon dreadsteed, the card championship's prize (build_dreadsteed.py makes the model, its rows and the reins)
STEED_SPELL, STEED_NPC = 40076, 190730
WARHORSE_LOOK, WARHORSE_NPC, WARHORSE_SPELL, WAR_STEED_BRIDLE = 8469, 9158, 13819, 18241
# the Vanquisher's Sword's smite: Holy Smite (13519) for 50, with only its impact on the enemy - a
# SpellVisual of its own without Holy Smite's precast and cast kits, so the hero plays no cast
VANQUISHER_SMITE = 40020
HOLY_SMITE, HOLY_SMITE_VISUAL = 13519, 128
SMITE_IMPACT_VISUAL = 7892          # SpellVisual, after the stock 7891
# Navi's Light: the priest's Resurrection visual (41) with only its impact, so the hero is raised in
# the light as if by a priest instead of playing a cast while lying dead
RESURRECTION_VISUAL, REVIVED_VISUAL = 41, 7893
# SpellVisuals of our own: {new id: the stock visual it is, without its precast and cast kits}
# the plunge (ZeldaCommands.cpp, ZeldaPlungeLand): Thunder Clap's strike on each enemy hit, without its cast
THUNDER_CLAP, THUNDER_CLAP_VISUAL, PLUNGE_HIT_VISUAL = 6343, 145, 7895
# The Flurry Rush's swirl (7902): Sweeping Strikes' visual (211) with only its impact kit 353, InnerFire_Base's
# swirl round the feet and its sound, played on the hero at every Flurry press (no holy hands, no cast anim)
SWEEPING_STRIKES_VISUAL, FLURRY_SWEEP_VISUAL = 211, 7902
IMPACT_ONLY_VISUALS = {SMITE_IMPACT_VISUAL: HOLY_SMITE_VISUAL, REVIVED_VISUAL: RESURRECTION_VISUAL,
                       FLURRY_SWEEP_VISUAL: SWEEPING_STRIKES_VISUAL,
                       7894: 4599,          # Berserker's Fury (FURY_VISUAL: DEATH_WISH_VISUAL)
                       PLUNGE_HIT_VISUAL: THUNDER_CLAP_VISUAL}
# SpellVisuals of our own with only a cast kit: {new id: (stock visual, cast kit)}. The plunge's ground:
# War Stomp's visual (2355), whose 1.12.1 cast kit 356 stomps (DragonStomp) with lightning in the hands,
# given kit 659 instead - Thunder Clap's ring at the feet and its thunder, and no animation - without
# the stun swirl
WAR_STOMP_VISUAL, PLUNGE_GROUND_VISUAL, RING_ONLY_KIT = 2355, 7896, 659
CAST_ONLY_VISUALS = {PLUNGE_GROUND_VISUAL: (WAR_STOMP_VISUAL, RING_ONLY_KIT)}
# SpellVisuals of our own with only a state kit (the aura's look while it lasts): {new id: stock visual}. The
# untouchable moment's see-through body: kit 3450 (alpha 0.5, no sound), from visual 6339 without its impact
UNTOUCHABLE_VISUAL, SEE_THROUGH_SOURCE = 7897, 6339
# The fair heavy blow's wind-up glow (7901): Bloodlust's visual (6682) with only its state kit 108, the red
# BloodLust_State_Hand glow on both hands - additive, so it shows on any outfit
BLOODLUST_VISUAL, WINDUP_GLOW_VISUAL = 6682, 7901
# The enemy guard's looks: a normal enemy's guard (7903) Shield Wall's (visual 345: its impact kit 158,
# DefensiveStance_Impact_Chest and its sound, worn as the guard's state kit; the user's pick over Power Word:
# Shield's bubble, visual 784); an elite's or boss's counter guard wears the same Shield Wall look since
# 2026-12-19 (user); 7904, Recklessness' glow (visual 236, state kit 825 Recklessness_Impact_Chest), its look
# before, stays in SpellVisual.dbc unused
SHIELD_WALL_VISUAL, SHIELD_WALL_IMPACT_KIT = 345, 158
GUARD_VISUAL, RECKLESSNESS_VISUAL, COUNTER_GUARD_VISUAL = 7903, 236, 7904
# The Flurry Rush's lasting swirl round the hero (7905): Adrenaline Rush's state kit 3854
# (adrenalinerush_cast_base, a swirl at the feet), as Sweeping Strikes' own swirl is too faint to see
ADRENALINE_RUSH_VISUAL, FLURRY_SWIRL_VISUAL = 3260, 7905
STATE_ONLY_VISUALS = {UNTOUCHABLE_VISUAL: SEE_THROUGH_SOURCE, WINDUP_GLOW_VISUAL: BLOODLUST_VISUAL,
                      COUNTER_GUARD_VISUAL: RECKLESSNESS_VISUAL,
                      FLURRY_SWIRL_VISUAL: ADRENALINE_RUSH_VISUAL}
# SpellVisuals built from stock kits: {new id: (stock visual, [precast, cast, impact, state, statedone, channel])}.
# The jump attack's hit (7898): Concussion Blow's impact kit 1666 (Slam_Impact_Chest, the enemy's flinch, a
# metal crit clang). Its landing (7899), played on the hero with the hero among its hits: kit 1066 as the cast
# (Charge's DustCloud_Land at the feet, nothing else) and kit 1284 as the impact (only shake group 3, Thunder
# Clap's one 0.4 s, 2-inch bump)
KIT_VISUALS = {7898: (2719, [0, 0, 1666, 0, 0, 0]), 7899: (2719, [0, 1066, 1284, 0, 0, 0]),
               # the fair-fight heavy blow's wind-up (7900): kit 324 as its precast, Heroic Strike's cast kit,
               # only the Special1H swing (anim 57) and nothing else; the Zelda client holds it drawn back
               7900: (2719, [324, 0, 0, 0, 0, 0]),
               # the normal enemy's guard (7903): Shield Wall's look as its state kit
               GUARD_VISUAL: (SHIELD_WALL_VISUAL, [0, 0, 0, SHIELD_WALL_IMPACT_KIT, 0, 0]),
               # the heroes' ghosts (zelda_ghosts.cpp): Uther's hands shine (kit 140, no pose, no sound); the whirl is
               # Herod's (visual 6664's state kit 370, Whirlwind 126 all the while); the prayer Lay on Hands' ready
               # pose with light in the hands (kit 184), held through a 4 s cast
               7908: (2719, [0, 0, 0, 140, 0, 0]), 7909: (2719, [0, 0, 0, 370, 0, 0]), 7910: (2719, [184, 0, 0, 0, 0, 0]),
               7911: (886, [0, 0, 0, 5402, 0, 0])}
# SpellVisualKits of our own: {new id: (stock kit, {field: value})}. 5401 is one bare turn of the Whirlwind (126), pushed again and
# again while Grom whirls; 5402 the game's Ghost Visual (989: pale blue, mist at the feet), a little less see-through
# 5403 the bow (66) and 5404 the battle roar (55)
KITS = {5401: (86, {2: 126}), 5402: (989, {}), 5403: (86, {2: 66}), 5404: (86, {2: 55})}
GHOST_ALPHA = 0.65
# The shadow arrow (40074, visual 7906) and shadow knife (40075, visual 7907) archers and throwers wind up instead of the
# shadow ball (user, 2026-12-24): Shadow Shot's visual (3222: no kits, so the client draws the shooter's own bow, gun or
# throw), the shadow ball's burst on the hero (kit 219) and our own missiles - SpellVisualEffectName 2603 and 2604, built
# by solo-wow/tools/shadow_shots.py. {new id: (stock visual, impact kit, missile effect name)}
SHADOW_ARROW, SHADOW_KNIFE, SHADOW_ARROW_VISUAL, SHADOW_KNIFE_VISUAL = 40074, 40075, 7906, 7907
MISSILE_VISUALS = {SHADOW_ARROW_VISUAL: (3222, 219, 2603), SHADOW_KNIFE_VISUAL: (3222, 219, 2604)}
# Reforged in the Black Anvil (story.py): using the anvil starts a 30-second blacksmithing cast - Copper
# Bracers' hammering at the anvil (SpellVisual 395), without its hammer, anvil, bars or bracers - and
# its end completes the quest (ZeldaCommands.cpp, ZeldaGameObjectUse / ZeldaSpellFinished)
REFORGING = 40021
COPPER_BRACERS = 2663
CAST_30_SECONDS = 9                 # SpellCastTimes
# the Mirror Shield (Navi's quests, story.py): the High Warlord's Shield Wall blue and gold (mirror_shield.py,
# its own ItemDisplayInfo), epic, with the spells below; the core does the last stand and the reflection
MIRROR_SHIELD = 191180
HIGH_WARLORDS_SHIELD_WALL = 18826
SHIELD_WALL_LOOK = 31746            # ItemDisplayInfo of the Shield Wall
MIRROR_SHIELD_LOOK = 60300
MIRROR_SHIELD_TEXTURE = 'Shield_ZeldaMirror'
MIRROR_WARD, MIRROR_LAST_STAND, MIRROR_REFLECTION, PLACE_MIRROR_PLATE = 40022, 40023, 40024, 40025
BERSERKER_FURY = 40026
BERSERK_FURY = 40061                # Earthbreaker's buff: +50% critical strike damage
RITE_OF_SULTHRAZE = 40027
# the warrior talents' new effects (ZeldaCommands.cpp, "talents")
BLEEDING_EDGE_BLEED, DUAL_WIELD_ENRAGE, SHIELD_FURY, SHIELD_CLEAVE = 40028, 40029, 40030, 40031
REND_TOP_RANK, ENRAGE_RANK1, SHIELD_BLOCK, CLEAVE_VISUAL = 11574, 12880, 2565, 219
DURATION_30_SEC = 9
BLEEDING_EDGE = (12286, 12658, 12659)                       # was Improved Rend
DEEP_WOUNDS = (12834, 12849, 12867)
TWO_HANDED_SPEC = (12163, 12711, 12712, 12713, 12714)
WARRIOR_DUAL_WIELD = (23584, 23585, 23586, 23587, 23588)
ONE_HANDED_SPEC = (16538, 16539, 16540, 16541, 16542)
CALL_OF_SULTHRAZE = 11654         # Jang'thraze's own combining spell
CAST_10_SECONDS = 7
DEATH_WISH = 12328
DURATION_10_SEC = 1                 # SpellDuration.dbc
# Berserker's Fury lasts 20 sec (SpellDuration 18), and its look is Death Wish's (SpellVisual 4599) without
# the cast kit: no casting pose when a stack is gained, only the glow while it lasts
FURY_DURATION = 18
DEATH_WISH_VISUAL, FURY_VISUAL = 4599, 7894
ARENA_WARD = 23506                  # the Arena Grand Master's Aura of Protection
PLACE_UNFIRED_BLADE = 22905         # Quel'Serrar's
BLOCK_VALUE_30, BLOCK_CHANCE_5, DEFENSE_10 = 23562, 21482, 13390
EXTRA_ATTACKS = 15494       # Ironfoe's Fury of Forgewright: 2 extra attacks on the next swing

# custom spells: (id, cloned from, name, tooltip text, changes)
#   changes: {spell_template column: value}, and copy_effect1_to_2 to add a second aura like the first
SPELLS = [
    (40001, 11654, 'Forge the Sword of Mastery',
     "Combines the Unfinished Sword of Mastery and Quel'Serrar to forge the legendary Sword of Mastery.",
     dict(EffectItemType1=MASTERY, Reagent1=0, ReagentCount1=0, Reagent2=QUEL_SERRAR, ReagentCount2=1)),
    (40002, 25912, 'Light of Mastery',
     'Burns the enemy with holy light for 150 to 300 Holy damage and heals you for 150 to 300.',
     dict(EffectBasePoints1=149, EffectDieSides1=151, EffectBaseDice1=1)),
    (40003, 25914, 'Light of Mastery', '', dict(EffectBasePoints1=149, EffectDieSides1=151, EffectBaseDice1=1)),
    (40004, 15465, 'Mastery of the Blade', 'Improves your chance to hit with melee attacks and spells by 2%.',
     dict(copy_effect1_to_2=True, EffectApplyAuraName2=55)),
    (40005, 7598, 'Mastery of the Blade',
     'Improves your chance to get a critical strike with melee attacks, spells and heals by 2%.',
     dict(copy_effect1_to_2=True, EffectApplyAuraName2=57)),
    (40006, 25912, 'Light of Linken',
     'Burns the enemy with holy light for 75 to 150 Holy damage and heals you for 75 to 150.',
     dict(EffectBasePoints1=74, EffectDieSides1=76, EffectBaseDice1=1)),
    (40007, 25914, 'Light of Linken', '', dict(EffectBasePoints1=74, EffectDieSides1=76, EffectBaseDice1=1)),
    # Berserker Stance's charged attack (ZeldaCommands.cpp, ZeldaLeapingStrike): a plain melee-class
    # physical strike whose damage the server sets (the attack power); it crits like melee
    (40008, 2816, 'Earthbreaker',
     'Charge for 3 sec, then drop to one knee and smash your two-hander into the ground: a rumbling mound runs 16 '
     'yards ahead of you, striking every enemy in its path for three times your attack power, and your critical '
     'strikes deal 50% more damage for 10 sec. Takes a full rage bar.', {}),
    # Navi's revive (ZeldaCommands.cpp, ZeldaNaviResurrection): a soulstone-style self resurrection that
    # brings you back with 10% of your health and mana, in a priest's resurrection light
    (40009, 3026, "Navi's Light", "Navi's light brings you back to life with 10% of your health and mana.",
     dict(EffectBasePoints1=9, SpellVisual=REVIVED_VISUAL, SpellIconID=121)),
    # a mana potion's mana as an absorb shield (ZeldaManaPotionShield); the core sets the amount
    (40010, 23506, 'Potion Shield', 'Absorbs $s1 damage.  Lasts $d.', dict(tooltip='Absorbs $s1 damage.')),
    # the enemies' telegraphed attacks (ZeldaEnemyMechanics): a two-second windup whose dummy effect
    # the core resolves - blocked, parried, dodged or landing for a share of the hero's health
    (40011, 1464, 'Heavy Blow', 'A slow, crushing blow. Raise your shield, parry, or roll away!',
     dict(CastingTimeIndex=5, Effect1=3, EffectBasePoints1=0, EffectImplicitTargetA1=6, DmgClass=0, ManaCost=0,
          PowerType=0, InterruptFlags=0, EquippedItemClass=-1, SpellFamilyName=0, SpellFamilyFlags=0,
          Attributes=16, AttributesEx=0, AttributesEx3=0)),
    # step 4's heavy blow (ZeldaCommands.cpp, FAIR_HEAVY_BLOW, on Zelda.FairFightEntries - Van Cleef first): the
    # same blow on a 1.6 s wind-up (SpellCastTimes 130) told on the enemy itself (SpellVisual 7900)
    (40057, 1464, 'Heavy Blow', 'A slow, crushing blow. Roll, jump, raise your shield or step away!',
     dict(CastingTimeIndex=130, Effect1=3, EffectBasePoints1=0, EffectImplicitTargetA1=6, DmgClass=0, ManaCost=0,
          PowerType=0, InterruptFlags=0, EquippedItemClass=-1, SpellFamilyName=0, SpellFamilyFlags=0,
          Attributes=16, AttributesEx=0, AttributesEx3=0, SpellVisual=7900,
          # Vision Range: the cast always finishes, so a hero out of reach is told "Dodged!" (ZeldaHeavyBlowLands
          # decides by the real distance) and the lunge plays; on Slam's Combat Range it failed silently
          RangeIndex=6)),
    # the biggest bosses' area slam (ZeldaCommands.cpp, FAIR_STOMP: boss-rank dragons and giants, half their heavy
    # blows): the same 1.6 s wind-up told on the boss (SpellVisual 7900; the Zelda client holds a dragon rearing up
    # roaring and draws a red ring on the ground), resolved by ZeldaStompLands for every hero inside the ring
    (40059, 1464, 'Stomp', 'A crushing stomp that shakes the ground around it. Roll, jump or get out of the ring!',
     dict(CastingTimeIndex=130, Effect1=3, EffectBasePoints1=0, EffectImplicitTargetA1=6, DmgClass=0, ManaCost=0,
          PowerType=0, InterruptFlags=0, EquippedItemClass=-1, SpellFamilyName=0, SpellFamilyFlags=0,
          Attributes=16, AttributesEx=0, AttributesEx3=0, SpellVisual=7900, RangeIndex=6)),
    (40012, 17393, 'Charged Bolt', 'A slow, heavy bolt. Raise your shield or roll away!',
     dict(Effect1=3, EffectBasePoints1=0, EffectDieSides1=0, EffectImplicitTargetA1=6, DmgClass=0, ManaCost=0,
          InterruptFlags=0, School=5, SpellFamilyName=0, SpellFamilyFlags=0)),
    # the same shot for enemies that shoot or throw (Attributes + 2: the ranged slot, so the bow, gun or knife is drawn)
    (SHADOW_ARROW, 17393, 'Shadow Arrow', 'A charged arrow of shadow. Raise your shield or roll away!',
     dict(Effect1=3, EffectBasePoints1=0, EffectDieSides1=0, EffectImplicitTargetA1=6, DmgClass=0, ManaCost=0,
          InterruptFlags=0, School=5, SpellFamilyName=0, SpellFamilyFlags=0, Attributes=589826,
          SpellVisual=SHADOW_ARROW_VISUAL)),
    (SHADOW_KNIFE, 17393, 'Shadow Knife', 'A charged knife of shadow. Raise your shield or roll away!',
     dict(Effect1=3, EffectBasePoints1=0, EffectDieSides1=0, EffectImplicitTargetA1=6, DmgClass=0, ManaCost=0,
          InterruptFlags=0, School=5, SpellFamilyName=0, SpellFamilyFlags=0, Attributes=589826,
          SpellVisual=SHADOW_KNIFE_VISUAL)),
    # the Vanquisher's Sword's equip effect (ZeldaCritHeal): each melee critical strike heals $s1% of
    # the hero's maximum health
    (40018, 9335, "Vanquisher's Mercy", 'Your melee critical strikes heal you for $s1% of your maximum health.',
     dict(EffectApplyAuraName1=4, EffectBasePoints1=4, EffectMiscValue1=0)),
    (SCARLET_HORSE_SPELL, 13819, 'Scarlet Warhorse', 'Summons a Scarlet Warhorse, a fast mount. Increases speed by 150%.',
     dict(EffectMiscValue1=SCARLET_HORSE_NPC, EffectBasePoints2=149)),
    (STEED_SPELL, 13819, 'Darkmoon Dreadsteed', 'Summons the Darkmoon Dreadsteed, a very fast mount. Increases speed by 200%.',
     dict(EffectMiscValue1=STEED_NPC, EffectBasePoints2=199, SpellVisual=656, SpellIconID=1715)),
    (VANQUISHER_SMITE, HOLY_SMITE, 'Holy Smite', 'Smites an enemy for $s1 Holy damage.',
     dict(EffectBasePoints1=49, SpellVisual=SMITE_IMPACT_VISUAL)),
    (MIRROR_WARD, ARENA_WARD, 'Mirror Ward', 'Absorbs $s1 damage.  Lasts $d.',
     dict(EffectBasePoints1=1999, EffectDieSides1=501, tooltip='Absorbs $s1 damage.')),
    (MIRROR_LAST_STAND, 9335, 'Mirror Ward',
     'When a blow would leave you near death, the shield\'s light absorbs 2000 to 2500 damage for 20 sec. '
     '(5 min cooldown)', dict(EffectApplyAuraName1=4, EffectBasePoints1=0, EffectMiscValue1=0)),
    (MIRROR_REFLECTION, 9335, 'Mirror Reflection',
     'While your guard is raised, harmful spells cast at you are turned back upon their caster.',
     dict(EffectApplyAuraName1=4, EffectBasePoints1=0, EffectMiscValue1=0)),
    # Berserker Stance's charged attack, each time its Leaping Strike lands (ZeldaLeapingStrike): +5%
    # attack power (melee and ranged) a stack, up to 10 stacks, 20 sec; the third, dummy effect is the
    # spell power, which the core adds itself (ZeldaBerserkerFurySpellPower)
    (BERSERKER_FURY, DEATH_WISH, "Berserker's Fury",
     'Each Leaping Strike that lands increases your attack power and spell power by 5% for $d, '
     'stacking up to 10 times.',
     dict(Attributes=0, AttributesEx=0, RecoveryTime=0, ManaCost=0, PowerType=0, DurationIndex=FURY_DURATION,
          SpellVisual=FURY_VISUAL,
          StackAmount=10, EffectApplyAuraName1=166, EffectApplyAuraName2=167, EffectApplyAuraName3=4,
          EffectBasePoints1=4, EffectBasePoints2=4, EffectBasePoints3=4, EffectMiscValue1=0, EffectMiscValue2=0,
          EffectMiscValue3=0, InterruptFlags=0, SpellFamilyName=0, SpellFamilyFlags=0,
          tooltip='Attack power and spell power increased by $s1% per stack.')),
    # Earthbreaker's buff (ZeldaCommands.cpp ZeldaEarthbreaker): its dummy amount is the extra critical strike
    # damage in percent of the hit (50, set by the cast), read by ZeldaBerserkFuryCrit; Death Wish's look
    (BERSERK_FURY, DEATH_WISH, 'Berserk Fury',
     'Your critical strikes deal more damage for $d.',
     dict(Attributes=0, AttributesEx=0, RecoveryTime=0, ManaCost=0, PowerType=0, DurationIndex=DURATION_10_SEC,
          SpellVisual=FURY_VISUAL, StackAmount=0, EffectApplyAuraName1=4, EffectApplyAuraName2=0, EffectApplyAuraName3=0,
          Effect2=0, Effect3=0, EffectBasePoints1=49, EffectMiscValue1=0, InterruptFlags=0, SpellFamilyName=0,
          SpellFamilyFlags=0, tooltip='Critical strikes deal $s1% more damage.')),
    (PLACE_MIRROR_PLATE, PLACE_UNFIRED_BLADE, 'Place Mirror Plate', 'Sets the Tarnished Mirror Plate on the ground.',
     dict(EffectMiscValue1=191182)),
    # The Rite of Sul'thraze (build_sulthraze.py): ten seconds at the Altar of Jammal'an, whose end
    # calls the Atal'ai (ZeldaCommands.cpp, ZeldaSpellFinished); Call of Sul'thraze's look, no reagents
    (RITE_OF_SULTHRAZE, CALL_OF_SULTHRAZE, "Rite of Sul'thraze",
     "Begins the rite that makes Jang'thraze and Sang'thraze one blade again.",
     dict(Effect1=3, EffectItemType1=0, EffectImplicitTargetA1=1, Reagent2=0, ReagentCount2=0,
          CastingTimeIndex=CAST_10_SECONDS)),
    # Bleeding Edge's bleed: Rend's look, 10 sec in 5 ticks; the core sets each tick's damage
    (BLEEDING_EDGE_BLEED, REND_TOP_RANK, 'Bleeding Edge', 'Bleeding.',
     # Deep Wounds' look (visual 121): Rend's own (372) is the same splash on the enemy (impact kit 220) plus cast kit
     # 324, the Special1H strike, which the hero's client played after every hit that bled (user, 2026-12-24)
     dict(DurationIndex=DURATION_10_SEC, EffectAmplitude1=2000, Stances=0, ManaCost=0, PowerType=0, SpellVisual=121,
          SpellFamilyName=0, SpellFamilyFlags=0, tooltip='Bleeding.')),
    # Dual Wield Specialization's Enrage, two stacks a talent point: each swing uses one, always a hit
    # and a critical strike (12 sec)
    # named Wrath, apart from the Enrage talent's own buff (its look is still Enrage's)
    (DUAL_WIELD_ENRAGE, ENRAGE_RANK1, 'Wrath', 'Your next swings always hit and strike critically.',
     dict(EffectApplyAuraName1=4, EffectBasePoints1=0, EffectMiscValue1=0, StackAmount=10, ProcCharges=0,
          ProcFlags=0, SpellFamilyName=0, SpellFamilyFlags=0,
          tooltip='Your next swings always hit and strike critically.')),
    # One-Handed Weapon Specialization's blocks counted, up to 5 (30 sec)
    (SHIELD_FURY, SHIELD_BLOCK, 'Shield Fury', 'Each block builds the fury; at 5 it strikes back.',
     dict(EffectApplyAuraName1=4, EffectBasePoints1=0, EffectMiscValue1=0, StackAmount=5, ProcCharges=0,
          ProcFlags=0, DurationIndex=DURATION_30_SEC, Stances=0, ManaCost=0, PowerType=0, SpellVisual=0, SpellFamilyName=0,
          SpellFamilyFlags=0, tooltip='At 5 blocks, a cleave strikes every enemy around you.')),
    # and the cleave the fifth block unleashes: a plain melee strike whose damage the core sets, in
    # Cleave's look (its Special1H swing)
    (SHIELD_CLEAVE, 2816, 'Shield Cleave', 'Strikes every enemy around you, always critically.',
     dict(SpellVisual=CLEAVE_VISUAL)),
    (REFORGING, COPPER_BRACERS, 'Reforging', "Reforges Linken's sword on the Black Anvil.",
     dict(Effect1=3, EffectItemType1=0, EffectImplicitTargetA1=1, Totem1=0, RequiresSpellFocus=0, Reagent1=0,
          ReagentCount1=0, CastingTimeIndex=CAST_30_SECONDS)),
] + [
    # Mace Specialization's armor crush (ZeldaAfterMeleeHit): each mace hit lowers the enemy's armor by
    # the talent's points in percent, stacking up to five times - one spell per rank (40013 = rank 1
    # ... 40017 = rank 5), so every stack counts its full amount
    # look 3362: Sunder Armor's mark on the enemy alone - its own (39) has the hero play Special1H, a spin after
    # every mace hit (user, 2026-12-25)
    (40012 + rank, 11971, 'Crushing Blows', 'Lowers armor by $s1% per stack, up to 5 stacks.',
     dict(SpellVisual=3362, EffectApplyAuraName1=101, EffectBasePoints1=-(rank + 1), EffectDieSides1=1, EffectMiscValue1=1, DmgClass=0,
          PowerType=0, ManaCost=0, EquippedItemClass=-1, SpellFamilyName=0, SpellFamilyFlags=0,
          tooltip='Armor reduced by $s1% per stack.'))
    for rank in range(1, 6)
]

# Diamond Flask: no longer drunk, worn - a critical strike against the hero pours it (the core,
# ZeldaHitTaken): 75 Strength and 10% of his health healed every 5 sec for 20 sec, once every 20 sec
DIAMOND_FLASK, DIAMOND_FLASK_DRINK = 20130, 24427
DIAMOND_FLASK_BUFF, DIAMOND_FLASK_WORN = 40032, 40033
DURATION_20_SEC, DURATION_FOREVER = 18, 21
SPELLS += [
    (DIAMOND_FLASK_BUFF, DIAMOND_FLASK_DRINK, 'Diamond Flask',
     'Increases Strength by $s1 and heals 10% of your maximum health every $t2 sec for $d.',
     dict(DurationIndex=DURATION_20_SEC,
          tooltip='Strength increased by $s1. Heals 10% of your maximum health every $t2 seconds.')),
    (DIAMOND_FLASK_WORN, DIAMOND_FLASK_DRINK, 'Diamond Flask',
     'When struck by a critical strike, increases your Strength by 75 and heals you for 10% of your maximum '
     'health every 5 sec for 20 sec. This effect can occur once every 20 sec.',
     dict(EffectApplyAuraName1=4, EffectBasePoints1=0, Effect2=0, EffectApplyAuraName2=0, EffectBasePoints2=0,
          EffectAmplitude2=0, DurationIndex=DURATION_FOREVER, Attributes=0x1d0, SpellVisual=0)),
]

# Crystal Surge: the Altar of Jammal'an's crystal flares (red lightning) when Sul'thraze is made whole,
# then is gone (the core, ZeldaCrystalFlare); cast by an unseen World Trigger on itself
CRYSTAL_SURGE, SPAWN_RED_LIGHTNING = 40034, 24240
SPELLS += [
    (CRYSTAL_SURGE, SPAWN_RED_LIGHTNING, 'Crystal Surge', 'The crystal flares and is spent.',
     dict(Effect1=3, EffectApplyAuraName1=0, EffectImplicitTargetA1=1, CastingTimeIndex=1)),
]

# Dragon's Call's Emerald Dragon Whelps spit for 30% of the stock Acid Spit (19 to 26 instead of 64 to
# 86; build_content.py points their EventAI at it - the Nightmare Wyrmkin keep the stock spit)
WHELP_ACID_SPIT, ACID_SPIT = 40035, 9591
SPELLS += [
    (WHELP_ACID_SPIT, ACID_SPIT, 'Acid Spit', 'Spits acid at an enemy for $s1 Nature damage.',
     dict(EffectBasePoints1=18, EffectDieSides1=8)),
]

# Tabard of Frost and Tabard of Flame, worn like a shaman totem's weapon buff (ZeldaCommands.cpp,
# ZeldaTabardWeaponBuffs): the tabard's equip spell is a buff on the hero (Frostbrand / Flametongue Weapon's
# icon), and while it is worn every melee hit with a two-handed weapon, or a one-handed weapon and a shield,
# also strikes for 100 Frost / 150 Fire damage, with a chance to freeze the enemy (stunned in ice, 5 sec) /
# burn it (20 Fire damage every 3 sec and 20% less damage dealt, 10 sec). Fury's two weapons get nothing.
TABARD_OF_FROST, TABARD_OF_FLAME = 23709, 23705
FROST_TABARD_BUFF, FROST_TABARD_STRIKE, FROST_TABARD_FREEZE = 40044, 40045, 40046
FLAME_TABARD_BUFF, FLAME_TABARD_STRIKE, FLAME_TABARD_BURN = 40047, 40048, 40049
FROSTBRAND_WEAPON, FLAMETONGUE_WEAPON, FLAMETONGUE_ATTACK, FROSTBITE, IMMOLATE = 8033, 8024, 16368, 12494, 348
FROSTBRAND_ATTACK_VISUAL, FROSTBRAND_ICON = 13, 681
CANT_CANCEL = 0x80000000
_TABARD_BUFF = dict(Effect1=6, EffectApplyAuraName1=4, EffectBasePoints1=0, EffectDieSides1=1, EffectBaseDice1=1,
                    EffectImplicitTargetA1=1, EffectMiscValue1=0, DurationIndex=DURATION_FOREVER, Attributes=CANT_CANCEL,
                    ManaCost=0, PowerType=0, SpellVisual=0, CastingTimeIndex=1, RangeIndex=1, SpellFamilyName=0,
                    EquippedItemClass=-1)
_TABARD_HIT = dict(ManaCost=0, PowerType=0, CastingTimeIndex=1, SpellFamilyName=0, SpellFamilyFlags=0,
                   EquippedItemClass=-1, Attributes=0)
_TABARD_ONLY = 'Only with a two-handed weapon, or a one-handed weapon and a shield.'
SPELLS += [
    (FROST_TABARD_BUFF, FROSTBRAND_WEAPON, 'Tabard of Frost',
     'Your melee hits deal 100 additional Frost damage and have a chance to freeze the enemy for 5 sec. ' + _TABARD_ONLY,
     dict(_TABARD_BUFF, tooltip='Melee hits deal 100 Frost damage and can freeze the enemy. ' + _TABARD_ONLY)),
    (FROST_TABARD_STRIKE, FLAMETONGUE_ATTACK, 'Tabard of Frost', 'Deals $s1 Frost damage.',
     dict(_TABARD_HIT, School=4, EffectBasePoints1=99, EffectDieSides1=1, SpellVisual=FROSTBRAND_ATTACK_VISUAL,
          SpellIconID=FROSTBRAND_ICON)),
    (FROST_TABARD_FREEZE, FROSTBITE, 'Frozen', 'Frozen solid for $d.',
     dict(_TABARD_HIT, EffectApplyAuraName1=12, Mechanic=12, EffectMechanic1=0, AttributesEx=0, tooltip='Frozen solid.')),
    (FLAME_TABARD_BUFF, FLAMETONGUE_WEAPON, 'Tabard of Flame',
     'Your melee hits deal 150 additional Fire damage and have a chance to burn the enemy, dealing 20 Fire damage '
     'every 3 sec and lowering its damage by 20% for 10 sec. ' + _TABARD_ONLY,
     dict(_TABARD_BUFF, tooltip='Melee hits deal 150 Fire damage and can burn the enemy. ' + _TABARD_ONLY)),
    (FLAME_TABARD_STRIKE, FLAMETONGUE_ATTACK, 'Tabard of Flame', 'Deals $s1 Fire damage.',
     dict(_TABARD_HIT, EffectBasePoints1=149, EffectDieSides1=1)),
    (FLAME_TABARD_BURN, IMMOLATE, 'Burning', '$s1 Fire damage every $t1 sec and damage dealt lowered by 20% for $d.',
     dict(_TABARD_HIT, EffectBasePoints1=19, EffectDieSides1=1, DurationIndex=DURATION_10_SEC,
          Effect2=6, EffectApplyAuraName2=79, EffectBasePoints2=-21, EffectDieSides2=1, EffectMiscValue2=1,
          EffectImplicitTargetA2=6, tooltip='$s1 Fire damage every $t1 sec. Damage dealt lowered by 20%.')),
]

# Tabard of Endless Steel (191220): the Tabard of Flame's skull in gray steel (steel_tabard.py makes the
# two textures; display 60310 in patch-Z). Its buff (40050, Hand of Justice's icon): 5% of melee hits -
# with any weapons, Fury's included, and extra swings too - grant an extra swing (40051, Hand of
# Justice's), so the swings can chain (ZeldaCommands.cpp, ZeldaTabardWeaponBuffs; Zelda.SteelTabardChance)
STEEL_TABARD, STEEL_TABARD_LOOK, FLAME_TABARD_LOOK = 191220, 60310, 37060
STEEL_TABARD_BUFF, STEEL_TABARD_SWING, HAND_OF_JUSTICE, HAND_OF_JUSTICE_ICON = 40050, 40051, 15601, 315
STEEL_TABARD_TEXTURES = ('TABARD_A_08STEELSKULL_CHEST_TU', 'TABARD_A_08STEELSKULL_CHEST_TL')  # + _U.blp
SPELLS += [
    (STEEL_TABARD_BUFF, FLAMETONGUE_WEAPON, 'Tabard of Endless Steel',
     'Your melee hits have a 5% chance to grant an extra swing. Extra swings can trigger it again, '
     'so the swings can chain.',
     dict(_TABARD_BUFF, School=0, SpellIconID=HAND_OF_JUSTICE_ICON,
          tooltip='5% of melee hits grant an extra swing, and extra swings can chain.')),
    (STEEL_TABARD_SWING, HAND_OF_JUSTICE, 'Endless Steel', 'Grants 1 extra attack.', {}),
]

# Lock-on's marker (ZeldaCommands.cpp, HandleZeldaLockCommand): Hunter's Mark's arrow over the locked enemy,
# a dummy aura the enemy casts on itself (no threat, no pull), removed when the lock lets go
LOCK_MARK, HUNTERS_MARK = 40052, 1130
SPELLS += [
    (LOCK_MARK, HUNTERS_MARK, 'Locked On', 'The hero is locked on to this enemy.',
     dict(Effect1=6, EffectApplyAuraName1=4, EffectBasePoints1=0, EffectDieSides1=1, EffectImplicitTargetA1=1,
          Effect2=0, EffectApplyAuraName2=0, EffectBasePoints2=0, EffectImplicitTargetA2=0, DurationIndex=DURATION_FOREVER,
          ManaCost=0, PowerType=0, RangeIndex=1, SpellFamilyName=0, SpellFamilyFlags=0, Dispel=0,
          tooltip='The hero is locked on to this enemy.')),
]

# Untouchable after a big hit (ZeldaCommands.cpp, ZeldaModifyIncomingDamage): a blow taking a quarter of the
# hero's health knocks him back and leaves him untouchable for a second, see-through while it lasts (a dummy
# aura on our silent see-through visual, UNTOUCHABLE_VISUAL; the core takes it off when the second is up and
# plays the hero's own hurt cry)
UNTOUCHABLE, STEALTH = 40053, 1784
SPELLS += [
    (UNTOUCHABLE, STEALTH, 'Untouchable', 'Untouchable for a moment after a big hit.',
     dict(Effect1=6, EffectApplyAuraName1=4, EffectBasePoints1=0, EffectDieSides1=1, EffectImplicitTargetA1=1,
          Effect2=0, EffectApplyAuraName2=0, EffectBasePoints2=0, Effect3=0, EffectApplyAuraName3=0,
          EffectBasePoints3=0, Attributes=CANT_CANCEL, AttributesEx=0, AuraInterruptFlags=0, Stances=0,
          SpellFamilyName=0, SpellFamilyFlags=0, DurationIndex=DURATION_FOREVER, SpellVisual=UNTOUCHABLE_VISUAL,
          tooltip='Untouchable.')),
]

# The jump attack (ZeldaCommands.cpp, HandleZeldaJumpAttackCommand): locked on, forward + key 5 leaps at the
# enemy and the landing strikes it for twice the weapon's damage; like Leaping Strike, a plain melee-class
# physical strike (2816) whose damage the server sets, so it crits like melee. Its hit (JUMP_HIT_VISUAL):
# Concussion Blow's slam spark on the enemy, the enemy's flinch and a crit clang; then 40055 dazes
# the enemy for 1 sec (Charge Stun's swirl), breaking off its swing or spell; 40056 is only the landing's look
# at the hero's feet (JUMP_LAND_VISUAL: Charge's dust cloud and Thunder Clap's small camera shake)
JUMP_ATTACK, LEAPING_STRIKE_SOURCE, JUMP_DAZE, CHARGE_STUN, JUMP_LAND = 40054, 2816, 40055, 7922, 40056
CONCUSSION_BLOW_VISUAL, JUMP_HIT_VISUAL, JUMP_LAND_VISUAL = 2719, 7898, 7899
SPELLS += [
    (JUMP_ATTACK, LEAPING_STRIKE_SOURCE, 'Jump Attack',
     'Leaps at the locked-on enemy and strikes it on landing for twice your weapon damage, dazing it for 1 sec.',
     dict(SpellVisual=JUMP_HIT_VISUAL)),
    (JUMP_DAZE, CHARGE_STUN, 'Jump Attack', 'Dazed.', dict(tooltip='Dazed.')),
]

# The fair heavy blow's wind-up glow (ZeldaCommands.cpp, FAIR_WINDUP_GLOW): a dummy aura the enemy wears through
# its wind-up, red glowing hands (WINDUP_GLOW_VISUAL); the core takes it off when the blow lands, 3 s at most
FAIR_WINDUP_GLOW = 40058
SPELLS += [
    (FAIR_WINDUP_GLOW, STEALTH, 'Heavy Blow', 'Winding up a heavy blow.',
     dict(Effect1=6, EffectApplyAuraName1=4, EffectBasePoints1=0, EffectDieSides1=1, EffectImplicitTargetA1=1,
          Effect2=0, EffectApplyAuraName2=0, EffectBasePoints2=0, Effect3=0, EffectApplyAuraName3=0,
          EffectBasePoints3=0, Attributes=CANT_CANCEL, AttributesEx=0, AuraInterruptFlags=0, Stances=0,
          SpellFamilyName=0, SpellFamilyFlags=0, DurationIndex=27, SpellVisual=WINDUP_GLOW_VISUAL,
          ManaCost=0, PowerType=0, RangeIndex=1, tooltip='Winding up a heavy blow.')),
]

# The guard key without a shield (ZeldaCommands.cpp, HandleZeldaGuardCrushCommand / HandleZeldaDashCommand):
# with a two-hander, Guard Crush - a straight 20-yard charge (Intercept's look and sound, on GUARD_CRUSH_LOOK, the
# trail blue in the Zelda client), the hero's body the hit box, each enemy in the way struck once by GUARD_CRUSH (one weapon swing, a
# melee-class strike like the jump attack's, its damage set by the server; the Concussion Blow spark and clang);
# a heavy blow or shadow ball being wound up, or a normal enemy's guard, is broken (2 sec stagger).
# With one-handers, Dash Step - only while an enemy near is winding up or on guard: DASH_STEP is only its look
# (Intercept's visual 29: ChargeTrail, the dust, the weapon streak, the sound - the Zelda client draws its trail
# blue), an arc around to the enemy's back, then a Flurry Rush: FLURRY_RUSH_HOLD, a dummy aura on the enemy for
# 3 sec that the Zelda client shows as slow motion in blue, and FLURRY_SWEEP, Sweeping Strikes' swirl, on the
# hero at every press.
# The enemy guard: GUARD (a normal enemy, once, at 30% health: 4 sec) and COUNTER_GUARD (an elite or boss, 2 sec,
# when the hero starts charging): stuns the server puts on directly (the enemy holds still, facing where it
# faced), in the Zelda client a guard pose; their looks are GUARD_VISUAL and COUNTER_GUARD_VISUAL
GUARD_CRUSH, FLURRY_RUSH_HOLD, DASH_STEP, FLURRY_SWEEP, ENEMY_GUARD, COUNTER_GUARD = 40062, 40063, 40064, 40065, 40066, 40067
FLURRY_SWIRL = 40068
# Guard Crush's charge look (ZeldaCommands.cpp GUARD_CRUSH_LOOK): Intercept's visual 29 on a spell of its own, as
# DASH_STEP is, so the Zelda client draws its trail blue too (it used to play Intercept rank 1 itself)
GUARD_CRUSH_LOOK = 40071
# Stagger (step 5, ZeldaCommands.cpp ZeldaStaggerDown): STAGGER_DOWN, a stun the server puts on directly for
# 2-3 sec, with Charge Stun's stars (visual 2816); the Zelda client holds the enemy down on a knee or part-way
# through its death fall, yellow circling stars over its head. STAGGER_REELING, a dungeon boss past half its
# stagger meter: a dummy aura the Zelda client reads to make every hit a big flinch (removed with the meter in
# v2, back with the dungeon bosses' meter in v3, 2026-12-19)
STAGGER_DOWN, STAGGER_REELING, CHARGE_STUN_VISUAL = 40069, 40070, 2816
INTERCEPT_VISUAL = 29
# visual-only spells (an SMSG_SPELL_GO from the server shows them; no effects), set up as the plunge's are
_VISUAL_ONLY = dict(Stances=0, PowerType=1, ManaCost=0, RangeIndex=3, SpellFamilyName=0, SpellFamilyFlags=0,
                    EffectImplicitTargetA1=6, EffectImplicitTargetA2=6, EffectImplicitTargetB1=0,
                    EffectImplicitTargetB2=0, EffectRadiusIndex1=0, EffectRadiusIndex2=0,
                    Effect1=0, Effect2=0, EffectBasePoints1=0, EffectBasePoints2=0, EffectApplyAuraName2=0,
                    DurationIndex=0)
_GUARD_AURA = dict(Effect1=6, EffectApplyAuraName1=12, EffectBasePoints1=0, EffectDieSides1=1, EffectImplicitTargetA1=1,
                   Effect2=0, EffectApplyAuraName2=0, EffectBasePoints2=0, Effect3=0, EffectApplyAuraName3=0,
                   EffectBasePoints3=0, Attributes=CANT_CANCEL, AttributesEx=0, AuraInterruptFlags=0, Stances=0,
                   SpellFamilyName=0, SpellFamilyFlags=0, DurationIndex=27, ManaCost=0, PowerType=0, RangeIndex=1)
SPELLS += [
    (GUARD_CRUSH, LEAPING_STRIKE_SOURCE, 'Guard Crush',
     'Charge 20 yards straight ahead, striking every enemy in your way for one weapon swing. A heavy blow '
     'being wound up, or an enemy on guard, is broken and the enemy staggered for 2 sec. Two-handed weapons, '
     'the guard key, 20 rage, no cooldown.',
     dict(SpellVisual=JUMP_HIT_VISUAL)),
    (FLURRY_RUSH_HOLD, STEALTH, 'Flurry Rush', 'Caught in a Flurry Rush.',
     dict(Effect1=6, EffectApplyAuraName1=4, EffectBasePoints1=0, EffectDieSides1=1, EffectImplicitTargetA1=1,
          Effect2=0, EffectApplyAuraName2=0, EffectBasePoints2=0, Effect3=0, EffectApplyAuraName3=0,
          EffectBasePoints3=0, Attributes=CANT_CANCEL, AttributesEx=0, AuraInterruptFlags=0, Stances=0,
          SpellFamilyName=0, SpellFamilyFlags=0, DurationIndex=27, SpellVisual=0,
          ManaCost=0, PowerType=0, RangeIndex=1, tooltip='Caught in a Flurry Rush.')),
    (DASH_STEP, THUNDER_CLAP, 'Dash Step',
     'While an enemy near you winds up a heavy blow or a shadow ball, or is on guard: dash around to its back '
     'and start a Flurry Rush. One-handed weapons, the guard key, 10 sec cooldown.',
     dict(_VISUAL_ONLY, SpellVisual=INTERCEPT_VISUAL)),
    (FLURRY_SWEEP, THUNDER_CLAP, 'Flurry Rush', '', dict(_VISUAL_ONLY, SpellVisual=FLURRY_SWEEP_VISUAL)),
    (GUARD_CRUSH_LOOK, THUNDER_CLAP, 'Guard Crush', '', dict(_VISUAL_ONLY, SpellVisual=INTERCEPT_VISUAL)),
    (ENEMY_GUARD, STEALTH, 'Guard', 'On guard: blocks every blow from the front.',
     dict(_GUARD_AURA, SpellVisual=GUARD_VISUAL, tooltip='On guard: blocks every blow from the front.')),
    (FLURRY_SWIRL, STEALTH, 'Flurry Rush', 'In a Flurry Rush: every sword press strikes at once.',
     dict(Effect1=6, EffectApplyAuraName1=4, EffectBasePoints1=0, EffectDieSides1=1, EffectImplicitTargetA1=1,
          Effect2=0, EffectApplyAuraName2=0, EffectBasePoints2=0, Effect3=0, EffectApplyAuraName3=0,
          EffectBasePoints3=0, Attributes=CANT_CANCEL, AttributesEx=0, AuraInterruptFlags=0, Stances=0,
          SpellFamilyName=0, SpellFamilyFlags=0, DurationIndex=27, SpellVisual=FLURRY_SWIRL_VISUAL,
          ManaCost=0, PowerType=0, RangeIndex=1, tooltip='In a Flurry Rush: every sword press strikes at once.')),
    (STAGGER_DOWN, STEALTH, 'Staggered', 'Staggered: down, and taking 50% more damage.',
     dict(_GUARD_AURA, SpellVisual=CHARGE_STUN_VISUAL, tooltip='Staggered: down, and taking 50% more damage.')),
    (STAGGER_REELING, STEALTH, 'Reeling', 'Reeling: close to being staggered.',
     dict(_GUARD_AURA, EffectApplyAuraName1=4, SpellVisual=0, tooltip='Reeling: close to being staggered.')),
    (COUNTER_GUARD, STEALTH, 'Counter Guard', 'On guard: a charged attack from the front is countered.',
     dict(_GUARD_AURA, SpellVisual=GUARD_VISUAL,
          tooltip='On guard: a charged attack from the front is countered.')),
]

# Boss strings (step 7, ZeldaCommands.cpp QUICK_HIT / BOSS_WINDED): a dungeon or world boss's quick hit - the heavy
# blow's look and dummy effect (SpellVisual 7900: the Zelda client holds the swing back and tints the boss red) on a
# 0.5 s wind-up (SpellCastTimes 3) - twice, then its heavy blow; then BOSS_WINDED, a stun the server puts on directly
# for 2.5 s with no look of its own (the Zelda client holds the boss bent over, panting)
QUICK_HIT, BOSS_WINDED = 40072, 40073
SPELLS += [
    (QUICK_HIT, 1464, 'Quick Hit', 'A fast slash. Roll, jump, raise your shield or step away!',
     dict(CastingTimeIndex=3, Effect1=3, EffectBasePoints1=0, EffectImplicitTargetA1=6, DmgClass=0, ManaCost=0,
          PowerType=0, InterruptFlags=0, EquippedItemClass=-1, SpellFamilyName=0, SpellFamilyFlags=0,
          Attributes=16, AttributesEx=0, AttributesEx3=0, SpellVisual=7900, RangeIndex=6,
          # no global cooldown (Slam's 1.5 s held the second quick hit and the heavy blow back - tested 2026-12-21)
          StartRecoveryCategory=0, StartRecoveryTime=0, RecoveryTime=0, CategoryRecoveryTime=0, Category=0)),
    (BOSS_WINDED, STEALTH, 'Winded', 'Winded: catching its breath after a string of attacks.',
     dict(_GUARD_AURA, SpellVisual=0, tooltip='Winded: catching its breath after a string of attacks.')),
]

# The ghosts of the eight heroes (zelda_ghosts.cpp, build_ghosts.py): dummy auras with only a look - a weapon's light for as
# long as he stands there, Grom's whirl, Uther's prayer - and the ground that burns after a ring of light (Consecration's
# picture on the ground with a dummy aura: the server deals its damage)
GHOST_RED_HANDS, GHOST_GOLD_HANDS, GHOST_WHIRL, GHOST_PRAYER, GHOST_HOLY_GROUND, GHOST_LOOK = range(40077, 40083)
CONSECRATION = 26573
_LOOK_AURA = dict(_GUARD_AURA, EffectApplyAuraName1=4)
SPELLS += [
    (GHOST_RED_HANDS, STEALTH, 'Warsong Rage', 'His anger never went out.', dict(_LOOK_AURA, DurationIndex=DURATION_FOREVER, SpellVisual=WINDUP_GLOW_VISUAL)),
    (GHOST_GOLD_HANDS, STEALTH, 'The Light', 'The Light never left him.', dict(_LOOK_AURA, DurationIndex=DURATION_FOREVER, SpellVisual=7908)),
    (GHOST_WHIRL, STEALTH, 'Whirling Axe', 'Whirling: step away or raise your shield!', dict(_LOOK_AURA, SpellVisual=7909, tooltip='Whirling.')),
    (GHOST_PRAYER, 1464, 'Prayer', 'Praying for strength: hit him hard to stop it!',
     dict(CastingTimeIndex=15, Effect1=3, EffectBasePoints1=0, EffectImplicitTargetA1=1, DmgClass=0, ManaCost=0, PowerType=0, InterruptFlags=4, EquippedItemClass=-1,
          SpellFamilyName=0, SpellFamilyFlags=0, Attributes=16, AttributesEx=0, AttributesEx3=0, SpellVisual=7910, RangeIndex=1, School=1,
          StartRecoveryCategory=0, StartRecoveryTime=0, RecoveryTime=0, CategoryRecoveryTime=0, Category=0)),
    (GHOST_LOOK, STEALTH, 'Ghost', 'A hero of long ago.', dict(_LOOK_AURA, DurationIndex=DURATION_FOREVER, SpellVisual=7911)),
    (GHOST_HOLY_GROUND, CONSECRATION, 'Holy Ground', 'Burning holy ground. Step off it!',
     dict(EffectApplyAuraName1=4, EffectBasePoints1=0, EffectAmplitude1=0, ManaCost=0, SpellFamilyName=0, SpellFamilyFlags=0, CategoryRecoveryTime=0, RecoveryTime=0)),
]

# stock items changed in place: {item entry: {item_template column: value}}
ITEM_EDITS = {
    DIAMOND_FLASK: dict(spellid_1=DIAMOND_FLASK_WORN, spelltrigger_1=1, spellcharges_1=0, spellppmRate_1=0,
                        spellcooldown_1=-1, spellcategory_1=0, spellcategorycooldown_1=-1),
    # Vanquisher's Sword: 65-120 at 2.70 speed, its attack power kept, Vanquisher's Mercy added, and the
    # Shortsword of Vengeance's chance on hit, as a 50 Holy damage smite (VANQUISHER_SMITE)
    10823: dict(dmg_min1=65, dmg_max1=120, delay=2700, spellid_2=40018, spelltrigger_2=1, spellcharges_2=0,
                spellcooldown_2=-1, spellcategory_2=0, spellcategorycooldown_2=-1,
                spellid_3=VANQUISHER_SMITE, spelltrigger_3=2, spellppmRate_3=0, spellcharges_3=0, spellcooldown_3=-1,
                spellcategory_3=0, spellcategorycooldown_3=-1),
}

# stock spell texts changed in the client (patch-Z only): mana potions restore mana again (they were
# shields, Zelda.ManaPotionShield, until Dec 2026); the text is set back in case the source still has the old edit
DESCRIPTION_EDITS = {sid: 'Restores $s1 mana.'
                     for sid in (437, 438, 2023, 11903, 17530, 17531, 21395, 21396)}
# the warrior talents' new effects (the core: ZeldaCommands.cpp, "talents")
NAME_EDITS = {sid: 'Bleeding Edge' for sid in BLEEDING_EDGE}
for n, sid in enumerate(BLEEDING_EDGE, start=1):
    DESCRIPTION_EDITS[sid] = ('Your melee hits have a $s1%% chance to make the enemy bleed for %d%% of your weapon '
                              'damage over 10 sec.' % (100 * n))
for n, sid in enumerate(DEEP_WOUNDS, start=1):
    DESCRIPTION_EDITS[sid] = ('Your critical strikes cause the opponent to bleed, dealing %d%% of your attack power '
                              'as damage over 12 sec.' % (20 * n))
for n, sid in enumerate(TWO_HANDED_SPEC, start=1):
    DESCRIPTION_EDITS[sid] = ('Increases the damage you deal with two-handed melee weapons by $s1%%. While you '
                              'wield a two-handed weapon, an enemy attack that hits you has a %d%% chance to '
                              'provoke your counterattack, which always strikes critically.' % (5 * n))
for n, sid in enumerate(WARRIOR_DUAL_WIELD, start=1):
    DESCRIPTION_EDITS[sid] = ('Increases your chance to hit by %d%% while dual wielding. While dual wielding, a '
                              'critical strike against you sends you into a Wrath: your next %d swings always '
                              'hit and strike critically. Lasts 12 sec.' % (2 * n, 2 * n))
for n, sid in enumerate(ONE_HANDED_SPEC, start=1):
    DESCRIPTION_EDITS[sid] = ('Increases the damage you deal with one-handed melee weapons by $s1%%. With a shield '
                              'equipped, every 5th block unleashes a cleave on all enemies around you, always a '
                              'critical strike, for %d%% of the damage of a normal swing.' % (60 * n))
DESCRIPTION_EDITS[11658] = ("Strikes an enemy with the rage of Sul'thraze, dealing $s1 Shadow damage and an "
                            "additional $o3 damage over $d. The target deals 15% less damage for $d.")
# Dual Wield Specialization (warrior and rogue): 2% melee hit a point while two weapons are held, not
# off-hand damage (ZeldaDualWieldHit); a dummy aura whose $s1 is the percent
DUAL_WIELD_SPEC = (23584, 23585, 23586, 23587, 23588, 13715, 13848, 13849, 13851, 13852)
for _n, _sid in enumerate(DUAL_WIELD_SPEC):
    if _sid not in WARRIOR_DUAL_WIELD:          # the warrior's also enrages (above)
        DESCRIPTION_EDITS[_sid] = 'Increases your chance to hit with melee attacks by $s1% while dual wielding.'
# Mace Specialization: its stun stays, and every mace hit also crushes armor (Crushing Blows, 40013)
MACE_SPEC = (12284, 12701, 12702, 12703, 12704)
for _n, _sid in enumerate(MACE_SPEC):
    DESCRIPTION_EDITS[_sid] = ('Gives you a $h%% chance to stun your target for 3 sec with a Mace. Every hit with a '
                               'mace also lowers the target\'s armor by %d%%, stacking up to 5 times.' % (_n + 1))

# stock spells changed in place: {spell id: {spell_template column: value}}
# the Enrage talent's buff lasts 10 swings instead of 12, the same as Wrath's at 5 points of Dual
# Wield Specialization (the talent's text reads its $n from here)
ENRAGE_BUFFS = (12880, 14201, 14202, 14203, 14204)
SPELL_EDITS = {
    7381: dict(EffectBasePoints1=9),    # Berserker Stance Passive: 10% critical strike instead of 3%
    # Two-Handed Weapon Specialization: 2% more damage a point instead of 1%
    **{sid: dict(EffectBasePoints1=2 * (n + 1) - 1) for n, sid in enumerate(TWO_HANDED_SPEC)},
    # Bleeding Edge (was Improved Rend): no longer Rend's damage, a 10% a point chance on hit (the core)
    **{sid: dict(EffectApplyAuraName1=4, EffectBasePoints1=10 * (n + 1) - 1, EffectMiscValue1=0)
       for n, sid in enumerate(BLEEDING_EDGE)},
    # the boomerang (Linken's Boomerang, ZeldaCommands.cpp): thrown from right beside the enemy too, out
    # to the same 30 yards (no 8-yard minimum)
    15712: dict(RangeIndex=4),
    # Sul'thraze the Lasher (build_sulthraze.py): 25% on a hit; the target deals 15% less damage instead of
    # losing 15 Strength; 100 Shadow every 3 sec for 15 sec (500) instead of 125 in all
    # and 210 Shadow on the hit itself, no range (45% of the spell power, as every item spell: the core)
    11658: dict(ProcChance=25, EffectBasePoints1=209, EffectDieSides1=1, EffectApplyAuraName2=79,
                EffectBasePoints2=-16, EffectMiscValue2=127, EffectBasePoints3=99),
}
for _sid in ENRAGE_BUFFS:
    SPELL_EDITS[_sid] = dict(ProcCharges=10)

# Impale: every attack's critical strike bonus, not only an ability's - swings, charged and ranged attacks,
# spells (the core, ZeldaCritBonusScale), so its spell modifier becomes a dummy aura that keeps the $s1;
# Axe Specialization adds 5% a point to the bonus of an attack made with an axe
IMPALE = (16493, 16494)
AXE_SPEC = (12700, 12781, 12783, 12784, 12785)
for _sid in IMPALE:
    SPELL_EDITS[_sid] = dict(EffectApplyAuraName1=4, EffectMiscValue1=0)
    DESCRIPTION_EDITS[_sid] = ('Increases the critical strike damage bonus of all your attacks by $s1%: your '
                               'swings, charged attacks, ranged attacks, abilities and spells.')
for _n, _sid in enumerate(AXE_SPEC, start=1):
    DESCRIPTION_EDITS[_sid] = ('Increases your chance to get a critical strike with Axes by $s1%%, and the '
                               'critical strike damage bonus of your attacks with Axes by %d%%.' % (5 * _n))
for _n, _sid in enumerate(DUAL_WIELD_SPEC):
    SPELL_EDITS[_sid] = dict(EffectApplyAuraName1=4, EffectBasePoints1=2 * (_n % 5 + 1) - 1)   # SPELL_AURA_DUMMY, 2% a rank

# Toughness: the shield's armor 5% higher per point, not all armor - and the shield slam (Defensive
# Stance's charged attack, its damage the shield's armor) with it; Defiance: an enemy that hurts you takes
# 3% per point of it back, like Thorns, instead of more threat (ZeldaCommands.cpp, ZeldaShieldArmor,
# ZeldaDamageTaken); both dummy auras whose $s1 is the percent
TOUGHNESS = (12299, 12761, 12762, 12763, 12764)
DEFIANCE = (12303, 12788, 12789, 12791, 12792)
for _n, _sid in enumerate(TOUGHNESS):
    SPELL_EDITS[_sid] = dict(EffectApplyAuraName1=4, EffectBasePoints1=5 * (_n + 1) - 1, EffectMiscValue1=0)
    DESCRIPTION_EDITS[_sid] = ('Increases the armor of your shield by $s1%, and the damage of your shield slam '
                               'with it.')
for _n, _sid in enumerate(DEFIANCE):
    # in every stance: the stock talent's aura held only in Defensive Stance (Stances 0x20000)
    SPELL_EDITS[_sid] = dict(EffectApplyAuraName1=4, EffectBasePoints1=3 * (_n + 1) - 1, EffectMiscValue1=0, Stances=0)
    DESCRIPTION_EDITS[_sid] = 'Enemies that damage you take $s1% of that damage back.'

# Shield Specialization: 2% block chance a point instead of 1%, and 1 rage a point on every block (the
# core, ZeldaShieldBlocked) instead of a 20%-a-point chance of 1 rage; its proc becomes a dummy effect
SHIELD_SPEC = (12298, 12724, 12725, 12726, 12727)
for _n, _sid in enumerate(SHIELD_SPEC, start=1):
    SPELL_EDITS[_sid] = dict(EffectBasePoints1=2 * _n - 1, EffectApplyAuraName2=4, EffectTriggerSpell2=0,
                             EffectBasePoints2=0, ProcFlags=0, ProcChance=0)
    DESCRIPTION_EDITS[_sid] = ('Increases your chance to block attacks with a shield by $s1%% and generates %d '
                               'rage when a block occurs.' % _n)

# Chained Essence of Eranikus: no longer used, worn - a blow against the hero (the core, ZeldaHitTaken)
# poisons every enemy within 8 yards: Poison Cloud, 50 Nature damage every 1 sec for 10 sec (was every 5
# sec for 45 sec), and not again until that poison ends
CHAINED_ESSENCE, POISON_CLOUD, CHAINED_ESSENCE_WORN = 10455, 12766, 40036
SPELL_EDITS[POISON_CLOUD] = dict(EffectAmplitude1=1000, DurationIndex=DURATION_10_SEC)
DESCRIPTION_EDITS[POISON_CLOUD] = ('Poisons all enemies in an $a1 yard radius around the caster.  Victims of the '
                                   'poison suffer $s1 Nature damage every $t1 sec for $d.')
SPELLS += [
    (CHAINED_ESSENCE_WORN, DIAMOND_FLASK_DRINK, 'Chained Essence of Eranikus',
     'When struck by an enemy, poisons all enemies within 8 yards for 50 Nature damage every 1 sec for 10 sec. '
     'This effect cannot occur again until the poison ends.',
     dict(EffectApplyAuraName1=4, EffectBasePoints1=0, Effect2=0, EffectApplyAuraName2=0, EffectBasePoints2=0,
          EffectAmplitude2=0, DurationIndex=DURATION_FOREVER, Attributes=0x1d0, SpellVisual=0)),
]
for _tabard, _buff in ((TABARD_OF_FROST, FROST_TABARD_BUFF), (TABARD_OF_FLAME, FLAME_TABARD_BUFF)):
    ITEM_EDITS[_tabard] = dict(spellid_1=_buff, spelltrigger_1=1, spellcharges_1=0, spellppmRate_1=0,
                               spellcooldown_1=-1, spellcategory_1=0, spellcategorycooldown_1=-1)
ITEM_EDITS[CHAINED_ESSENCE] = dict(spellid_1=CHAINED_ESSENCE_WORN, spelltrigger_1=1, spellcharges_1=0, spellppmRate_1=0,
                                   spellcooldown_1=-1, spellcategory_1=0, spellcategorycooldown_1=-1)

# the riding spur (the core: ZeldaSpur): key 5 on a mount spurs it on, Epona-style - each stack 20% faster, up
# to five; one drops every 2 sec without a new spur, all of them when the hero stops or gets off. A plain
# dummy buff (the core does the speed), with the rogue's Sprint icon so ZeldaHUD finds it for its red circles
SPUR, ROGUE_SPRINT = 40037, 2983
SPELLS += [
    (SPUR, ROGUE_SPRINT, 'Spur',
     'Spurs your mount on: 20% faster for each spur, up to 5.',
     dict(Effect1=6, EffectApplyAuraName1=4, EffectBasePoints1=19, EffectDieSides1=1, EffectBaseDice1=1,
          Effect2=0, EffectApplyAuraName2=0, EffectBasePoints2=0, Effect3=0, EffectApplyAuraName3=0,
          EffectBasePoints3=0, EffectImplicitTargetA1=1, DurationIndex=DURATION_FOREVER, StackAmount=5,
          Attributes=0, AttributesEx=0, RecoveryTime=0, ManaCost=0,
          PowerType=0, SpellVisual=0, CastingTimeIndex=1, tooltip='Mount speed increased by $s1% per spur.')),
]

# the plunge (ZeldaCommands.cpp, ZeldaPlungeLand): the sword pressed in the air dives the hero into the
# ground. 40038 strikes each enemy around for the share of attack power the core sets (Thunder Clap's
# strike on them, Thunder Clap's slow at their feet) and slows them 20% for 10 sec; 40039 is only the
# ground's ring and thunder, the core's visual (no effects)
PLUNGE, PLUNGE_GROUND, THUNDER_CLAP_ICON = 40038, 40039, 199
_PLUNGE_BASE = dict(Stances=0, PowerType=1, ManaCost=0, RangeIndex=3, SpellFamilyName=0, SpellFamilyFlags=0,
                    EffectImplicitTargetA1=6, EffectImplicitTargetA2=6, EffectImplicitTargetB1=0,
                    EffectImplicitTargetB2=0, EffectRadiusIndex1=0, EffectRadiusIndex2=0, SpellIconID=THUNDER_CLAP_ICON)
SPELLS += [
    (PLUNGE, THUNDER_CLAP, 'Plunge',
     'Plunges from the air into the ground, striking every enemy within 5 yards for a share of your attack '
     'power that grows with the height of the fall and slowing their movement by 20% for 10 sec.',
     dict(_PLUNGE_BASE, EffectBasePoints1=0, EffectApplyAuraName2=33, EffectBasePoints2=-21, EffectMechanic2=11,
          DmgClass=2, DurationIndex=1, SpellVisual=PLUNGE_HIT_VISUAL, tooltip='Movement slowed by 20%.')),
    (PLUNGE_GROUND, THUNDER_CLAP, 'Plunge', '',
     dict(_PLUNGE_BASE, Effect1=0, Effect2=0, EffectBasePoints1=0, EffectBasePoints2=0, EffectApplyAuraName2=0,
          DurationIndex=0, SpellVisual=PLUNGE_GROUND_VISUAL)),
]
# the jump attack's landing look (above, by JUMP_ATTACK): only a visual, like the plunge's ground
SPELLS += [
    (JUMP_LAND, THUNDER_CLAP, 'Jump Attack', '',
     dict(_PLUNGE_BASE, Effect1=0, Effect2=0, EffectBasePoints1=0, EffectBasePoints2=0, EffectApplyAuraName2=0,
          DurationIndex=0, SpellVisual=JUMP_LAND_VISUAL)),
]

# the belt arcanums (build_black_vault.py): Mathredis Firestar's two new librams make four belt
# enchantments, used like the head and leg arcanums; each use spell is Lesser Arcane Amalgamation's
# (15389) aimed at a belt. Their enchantments are stock rows (195 crit, 1983 block, 2078 dodge) and one
# of ours, 2722 (+1% hit, Increased Hit Chance 1), added to SpellItemEnchantment.dbc for both the client
# and the server
LESSER_AMALGAMATION, BELT_MASK, ARMOR_SUBCLASSES = 15389, 1 << 6, 0x1e
ENCHANT_HIT_1 = 2722
BELT_ARCANA = [
    (40040, 'Arcanum of Ferocity', 'Permanently adds 1% chance to get a critical strike to a belt.', 195),
    (40041, 'Arcanum of Precision', 'Permanently adds 1% chance to hit to a belt.', ENCHANT_HIT_1),
    (40042, 'Arcanum of the Bulwark', 'Permanently adds 1% chance to block attacks with a shield to a belt.', 1983),
    (40043, 'Arcanum of Evasion', 'Permanently adds 1% chance to dodge to a belt.', 2078),
]
for _sid, _name, _text, _enchant in BELT_ARCANA:
    SPELLS.append((_sid, LESSER_AMALGAMATION, _name, _text,
                   dict(EffectMiscValue1=_enchant, EquippedItemClass=4, EquippedItemSubClassMask=ARMOR_SUBCLASSES,
                        EquippedItemInventoryTypeMask=BELT_MASK)))

# the head and leg arcanums: their enchantments change in build_black_vault.py (LESSER_ARCANA); the use texts
_ARCANUM_TAIL = ' to a leg or head slot item. Does not stack with other enchantments for the selected equipment slot.'
DESCRIPTION_EDITS[15340] = 'Permanently adds 1% chance to get a critical strike' + _ARCANUM_TAIL      # Rumination
DESCRIPTION_EDITS[15389] = 'Permanently adds 1% chance to hit' + _ARCANUM_TAIL                        # Constitution
DESCRIPTION_EDITS[15391] = 'Permanently adds 1% chance to block and 1% chance to dodge' + _ARCANUM_TAIL  # Tenacity
DESCRIPTION_EDITS[15394] = 'Permanently adds 50 to all resistances' + _ARCANUM_TAIL                   # Resilience

# Blood Craze: every critical strike the hero lands heals 1% of maximum health a point (ZeldaCritHeal),
# instead of healing over 6 sec after being crit; its ranks become dummy auras that no longer proc
BLOOD_CRAZE = (16487, 16489, 16492)
for _n, _sid in enumerate(BLOOD_CRAZE, start=1):
    SPELL_EDITS[_sid] = dict(EffectApplyAuraName1=4, EffectTriggerSpell1=0, ProcFlags=0, ProcChance=0)
    DESCRIPTION_EDITS[_sid] = ('Every critical strike you land on an enemy heals you for %d%% of your total '
                               'Health.' % _n)

# Triage (the Triage Bandage, First Aid's Triage quest): 3.5 sec to apply instead of 7 (SpellCastTimes 22)
SPELL_EDITS[20804] = dict(CastingTimeIndex=22)

# the Hearthstone (item 6948, spell 8690): a 10 minute cooldown instead of 60 (its category 89 cooldown); the item's
# own cooldown fields say the same, so neither the server nor the client's item cache keeps the hour
HEARTHSTONE, HEARTHSTONE_SPELL, HEARTHSTONE_CATEGORY, HEARTHSTONE_COOLDOWN = 6948, 8690, 89, 10 * 60 * 1000
SPELL_EDITS[HEARTHSTONE_SPELL] = dict(CategoryRecoveryTime=HEARTHSTONE_COOLDOWN)
ITEM_EDITS[HEARTHSTONE] = dict(spellcooldown_1=-1, spellcategory_1=HEARTHSTONE_CATEGORY,
                               spellcategorycooldown_1=HEARTHSTONE_COOLDOWN)

# helmet looks whose hair stayed visible: {ItemDisplayInfo id: (male, female HelmetGeosetVisData)}
HELM_HIDES_HAIR = {
    4415: (248, 306),       # Helm_Plate_A_01Crusader: the Helm of the Scarlet Crusade (sets.py)
}

# mounts (an aura 78 MOUNTED spell with its aura 32 MOD_INCREASE_MOUNTED_SPEED in effect 2): the
# regular ones go 150% faster instead of 60%, the epic ones 200% instead of 100%
MOUNT_SPEED = {59: 149, 99: 199}
MOUNT_AURA, MOUNT_SPEED_AURA = 78, 32

EFFECT_GROUPS = ['Effect', 'EffectDieSides', 'EffectBaseDice', 'EffectDicePerLevel', 'EffectRealPointsPerLevel',
                 'EffectBasePoints', 'EffectMechanic', 'EffectImplicitTargetA', 'EffectImplicitTargetB',
                 'EffectRadiusIndex', 'EffectApplyAuraName', 'EffectAmplitude', 'EffectMultipleValue',
                 'EffectChainTarget', 'EffectItemType', 'EffectMiscValue', 'EffectTriggerSpell',
                 'EffectPointsPerComboPoint', 'DmgMultiplier']

SPELL_COLUMNS = ['Id', 'School', 'Category', 'CastUI', 'Dispel', 'Mechanic', 'Attributes', 'AttributesEx', 'AttributesEx2',
    'AttributesEx3', 'AttributesEx4', 'Stances', 'StancesNot', 'Targets', 'TargetCreatureType',
    'RequiresSpellFocus', 'CasterAuraState', 'TargetAuraState', 'CastingTimeIndex', 'RecoveryTime',
    'CategoryRecoveryTime', 'InterruptFlags', 'AuraInterruptFlags', 'ChannelInterruptFlags', 'ProcFlags',
    'ProcChance', 'ProcCharges', 'MaxLevel', 'BaseLevel', 'SpellLevel', 'DurationIndex', 'PowerType',
    'ManaCost', 'ManaCostPerlevel', 'ManaPerSecond', 'ManaPerSecondPerLevel', 'RangeIndex', 'Speed',
    'ModalNextSpell', 'StackAmount', 'Totem1', 'Totem2', 'Reagent1', 'Reagent2', 'Reagent3', 'Reagent4',
    'Reagent5', 'Reagent6', 'Reagent7', 'Reagent8', 'ReagentCount1', 'ReagentCount2', 'ReagentCount3',
    'ReagentCount4', 'ReagentCount5', 'ReagentCount6', 'ReagentCount7', 'ReagentCount8', 'EquippedItemClass',
    'EquippedItemSubClassMask', 'EquippedItemInventoryTypeMask', 'Effect1', 'Effect2', 'Effect3',
    'EffectDieSides1', 'EffectDieSides2', 'EffectDieSides3', 'EffectBaseDice1', 'EffectBaseDice2',
    'EffectBaseDice3', 'EffectDicePerLevel1', 'EffectDicePerLevel2', 'EffectDicePerLevel3',
    'EffectRealPointsPerLevel1', 'EffectRealPointsPerLevel2', 'EffectRealPointsPerLevel3',
    'EffectBasePoints1', 'EffectBasePoints2', 'EffectBasePoints3', 'EffectMechanic1', 'EffectMechanic2',
    'EffectMechanic3', 'EffectImplicitTargetA1', 'EffectImplicitTargetA2', 'EffectImplicitTargetA3',
    'EffectImplicitTargetB1', 'EffectImplicitTargetB2', 'EffectImplicitTargetB3', 'EffectRadiusIndex1',
    'EffectRadiusIndex2', 'EffectRadiusIndex3', 'EffectApplyAuraName1', 'EffectApplyAuraName2',
    'EffectApplyAuraName3', 'EffectAmplitude1', 'EffectAmplitude2', 'EffectAmplitude3',
    'EffectMultipleValue1', 'EffectMultipleValue2', 'EffectMultipleValue3', 'EffectChainTarget1',
    'EffectChainTarget2', 'EffectChainTarget3', 'EffectItemType1', 'EffectItemType2', 'EffectItemType3',
    'EffectMiscValue1', 'EffectMiscValue2', 'EffectMiscValue3', 'EffectTriggerSpell1', 'EffectTriggerSpell2',
    'EffectTriggerSpell3', 'EffectPointsPerComboPoint1', 'EffectPointsPerComboPoint2',
    'EffectPointsPerComboPoint3', 'SpellVisual', 'SpellIconID', 'ActiveIconID', 'SpellPriority', 'SpellName',
    'SpellName2', 'SpellName3', 'SpellName4', 'SpellName5', 'SpellName6', 'SpellName7', 'SpellName8',
    'Rank1', 'Rank2', 'Rank3', 'Rank4', 'Rank5', 'Rank6', 'Rank7', 'Rank8', 'ManaCostPercentage',
    'StartRecoveryCategory', 'StartRecoveryTime', 'MaxTargetLevel', 'SpellFamilyName', 'SpellFamilyFlags',
    'MaxAffectedTargets', 'DmgClass', 'PreventionType', 'StanceBarOrder', 'DmgMultiplier1', 'DmgMultiplier2',
    'DmgMultiplier3', 'MinFactionId', 'MinReputation', 'RequiredAuraVision', 'IsServerSide',
    'AttributesServerside']
ITEM_COLUMNS = ['entry', 'class', 'subclass', 'name', 'displayid', 'Quality', 'Flags', 'BuyCount', 'BuyPrice', 'SellPrice',
    'InventoryType', 'AllowableClass', 'AllowableRace', 'ItemLevel', 'RequiredLevel', 'RequiredSkill',
    'RequiredSkillRank', 'requiredspell', 'requiredhonorrank', 'RequiredCityRank',
    'RequiredReputationFaction', 'RequiredReputationRank', 'maxcount', 'stackable', 'ContainerSlots',
    'stat_type1', 'stat_value1', 'stat_type2', 'stat_value2', 'stat_type3', 'stat_value3', 'stat_type4',
    'stat_value4', 'stat_type5', 'stat_value5', 'stat_type6', 'stat_value6', 'stat_type7', 'stat_value7',
    'stat_type8', 'stat_value8', 'stat_type9', 'stat_value9', 'stat_type10', 'stat_value10', 'dmg_min1',
    'dmg_max1', 'dmg_type1', 'dmg_min2', 'dmg_max2', 'dmg_type2', 'dmg_min3', 'dmg_max3', 'dmg_type3',
    'dmg_min4', 'dmg_max4', 'dmg_type4', 'dmg_min5', 'dmg_max5', 'dmg_type5', 'armor', 'holy_res',
    'fire_res', 'nature_res', 'frost_res', 'shadow_res', 'arcane_res', 'delay', 'ammo_type',
    'RangedModRange', 'spellid_1', 'spelltrigger_1', 'spellcharges_1', 'spellppmRate_1', 'spellcooldown_1',
    'spellcategory_1', 'spellcategorycooldown_1', 'spellid_2', 'spelltrigger_2', 'spellcharges_2',
    'spellppmRate_2', 'spellcooldown_2', 'spellcategory_2', 'spellcategorycooldown_2', 'spellid_3',
    'spelltrigger_3', 'spellcharges_3', 'spellppmRate_3', 'spellcooldown_3', 'spellcategory_3',
    'spellcategorycooldown_3', 'spellid_4', 'spelltrigger_4', 'spellcharges_4', 'spellppmRate_4',
    'spellcooldown_4', 'spellcategory_4', 'spellcategorycooldown_4', 'spellid_5', 'spelltrigger_5',
    'spellcharges_5', 'spellppmRate_5', 'spellcooldown_5', 'spellcategory_5', 'spellcategorycooldown_5',
    'bonding', 'description', 'PageText', 'LanguageID', 'PageMaterial', 'startquest', 'lockid', 'Material',
    'sheath', 'RandomProperty', 'block', 'itemset', 'MaxDurability', 'area', 'Map', 'BagFamily',
    'ScriptName', 'DisenchantID', 'FoodType', 'minMoneyLoot', 'maxMoneyLoot', 'Duration', 'ExtraFlags']

# Spell.dbc (1.12.1, 173 fields): where the spell_template columns sit
CREATURE_COLUMNS = ['Entry', 'Name', 'SubName', 'MinLevel', 'MaxLevel', 'DisplayId1', 'DisplayId2', 'DisplayId3',
                    'DisplayId4', 'DisplayIdProbability1', 'DisplayIdProbability2', 'DisplayIdProbability3',
                    'DisplayIdProbability4', 'Faction', 'Scale', 'Family', 'CreatureType', 'InhabitType',
                    'RegenerateStats', 'RacialLeader', 'NpcFlags', 'UnitFlags', 'DynamicFlags', 'ExtraFlags',
                    'CreatureTypeFlags', 'StaticFlags1', 'StaticFlags2', 'StaticFlags3', 'StaticFlags4', 'SpeedWalk',
                    'SpeedRun', 'Detection', 'CallForHelp', 'Pursuit', 'Leash', 'Timeout', 'UnitClass', 'Rank',
                    'HealthMultiplier', 'PowerMultiplier', 'DamageMultiplier', 'DamageVariance', 'ArmorMultiplier',
                    'ExperienceMultiplier', 'StrengthMultiplier', 'AgilityMultiplier', 'StaminaMultiplier',
                    'IntellectMultiplier', 'SpiritMultiplier', 'MinLevelHealth', 'MaxLevelHealth', 'MinLevelMana',
                    'MaxLevelMana', 'MinMeleeDmg', 'MaxMeleeDmg', 'MinRangedDmg', 'MaxRangedDmg', 'Armor',
                    'MeleeAttackPower', 'RangedAttackPower', 'MeleeBaseAttackTime', 'RangedBaseAttackTime',
                    'DamageSchool', 'MinLootGold', 'MaxLootGold', 'LootId', 'PickpocketLootId', 'SkinningLootId',
                    'KillCredit1', 'KillCredit2', 'MechanicImmuneMask', 'SchoolImmuneMask', 'ResistanceHoly',
                    'ResistanceFire', 'ResistanceNature', 'ResistanceFrost', 'ResistanceShadow', 'ResistanceArcane',
                    'PetSpellDataId', 'MovementType', 'TrainerType', 'TrainerSpell', 'TrainerClass', 'TrainerRace',
                    'TrainerTemplateId', 'VendorTemplateId', 'GossipMenuId', 'InteractionPauseTimer', 'CorpseDecay',
                    'SpellList', 'CharmedSpellList', 'StringId1', 'StringId2', 'EquipmentTemplateId', 'Civilian',
                    'AIName', 'ScriptName', 'DamageMultiplierOLD', 'DamageVarianceOLD']

DBC_FIELD = {'AuraInterruptFlags': 22, 'Dispel': 4, 'Mechanic': 5, 'Category': 2, 'CategoryRecoveryTime': 20, 'Stances': 11, 'ProcFlags': 24, 'ProcCharges': 26, 'ProcChance': 25, 'RecoveryTime': 19, 'DurationIndex': 30, 'StackAmount': 39, 'RequiresSpellFocus': 15, 'Totem1': 40, 'Reagent1': 42, 'Reagent2': 43, 'ReagentCount1': 50, 'ReagentCount2': 51, 'SpellVisual': 115,
             'SpellIconID': 117, 'School': 1, 'Attributes': 6, 'AttributesEx': 7, 'AttributesEx3': 9, 'CastingTimeIndex': 18, 'InterruptFlags': 21, 'PowerType': 31,
             'ManaCost': 32, 'RangeIndex': 36, 'EquippedItemClass': 58, 'EquippedItemSubClassMask': 59,
             'EquippedItemInventoryTypeMask': 60, 'SpellFamilyName': 160,
             'SpellFamilyFlags': 161, 'DmgClass': 164, 'StartRecoveryCategory': 157, 'StartRecoveryTime': 158}
SQL_ONLY = ('copy_effect1_to_2', 'tooltip')
for _i, _g in enumerate(EFFECT_GROUPS[:-1]):
    for _k in (1, 2, 3):
        DBC_FIELD['%s%d' % (_g, _k)] = 61 + _i * 3 + (_k - 1)
for _k in (1, 2, 3):
    DBC_FIELD['DmgMultiplier%d' % _k] = 166 + _k
DBC_NAME, DBC_RANK, DBC_DESCRIPTION, DBC_TOOLTIP = 120, 129, 138, 147
DBC_TARGET_AURA_STATE = 17
EXECUTE_RANKS = (5308, 20658, 20660, 20661, 20662)


def sql_str(s):
    return "'" + s.replace('\\', '\\\\').replace("'", "\\'") + "'"


# ------------------------------------------------------------------ server SQL
def clone(table, key, new_id, source_id, columns):
    rest = [c for c in columns if c != key]
    cols = ', '.join('`%s`' % c for c in rest)
    return ('DELETE FROM `%s` WHERE `%s` = %d;\n' % (table, key, new_id) +
            'INSERT INTO `%s` (`%s`, %s) SELECT %d, %s FROM `%s` WHERE `%s` = %d;\n'
            % (table, key, cols, new_id, cols, table, key, source_id))


def spell_sql():
    out = []
    for sid, source, name, text, changes in SPELLS:
        out.append(clone('spell_template', 'Id', sid, source, SPELL_COLUMNS))
        sets = ['`SpellName` = %s' % sql_str(name)]
        if changes.get('copy_effect1_to_2'):
            sets += ['`%s2` = `%s1`' % (g, g) for g in EFFECT_GROUPS]
        sets += ['`%s` = %d' % (k, v) for k, v in changes.items() if k not in SQL_ONLY]
        out.append('UPDATE `spell_template` SET %s WHERE `Id` = %d;\n' % (', '.join(sets), sid))
    for sid, changes in SPELL_EDITS.items():
        out.append('UPDATE `spell_template` SET %s WHERE `Id` = %d;\n'
                   % (', '.join('`%s` = %d' % kv for kv in changes.items()), sid))
    for sid, name in NAME_EDITS.items():
        out.append('UPDATE `spell_template` SET `SpellName` = %s WHERE `Id` = %d;\n' % (sql_str(name), sid))
    # epic first, so a regular mount raised to 149 is not raised again
    for old, new in sorted(MOUNT_SPEED.items(), reverse=True):
        out.append('UPDATE `spell_template` SET `EffectBasePoints2` = %d WHERE `EffectApplyAuraName2` = %d AND '
                   '`EffectBasePoints2` = %d AND %d IN (`EffectApplyAuraName1`, `EffectApplyAuraName3`);\n'
                   % (new, MOUNT_SPEED_AURA, old, MOUNT_AURA))
    return ''.join(out)


def spells_sql(slots):
    """item_template columns for the five item spells: (spell, trigger, ppm, charges)"""
    sets = []
    for n in range(1, 6):
        spell, trigger, ppm, charges = slots[n - 1] if n <= len(slots) else (0, 0, 0, 0)
        sets.append('`spellid_%d` = %d, `spelltrigger_%d` = %d, `spellppmRate_%d` = %s, `spellcharges_%d` = %d, '
                    '`spellcooldown_%d` = -1, `spellcategory_%d` = 0, `spellcategorycooldown_%d` = -1'
                    % (n, spell, n, trigger, n, ppm, n, charges, n, n, n))
    return ', '.join(sets)


def stats_sql(stats):
    sets = []
    for n in range(1, 11):
        t, v = stats[n - 1] if n <= len(stats) else (0, 0)
        sets.append('`stat_type%d` = %d, `stat_value%d` = %d' % (n, t, n, v))
    return ', '.join(sets)


def item_sql():
    out = []
    # the Unfinished Sword of Mastery: Linken's reward, now epic, in Quel'Serrar's shape
    out.append('UPDATE `item_template` SET `name` = %s, `Quality` = 4, `displayid` = %d, `ItemLevel` = 70, '
               '`dmg_min1` = 120, `dmg_max1` = 160, `dmg_type1` = 0, `delay` = 2600, `DisenchantID` = 0, '
               '`MaxDurability` = 125, %s, %s, `description` = %s WHERE `entry` = %d;\n'
               % (sql_str('Unfinished Sword of Mastery'), UNFINISHED_LOOK,
                  stats_sql([(AGI, 15), (STR, 15), (INT, 15), (SPI, 15), (STA, 15)]),
                  spells_sql([(40006, 2, 2.0, 0),                 # holy light, 75-150
                              (EXTRA_ATTACKS, 2, 1.15, 0),        # 2 extra attacks, about 5% of swings
                              (40001, 0, 0, -1)]),                # use: forge it with Quel'Serrar (used up)
                  sql_str("Linken's blade, waiting for a worthy steel to make it whole."), UNFINISHED))
    # the Sword of Mastery, made from the Grand Marshal's Longsword's row
    out.append(clone('item_template', 'entry', MASTERY, GRAND_MARSHAL_LONGSWORD, ITEM_COLUMNS))
    out.append('UPDATE `item_template` SET `name` = %s, `Quality` = 5, `Flags` = 0, `displayid` = %d, '
               '`ItemLevel` = 80, `RequiredLevel` = 60, `requiredhonorrank` = 0, `RequiredCityRank` = 0, '
               '`RequiredReputationFaction` = 0, `RequiredReputationRank` = 0, `AllowableClass` = -1, '
               '`AllowableRace` = -1, `BuyPrice` = 0, `SellPrice` = 250000, `bonding` = 1, `maxcount` = 1, '
               '`dmg_min1` = 138, `dmg_max1` = 207, `dmg_type1` = 0, `delay` = 2900, `MaxDurability` = 125, '
               '`DisenchantID` = 0, %s, %s, `description` = %s WHERE `entry` = %d;\n'
               % (sql_str('Sword of Mastery'), MASTERY_LOOK,
                  stats_sql([(STR, 25), (AGI, 25), (STA, 25), (INT, 25), (SPI, 25)]),
                  spells_sql([(40004, 1, 0, 0),                  # 2% hit, melee and spells
                              (40005, 1, 0, 0),                  # 2% crit, melee and spells (heals too)
                              (40002, 2, 2.0, 0),                # holy light, 150-300
                              (EXTRA_ATTACKS, 2, 3.1, 0)]),      # 2 extra attacks: 15% of swings at 2.90
                  sql_str("Linken's courage and Quel'Serrar's steel, made one."), MASTERY))
    # the Scarlet Warhorse: its ridden creature, its model's size, and its reins
    out.append('DELETE FROM `creature_model_info` WHERE `modelid` = %d;\n'
               'INSERT INTO `creature_model_info` (`modelid`, `bounding_radius`, `combat_reach`, `SpeedWalk`, `SpeedRun`, '
               '`gender`, `modelid_other_gender`, `modelid_alternative`) SELECT %d, `bounding_radius`, `combat_reach`, `SpeedWalk`, '
               '`SpeedRun`, `gender`, 0, 0 FROM `creature_model_info` WHERE `modelid` = %d;\n'
               % (SCARLET_HORSE_LOOK, SCARLET_HORSE_LOOK, WARHORSE_LOOK))
    out.append(clone('creature_template', 'Entry', SCARLET_HORSE_NPC, WARHORSE_NPC, CREATURE_COLUMNS))
    out.append('UPDATE `creature_template` SET `Name` = %s, `DisplayId1` = %d, `DisplayId2` = 0, `DisplayId3` = 0, '
               '`DisplayId4` = 0, `DisplayIdProbability1` = 100, `DisplayIdProbability2` = 0 WHERE `Entry` = %d;\n'
               % (sql_str('Scarlet Warhorse'), SCARLET_HORSE_LOOK, SCARLET_HORSE_NPC))
    out.append(clone('item_template', 'entry', SCARLET_HORSE_ITEM, WAR_STEED_BRIDLE, ITEM_COLUMNS))
    out.append('UPDATE `item_template` SET `name` = %s, `Quality` = 3, `ItemLevel` = 40, `RequiredLevel` = 40, '
               '`requiredhonorrank` = 0, `RequiredCityRank` = 0, `RequiredReputationFaction` = 0, '
               '`RequiredReputationRank` = 0, `requiredspell` = 0, `RequiredSkill` = 0, '
               '`RequiredSkillRank` = 0, `AllowableClass` = -1, `AllowableRace` = -1, `BuyPrice` = 0, `SellPrice` = 0, '
               '`bonding` = 1, `maxcount` = 1, %s, `description` = %s WHERE `entry` = %d;\n'
               % (sql_str('Reins of the Scarlet Warhorse'), spells_sql([(SCARLET_HORSE_SPELL, 0, 0, 0)]),
                  sql_str("Vesper's thanks: a crusader's charger, freed of its crusade."), SCARLET_HORSE_ITEM))
    # the Mirror Shield, made from the High Warlord's Shield Wall's row
    out.append(clone('item_template', 'entry', MIRROR_SHIELD, HIGH_WARLORDS_SHIELD_WALL, ITEM_COLUMNS))
    out.append('UPDATE `item_template` SET `name` = %s, `Quality` = 4, `displayid` = %d, `ItemLevel` = 78, '
               '`RequiredLevel` = 60, `requiredhonorrank` = 0, `RequiredCityRank` = 0, `RequiredReputationFaction` = 0, '
               '`RequiredReputationRank` = 0, `AllowableClass` = -1, `AllowableRace` = -1, `BuyPrice` = 0, '
               '`SellPrice` = 150000, `bonding` = 1, `maxcount` = 1, `armor` = 2500, `block` = 45, `DisenchantID` = 0, '
               '%s, %s, `description` = %s WHERE `entry` = %d;\n'
               % (sql_str('Mirror Shield'), MIRROR_SHIELD_LOOK,
                  stats_sql([(STR, 15), (AGI, 15), (STA, 15), (INT, 15), (SPI, 15)]),
                  spells_sql([(BLOCK_VALUE_30, 1, 0, 0), (BLOCK_CHANCE_5, 1, 0, 0), (DEFENSE_10, 1, 0, 0),
                              (MIRROR_LAST_STAND, 1, 0, 0), (MIRROR_REFLECTION, 1, 0, 0)]),
                  sql_str("Forged by a king from a dragon's cold and a Doom Lord's horn."), MIRROR_SHIELD))
    # the Tabard of Endless Steel, made from the Tabard of Flame's row
    out.append(clone('item_template', 'entry', STEEL_TABARD, TABARD_OF_FLAME, ITEM_COLUMNS))
    out.append('UPDATE `item_template` SET `name` = %s, `displayid` = %d, `bonding` = 1, `maxcount` = 1, '
               '`BuyPrice` = 0, `SellPrice` = 0, %s, `description` = %s WHERE `entry` = %d;\n'
               % (sql_str('Tabard of Endless Steel'), STEEL_TABARD_LOOK, spells_sql([(STEEL_TABARD_BUFF, 1, 0, 0)]),
                  sql_str('Steel that never stops.'), STEEL_TABARD))
    return ''.join(out)


def add_steel_tabard_display(rows, strings):
    """ItemDisplayInfo: the Tabard of Flame's row on the gray steel textures (STEEL_TABARD_LOOK)."""
    rows[:] = [r for r in rows if r[0] != STEEL_TABARD_LOOK]
    row = list(next(r for r in rows if r[0] == FLAME_TABARD_LOOK))
    row[0] = STEEL_TABARD_LOOK
    row[17] = add_string(strings, STEEL_TABARD_TEXTURES[0])        # TorsoUpper
    row[18] = add_string(strings, STEEL_TABARD_TEXTURES[1])        # TorsoLower
    rows.append(row)
    rows.sort(key=lambda r: r[0])


def write_sql():
    path = os.path.join(HERE, 'zelda-sql', '006_mastery.sql')
    edits = ''.join('UPDATE `item_template` SET %s WHERE `entry` = %d;\n'
                    % (', '.join('`%s` = %s' % (k, v) for k, v in cols.items()), entry)
                    for entry, cols in ITEM_EDITS.items())
    text = '-- Zelda of Warcraft: the Sword of Mastery (generated by build_mastery.py)\n' + spell_sql() + item_sql() + edits
    with open(path, 'w', newline='\n') as f:
        f.write(text)
    print('wrote', path, len(text), 'bytes')


# ------------------------------------------------------------------ client patch
def read_dbc(path):
    d = open(path, 'rb').read()
    magic, n, f, rs, ss = struct.unpack('<4s4I', d[:20])
    assert magic == b'WDBC' and rs == f * 4, path
    rows = [list(struct.unpack('<%dI' % f, d[20 + i * rs:20 + (i + 1) * rs])) for i in range(n)]
    return f, rows, bytearray(d[20 + n * rs:])


def add_string(strings, s):
    if not s:
        return 0
    off = len(strings)
    strings += s.encode() + b'\0'
    return off


def write_dbc(f, rows, strings):
    out = bytearray(b'WDBC' + struct.pack('<4I', len(rows), f, f * 4, len(strings)))
    for r in rows:
        out += struct.pack('<%dI' % f, *[v & 0xFFFFFFFF for v in r])
    return bytes(out + strings)


def patch_display(path):
    f, rows, strings = read_dbc(path)
    rows = [r for r in rows if r[0] != UNFINISHED_LOOK]     # rebuilding from an older patch-Z.MPQ
    byid = {r[0]: r for r in rows}
    row = list(byid[QUEL_SERRAR_LOOK])
    row[0] = UNFINISHED_LOOK
    row[22] = BLUE_GLOW
    rows.append(row)
    # helmets that showed the hair through them: the plate helms' usual hair-and-ears covering
    # (HelmetGeosetVisData, male / female, ItemDisplayInfo fields 12-13)
    for display, vis in HELM_HIDES_HAIR.items():
        byid[display][12], byid[display][13] = vis
    # the Mirror Shield: the Shield Wall's look on its own skin (mirror_shield.py)
    rows = [r for r in rows if r[0] != MIRROR_SHIELD_LOOK]
    row = list(byid[SHIELD_WALL_LOOK])
    row[0] = MIRROR_SHIELD_LOOK
    row[3] = add_string(strings, MIRROR_SHIELD_TEXTURE)
    rows.append(row)
    # the Tabard of Endless Steel's gray look
    add_steel_tabard_display(rows, strings)
    # the dungeon clears' Crystal Shards (shards.py)
    import shards
    shards.add_displays(rows, lambda text: add_string(strings, text))
    rows.sort(key=lambda r: r[0])
    return write_dbc(f, rows, strings)


def patch_creature_display(path):
    """CreatureDisplayInfo with the Scarlet Warhorse's look: the warhorse's row, its own skin."""
    f, rows, strings = read_dbc(path)
    assert f == 12, f
    rows = [r for r in rows if r[0] != SCARLET_HORSE_LOOK]
    row = list(next(r for r in rows if r[0] == WARHORSE_LOOK))
    row[0] = SCARLET_HORSE_LOOK
    row[6] = add_string(strings, SCARLET_HORSE_TEXTURE)     # texture variation 1, beside the model
    rows.append(row)
    rows.sort(key=lambda r: r[0])
    return write_dbc(f, rows, strings)


def patch_spell_visual(path):
    """SpellVisual with our impact-only visuals (IMPACT_ONLY_VISUALS): a stock visual's row without its
    precast and cast kits, so the caster plays nothing and only the target lights up."""
    f, rows, strings = read_dbc(path)
    assert f == 16, f
    rows = [r for r in rows if r[0] not in IMPACT_ONLY_VISUALS and r[0] not in CAST_ONLY_VISUALS
            and r[0] not in STATE_ONLY_VISUALS and r[0] not in KIT_VISUALS and r[0] not in MISSILE_VISUALS]
    byid = {r[0]: r for r in rows}
    for new_id, source in IMPACT_ONLY_VISUALS.items():
        row = list(byid[source])
        row[0] = new_id
        row[1] = row[2] = 0                                 # PrecastKit, CastKit: the caster's casting
        rows.append(row)
    for new_id, source in STATE_ONLY_VISUALS.items():
        row = list(byid[source])
        row[0] = new_id
        row[1] = row[2] = row[3] = 0                        # PrecastKit, CastKit, ImpactKit: only the state stays
        rows.append(row)
    for new_id, (source, kits) in KIT_VISUALS.items():
        row = list(byid[source])
        row[0] = new_id
        row[1:7] = kits
        rows.append(row)
    for new_id, (source, impact, missile) in MISSILE_VISUALS.items():
        row = list(byid[source])
        row[0], row[3], row[7] = new_id, impact, missile    # ImpactKit, MissileModel
        rows.append(row)
    for new_id, (source, cast_kit) in CAST_ONLY_VISUALS.items():
        row = list(byid[source])
        row[0] = new_id
        row[1], row[2] = 0, cast_kit                        # PrecastKit, CastKit
        row[3:7] = [0, 0, 0, 0]                             # ImpactKit, StateKit, StateDoneKit, ChannelKit
        rows.append(row)
    rows.sort(key=lambda r: r[0])
    return write_dbc(f, rows, strings)


def patch_spell_visual_kit(path):
    """SpellVisualKit with our own kits (KITS). The table must be the newest one (patch.MPQ's, as the server's data/dbc has it)."""
    f, rows, strings = read_dbc(path)
    assert f == 35 and len(rows) >= 1772, (f, len(rows))
    rows = [r for r in rows if r[0] not in KITS]
    byid = {r[0]: r for r in rows}
    for new_id, (source, changes) in KITS.items():
        row = list(byid[source]); row[0] = new_id
        for k, v in changes.items(): row[k] = v
        if source == 989:
            at = next(k for k in range(19, 35) if row[k] == 0x3F000000)     # the see-through half (proc 14)
            row[at] = struct.unpack('<I', struct.pack('<f', GHOST_ALPHA))[0]
        rows.append(row)
    return write_dbc(f, rows, strings)


def patch_spells(path):
    f, rows, strings = read_dbc(path)
    assert f == 173, f
    ours = {sp[0] for sp in SPELLS}
    rows = [r for r in rows if r[0] not in ours]          # rebuilding from an older patch-Z.MPQ
    byid = {r[0]: r for r in rows}
    top = max(byid)
    # Execute can be pressed on any target: the server allows it under 20% health or at full rage
    for rank in EXECUTE_RANKS:
        byid[rank][DBC_TARGET_AURA_STATE] = 0
    for sid, changes in SPELL_EDITS.items():
        for k, v in changes.items():
            byid[sid][DBC_FIELD[k]] = v & 0xFFFFFFFF
    for sid, source, name, text, changes in SPELLS:
        assert sid > top, sid
        row = list(byid[source])
        row[0] = sid
        if changes.get('copy_effect1_to_2'):
            for g in EFFECT_GROUPS:
                a = DBC_FIELD['%s1' % g]
                row[a + 1] = row[a]
        for k, v in changes.items():
            if k not in SQL_ONLY:
                row[DBC_FIELD[k]] = v & 0xFFFFFFFF
                if k == 'SpellFamilyFlags':
                    row[DBC_FIELD[k] + 1] = 0           # the flags' upper half
        row[DBC_NAME] = add_string(strings, name)
        row[DBC_RANK] = 0
        row[DBC_DESCRIPTION] = add_string(strings, text)
        row[DBC_TOOLTIP] = add_string(strings, changes['tooltip']) if 'tooltip' in changes else 0
        rows.append(row)
    for sid, name in NAME_EDITS.items():
        byid[sid][DBC_NAME] = add_string(strings, name)
    for sid, text in DESCRIPTION_EDITS.items():
        byid[sid][DBC_DESCRIPTION] = add_string(strings, text)
    aura = DBC_FIELD['EffectApplyAuraName1']
    bp2 = DBC_FIELD['EffectBasePoints2']
    for row in rows:
        if row[aura + 1] == MOUNT_SPEED_AURA and MOUNT_AURA in (row[aura], row[aura + 2]) and row[bp2] in MOUNT_SPEED:
            row[bp2] = MOUNT_SPEED[row[bp2]]
    return write_dbc(f, rows, strings)


def build_patch(display_dbc, spell_dbc, out_mpq, shard_icon=None, creature_display_dbc=None, warhorse_blp=None,
                spell_visual_dbc=None, shield_wall_blp=None):
    """patch-Z.MPQ; with the stock CreatureDisplayInfo.dbc and WarHorse.blp also the Scarlet Warhorse,
    whose CreatureDisplayInfo.dbc the server needs too (written beside out_mpq)."""
    import mpq
    import shards
    files = {'DBFilesClient\\ItemDisplayInfo.dbc': patch_display(display_dbc),
             'DBFilesClient\\Spell.dbc': patch_spells(spell_dbc)}
    if shard_icon:
        files.update(shards.icon_files(open(shard_icon, 'rb').read()))
    if creature_display_dbc and warhorse_blp:
        import scarlet_horse
        dbc = patch_creature_display(creature_display_dbc)
        files['DBFilesClient\\CreatureDisplayInfo.dbc'] = dbc
        skin = open(warhorse_blp, 'rb').read()
        # the stock WarHorse.blp is recoloured; a ZeldaScarletWarHorse.blp (from an earlier patch-Z) is taken as is
        if not os.path.basename(warhorse_blp).lower().startswith(SCARLET_HORSE_TEXTURE.lower()):
            skin = scarlet_horse.build(skin)
        files['Creature\\WarHorse\\%s.blp' % SCARLET_HORSE_TEXTURE] = skin
        server = os.path.join(os.path.dirname(os.path.abspath(out_mpq)), 'server-CreatureDisplayInfo.dbc')
        with open(server, 'wb') as fh:
            fh.write(dbc)
        print('wrote', server)
    if spell_visual_dbc:
        files['DBFilesClient\\SpellVisual.dbc'] = patch_spell_visual(spell_visual_dbc)
    if shield_wall_blp:
        import mirror_shield
        files['Item\\ObjectComponents\\Shield\\%s.blp' % MIRROR_SHIELD_TEXTURE] = \
            mirror_shield.build(open(shield_wall_blp, 'rb').read())
    mpq.write_archive(out_mpq, files)
    print('wrote', out_mpq, os.path.getsize(out_mpq), 'bytes')


if __name__ == '__main__':
    write_sql()
    if len(sys.argv) in (4, 5, 7, 8, 9):
        build_patch(*sys.argv[1:])
