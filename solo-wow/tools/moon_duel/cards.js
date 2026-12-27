// The 72 cards: names, the game's icon for each (used by card_sheet.py and later by the game), and what each kind does.
const RANK = ['', 'Ace', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven', 'Eight'];
const RARITY = ['Practice', 'Common', 'Uncommon', 'Rare', 'Epic', 'Legendary'], RCOL = ['#a39a86', '#e9e4d8', '#3fd13f', '#4a9bff', '#b767ff', '#ff9a2e'];
const INFO = {
  practice: { c: '#5b5346', l: '#e6dcc4', name: 'Practice', does: 'No power. The Faire lends you these for the numbers you miss.', where: 'Lent by the Faire' },
  beasts: { c: '#7a3f1c', l: '#ffc27a', name: 'Beasts', does: 'Counts 1 more if you won the last moon.', where: 'Drops from enemies, 10% of the time',
    hint: 'Tusks dig where the pumpkins grow, south of the king\u2019s road.', cards: ['Boar|Ability_Hunter_Pet_Boar', 'Wolf|Ability_Hunter_Pet_Wolf', 'Crocolisk|Ability_Hunter_Pet_Crocolisk', 'Lion|Ability_Hunter_Pet_Cat', 'Raptor|Ability_Hunter_Pet_Raptor', 'Gorilla|Ability_Hunter_Pet_Gorilla', 'Wind Serpent|Ability_Hunter_Pet_WindSerpent', 'Great Bear|Ability_Hunter_Pet_Bear'] },
  wild: { c: '#1f6137', l: '#b6f0a6', name: 'Wild', does: 'Counts 1 more if you lost the last moon.', where: 'Drops from enemies, 10% of the time',
    hint: 'What walks on roots guards it, under trees that glow at night.', cards: ['Thorns|Spell_Nature_Thorns', 'Healing Leaf|Spell_Nature_HealingTouch', 'Strangling Vines|Spell_Nature_StrangleVines', 'Young Branch|Spell_Nature_NatureTouchGrow', 'Moon Leaf|Spell_Nature_Preservation', 'Night Owl|Spell_Nature_Sentinal', 'Angry Tree|Spell_Nature_NaturesWrath', 'Falling Star|Spell_Nature_StarFall'] },
  warlords: { c: '#7d1c1c', l: '#ffb1a0', name: 'Warlords', does: 'Wins every tie.', where: 'Sold once by one vendor in the world',
    hint: 'A smith who sells to both sides keeps it under the counter.', cards: ['Recruit|Ability_SteelMelee', 'Duelist|Ability_Parry', 'Shield Bearer|Ability_Warrior_DefensiveStance', 'Headsman|Ability_Warrior_SavageBlow', 'Hammer Guard|Ability_ThunderBolt', 'Blade Master|Ability_DualWield', 'War Crier|Ability_Warrior_WarCry', 'Mountain King|Ability_Racial_Avatar'] },
  elementals: { c: '#1d4a86', l: '#a9dcff', name: 'Elementals', does: 'When it wins, it also takes 1 point from the other player.', where: 'Sold once by one vendor in the world',
    hint: 'Buy it where it is always cold and the ale is warm.', cards: ['Frost Wisp|Spell_Frost_Wisp', 'Living Flame|Spell_Fire_Fire', 'Whirlwind|Spell_Nature_EarthBind', 'Storm Shield|Spell_Nature_LightningShield', 'Great Wave|Spell_Frost_SummonWaterElemental', 'Earthquake|Spell_Nature_Earthquake', 'Volcano|Spell_Fire_Volcano', 'Lava Lord|Spell_Fire_LavaSpawn'] },
  portals: { c: '#4b2a86', l: '#d9b8ff', name: 'Portals', does: 'When it loses, 2 points still come through to you.', where: 'In a well-hidden Darkmoon chest',
    hint: 'Behind falling water, where the river forgets its name.', cards: ['Blink|Spell_Arcane_Blink', 'Moonglade|Spell_Arcane_TeleportMoonglade', 'Ironforge|Spell_Arcane_PortalIronForge', 'Thunder Bluff|Spell_Arcane_PortalThunderBluff', 'Darnassus|Spell_Arcane_PortalDarnassus', 'Stormwind|Spell_Arcane_PortalStormWind', 'Undercity|Spell_Arcane_PortalUnderCity', 'Twisting Nether|Spell_Nature_AstralRecalGroup'] },
  undead: { c: '#38474a', l: '#c9efe4', name: 'Undead', does: 'When it loses, it comes back to your hand once.', where: 'In a well-hidden Darkmoon chest',
    hint: 'Count the graves. One more than there should be.', cards: ['Grave Hand|Spell_Shadow_AnimateDead', 'Skeleton|Spell_Shadow_RaiseDead', 'Ghoul|Ability_GhoulFrenzy', 'Banshee|Spell_Shadow_Haunting', 'Abomination|Spell_Shadow_AbominationExplosion', 'Black Plague|Spell_Shadow_BlackPlague', 'Bone Reaper|Spell_Shadow_DeathScream', 'Death Charger|Ability_Mount_Undeadhorse'] },
  dragons: { c: '#8a5a0c', l: '#ffe48c', name: 'Dragons', does: 'When it wins, you get 2 more points.', where: 'Won from a card master in the world',
    hint: 'A master plays where the air smells of ash.', cards: ['Hatchling|Spell_Shadow_ImpPhaseShift', 'Dragon Scale|Spell_Nature_SpiritArmor', 'Green Breath|Spell_Nature_CorrosiveBreath', 'Frost Breath|Spell_Frost_FreezingBreath', 'Fire Breath|Spell_Fire_Fireball', 'Dragon\u2019s Eye|Ability_EyeOfTheOwl', 'Fire Storm|Spell_Fire_SelfDestruct', 'Elder Dragon|INV_Misc_Head_Dragon_01'] },
  demons: { c: '#5d1550', l: '#ffa9e6', name: 'Demons', does: 'The other player\u2019s next card counts 1 less.', where: 'Won from a card master in the world',
    hint: 'A master plays where nothing grows and the ground is green.', cards: ['Imp|Spell_Shadow_SummonImp', 'Voidwalker|Spell_Shadow_SummonVoidWalker', 'Succubus|Spell_Shadow_SummonSuccubus', 'Felhunter|Spell_Shadow_SummonFelHunter', 'Dreadlord|Spell_Shadow_AntiShadow', 'Infernal|Spell_Shadow_SummonInfernal', 'Doomguard|Spell_Shadow_Metamorphosis', 'Pit Lord|Spell_Shadow_CurseOfTounges'] },
  heroes: { c: '#5a3a10', l: '#ffd66b', name: 'Heroes', does: 'Each hero has his own power. Only one in a deck.', where: 'At the end of the hero\u2019s own long quest chain',
    hint: 'His story must be told to the end, and then he will test you himself.', cards: ['Durotan|Ability_Mount_WhiteDireWolf', 'Grom Hellscream|Ability_Warrior_Challange', 'Orgrim Doomhammer|Ability_Warrior_DecisiveStrike', 'Uther the Lightbringer|Spell_Holy_SealOfMight', 'Alexandros Mograine|Spell_Holy_SealOfFury', 'Anduin Lothar|Ability_Warrior_OffensiveStance', 'Illidan Stormrage|Ability_UpgradeMoonGlaive', 'Medivh|Spell_Nature_RavenForm'],
    powers: ['Beats any epic card.', 'Counts 1 more for every moon you have lost.', 'When he wins, he takes 3 points from the other player.', 'When he loses, the moon waits and nobody gets it yet.', 'Counts 4 more against Undead and Demons.', 'Wins every tie, and your next card counts 2 more.', 'When he wins, you get 4 more points.', 'You see the other player\u2019s next card before you choose.'] },
};
const nameOf = c => c.kind === 'practice' ? 'Practice ' + RANK[c.rank] : INFO[c.kind].cards[c.rank - 1].split('|')[0];
const iconOf = c => c.kind === 'practice' ? 'INV_Misc_Ticket_Tarot_Stack_01' : INFO[c.kind].cards[c.rank - 1].split('|')[1];
const powerOf = c => c.kind === 'heroes' ? INFO.heroes.powers[c.rank - 1] : INFO[c.kind].does;
const HUNT = ['practice', 'beasts', 'wild', 'warlords', 'elementals', 'portals', 'undead', 'dragons', 'demons', 'heroes'];
// each kind's symbol: my own drawings, standing in for the guild tabard symbols of the game
const ART = {
  practice: '<path d="M50 24l9 22 24 1-19 15 7 23-21-13-21 13 7-23-19-15 24-1z"/>',
  beasts: '<ellipse cx="50" cy="72" rx="20" ry="16"/><ellipse cx="24" cy="51" rx="8" ry="11"/><ellipse cx="41" cy="37" rx="8" ry="12"/><ellipse cx="60" cy="37" rx="8" ry="12"/><ellipse cx="77" cy="51" rx="8" ry="11"/>',
  warlords: '<path d="M50 14l8 12v34H42V26z"/><path d="M30 60h40v7H30zM46 67h8v17h-8z"/><circle cx="50" cy="88" r="6"/>',
  elementals: '<path d="M58 14L28 56h18l-8 34 34-45H53z"/>',
  portals: '<path fill-rule="evenodd" d="M50 18c18 0 28 16 28 34S68 88 50 88 22 71 22 52s10-34 28-34zm0 10c-12 0-18 12-18 25s6 25 18 25 18-12 18-25-6-25-18-25z"/><path d="M50 38c8 0 11 8 11 15s-3 15-11 15c5-4 6-9 6-15s-1-11-6-15z"/>',
  wild: '<path d="M80 18C38 20 18 42 24 76c10-22 24-32 40-40-14 12-26 24-34 46l6 4c4-8 7-13 11-17 27 2 37-20 33-51z"/>',
  undead: '<path fill-rule="evenodd" d="M50 18c21 0 32 13 32 30 0 11-6 18-13 22v14H31V70c-7-4-13-11-13-22 0-17 11-30 32-30zM37 44a8 8 0 100 16 8 8 0 000-16zm26 0a8 8 0 100 16 8 8 0 000-16zm-13 16l-5 9h10z"/>',
  dragons: '<path fill-rule="evenodd" d="M8 50c12-22 28-30 42-30s30 8 42 30c-12 22-28 30-42 30S20 72 8 50zm42-22c-7 6-10 14-10 22s3 16 10 22c7-6 10-14 10-22s-3-16-10-22z"/><path d="M22 22l10 8-14 8zM78 22l-10 8 14 8zM50 6l7 10H43z"/>',
  demons: '<path fill-rule="evenodd" d="M22 16c2 14 8 20 16 22 8-3 16-3 24 0 8-2 14-8 16-22 10 20 6 34-4 42-2 16-12 28-24 32-12-4-22-16-24-32-10-8-14-22-4-42zm12 36l3 11 10-5zm32 0l-13 6 10 5z"/>',
  heroes: '<path d="M18 34l16 14 16-28 16 28 16-14-6 38H24zM24 77h52v9H24z"/>' };
