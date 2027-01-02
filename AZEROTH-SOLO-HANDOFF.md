# Azeroth Solo / Zelda of Warcraft — handoff for a new Claude chat

Paste this into a new chat (or point it at this file in the repo) to continue the project.
Written 2026-10-16. The previous chat lost its link to the PC after Claude was reinstalled.


## HOW TO INSTALL (read first) - the exact method every install has used

No shell on the PC: device_bash fails (the Claude desktop app's local workspace needs ~25 GB free on C:).
Everything is done by copying files with the remote-devices tools, into the one connected folder
E:\wow\New folder (connect only this folder).

Installed files on the PC:
- Server:  E:\wow\New folder\AzerothSolo\server\mangosd.exe (CMaNGOS classic + solo-wow/patches/solocraft.patch)
- Server SQL (applied at server start): E:\wow\New folder\AzerothSolo\server\zelda-sql\*.sql (e.g. 006_mastery.sql)
- Server conf: E:\wow\New folder\AzerothSolo\server\mangosd.conf (conf values override code defaults)
- Client:  E:\wow\New folder\ZeldaWoW\benilla.exe
- Addons:  E:\wow\New folder\ZeldaWoW\benilla-config\AddOns\ZeldaControls\*.lua (and ZeldaHUD)
- Client data: E:\wow\New folder\SoloCraft 1.12.1\Data\patch-Z.MPQ (Spell.dbc, SpellVisual.dbc, textures...)
- Logs: AzerothSolo\server\Server.log; ZeldaWoW\zelda-trace.txt (only with PLAY-ZELDA-DEBUG.bat)
- Saved scripts: E:\wow\New folder\Claude outputs\scripts\ (content_scripts_backup.zip, valemont_scripts_backup.zip,
  AZEROTH-SOLO-HANDOFF.md)

1. Build in the cloud workspace, never on the PC:
   - Repo: git clone sauckev05/hyrule-of-warcraft. Server code = cmangos-classic at SHA
     8ec338a1704e7dcb1c0213eb7ed58f9231ade40f with solo-wow/patches/solocraft.patch applied; edit there, then
     `git add -A && git diff --cached > solo-wow/patches/solocraft.patch` and check it with `git apply --check` on a
     clean checkout. Syntax-check a changed .cpp with g++ -fsyntax-only (include paths in the handoff).
   - Client (Benilla): `cargo +stable check -p benilla-app --no-default-features --offline` in zelda-wow/benilla.
   - Content: `python3 solo-wow/content/build_mastery.py` writes zelda-sql/006_mastery.sql;
     `python3 solo-wow/tools/rebuild_spells_local.py <installed patch-Z.MPQ (staged)> <out.MPQ>` refreshes patch-Z's
     Spell/SpellVisual.dbc; then compare old vs new DBC rows (string-aware) so only the intended rows changed.
   - Commit and push; GitHub Actions builds: build-solo-wow -> release azeroth-solo-latest
     (AzerothSolo-Windows.zip: SoloWoW/server/mangosd.exe + zelda-sql); build-zelda-wow -> release zelda-wow-latest
     (ZeldaWoW-Windows.zip: ZeldaWoW/benilla.exe + benilla-config/AddOns). Poll with
     `gh api repos/sauckev05/hyrule-of-warcraft/actions/runs` (gh run list fails), download with
     `gh api -H "Accept: application/octet-stream" repos/sauckev05/hyrule-of-warcraft/releases/assets/<id>`.
     Check the download contains the change (strings / md5) before installing.
2. Make sure the game and server are closed: device_stage_files Server.log; its last line must be "Halting process...".
3. Stage the files about to be replaced (device_stage_files) and md5 them; they must match the checksums the handoff
   lists as currently installed. Keep each staged mtimeMs.
4. Back up: copy each staged current file into /mnt/user-data/outputs/<task>/bak/ as <name>.before-<tag>
   (e.g. mangosd.before-step4.exe, 006_mastery.sql.before-step4, ZeldaControls.lua.before-step4.bak) and write it back
   beside the original with device_commit_files.
   - Files up to 25 MB: device_commit_files with stagedPath (must be under /mnt/user-data/outputs/).
   - Files over 25 MB (mangosd.exe ~27 MB, benilla.exe ~118 MB): first SendUserFile them (it returns a file_uuid),
     then device_commit_files with fileUuid.
5. Install: device_commit_files the new files over the originals, each with expectedMtimeMs = the staged mtimeMs
   (refuses if the file changed since staging; never force).
6. Verify: device_stage_files the installed files AND the backups again, md5 them, and compare with the built files.
   Report the checksums.
7. Save: append what changed + the new checksums + backup names to AZEROTH-SOLO-HANDOFF.md (repo, commit + push),
   add the changed scripts into content_scripts_backup.zip (stage the PC zip, add files, commit it back with
   expectedMtimeMs), commit the handoff to Claude outputs\scripts\ too, and update the checklist doc.
To undo an install: commit the .before-<tag> backup back over the file (same verify step).

## What this is

Two linked projects in the GitHub repo **sauckev05/hyrule-of-warcraft**:

- **Azeroth Solo** (`solo-wow/`): an offline, single-player WoW 1.12.1 server for Windows —
  CMaNGOS Classic + Playerbots + SoloCraft scaling, portable MariaDB, one-click scripts.
- **Zelda of Warcraft**: Zelda-style gameplay built into that server (core C++ patch + world
  database content + addons), played with the **Benilla** client (Rust, `zelda-wow/benilla`).

## How it is built (CI, GitHub Actions)

- `build-solo-wow.yml` (runs on push to `solo-wow/**`): jobs **server** (Windows, builds
  mangosd from CMaNGOS + `solo-wow/patches/solocraft.patch`), **database** (loads every
  `solo-wow/content/zelda-sql/*.sql` into a real world DB; fails on any SQL error) and
  **package**. Publishes release **azeroth-solo-latest**, asset `AzerothSolo-Windows.zip`.
  Pinned: CMANGOS_SHA 8ec338a1, PLAYERBOTS_SHA da4419af, CLASSICDB_SHA ec4f5961.
- Compile errors are pushed to branch `ci-logs-solo` (`errors.txt`); SQL errors to `ci-logs-solo-db`.
- `build-zelda-wow.yml`: builds the Benilla client, release **zelda-wow-latest** (`ZeldaWoW-Windows.zip`).
- Core changes: work in a CMaNGOS checkout at CMANGOS_SHA with the patch applied, then export
  with `git add -A && git diff --cached > solo-wow/patches/solocraft.patch`.
- Main Zelda core files: `src/game/Chat/ZeldaCommands.cpp/.h`,
  `src/game/AI/ScriptDevAI/scripts/world/zelda_companions.cpp`, plus hooks in Player.cpp,
  Unit.cpp, Creature.cpp, Spell*.cpp, LootMgr, World.cpp, AuctionHouseBot.cpp.
- Content generators (`solo-wow/content/`, Python) write `zelda-sql/`:
  `build_content.py`+`story.py` → 001_companions; `build_sets.py`+`sets.py` → 002_sets (+ ZeldaHUD
  setsdata.lua); `build_reagents.py` → 003; `build_vendors.py` → 004; 005_hosiery is now a
  removal script; `build_mastery.py` → 006_mastery (+ client patch-Z.MPQ);
  `build_warrior_gear.py` → 007_warrior_gear; 008_teleporters is hand-written;
  `build_dungeons.py` → 009_blackfathom and 011_wailing_caverns (needs a world dump without them);
  010_dungeon_teleports is generated once from mmaps-checked spots (see its header).
  The server applies changed SQL files at startup.
- `solo-wow/tools/mpq.py`: pure-Python MPQ reader/writer used to build `patch-Z.MPQ`.
  `build_mastery.py` can rebuild patch-Z.MPQ from the DBCs inside an existing patch-Z.MPQ (it also
  clears Execute's target aura state so the client lets it be pressed on any target).

## The PC (Windows, GTX 1060 6 GB)

- Everything is under `E:\wow\New folder\`:
  - `AzerothSolo\` — server: `server\mangosd.exe`, `server\mangosd.conf`, `server\aiplayerbot.conf`,
    `server\zelda-sql\`, `mariadb\`, `mariadb-data\`, `PLAY.bat`, `STOP.bat`, `UPDATE.bat`
  - `SoloCraft 1.12.1\` — the game client (patch files go in `Data\`)
  - `ZeldaWoW\benilla.exe` — the Benilla client; its addons are in `ZeldaWoW\benilla-config\AddOns\`
  - `_download\srvNN\` — downloaded server builds (UPDATE.bat copies the newest)
- Accounts: PLAYER (normal), ADMINISTRATOR (GM). Characters on PLAYER: **Kale** (main),
  **Ruuka** (orc shaman), **Morwenna** (undead priest), **Lianne** (human priest),
  **Faelenna** (night elf druid) — the four become level 25 with class spells on first login.
- Installed now: the 2026-10-17 build (see "Update 2026-10-16 evening" below). srv30 is kept as
  `server\mangosd.before-update.exe`.

## Update 2026-10-16 evening (installed)

- Rage gains halved from every source (`Zelda.RageGainRate`, 0.5; in Unit::ModifyPower).
- Kills inside dungeons and raids give half experience (`Zelda.DungeonXPRate`, 0.5; Player::GiveXP).
- Execute works on any target at full rage (`Zelda.FullRageExecute`); otherwise the server still
  wants the target under 20% (Spell::CheckCast). The client side is patch-Z.MPQ (Spell.dbc field 17).
- Two Kirin Tor portal mages (190670 Wizard's Sanctum basement, 190671 beside Archmage Ansirem
  Runeweaver outside sealed Dalaran) teleport between the two (008_teleporters).
- Blackfathom Deeps is level 30-35: enemies 30-34, bosses 31-35 (Aku'mai 35), world-drop tables of
  the new level, BFD-only boss drops raised by their boss's level change (009_blackfathom).
- Zora Treads (190716) drop from Aku'mai instead of Bazil Thredd; copies in bags/bank were removed
  once at startup (marker `once:zora-treads-bfd` in characters.ai_playerbot_db_store).
- Spin Attack always costs its full 50 rage: its own hits give no rage back (t_spinNoRage).
- Sword combo (Link's): right slash, left slash, special strike (Special1H/2H). The ZeldaControls
  addon keeps the combo count and lock (ZeldaControls_SwingTime: weapon speed x0.25, finisher
  x0.35) and sends `.zslash <step> <clientAnimates>`; the server (SlashDurationMs) enforces the same
  lock silently and sends the hits with HITINFO_NOACTION when the client animates. Benilla plays
  the swing via the `ZeldaSwingAnim(step, seconds)` Lua global (creature_anim/zelda_swing.rs; its
  per-race right/left variation table was measured from the 1.12 character models).
- Two-handed swings take 1.5x as long. Flurry no longer hastes a hero's auto attack; instead every
  combo swing is its percentage faster (ZeldaFlurryPercent / the addon's FlurryPercent). Slash/spin
  reach halved. (Standing still while swinging was tried and removed.)
- Normal and rare (non-elite) enemy creatures' melee/ranged attacks on heroes hit 3x
  (Zelda.EnemyMeleeDamageRate, now 4); see the 2026-10-24 notes for elites and dungeons.
- The red swing trail (a Heroic Strike SPELL_GO) is skipped for combo swings: its cast animation
  replaced the client-played combo swing.
- Charged attack by stance: Defensive Stance + shield = Shield Slam (spell 23922, damage = 75% of the shield
  armor) on enemies in front + 2 s stun (Charge Stun 7922, duration overridden); Berserker Stance =
  Leaping Strike (custom spell 40008 in 006_mastery/patch-Z, melee class, damage 2x attack power) on
  one enemy in front, the client playing Special2H (ZeldaSwingAnim step 4); otherwise Spin Attack.
- ZeldaHUD stats.lua: a Combat Stats panel beside the character sheet, filled from `.zstats`
  (server reply "ZSTATS:..." hidden from chat).
- Innkeeper dungeon list (gossip menu 50238): each entry teleports to that dungeon's meeting
  stone (dbscripts_on_gossip 900700-900718); WC/BFD list conditions follow their new levels.
- Wailing Caverns is level 28-33 (Mutanus 33), loot scaled; Zora Fin Pauldrons drop from Mutanus
  (moved from Agathelos, Razorfen Kraul).
- Wailing Caverns event fix (core, wailing_caverns.cpp): the Disciple's JustRespawned marks his event FAIL on spawn, so the intro (a /say at the entrance) never played; now each Fanglord death shows "Fanglords slain: N of 4" and the fourth tells every player to return to the Disciple at the entrance. The instance script also counts Fanglord deaths itself (OnCreatureDeath) besides their EventAI.
- Dungeon clears (core ZeldaClear*, content shards.py -> 012_dungeon_clears.sql + patch-Z): every
  dungeon/raid (SM and Dire Maul per wing, by position boxes in `zelda_dungeon_clear`) counts the
  hostile DB-spawned creatures it actually spawned (all its grids are force-loaded at instance
  creation; dead-on-load ones from saved respawn times). Killed creatures never respawn there
  (Zelda.DungeonNoRespawn, 30-day respawn). A counted enemy despawned alive counts as beaten.
  The client gets "ZDUNGEON:killed;total;name;raid" (hidden), ZeldaHUD dungeon.lua draws the bar
  under the minimap; click = `.zdungeon left` (nearest enemies still standing). 100% gives
  "Crystal Shard of <name>" (items 191100-191130, rare for dungeons, epic for raids, icons
  INV_Zelda_Shard_N in patch-Z, mail from Navi when bags are full), once per character
  (ai_playerbot_db_store key shard:<item>). One-time `once:retro-shards` mailed DM, Stockade,
  SFK, BFD, WC, RFK and Gnomeregan shards to the PLAYER account's non-hero characters.
- Dungeon map: inside a dungeon/raid, M (ToggleWorldMap, overridden in dungeon.lua) opens a big
  square map: a second Minimap frame (ZeldaDungeonMapView) and the Lua call ZeldaDungeonMap(on,
  zoom) put Benilla's minimap renderer in big mode (minimap/mod.rs ZeldaBigMap: radius 320/220/
  150/100 yd indoors, 1024 composite target, square mask, portal flood limited to the hero's
  floor, blips at corner-map size). MinimapCluster is hidden while it is open.
- Stances (warriors, Zelda.StanceWeapons): Berserker Stance Passive 7381 is +10% crit (006 +
  patch-Z). Taking Berserker Stance equips the best two-hander from the bags (or empties the
  hands); Defensive takes the best one-hander + shield (keeps a one-hander when there is no
  shield). Player::CanEquipItem refuses other weapons/shields in those stances
  (ZeldaStanceEquipBlocked). Leaping Strike now hits every enemy in front.
- Dual wield: the main hand deals half damage too (Zelda.DualWieldDamage, in
  Player::CalculateMinMaxDamage); the off hand keeps vanilla's 50%.
- Navi (190601) makes no creature sounds in Benilla (sound/mod.rs ZELDA_SILENT_ENTRIES).
- Personal crest (013_crest.sql, GuildHandler.cpp, ZeldaSetPersonalCrest, ZeldaHUD crest.lua, Benilla
  ui_tabard.rs TabardDesign.1): tabard vendors' option reads "Create crest."; without a guild the
  designer saves (10 g) a crest of one's own (ai_playerbot_db_store key 'crest'), sent to the client
  as hidden "ZCREST:a;b;c;d;e" (also on `.zcrest`, asked at world entry); Benilla paints it on our
  own tabard when we have no guild emblem. Guild Tabard 5976 is the Universal Tabard, 250 g.
- Installed 2026-10-23 (commit 31e5df44): benilla.exe, mangosd.exe, patch-Z.MPQ (2,038,192 bytes),
  ZeldaHUD dungeon.lua/toc, zelda-sql 006 + 012; backups *.before-clears.exe.
- Earlier ZeldaUpdate.zip (Sword of Mastery, warrior's world, Kokiri in the Stockade) is installed.
- Arena challenge (core ArenaUpdate in ZeldaCommands.cpp, content build_arena.py -> 014_arena.sql):
  Short John Mithril's Arena Grandmaster (7838) is twelve fights in the Gurubashi pit. Stage 1
  starts when a hero with no Arena Master trinket steps into the pit; later stages need 7838 taken
  (stage = trinkets + 1). Each stage spawns elite challengers (190960-190965, level = hero +
  bonus, health/damage scaled per stage, in batches), with champions on stages 4/7/9/11
  (190970-190972) and Grand Champion Zul'gor (190973) on 12. When all fall, the Arena Treasure
  Chest (179697, its loot always has an Arena Master) appears in the middle; once the trinket is
  looted a 10 s countdown starts the next stage. Leaving the pit or dying resets the run.
- Arena Grand Master (19024) has no use effect any more: when a blow would leave its wearer under
  10% health, Aura of Protection rises by itself and absorbs 750 (ZeldaModifyIncomingDamage,
  Zelda.ArenaGrandMasterCooldown 300 s).
- Navi heals 10% (Zelda.NaviHealPercent = 10) and her revive is custom spell 40009 "Navi's
  Light" (006 + patch-Z: clone of Use Soulstone 3026, 10% health/mana, resurrection visual 41).
- No chat window: ZeldaHUD chat.lua hides ChatFrame1-7, their tabs and the menu button, and
  shows skill-ups, system lines (not the hidden Z*: lines), loot, money, XP, reputation,
  whispers and NPC emotes in UIErrorsFrame in their chat colours. Enter still opens the chat box.
- Companion story rework (story.py): each girl hands the hero to the next at 30/40/50, and each
  chapter runs through her armor set's dungeons into raid attunements.
  Lyra: Deadmines 90102 ... Gath'Ilzogg 90105, Stockade 90112, Shadowfang 90113, -> Faelin 90114
  (30), Scarlet 90106, -> Helendis Riverhorn 90115 (50, starts the Onyxia chain 4182), LBRS 90107
  and UBRS 90108 at Morgan's Vigil, 90109 after The Great Masquerade (6403), Onyxia 90110 after
  Drakefire Amulet (6502), BWL 90111.
  Faelin (Astranaar): WC 90208, BFD 90203, RFK 90209, Gnomeregan 90210, -> Vesper 90211 (40);
  then Silithus 90205 (opens AQ) / AQ20 90206 / AQ40 90207 at Cenarion Hold. 90204 retired.
  Vesper (Sepulcher): SM Graveyard 90412, Library 90413, Armory 90414, Cathedral 90415, RFD 90403,
  -> Durza 90416 (50); Scholomance 90404, Stratholme 90405, -> Archmage Angela Dosantos 90417
  (casts 28006: the real Naxxramas flag 9378), Naxx 90406.
  Durza (Shadowprey): Uldaman 90309, ZF 90308, Maraudon 90303, Sunken Temple 90310, BRD 90304/90305
  at Kargath, -> Lothos Riftwaker 90311 (then the real Attunement to the Core 7848), Ragnaros
  90306. ZeldaAlternateQuestDone: BWL opens after 90110, Naxx after 90417, MC needs 7848.
- Stats (heroes all scale as warriors, Zelda.WarriorSpellStats): intellect gives spell power, 2 per
  point (Zelda.IntellectSpellPower; SpellBaseDamage/HealingBonusDone, magic schools); spirit gives
  spell crit at the warrior's agility-to-crit rate (UpdateSpellCritChance). Gear melee crit and hit
  (item-cast MOD_CRIT_PERCENT / MOD_HIT_CHANCE auras, any slot) also count for spells
  (Zelda.GearCritForSpells; ZeldaState.gearSpellCrit, m_modSpellHitChance). The Combat Stats panel
  shows Spell Power (ZSTATS field 11).
- Guard key (3): with a shield `.zshield on` raises it (80% less from the front, as before); with
  only a weapon it is a parry stance: every melee swing and melee ability from the front is parried
  (ZeldaParryHolds in RollMeleeOutcomeAgainst / MeleeSpellHitResult). Benilla `ZeldaGuardAnim(kind,
  held)` (creature_anim/zelda_swing.rs ZeldaGuard, driver.rs): a press plays ShieldBlock (24) or the
  weapon's parry (20-23); while held the clip stops at 40% (GUARD_POSE) and holds; release plays the
  rest, so a click plays the whole clip.
- Mana potions (spell category 4 with mana energize) give Potion Shield 40010 (absorb = the mana,
  20 s) instead of mana, drinkable at any mana (EffectEnergize, Spell::CheckCast); patch-Z rewrites
  the mana potion tooltips (DESCRIPTION_EDITS).
- Potion slot (ZeldaControls potion.lua): right-click a healing/mana potion in the bags to slot it
  (not drunk; not at vendor/bank/mail/AH/trade), key 6 (ZELDA_POTION, keys version 6) or a click
  drinks one; per-character in ZeldaControlsDB.potion.
- Mount slot (ZeldaControls mount.lua, key 7 ZELDA_MOUNT): right-click a mount item (generated list of
  every item whose spell has aura 78) to slot it; 7 sends `.zmount <item>` - the server dismounts
  when mounted, otherwise uses that bag item itself (CanUseItem, CastItemUseSpell).
- Key 8 (subscreen.lua ZELDA_INVENTORY): character sheet + all bags + key ring together. The key
  ring is always 16 slots (Benilla ui_items keyring_size; the server always had 16).
- Key 9 (ZELDA_SUBSCREEN): the Subscreen, one screen at a time - Spellbook, Talents, Quest Log,
  World Map, Main Menu - with a title bar; Left/Right arrows are rebound to ZELDA_SUB_PREV/NEXT
  while it is open (restored on close); 9 or Escape closes it. Keys version 7 adds 7/8/9 only.
- No action bar (ZeldaHUD actionbar.lua, enforced every 0.25 s): MainMenuBarArtFrame (art, micro
  and bag buttons), ActionButton1-12, the bonus/multi/pet bars are hidden; MainMenuExpBar sits at the
  bottom edge with ReputationWatchBar above it; ShapeshiftBarFrame is reparented under the buffs
  (TOPRIGHT -170, -125). Q / E (ZELDA_STANCE_PREV/NEXT, keys version 8) cycle the stances with wrap.
- Harder enemies: Zelda.EnemyMeleeDamageRate 4 (world normals), Zelda.EliteMeleeDamageRate 6 (tried 4 and 2 on 2026-11-21, back to 6; set in the PC mangosd.conf too; raids included since then). SoloCraft: since 2026-11-21 every dungeon and raid scales as a ten-player dungeon (ratio 0.5 in SoloCraftFactor), not by instance_template.maxPlayers
- 2026-11-20: every enemy blow and spell on the hero xN on top (Zelda.EnemyDamageRate; tried 3, 2, 1.5 - back to 1 = off, also set in the PC mangosd.conf): melee/ranged swings, weapon abilities, spells and DoTs; not raids, not Heavy Blow 40011 / Charged Bolt 40012 (ZeldaEnemyDamageMultiplier).
  (world elites/bosses), SoloCraft.DungeonHealth 0.65 / DungeonDamage 0.9 with raid exponents
  1.08 / 0.79 (raids as before). Heavy blows (ZeldaEnemyMechanics in ZeldaPlayerUpdate, one windup
  at a time per hero): enemies fighting the hero cast Heavy Blow 40011 (2 s Slam windup, dummy) in
  melee or, casters out of melee, Charged Bolt 40012; "winds up a heavy blow - raise your shield!"
  on screen. ZeldaHeavyBlowLands (EffectDummy): roll or out of reach = dodged; shield in front =
  blocked + 2 s stagger (7922); parry (melee) = parried + 1.5 s stagger; else 20/30/40% of max
  health (normal/elite/boss: Zelda.HeavyBlowNormal/Elite/Boss; boss = world boss or dungeon elite
  with HealthMultiplier >= 5) and a melee blow knocks down (5164). Intervals 14-20 / 9-14 / 7-10 s.
- Beedle: the 'end' spot beside each final boss is gone; where a creature spot 40-70 yd from the
  boss on its floor, on the way in, exists (16 dungeons/raids) Beedle stands there ('boss door'),
  elsewhere only the entrance and middle Beedles remain (dungeon_vendors.json, 004_vendors).
- No natural health regeneration for heroes, in or out of combat (Zelda.NaturalHealthRegen = 0,
  Player::RegenerateHealth skips the spirit regen); bandages, potions, food, Navi, set effects and
  health-regen auras from items still heal.
- Healing and mana potions: at most 10 of each kind, stacking to 10 (015_potion_limit.sql).
- Riding (016_mounts.sql): Apprentice Riding 400 g, regular mounts 50 g; epic training and mounts
  unchanged. Mount speeds (build_mastery MOUNT_SPEED, 006 + patch-Z Spell.dbc): every MOUNTED spell's
  MOD_INCREASE_MOUNTED_SPEED effect 2 goes 59 -> 149 (+150%) and 99 -> 199 (+200%).
- Reputation x10: Rate.Reputation.Gain = 10 (quests, kills); BattleGround::RewardReputationToTeam
  now follows the rate too.
- Honor: rank points never decay (Zelda.HonorRankDecay = 0, ObjectMgr::DistributeRankPoints), so
  ranks only go up.
- PvP rank rewards from rank 7 (requiredhonorrank >= 11, armor and weapons) are in
  zelda_removed_item (007_warrior_gear.sql, PVP_RANK_GEAR in build_warrior_gear.py): no vendor sells
  them, no loot or AH bot listing.
- Auction houses restock every in-game day (Zelda.AuctionDailyRestock, ZeldaGameDayIndex from
  Zelda.DayLengthMinutes): AuctionHouseBot::Update expires the bot's unbid auctions and refills
  (up to 900 sell passes).
- Pawnbroker Grizzle Pawnwick (190652, guids 9103101-7, npc_zelda_pawnbroker in
  zelda_companions.cpp, texts 902001/2): beside every potion goblin; gossip lists the newest 28 of
  everything sold since login (Player::AddItemToBuyBackSlot -> ZeldaRecordSold, keeps random
  property and permanent enchant), bought back for what the vendor paid; a normal buyback also
  takes it off the list; cleared at each login.
- Solo battlegrounds (Zelda.SoloBattlegrounds; ZeldaSoloBattleground in ZeldaPlayerUpdate, content
  build_battlegrounds.py -> 017_battlegrounds.sql): BattleGroundQueue starts in testing mode (one
  hero starts a battleground) and BattleGround::Update skips the premature finish. Inside, the
  cross-faction friendliness is lifted. Every 40-45 s each base sends a wave of elite soldiers
  (Stormpike 190980 / Frostwolf 190981, level = hero's) that march to the other base (their respawn
  coords are the enemy base, so after each fight they go on; idle ones are re-sent every 2 s), at
  most 32 alive. Warsong Gulch: Silverwing Warden 190982 / Warsong Warlord 190983 beside the flags;
  Arathi Basin: an Ironhide Brute 190984 (hostile to all) at each banner; guards come back 3 / 5 min
  after falling. Alterac Valley: waves from Vanndar to Drek'Thar and back, its own NPCs as usual.
- One-time gifts (Zelda.Gifts, default "Kale:6975"): Kale gets a Whirlwind Axe back (bags, else
  mail from Navi), marker gift:<item>.
- Potion goblin Fizzbang Bottlecork (190651, guids 9103001-7, build_vendors.py -> 004_vendors):
  healing and mana potions of every rank; beside Short John Mithril above the Gurubashi Arena pit,
  and between the alchemy vendors of the Stormwind, Ironforge, Darnassus, Orgrimmar, Thunder Bluff
  and Undercity alchemy shops.
- Armor set bonuses: new types 8 stun (% chance a melee hit stuns 1 s, Charge Stun 7922; not world
  bosses) and 9 weapon_flat (+N weapon damage via UNIT_MOD_DAMAGE_MAINHAND/OFFHAND TOTAL_VALUE, on
  the character sheet). Zora Scale (30): 2-piece +5 weapon damage, 6-piece 4% stun instead of
  knockback. Kokiri, Scarlet Crusade and Hylian Knight: their 5% weapon damage is +5 weapon damage.
  Set crit also counts as spell crit.

## What the Zelda layer does (current features)

Warrior-style combat for every class, Spin Attack with charge bar, boomerang, bow, shield
raise, dodge roll; run 1.3x, sprint 2x after 15 s running; faster swimming that slows as breath
runs out; Navi fairy companion (follows, 10% heal every 10 s in combat, self-revive at 10% every 5 min,
level-gated errand quests 90501-90515 with scaling rewards); four story companions (Lyra,
Faelin, Durza, Vesper) with quest chapters; four dungeon armor sets (levels 20/30/40/50,
100% boss drops, 2/3/6-piece bonuses: crit, crit damage, weapon damage, knockback, extra swing,
spin rage, heal on kill); heart pieces; Beedle vendors that repair inside dungeons and raids;
auto-sell junk and white gear at vendors; dungeon death releases you alive at the entrance at
5% health; dungeons reset when you leave; gathering loot x5, ore veins mine once; crafting
needs only your own profession's reagents; cross-faction friendly; auto-loot; bonus BoE in
treasure chests; quest items always drop. Settings are the `Zelda.*` lines in mangosd.conf.

## Removed on purpose (do not bring back)

The hosiery boutique and items (190900-190949, vendor 190660), and the AI-played characters
(Elara, Sylwen, Zagra, bot accounts RNDBOT0-2) with their Ollama/LLM chat. The server deletes
any leftovers at startup. AI chat is off (`AiPlayerbot.LLMEnabled = 0`); Ollama is still
installed on the PC with models in `E:\.ollama` (unused).

## Open items

- Lag / distorted view while running and turning the camera in Benilla: never diagnosed.
- Ideas discussed, not started: a custom raid built on an existing map (e.g. a Zelda-style
  temple on a copied dungeon map), and recolored item looks via patch-Z.MPQ.

## Update 2026-11-25: Galahad, the young hero (installed)

- Kale was renamed **Galahad** once at startup (core `once:galahad`): face 0, hair style 6 (geoset 7)
  in golden blond 6, clean shaven, same skin. Config name lists (Zelda.Gifts etc.) say Galahad.
- Human male *players* wear display 17560 (`build_hero.py`): HumanMaleHero.m2 (slimmer/younger body B
  on the same skeleton; every cloak draws the split cape 1504, lengthened to mid-calf), CreatureModelData
  2400, CreatureSoundData 2300, SoundEntries 20000-20088 = the voice sped up 26% with reverb under
  Sound\Character\ZeldaHero; young face 0 in all skins (CharSections). ChrRaces human male -> 17560
  (client patch-Z and the server's data\dbc ChrRaces/CreatureDisplayInfo/CreatureModelData;
  backups in data\dbc-before-hero). NPC humans are unchanged. Benilla's roll grunt uses the new voice.
- Each new spur stack plays the mount's idle call (`zelda_mount_sound`, 025, `build_mount_sounds.py`).
- Journeyman Riding (200% mounts, spell 33392) costs 2000 gold (016).
- Tuned (installed 2026-11-25 evening): the voice is dry (no reverb); facial hair style 0 for human
  male players is a bare face (see-through FacialLower/UpperHairHeroNone.blp); attachment points
  follow the slim skin, shoulder pads at 0.78 and the helm at 1.08 (one-key global-sequence scale
  tracks on bones 83/84/87); display 17560 scale 0.93 (shorter). Backups: patch-Z.before-herotune.MPQ.bak,
  data\dbc-before-hero\CreatureDisplayInfo.before-herotune.dbc.
- Then (installed): display scale 0.90 and the head, hair and helm at 0.97 (HERO_SCALE / HERO_HEAD in
  build_hero.py). Backups: patch-Z.before-herohead.MPQ.bak, CreatureDisplayInfo.before-herohead.dbc.
- Then (installed): shoulder pads at 0.90 (SHOULDER_PAD_SCALE; 0.86 before). Backups: patch-Z.before-shoulders.MPQ.bak, patch-Z.before-shoulders15.MPQ.bak.
- Then (installed): shoulder pads back to 1.0 (normal size); gauntlet cuffs 402-404 and boot tops 502-504
  pushed out 15% from the limb axis (ARMOUR_BULK; 25% before). Backups: patch-Z.before-armour.MPQ.bak, patch-Z.before-armour15.MPQ.bak.
- Then (installed): the cuff/boot bulk undone (ARMOUR_BULK 1.0); shoulder pads stay at 1.0.
  Backup of the 15% version: patch-Z.before-armourback.MPQ.bak.
- Spur fix (installed 2026-11-25 night, commit 4aa59f73): Benilla no longer starts the forward roll's
  dash when key 5 is pressed on a mount (it held the mount to roll speed for 0.65 s each spur);
  spur circles sit just above the enemy charge-up bar (spur.lua, anchored to ZeldaTargetAnchor);
  one spur drops every 3 sec (ZELDA_SPUR_DECAY_MS 3000). Backups: mangosd.before-spurfix.exe,
  benilla.before-spurfix.exe, spur.lua.before-spurfix.bak.
- Key 5 (installed 2026-11-25 night, bf5f3f22): ZeldaControls tracks the held movement keys; key 5
  rolls that way (back = .zflip 5, left/right = .zroll l|r 5, else .zroll f 5); in the saddle any
  key-5 press spurs; one spur every 1.5 s at most (ZELDA_SPUR_COOLDOWN_MS).
- Double jump (installed 2026-11-25 night, 2f3d175d): Benilla relaunches at jump speed on a second
  jump press in the air (once a flight; not mounted/swimming), sending a JUMP; the hero plays clip 155
  (port_flip.py: the night elf male's flipping JumpStart retargeted onto the human male, from 100 ms)
  via ZeldaSwingAnim step 7. Also: the face smoothed harder (young_face v2) and a smaller pointed nose
  (NOSE in build_hero.py). Backups: patch-Z.before-doublejump.MPQ.bak, benilla.before-doublejump.exe.
  Patch-Z is built locally: rebuild_hero.py (installed patch-Z of 2026-11-25 + build_hero files).
- Cloak and eyes (installed 2026-11-25 late, da492698): every cape is the full cloak A1 (build_hero
  CAPE_STYLE 'full': 1502 over the backs of the shoulders, narrower under them, to 0.40); the nose
  reshape skips the eyes (only uv u<0.1, v<0.9); key 5 + A/D side-rolls only with the right mouse
  button held (IsMouselooking). Backups: patch-Z.before-cloak.MPQ.bak, ZeldaControls.lua.before-cloak.bak.
- Then (installed): cloak T1 (CAPE_SHOULDER 0.34, CAPE_PROFILE: a gentle waist taper widening to the
  hem; T2 was the stronger hourglass). Backup: patch-Z.before-T1.MPQ.bak.
- Now (installed 2026-11-25, e079e857): cloak T2 (CAPE_SHOULDER 0.32, CAPE_PROFILE half-widths
  0.22 → 0.17 at the waist → 0.46 at the hem). patch-Z md5 14ab2470…; backup of T1:
  patch-Z.before-T2.MPQ.bak (b05fc6fa…).
- Now (installed 2026-11-25, 82685d2a): the full cloak with a worn hem, a scarf and thinner shoulders.
  - W3 hem: CAPE_TATTER, 6 deep uneven tears; tips at CAPE_FULL_BOTTOM 0.10. The T2 shape is kept down
    to CAPE_PROFILE_BOTTOM 0.40, then flares on (CAPE_FLARE). The hem border keeps its scale (CAPE_BORDER_V).
  - S1 scarf: CAPE_COWL, two wraps round the neck under the helm, over the cape's yoke at the back.
    Weighted to bones 22/48 and drawn in the cloak's submesh with the cape's texture.
  - N1 shoulders: CAPE_SHOULDER 0.29; CAPE_PROFILE starts 0.20, waist 0.165.
  - Both extras are added by _cape_extras: new vertices appended, one shared triangle list, 1502 repointed.
  - patch-Z md5 fbe89d32…; backup: patch-Z.before-N1.MPQ.bak (T2, 14ab2470…).
- Now (installed 2026-11-25, 0abcf898): the F3 scarf and N3 shoulders. These replace the S1 scarf and N1 shoulders; the W3 hem stays.
  - The scarf is CAPE_COWL shape 'mound' (_mound_geometry). For each direction round the neck, a ring
    point is dropped onto the body or the cape yoke (the front stops at foot_min_z 1.56 on the chest).
    The cloth rises from there to a lip just under the helm. At its foot it takes that surface's bone
    weights, blending to 22/48 at the top.
  - Settings blend from front to back. The front has S1's two rolls (ridges, v_bands 2) in S1's colours;
    the back is wide like M3. The old roll shape is still in the code ('layers', _cowl_layer).
  - N3 shoulders: CAPE_SHOULDER 0.235; CAPE_PROFILE starts 0.17, waist 0.155.
  - patch-Z md5 79522d14…; backup: patch-Z.before-F3.MPQ.bak (N1 + S1, fbe89d32…).
- Now (installed 2026-11-25, 4ed799a4): N2 shoulders (CAPE_SHOULDER 0.26; CAPE_PROFILE starts 0.185, waist 0.16).
  The scarf's back now rises to top_z 1.82, neck (0.10, 0.085), up under the helm's back edge; F3's 1.77
  left the neck showing under some helms. patch-Z md5 6ff083fa…; backup: patch-Z.before-N2.MPQ.bak (N3 + F3, 79522d14…).
- Now (installed 2026-11-26, 7b0b17c0): spur sounds, the R2 scarf front, and the upper back kept under the cloak.
  - Spur sounds: each new red circle plays two sounds, both picked by circle number.
    - The mount's next attack sound: zelda_mount_attack in 025, from build_mount_sounds.py. Each file
      is its own single-file SoundEntries row (20200+) in patch-Z (mount_attack_sounds.json).
      Mounts with no attack sounds fall back to their zelda_mount_sound call.
    - The hero's grunt: ZELDA_SPUR_VOICES 20190-20192 (roll C, backflip A, side roll B).
  - Scarf front: R2, two soft round rolls (round 0.7, ridges 0.02).
  - Upper back: CAPE_COVER_BACK adds 1501's triangles to submesh 0. With a cape on, 1501 is hidden,
    and the cloak's yoke no longer covered that spot (a see-through gap).
  - Getting builds: the artifact blob host is blocked from both the cloud box and the PC. Take
    mangosd.exe from the azeroth-solo-latest release asset (gh api .../releases/assets/<id>, octet-stream).
  - md5s: patch-Z 733fcd19…, mangosd 6d1b6cf3…, 023 2f897425…, 025 3c79023e….
  - Backups: *.before-spursounds.* (patch-Z, mangosd.exe, 023/025 .sql.bak).
- Now (installed 2026-11-26, bfc55db8): L2 long tabard and a thinner scarf front.
  - Tabard: TABARD_LONG L2. Front hem at 0.20, back at 0.24, flare 0.3.
  - The front is slit from its second row (_tabard_geometry twins the middle vertices). With calm, the
    front hangs from the pelvis (21), not its swinging chain (24/52/67), and each half leans fully to
    its thigh (25/26) at the hem.
  - Scarf front thinner, same width: bulge 0.04, front_bulge 0.15, ridges 0.014/0.016.
  - Preview tip: tabard textures are palette BLPs with 8-bit alpha, which PIL misreads (tabtex/blp8.py).
  - patch-Z md5 405093d8…; backup: patch-Z.before-L2.MPQ.bak (733fcd19…).
- Now (installed 2026-11-26, d6c750db): K3 tabard, a robe-shaped surcoat that replaces the L2 flaps
  (TABARD_LONG None).
  - _tabard_skirt rebuilds tabard submesh 1202 as a copy of the robe skirt (1302), using the robe's
    leg weights.
  - Pushed out by push 0.03, plus hip_push 0.03, so the thighs (1301, which stays visible with a
    tabard) don't poke through.
  - UVs use the stock flaps' strip of the body texture (u 0.727-0.895, v 0.371-0.172), mirrored
    around the legs.
  - Slit up the front from z 0.9, gap 0.008-0.05; hem cut at 0.3 (mid-shin).
  - patch-Z md5 f1055d90…; backup: patch-Z.before-K3.MPQ.bak (L2, 405093d8…).
- Now (installed 2026-11-26, 8555ee1a): W3 tabard.
  - TABARD_SKIRT with push 0.006 (J2's fit) and hip_push 0.036 down to the knee (hip_z 1.1/0.9/0.45).
  - Openings at the front and back from z 0.9, gap 0.01-0.08.
  - worn: a frayed fringe hangs from the front hem's boundary edges (_worn_front), length 0.05, 20 columns,
    fading out at the sides.
  - Expect some thigh to show through when running; a robe would hide 1301, a tabard can't.
  - patch-Z md5 e521b662…; backup: patch-Z.before-W3.MPQ.bak (K3, f1055d90…).
- Now (installed 2026-11-26, 9b25b22d): tabard with B2's back, W2's tatters, and the front cut to the boot tops.
  - back_v: the back's middle twins are turned apart round the legs, a V from z 1.0 to 48° at the hem.
  - worn_back: tatters along the V's edges and the back hem.
  - front_hem 0.73: front rows below the slit drawn up; the back is untouched past 130°.
  - The fringe tips (length 0.1) reach the boot tops (~0.61-0.67).
  - Preview tip: cowl_render.py takes BOOTS=504 to show knee boots.
  - patch-Z md5 2684a097…; backup: patch-Z.before-B2.MPQ.bak (W3, e521b662…).
- Now (installed 2026-11-26, df8aab0a): the tabard front lowered to front_hem 0.65 (was 0.73; 0.69 was
  tried). The user is happy with this length. patch-Z md5 5b2011e0…; backup: patch-Z.before-lower.MPQ.bak (0.73, 2684a097…).
- Now (installed 2026-11-26, 85f6c958): the tabard front no longer sticks out.
  - Points raised by front_hem are pulled in to the robe's radius at their new height (radius_at, from
    the robe's rings).
  - They also take the robe's bone weights there (weights_at, blended by k). Before, they kept their
    shin weights and swung out at the knee.
  - patch-Z md5 094e9bbd…; backup: patch-Z.before-frontfix.MPQ.bak (5b2011e0…).
- Now (installed 2026-11-26, 1f0e1d71): the tabard's sides end at the boot tops with the front
  (front_span 118-134°); only the back (the V opening) stays long.
  - Open: the user reports the tabard design missing at the waist sides above the belt. Their textures
    cover that area, so I asked for the tabard's name and a front screenshot.
  - patch-Z md5 0f6ac447…; backup: patch-Z.before-sides.MPQ.bak (094e9bbd…).
- Now (installed 2026-11-26, 157bb631): the E3 3D belt.
  - build_hero BELT: a band where belts are painted. That is the body's texture rows v 0.375-0.4375,
    the top 16 px of a belt's LegUpper texture; on the body z ~1.06-1.2.
  - The band is cast onto geosets 0/1301; its UV and weights come from the body under it. Thickness
    0.008, grow 0.006, and a buckle plate at the front (±16°, 0.009 proud).
  - It is its own submesh 1652 (_add_belt_submesh): a texunit cloned from the body's, with a new
    two-sided material.
  - Benilla (geosets.rs ZELDA_BELT_GEOSET) shows 1652 when the belt slot is worn. Ids above 1700 are
    always drawn, so the belt needs a managed id.
  - Getting the client: take benilla.exe from the zelda-wow-latest release asset.
  - md5s: patch-Z e566f0ff…, benilla acd6e12a….
  - Backups: patch-Z.before-belt.MPQ.bak (0f6ac447…), ZeldaWoW\benilla.before-belt.exe (2d6bd98f…).
- Now (installed 2026-11-26, 6d71bb5a): the mounted spur strike, stairs, and leaving a battleground.
  - Mounted spur (P3, the downward hammer-fist). ZeldaControls calls ZeldaRollAnim(kind, key5);
    the second argument becomes bit 0x10 of ScriptCall::ZeldaRoll, which sets ZeldaRollRequest.key5.
    - In zelda_roll.rs tumble(): when mounted, moving and off the 1.5 s spur cooldown (the server's
      ZELDA_SPUR_COOLDOWN_MS), it pushes swing step 8 for 0.7 s.
    - It plays UnarmedAttackMedium A/B/C in turn.
    - zelda_swing.rs MOUNT_PUNCH = (17, 0): Attack1H, right variation. The rider mask plays it on the
      upper body over Mount (91).
    - Previews were P1 (16,0), P2 (16,1), P3 (17,0) and P4 (17,1); change the constant to switch.
  - Stairs: state.rs STEP_UP_HEIGHT is 1.25 (was 1.0, about 10% short on some steps).
    STEP_UP_ADVANCE_PER_YARD stays tan 50°, and the advance scales with the height.
  - Leaving a battleground: ZeldaHUD/bgleave.lua wraps WorldStateScoreFrame_Update. It shows
    WorldStateScoreFrameLeaveButton ("Leave Battleground" → LeaveBattlefield()) while
    GetBattlefieldStatus is "active", not only after the winner is known.
  - md5s: benilla 1ca8830b…, ZeldaControls.lua a9d60ab5…, bgleave.lua f560ebad…, ZeldaHUD.toc 69532362….
  - Backups: ZeldaWoW\benilla.before-mountpunch.exe (acd6e12a…), ZeldaControls.lua.before-mountpunch.bak,
    ZeldaHUD.toc.before-bgleave.bak.
- Now (installed 2026-11-26): the T1 scarf front.
  - CAPE_COWL bulge front 0.04 → 0.03 and ridges 25% lower ((0.3, 0.0105, 0.16), (0.72, 0.012, 0.18)).
    front_bulge stays 0.15, and the width and back are unchanged.
  - Previews also had T2 (bulge 0.02, ridges ×0.5, front_bulge 0.1) and T3 (0.012, ×0.35, 0).
  - patch-Z md5 facc6c3d…; backup patch-Z.before-T1.MPQ.bak (e566f0ff…).
- Now (installed 2026-11-26, 15c543ea): mount hit volume, the T2 scarf, the spur cap, the plunge,
  and charge limits.
  - Mount hit volume: the hit plays at 0.35 gain (MOUNT_PUNCH_GAIN, kit::play_file_at), matching
    the moan. Measured: unarmed hit files peak about -4 dB, mHorseAttack about -10 dB at
    SoundEntries volume 0.7.
  - Scarf T2: bulge front 0.02, ridges (0.007, 0.008), front_bulge 0.1. patch-Z e62ad1cb…;
    backup patch-Z.before-T2b.MPQ.bak (facc6c3d…, the T1 build).
  - Spur cap: ZeldaSpur refuses at ZELDA_SPUR_MAX 5 (no refresh, no cooldown). The 5th circle
    decays after ZELDA_SPUR_TOP_MS 5000, then the normal 3 s steps apply.
    - spur.lua sets the global ZeldaSpurCount. ZeldaControls only sends key5=true while fewer than
      5, so there's no punch at 5.
  - Plunge, the sword in the air:
    - Server: .zslash while JUMPING/FALLINGFAR (not in water, not mounted before the press) sets
      state.plungeAt and sends a hidden "ZPLUNGE". ZeldaPlungeLand in ZeldaPlayerUpdate fires when
      the flags clear: enemies within 5 yd + combat reach take one swing each at 1.5x (plus the
      off hand when dual wielding), with t_noSwingAnim set. It sends War Stomp's (45) SPELL_GO
      visual: SpellVisual 2355, cast kit 659, ThunderClap_Cast_Base ground ring and sound, no anim.
      A plunge that never lands times out after 5 s.
    - Client: ZeldaSwingRequests field .2 holds "airborne", set by zelda_roll. script_calls turns
      swing steps 1-3 into step 9 (PLUNGE_SECS 0.5) and sets .3. tumble then sets
      player.zelda_plunge. The mover sets vel_y -PLUNGE_SPEED (24) with no horizontal motion until
      grounded. The clip is PLUNGE_CLIP (58, 0) Special2H (the D2 preview), masked to the upper
      body while falling.
  - Charge limits:
    - .zspin is refused when the last slash was airborne or the hero is in the air.
    - ZeldaControls drops the charge bar on ZPLUNGE (and hides the line from chat).
    - In the saddle: .zbow draw is ignored and charged is forced to 0. The addon fires a plain
      ".zbow" on release while ZeldaSpurCount >= 0.
  - md5s: benilla a4761f9b…, mangosd cd409606…, ZeldaControls.lua 44f20ca7…, spur.lua 6b932695….
  - Backups: benilla.before-plunge.exe (1ca8830b…), mangosd.before-plunge.exe (6d1b6cf3…),
    ZeldaControls.lua.before-plunge.bak, spur.lua.before-plunge.bak.
- Now (installed 2026-11-26; client 6db69990, server e1d20508): plunge v2, the mount fixes, the
  double jump in water, and the Subscreen order.
  - Plunge, client:
    - In the air a sword swing becomes guard kind 4 (script_calls): clip 58 runs to PLUNGE_POSE 0.7
      in PLUNGE_DRAW_SECS 0.25 and holds there, masked over the fall.
    - On landing, tumble releases the hold and the strike's rest plays (L4, upper body).
      PLUNGE_LANDING (116 KneelEnd, step 10) is kept but unused.
  - Plunge, server (ZeldaPlungeLand):
    - The fall height is plungeZ at the press minus z at landing. With a jump about 1.64 yd: under
      2.5 jumps gives 50% AP, under 6.5 gives 100%, else 150%.
    - CastCustomSpell 40038 "Plunge" on each enemy within 5 yd (+ reach), bp0 = the damage. It is
      Thunder Clap-based: physical, melee class, plus aura 33 at -20% (snare) for 10 s. Its visual
      is 7895 = 145 impact-only: lightning impact plus the Slow_Impact_Base state.
    - The ground: PlaySpellVisual of 40039, visual 7896 = cast kit 659 only (Thunder Clap ring and
      sound 3090, anim -1).
    - The stomp the hero did came from War Stomp's 1.12.1 cast kit 356 (anim 181 DragonStomp,
      lightning hands). The 2355 data in dbc.MPQ is 1.12.0; patch.MPQ is the one that counts.
    - The hidden line is now "ZPLUNGE:1", which chat.lua hides with ^Z%u+:.
  - Spells: in build_mastery.py SPELLS (006_mastery.sql) and in patch-Z's Spell/SpellVisual.dbc.
    Refresh patch-Z with /home/claude/work/rebuild_spells.py (copied to
    solo-wow/tools/rebuild_spells_local.py), which re-runs patch_spells/patch_spell_visual on the
    existing patch-Z.
  - Mount: key 5 in the saddle drops any pending roll tumble (a slope or cliff lifted the mount and
    read as the roll's push). The hit gain is 0.15.
  - Double jump: controller.rs resets zelda_double_used while swimming.
  - Subscreen (key 9): Quest Log, Talents, Spellbook & Abilities, Main Menu. The installed copy
    still had the old Spellbook-first order.
  - md5s: benilla b1c7dc4e…, mangosd 7f0772f1…, patch-Z 39869e72…, 006_mastery.sql e0b303c2…,
    ZeldaControls.lua ca3f03b1…, subscreen.lua 3521503e….
  - Backups (*.before-plunge2*; subscreen.lua.before-order.bak): benilla a4761f9b…, mangosd cd409606…,
    patch-Z e62ad1cb…, 006 99f735b1….
- Now (installed 2026-11-26, 5c174de8): the Black Vault, the martial shirts, and the belt arcanums
  (build_black_vault.py, 026_black_vault.sql).
  - Relic Coffers:
    - The stock 160836 and 160845 carry GO_FLAG_NO_INTERACT (16), which nothing cleared.
    - New chests 191420–191426 are 160836 with flags 0, each with its own loot (11105's trinkets
      plus one libram).
    - The 12 spawns (guids 2300076–87) are re-pointed. Per side, from the way in: Constitution,
      Resilience, Rumination, Tenacity, Voracity, then a custom libram beside the safe: Ferocity on
      the left (wall C: 2300077…79), Bulwark on the right (wall B: 2300081…76).
  - Dark Coffer:
    - flags 0; still lock 93 (OpenTinkering, 6477), and the core's ZeldaDoorKeyHeld gates 160845
      on item 11197.
    - Dark Keeper Key: 100% from Watchman Doomgrip 9476, removed from Dark Keepers 9437–9443.
    - The key is no longer used up (spellcharges_1 0): stock it was spent on the last vault door (174565,
      lock 659), and the Dark Coffer behind it asks for it again. Gift tag Galahad:11197:r3 gives one more
      (PC mangosd.conf and the code default). Installed: 026_black_vault.sql md5 69d010b4, conf backed up as
      mangosd.conf.before-dkkey3.
    - Loot 11103 + the Crimson Martial Shirt at 100%.
    - Key gift: Zelda.Gifts adds Galahad:11197, in the code default and in the PC conf (conf
      backup mangosd.before-vault.conf).
  - Shirts:
    - Items 191400–191404 (fire, frost, nature, shadow, arcane), cloned from 10052: rare, BoP,
      +100 resistance.
    - Display ids 60400–60404 use textures ZeldaMartial<School>_{AU,AL,TU,TL}. The orange and gold
      (hue ≤ 55° or ≥ 340°, sat > 0.3) are recolored. Icons are INV_Shirt_<colour>_01.
  - Librams and arcanums:
    - Libram of Ferocity 191410 and Libram of the Bulwark 191411.
    - Arcanums 191412–191415 use spells 40040–40043 (build_mastery BELT_ARCANA: Lesser Arcane
      Amalgamation aimed at a belt, inventory mask 64).
    - Enchants: 195 crit, 2722 hit (new: +1% Hit, spell 15464, added to SpellItemEnchantment.dbc in
      patch-Z and server data\dbc), 1983 block, 2078 dodge.
    - Quests 90560–90563 at Mathredis 9836 (clones of 4481): book + Black Diamond + 30g +
      Heart of Fire ×2 / Elemental Fire ×4 (Ferocity) or Core of Earth ×2 / Elemental Earth ×4
      (Bulwark).
  - md5s: mangosd 963d52d3…, patch-Z 1be08627…, 006 7ee09490…, 026 646085ba…,
    server SpellItemEnchantment.dbc 8dca78c2….
  - Backups (*.before-vault*; data\dbc-before-hero\SpellItemEnchantment.before-vault.dbc).
- Now (installed 2026-11-26; client 54ba3299, server cda6002e): the vault after a restart, the
  buckles, and the S2 scarf.
  - Vault: instance_blackrock_depths OnObjectCreate, when TYPE_VAULT (m_auiEncounter[1]) is DONE,
    opens GO_SECRET_DOOR and the Relic Coffer Doors 174554–174565 and clears NO_INTERACT on
    GO_SECRET_SAFE. The vault's end did these only at that moment, so a restart lost them.
    026 also sets Secret Safe 161495 flags 0, so it never blocks clicks on the Dark Coffer above it.
  - Buckles (build_hero BELT 'buckles'):
    - Rounded-rectangle plates in their own geosets: 1653 (normal: ±16°, rise 0.008, corner 0.018)
      and 1654 (big: ±21°, rise 0.016, thick 0.011, corner 0.022). The band 1652 has no buckle now.
    - Benilla benilla-formats geosets.rs belt_buckle(region_textures) picks one:
      - a TorsoLower texture, or an LU texture in TALL_BELTS (≥ 17 painted rows) → Big
      - THIN_BELTS (≤ 9 rows) → none
      - anything else → Normal
    - The lists come from measuring all 579 belt LU textures (rows more than half opaque).
  - Scarf S2: blend_power 2.5 (the front's values reach further round, so the sides are flat)
    and foot side reach 0.177 (was 0.19).
  - PLAY-ZELDA-DEBUG.bat on the PC traces the tag "use" too (clicks on objects), for chest problems.
  - md5s: benilla 49af505d…, mangosd df155e6b…, patch-Z eb63120a…, 026 8fa349a5….
  - Backups: benilla.before-buckles.exe, mangosd.before-vaultfix.exe, patch-Z.before-buckles.MPQ.bak,
    026_black_vault.sql.before-vaultfix.bak.
- Now (installed 2026-11-27, f99349c8): the Relic Coffer Doors stay shut after a restart (the
  instance no longer opens them on DONE; only the secret door and the Secret Safe are restored).
  12 Relic Coffer Keys (11078) are gifted to Galahad: Zelda.Gifts has Galahad:11078:k1…k12, in the
  code default and the PC conf (backup mangosd.before-relickeys.conf).
  mangosd 83b139c4…; backup mangosd.before-relickeys.exe (df155e6b…).
- Now (installed 2026-11-27, c30fcd51): clicking objects through open doors.
  - Benilla target/hover.rs update_hovered_object, pass 1: picks the nearest hit that is
    highlightable and is not an open door (type 0, state 0); the nearest hit only when none
    qualifies.
  - An opened Relic Coffer Door kept its closed pick geometry in front of its chest, so the chest
    was clickable only from behind.
  - Second set of keys gifted: Galahad:11197:r2 and Galahad:11078:r1…r12, in the PC conf (backup
    mangosd.before-keys2.conf) and the code default.
  - benilla 313d5ad8…; backup benilla.before-pickfix.exe (49af505d…).

## Update 2026-11-27 afternoon: arcanums and resistances (installed)

- Head/leg arcanums (build_black_vault.py LESSER_ARCANA edits the stock SpellItemEnchantment rows, so
  gear already enchanted follows; use texts in build_mastery DESCRIPTION_EDITS 15340/15389/15391/15394):
  - 1483 Rumination → +1% crit (7597); 1503 Constitution → +1% hit (15464);
    1504 Tenacity → +1% block (21469) and +1% dodge (13669); 1505 Resilience → +20 all resistances (18691).
- Resistances (core, solocraft.patch):
  - Unit::CalculateEffectiveMagicResistancePercent: a player's percent ×2 (75% cap kept); creature
    resistance penetration (SPELL_AURA_MOD_TARGET_RESISTANCE) ignored against players.
  - Player::IsImmuneToSpellEffect: negative MOD_RESISTANCE / MOD_RESISTANCE_PCT on magic schools are
    immune (Curse of the Elemental Lord etc.); armor debuffs (mask with Normal) still land.
  - Why elementals hurt (combat log 11/27): their melee is Fire school, so armor never applies; elite
    melee ×6 (Zelda.EliteMeleeDamageRate) ×0.9 SoloCraft; Fireguard Destroyer's Thrash. Not changed.
- md5s: mangosd debf84a9 (backup mangosd.before-resist.exe), patch-Z ce630966 (backup
  patch-Z.MPQ.before-arcana), server SpellItemEnchantment.dbc f4fa4cc8 (backup
  data\dbc-before-hero\SpellItemEnchantment.before-arcana.dbc).

## Update 2026-11-27 evening: resistance curve, Resilience +50, lava spawns (installed)

- Player resistance (Unit::CalculateEffectiveMagicResistancePercent): ×2 up to 100 points (≈54% vs
  level 55-56), then at100 + (90 - at100)·(1 - (1 - t)²), t = (R - 100)/200: 90% cap at 300 points.
- Lesser Arcanum of Resilience: enchant 1505 → spell 823 (+50 all resistances).
- Dungeon clears (ZeldaClearCreatureAdded): a spawn whose point is in magma (TerrainInfo liquid, vmaps)
  is not counted; Server.log line "Zelda clear: <name> (spawn N) is in lava, not counted". BRD candidates:
  22 Fireguard Destroyers at z < -100 around x 850-1210, y -230..-450. Kills from before stay counted.
- md5s: mangosd 583fc112 (backup mangosd.before-rescurve.exe = debf84a9), patch-Z 8af44eb4 (backup
  patch-Z.MPQ.before-res50), server SpellItemEnchantment.dbc 83e544c0 (backup
  data\dbc-before-hero\SpellItemEnchantment.before-res50.dbc).

## Update 2026-11-27 night: Windsor and cape thickness (installed)

- Jail Break (blackrock_depths.cpp npc_marshal_windsor): paused at a cell with no living prisoner
  (PrisonerLeft), out of combat, he walks on after 5 s. mangosd 90a99cd6 (backup mangosd.before-windsor.exe).
- Hero cape thickness: build_hero.py CAPE_THICK = dict(depth=0.02) (K1 of K0-K3: none/0.02/0.04/0.06);
  _thick_geometry copies the cloak panel (stock 1502 without the dropped hem row, plus the worn hem) out
  behind along its normals, tapering to 0 over the shoulders (taper 1.50-1.66), and closes the open
  edges with a strip; added to the cloak submesh. Previews: /home/claude/body/thick_build.py + cowl_render.py
  (bpy as a python module now: `python3 cowl_render.py -- ...`). patch-Z 1f580563 (out41; backup
  patch-Z.MPQ.before-capethick).
- Then: K3's width with K1's thickness, and thick over the shoulders: CAPE_THICK taper (1.90, 2.00)
  (no taper on the yoke), CAPE_WIDEN 0.04 (half width + 0.04·min(u, 1) in _cloak_at). patch-Z ddc970ee
  (out42; the K1 build 1f580563 is replaced, pre-thickness backup still patch-Z.MPQ.before-capethick).
- Windsor waits 10 s (was 5). mangosd 76466411 (backup mangosd.before-windsor10.exe).
- Plunge look (Benilla 7d86d477): benilla-assets m2.rs finds the cape's own bones (skinning only
  15xx/12xx geosets: HumanMale 23 and 51), mask group 5 = every joint outside them, and the Run clip
  (5) gets a cape-only node, PoseSource::cape_run. creature_anim::zelda_swing::zelda_plunge_look plays
  it (weight 20, looping) while ZeldaSwingRequests.4.diving; ZeldaShieldOnBack (from the leap until
  the strike's rest, duration × (1 − PLUNGE_POSE), has played) makes resolve_equipment place an
  offhand shield as sheathed (SHIELD_BACK) with the sword drawn. benilla.exe 04e41f1a (backup
  benilla.before-plungelook.exe). Untested live.
- Cape Q1 (to try): CAPE_STRAIGHT 1.0 (neck-to-hem straight back), CAPE_COWL_KEEP_REST (the scarf is
  cast onto the unstraightened cloak and the straight cloak's outside, whichever is further out, so its
  back point keeps S0's V). patch-Z ff3480d6 (out43; S0 backup patch-Z.MPQ.before-q1 = ddc970ee).
- Crystal Shards screen (planned, 9-menu page before Main Menu): layout B (dungeon ring, raid hexagon
  round Naxxramas; an owned raid lights its rainbow edge on to the next raid and its spoke to Naxxramas in
  its own colour), credits art (Interface\Glues\Credits\*, CreditsFrame.lua's CreditsArtInfo layout) as
  decoration. Mock-ups: /home/claude/shardui (mock.py, ring.py).

## Crystal Shards screen (installed 2026-11-28)

- 9 menu page "Crystal Shards" before Main Menu: ZeldaControls/shards.lua (frame ZeldaShardFrame, 600 wide,
  Escape closes), shardsdata.lua (generated). Art: content/shard_screen.py <interface.MPQ> <patch-Z in>
  <patch-Z out> <shardsdata.lua> renders layout F1 from the credits' concept art (Tol Barad behind, Night's
  Hollow centre, carved Gargoyle/Drake/Troll/Naga corners) into Interface\Zelda\Shards\Background,
  Crystal<n>, Edge<k>, Spoke<k> (palette+8-bit alpha BLPs; PIL misreads their alpha, Benilla is fine).
- Server: `.zshards` -> "ZSHARDS:item,..." (shard:<item> store keys plus shards carried), hidden from chat.
- Raid crystals: prism (RAID_SHAPE), Naxxramas a cut gem (CENTRE_SHAPE); hexagon lines blend from each
  raid's colour into the next raid's (EDGE_COLOURS 'blend'). Dungeon crystals keep the shard shape.
- Naxxramas's gem throws back the six raids' colours (fire_of, FIRE_MIX 0.55 = N2), each outer facet
  halved between the two raids on its sides. Zul'Gurub's shard is grass green now (shards.py 100/0.75/0.8;
  its item icon INV_Zelda_Shard_24 re-tinted to match).
- md5s: patch-Z a925c0f3 (out46; backup before the screen: patch-Z.MPQ.before-shards), shardsdata.lua 20ca00a1, mangosd 7e767bf2 (backup
  mangosd.before-shards.exe), addon files backed up as *.before-shards.

## Shards on the screen only; Linken's sword quest; cape S0 (installed 2026-11-28)

- Crystal Shards are no longer items: GiveShard writes only the 'shard:<item>' key (DirectPExecute) and
  tells the hero it shines on the Crystal Shards screen. At login ZeldaShardsToScreen takes any shard item
  still carried (bags, bank, keyring), keeps its key, and logs "Zelda shards: ... moved to the screen".
- The Light of Every Dungeon (90520) completes once all 24 dungeon keys exist (AllDungeonShardsEarned) and
  the hilt is held; ZeldaQuestExtraTake takes nothing but the hilt. Its texts (story.py -> 001) say so.
- Cape back to S0: CAPE_STRAIGHT 0.0. patch-Z 101bd9bb (out47; backup patch-Z.MPQ.before-s0).
- mangosd 24723aab (backup mangosd.before-shardquest.exe); 001_companions.sql backup *.before-shardquest.

## Ideas the user wants later (not to build yet)

- Spell bounce (Link vs Ganondorf): swing the sword just before a flying ball spell (Fireball, Frostbolt,
  Shadow Bolt...: missile speed > 0) lands, facing its caster, to send it back (the core's reflect path);
  feedback clang/spark/"Reflected!"; later bosses may return it (ping-pong). Wider window with the Mirror Shield.
- Custom raids as attunements for the existing ones: an ice raid at Mazthoril (Winterspring) ending with
  Azuregos; an Emerald Dream raid (the four green dragons; check the unused EmeraldDream test map 169).
- Twilight Grove (Duskwood): remove the Great Tree portal structure, add trees, a witch house, blue-flame
  lamps and purple fog (Light.dbc area fog + ground mist doodads) - ADT edits in patch-Z + vmaps.

## Neli test NPC in the Stormwind Keep garden (installed 2026-12-08)

- Neli (entry 191500, guid 9109001) at (-8402, 458, 123.76) in the keep garden near Tyrion; gossip: everyday
  animations, special animations, outfits (day/court/sneak/night = displays 17561-17564, models 2401-2404),
  "Time for bed" (walks to Neli's Test Bed, GO 191500 DuskwoodBed size 0.4 at (-8405, 470), lies down: stand
  state 3) and "Wake up". Content: content/build_neli.py -> zelda-sql/027_neli_test.sql.
- Her custom moves ride stock emote ids (Emotes.dbc maps them to her sequences): 1 talk, 2 bow, 3 wave, 4 curtsy,
  5 gasp, 6 pout, 7 candy, 11 laugh, 14 stomp, 15 flinch, 16 kneel, 17 clutch, 18 cry, 19 peek, 20 pray, 21 clap,
  22 sit ground, 23 plush play, 24 shy, 25 coin, 66 twirl, 273 sit chair, 274 lantern; sleep 99/100/101.
- Art (not in the repo; generated in the Claude workspace /home/claude/neli/export: bake.py, dump_pieces.py,
  bake_props.py, build_m2.py): Creature\Neli\Neli<Look>.m2 + BLPs ship in their own Data\patch-N.MPQ (8a38d356);
  patch-Z fb7aeb35 adds only the DBC rows (backup patch-Z.MPQ.before-neli = 101bd9bb). Server data\dbc
  CreatureModelData 86efa8ee, CreatureDisplayInfo aa6786a6 (backups data\dbc-before-hero\*.before-neli.dbc).

## Valemont Manor (Dec 2026)
- `solo-wow/content/valemont/` (see its README): the manor on the Stone Cairn Lake island in Elwynn, as one WMO + four
  edited ADTs in client `Data\patch-V.MPQ`; server height tiles 0004833/34, 0004933/34 reshaped; the island's four mmtiles
  are stubs (originals `*.before-manor`). `zelda-sql/028_valemont_manor.sql`: Neli (entry 191501, guid 9109002) in her
  bedroom with menus 64910-64913 and scripts 919600+; her bed is the canopy bed doodad there.
- Not yet: vmaps for the manor (server LOS/height there still see the old island), creature-model props (dragon statue,
  gargoyles, crest) as NPCs/objects, purple recolours of the furniture doodads.
- Doors (2026-12-08, 5f8c761d): passages have the checkered floor and a gold-edged runner; a door frame and door
  (GO 191511, display 443 MonestaryBossDoor, size 0.8) at both ends of each passage, the front doors GO 191510 (0.95);
  guids 5409010-5409016, gameobject_addon animprogress 0. Core: doors 191510-191539 toggle by hand (GameObject::Use).
  Installed: patch-V 5a40d932, 028 06320a9c, mangosd faf19f1e (backup mangosd.before-manor-doors.exe 24723aab).

## Neli fixes + manor front doors (installed 2026-12-08 evening)
- Neli (art in /home/claude/neli; copies of the changed scripts in solo-wow/content/neli_art): back-of-skirt panels skb_l/r
  swing back with her heels (walk/run); the rigid game iris is fitted to the eye's curve while she glances (squint and
  blinks untouched - the user wants the squint exactly as it was); brows draw from their own texture NeliBrow.blp
  (page 6); sleep_down/up (99/101) = bed_climb.py (back to the bed's side, hop up, knees up, curl up), the sleep loop
  lies where it ends (BED_X -0.86, BED_H 0.546). No teleports in the bed scripts.
- Beds: manor InnBedCanopy at 0.6 (child size, head to the wall, centre (-9138.45, -1125.78)); she walks round the foot
  to the middle of its south side. Stormwind test bed DuskwoodBed 0.642 turned round (orientation pi).
- Front doors 191510: display 7900 ValemontIronDoor (BlackRockIronDoor01 copy with its own texture,
  valemont/build_front_door.py); client GameObjectDisplayInfo.dbc in patch-V is the server's table + that row.
- Installed: patch-N a99b81c7, patch-V 4e1b9219, 027 4084ec62, 028 537514ac, server data\dbc\GameObjectDisplayInfo
  ebc72f39 (backups *.before-nelifix, GameObjectDisplayInfo.dbc.before-frontdoor).
- Pending: Neli's skin from her mother's (Katrana, display 8769, bake 30abbecf8ccfbe8811853bf67425e2e6.blp) - the
  user extracts it with MPQEditor into _download\extract.
- Skin (installed 2026-12-08): neli_skin.py re-tones her face/dress pages toward her mother's (Katrana's bake
  30abbecf...blp, extracted from texture.MPQ into _download\extract\textures) with its grain. In use: the middle,
  SKINMIX 0.5 - patch-N 08d2fd81. Saved beside it in Data\ (not loaded): patch-N.MPQ.skin-old a99b81c7 (her old pale
  skin, = the previous install), .skin-middle 08d2fd81, .skin-mother 2a38a8d8 (SKINMIX 1.0). To switch, copy one over
  patch-N.MPQ with the game closed.

## Leaving a battleground any time (installed 2026-12-08)
- Benilla's LeaveBattlefield() only sent CMSG_LEAVE_BATTLEFIELD after the match had a winner (the 1.12 "ended" gate),
  so ZeldaHUD/bgleave.lua's "Leave Battleground" button did nothing mid-match. Now every call sends it while a
  battleground is active (a written Deviates comment in benilla-ui script/battlefield_score.rs). The server
  (BattleGroundHandler.cpp, solocraft.patch) no longer refuses the leave in combat; deserter rules unchanged.
- Installed: ZeldaWoW\benilla.exe 49dff8a5 (backup benilla.before-bgleave2.exe 04e41f1a), server\mangosd.exe
  8161dec3 (backup mangosd.before-bgleave.exe faf19f1e). Untested live.

## Checklist batch 1 (installed 2026-12-08, commit 3db1a5dd)
- Plunge only from height: Benilla publishes ZeldaPlungeReady() (player/zelda_roll.rs: airborne and either the double
  jump was used or she has dropped >= PLUNGE_MIN_DROP 1.6 yd); ZeldaControls.lua sends it as .zslash's 3rd arg and the
  server (ZeldaCommands.cpp) only plunges when it is 1. A plain jump + attack is a normal air slash.
- Mana potions restore mana again: Zelda.ManaPotionShield default false; patch-Z Spell.dbc descriptions back to
  'Restores $s1 mana.' (437 438 2023 11903 17530 17531 21395 21396); Navi guide text (023) without the shield line.
  Warriors still can't drink them until the magic meter exists.
- Dungeon doors stay open: GameObject::SetGoState hook records opened doors per instance (characters table
  zelda_instance_doors, created on startup) and reopens them when the instance reloads; Zelda.DoorsStayOpen (default on).
- Keys 8 and 9 (subscreen.lua): opening is refused in combat ("You can't open that during combat."); closing still works.
- Darkmoon Faire follows the in-game week (ZeldaGameDayIndex, Monday = 0): building Mon-Wed (event 23) and Thu-Fri
  (26), open Sat-Sun (4); 28/37/5 off. Zelda.FaireWeek (default on), GameEventMgr overrides.
- Installed: benilla.exe 347516c2 (backup benilla.before-checklist1.exe 49dff8a5), mangosd.exe 4df0dd85 (backup
  mangosd.before-checklist1.exe 8161dec3), patch-Z 4f4ae6c9 (.before-potions fb7aeb35), 023 9acd0075
  (.before-potions 2f897425), ZeldaControls.lua 8beb9ec1 / subscreen.lua 264eba14 (*.before-checklist1.bak). Untested live.

## Neli in-game fixes (installed 2026-12-08 night)
- From the user's in-game test. Changed scripts copied to solo-wow/content/neli_art (build_m2.py, neli_rig.py, neli_skin.py,
  coat.py, bake.py, mouth_closed.py, game_preview.py). game_preview.py now draws with the file normals and the game's
  alpha-key 224/255 (neli_check dumps normals, additive and billboard flags); GP_FACECAM=1 aims at her eyes.
- Stamp: the rigid iris is fitted to the eye in the squint too (only blinks keep the old placement); the squint's lower lid
  (bone vis_low) moves out in front of a fitted iris, so the squint looks the same.
- Eye states and props switch by bone scale (vis_lids/vis_half/vis_low/vis_coins/vis_candy/vis_chair/vis_wall, plush),
  step keys, transparency 'always'. The game had not shown closed eyes in emotes (cause not found outside the game).
- Skin: neli_skin.reskin3d - grain is 3D noise at each texel's body position (rasterised from the pieces' UVs), soft
  colour weights, one base tone per look; every page's background is push-pull filled (no black at mip levels). Face
  overlays (eye rim, lids, brows, flush) take the face's normals from the skin under them (the "rings round her eyes").
- Night: bake.py put slot 17 (the coat, in that look) on the face page, single-sided; now FACE_M = skin + ear. coat.py
  welds the front edges; neli_rig weights the coat like the bell skirt (back panels skb_l/r), easing into the body
  weights over z 0.66-0.80. Lantern glass/candle/flame unlit on page 7 NeliNight_Glow.blp; a glow card on billboard bone
  lant_glow (flag 0x8), additive (blend 4, flags 0x15).
- Mouth: face_tex_white_nb_closed.png (mouth_closed.py); neli_rig uses it unless MOUTHCLOSED=0. All four looks rebaked.
- Installed: Data\patch-N.MPQ bb7ff7cd (= .skin-middle); .skin-old df2532a4, .skin-mother c1917b78 rebuilt with the same
  fixes. Backups: patch-N.MPQ.before-ingamefix 08d2fd81, .skin-old.before-ingamefix a99b81c7,
  .skin-mother.before-ingamefix 2a38a8d8. Untested live.

## Neli eye fix 2 (installed 2026-12-08 late)
- Candy never closed her eyes: Benilla (as the 1.12 client) always plays EmoteEat 61 as a masked upper-body overlay
  (creature_anim/select.rs route_oneshot), and the overlay never selects the sequence's eye states. The candy is now
  sequence 199 (EatNoSheathe) and the gossip plays emote 92 (027_neli_test.sql).
- Half-closed + squint (laugh, candy, plush, twirl) now show the closed lids; closed lids hide the iris and the lash rim
  (vis_rim bone) - the "orange spot" was the iris in the slit. Lids/rim skin takes the face's skin tone round each eye
  (match_lids), the lid's soft shadow fades before its edge, the rim's plain skin fades clear past 13.5 mm.
- A fitted iris stands up to ~2 mm off the skin: the lash rim (which masks the iris outside the eye) moves out in front of
  it, the squint's lower lid in front of that.
- Brows are fitted (Kabsch) to where the preview lays them on the forehead and lifted so no part sinks (brow_fit).
- Neck/chest normals of g_face smoothed below z 0.95 (banding lines on her chest).
- The lantern's glow card is gone (Benilla did not turn it to the camera: it stood as a line); the glass still glows.
- Not found: a red spot under her mouth (user's screenshot); nothing red there in her textures - asked for the animation.
- Installed: patch-N bb7ff7cd -> 3d75885c (= .skin-middle), .skin-old ce621c4f, .skin-mother d49035f0, server
  zelda-sql\027 862f17bf. Backups patch-N.MPQ.before-eyefix2 bb7ff7cd, 027_neli_test.sql.before-eyefix2 4084ec62.
  Untested live.

## Cloud workspace reset + Neli distance fix (2026-12-09)
- The Claude cloud workspace was replaced: /home/claude/neli (Neli's whole art pipeline: render_<look>.py scenes, clips,
  animation, face paint, eyes, hair, kid body sources, baked pages) is gone. What survives is in
  solo-wow/content/neli_art (README lists it) plus the built files in Data\patch-N.MPQ. Rule from the user: every script
  is backed up, always - in the repo and as E:\wow\New folder\Claude outputs\scripts\neli_scripts_backup.zip.
- Distance fix (texfix.py on the built patch-N, no rebuild): lash rim takes the face texel under it and fades clear
  11.5-14.5 mm from the eye centre; every page's gaps filled; mip levels box-averaged from premultiplied colour (the
  coloured specks and lines round her eyes at a distance came from LANCZOS mips bleeding neighbouring islands);
  overlay pieces' normals from the face's own vertex normals.
- Installed: patch-N 28996673 (= .skin-middle), .skin-old ed100350, .skin-mother fe937466; backup
  patch-N.MPQ.before-distfix 3d75885c. Untested live.
- Full backup on the PC: E:\wow\New folder\Claude outputs\backup\2026-12-09\ (repo bundle with all history, Neli scripts,
  Neli's four outfits as .blend scenes, the built patch-N in three skins; README.txt). New backups go in a dated folder there.

## Neli court brows, twirl hands, lantern (installed 2026-12-09)
- Brows floated off her face (court look worst, ~10 cm; seen as lines by her eye): fix_brows.py refits brow bone keys to
  the skin in every sequence (keys thrown off the face are refilled from the good ones). Now within ~2 mm.
- Twirl (anim 113): hands were aimed at world directions, so they swung up to ~17 cm apart in the spin. fix_twirl.py
  holds both arm subtrees (collarbones down) at their hands-together pose from 733 to 2067 ms. Gap now 12-24 mm.
- Lantern dark: texfix had turned NeliNight_Glow.blp black (glow UVs cover ~nothing, so the gap fill painted it black).
  The batch-7 glow page is back; texfix now skips Glow pages and pages their pieces barely cover.
- Applied with patch_round.py to all three skins (M2s identical across skins).
- Installed: patch-N 0a63c2f1 (= .skin-middle), .skin-old fe79eb19, .skin-mother fa966dc2. Backups
  patch-N.MPQ.before-browtwirl 28996673, .skin-old.before-browtwirl ed100350, .skin-mother.before-browtwirl fe937466.
  Untested live. Still open: the red spot under her mouth (need the animation).

## Valemont entrance: bridges, bigger island, road (installed 2026-12-09)
- `valemont/entrance.py` edits the INSTALLED files (patch-V's Azeroth_33_49.adt and ValemontManor_000.wmo, server
  0004933.map), so the lost /tmp/wmo pipeline is not needed. Placeholder plank bridge (group 0, material 84, the pink one)
  made degenerate. Caer Darrow's bridge (Lorderon\CollidableDoodads\PlagueLandBridge\PlaguelandsBridge.wmo, found via the
  server vmtile 000_36_30) from the gate walkway (z 70) south to the little island at the outlet; the island grown
  ~25 yd north (superellipse GROW, z 67.6, grass with a dirt shore) so the bridge foot stands on land. Elwynn footbridge
  (FootBridge\ElwynnFootbridge.wmo) over the west channel just above its waterfall (waterfalls kept). Road (~260 yd,
  ElwynnCobbleStoneBase core + ElwynnDirtBase2 edge, bed levelled) south-west to the main road's bend NE of the Tower of
  Azora; fence opened there; 39 doodads on the way removed. Both WMOs are MODF uid 0x56A20001/2 in tile 33_49.
- `valemont/build_entrance_sql.py` -> zelda-sql/029_valemont_entrance.sql: 92 spawns removed by guid (21 Defias Rogue
  Wizards, 57 lake murlocs, 9 wolves, 4 prowlers, 1 boar), plus Henze Faulk (the game is for warriors only) and the Stone of
  Remembrance (GO 20923 guid 27002, stood inside the manor) and every other game object on the island (inside the shore
  wall, valemont/island_outline.json): 3 Copper Veins, 2 Earthroot, Peacebloom, Battered Chest. 029 now 0c98256c
  (backups .before-henze 674074aa, .before-islandclear a8e72848).
- Everything removed is recorded in valemont/removed/ (build_removed_record.py): REMOVED.md, removed_spawns.json and
  restore_removed_spawns.sql (original DB rows, not auto-loaded), removed_doodads.json (260 client models taken out by the
  manor build and the entrance, with position/rotation/scale). Copy on the PC: Claude outputs\valemont_removed\.
- `valemont/render_entrance.py`: flat-colour Blender previews (terrain, water, manor, bridges, stand-in trees).
- Installed: patch-V ce3eeffa (backup patch-V.MPQ.before-entrance 4e1b9219), server maps\0004933.map 54e80481 (backup
  .before-entrance 948cfc88), zelda-sql\029 674074aa. No vmaps for the bridges (players walk on them client-side). Untested live.

## Valemont entrance v2 (installed 2026-12-09 late)
- Gravel walkway (group 0, material 78) cut to a 17 yd apron at the door (x -45..-28); the drive from there to the bridge is
  terrain painted with the main road's cobble (+ dirt edge), levelled at 69.95-70.0; the shore under the bridge's north end
  raised (STONE_N pad) so the drive runs onto the deck. Aprons at both bridge ends widen evenly to the deck (8.6 half-width).
- Little island joined to the west bank: the west channel (FILL polygon) filled from the lake to the confluence (height from
  the surrounding dry land, kept 0.8 above the water), grass with dirt where it meets water; the Elwynn footbridge and the
  channel's 3 waterfall doodads are gone. The grown island raised to z 68.4. One road: bridge south end -> main road.
- Shore wall (group 7): left of the gate mirrored from the right for 3 posts (the hook toward the lake removed: 2 posts and
  their panels made degenerate), joined to the unchanged wall; batch bboxes recomputed (the group's BSP is a single leaf).
- Road edge noise now wraps seamlessly (the old lookup stepped every 91 yd).
- Installed: patch-V e81dba6a (backup patch-V.MPQ.before-entrance2 ce3eeffa), server 0004933.map 1263c30f (backup
  .before-entrance2 54e80481). 029 unchanged (0c98256c). Record: valemont/removed (283 client models now).

## Valemont collision data (run 2026-12-10)
- The user ran AzerothSolo\VALEMONT-COLLISION.bat (content/valemont/collision): vmaps rebuilt for every map with patch-V
  copied to patch-99.MPQ for the run (the extractor only reads numbered patches) - manor, Plaguelands bridge and the iron
  door extracted, tile 000_33_49 holds the manor and the bridge; old vmaps kept as server\data\vmaps.before-valemont.
  mmaps 0004833/34, 0004933/34 built for real (were stubs; old stubs *.before-valemont). vmap LOS/height and mmaps are on.
  Neli's scripted bed walk now paths on the navmesh: if it misbehaves, put the stub tiles back.
- Extractor note: World\Dreaming\Passivedoodads\Flowers\Dreampurpleflower01.m2 (used in the manor garden) does not exist
  in this client, so those flowers are invisible in game. Log: AzerothSolo\valemont-collision.log.

## Valemont recolour: less purple (installed 2026-12-10)
- User: the hall/house/wing were far too purple next to the stable. `valemont/recolor_exterior.py` re-tints 17 VM_ textures
  from their own brightness (old tints were proportional to luminance): Stormwind walls/supports/trim + the house/wing
  INT_ walls, trim, ceilings -> dark weathered timber (0.40,0.31,0.24) blending to warm grey plaster (0.50,0.47,0.43);
  posts/beams/int trim/ceilings all timber; STRMWND_WINDOWS_01 + DUSKWOOD_WND_EXT__01 -> dark frames, warm amber panes;
  STRMWND_HROOF_02 (light pink) -> the stable roof's deep purple; STAINEDGLASS -> red/blue/gold/green/violet jewel tones.
  Kept: all other roofs (purple), checker floor, runner, banners, stable/tower/wall/greenhouse textures.
- `valemont/install_recolor.py` rebuilds patch-V from the installed one with those files replaced (65 files, all re-read
  and compared). `valemont/render_recolor.py` = textured Blender before/after (fixes blp_png's backslash basename).
- Installed: patch-V 66e6d899 (backup patch-V.MPQ.before-recolor e81dba6a). Textures only: no collision re-run needed.
  NOTE for the elevation install: build on top of THIS patch-V (66e6d899), not the /tmp/el/in copy (e81dba6a).

## Valemont round 2: raised houses, real passage floors, tower opened, doors fitted (installed 2026-12-10)
- `valemont/manor_v2.py` (works on the installed patch-V contents + server maps; `wmo_geom.py` = WMO group edit/append lib):
  passage floors (checker/runner/gold, 608 faces) faced DOWN -> flipped face-up (in game you saw grass through them);
  tower passage sweep folded back after y 45.1 (walls crossing the passage = "just a wall") -> 48 faces removed, plus
  60 tower faces (its outer window frames/floor) that poked into the passage end; the hall's wall piers standing in the
  middle of the three hall-side doorways (the user's "stud in the middle of each door") removed; doorways were cut for
  BlackRockIronDoor (7.66 wide, offset by its centre) but hold MonestaryBossDoor (8.06, pointed) -> jambs out to 4.10,
  wall filled round the pointed top (both faces + reveal, ear-clipped), every passage door centred in its frame;
  GHB +8.62 / GHA +7.65 (elevation.py numbers), passages lifted rigidly with a ~20 deg ramp that ends before the raised
  building's base reaches under the passage (B arc 4.1-27.3, A 3.4-25.8), then level; stone (STRMWND_WALL_04, mat 8/35)
  footings under every wall foot that left the ground; passage walls/roof that ran 7 yd into the house/wing removed;
  house pieces poking into the passages removed; storage room (stone, plank door, decorative) closing the space under
  Neli's wing's overhang (upper footprint minus the lower storey). Leftover: GHB's own sloped ceiling just inside its
  door is jagged where the passage was originally cut (kept: removing it opens holes) - asked the user for a screenshot.
- `valemont/build_passage_door.py`: display 7901 = MonestaryBossDoor copy `World\Generic\Valemont\ValemontPassageDoor`
  with a painted texture (manor timber x1.38, plank panels, darker frame, no boss) - rows in client + server
  GameObjectDisplayInfo.dbc; 028 DOOR_DISPLAY 7901; doors.json/coords.json moved (Neli/bed 77.71, doors 78.87/77.90).
  (028 also picked up the current build_neli candy emote 92, same as 027.)
- Installed: patch-V efac4997 (backup .before-round2 66e6d899), maps 0004833 4867b2fc / 0004933 949c6b28 /
  0004934 6b51bf3d (backups .before-round2), server dbc GameObjectDisplayInfo 4d137a5c (backup
  data\dbc-before-hero\GameObjectDisplayInfo.before-round2.dbc), 028 0888b3bd (backup .sql.before-round2).
- Collision script now keeps the ORIGINAL vmaps/mmtiles once (*.before-valemont) and replaces earlier manor builds
  (mmtiles -> *.prev-valemont) to save disk: scripts\valemont_collision.ps1 d38a0695. User must re-run
  VALEMONT-COLLISION.bat for the ramps/raised floors. Renders: valemont/render_v2.py (+ render_v2_doors.py, raycast.py).
- Front-entrance post (user screenshot 2026-12-10): the same hall wall pier (mat 79, x -28.9..-27.1, y +-0.9, full
  height, 16 faces) stood behind the iron front doors -> removed in manor_v2.remove_posts. manor_v2 now reads the
  PRE-round-2 positions from data/doors_before_round2.json + data/coords_before_round2.json (doors.json/coords.json are
  its installed output; reading them back would lift/shift twice). Rebuild reproduces round 2 exactly except group 0.
  Installed patch-V 11372167 (backup patch-V.MPQ.before-frontpost efac4997).

## Under-world rescue lands 3 yd up (installed 2026-12-10)
- ZeldaUnderWorldRescue (solocraft.patch, ZeldaCommands.cpp) put the hero back at safeZ + 0.5 (or surface + 1.0); now
  both use Zelda.UnderWorldRescueLift (default 3.0 yd), the same drop as the innkeeper meeting-stone teleports (010).
- Installed: server\mangosd.exe a7a9eb91 (CI run 48612871942, commit d53e6659; backup mangosd.before-rescuelift.exe
  4df0dd85). Note: device_commit_files cannot read a >25 MB outputs file by path - send it with SendUserFile and commit
  by fileUuid.

## Hearthstone 10 min cooldown (installed 2026-12-10)
- build_mastery.py: SPELL_EDITS[8690] CategoryRecoveryTime 600000 (category 89, shared with 1073/11365, which keep
  theirs) + ITEM_EDITS[6948] spellcooldown_1 -1, spellcategory_1 89, spellcategorycooldown_1 600000; DBC_FIELD gained
  Category (2) / CategoryRecoveryTime (20). 006_mastery.sql gains 2 lines; patch-Z rebuilt with
  tools/rebuild_spells_local.py from the installed one (only Spell.dbc row 8690 field 20 differs).
- Installed: patch-Z fc0850b3 (backup patch-Z.MPQ.before-hearth 4f4ae6c9), 006 2f9443e6 (backup
  006_mastery.sql.before-hearth 7ee09490). The client has no WDB cache folder (only WDB.old).
- Under-world rescue tested by the user: no fall damage from the 3 yd drop.

## Benilla: never fall through unloaded ground (installed 2026-12-10, commit e9aed35c)
- Cause found in code: the streamer's `focus_resident` meant "the tile's cells are drawn"; the tile's terrain
  collider is built off-thread (PendingCollider) and attached later under a per-frame budget, behind doodad hulls,
  and nothing waited for it while walking (the settle hold only ran after teleports). Mount speeds 2.5-3x + spur
  outran the residency window onto bare tiles.
- benilla-world: `WorldLoadProgress::focus_ground_ready` (furnished AND root collider attached); `PendingCollider::
  ground()` marks tile terrain, which `finish_colliders` attaches first; `ViewFocus::with_ahead` - a second
  `StreamWindow` around the predicted position (wanted + kept, residency still the body's tile).
- benilla-app (player/world_focus.rs): `look_ahead` = smoothed planar velocity from the position delta x 6 s, capped
  400 yd, off below 4 yd/s or on a snap; `hold_on_unready_ground` puts the body on the settle hold
  (`Player::ground_hold`) when its tile is not ground-ready (not on boats/taxi/server splines); release on
  focus_ground_ready alone, SETTLE_TIMEOUT stall budget; teleport settles take over cleanly. Loading screen
  "ground not ready" after GROUND_HOLD_COVER_SECS 1.0 s.
- FPS journal (`/console fpsJournal 1`, benilla-config\Diagnostics\fps-journal.csv): new tail columns max_ms (worst
  frame of the second), stream_ms (streamer self-time per frame), hold_ms (ground-guard hold that second).
- Verified: cargo check dev + player build (Linux, rustc 1.97 - 1.98.1 cannot be fetched from the sandbox),
  cargo test -p benilla-world terrain_stream (45 pass). CI build-zelda-wow 48686432677 green.
- Installed: ZeldaWoW\benilla.exe 26c5028e (backup benilla.before-groundguard.exe 347516c2). Untested live.
- Follow-up 9a4280f0: publish_view_focus reads `Option<Res<Time>>` (the bare-App world_focus tests have no clock);
  game behaviour identical, so the installed 26c5028e was not replaced. cargo test -p benilla-app --lib (world_focus,
  journal, loading_screen): 25 pass - needs CARGO_PROFILE_DEV_DEBUG=0 here, full debuginfo runs out of the 7 GB.

## Valemont manor extras (installed 2026-12-10, commit 6b0c4d4e + this one)
- manor_v2.py `storage_room`: the room under Neli's wing now has a plank floor (INT_FLOOR_02, material 28, 70.04,
  flag 0x20) and a plank ceiling (77.64, facing down, 0x24) over the closed-off room polygon (stair/column notches
  filled), an open doorway 2.8 x 4.3 in the middle of the longest outer side (local 6.06, -95.76; sill + lintel walls,
  timber frame both faces, plank leaf standing open inside). Writes storage_room.json for manor_extras.
- manor_extras.py (run after manor_v2 + build_passage_door on the same out dir), ADTs only:
  - MCNK noEffectDoodad bit set on every cell >15% covered by WMO groups 0-6 (965 cells): no grass/weeds in the
    manor (the client's own clutter mask, honoured by Benilla's ground_effects too);
  - trees 0x56A10183 / 0x56A10188 / 0x56A10195 removed (recorded in removed/REMOVED.md + removed_doodads.json);
  - 17 DuskwoodLamppost (scale 1.4, arm = model +Y turned toward the road): 4 pairs on the drive 8 yd off centre,
    then alternating every 30 yd 8.5 yd off the road; 16 Duskwood trees 15-20 yd off the road (dry ground, 8 yd
    from other doodads); 22 storage items (Karazhan barrels/crates, Stormwind crates, grain crates, kegs, sacks).
    New uids from 0x56A1F000; extras.json lists every placement.
- Previews: content/valemont/render_extras (dd_cache.py meshes doodads with flat colours - texture.MPQ is not in
  the staged Data folder).
- Installed: patch-V 98921d0e (backup patch-V.MPQ.before-extras 11372167). Server maps unchanged. The user must
  re-run VALEMONT-COLLISION.bat (new walls/floor/ceiling + lamps). DreamPurpleFlower01 does exist in model.MPQ
  (an earlier "missing" claim came from the vmap extractor list, which only has collidable models) - kept.
- Follow-up (same day): HALL_FURNITURE in manor_extras.py removes the hall's 4 StormwindPlanter boxes and 2
  StormwindBench01 (uids 0x56A101AC-B1, recorded in removed/). The main house's bench 0x56A101C6 stays. Installed:
  patch-V fc34cfc8 (backup patch-V.MPQ.before-hall 98921d0e); only Azeroth_33_49.adt changed, no collision re-run.

## Valemont round 3: two-floor hall + indoor garden (installed 2026-12-11)
- manor_v3.py (in = installed manor dir = manor_v2 + manor_extras output; out = /tmp/v2/out3), WMO groups 0 and 1 + ADT doodads:
  - hall (group 0, inside faces x -27.4..26.9, y -27.4..26.9): gutted below its ceiling (85.25) except the old floor
    (checker/street/runner <= 70.6); new upper floor at 78.5 (checker top, INT_CEILING_01 underside, timber edges),
    open foyer x -14..14 / y -7..7 with twin stairs at |y| 7.4..10.4 rising north x -14 -> 5 (20 steps), railings,
    timber columns; partitions (STRMWND_WALL_02, timber door frames): ground cloakroom/guard room (SW), dining (NW),
    servants' hall (SE), kitchen (NE), corridors x -4..4 to the tower/Neli doors; upper sitting room, study, two guest
    bedrooms. Builder class B (quad/obox/wall with doors/slab via shapely constrained_delaunay/stairs/rail).
  - main house north block (group 1, x 84.9..99.7, y -18.3..19.2): gutted 68.7..85.4; indoor garden: floor 71.66,
    galleries 78.92 (the passage door landing level) with a landing strip x 84.9..86.5, opening x 86.5..97 / |y|<11,
    twin stairs along the north wall rising outward from the middle (y +-1.2 -> +-17.2, 18 steps), raised bed with
    vines (mat 53) + Stormwind fountain, bushes, two small Duskwood trees, flowers; plank ceiling 85.6 with beams.
  - furniture: 170 new doodads (uids from 0x56A20000; round3.json lists them) incl. stable, greenhouse, crypt chapel;
    49 old pieces out of the rebuilt spaces (recorded in removed/). Neli's wing and the tower unchanged.
- Installed patch-V eee854de (backup patch-V.MPQ.before-round3 fc34cfc8). Re-run VALEMONT-COLLISION.bat (new floors,
  stairs, walls). Renders: render_extras (dd_cache + cut_hook, views_r3.json).

## Alterac Valley for one hero (2026-12-11)
- The user found AV unsoloable (everything hard to kill, heavy hitters). Cause: SoloCraftFactor's world branch only
  scales factions hostile to *all* players, so AV's Frostwolf/Stormpike NPCs kept full strength, their levels are
  60-63 elite, and ZeldaEnemyMeleeMultiplier gave them the world's x6 elite melee.
- solocraft.patch (battlegrounds only, Zelda.SoloBattlegrounds on; the world/dungeon balance is untouched):
  - Creature::SelectLevel: in a battleground nobody stands above the hero + Zelda.BattlegroundLevelsAbove (1),
    bosses + Zelda.BattlegroundBossLevelsAbove (2) (hero = highest non-GM player in the map, else the last hero
    seen in / queued for a battleground: ZeldaNoteBattlegroundHero in ZeldaSoloBattleground).
  - SoloCraftFactor: every battleground creature (both sides; not Zelda 190xxx, not player-owned) x
    Zelda.BattlegroundHealth 0.35 / Damage 0.4; bosses (ZeldaBattlegroundBoss: Drek'Thar, Vanndar, Galvangar,
    Balinda, the 4 warmasters, 4 marshals, mine leaders, any rank-3) x BossHealth 0.25 / BossDamage 0.4.
  - ZeldaEnemyMeleeMultiplier: in battlegrounds Zelda.BattlegroundMeleeDamageRate 1.5 instead of 4 / 6.
  - ZeldaArmyVsBoss: the marching Stormpike/Frostwolf Soldiers (190980/1) do x Zelda.BattlegroundArmyVsBossRate
    0.15 to bosses (melee and spells), so the armies can't kill a general by themselves.
  - BattleGroundAV: reinforcements start at Zelda.AVReinforcements 350 (4 towers 300 + captain 100 can break a
    side; the general still ends it at once); every hostile humanoid the hero kills costs its side
    Zelda.AVKillReinforcements 1 (elites Zelda.AVEliteKillReinforcements 2).
- Keys documented in the CI-built mangosd.conf; the PC conf doesn't list them, so the code defaults apply.
- Installed 2026-12-11: mangosd.exe 5bdba8a9 (CI run 48876365070; backup mangosd.before-avsolo.exe a7a9eb91).

## Front bridge: Duskwood covered bridge (installed 2026-12-11)
- After round 3 the Caer Darrow stone bridge vanished in game: its MODF uid 0x56A20001 = round 3's first doodad uid
  (the client keeps ONE id set for MDDF and MODF). manor_v3 furniture now starts at 0x56A21000; checked: no shared
  ids (only the manor WMO's 0x56A10000, which is the same object in all four tiles).
- The user asked for Duskwood's bridge to Westfall there: duskwood_bridge.py puts DuskwoodCoveredBridge.wmo
  (64 yd, deck local z 9.72) in the stone bridge's MODF slot, uid 0x56A20002, origin (CX-175, CY, 60.26), phi 90:
  ends CX-143 (inside the gate) / CX-207 (little island), deck 69.98 level with the road. Stone bridge recorded in removed/.
- Installed patch-V 2d56bb82 (backup patch-V.MPQ.before-bridge eee854de). Re-run VALEMONT-COLLISION.bat.

## Step 1 rules (2026-12-12, ideas checklist)
- Zul'Gurub attunement (content/build_rules.py -> zelda-sql/030_rules.sql): area trigger 3928 has
  condition 900034 = the warrior's four T0.5 piece quests rewarded, Alliance or Horde version
  (8912/8920, 8937/8944, 8959/9022, 9006/9013; conditions 900020-900034).
- Shield-bound weapons: world table zelda_shield_bound (Quel'Serrar 18348, Unfinished Sword of Mastery
  11902, Sword of Mastery 191001, Thunderfury 19019); description gets "Requires a shield." Core
  (ZeldaCommands.cpp): ZeldaStanceEquipBlocked refuses the main hand without a shield in the off hand
  ("<name> requires a shield"); ZeldaPlayerUpdate sends it back to the bags (or mail) when the shield
  comes off; Defensive Stance's auto-equip only picks one when a shield comes with it.
- Fury melee only (Zelda.FuryMeleeOnly = 1): Player::CastItemCombatSpell skips weapon chance-on-hit
  spells and enchant procs whose school is not physical while a weapon is in the off hand, unless the
  spell summons, grants extra attacks or is a buff (IsPositiveSpell) (ZeldaFuryBlocksProc): only magic
  attacks stay quiet. Fiery Weapon stays quiet for Fury; Crusader's Holy Strength (a buff) still comes
  (changed 2026-12-12 on the user's word: buffs work, magic attacks don't). Equip-aura procs
  (trinkets, Navi sockets) are not covered.
- Raid lockout (Zelda.RaidLockoutDays = 7 in-game days): the first visit to a raid copy stores
  "raidlock:<map>" (real time) in ai_playerbot_db_store; Navi's reset (ZeldaResetAllInstances) keeps
  raid binds until 7 in-game days (ZeldaGameDayIndex) have passed and says how many are left. Binds
  older than the feature have no record and reset as before.
- Installed 2026-12-12: mangosd.exe 6f2c7291 (backup mangosd.before-step1.exe 5bdba8a9, the AV solo build),
  zelda-sql/030_rules.sql bfaa27ae. PC conf has no RaidLockoutDays / FuryMeleeOnly lines, so the code
  defaults (7, on) apply. With Zelda.DayLengthMinutes = 60, 7 in-game days are 7 real hours.
- Installed 2026-12-12 (Fury buffs): mangosd.exe d043dcd5 (backup mangosd.before-furybuffs.exe 6f2c7291).
  The in-game day stays 60 real minutes (user: fine for single player). Tabard of Frost / Flame are to
  be built like a shaman totem's weapon buff (Frostbrand / Flametongue).

## Tabard of Frost / Flame (installed 2026-12-12)
- build_mastery.py: spells 40044 (Tabard of Frost buff, Frostbrand Weapon icon, can't be cancelled),
  40045 (100 Frost, Frostbrand Attack visual), 40046 Frozen (Frostbite clone as a 5 sec stun, mechanic stun),
  40047 (Tabard of Flame buff, Flametongue icon), 40048 (150 Fire, Flametongue Attack clone), 40049 Burning
  (Immolate clone: 20 Fire every 3 sec, -20% damage done, 10 sec). ITEM_EDITS: 23709 / 23705 equip spell.
- Core ZeldaTabardWeaponBuffs (called from Player::CastItemCombatSpell on main-hand hits): with the tabard
  worn and a two-hander or a shield, every hit casts the strike; Zelda.TabardEffectChance (10) % of them
  also freeze / burn (not while the enemy already has it). Dual wield gets nothing.
- Neither tabard has a source in the DB; Galahad gets both once through Zelda.Gifts (PC mangosd.conf).
- Installed: mangosd bb050754 (backup mangosd.before-tabards.exe d043dcd5), 006 e15d2430 (backup
  006_mastery.sql.before-tabards 2f9443e6), patch-Z b2429438 (backup patch-Z.MPQ.before-tabards fc0850b3,
  rebuilt with tools/rebuild_spells_local.py: only Spell.dbc rows 40044-40049 added), mangosd.conf 6f5455c5
  (backup mangosd.conf.before-tabards 5298371b).

## Tabard of Endless Steel (installed 2026-12-12)
- Item 191220 (build_mastery.py: clone of the Tabard of Flame 23705), display 60310 = 37060's row on
  TABARD_A_08STEELSKULL_CHEST_TU/TL (_M/_F) textures, option A "dark steel" (steel_tabard.py: luminance,
  contrast 1.15, cool tint; reads the palette BLP's alpha by hand - Pillow returns alpha 0). Source textures
  exported by the user with MPQ Editor to E:\wow\New folder\_download\extract\ITEM\TEXTURECOMPONENTS
  (not in the public repo).
- Spells 40050 (buff, Hand of Justice icon), 40051 Endless Steel (Hand of Justice clone, 1 extra attack).
  Core: ZeldaTabardWeaponBuffs on every non-ranged weapon hit (extra swings included): Zelda.SteelTabardChance
  (5) % casts 40051; inside Unit::DoExtraAttacks the new attack keeps the loop going, so it chains; at most
  20 per run (ZeldaState::steelChain). Galahad gets it through Zelda.Gifts.
- patch-Z rebuilt with tools/rebuild_steel_tabard_local.py (adds only Spell rows 40050/40051, display 60310
  and the 4 textures).
- Installed: mangosd dc4bd037 (backup mangosd.before-steel.exe bb050754), 006 9b986691 (backup
  006_mastery.sql.before-steel e15d2430), patch-Z 49327670 (backup patch-Z.MPQ.before-steel b2429438),
  mangosd.conf 4b673cc5 (backup mangosd.conf.before-steel 6f5455c5).

## Lock-on, step 1 of the combat build order (installed 2026-12-12, commit b7c075c6)
- Benilla player/zelda_lock.rs: LOCK_RANGE 30 yd (was 45); lets go on the target's death (unit_health 0), when
  out of sight for SIGHT_GRACE 1 s (WorldCollision::ray_body both ways, chest height 1.5 yd); camera eases to
  pitch LOCK_PITCH -0.28 + 0.5 x the target's rise angle (clamped -0.9..0.6) besides the yaw catch-up.
  ZeldaLockNotices: fires ZELDA_LOCK (1/0) on every change and ZELDA_RIGHT_CLICK ("world"/"unit") in UiFeed.
- target/click.rs act_on_right_click: an empty-world right-click no longer walks (click to move); it fires
  ZELDA_RIGHT_CLICK "world"; a unit right-click interacts as before, then fires "unit". Deviation noted there.
- ZeldaControls lockon.lua (new, in the .toc after ZeldaControls.lua): world right-click / Shift tap toggles
  (ZeldaControls_ToggleLock, enemies only: TargetNearestEnemy then UnitCanAttack); a right-clicked enemy locks;
  black bars 8% of the screen top and bottom slide in/out in 0.25 s (BACKGROUND strata); sends .zlock 1/0.
  ZeldaControls_Target also locks enemies only.
- Server .zlock (HandleZeldaLockCommand): the selected enemy casts 40052 Locked On on itself (Hunter's Mark
  1130 clone: dummy aura, visual 3239 = the arrow, no threat); removed on .zlock 0 / a new lock (ZeldaState::lockMarked).
- Installed: benilla.exe 694f06f7 (backup benilla.before-lockon.exe 26c5028e), mangosd f19fb02b (backup
  mangosd.before-lockon.exe dc4bd037), 006 03bb008d (backup 006_mastery.sql.before-lockon 9b986691), patch-Z
  fdc45d6f (backup patch-Z.MPQ.before-lockon 49327670; only Spell row 40052 added), benilla-config AddOns
  ZeldaControls.lua b348d4ac / .toc 0f849131 (backups *.before-lockon.bak) + lockon.lua 6e4cf856.
- The proposed 9-button map (shield to 2, items on 3/4, Shift+3/4 wheel, Shift+Q/E/S retired) is not applied yet.
- Hold to lock (installed 2026-12-12, commit 756c5923): target/zelda_hold.rs (after latch_press_pick) fires
  ZELDA_RIGHT_BUTTON "enemy" (press over an Attack-cursor unit, selected at once via SelectCommit), "world",
  "friend" (unit, corpse or object: no lock) and "up"; lockon.lua locks on enemy/world and lets go on "up" only
  for a lock the button started (Shift tap still toggles). Empty-world right-click still walks nowhere.
- The hero's own summons are never enemies: ring.rs can_attack_between returns false for a unit whose
  SUMMONEDBY/CREATEDBY/CHARMEDBY is the player (ObjectFields::object_guid added): Tab, UnitCanAttack, the
  sword cursor and the lock skip Dragon's Call's whelps (they kept a hostile-looking faction).
- Installed: benilla.exe 7a7e3bb5 (backup benilla.before-hold.exe 694f06f7), lockon.lua 7c8cad80 /
  ZeldaControls.lua bfb8e30b (backups *.before-hold.bak).

## Untouchable after a big hit, step 2 of the combat build order (installed 2026-12-12, commit 28ef87d3)
- ZeldaModifyIncomingDamage (end): a blow from another unit taking Zelda.BigHitPercent (25) % of max health
  or more, that does not kill, extends ZeldaState::invulnerableUntil (the roll's window, so every damage is 0)
  by Zelda.BigHitInvulnMs (1000), casts 40053 Untouchable (Stealth 1784 clone, dummy aura, visual 184 =
  see-through in Benilla, can't cancel) and KnockBackFrom(attacker, 7, 3) unless mounted/flying.
  ZeldaPlayerUpdate removes 40053 when ZeldaState::bigHitUntil passes.
- Installed: mangosd 5337a7f8 (backup mangosd.before-untouchable.exe f19fb02b), 006 103bc2c7 (backup
  006_mastery.sql.before-untouchable 03bb008d), patch-Z c60bb54b (backup patch-Z.MPQ.before-untouchable fdc45d6f;
  only Spell row 40053 added).
- Hurt cry (installed 2026-12-12, commit f7214944): 40053 now shows SpellVisual 7897 (build_mastery
  STATE_ONLY_VISUALS: visual 6339's row with only state kit 3450 = alpha 0.5, no sound; Stealth's kit 312 had
  sound 3325 in SpellVisualKit field 13). A big hit plays the hero's HumanMalePlayerWoundCrit (SoundEntries
  20069, build_hero.py) with PlayDistanceSound. Installed: mangosd 883c5eed (backup mangosd.before-hurtcry.exe
  5337a7f8), 006 dbdced9b (backup .before-hurtcry 103bc2c7), patch-Z ec5602f0 (backup .before-hurtcry c60bb54b).

## Locked-on moves on key 5, step 3 of the combat build order (installed 2026-12-12, commit d5130d65)
- Lua (ZeldaControls_Roll): while ZeldaLockOn, key 5 picks by the held keys: back ".zflip 5" (backflip, kind 4),
  left/right ".zroll l|r 5 j" (side jump, kinds 5/6), forward or standing ".zjump" (jump attack, kind 7).
  ZeldaControls_Command maps the full command through ROLL_KINDS for ZeldaRollAnim. Unlocked key 5 is unchanged.
- Server: HandleZeldaRollCommand's 'j' variant = ZeldaDodge(±pi/2, 9.6, 4.5, 470), a higher 4.5 yd hop.
  HandleZeldaJumpAttackCommand (.zjump): in the saddle spurs (ZeldaSpur); else needs a live enemy selection,
  shares the dodge cooldown, leaps min(8, dist - (bounding radius + 1.5)) yd with KnockBackWithAngle(angle,
  D/flight, JUMP_ATTACK_LIFT 5.0) (flight 0.52 s); ZeldaState::jumpAttackAt/jumpAttackTarget; ZeldaPlayerUpdate ->
  ZeldaJumpAttackLand: within CanReachWithMeleeAttack(target, 1.5) casts 40054 Jump Attack (2816 clone, like
  Leaping Strike 40008) with damage = CalculateDamage(BASE_ATTACK) x 2. No invulnerability on the leap.
- Benilla: zelda_roll.rs kinds 5/6 = no tumble (the body's own jump/fall clips play), ROLL_SECS 0.47; kind 7 =
  guard kind 5: Special2H (58) driven to JUMP_ATTACK_POSE 0.42 (sword overhead, in the air) in 0.3 s, held,
  released 0.2 s before landing (or on landing) so the downward slash meets the ground. hold_pose/guard_clip in
  zelda_swing.rs, driver.rs draw-speed for kinds 3..=5. Render: tools/jump_attack_render (pose.py, arc.py; dump
  from benilla-formats neli_check of patch-Z's HumanMale.m2; HandRight = attachment id 1, bone 104).
- patch-Z: only Spell row 40054 added (string-aware compare).
- Installed: mangosd 5d1e0879 (backup mangosd.before-jump.exe 883c5eed), benilla 313dfbfb (backup
  benilla.before-jump.exe 7a7e3bb5), 006 8efed4ff (backup .before-jump dbdced9b), ZeldaControls.lua 7903e40b
  (backup .before-jump.bak bfb8e30b), patch-Z 08eeb590 (backup .before-jump ec5602f0). Untested live.
- Fixes after the first test (installed 2026-12-12, commit 792c2e49):
  - The lock ended after the jump attack: its SetFacingTo/SetFacingToObject is a server spline for a player, which
    Benilla takes as server_riding (not "usable"), and zelda_lock.rs dropped the lock on !usable. Now the jump
    attack only SetOrientation()s, and zelda_lock.rs keeps the lock while !usable (only pauses steering); it still
    ends on death, gone, 30 yd or 1 s out of sight. (The boomerang's SetFacingToObject no longer breaks it either.)
  - The side jumps spun because the lock had dropped (unlocked key 5 = the cartwheel roll). The side jump is now
    smaller: ZeldaDodge(+-pi/2, 8.3, 3.5, 360), about 3 yd, ROLL_SECS 0.36 for kinds 5/6.
  - A boomerang flew on 5 + W at long range (user confirmed it really flies, keyboard 5 + W, right mouse held). No
    code path found: only .zboomerang/.zhook throw it, and only key 4 / Numpad 4 send those. Diagnostics: ChatHandler::
    ParseCommands logs every combat command ("Zelda command <ms>: ...") and HandleZeldaBoomerangCommand / the jump
    attack log a line each to Server.log. Read Server.log after the next test; remove the trace once found.
  - Installed: mangosd bec9d524 (backup mangosd.before-lockfix.exe 5d1e0879), benilla 2f2638b0 (backup
    benilla.before-lockfix.exe 313dfbfb).
- Jump attack hit + cooldown, lock sight (installed 2026-12-12, commit 10cf30e7):
  - The boomerang trace found no boomerang command in the next test (44 zjump, no zboomerang); the trace is removed.
  - 3 s cooldown (ZeldaState::jumpAttackReadyAt, JUMP_ATTACK_COOLDOWN_MS; notification "The jump attack is not
    ready (N s)"), on top of the shared 0.9 s dodge cooldown.
  - Landing (always, hit or miss): PlaySpellVisual(player, 40056, {player}) - SpellVisual 7899 = cast kit 1066
    (Charge's DustCloud_Land at the feet) + impact kit 1284 (shake group 3: CameraShakes 1, 2 in, 0.4 s) on the hero.
  - Hit: 40054 now uses SpellVisual 7898 = impact kit 1666 (Concussion Blow: Slam_Impact_Chest, flinch anim 10,
    sound 42 m1hSwordHitMetalShieldCrit). Then InterruptNonMeleeSpells + 40055 Jump Attack daze (Charge Stun 7922
    clone, 1 s, StunSwirl state). No push-back.
  - build_mastery: KIT_VISUALS {new visual: (stock visual, [precast, cast, impact, state, statedone, channel])}.
    SpellVisualKit.dbc is NOT patched: patch.MPQ (1.9 GB, not staged) may hold a newer one than dbc.MPQ, so only
    stock kits are reused. patch-Z: Spell 40055/40056 added, 40054 visual 7898; SpellVisual 7898/7899 added.
  - Lock-on sight (zelda_lock.rs): the lock dropped exactly 1 s after locking on at range (bow test): the client's
    chest ray was blocked while the server's LOS was clear. Now clear at any of three heights (0.9/1.5/2.3), hits
    within 1 yd of either end ignored, SIGHT_GRACE 2.5 s.
  - Installed: mangosd 337ab45e (backup .before-jumphit bec9d524), benilla bc2e1300 (backup .before-jumphit
    2f2638b0), 006 2644f40d (backup .before-jumphit 8efed4ff), patch-Z 46ce075b (backup .before-jumphit 08eeb590).

## Right mouse: tap to pick, hold to lock (installed 2026-12-12)
- lockon.lua only: a right press over an enemy or the ground starts a timer; let go within HOLD_DELAY (0.25 s) =
  a tap: the enemy under the cursor (the client already selected it), else TargetNearestEnemy (cycles on each
  tap, as Tab); locked on (Shift), the lock follows the new pick and ".zlock 1" moves the arrow. Held past
  HOLD_DELAY = lock on to the picked enemy (so: tap until the right one, then hold), else the nearest in front;
  letting go ends a held lock. Over a friend nothing changes (a click still talks).
- TargetNearestEnemy is a queued ScriptCall that Benilla applies after the Lua returns, so the lock/arrow that
  follow it run AFTER_DELAY (0.05 s) later from OnUpdate ("after" = "lock" or "mark"); rightDown is tracked
  from the events (no IsMouseButtonDown in this client). HELP text updated.
- Installed: lockon.lua b1f74989 (backup .before-tap.bak 7c8cad80), ZeldaControls.lua 8fb667be (backup
  .before-tap.bak 7903e40b).

## Jump attack in the air (installed 2026-12-13, commit 4baa0ec3)
- Server: .zjump works airborne once (ZeldaState::jumpAttackAirUsed, reset in ZeldaPlayerUpdate once the hero is
  off the JUMPING/FALLINGFAR flags or in water, with no jump attack pending). The flight is timed to the drop to the
  enemy's height: t = (LIFT + sqrt(LIFT^2 + 2 g drop)) / g, so the leap still lands at sword reach. The landing
  strike waits while the hero is still flagged airborne, up to jumpAttackGiveUpAt (5 s after the leap).
- Benilla zelda_roll.rs: jump_release = (earliest, launched); the slash lets go once past the earliest time AND the
  ground is within max(0.6, -vel_y * 0.2) yd below (ray_body), or on landing, or 5 s after the push.
- Installed: mangosd 930e7bb3 (backup .before-airjump 337ab45e), benilla 5ea18655 (backup .before-airjump bc2e1300).
- Cape (installed 2026-12-13, commit ba7f2c69): the jump attack sets ZeldaSwingRequests.4.diving (ZeldaPlungeLook,
  the cape-masked Run clip) at its push and clears it on touchdown (ZeldaRollState::jump_flying; not while a plunge
  dives). Installed: benilla 0ca8fe10 (backup .before-cape 5ea18655). User: the jump attack is complete.

## Lock-on moves to the next attacker (installed 2026-12-13, commit b82d3b15)
- zelda_lock.rs steer_zelda_lock: while locked, when the selected unit dies (health 0) or is gone, next_attacker()
  picks the nearest unit within LOCK_RANGE whose UNIT_FIELD_TARGET is the hero, alive, UNIT_FLAG_IN_COMBAT, and
  attackable (SelectCommit::zelda_attackable, so never his summons); SelectCommit::zelda_select commits it (as a
  click: CMSG_SET_SELECTION, re-points a running swing) and pushes a ZELDA_LOCK 1 notice so the addon re-sends
  .zlock 1 (the arrow moves). No attacker left: the lock lets go as before. Out of range / out of sight still
  let go. New SelectCommit helpers in target/by_name.rs: selected(), zelda_select(), zelda_attackable().
- Installed: benilla 08996f50 (backup .before-nextlock 0ca8fe10).

## Step 4: light swings + heavy blows told on the enemy, Van Cleef first (installed 2026-12-13, commit 7b8b65a1)
- Approved from render vancleef_heavy_blow_render.png (tools/jump_attack_render/windup.py: the human male mannequin,
  Special1H held at 0.30, the red ramp, the lunge at 0.52).
- Server (Zelda.FairFightEntries, code default "639" = Edwin VanCleef; conf can list more entries):
  - ZeldaEnemyMeleeMultiplier: their swings use Zelda.LightSwingDamageRate (1.5) instead of EliteMeleeDamageRate (6).
  - ZeldaEnemyMechanics casts 40057 (FAIR_HEAVY_BLOW) instead of 40011 for them: same HeavyInterval (boss 7-10 s),
    same HeavyShare (boss 40% of max health) + knockdown, resolved by ZeldaHeavyBlowLands (dodge/roll/out of reach:
    nothing; shield in front: block + 2 s stagger). PlayDistanceSound(700 UnsheathMetal) at the start; no area
    trigger message; ZeldaEnemyCharge returns its own 1.3 s (no ZCAST cast bar, no 1.5 s minimum).
- Weapon parry removed (Zelda.WeaponParry default false): ZeldaParryHolds returns false (no swing/ability/stun
  parries, no parried heavy blows); .zshield without a shield raises nothing; the addon's guard key does nothing
  without a shield (HELP "3 shield (hold)", binding "Shield (hold)"). Planned for that key (checklist): Arms Guard
  Crush, Fury Dash Step + Flurry Rush, after step 4.
- Content: 40057 Heavy Blow (1464 clone like 40011, CastingTimeIndex 50 = 1300 ms, SpellVisual 7900); KIT_VISUALS
  7900 = precast kit 324 (Heroic Strike's cast kit: anim 57 only). patch-Z: Spell 40057, SpellVisual 7900 added.
- Benilla creature_anim/zelda_windup.rs (WINDUP_SPELLS [40057]):
  - zelda_windup_pose (after drive_animations): the CastHold clip (57) runs to WINDUP_POSE 0.30 in 0.35 s and
    freezes; released (speed 1) 0.2 s before Casting.until; spell_visual's Go edge keeps the CastHold for windup
    spells and inserts ZeldaLunge, which removes the CastHold at 0.92 of the clip (or 1.5 s).
  - zelda_windup_tint: ZeldaWindupTint ramps white -> (255,60,45) over the cast, fades over 0.4 s after;
    aura_visual::chained_tint lets it outrank an aura tint. No creep toward the hero yet (render showed one).
- Local cargo test of benilla-app could not finish here (the test build is killed for memory on this machine);
  cargo check is clean.
- Installed: mangosd b12ade07 (backup .before-step4 930e7bb3), benilla c1c237b0 (.before-step4 08996f50), 006 3ebe7940
  (.before-step4 2644f40d), ZeldaControls.lua 9daceeb3 (.before-step4.bak 8fb667be), patch-Z 2e03a27f (.before-step4
  46ce075b).

## TEST Van Cleef (installed 2026-12-13, commit 2e424381) - REMOVE after the user's step-4 test
- ".zvancleef" (HandleZeldaTestVanCleefCommand, Chat.cpp/.h entries marked TEST) summons Edwin VanCleef (639) 8 yd in
  front of the hero, SelectLevel(hero level), TEMPSPAWN_TIMED_OOC_OR_DEAD_DESPAWN 5 min; ".zvancleef off" despawns
  him (ZeldaState::testVanCleef). Asked for near the bridge to Andorhal: the command places him wherever the hero
  stands. ThreatOf treats entry 639 as Boss everywhere (keep this part: he only exists as the Deadmines boss).
- To remove: drop the command, its Chat.cpp/.h lines and ZeldaState::testVanCleef; reinstall mangosd.
- Installed: mangosd 2ffb37e1 (backup .before-vctest b12ade07).
- User test 1 (2026-12-13): no red, no held wind-up seen; big hits landed without warning (Server.log: two
  Untouchable procs, nothing else). Instrumented (commit eef7c46f, TEST, remove with .zvancleef): Server.log lines
  "Zelda fair: ... heavy blow ... cast result" and "... heavy blow lands: rolling/in reach/shield/in front"; Benilla
  trace tag zwind (zelda_windup_trace: cast/hold/clip/playing/seek/speed/tint every 0.25 s) and fx (kit precast
  anim). PLAY-ZELDA-DEBUG.bat tags now zroll,fct,use,fx,zwind (backup .before-zwind). Installed: mangosd 7e11a62b
  (backup .before-trace 2ffb37e1), benilla 6a3426e6 (backup .before-trace c1c237b0).
- User test 2 (Server.log): 10 casts of 40057 started (result 255 = OK, 1.5-5.5 yd), only 2 reached ZeldaHeavyBlowLands
  (both landed); the rest failed at the end of the cast - Slam's RangeIndex 2 (Combat Range 5 yd) with the hero out
  of reach - silently, with no lunge. zelda-trace.txt was not written (the normal launcher was used).
  Fix (commit 432e8c24): 40057 RangeIndex 6 (Vision Range): the cast always finishes and ZeldaHeavyBlowLands tells
  "Dodged!" by the real distance. Benilla: zwind trace line at SPELL_START (spell/net.rs). Installed: benilla 61b85b14
  (backup .before-range 6a3426e6), 006 1c35a863 (.before-range 3ebe7940), patch-Z dc1132c0 (.before-range 2e03a27f;
  only Spell 40057 field 36 2 -> 6). Visual (red, held pose) still unexplained: needs a PLAY-ZELDA-DEBUG.bat run.
- User test 3 (PLAY-ZELDA-DEBUG.bat): visuals show. zwind trace: SPELL_START 40057 1300 ms arrives, kit 324 anim 57,
  the clip freezes at 0.30, red ramps to (255,60,45). Two faults found and fixed (commit 09f0bb00): (1) at the GO the
  server's HEAVY_KNOCKDOWN (5164, cast by the enemy) played its cast kit 517 anim 16 on him and cut the slash; the
  lunge branch then never cleared the CastHold (it bailed while the clip was not playing). spell_visual's GO now
  drops the anim of any other spell's cast kit on a unit holding a windup CastHold; the lunge clears the hold when
  the clip is not playing, at 0.92 or 1.5 s. (2) the hold started ~0.5 s late behind a melee one-shot: the server now
  starts a fair heavy blow only when getAttackTimer(BASE_ATTACK)+800 <= GetAttackTime (the last swing played out),
  and ZeldaHeavyBlowLands sets both attack timers to >= 1200 ms after a fair blow (his recovery, the hero's opening).
  Installed: mangosd 8b1a399e (backup .before-slash 7e11a62b), benilla 9908f93c (backup .before-slash 61b85b14).
- User: the red blends with combat (Van Cleef's outfit is red/black and the tint can only multiply), wants it redder
  and on longer. (commit c7a36625) 40057 CastingTimeIndex 130 (1.6 s); Benilla FULL_RED (255,22,16) reached at
  FULL_RED_AT 0.45 of the cast and held to the blow; 40058 FAIR_WINDUP_GLOW (Stealth-clone dummy aura, DurationIndex
  27 = 3 s, SpellVisual 7901 = Bloodlust visual 6682's state kit 108 only: BloodLust_State_Hand on both hands, additive)
  cast on the enemy at the wind-up, removed when the blow resolves, on Stagger and on the jump attack's daze.
  patch-Z: Spell 40058 + 40057 field 18 50->130; SpellVisual 7901. Installed: mangosd b54e2b71 (.before-glow 8b1a399e),
  benilla eab32c0a (.before-glow 9908f93c), 006 60c0829b (.before-glow 1c35a863), patch-Z 8b4b3d7a (.before-glow dc1132c0).
- User: "seems perfect". Test removed (commit fd70884a): .zvancleef, its Chat.cpp/.h lines and ZeldaState::testVanCleef,
  the "Zelda fair" Server.log lines, Benilla's zwind traces (spell/net.rs, zelda_windup_trace); PLAY-ZELDA-DEBUG.bat
  restored to zroll,fct,use. Kept: ThreatOf treats 639 as Boss everywhere. Installed: mangosd 09d04b7b (backup
  .before-untest b54e2b71), benilla da2ecb22 (backup .before-untest eab32c0a). Step 4 on Van Cleef: approved.
  Next: which other enemies get Zelda.FairFightEntries (their heavy blow clip: anim 57 needs a character-model body;
  beasts/other skeletons need their own wind-up clip), then step 5 (stagger).

## Step 4 spread: heavy blows on every character-model elite (2026-12-16)
- ZeldaFairFight (ZeldaCommands.cpp): besides Zelda.FairFightEntries (still "639"), every creature that is not
  rank normal (elite, rare elite, rare, world boss) and whose current display has CreatureDisplayInfo
  ExtendedDisplayInfoID != 0 (a player-race skeleton, so anim 57 exists for the held wind-up) fights fair:
  40057 wind-up told on the body (red ramp + glowing hands, no message), light swings (LightSwingDamageRate 1.5
  instead of EliteMeleeDamageRate 6), 1.2 s recovery after the blow. Companions/story/Beedle (190000-190959)
  excluded. Off switch: Zelda.FairFightCharacterBodies = 0. No client or content change: Benilla keys the
  wind-up on spell 40057 only. Beasts, ogres, trolls etc. on their own skeletons keep 40011 with the screen
  message until they get their own wind-up clip. Battleground soldiers 190980-3 count too (their swings keep
  BattlegroundMeleeDamageRate, which is checked first).
- Built by run 49855188423 (commit 8e2375a2): mangosd md5 7257700a. The cloud device shell could not start (PC short
  on free disk, needs ~17 GB) and device_commit_files takes at most 25 MB a file, so the exe went to
  _download\srv32\mangosd.exe.part00/01 with AzerothSolo\INSTALL-HEAVY-BLOWS.bat (stops the server, backs up
  mangosd.exe as mangosd.before-bodies.exe (md5 09d04b7b), joins the parts and copies them in). Kev runs the .bat.
- Installed 2026-12-16 from the first chat (the project chat has no SendUserFile), the normal way: mangosd 7257700a
  (run 49855188423) over 09d04b7b, backup mangosd.before-bodies.exe (09d04b7b), both md5-verified. INSTALL-HEAVY-BLOWS.bat
  and _download\srv32\mangosd.exe.part00/01 were NOT run and are no longer needed.
- If a chat has no SendUserFile, it cannot install a file over 25 MB itself: ask the user to use a chat that has it, or
  fall back to the split-parts + .bat route above (the user runs the .bat with the server closed).

## Heavy blows on every body + boss stomp (installed 2026-12-16, commit fc2f87c2)
- Approved from renders heavy_blow_bodies.png / heavy_blow_boss.png (solo-wow/tools/heavy_blow_bodies: bodies.py,
  m2pose.py, sheet.py; creature M2s pulled with the benilla-formats example m2_pull (`m2_pull <Data> list|get`,
  `m2_pull atts <m2>`), dumped with neli_check into /tmp/crx - Blizzard data, never committed).
- Server: ZeldaFairFight now covers every elite/rare/boss body: character bodies (Zelda.FairFightCharacterBodies)
  and every other body (Zelda.FairFightCreatureBodies, default on). So ALL elite melee now uses
  Zelda.LightSwingDamageRate (1.5) instead of EliteMeleeDamageRate (6); the big damage is the heavy blow.
  The weapon-draw sound only for character bodies. Boss stomp FAIR_STOMP 40059 (Zelda.BossStomp, on):
  Threat::Boss + CreatureType dragonkin or giant, 50% of their heavy blows. ZeldaStompLands: removes the glow,
  1.2 s swing pause, SMSG_SPELL_GO of 40056 (dust + shake) from the boss, hits every hero within
  GetCombatReach()+6 yd (2D, |dz|<6) for HeavyShare(Boss) + Knockdown; rolling (invulnerable) or airborne
  (jumping/falling flags) = "Dodged!"/"Jumped clear!". Shield does not block it.
- Content: build_mastery.py 40059 'Stomp' (1464 clone like 40057, cast 130, SpellVisual 7900, RangeIndex 6).
  patch-Z: only Spell row 40059 added (string-aware compare).
- Benilla: zelda_windup.rs windup_body(path, spell, has): Special1H 57 if the model has it (character bodies);
  dragon stomp = EmoteRoar 74 held at 0.60, released into DragonStomp 181 from 0.50; table BODIES by model path:
  bear 118@0.36 (strike 0.62), wolf 118@0.13 (0.30), raptor 16@0.25, giant 16@0.30, golem 16@0.22,
  dragon 16@0.38 (bite), scorpion 118@0.56, tarantula/spider 53@0.70; else 16@0.30. The hold lets go
  (strike-blow_from)*duration (0.15-0.6 s) before the cast ends. Model path via Creatures::model_path(display).
  Log line "zelda windup: display N spell S path ... -> body" once per display. target/stomp_ring.rs: red ring
  decal (unitselecttexture, 4 projections) at unit_combat_reach()+6 while a unit casts 40059, brightening.
- Hand glow (40058) only shows on bodies with hand attachments (golems, scorpions, spiders; not bears, wolves,
  raptors, giants, earth elementals, dragons).
- Installed: mangosd 052346f7 (backup mangosd.before-allbodies.exe 7257700a), benilla bc6dcb66
  (benilla.before-allbodies.exe da2ecb22), patch-Z ffc22910 (patch-Z.MPQ.before-allbodies 8b4b3d7a),
  006 edca75fb (zelda-sql\006_mastery.sql.before-allbodies 60c0829b). Untested live.
- TEST (commit 5a6413aa, REMOVE after the test): `.ztest <bear|wolf|raptor|giant|golem|dragon|scorpion|spider|basic>
  [boss]` summons a Kobold Vermin (entry 6) 8 yd ahead (14 for dragon/giant) at the hero's level, display swapped
  (706, 165, 322, 1918, 473, 17251, 2414, 336; basic = kobold), virtual items cleared, health x3 (boss x8), 5 min
  OOC despawn; s_testBodies (raw guid -> boss, creature type) makes it fair-fight, Threat Elite/Boss, and dragon/giant
  boss stomps (ZeldaTypeOf). `.ztest off` despawns all. Installed mangosd 31703a48 (backup mangosd.before-ztest.exe
  052346f7). To remove: drop HandleZeldaTestBodyCommand, its Chat.cpp/.h lines, s_testBodies/ZeldaTestBody/ZeldaTypeOf
  (stomp check back to info->CreatureType) and the ThreatOf test lines.
- 2026-12-17: the heavy blow wind-up now moves in slow motion instead of freezing (user, after testing .ztest): the hold
  clip's speed each frame = (pose - seek) / (time left until release), clamped 0.02-4.0, so the body draws back slowly
  for the whole 1.6 s cast and reaches its pose as the blow lets go (zelda_windup.rs; commit 3c7d28ca). Installed
  benilla 73ddc1d0 (backup benilla.before-slowwind.exe bc6dcb66). .ztest still installed (remove after testing).
- 2026-12-17: the user approved the slow-motion wind-up ("perfect") and asked: told heavy blows and chip swings for every
  enemy except normal world enemies (already so: ZeldaFairFight = every non-normal rank), and heavy blows / charged
  bolts ("shadow balls") used often by bosses only. HeavyInterval now: Boss 4.5-6.5 s (first 2.5-4 s), Elite 13-19 s
  (first 6-9 s), rare 16-24 s (first 8-12 s); settings Zelda.HeavyIntervalBoss/Elite/Rare = "min-max" ms (commit
  3379dbd4). Installed mangosd ce2a683c (backup mangosd.before-often.exe 31703a48). .ztest still installed.

## Earthbreaker replaces Leaping Strike (installed 2026-12-17, commit 484b6fd3)
- Approved renders: earthbreaker_kneel_smash.png (solo-wow/tools/earthbreaker_render/render_kneel.py + kneel.py).
  The user chose the Kneel Smash (not the leap: Special2H is the jump attack's) and damage that follows the mound.
- Berserker Stance charged attack (hold sword key; ".zspin 1"): rage >= max (100) -> FULL (spends all rage), else
  50 -> HALF. ZeldaEarthbreaker: Berserk Fury 40061 at once (dummy aura, bp 25/50, 10 s; Unit::GetCritMultiplier
  adds ZeldaBerserkFuryCrit: a 200% crit does 225%/250%). After EB_SMASH_DELAY 350 ms, ZeldaEarthbreakerUpdate (in
  ZeldaPlayerUpdate) runs the mound from the hero's front along his facing at 16/1.4 yd/s to 10 (half) / 16 (full)
  yd: plays 40056 (dust + shake) at the smash, summons creature 190990 (031_earthbreaker.sql: "Earthbreaker
  Mound", Dirt Mound 15712's DisplayId1, faction 35, unselectable/immune, scale 0.7) every 1.2 yd for 0.7 s (trail
  fades from the back), and hits each enemy in the 3 yd strip once when the front reaches it: spell 40008 (now
  named Earthbreaker, melee class, armor-exempt as before) for 2x AP (half) / 3x AP (full).
- Old: Leaping Strike + Berserker's Fury stacks, recorded in solo-wow/content/removed/leaping_strike.md.
- Hero clip 156 Kneel Smash (solo-wow/tools/port_kneel.py, also run by build_hero.build_files after port_flip):
  lower body Ready2H -> SpellKneelLoop (keys read by track range: 141's keys lie outside its window), upper body
  (key bone 4 and under) Attack2H 0.31 -> 0.62 with a 25 deg forward lean on the spine; 0-200 raise, 200-450 drop
  and smash, hold to 1100, rise to Ready2H by 1500 ms. Check frames: earthbreaker_render/check_clip.py.
  patch-Z = installed patch-Z with Spell.dbc (40008 renamed, 40061 added) and HumanMaleHero.m2 replaced (only those).
- Benilla: ZeldaSwingAnim step 11 -> (KNEEL_SMASH_CLIP 156, 0) (input_verbs lets 11 through the 1-4 clamp).
  Addon: ChargedAttackName "Earthbreaker", bar shows "(full)"/"(half)", ZeldaSwingAnim(11, 1.5).
- Installed: mangosd b4bc313a (backup mangosd.before-earthbreaker.exe ce2a683c), benilla c88ca0c8
  (benilla.before-earthbreaker.exe 73ddc1d0), patch-Z 0c18b582 (patch-Z.MPQ.before-earthbreaker ffc22910),
  006 b6764019 (006_mastery.sql.before-earthbreaker edca75fb), new zelda-sql\031_earthbreaker.sql 21e12c0a,
  ZeldaControls.lua 93fa945e (ZeldaControls.lua.before-earthbreaker 9daceeb3). .ztest still in this server build:
  remove it with the next server change. Untested live; if the mound shows nothing, 15712's display may be an
  invisible trigger model - then pick another dirt model.
- 2026-12-17 Earthbreaker fixes (user's first test: no underground effect; wants the raised pose while charging and
  Ouro's ground sound; commit d23500c9):
  - Why nothing showed: Ouro's Dirt Mound (15712) is the Invisible Stalker body (display 15294 = model 1731,
    InvisibleStalker.mdx); its look is Dirt Mound Passive (26092) casting Quake (26093, SpellVisual 7430, AQ kit 6466,
    in patch.MPQ) every second. 031_earthbreaker.sql now makes 190990 with display 11686 (Invisible Stalker) directly;
    each mound plays SMSG_SPELL_GO 26093 (visual only) 200 ms after it spawns (EB_QUAKE_AFTER: the client only knows
    the mound from the next update; ZeldaEarthbreakerQuakes). Mounds every 1.5 yd, 0.9 s life.
  - Sound: no Ouro-named SoundEntries exist; plays 1485 EarthquakeCameraShake (Sound\Spells) once at the smash, plus
    whatever Quake's kit carries.
  - The smash visual played twice (ebSpawned==0 test): now state.ebSmashed. EB_SMASH_DELAY 250 ms (from the held pose).
  - Charge pose: guard kind 6 (EARTHBREAKER_CHARGE_POSE 0.2/1.5 of clip 156, raise 0.2 s) from SPIN_BAR_DELAY while the
    sword key is held in Berserker Stance with rage; release past SPIN_HOLD -> ZeldaGuardAnim(6,false) plays the rest
    (the smash) + ".zspin 1"; an early let-go sends ZeldaGuardAnim(6,false,-1): ZeldaGuard.cancel skips the clip to its
    end (ready stance). input_verbs lets kind 6 through and passes a negative secs.
  - .ztest removed (HandleZeldaTestBodyCommand, s_testBodies, ZeldaTypeOf; stomp check back to info->CreatureType).
  - Installed: mangosd 00792847 (mangosd.before-ebfix.exe b4bc313a), benilla da5e620f (benilla.before-ebfix.exe
    c88ca0c8), 031 73569d54 (031_earthbreaker.sql.before-ebfix 21e12c0a), ZeldaControls.lua 18e2857a
    (ZeldaControls.lua.before-ebfix 93fa945e). patch-Z unchanged (0c18b582).
- 2026-12-18 the user approved the ground effect and the sound ("perfect"); a crit did about 11000, so Earthbreaker
  became FULL RAGE ONLY (commit 7323b0ef): the server refuses below max rage ("Earthbreaker needs full rage"; no set
  discount applies) and spends it all; always 16 yd, 3x attack power, Berserk Fury +50% crit damage 10 s (40061 base
  points 49; the half tier is gone). Addon: EARTHBREAKER_HOLD 5.0 s charge (ChargeHold(); Spin Attack and Shield Slam
  keep SPIN_HOLD 0.8), SpinRageShort = rage < max for Earthbreaker, bar says "needs full rage". Tooltips updated.
  Installed: mangosd 37f5701a (mangosd.before-ebfull.exe 00792847), patch-Z 0367e558 (patch-Z.MPQ.before-ebfull
  0c18b582; only Spell.dbc changed), 006 08e54b4d (006_mastery.sql.before-ebfull b6764019), ZeldaControls.lua de98ea83
  (ZeldaControls.lua.before-ebfull 18e2857a). benilla unchanged (da5e620f).
- 2026-12-18 Earthbreaker tweak (commit d32f658b): in Berserker Stance the charge can't START without a full rage
  bar - the sword press is then just a swing (no bar, no raised pose), since a charge without the rage was useless;
  charge time 5 s -> 3 s (EARTHBREAKER_HOLD 3.0). Spell 40008 tooltip "Charge for 3 sec". Server: comment only
  (the installed mangosd 37f5701a already refuses below full rage; CI's rebuild for this commit need not be installed).
  Installed: patch-Z 57a73cdb (patch-Z.MPQ.before-eb3s 0367e558; only Spell.dbc 40008's text changed), ZeldaControls.lua
  c6212ee5 (ZeldaControls.lua.before-eb3s de98ea83). mangosd, 006 (08e54b4d) and benilla unchanged.

## Guard-key moves without a shield (renders approved 2026-12-18 "perfect"; installed, see below)
- The user calls it "key 2" (the guard key; the addon's HELP lists it as "3 shield"). The move is picked by what the
  hero holds, in any stance: shield -> block (unchanged); two-hander -> Guard Crush; two one-handers (or one with
  nothing in the off hand) -> Dash Step + Flurry Rush.
- Renders: guard_crush_concept.png, dash_step_flurry_rush_concept.png (Claude outputs; scripts in
  solo-wow/tools/key2_render/: hero.py shared mannequin, render_guard_crush.py, render_dash_step.py).
- Proposed Guard Crush: 15 rage, 6 s cooldown, 3 yd lunge (ShieldBash 59 legs + Parry2H 22 arms), one normal swing;
  into a heavy-blow wind-up / boss stomp: the blow is cancelled + 2 s stagger (stun clip 14 until step 5); else a
  2 yd knockback shove.
- Proposed Dash Step: free, 1.2 s cooldown, 4 yd in 0.2 s the way the hero moves (back with no key; locked on,
  left/right circle), Dodge clip 30. Started in the last 0.4 s before a heavy blow / stomp lands -> Flurry Rush:
  3 s, enemy stunned + slow-motion look, blue screen tint, every sword press an instant hit (no swing lock, ~8 hits),
  once per heavy blow.
- INSTALLED 2026-12-18 (commit 685a683c, user: "perfect now let test it in game"):
  - Server (.zcrush, .zdash; Chat.cpp/.h): ZeldaState crushReadyAt/crushAt/crushTarget, dashReadyAt/dashAt,
    flurryUntil/flurryStep. Guard Crush: Style::TwoHanded only, 15 rage (150), 6 s cooldown, KnockBackWithAngle lunge
    (3 yd max, to sword reach of the selected enemy within 3+stop+2 yd, lift 2.0 = 0.21 s); ZeldaGuardCrushLand in
    ZeldaPlayerUpdate: 40062 Guard Crush (weapon damage, CastCustomSpell, JUMP_HIT_VISUAL); target winding up
    (ZeldaWindingUp: 40011/40012/40057/40059 current) -> ZeldaBreakGuard (interrupt, glow off, 7922 forced 2 s
    past immunity) + "Guard broken!"; else MovePushedBack 2 yd. Dash Step: not two-hander, no shield, 1.2 s cooldown,
    KnockBackWithAngle 19.5/2.0 (about 4 yd), dashAt stamped, no invulnerability. ZeldaPerfectDash (dash <= 400 ms
    before the blow, used up) checked first in ZeldaHeavyBlowLands (melee) and per hero in ZeldaStompLands ->
    miss + ZeldaFlurryRush: flurryUntil +3 s, slashReadyAt 0, ZeldaBreakGuard 3 s, 40063 forced 3 s, hidden
    "ZFLURRY:3000", "Flurry Rush!". HandleZeldaSlashCommand in a Flurry: 150 ms lock, one hand per press (off hand
    on even presses when dual wielding).
  - Spells (build_mastery): 40062 Guard Crush (2816 clone, visual 7898), 40063 Flurry Rush hold (dummy aura, 3 s,
    no visual). patch-Z = installed 57a73cdb + Spell.dbc (40062/40063) + HumanMaleHero.m2 with clip 157
    (tools/port_crush.py: lower Ready2H -> ShieldBash 0.10-0.21, upper Ready2H -> Parry2H 0.40; 0-150 brace,
    -300 lunge, -450 hold, -650 recover; also run by build_hero after port_kneel).
  - Benilla: ZeldaSwingAnim 12 -> GUARD_CRUSH_CLIP 157, 13 -> DASH_STEP (Dodge 30) (input_verbs lets 11-13 through);
    aura_visual zelda_flurry_nodes(40063) = Tint #8cb4ff + AnimRate 0.15, armed by spell_visual's aura watcher
    without a kit; apply_aura_anim_rate: a rate in (0,1) pauses and steps the clips by dt*rate*speed (slow motion).
  - Addon: ZeldaControls_GuardMove on the guard key without a shield (two-hander -> ZeldaSwingAnim(12, 0.65) +
    ".zcrush", local 6 s / 15 rage mirror; else dash way b/l/r/f from the held movement keys, ZeldaSwingAnim(13, 0.3),
    ".zdash x"); ZFLURRY -> flurryUntil, blue full-screen tint (alpha 0.22, fades over the last 0.5 s), sword presses
    alternate ZeldaSwingAnim 1/2 at 0.18 s with ".zslash n 1 0". HELP text updated.
  - Installed: mangosd 574b09da (mangosd.before-key2.exe 37f5701a), benilla ce67a5a7 (benilla.before-key2.exe
    da5e620f), patch-Z 46a27cf8 (patch-Z.MPQ.before-key2 57a73cdb), 006 df98dae8 (006_mastery.sql.before-key2
    08e54b4d), ZeldaControls.lua 02fcf50b (ZeldaControls.lua.before-key2 c6212ee5).

## Key-2 v2 + enemy guard (renders sent 2026-12-18 evening; user's answers below; INSTALLED, see the end)
- User's test notes on the installed key-2 moves: Guard Crush -> a straight 20 yd Intercept-style charge (Intercept's
  animation and sound, keep the hit effect), no target needed, the body is the hit box, every enemy in the way hit.
  Dash Step -> Intercept animation + sound with a BLUE trail, goes around to the enemy's back and starts the Flurry
  Rush there, with Sweeping Strikes' swirl (user: "swirling effect"); usable ONLY while an enemy is using a heavy blow
  or a shadow ball, or is on guard.
- Enemy guard (new). User's answers: damage over time applied before a guard keeps ticking. Normal enemies: guard
  only at low health, once per fight, step back first, 4 s, they don't move or turn; blocks all hits and effects
  except Guard Crush, Dash Step, Earthbreaker, the Shield Slam charge attack, the plunge, hits from behind. Elites and
  bosses (replaces the 4 s guard for them): a 2 s guard the moment the hero starts charging, no step back, 2 s
  cooldown, can't be broken by any ability; a charged attack landing during it -> counterattack (stun + damage of
  their best attack); holding past the 2 s lets the charged attack land.
- Renders: guard_crush_v2_charge.png, dash_step_v2_behind.png, enemy_guard_concept.png (Claude outputs; scripts
  solo-wow/tools/key2_render/render_crush_charge.py, render_dash_behind.py, render_enemy_guard.py; creature
  bodies from the /tmp/crx dumps, CombatWound 9 held at its brace).
- Proposals on the sheets: Guard Crush 15 rage / 6 s, ~0.8 s, ~2 yd wide, stops at walls/drops/deep water, breaks
  wind-ups and normal guards, passes harmlessly through the elite counter guard. Dash Step: 10 yd, locked target
  first else nearest qualifying, lands 1.5 yd behind, ~0.4 s, breaks the wind-up, once per wind-up/guard; asks to
  confirm the elite counter guard does NOT open it. Normal guard at 30% health, pale bubble. Counter guard triggers
  on any charge bar (Spin, Earthbreaker, Shield Slam, Charged Shot) within 10 yd; counter = 2 s stun + their heavy
  blow's damage (casters: shadow ball); other hits into it just Blocked.
- User's answers on the sheets: 30% health is fine; the counter stun lasts 2 s; NOTHING breaks the elite/boss
  counter guard, but a hit from behind gets through as a direct hit (not a break) - so Dash Step (from behind)
  works on it and its Flurry lands, the guard staying.
- INSTALLED 2026-12-18 ~18:20 (commit 27431476):
  - Server: Guard Crush ".zcrush [l]" = MoveCharge 20 yd (GetFirstCollisionPosition; "l" aims at the locked
    enemy) at BASE_CHARGE_SPEED 27, PlaySpellVisual Intercept 20252 (visual 29: ChargeTrail, dust, red weapon
    streak, sound 3330); ZeldaGuardCrushUpdate hits every enemy within 1 yd + bounding of the path once
    (40062, weapon damage), breaking wind-ups and normal guards (2 s stagger), passing through counter guards.
    15 rage / 6 s. Dash Step ".zdash": only while ZeldaDashCandidate finds an enemy within 10 yd winding up
    (heavy blow, shadow ball, stomp) or wearing 40066/40067 (locked target first, else nearest); "ZDASH:1/0"
    tells the addon (scan every 200 ms); MotionMaster::MoveChargePath (new) arcs round the shorter side
    (2 control points at reach+2.5 yd) to 1.5 yd behind, ~0.4 s, facing its back; PlaySpellVisual 40064
    (visual 29); on arrival ZeldaFlurryRush. Flurry presses also PlaySpellVisual 40065 (visual 7902 = Sweeping
    Strikes 211 impact kit 353 only) on the hero. Old perfect-dash/0.4 s window, the lunge and the shove removed.
  - Enemy guard: ENEMY_GUARD 40066 (stun aura, visual 7903 = PW:Shield state kit 847 bubble), normal enemies
    (Threat::Normal and not rare) at <= 30% health, once a fight (reset when back above 60%): MovePushedBack 2 yd,
    then the aura 450 ms later for 4 s. COUNTER_GUARD 40067 (stun aura, visual 7904 = Recklessness state kit 825):
    ".zcharge" (addon, once per press when a charge bar starts: sword or bow) -> every elite/rare/boss attacker
    within 10 yd not casting/stunned, 2 s, again 2 s after it ends. Hooks: Unit::CalculateMeleeDamage
    (ZeldaGuardBlocksMelee -> full MELEE_HIT_BLOCK), Unit::SpellHitResult (ZeldaGuardBlocksSpell ->
    SPELL_MISS_BLOCK), ZeldaForceAura (ZeldaGuardStopsAura). ZeldaGuardStops: normal guard - behind or a pierce
    (40062, 40008 Earthbreaker, 40038 plunge, 23922 Shield Slam, t_guardPierce = Flurry presses) gets through and
    removes the guard; counter guard - behind gets through (guard stays), front blocked, a charged attack (Spin
    = t_meleeMultiplier > 1, Earthbreaker, Shield Slam, a pending Charged Shot) queues state.counterFrom ->
    ZeldaCounterattack next update: hero max health * HeavyShare(threat) (shadow ball for casters, FAIR_HEAVY_BLOW
    log otherwise), the 40062 spark on the hero, HEAVY_STAGGER 2 s, "Countered!". DoTs keep ticking (ticks are
    not hits).
  - Spells: 40062 text, 40064 Dash Step (visual 29), 40065 Flurry Rush swirl (7902), 40066 Guard (7903), 40067
    Counter Guard (7904). patch-Z = installed 46a27cf8 + Spell.dbc + SpellVisual.dbc (7902-7904) + NEW
    Spells\ZeldaDashTrail.m2 (solo-wow/tools/blue_charge_trail.py on the player's model.MPQ Spells\ChargeTrail.m2:
    particle colours and ribbon colour -> #3c9cff).
  - Benilla: creature_anim/zelda_guard.rs (CastHold of the guard pose while 40066/40067 is on the unit:
    character bodies Parry1H 21 at 0.35, others CombatWound 9 at the brace - bear/wolf .25, raptor .20,
    giant/golem .30, dragon .30, scorpion/spider .35, else .25 - reached in 0.2 s, then frozen); spell_visual
    play_kit: spell 40064 -> weapon streak blue (#3c9cff) and Spells\ChargeTrail.mdx swapped for
    Spells\ZeldaDashTrail.mdx.
  - Addon: guard key without shield -> two-hander ".zcrush" (" l" when locked on); one-handers ".zdash" only while
    the DASH STEP [2] prompt (ZDASH:1) shows; ".zcharge" when a charge bar starts. ZeldaSwingAnim 12/13 no longer
    used (clip 157 stays in the model).
  - NOTE: before this install the PC's benilla.exe was NOT the one installed at key2 (ce67a5a7) but an unrecorded
    253 MB build (8f18b753, mtime 2026-12-18 ~02:01, has capture code: a dev/debug build); kept as
    benilla.before-key2v2.exe.
  - Installed: mangosd de54515f (mangosd.before-key2v2.exe 574b09da), benilla 39cb8eef (benilla.before-key2v2.exe
    8f18b753), patch-Z f157e5b5 (patch-Z.MPQ.before-key2v2 46a27cf8), 006 c6431dce (006_mastery.sql.before-key2v2
    df98dae8), ZeldaControls.lua d3268e64 (ZeldaControls.lua.before-key2v2 02fcf50b).
- 2026-12-18 ~19:00 TEST build for the guard test (commit 73e43a25; user: "can we tested in debug also add the
  command to spawn each enemy type"): ".ztest <human|bear|wolf|raptor|giant|golem|dragon|scorpion|spider|basic>
  [normal|elite|boss]" summons a test enemy (Kobold Vermin underneath, the body's display; human = display 1276
  with a Worn Shortsword) 8 yd ahead (14 for dragon/giant), at the hero's level, x3 health (boss x8); "normal" =
  Threat::Normal (guards once at 30%), "elite" (default) = counter guard + heavy blows, "boss" = heavy blows often,
  dragon/giant boss stomps; ".ztest off" despawns them. Hooks: ZeldaTestBody in ZeldaFairFight, ThreatOf and the
  stomp's ZeldaTypeOf. Server.log lines: "zelda test:", "zelda guard:" (step back, guards, counter guard, every hit
  on a guard: front/behind, pierce, charged; counters), "zelda crush:" (charge length, hits), "zelda dash:" (round
  whom, length/speed, landed). Benilla logs "zelda guard: display ... -> (clip, pose)" once per body.
  REMOVE .ztest (and the log lines if noisy) after the test.
  Installed: mangosd 5507ab20 (mangosd.before-ztest2.exe de54515f; mangosd.before-ztest.exe is the OLD one from
  the heavy-blow test), benilla a66002c9 (benilla.before-ztest.exe 39cb8eef). Patch-Z, 006, addon unchanged.
- 2026-12-18 ~23:00 guard test round 1 results + fixes (commit 8f796dd5). Server.log of the test: only "elite" test
  enemies were summoned (no "normal"), no counter guard ever fired (no .zcharge reached the server near them, or
  none was sent - now logged), Dash Step and Guard Crush worked (blue trail seen). User's notes and the fixes:
  - "enemies under 30% dont use guard": elites never 30%-guard by design (counter guard only); for normal enemies a
    hit could kill past 30% between the 200 ms scans -> Unit::DealDamage now calls ZeldaEnemyGuardHold: a player's
    hit that would take a normal enemy (guard unused) from above 30% to/below it stops at 30% and the guard is
    triggered at once (step back, aura 450 ms later). ".zcharge" logs the attackers and each skip reason.
  - Dash Step: the enemy now freezes when the dash STARTS (interrupt, glow off, HEAVY_STAGGER for the dash time +
    400 ms, unless already guarding) so it can't turn to face the hero before he lands behind it.
  - Sweeping Strikes swirl not seen (SPELL_GO 40065 arrives, hits=1, impact kit 353 InnerFire_Base is faint):
    kept, plus FLURRY_SWIRL 40068 forced on the hero for the 3 s Flurry (state-only visual 7905 = Adrenaline Rush
    3260's state kit 3854, adrenalinerush_cast_base).
  - Flurry Rush presses: t_meleeMultiplier 0.2 (20% of a weapon swing each).
  - Guard Crush: no cooldown (rage 15 kept; one charge at a time).
  - The Dash Step cue: the DASH STEP [2] box removed; a blue "!" over the hero's head instead - Benilla
    quest_markers::ZeldaOverheadMark (TalkToMeBlue.m2 from interface.MPQ, seated like a quest marker over our own
    SelfGuid), switched by the addon with ZeldaGuardAnim(7, on) on "ZDASH:1/0" (script_calls kind 7).
  - AGAIN the PC's benilla.exe had been replaced by an unrecorded 253 MB build (66f0b36c, mtime 2026-12-18 21:43,
    between my install and the user's test; it had the key-2 code since the blue trail showed) - kept as
    benilla.before-fix3.exe. Another workflow also pushes to the repo (6ead3278, build-windows); unknown source.
  - Installed: mangosd 32c83e9f (mangosd.before-fix3.exe 5507ab20), benilla 8a7e0b9b (benilla.before-fix3.exe
    66f0b36c), patch-Z 1923a5f7 (= f157e5b5 + Spell.dbc 40068/40062 text + SpellVisual 7905; patch-Z.MPQ.before-fix3
    f157e5b5), 006 6e62547a (006_mastery.sql.before-fix3 c6431dce), ZeldaControls.lua 8b7c0a9b
    (ZeldaControls.lua.before-fix3 d3268e64). .ztest and the zelda log lines still in.
- 2026-12-19 guard test round 2 (user: "everything else is perfect"). Server.log confirms: a normal test enemy
  stepped back and guarded at 23%; counter guards rose on .zcharge (skips logged: "casting", "stunned"); a counter
  fired. Changes (commit after 173de774):
  - The normal enemy's guard look: Shield Wall's instead of the bubble - SpellVisual 7903 is now KIT_VISUALS
    (source 345 Shield Wall, state kit = its impact kit 158: DefensiveStance_Impact_Chest + sound 3660).
    Installed patch-Z 26fe6250 (patch-Z.MPQ.before-shieldwall 1923a5f7; only SpellVisual row 7903 state 847 -> 158).
  - Rage no longer drains out of combat: PC mangosd.conf Rate.Rage.Loss = 1 -> 0 (f6f72544; backup
    mangosd.conf.before-rage 4b673cc5), and the CI conf template (mangosd.conf.dist.in) set to 0 too.
  - mangosd (32c83e9f), benilla (8a7e0b9b), 006, addon unchanged. .ztest and the zelda log lines still in.
- 2026-12-19 keys swapped (user: "swap the bottom 2 and 3 since im still using bottom 3 to make the key2
  abilities"): ZeldaControls KEYS_VERSION 10 - 2 (and NUMPAD2) = ZELDA_SHIELD (shield / Guard Crush / Dash Step),
  3 (and NUMPAD3) = ZELDA_BOW; accounts on 5-9 get the swap on next load (SetBinding + SaveBindings), new ones
  get it from DEFAULT_KEYS; HELP text and setup.ps1's message updated. From now on "key 2" really is the guard key.
  Installed ZeldaControls.lua 8d45a9de (ZeldaControls.lua.before-keyswap 8b7c0a9b).

## Step 5 stagger: concept render (sent 2026-12-19, NOT installed, waiting for approval)
- User: "let continue with 5". Render stagger_concept.png (Claude outputs; solo-wow/tools/stagger_render/
  render_stagger.py, creature bodies from the /tmp/crx dumps). .ztest and the zelda log lines are kept for
  testing step 5, to be removed after it.
- Proposal: a hidden stagger meter per enemy (normal 100, elite 200, boss 400). Fill: one-hander swing 8, each
  dual-wield hand 5, two-hander 15, combo 3rd slash x1.5, Spin 20/strike, Earthbreaker 60, Shield Slam charge 50,
  Guard Crush 40, jump attack 30, plunge 40, shield block of a heavy blow 50, Flurry press 6, arrow 5, Charged
  Shot 25, boomerang 5; drains 5 s after the last hit over ~5 s. Past half: hits play CombatCritical (10) instead
  of the flinch. Full: down 3 s (bosses 2 s) - humanoids kneel (141 SpellKneelLoop), other bodies Death (1) held
  at 0.3 (golem 0.45) - stars, "Staggered!", wind-up broken, +50% damage taken; then 5 s immune. Today's short
  staggers (guard broken, shield block, Flurry hold) to use the reel pose (CombatCritical held at 0.3).
- 2026-12-19 step 5 stagger IMPLEMENTED (user: "looks perfect now import it into the game to test it"), commit
  8cb1641f (CI runs 50546744301 solo / 50546744244 zelda):
  - Server (solocraft.patch, ZeldaCommands.cpp "stagger (step 5)" block before .zcharge): s_staggers per enemy
    {meter, lastHit, immuneUntil}; caps normal 100 / elite or rare 200 / boss 400 (ZeldaStaggerCap). Points
    (ZeldaStaggerPoints) as in the proposal; t_staggerScale = 1.5 on the combo's 3rd slash; Spin via
    t_meleeMultiplier > 1, Flurry via t_guardPierce. ZeldaStaggerHit called in Unit::DealDamage before
    ZeldaEnemyGuardHold: an enemy already down takes x1.5 and fills nothing. Break at full (not while a COUNTER_GUARD
    is up, not on a killing hit): interrupt, remove wind-up glow / ENEMY_GUARD / 40070 / HEAVY_STAGGER, force
    STAGGER_DOWN 40069 3 s (boss 2 s), "<name> is staggered!", then 5 s immune. Past half: STAGGER_REELING 40070
    (7.5 s). Blocked heavy blow adds 50 (ZeldaStaggerAdd in ZeldaHeavyBlowLands). Logs "zelda stagger: ...".
  - build_mastery: 40069 Staggered (_GUARD_AURA stun, SpellVisual 2816 Charge Stun stars), 40070 Reeling (dummy
    aura 4, no visual). Spell.dbc: only rows 40069/40070 added.
  - Benilla: creature_anim/zelda_guard.rs holds Down (40069: character bodies SpellKneelLoop 141 @0.12, others
    Death 1 @0.3, golem 0.45) > Guard > Reel (HEAVY_STAGGER 7922: CombatCritical 10 @0.3); reeling() for 40070 and
    driver.rs makes the wound flinch CombatCritical while reeling.
  - Installed: mangosd e5a6b423 (mangosd.before-stagger.exe 32c83e9f), benilla 3e30547d (benilla.before-stagger.exe
    7f9f8a92 - NOTE: the PC benilla was 7f9f8a92, not my 8a7e0b9b: a third unrecorded replacement), 006 23250b46
    (006_mastery.sql.before-stagger 6e62547a). patch-Z 30e34f43 NOT installed yet: after the backup
    patch-Z.MPQ.before-stagger (26fe6250, same bytes as the live file) was written, the live patch-Z.MPQ reported
    "hardlinked (nlink > 1)" and every write to it failed ("fetch or write failed"); device_bash unavailable (no
    disk space for the VM). Waiting on the user to remove/move patch-Z.MPQ.before-stagger, then install and
    re-make the backup as patch-Z.MPQ.before-stagger-b. .ztest and the zelda log lines still in.
- 2026-12-19 .ztest x5 health (user: "give the test enemies more health cus they die quickly give them x5 current
  health"): normal/elite test bodies x15 (was x3), boss x40 (was x8). Commit 30d94c3a; installed with stagger v2.
- 2026-12-19 patch-Z "hardlink" refusal cleared by itself (patch-Z.MPQ staged fine again at 16:43 with
  patch-Z.MPQ.before-stagger still present). Not making identical-content backups of patch-Z any more: the
  stagger v2 install reuses patch-Z.MPQ.before-stagger (26fe6250) as its backup.
- 2026-12-19 STAGGER v2 (user tested v1: "for creatures like the bear i couldn't tell if it was staggering" +
  new rules; answers: icon "B. Circling stars", meter removed, normal = Spin Attack + Earthbreaker, dungeon
  bosses follow the elite rule; then "dont add stagger with shield block, just leave shield block like it
  was"). Commits 0090842d + 93927de7 (CI solo 50565208057, zelda 50564248329; solo 50564248352 cancelled):
  - REMOVED (record): the hit-by-hit meter (ZeldaStaggerCap / ZeldaStaggerPoints / ZeldaStaggerFill /
    ZeldaStaggerAdd, s_staggers, t_staggerScale on the combo's 3rd slash), the reel past half (spell 40070
    Reeling: build_mastery row, ZeldaCommands STAGGER_REELING, Benilla zelda_guard reeling() + the driver.rs
    CombatCritical flinch), and v1's +50 stagger from a shield block. The 40070 spell_template row may stay
    in the DB (006 no longer writes or deletes it; unused).
  - Server: ZeldaStaggerDown(hero, c, why) - refuses with a counter guard up, already down, or within 5 s of
    getting up; interrupt, remove glow/ENEMY_GUARD/HEAVY_STAGGER, StopMoving, force 40069 3 s (boss 2 s),
    "zelda stagger: ... staggered by <why>" log. Normal enemies (ThreatOf Normal): ZeldaStaggerHit in
    DealDamage on a non-killing Earthbreaker hit or Spin strike (melee, t_meleeMultiplier > 1); "<name> is
    staggered!". Elites + dungeon bosses (not ZeldaRaidBoss = Boss on a raid map): ZeldaKey2Stagger on
    Guard Crush through a wind-up ("Guard broken! <name> is staggered!") and Dash Step at the dash START if
    winding up (instant: it never turns; Flurry Rush skips its old stun when 40069 is on). Shield block
    unchanged (Stagger 2000 as before). Raid bosses: no stagger until each gets a weakness (to do, boss by
    boss, e.g. Onyxia + ice arrows while flying). Down still x1.5 damage taken.
  - Stars mark: solo-wow/tools/stagger_stars_m2.py builds Interface\Buttons\ZeldaStaggerStars.m2 (73086957)
    from the PC interface.MPQ's TalkToMe.m2 (gold "!" rig/gradient/glow; three crossed star prisms on a 0.3
    ring; bone rotation 1/3 turn per bob loop). Added to patch-Z with solo-wow/tools/mpq_add_files.py.
    Benilla quest_markers ZELDA_STAGGER_MODEL over every unit with 40069 (outranks quest markers); all the
    .ztest bodies have attachment 18. Render: solo-wow/tools/stagger_render/render_stagger_icon.py.
  - Installed: mangosd d94e0641 (mangosd.before-stagger2.exe e5a6b423), benilla 5ee7ab08
    (benilla.before-stagger2.exe 3e30547d), patch-Z 530c1e9f (= 26fe6250 + Spell 40069 + the stars m2;
    backup patch-Z.MPQ.before-stagger 26fe6250), 006 57253aa4 (006_mastery.sql.before-stagger2 23250b46).
    Server.log before install did not end "Halting process..." (last line 17:51, mid-fight) but mangosd.exe
    was not locked: closed without a clean halt. .ztest and the zelda log lines still in.
- 2026-12-19 user tested stagger v2 (Server.log: Dash Step staggers an elite at the dash start, "just back up"
  refusals logged), then asked (commit fb712bf2, CI solo 50569513270 / zelda 50569513259):
  - "for elite and boss also have the shield wall animation when guarding like the normal enemies": COUNTER_GUARD
    40067 SpellVisual 7904 -> 7903 (Shield Wall, as ENEMY_GUARD). 7904 (Recklessness glow) stays in
    SpellVisual.dbc unused.
  - "for Dash Step add a 5s cooldown and when is in cooldown the blue ! doesn't appear": ZeldaState.dashReadyAt,
    DASH_COOLDOWN_MS 5000 from the dash's start; .zdash refuses and the 200 ms scan sends no "ZDASH:1" while
    ZeldaDashCooling. Tooltip says 5 sec cooldown.
  - "Guard Crush increase the rage required to 20": GUARD_CRUSH_RAGE 150 -> 200, notice and tooltip 20.
  - "when im stunt or out of control of my character i can not swing in real time": Benilla script_calls.rs
    drops ZeldaSwing, ZeldaRoll and a guard raise (ZeldaGuard held=true; let-go still passes) while
    Player.control_lost or the hero's UNIT_FIELD_FLAGS has stunned/pacified/confused/fleeing/possessed
    (ZELDA_NO_CONTROL_FLAGS). The server's CanAct already refused the .zslash itself.
  - "Guard Crush trail blue too": new visual-only spell 40071 GUARD_CRUSH_LOOK (Intercept visual 29) played
    instead of Intercept rank 1 (20252, INTERCEPT_LOOK removed); Benilla spell_visual zelda_blue_charge()
    covers 40064 and 40071 (blue streak + ZeldaDashTrail). Real Intercept keeps its red trail.
  - ZeldaControls.lua: comments + HELP text only (20 rage, Dash Step 5 s cooldown).
  - Installed: mangosd 0bce3bc1 (mangosd.before-ctrl.exe d94e0641), benilla a7ee6298 (benilla.before-ctrl.exe
    5ee7ab08), patch-Z 90a3277f (patch-Z.MPQ.before-ctrl 530c1e9f; Spell.dbc: 40067 visual, 40062/40064 text,
    +40071), 006 6101337c (006_mastery.sql.before-ctrl 57253aa4), ZeldaControls.lua 09ca1f72
    (ZeldaControls.lua.before-ctrl 8d45a9de). Installed first, backups written after (avoids the identical-
    content link). Server.log ended "Halting process..." before install. .ztest and the zelda logs still in.
- 2026-12-19 user: "everything seem perfects just increase the cooldown to 10s instead of 5s for the dash key 2
  ability". Commit 92397b7a (CI solo 50572241416): DASH_COOLDOWN_MS 5000 -> 10000; Dash Step tooltip and
  ZeldaControls HELP/comment say 10 s. Installed mangosd 74160171 (mangosd.before-dash10.exe 0bce3bc1), patch-Z
  982c9246 (patch-Z.MPQ.before-dash10 90a3277f; only Spell.dbc 40064's text), ZeldaControls.lua 3d25aac3
  (ZeldaControls.lua.before-dash10 09ca1f72). benilla a7ee6298 and 006 6101337c unchanged. Server.log ended
  "Halting process..." before install.
- 2026-12-19 checklist (Claude Doc df25dd24..., rev 196-198): under Fair fight > Stagger, an "In game since
  2026-12-19" paragraph with the current rules, and a new item "Pending: raid bosses are staggered only by their own
  weakness..." (user: "lets wait for the stagger for the raid bosses since we still need to create the weaknesses
  and ice arrows fire arrows and light arrows and other items").
- 2026-12-19 STAGGER v3 (user: "keep the stagger meter for dungeon bosses only and this will be good for your
  suggested perfect block so for dungeon bosses remove the stagger elite rule and replace it with the stagger
  meter"; answers: reel past half yes, key-2 break adds a big chunk, keep v1 numbers). Commit 8aa358b2 (CI solo
  50574732948, zelda 50574732941):
  - Server: ZeldaMeterBoss = ThreatOf Boss and not a raid map (.ztest bosses count). s_staggerMeters per boss
    {meter, lastHit}; STAGGER_BOSS_METER 400; ZeldaStaggerPoints = v1's table (t_staggerScale 1.5 on the
    combo's 3rd slash, restored); drains after STAGGER_HOLD_MS 5 s over STAGGER_DRAIN_MS 5 s; nothing fills while
    down or within 5 s of getting up; full and not a killing hit -> ZeldaStaggerDown (boss 2 s; it clears the
    meter and Reeling); past half -> STAGGER_REELING 40070 (7.5 s). ZeldaKey2Stagger on a dungeon boss adds
    STAGGER_KEY2_POINTS 50 (and the caller's old short stun runs unless that filled it). Shield block adds
    nothing. Elites keep v2's key-2 rule, normal enemies the Spin/Earthbreaker rule, raid bosses nothing yet.
    Log: "zelda stagger: <name> (<guid>) +N by <why> -> M / 400[ reeling| full]".
  - 40070 Reeling back in build_mastery (dummy aura 4, no visual); Benilla zelda_guard reeling() + the driver.rs
    CombatCritical flinch restored (now "a dungeon boss past half its stagger meter").
  - Installed: mangosd dd37ee2b (mangosd.before-bossmeter.exe 74160171), benilla 177bff07
    (benilla.before-bossmeter.exe a7ee6298), patch-Z f9793d9d (patch-Z.MPQ.before-bossmeter 982c9246; Spell.dbc
    +40070), 006 8962a18d (006_mastery.sql.before-bossmeter 6101337c). Server.log ended "Halting process..."
    (19:45:59, no run since). Checklist Stagger paragraph updated to match (rev 198).
- 2026-12-19/20 stagger v3 test (golem boss, 3 staggers in 3.5 min): server side all right (meter, reel at 200,
  Dash Step +50, counter guard), but "it did not have the stars on top of it". Diagnosis: the client saw 40069
  (zelda-trace: the golem's Down hold, base anim 1, at the stagger times) and Benilla's own loader parses
  ZeldaStaggerStars.m2 fine (2 submeshes, anim 0/190 with the rotation); the stars were a third of the "!"'s size
  and rode the overhead joint, which the golem's held death fall sinks into its body. The first stagger also came
  under Flurry Rush's slow motion (the fall frozen). Drain too harsh: 356 -> 125 over one 8 s pause.
- 2026-12-20 STARS FIX + DRAIN (user: "yes make the changes"; render solo-wow/tools/stagger_render/
  render_stagger_stars2.py): commit a679b6d9 (+ 54b87fb1 PLAY-ZELDA-DEBUG.bat copy at
  solo-wow/tools/zelda_trace/; a "debug/" folder is git-ignored). CI solo 50594430602, zelda 50594430550.
  - stagger_stars_m2.py: RING 0.45, HEIGHT 0.40, OUTER/INNER 0.20/0.085, DEPTH 0.06 (each star ~ the "!"'s height);
    ZeldaStaggerStars.m2 1a92b925 replaced in patch-Z (mpq_add_files.py; nothing else differs).
  - Benilla quest_markers: QuestMarkerRoot.lift / MarkerSeat.lift - the stagger mark's seat is a child of the unit
    entity at CollisionHeight + ZELDA_STAGGER_MARGIN 0.3 yd (world; bake_seat_scale divides by the unit's scale),
    not the overhead joint; slot recorded so the mount check leaves it. Trace tag "zmark": "stagger stars wanted /
    seated / scaled" lines. PC PLAY-ZELDA-DEBUG.bat tags now zroll,fct,use,zmark (.before-zmark kept).
  - Server: STAGGER_DRAIN_MS 5000 -> 20000 (a full meter empties over 20 s after the 5 s hold); STAGGER_REELING lasts
    until the meter would drain under half (hold + (meter - 200)/400 * drain + 100 ms).
  - The user's second test (00:21-00:29) ran on the OLD build (not yet installed): 7 staggers in under 3 min.
  - Installed 00:35 (server ended without "Halting process...", user closed it): mangosd 1aab1ba1
    (mangosd.before-stars2.exe dd37ee2b), benilla 912221a3 (benilla.before-stars2.exe 177bff07), patch-Z a08e4c2d
    (patch-Z.MPQ.before-stars2 f9793d9d), PLAY-ZELDA-DEBUG.bat 7c8c7bd2 (.before-zmark 987d3f18). 006 unchanged.
  - benilla-galahad.exe + PLAY-GALAHAD.bat (scripts\play-galahad.ps1, created 2026-12-19 ~16:07) are the user's
    separate client for graphics changes only, no mechanics (user, 2026-12-20); the earlier "unrecorded 253 MB
    benilla.exe" replacements came from that line of work. Leave it alone; mechanics go in benilla.exe.
- 2026-12-20 stars fix tested: "looks fine" (zmark trace: seated over the golem, lift 2.38 yd, unit scale 0.70).
- 2026-12-20 GUARD WHILE MOVING + SHIELD CLEAVE SWING (user: "the animation for the shield up when im moving or
  jumping doesn't stay up like the one i am standing"; "the one-handed weapon specialization ability that hits back
  the enemies after having 5 blocks ... does the attack hand movement then it will go back with his shield up").
  Commit 3afd73b2 (CI solo 50600827624, zelda 50600827717). Trace showed the masked ShieldBlock (24) re-armed
  several times a second while moving, and server block/swing anims hitting the combat fast path (cur 24, 2x).
  - Benilla creature_anim/driver.rs: zelda_guard_up (guard held) clears the frame's non-addon one-shot requests and
    the deferred cache for the hero; the held guard routes Masked whenever moving / falling / Jump / Fall; a held
    guard on the base when the hero starts moving or jumps is re-armed onto the upper body at its pose
    (start + resume) and the base goes back to the gait (Mode::Gait); a guard knocked off by another one-shot (a
    swing) comes back only once that one-shot has ended (busy).
  - Server: Shield Cleave (ZeldaTalentStrikes) sends hidden "ZCLEAVE:1" (ZeldaHUD/chat.lua hides ^Z%u+:).
    ZeldaControls.lua: on "ZCLEAVE:" -> ZeldaSwingAnim(1, ZeldaControls_SwingTime(1)) (the right slash).
  - Installed: mangosd 85335c30 (mangosd.before-guardmove.exe 1aab1ba1), benilla 986340c0
    (benilla.before-guardmove.exe 912221a3), ZeldaControls.lua 09a78617 (ZeldaControls.lua.before-guardmove
    3d25aac3). Server.log ended "Halting process..." 01:10:49.
  - Next asked (01:20): walking backwards while facing the enemy / locked target, the normal swings become stabs
    (the hero model has Attack1HPierce 85 and AttackOffPierce 88).
- 2026-12-20 BACKPEDAL STAB + SPIN CHARGE POSE (user: "when im walking backwards while still facing the enemies or
  locked target ... make the normal swing attacks into stabbing motion"; "make a posing charging spin attack like
  links"). Renders: solo-wow/tools/stab_render/render_backpedal_stab.py ("Looks good, build it"; slashes 1-2 only,
  two-handers stab too), solo-wow/tools/spin_charge_render/render_spin_charge.py (option A; no glow for now).
  Commit 92ae11c9 (CI zelda 50606582210; solo 50606582180 not needed - no server change).
  - Benilla zelda_swing.rs backpedal_stab(): moving BACKWARD and not FORWARD, combo steps 1-2 -> Attack1HPierce 85
    (step 2 with a weapon in the off hand -> AttackOffPierce 88); step 3 stays Special1H/2H. Class A ids: masked
    over the walking legs.
  - Guard kind 8 SPIN_CHARGE_KIND: Attack2H (18) variation 1 held at 0.73/1.333 of its length (guard_variation();
    the guard start now passes a variation); reached over draw_secs like kinds 3-6; benilla-ui input_verbs allows
    kinds 6-8. zelda_guard_up (drop server one-shots while held) now only for kinds 1, 2, 8.
  - ZeldaControls.lua: SPIN_CHARGE_GUARD 8 / SPIN_CHARGE_RAISE 0.2 / spinCharging: spinWatch raises it once the bar
    shows (ChargedAttackName() == "Spin Attack", rage enough); on release ZeldaGuardAnim(8, false, -1) (cancel:
    straight to the clip's end; the spin itself stays the server's).
  - Installed: benilla 376747a5 (benilla.before-stab.exe 986340c0), ZeldaControls.lua eb751e10
    (ZeldaControls.lua.before-stab 09a78617). Server untouched (log ended "Halting process..." 01:10:49).
  - Next possible: a glow on the sword while the spin charges (render first).
- 2026-12-20 REVERT GUARD-WHILE-MOVING + SHIELD FLICK + JUMP ATTACK FIX (user: "revert back the Shield up while
  moving or jumping instead when moving i dont stop when clicking the shield up ... only the short time shield up
  until the animation completes ... the forward jump attack got broken ... my character starts bouncing up and
  down"; answers: blocks during the short animation; a standing guard held when moving starts stays rooted).
  Commit f67603de (CI zelda 50682317070, solo 50682317074).
  - Cause of the bounce: 3afd73b2's "held guard on the base while moving or jumping -> re-arm on the upper body,
    Mode::Gait" ran for any held guard kind, the jump attack's kind 5 too, every frame in the air. REMOVED (record):
    that re-arm and the zelda_guard_masked routing. Kept: zelda_guard_up (drop server one-shots while kinds 1/2/8 are
    held) and the busy wait (Shield Cleave's swing, then the guard back).
  - Benilla: ZeldaGuard.flick - a fresh kind-1 press while mv.flags & ANY_MOVE: ShieldBlock plays through (no hold),
    then the guard is done (id 0) however long the key stays down.
  - Server: ZeldaState.shieldFlickUntil; .zshield on while MOVEFLAG_MASK_MOVING -> state.shield for SHIELD_FLICK_MS
    1000 (ShieldBlock's length), no root, no 0.45 slow (ZeldaSpeedFactor skips a flick); presses/let-gos during it
    change nothing; ZeldaPlayerUpdate ends it.
  - Installed: mangosd a5905419 (mangosd.before-flick.exe 85335c30), benilla 8dacf9f1 (benilla.before-flick.exe
    376747a5). Server.log ended "Halting process..." 14:19:19.
- 2026-12-20 user tested the shield flick + jump attack fix: "looks fine". Then: "remove shield up text when holding
  the shield up". REMOVED (record): ZeldaControls.lua's ZeldaControlsShieldText font string ("SHIELD UP" / "PARRY"
  above the action bar) and its show/hide in ZeldaControls_Shield. Installed ZeldaControls.lua 1ff0f11e
  (ZeldaControls.lua.before-notext eb751e10); game and server were closed (neither exe locked; Server.log ended
  mid-fight at 15:01, no "Halting process...").
- 2026-12-20 STEP 6 + SPIN CHARGE EXTRAS (user: "Perfect block: ... elites stagger but for shadow ball if i block i
  only block 100% damage without the staggering. for bosses apply your suggestion just remove the counterattack.
  Casters keep their distance, apply your suggestion. Spell bounce ... elites that get hit by spell bounce will
  stagger and for dungeon boss spell bounce +50 on the meter. A glow on the sword just use the shine animation when
  sharping the weapon also when in charge pose make the cape have the same animation as plunge and jump attack, also
  make that spin attack cant not be charge until i have enough rage same does with shield charge. after that update
  the check list"). Commits 34657f85 + 59654558 (the first Windows build failed: a local named `near`, an MSVC macro;
  errors are published to the ci-logs-solo branch, errors.txt). CI zelda 50688614943, solo 50690289858.
  Concept render solo-wow/tools/step6_render/render_step6.py (sent; built in parallel).
  - Perfect block (ZeldaHeavyBlowLands): ZeldaState.shieldRaisedAt (set when .zshield raises it, flick or standing);
    shield up <= PERFECT_BLOCK_MS 400 before a heavy blow lands -> ZeldaKey2Stagger(hero, caster, "a perfect block")
    (elite staggered; dungeon boss +50 and, unless that filled it, the old 2 s Stagger; raid boss / normal: the old
    stun). Shadow balls: a block is a full block either way, no stagger. No counterattack. Log "zelda perfect block".
  - Spell bounce: ZeldaBounceReady (alive, can act, not mounted, a main-hand weapon, ZeldaState.lastSlash within
    BOUNCE_WINDOW_MS 400, the caster within the hero's front 120 degrees). Charged bolt (ZeldaHeavyBlowLands, before
    the shield check): CHARGED_BOLT cast back for its look + direct arcane damage. Any other creature projectile
    (Spell::DoAllEffectOnTarget hook -> ZeldaSpellBounce: speed > 0, school damage, not positive): SPELL_MISS_DEFLECT
    to the hero, CastCustomSpell of the same spell back at the caster with the school-damage bp = bounce damage.
    Damage = caster max health x 0.25 normal / 0.10 elite / 0.05 boss. Then ZeldaKey2Stagger(.., "spell bounce").
    Log "zelda bounce".
  - Casters keep their distance (ZeldaCasterSpacing from ZeldaPlayerUpdate, every 250 ms): IsCasterCreature, not a
    boss, mana >= 10%, hero within 7 yd -> AI()->SetCombatMovement(false, true) + MovePoint 12 yd away (straight
    away, else +-0.5 / +-1.0 rad; >= 60% of it clear; within 35 yd of GetCombatStartPosition; no idle hostile
    creature within 15 yd of the spot); 5 s cooldown. s_kiting: SetCombatMovement(true) back when out of combat,
    dead, out of mana, or the hero > 30 yd / out of LOS. Logs "zelda kite". Caster projectiles (speed > 0) get
    FAIR_WINDUP_GLOW (red hands) from ZeldaEnemyCharge, removed in ZeldaChargeLanded / ZeldaEnemyChargeStopped.
    Out of mana casters' melee x0.5 (ZeldaEnemyMeleeMultiplier now wraps ZeldaEnemyMeleeMultiplierBase).
  - Spin charge: .zshine on/off (new command) puts Sharpened +2 (enchant 40, ItemVisual 28) on the main hand's
    visible PERM and TEMP enchant fields (the item untouched; off restores the item's own); ZeldaControls sends it
    with the charge pose. Benilla zelda_plunge_look flaps the cape (cape_run) while guard kind 8 is held. Lua: every
    charged attack needs its rage to start charging (SpinRageShort() -> the press is just a swing).
  - Installed: mangosd 7b571cbe (mangosd.before-step6.exe a5905419), benilla ee21d367 (benilla.before-step6.exe
    8dacf9f1), ZeldaControls.lua 997d3491 (ZeldaControls.lua.before-step6 1ff0f11e). Game and server closed
    (neither exe locked; Server.log last written 15:01, no "Halting process...").
  - Checklist (rev 199-200): guard-key items ticked with "In game" notes (shield hold/flick, Shield Cleave swing,
    Guard Crush, Dash Step 10 s); perfect block and casters/spell bounce "Built 2026-12-20, not yet tested"; new
    ticked items: Spin Attack charge pose (shine, cape, rage rule) and Backpedal stab.

## 2026-12-20 (evening) - .ztest caster (TEST, for step 6) - commit 743b2df4
  - User: "give me a range enemy to test on". New .ztest body "caster" ([normal|elite|boss], default elite): the
    Kobold Vermin test body (its own look) that fights as a caster. s_testCasters (guarded by s_testBodiesLock,
    cleared by .ztest off); ZeldaTestCaster() makes IsCasterCreature and ZeldaCasterOutOfMana treat it as a mage.
    On summon: SetPowerType(POWER_MANA), TEST_CASTER_MANA 2000. ZeldaTestCasterCast (called in ZeldaCasterSpacing
    for every attacker): every TEST_CASTER_EVERY_MS 2500, when it has mana, is not casting/moving/stunned/down,
    within 30 yd and in sight, it casts Frostbolt at the hero, the highest rank for the hero's level (116, 205, 837,
    7322, 8406, 8407, 8408, 10179, 10180, 10181 at 4/8/14/20/26/32/38/44/50/56). Elite/boss ranks also get the
    shadow ball (CHARGED_BOLT) wind-ups from the existing heavy-blow code, since it now counts as a caster. Boss
    rank does not kite (the boss rule). Out of mana -> closes in for x0.5 melee.
  - To be removed with the rest of .ztest after the step-6 test (removal record then).
  - Installed: mangosd 2e769eda (mangosd.before-ztestcaster.exe 7b571cbe). Server closed by the user (mangosd.exe
    not locked; Server.log last written 17:35, no "Halting process...").

## 2026-12-20 (evening) - jump attack: no cooldown, a minimum leap - commit c8569e70
  - User: "remove the cooldown of jump attack instead make it [so] i cant use jump attack to[o] close to the
    enemies". Answers: a 3 yd minimum leap; too close does nothing, silently.
  - HandleZeldaJumpAttackCommand: JUMP_ATTACK_COOLDOWN_MS (3000) and ZeldaState.jumpAttackReadyAt (and its
    "The jump attack is not ready (N s)" notice) removed. New JUMP_ATTACK_MIN_LEAP 3.0: if centre distance -
    (enemy bounding radius + 1.5) < 3 yd, return before anything is spent (no push, so the client's armed kind-7
    leap is dropped after ARM_SECS; no message). Still shares the rolls' DODGE_COOLDOWN_MS 900 and the once-in-the-
    air rule. Max leap stays JUMP_ATTACK_RANGE 8. Server only; client/Lua untouched.
  - Removal record: the 3 s jump attack cooldown and its notice (restore from mangosd.before-jumpmin.exe /
    solocraft.patch before c8569e70).
  - Installed: mangosd 48f51a85 (mangosd.before-jumpmin.exe 2e769eda). Server not running (mangosd.exe not locked;
    Server.log still from 17:35, not started since the .ztest caster install).

## 2026-12-20 (evening) - spell bounce: instant, no casting pose - commit 55867a9b
  - User (tested): bounce works on regular spells, but the shadow ball (charged bolt) bounced back late, and the
    hero played the cast animation after bouncing; "make it bounce after the swing of the sword".
  - Cause: TRIGGERED_OLD_TRIGGERED does not skip cast time in this core (only TRIGGERED_INSTANT_CAST does), so the
    hero's send-back CHARGED_BOLT (a 17393 clone with its cast time) waited, and every send-back was a real hero
    cast (SMSG_SPELL_GO with the casting pose).
  - ZeldaBounceBack: flags OLD_TRIGGERED | INSTANT_CAST | IGNORE_GCD | IGNORE_COSTS. New thread_local
    g_zeldaQuietCast (declared in ZeldaCommands.h) set around the cast; Spell::SendSpellGo adds CAST_FLAG_UNKNOWN4
    when it is set (the existing gear-proc mark) -> Benilla's quiet GO: the kit plays without the cast anim. No client
    change. The charged bolt's damage and the ZeldaKey2Stagger (both kinds) now land on arrival: a UnitLambdaEvent
    on the caster after distance / speed (speed from the spell, 20 if none); skipped if the hero is gone or the
    caster died.
  - Installed: mangosd 70c76ac9 (mangosd.before-quietbounce.exe 48f51a85). Server halted ("Halting process..."
    18:25:57).

## 2026-12-20 (night) - step 6 tuning: casters hold range, never run dry, harder spells, sword hitbox - commit 82023fe1
  - User (tested, all working): "make every caster run away from me in a casting range", "any range caster doesn't
    run out of mana", "normal abilities take more damage but not as much as heavy blows or shadow ball" (answer: the
    damage the caster's spells do to the HERO), "the instant the ability ball hits the swing hitbox it will bounce
    back". Answers: hold ~20 yd; bosses stand; reach 4 yd, front 120 deg.
  - ZeldaCasterSpacing: KITE_TRIGGER 7 -> 15; KITE_DIST 12 replaced by KITE_HOLD 20 (step = max(KITE_MIN_STEP 5,
    20 - distance)); KITE_COOLDOWN_MS 5000 -> 3000. A fighting caster's mana is set full every scan (250 ms).
  - Removal record: the out-of-mana rule (CASTER_OOM_PCT 10%, CASTER_OOM_MELEE x0.5 melee, kite release "out of
    mana") - ZeldaCasterOutOfMana now returns false; ZeldaEnemyMeleeMultiplier just returns the base.
  - ZeldaCasterSpellDamage (new, ZeldaCommands.h), called at the end of Unit::SpellDamageBonusDone for
    SPELL_DIRECT_DAMAGE: a caster creature's (IsCasterCreature) projectile spell (speed > 0, not positive, not Heavy
    Blow / Charged Bolt) on a hero: clamp to [0.40, 0.75] x HeavyShare(threat) x hero max HP = 8-15% normal,
    12-22.5% elite, 16-30% boss; not on raid maps, not army-vs-boss.
  - Sword hitbox: Spell::SendSpellGo calls ZeldaProjectileLaunched for each delayed player target of a creature's
    spell (bounceable: speed > 0 and school damage, or the charged bolt) -> s_incoming per hero (Spell* compared
    only, spell id, caster, launch ms, flight ms, launch distance = flight x speed). ZeldaSwingCatch (every
    ZeldaPlayerUpdate and right after a combo slash's lastSlash): within BOUNCE_WINDOW_MS 400 of the press, a
    projectile whose remaining distance launchDist x (1 - elapsed/flight) <= BOUNCE_REACH 4 yd, caster passing
    ZeldaBounceReady (front 120, main-hand weapon) -> marked caught, SendSpellMiss DEFLECT, ZeldaBounceBack at once.
    Its arrival: Spell::DoAllEffectOnTarget asks ZeldaSpellCaught first (any miss result) -> swallowed. The arrival
    check ZeldaSpellBounce stays as the fallback.
  - Installed: mangosd 6ab72fcf (mangosd.before-casters2.exe 70c76ac9). Server halted ("Halting process..." 20:33:10).

## 2026-12-20 (night) - step 6 approved; test cleanup - commit 44693305
  - User: "i tested it and its perfect" (step 6 with the tuning), then "do the cleanup then do 7". Checklist rev 203:
    perfect block and casters ticked with the final numbers; the jump attack entry updated (no cooldown, 3 yd).
  - Removal record (server only):
    - .ztest: HandleZeldaTestBodyCommand and its comment, Chat.h declaration, Chat.cpp "ztest" row; s_testBodiesLock,
      s_testBodies, ZeldaTestRank, ZeldaTestBody, s_testCasters, ZeldaTestCaster (and its forward declaration);
      ZeldaFairFight's and ThreatOf's test-rank lines; IsCasterCreature's ZeldaTestCaster term; the test caster's
      TEST_CASTER_FROSTBOLTS / _MANA / _EVERY_MS, s_testCasterNext, ZeldaTestCasterCast and its call in
      ZeldaCasterSpacing. ZeldaTypeOf now just returns the template's CreatureType.
    - The 21 Server.log test lines: "zelda test:", "zelda guard:" (x10: hits on a guard, counters, step back,
      guards, holds, .zcharge list/skips, counter guard), "zelda stagger:" (x3), "zelda crush:" (x2), "zelda dash:"
      (x2), "zelda kite:" (x2), "zelda bounce:", "zelda perfect block:" (with its `if (perfect)` / `if (step)`).
    - Kept: Benilla's once-per-body "zelda guard: display" / "zelda windup: display" lines and PLAY-ZELDA-DEBUG.bat
      (zroll,fct,use,zmark), client-side and quiet. To bring .ztest back: solocraft.patch before 44693305.
  - Installed: mangosd 633732fd (mangosd.before-untest2.exe 6ab72fcf). Server halted ("Halting process..." 21:38:55).

## Step 7 boss strings: concept render (sent 2026-12-20, NOT built, waiting for approval)
  - User answers: 2 quick hits + the heavy blow; 2.5 s winded (no attacks, doesn't turn, no extra damage); dungeon +
    world bosses (raid bosses wait for weaknesses); no group-fight limit now.
  - Render step7_concept.png (solo-wow/tools/step7_render/render_step7.py): quick hit = 0.5 s red hand flash then a
    fast slash for 10% of the hero's health (x2, ~0.4 s apart); then the heavy blow as now (1.6 s, 40% + knockdown);
    then winded 2.5 s, bent over panting (HumanMale anim 66 EmoteBow held ~half); a string every 10-14 s, chip swings
    between; a stagger or key-2 break mid-string ends it.

## 2026-12-21 - step 7 boss strings built and installed (untested) + .ztest vancleef - commit 78c44811
  - User: "give me .ztest VanCleef" after the step 7 render - taken as approval of the render (said so in chat).
  - Server (ZeldaCommands.cpp): QUICK_HIT 40072, BOSS_WINDED 40073, WINDED_MS 2500, STRING_GAP_1_MS 900,
    STRING_GAP_2_MS 1100. s_strings (by boss raw guid: step 1-2 quick hit cast, 3 heavy blow cast; when) under
    s_stringsLock. ZeldaStringBoss: fair fight + Threat::Boss + not a raid map (dungeon and world bosses).
    ZeldaEnemyMechanics: a string boss in melee casts QUICK_HIT (with FAIR_WINDUP_GLOW) at step 0 and 1, attack
    timers pushed to >= 2.5 s so no chip swing cuts in, then the heavy blow (or stomp) as before at step 2; after it,
    the next string in Zelda.BossStringInterval (default 7500-11500 ms from the heavy cast = every 10-14 s start to
    start). The swing-finished check only at step 0. A string boss stunned (staggered) or whose heavy cast is gone
    2.5 s without landing is forgotten. QUICK_HIT counts in "one wind-up at a time", has no cast bar (ZeldaEnemyCharge)
    and is not a key-2 wind-up (not in ZeldaWindingUp).
    ZeldaQuickHitLands: glow off, attack timers >= 1.5 s; rolled/out of reach -> Dodged!; shield up in front ->
    Blocked! (ZeldaShieldBlocked, no stun, string goes on); parry -> half; else Zelda.QuickHitShare (0.10) of the
    hero's max health as a physical spell hit, absorbs counted, no knockdown.
    ZeldaHeavyBlowLands: FAIR_HEAVY_BLOW -> ZeldaStringEnds on every return (a WindAfter guard); FAIR_STOMP too. A
    step-3 boss: InterruptNonMeleeSpells + ZeldaForceAura BOSS_WINDED 2500 ms.
  - TEST ".ztest vancleef" / ".ztest off" (HandleZeldaTestCommand, Chat.h/Chat.cpp "ztest"): Edwin VanCleef (639)
    8 yd ahead, hero's level, x5 health, TEMPSPAWN_TIMED_OOC_OR_DEAD_DESPAWN 5 min; s_zTestSpawns. Remove after step 7.
  - build_mastery.py: QUICK_HIT 40072 (icon 1464, CastingTimeIndex 3 = 500 ms per the server's SpellCastTimes.dbc,
    dummy effect, SpellVisual 7900, range 6) and BOSS_WINDED 40073 (_GUARD_AURA stun, SpellVisual 0). patch-Z
    rebuilt locally (rebuild_spells_local.py): only Spell.dbc rows 40072/40073 added (dbcdiff).
  - Benilla: zelda_windup.rs QUICK_HIT in WINDUP_SPELLS (the hold + red tint over the 0.5 s cast);
    zelda_guard.rs Hold::Winded for BOSS_WINDED: a character body EmoteBow (66) held at 0.55, any other body
    CombatWound at 0.4 (+ test). benilla-galahad.exe untouched.
  - Installed (server and game closed; mangosd.exe not locked): mangosd 3b708aae (mangosd.before-step7.exe 633732fd),
    benilla 61cc8230 (benilla.before-step7.exe ee21d367), patch-Z b9a4144a (patch-Z.MPQ.before-step7 a08e4c2d,
    written after the install), 006 1d7f9df8 (server\006_mastery.sql.before-step7 8962a18d).

## 2026-12-21 - step 7 fixes after the first VanCleef test - commit a9b7c3c4
  - Trace (zelda-trace.txt, first test): quick hits ~1.9 s apart instead of 0.9, failed casts (extra 40058 glows
    with no 40072), one string with 3 quick hits, one with 1 then a 4 s gap. Cause: QUICK_HIT (and 40057) are Slam
    clones carrying Slam's global cooldown (StartRecoveryCategory 133, StartRecoveryTime 1500), so the 2nd quick hit
    and the heavy blow failed and retried. Winded showed (EmoteBow hold at 192.9 after the heavy blow hit at 191.3)
    but not when the heavy blow was rolled through (SPELL_GO misses=1: the dummy effect, ZeldaHeavyBlowLands, never
    ran).
  - build_mastery.py: QUICK_HIT StartRecoveryCategory/StartRecoveryTime/RecoveryTime/CategoryRecoveryTime/Category
    = 0; DBC_FIELD gained StartRecoveryCategory 157 and StartRecoveryTime 158 (patch-Z: only 40072 fields 157/158
    changed, per dbcdiff). 40057's own GCD left as is (it no longer follows a GCD-starting quick hit).
  - Server: the string scan winds a step-3 boss whose heavy cast is over without landing (missed); a broken string
    (boss stunned, not casting) puts the next string Zelda.BossStringInterval away instead of straight after.
  - Installed (server halted "Halting process..." 00:10:22): mangosd f1bd5fa6 (mangosd.before-step7b.exe 3b708aae),
    patch-Z c7ed24a2 (patch-Z.MPQ.before-step7b b9a4144a, written after), 006 ba19798c
    (server\006_mastery.sql.before-step7b 1d7f9df8). Benilla unchanged (61cc8230).

## 2026-12-21 - bosses immune to the hero's stuns - commit 60cae5b2
  - Second VanCleef test (trace): quick hits 0.9 s apart, the heavy blow ~1.1 s after, ~2.5 s winded after a
    landed heavy blow; three heavy wind-ups broken by Dash Step (string ends, as designed); Mace Stun Effect (5530)
    procced 12 times and twice broke a string right after its first quick hit.
  - User: "dungeons bosses and raid boss are immune to my stunts so it doesn't mess with the mechanics".
  - ZeldaStunImmuneBoss (ZeldaCommands.h/.cpp): Threat::Boss, not player-controlled, unless t_zeldaMechanicStun.
    Creature::IsImmuneToSpellEffect: not cast on self + SPELL_EFFECT_APPLY_AURA + SPELL_AURA_MOD_STUN on such a boss
    -> immune (so the mace's 5530, Charge's 7922, the set-bonus 7922, the shield charge's 7922 stun, companions'
    stuns show Immune on every dungeon, world and raid boss; their damage still lands). Stagger() (the short stagger:
    shield block, guard break, key-2 break) sets t_zeldaMechanicStun around its HEAVY_STAGGER cast so it still
    lands; ZeldaForceAura (stagger down, winded, guards, Shield Slam's silence) bypasses spell hits anyway.
  - Installed (server halted 00:39:50): mangosd e8d35551 (mangosd.before-stunimmune.exe f1bd5fa6).

## 2026-12-21 - step 7 approved; the fair-fight plan done; .ztest removed - commit 070002ba
  - Third VanCleef test (trace): mace stun now Immune (11 procs, all misses), strings clean, winded after both
    landed heavy blows, nine heavy wind-ups broken with Dash Step. User: "perfect we are done, what is next? also
    add this actionhouse revamp and professions revamp in the checklist".
  - Checklist rev 204: step 7 item ticked with the final rules; "More to plan" gained two unticked items, Auction
    house revamp and Professions revamp (details still to plan with the user).
  - Removal record: ".ztest vancleef" / ".ztest off" (HandleZeldaTestCommand, its comment, s_zTestLock,
    s_zTestSpawns; Chat.h declaration; Chat.cpp "ztest" row). To bring it back: solocraft.patch before 070002ba.
  - Installed (server halted 01:10:52): mangosd 91fa73f9 (mangosd.before-untest3.exe e8d35551).
  - Offered next: Arrows & magic (unlocks raid weaknesses + raid stagger), dungeon bosses' weak moments, more combat
    moves (finishing blow, plunge bounce, charged bow, perfect spin release), or the AH / professions revamps.

## 2026-12-21 - next: disarm and dagger mode (planned, concept render sent, NOT built)
  - Design agreed with the user over several messages; written to the checklist (rev 208, "More for the fight",
    unticked item "Disarm and dagger mode"). Render: disarm_concept.png (solo-wow/tools/disarm_render/render_disarm.py).
  - Dagger mode: no stance, no shield, dagger swings and rolls only (no charge attacks, no key 2, no bow); fists if no
    dagger; the stance comes back with the weapon. A small dagger-only slot like the ammo slot (any dagger in the
    game); daggers can no longer be equipped in main or off hand (equipped ones go to the bags). Dagger weapon speed
    1.50 with damage scaled to it. A new hero starts at level 1 with only a dagger (no sword, no shield).
  - Raid boss: disarms at 80/60/40/20% health; the weapon(s) thrown up to 25 yd to a walkable spot; hero at 50% speed
    until 20 dagger hits give the boss a recovery stagger; then he picks the weapon up. A separate weakness stagger
    (special items) later. Dungeon boss: its landed heavy blow or shadow ball always disarms; elite's 25%; a normal
    enemy's crit 1%, once per fight; those last 10 s and the weapon comes back by itself.
  - Safety: never while disarmed; 30 s immune after the weapon comes back; in a boss string only the heavy blow can
    disarm; the weapon comes back on death or when the fight ends.
  - 2026-12-21 02:57 follow-up (user): level 1 is dagger mode; Battle Stance is learned from the warrior trainer at
    level 5, and only then can a sword (any main-hand weapon) be equipped - until then only a dagger can be equipped
    and used. The thrown sword on the ground uses the Heated Ancient Blade object (Quel'Serrar quest, Onyxia) - look
    up its gameobject_template entry / displayId in the server DB when building. Checklist rev 210. Render approved.
  - Build plan (proposed): stage 1 = dagger slot (keyring slot 81 reserved for one dagger, shown on Benilla's
    character screen as a small slot; daggers blocked from main/off hand; no item moves when disarmed - the server
    swaps the weapon used for damage and the visible item to the dagger, hides shield, drops stance) + dagger mode +
    the level 1-5 rule (Battle Stance off playercreateinfo_spell/action, on the warrior trainers at 5; starting gear a
    dagger). Stage 2 = disarm triggers (dungeon boss / elite / normal, 10 s, safety rules). Stage 3 = raid disarm
    (80/60/40/20%, Heated Ancient Blade object 25 yd, 50% speed, 20-hit recovery stagger, pickup).

## 2026-12-21 - disarm stage 1 installed (untested): dagger slot + dagger mode + level 1-4 rule - commits 4f29215c, af503cab
  - Dagger slot = a warrior's keyring slot 0 (inventory slot 81, KEYRING_SLOT_START): Player::_CanStoreItem_InSpecificSlot
    lets only a dagger in (ZeldaIsDaggerSlot / ZeldaIsDagger) and keeps daggers out of the other keyring slots' key rule;
    keys auto-store from keyring slot 1 (ZeldaKeyringFirstKeySlot, both _CanStoreItem_InInventorySlots keyring calls).
    ZeldaHUD daggerslot.lua (new, in ZeldaHUD.toc): a 26px slot right of CharacterAmmoSlot while PaperDollFrame shows;
    PickupContainerItem(KEYRING_CONTAINER, 1) on click/drag/drop; tooltip from GetContainerItemLink; faint dagger icon
    when empty.
  - Equip rules (ZeldaStanceEquipBlocked, warriors): a dagger never in main/off hand; without Battle Stance (2457)
    nothing in main/off/ranged; while m_zeldaDisarmedUntil (stage 2) nothing in the hands. Notices throttled.
  - Dagger mode (Player::m_zeldaDaggerMode, set by ZeldaDaggerUpdate each ZeldaPlayerUpdate for warriors): on when the
    main hand has no weapon or now < m_zeldaDisarmedUntil. Enter: stance form saved + removed, guard state cleared,
    ZeldaDaggerTakeUp (Daggers skill to max, attack time = dagger delay or 2000, off-hand 2000, UpdateDamagePhysical,
    visible main hand = dagger, off hand empty), "ZDAGGER:1". Each tick: re-takes the dagger if it changed or the
    visible fields were rewritten; strips any stance. Exit: attack times/damage/visible from the real items, the saved
    stance (else Battle Stance) cast again, "ZDAGGER:0". Player::GetWeaponForAttack returns the slot dagger for
    BASE_ATTACK and nothing else in dagger mode; CalculateMinMaxDamage uses ZeldaDaggerWeaponDamage (dagger damage,
    fists without one, off hand 0); ZeldaDualWieldFactor 1; Unit::CanBlockInCombat false; Spell::CheckCast refuses
    stance (SHAPESHIFT) spells. Refused in dagger mode (ZeldaDaggerRefuses notice): .zspin, .zcharge (silent),
    .zcrush, .zdash, .zshield on, .zbow, .zboomerang/.zhook, .zjump.
  - Once per login (ZeldaDaggerLogin): learn Daggers (1180) if missing; daggers in the hands -> slot 81 (SwapItem) or
    bags; an empty slot 81 takes the first dagger found in the backpack/bags.
  - New warriors: Player::Create skips start-outfit weapons and shields (ZeldaSkipStartItem); learnSkillRewardedSpells
    skips Battle Stance (ZeldaSkipSkillSpell). 032_daggers.sql: playercreateinfo_spell -2457 +1180, action bar 2457 out,
    playercreateinfo_item Worn Dagger 2092 per warrior race, npc_trainer 2457 (100 copper, reqlevel 5) for every
    TrainerType 0 / TrainerClass 1 creature. 099_weapon_speed.sql: daggers (subclass 15) 1.50 speed with DPS kept;
    the 1.H rule skips subclass 15.
  - ZeldaControls.lua: ZeldaDaggerMode from "ZDAGGER:"; no charge (attackDownAt nil), no bow, no shield / key 2, key 5
    locked forward = ".zroll f 5", MainHandTwoHanded false.
  - Installed (server off since 01:10; game closed): mangosd 2c564add (mangosd.before-dagger1.exe 91fa73f9), 099
    8e453ef5 (server\099_weapon_speed.sql.before-dagger1 ebf78541), 032 416b7cf3 (new), ZeldaHUD.toc 31e89ac6
    (.before-dagger1 69532362), daggerslot.lua f7a165d3 (new), ZeldaControls.lua e3a4a51d (.before-dagger1 997d3491).

## 2026-12-21 (evening) - dagger slot moved; Battle Stance by itself at 5 - commit 25ecf15e
  - User (screenshot of the weapon row): put the dagger slot left of the main hand like the red box, no "Dagger"
    text; Battle Stance learned by itself at level 5. daggerslot.lua: BOTTOMRIGHT to CharacterMainHandSlot's
    BOTTOMLEFT, -10 px; label removed. Server: BATTLE_STANCE_LEVEL 5 - ZeldaSkipSkillSpell only below 5;
    ZeldaDaggerUpdate learns 2457 at level >= 5 if missing (area message); the equip notice says level 5.
    032_daggers.sql: the npc_trainer 2457 INSERT removed (its DELETE kept, clearing the rows the first version added).
  - User got a Workshop Key (Gnomeregan) in the mail: most likely it sat in keyring slot 0, now the dagger slot, so
    the inventory load could not place it and mailed it (not seen in Server.log/Char.log). Told the user to take it
    from the mail; it goes in the keyring's other slots.
  - Installed (mangosd.exe not locked): mangosd 521cfb2c (mangosd.before-dagger1b.exe 2c564add), 032 9121297c
    (server\032_daggers.sql.before-dagger1b 416b7cf3), daggerslot.lua 8213a5fe (.before-dagger1b f7a165d3).

## 2026-12-21 (evening) - Belt Hangs, hidden sheathed dagger, daggers 1.80 - commit e5239c9c
  - User: rename the key chain "Belt Hangs", dagger slot on top of the keys, symmetric rows 1 / 3 / 4 / 4; the dagger
    showed on the back - hide it until attacking; daggers too fast - 1.80 speed.
  - ZeldaHUD belthangs.lua (new, last in ZeldaHUD.toc): window ZeldaBeltFrame "Belt Hangs", holder id
    KEYRING_CONTAINER, ContainerFrameItemButtonTemplate buttons: keyring slot 1 (the dagger slot, faint dagger icon
    when empty) alone and centred, then 2-4, 5-8, 9-12; slots 13-16 get a fifth row only while one holds something.
    ToggleKeyRing, ToggleBag/OpenBag/CloseBag(KEYRING) open it; KeyRingButton tooltip "Belt Hangs". The character
    sheet's small dagger slot (daggerslot.lua) kept - offered to remove it.
  - Benilla entities/equipment/resolve.rs: a player's main-hand dagger (class 2 subclass 15) is placed only in a hand -
    any sheathed placement is dropped, so it is out of sight until drawn.
  - 099_weapon_speed.sql: daggers 1.80 (DPS kept: x1800/delay; 1500 -> 1800 on the PC DB at the next start).
    Checklist text still says 1.50 - update when the disarm item is next edited.
  - Installed (server halted 18:39:25; game closed): benilla b984bc92 (backup benilla.before-belthangs.exe 61cc8230 -
    benilla.before-belt.exe already existed from 2026-11 and was left alone), 099 6b33c491
    (server\099_weapon_speed.sql.before-belt 8e453ef5), ZeldaHUD.toc 18d6111b (.before-belt 31e89ac6),
    belthangs.lua 14c42e4f (new). mangosd unchanged (521cfb2c).

## 2026-12-22 - dagger mode only stabs; third swing 1.5x damage - commit 50fede9b - BUILT, NOT YET INSTALLED
  - User: "in dagger mod make the swing attacks pattern by only stab ... make the 3 swing make x1.5 more damage ...
    only for the normal weapons not the dagger mod".
  - Dagger mode: ZeldaControls_Slash cycles steps 1-2 only (a dagger's swing clip is Attack1HPierce 85, one variation);
    HandleZeldaSlash turns a step 3 into 1 in dagger mode. So no Special1H, no finisher lock, no double hit, no x1.5
    stagger: every stab is one normal hit. No Benilla change.
  - Third swing (one-hander, dual wield, two-hander): t_finisherScale in ZeldaMeleeMultiplier, conf Zelda.FinisherDamage
    (code default 1.5, not in mangosd.conf). NOTE the third swing already hit TWICE with the main hand (ZeldaSwing 2);
    kept, each hit now x1.5, so about 3x a normal swing in all (was 2x); dual wield's off-hand hit x1.5 too. User told,
    asked which he wants; Zelda.FinisherDamage = 0.75 makes it 1.5x in all.
  - To install (CI solo 51219961734 green): mangosd 9899bfec (now 521cfb2c), ZeldaControls.lua d153e48a (now e3a4a51d);
    prepared in the session's outputs/stab. Waiting for the user to close the server and game.

## 2026-12-23 - the dagger's stats count in dagger mode; dagger third swing in Benilla too - commit e6be8f84 - BUILT, NOT YET INSTALLED
  - User: "the dagger mod still does the 3rd animation as spin instead of stab only, also make the dagger state be
    counted" (read as: the dagger's stats). He tested the OLD build: mangosd 521cfb2c and ZeldaControls e3a4a51d were
    still on the PC, 50fede9b had never been installed (server not closed).
  - Player::ZeldaUpdateDaggerStats / ZeldaApplyDaggerStats (Player.cpp, m_zeldaDaggerStats in Player.h), called each
    ZeldaPlayerUpdate: in dagger mode the slot dagger's stats, armor, resistances, on-equip effects and permanent
    enchants go on; off again with the mode, the dagger, a new enchant or the dagger breaking. Removed by the recorded
    entry / guid / enchants. _RemoveAllItemMods takes them off first. Conf Zelda.DaggerStatsAlways (code default 0): 1 =
    also with a sword in hand. Temporary enchants (sharpening stones) not counted: their time only runs on equipped items.
  - ZeldaDaggerWeaponDamage: all the dagger's damage lines + its weapon-damage enchants. The put-away sword's weapon-
    damage enchant and its second damage line no longer count in dagger mode. The sword's other stats stay on while
    disarmed. Chance-on-hit effects already worked (GetWeaponForAttack).
  - Benilla combo_clip: main hand (2,15) -> Attack1HPierce 85 for steps 1-3, whatever the addon sends.
  - To install (CI solo 51484611922, zelda 51484611873 green): mangosd e0d7a5da (now 521cfb2c), benilla 03f806aa (now
    b984bc92), ZeldaControls.lua d153e48a (now e3a4a51d); prepared in the session's outputs/dstats. Backups to be
    mangosd.before-stab.exe, benilla.before-daggerstab.exe, ZeldaControls.lua.before-daggerstab (.before-stab taken).
    Supersedes the 50fede9b build. Third-swing total (3x or 1.5x a normal swing) still unanswered; default as built.

## 2026-12-23 (evening) - INSTALLED: dagger stabs, dagger stats, third swing 1.5x a hit - commits 50fede9b, e6be8f84 (untested)
  - User: "install it so i test it". mangosd.exe was unlocked (Server.log's last line 19:25:15, no "Halting process..."
    line and no new crash dump: the window was probably just closed).
  - mangosd e0d7a5da (backup mangosd.before-stab.exe 521cfb2c), benilla 03f806aa (benilla.before-daggerstab.exe
    b984bc92), ZeldaControls.lua d153e48a (ZeldaControls.lua.before-daggerstab e3a4a51d). All md5-checked.
  - Third swing left at the code default (each hit x1.5, about 3x a normal swing in all); Zelda.FinisherDamage = 0.75 in
    mangosd.conf would make it 1.5x in all.

## 2026-12-23 (night) - PLANNED, nothing built: enemy damage by level + stamina / armor / resistance; enemy movement
  - User: percentage heavy blows and shadow balls make armor and stamina useless, rework; wants easy at the start, harder
    by level; "Your curve is perfect but also add your preview suggestions having less health and armor under the level
    range will hit harder, try to mix both"; also resistances, the enemies' normal spells and normal attacks.
  - Checklist section "Enemy damage by level, stamina, armor and resistance" (before "Balance for the action combat"),
    with the table. hit = share(level, rank) x typical health(level) x (1 - his reduction) / (1 - the typical one),
    held to 0.5-1.5x the share of HIS max health, never over 60%. Swing = 1/6 of the heavy blow per 2.0 s, quick hit
    1/4, spells 40-75%, a DoT 40% in all. Shadow ball Arcane -> Shadow. Raids expect 100 of their element.
  - Typical values: solo-wow/tools/typical_gear.py (green/blue mail to 40, plate after; blues at 60; raid epics).
  - Today's plain swings (enemy_swing_share.py, estimates): normal world enemies about 7% of a typical hero's health at
    level 5 but 3% at 60 - backwards from what he wants.
  - Enemy movement in combat: also on the checklist, before the disarm. PC was off: this entry is not on the PC copy yet.
  - Same night, PLANNED: one armor type (user: "remove the armor types cloth, leather, mail and plate ... all of those into
    one category and scale the armor"). Armor by item level, slot, quality only; green chest about 107 / 195 / 295 / 417 /
    545 / 686 at level 10 / 20 / 30 / 40 / 50 / 60; whole hero 670 / 1,210 / 1,810 / 2,530 / 3,300 / 4,150, now the
    damage table's typical armor. Cloth and leather are already removed by 007 (only 753 mail pieces under 40 and 619
    plate in use). Open: bring back cloth/leather with warrior stats (about 400 fixed-stat pieces, 700 with random stats).
  - 2026-12-24, PLANNED (checklist, auction house and professions revamps): Tailoring + Leatherworking -> one profession,
    Outfitting (bags, cloaks, quivers, armor kits, shirts); Skinning free, no profession slot; cloth and leather stay as
    materials; auction house gets one Armor category. User: "Add it to the action House and professions revamp".
    Agreed build order still to confirm: one armor type, enemy damage, enemy movement, disarm.

## 2026-12-24 - disarm stage 2 - commit 882847a3 - BUILT, NOT YET INSTALLED (user's PC off)
  - User: "We can build it now but we still need to finish the dagger mod and the disarm rules into the game first" -
    order now: dagger test, disarm (2, 3), one armor type, enemy damage, enemy movement. Cloth and leather stay out;
    their looks are kept for NPCs.
  - ZeldaTryDisarm (ZeldaCommands.cpp): from ZeldaHeavyBlowLands when the blow landed and was not parried (heavy blow or
    shadow ball; not stomps, quick hits or counterattacks): boss outside raids 100% (Zelda.DisarmBossHeavy), elite 25%
    (Zelda.DisarmEliteHeavy); from Unit::DealMeleeDamage (ZeldaEnemyCritLands) a normal enemy's crit 1%
    (Zelda.DisarmNormalCrit), once a fight. Sets m_zeldaDisarmedUntil for Zelda.DisarmTime (10000); dagger mode does the
    rest. Ends by time, death or leaving combat; then Zelda.DisarmSafeTime (30000) with no new disarm. Zelda.Disarm = 0
    turns it off. Raid bosses: stage 3. Log "zelda disarm:".
  - To install: mangosd 06c11f73 over e0d7a5da (backup mangosd.before-disarm2.exe); in the session's outputs/disarm2.
  - User asked whether the world is too big for one player and whether to keep only the Eastern Kingdoms: discussed, not
    decided. Kalimdor holds Linken, Faelin (Zora Scale chapters), Durza, and the reworked WC, BFD, RFD and Sul'thraze.
  - 2026-12-24 00:38, user: "Raising it 10 % is perfect" - Zelda.DisarmNormalCrit default 10 (commit 08aedb95). Install
    mangosd 2d794043 instead of 06c11f73. "We can leave the map as it is": both continents stay, nothing cut.

## 2026-12-24 (evening) - INSTALLED: disarm stage 2 (untested) - commits 882847a3, 08aedb95
  - mangosd 2d794043 (backup mangosd.before-disarm2.exe e0d7a5da). Only the server changed. The dagger build of 12-23 had
    not been run yet (Server.log unchanged since 12-23 19:25): both are to be tested together.

## 2026-12-24 (night) - TEST enemies for the disarm: .ztest boss|elite|caster|normal|off - commit fd3fa5fd, INSTALLED
  - User: "make an enemy to test". Real entries at the hero's level, x5 health (normal x20): boss = Edwin VanCleef (639);
    elite = Defias Overseer (634), a heavy blow every 5-7 s, the real 25%; caster = Defias Magician (1726), a shadow ball
    every 5-7 s, disarms as a boss's (100%); normal = Defias Thug (38), every landed swing counts as a crit (10%, once a
    fight). They leave 5 min out of combat or dead.
  - mangosd de717688 (backup mangosd.before-ztestdisarm.exe 2d794043).
  - TO REMOVE after the disarm is approved: HandleZeldaTestCommand (ZeldaCommands.cpp end, Chat.h, Chat.cpp "ztest" row);
    ZeldaTestKind, s_zTestLock, s_zTestSpawns, ZeldaTestKindOf, ZeldaTestCritSwing (+ ZeldaCommands.h, its use in
    Unit::DealMeleeDamage); the two "TEST (.ztest" lines in ZeldaEnemyMechanics and ZeldaTryDisarm.

## 2026-12-24 (late) - disarm tested by the user; the stray spin strike after hits fixed
  - User: "i tested it, what do you think?". Server.log: disarmed by VanCleef twice, the Overseer, the Magician and the
    Thug's crit, 10 s each. A blow at 242 s that did not disarm was VanCleef's counterattack (by design). Dagger about
    300 damage a second against about 500-600 with the swords (crits, dual wield).
  - Found in zelda-trace.txt: anim 57 (Special1H) started about 0.5 s after stabs and after sword swings 1 and 2. Cause:
    Bleeding Edge's bleed (40028) wore Rend's SpellVisual 372, whose cast kit 324 plays 57; every hit that bled queued
    it. Now visual 121 (Deep Wounds': the same impact kit 220, no cast kit). build_mastery.py, 006, patch-Z Spell.dbc.
  - Installed (server halted 20:31:52): patch-Z 5a83d706 (Data\patch-Z.MPQ.before-bleedlook c7ed24a2), 006 66fc13ae
    (server\006_mastery.sql.before-bleedlook ba19798c). mangosd, benilla unchanged. .ztest still in.

## 2026-12-24 (late) - narrow dagger stab, ranged enemies on the move, blink, nets - commit 7da9fb65, INSTALLED (untested)
  - User: dagger hit box very narrow, only in front, same range; casters stop casting when walking away - make them cast
    while moving; blink far away when he gets very close; archers trap him; archers and throwers a shadow arrow / shadow
    knife instead of a shadow ball; weapon trails as in Ocarina: white swords, red axes, brown maces; are one- and
    two-handed reaches the same, if so make the two-hander's longer.
  - Reach answer: not the same - two-hander 3.5 yd and 150 degrees, one-hander / dual wield 2.75 yd and 120. Unchanged.
  - Dagger: InSwing / InStabLane - 0.5 yd either side of the facing line + the enemy's bounding radius (max 3), ahead
    only, no exception for the selected enemy; reach 2.75 as before.
  - Why casters stopped: UnitAI::UpdateAI's TYPE_PROXIMITY dropped the main spell for melee once the hero stood in melee
    reach; OnSpellCastStateChange stopped the mover; Spell::update cancelled a cast on a position change; and
    ZeldaCasterSpacing never moved a casting caster. All four now pass ZeldaRangedFoe (IsCasterCreature or
    ZeldaShooter, fighting a player). Told attacks (ZeldaToldAttack: the shadow ball) and channels are still standing.
  - ZeldaShooter: 200 entries from creature_ai_scripts / creature_spell_list casting a ranged-attribute spell with a
    missile; 2 = throwers (Throw / Knife / Axe in the name), 1 = the rest. They back off as casters do (15 -> 20 yd).
  - Within 5 yd: casters blink 18 yd (look of 14514, NearTeleportTo) every 12 s; shooters net him (6533, 3 s, a roll in
    progress dodges it; no roll or Dash Step while netted) every 15 s. Bosses do neither.
  - TEST kinds added: .ztest archer (Scarlet Scout 4281), .ztest thrower (Goblin Woodcarver 641) - remove with .ztest.
  - mangosd ca87accb (backup mangosd.before-ranged.exe de717688).
  - NOT built, concept sent for approval: solo-wow/tools/trail_render/render_trails.py (trails; shadow arrow, stock
    SpellVisual 3222 of Shadow Shot is a candidate; shadow knife). Benilla's weapon_trail.rs already draws WoW's trail.

## 2026-12-24 (night) - weapon trails, shadow arrow, shadow knife - commits 9b8d3f0f, 539ae695, INSTALLED (untested)
  - User: "concept looks fine continue. One-handed and two-handed reach leave as it is."
  - Trails (Benilla weapon_trail.rs, creature_anim/driver.rs, zelda_swing.rs trail_hands): every blow of the hero's
    (combo swings and stabs, the charged leaps, Guard Crush, the jump attack / plunge / Earthbreaker let go) arms the
    weapon's own trail: axes (subclass 0, 1) red, maces (4, 5) brown, the rest white; brightest at the blade, not dimmed
    at night. Spell trails (Whirlwind's spin, Heroic Strike's red) take the same colours on the hero, 0.9 s at most.
    A weapon model without the $WTT/$WTB markers draws none. Other units keep WoW's own trails.
  - Shadow arrow 40074 / knife 40075: clones of 40012 with Attributes + 2, SpellVisuals 7906 / 7907 (build_mastery
    MISSILE_VISUALS), missiles from solo-wow/tools/shadow_shots.py: BlackShot_Missile's glow + our own arrow / knife
    mesh, SpellVisualEffectName 2603 / 2604 (that DBC is now in patch-Z). Server: IsChargedShot, ZeldaChargedShotOf
    (ZeldaShooter 2 = knife, 1 = arrow); red hands through the wind-up; same damage, block, roll, bounce and disarm as the
    ball. Elites and bosses that shoot now make them at range (before, only those with mana made a ball).
  - patch-Z rebuild order from now on: rebuild_spells_local.py, then shadow_shots.py only if the models change.
  - mangosd c8edb794 (mangosd.before-shots.exe ca87accb), benilla c075dd9b (benilla.before-trails.exe 03f806aa), patch-Z
    4f24b26a (.before-shots 5a83d706), 006 8a832b14 (server\006_mastery.sql.before-shots 66fc13ae).
  - benilla-app's unit tests do not fit this workspace's memory (the linker is killed); the new models were read with
    benilla-formats instead. 7da9fb65 (narrow stab, blink, nets) has not been played yet either.

## 2026-12-25 (00:10) - charging stands still, casters run and blink freely, softer trails - commit 46cda66c + addon, INSTALLED (untested)
  - User tested the night build ("test it what do you think?"): log + trace - eight disarms (VanCleef 5, thrower, archer,
    caster 1 each), 10 s each, only stabs in all of them (no clip 57/58: the spin bug is gone); 17 shadow arrows / knives
    landed or were bounced (9 of them bounced), nets and one blink seen.
  - Asked: no moving while charging the Spin Attack or Earthbreaker, neither starts while moving or jumping; trails more
    see-through; casters run, not walk, when backing off; casters blink without limit when he is close.
  - Client: Lua verbs ZeldaOnTheMove() (0 standing, 1 moving, 2 in the air), ZeldaChargeHold(on) (Player::zelda_charging:
    controller's may_translate off - no step, no jump, turning still works), ZeldaTrailOpacity(share).
  - ZeldaControls.lua: a press on the move just swings; still held when he stops, the charge starts then. A press in the air
    never charges. While charging: no roll, backflip, jump attack, Guard Crush or Dash Step. Letting go or a disarm frees
    him. Shield Slam and the Charged Shot are as before (not asked for).
  - Trails: TRAIL_OPACITY = 0.25 in ZeldaControls.lua (user picked B of solo-wow/tools/trail_render/render_opacity.py; it was
    0.82; the client's own default is 0.40). Length and fade are unchanged. Change that one line to tune it, no build needed.
  - Server (ZeldaCasterSpacing): MovePoint with FORCED_MOVEMENT_RUN (archers and throwers run too); BLINK_COOLDOWN_MS removed:
    within 5 yd a caster blinks every time (cornered: tries again after 0.5 s). It cannot while winding up a shadow ball,
    channelling, stunned, staggered or rooted. Bosses still never blink.
  - mangosd dde25804 (mangosd.before-charge.exe c8edb794), benilla f5a56ce6 (benilla.before-charge.exe c075dd9b),
    ZeldaControls.lua 6e194d17 (.before-charge d153e48a). patch-Z and the SQL are unchanged.

## 2026-12-25 (02:50) - dual-wield combo: concept sent, NOTHING BUILT
  - User tested the charge / caster build: trails "so perfect" (25% stays). Trace: 22 blink looks, no complaint on the rest.
  - Asked: dual wielding only, the combo should be right hand, left hand, then a finishing move (today 1 and 2 are both
    Attack1H, 17, variations 0 and 1, the right hand; 3 is Special1H, 57).
  - Concept solo-wow/tools/dual_render/render_dual_combo.py: swing 2 = AttackOff (87), already in the model; swing 3 A Cross
    Cut (a new clip, 17's right arm + its mirror over 17's lunge; would be sequence 158 through a port_*.py), B Special2H (58),
    C 57 as now. To change once picked: zelda_swing.rs combo_clip (needs the off hand) and trail_hands (step 2 = left hand).
  - Damage today (unchanged by this): dual wielding, every swing strikes with both hands; the third, main hand twice + off
    hand once, each x1.5.

## 2026-12-25 (03:20) - dual-wield combo: right, left, right, left, Cross Cut - commit dfdb7c0f, INSTALLED (untested)
  - User: "pick A. Cross Cut. but for dual wield make extend the combo to right-left-right-left-cross cut so 5 combo and for
    Flurry Rush is just right-left in a loop until it ends". Replaces the 3-swing plan of the entry above.
  - Clip 158 Cross Cut in HumanMaleHero.m2 (solo-wow/tools/port_cross.py, also run by build_hero.build_files after
    port_crush): Attack1H's lunge and right arm, the arm's mirror 40 ms later on the left, 35% of the spine's twist; 1.0 s,
    the slash's event keys (swoosh 0.30, blow 0.40). patch-Z = installed 4f24b26a + that one file.
  - Client: combo_clip takes the off hand; with two one-handers step 2 = the left hand's 87 (88 with a dagger, 117 a fist)
    and step 3 = 158. trail_hands: 87 / 88 / 117 the left hand alone, step 3 both. 158 is a combat, CLASS_A id in select.rs:
    on the run his legs keep running under it, as under a slash.
  - ZeldaControls.lua: DUAL_COMBO = { 1, 2, 1, 2, 3 } (order only: the client and the server still know 1 right, 2 left,
    3 finishing blow); DualWielding(); dagger mode sends step 1 alone; Flurry Rush right, left, the combo starts over after it.
  - Server unchanged (mangosd dde25804): each swing still strikes with both hands, the finisher main twice + off once at x1.5.
    One finisher in 5 swings instead of 3: about 9% less damage per second dual wielding (estimate, off hand = half the main).
    Not compensated - offered to the user (a dual-only finisher of about x1.9 would bring it back).
  - One-hander + shield, two-hander and dagger mode: as before.
  - patch-Z d2838496 (.before-crosscut 4f24b26a), benilla b45e8576 (benilla.before-crosscut.exe f5a56ce6),
    ZeldaControls.lua fd5324ac (.before-crosscut 6e194d17).

## 2026-12-25 (04:00) - the spin after mace hits is gone - commit 20e0ef8b, INSTALLED (untested)
  - User tested the dual combo ("i tested it what do you think?"). Trace: the order is right (17 87 17 87 158), Flurry Rush
    17 87 17 87..., only stabs while disarmed, 13 Cross Cuts (2 on the run). But Special1H (57, the old spin) was asked for by
    the server after nearly every mace hit: Crushing Blows (40013-40017, Mace Specialization's armor crush, sent by
    ZeldaAfterMeleeHit) had Sunder Armor's look 39, whose cast kit 324 plays 57. Over a live swing that doubles the swing's
    rate and plays the spin after it. Same kind of bug as Bleeding Edge's bleed.
  - Fix 1: build_mastery Crushing Blows SpellVisual = 3362 (the same mark on the enemy, impact kit 437, no cast kit; 375 has a
    pose for the target, not used). The effect itself is unchanged.
  - Fix 2: Benilla driver.rs: while a combo swing plays (zelda_swing::is_combo_clip) the server's flinch, swing, parry, block,
    dodge and 57 (yields_to_combo) are dropped - they used to double the swing's rate too. 58 and 59 still pass.
  - Damage seen (rough, disarms included): dual wield 363-497 per second, sword and shield 374-481, two-hander 726 (8 s only).
  - (An earlier note here of a disarm logged twice was a misreading: ZeldaTryDisarm already refuses while disarmed.)
  - Open: Cross Cut at about x1.9 for dual wield (offered twice, not answered).
  - patch-Z a13bb4e5 (.before-macespin d2838496), benilla d16d4c3e (benilla.before-macespin.exe b45e8576), 006 a7f3f3bf
    (server\006_mastery.sql.before-macespin 8a832b14). mangosd dde25804 unchanged.

## 2026-12-25 (04:45) - Cross Cut x1.9, Shield Slam 100% of the shield's armor - commit 9ee9233e, INSTALLED (untested)
  - User: "Yes cross cut increase it too 1.9, also make sure the right-left do the normal damage 1.0 from the four combo before
    cross cut. Also make the shield charge attack scale back the shield 100% armor also adding the talent shield increase."
  - HandleZeldaSlashCommand: the finisher of a dual wielder x1.9 (Zelda.CrossCutDamage), of the rest x1.5
    (Zelda.FinisherDamage, as before); swings 1-4 x1.0: main hand half + off hand half (Zelda.DualWieldDamage 0.5) = one
    normal hit. The Cross Cut = main twice + off once, all halves, x1.9 = about 2.85 normal hits with two alike weapons.
    (Correction: the off hand is about equal to the halved main hand, not half of it; the 5-swing combo at x1.5 cost about 7%,
    at x1.9 it is about 2% over the old 3-swing one.)
  - ZeldaShieldSlam: 100% of the shield's armor (Zelda.ShieldSlamArmor 1.0; was 75%), Toughness's +5% a point included as before
    (125% at 5 points); the enemy's own armor still lowers it.
  - None of the three settings is in the PC's mangosd.conf: the code's defaults apply. Navi's guide (023) says 100%, and five
    swings with two weapons.
  - mangosd 1779a2f0 (mangosd.before-crosscut19.exe dde25804), 023 0bcf2e48 (server\023_navi_guide.sql.before-crosscut19
    9acd0075). Client, patch-Z, 006 unchanged.

## 2026-12-25 (19:00) - disarm stage 3: raid bosses throw the weapon away - commit d36162d6, INSTALLED (untested)
  - User tested the night's builds ("i tested it"). Trace: no spin after mace hits any more; dual wield swings 1-4 about 104 a
    hand, the Cross Cut 196-206 (x1.9); Shield Slam 1,493-1,498 a hit on VanCleef, 1,870 on a staggered / from-behind one,
    3,290 crit; two disarms by VanCleef, stabs only.
  - Built as decided 2026-12-21 (render approved then): ZeldaCommands.cpp ZeldaRaidDisarmUpdate (each ZeldaPlayerUpdate, before
    ZeldaDaggerUpdate). ZeldaRaidThrower = ThreatOf Boss in a raid AND rank 3 (raid trash with 5x health counts as Boss
    elsewhere; it throws nothing). At 80/60/40/20% (state.raidThrows per boss; two marks at once = one throw; reset over 95%
    health or out of combat) the weapon(s) go: GO 191520 "Your Weapon" (032_daggers.sql: type 5, display 4175, size 2) up to
    25 yd away (ZeldaRaidBladeSpot: 25/20/15/10 yd, 12 directions, PathFinder reachable within 1.8x, no liquid, no drop over
    6 yd, no idle pack within 12 yd, not under the boss; else at his feet).
  - m_zeldaDisarmedUntil = now + 10 min (dagger mode); state.raidSlow: run speed x0.5 (Zelda.RaidDisarmSpeed). 20 plain dagger
    hits on that boss (ZeldaStaggerHit -> ZeldaRaidDaggerHit; notices at 5/10/15) -> ZeldaStaggerDown for 5 s (own choice: the
    boss default of 2 s is shorter than the 25 yd run), full speed, blade free: touching it (3 yd) gives the weapon back.
  - Waits for: 30 s after a weapon came back, the boss within melee reach, awake and strikable, the hero not rolling.
  - Ways out (own choice): blade free after 60 s, or when the boss could not be struck for 10 s (flying Onyxia, submerged
    Ragnaros); weapon back on his death, the boss's, the fight's end, blade or map gone.
  - Zelda.DisarmRaid = 0 turns it off. Log lines "zelda raid disarm:".
  - TEST: ".ztest raid" = VanCleef treated as a raid boss (ZeldaTestKind::Raid, ZeldaInRaid), 12x health. Remove it with the
    other .ztest parts (then ZeldaInRaid(c) = c->GetMap()->IsRaid()).
  - Not built: a flying-sword animation (it appears in the ground as the boss strikes).
  - mangosd 72d18caa (mangosd.before-raiddisarm.exe 1779a2f0), 032 6bc76263 (server\032_daggers.sql.before-raiddisarm
    9121297c). Client, patch-Z unchanged.

## 2026-12-25 (19:10) - raid boss disarm tested: it works; the blade is hard to see (concept sent, NOTHING BUILT)
  - Log of ".ztest raid": thrown at 80/60/40/20%, 25 yd each time; 20 dagger hits took 11/13/16/11 s; from the stagger to the
    pickup 13/8/9/4 s (the run alone is about 3 s), so the 5 s stagger ran out in three of four.
  - User: "it was pretty hard to detect the dropped weapon since it blends with the surrounding texture. also the stagger
    duration to let me find my weapon is very short. or is it fine?" Recommended: RAID_STAGGER_MS 5000 -> 8000.
  - Concept solo-wow/tools/disarm_render/render_blade_mark.py: A glow + ring + blade 1.35x; B A + a pillar of golden light; C
    (recommended) B + a golden arrow on the ground before the hero that points to it (the blade can land behind the camera).
    Waiting for the user's pick; build the look and the 8 s together.

## 2026-12-25 (19:55) - the thrown weapon marked, recovery stagger 8 s - commit cb7f0a3b, INSTALLED (untested)
  - User: "ill go with your pick" = option C of render_blade_mark.py and the 8 s stagger.
  - Benilla target/thrown_blade.rs (new): marks every gameobject of entry 191520 the client sees, no addon or server message:
    a gold ring decal (2.5 yd), a pillar of light (13 yd, turned to the camera), a glow, all pulsing softly, and a gold arrow
    decal 3.4 yd before the hero pointing to the nearest one (hidden within 6 yd). The four textures are painted at start-up.
    Everything goes when the server removes the object (pickup, death, fight over).
  - 032_daggers.sql: 191520's size 2 -> 2.7. Server: RAID_STAGGER_MS 5000 -> 8000.
  - A push that touches only a tool or the handoff can still start build-zelda-wow, and a newer one waits for it: cancel the old
    run if it is not needed.
  - mangosd f3de12ab (mangosd.before-blademark.exe 72d18caa), benilla f3032042 (benilla.before-blademark.exe d16d4c3e), 032
    2e2abbbd (server\032_daggers.sql.before-blademark 6bc76263). patch-Z unchanged.

## 2026-12-25 (21:05) - the thrown weapon only during the stagger - commit 98288975, INSTALLED (untested)
  - User tested the marked blade: "now its too easy to grab the sword" - the marks only while the boss is staggered, no taking it
    otherwise, and not taken in time the stab count starts again. Log: he had it back 1/2/2/3 s after the four staggers (the
    run alone is about 3 s): lit from the start, he fought next to it.
  - Server ZeldaRaidDisarmUpdate: ZeldaRaidOpen(.., blade, open, ..) lights the blade (GAMEOBJECT_LEVEL 1) and frees it at the
    stagger; STAGGER_DOWN gone and the weapon not taken -> dark (level 0), locked, half speed, raidHits 0, "<boss> is back up!".
    The stagger stays 8 s (RAID_STAGGER_MS).
  - The 60 s way out is gone (it broke the rule). Left: the boss not strikable for 10 s (flying, under the ground, untouchable,
    now also immune to weapon damage) = lit and free for good (raidFree).
  - Benilla thrown_blade.rs marks 191520 only at level > 0. The bare sword (size 2.7) is still visible in the ground before
    that, so he can still lure the boss to it; if that is too easy: hide it until the stagger.
  - mangosd 1efde643 (mangosd.before-bladelock.exe f3de12ab), benilla 1907f7f7 (benilla.before-bladelock.exe f3032042), 032
    5edc68d4 (comment only; server\032_daggers.sql.before-bladelock 2e2abbbd). patch-Z unchanged.

## 2026-12-25 (21:50) - raid boss disarm approved; NOTHING BUILT
  - User: "i tested it and its perfect". Log: thrown at 80/58/39/20%, lit after 20 hits (14/11/13/15 s), taken back 4/3/2/0 s
    later. NOT SEEN YET: the "back up, start over" path ("the blade is dark again") - he was in time all four times.
  - Next server build: remove the .ztest enemies (HandleZeldaTestCommand, Chat.h, Chat.cpp row, ZeldaTestKind, s_zTestLock,
    s_zTestSpawns, ZeldaTestKindOf, ZeldaTestCritSwing + Unit.cpp / ZeldaCommands.h, the TEST lines in ZeldaEnemyMechanics,
    ZeldaTryDisarm, ZeldaRaidThrower, ZeldaInRaid) with a removal record; then one armor type.

## 2026-12-25 (23:10) - one armor type; the .ztest enemies removed - commit 0beead20 + the 098 backup table, INSTALLED (untested)
  - User: "continue to the next step" (one armor type with the proposed numbers, level 10 as it is).
  - solo-wow/content/build_armor_type.py -> zelda-sql/098_armor_type.sql: every mail and plate piece is class 4 subclass 3;
    armor = CURVE(item level) x SLOT x QUALITY; EXTRA (66+ pieces with bonus armor) keep their share. Old values kept once in
    the table zelda_armor_before (entry, armor, subclass; how to go back is in the file's head). The plate trainer spell 7109,
    the warrior's starting Leather (9077) and his bit in playercreateinfo_skills 414 are gone. Cloth/leather items: already
    out of the game's loot (NPCs' models only).
  - Full set: req 1-10 782 -> 828, 16-22 1051 -> 1119, 28-32 1226 -> 1696, 35-39 1369 -> 2188, 40-42 2197 -> 2260, 58-60 green
    3434 -> 3785, blue 3778 -> 4238, epic 4680 -> 5125. A few level ~40 plates lose 5-8%.
  - Server: ZeldaApplyContentSql runs the "09*" files again when any earlier file changed (they rework what the others add);
    ZeldaOneArmorType(Player*) at login: Mail learned if missing, the Plate and Leather skills gone.
  - Client names: solo-wow/tools/armor_type_names.py puts ItemSubClass.dbc and SkillLine.dbc (from server\data\dbc, never in the
    repo) into patch-Z: Mail -> "Armor", the Cloth skill -> "Cloaks". The auction house still lists empty Leather/Plate until
    its revamp.
  - Navi's guide pages: "maces, armor", "Leatherworking makes armor".
  - Removed: .ztest (all kinds), record solo-wow/tools/removed/ztest_enemies.txt.
  - Enemy damage is NOT rebalanced yet: about level 28-39 is easier until the next step (enemy damage by level).
  - mangosd e84b7621 (mangosd.before-armor.exe 1efde643), patch-Z 62ca73e0 (patch-Z.MPQ.before-armor a13bb4e5), 098 5e4a7c90
    (new), 023 d4eaf3f3 (server\023_navi_guide.sql.before-armor 0bcf2e48). Benilla unchanged 1907f7f7.

## 2026-12-25 (23:50) - enemy damage by level, stamina, armor, resistance - commit c748c0fe, INSTALLED (untested)
  - User on one armor type: "yes all armor shows armor, i could not tell if the armor increase". His pieces (read from
    character_inventory.ibd, imported without its key into a local MariaDB): 3,486 -> 3,667 armor from gear (+5%).
  - The curve (ZeldaCommands.cpp, "enemy damage by level", namespace beside ThreatOf): CurvePoint table (typical health, armor,
    the boss's heavy share 20/25/30/35/40/45%, raids 50%); elite x0.75, normal x0.5. hit = share x typical health / his health
    x his armor or resistance left / the typical left, held to 0.5-1.5x the share, never over 60% (also for crits:
    ZeldaModifyIncomingDamage). Checked with solo-wow/tools/enemy_curve_test.cpp: matches the checklist's table.
  - Swings: ZeldaCurveSwing (Unit::CalculateMeleeDamage), 1/6 of the heavy blow per 2.0 s of base weapon speed, off hand half,
    times the "mood" (roll, enrages, his shouts and stances = the damage against Creature::ZeldaPlainDamage).
  - Spells: ZeldaCurveSpell (end of SpellDamageBonusDone): 40-75% by the spell's own strength before the solo scaling; under 1%
    and not a projectile = a trickle, keeps its strength; spells set off by a periodic aura share it (CurveStrikes). DoTs:
    CurveTick, 40% in all, half if the spell also strikes, stacks share it; armor does not soften them. Weapon abilities
    (Strike, Shoot): ZeldaCurveAbility. solo-wow/tools/enemy_spell_check.py counts where the creatures' spells land.
  - Told blows (heavy, shadow ball, stomp, counterattack, quick hit 1/4): ToldBlow, raids included. Crushing blow = a normal
    heavy blow, a boss's 3/4 of his own. The core's own armor and resist steps are skipped for all of these
    (ZeldaCurveSwings / ZeldaCurveSpells / ZeldaCurveNoResist).
  - Shadow ball, arrow and knife: Shadow (School 6 -> 5 in build_mastery: 006 and patch-Z's Spell.dbc).
  - NOT on the curve: raid bosses' own spells and abilities (set boss by boss, last; the old doubled resistance still counts
    there), battlegrounds, pets, critters. In raids only rank 3 counts as a boss. Raids expect 100 of their own element (fire
    MC/BWL/Onyxia, nature ZG/AQ, frost Naxx) and 100 shadow for shadow balls.
  - Not read any more against a hero: Zelda.HeavyBlow*, QuickHitShare, LightSwingDamageRate, EliteMeleeDamageRate,
    CrushingHealthShare. Zelda.EnemyDamageRate (conf: 1) scales the whole curve; Zelda.EnemyDamageCurve 0 = the old swings/spells.
  - Every enemy hit on the hero is a "Zelda hit:" line in Server.log (Zelda.LogEnemyHits, default on): turn off when tuned.
  - mangosd f394e943 (mangosd.before-curve.exe e84b7621), patch-Z 448a37c5 (patch-Z.MPQ.before-curve 62ca73e0), 006 f751df21
    (server\006_mastery.sql.before-curve a7f3f3bf). Benilla unchanged.

## 2026-12-26 (00:10) - enemies move during combat, humanoids first - commit 149d00b3, INSTALLED (untested)
  - User: "perfect ill test all of it after you finish the movement for the enemies" = humanoids first, tested together with
    enemy damage by level.
  - Server ZeldaEnemyFootwork (ZeldaCommands.cpp): every 4-7 s (Zelda.FootworkInterval "4000-7000"; dungeon bosses 8-12 s,
    Zelda.FootworkIntervalBoss), 0.7 s after a swing: 60% a sidestep of 2-3 yd round the hero at the same distance (3.2 yd/s),
    40% back 3-4 yd (3.6 yd/s, WalkBackwards), a wait of 0.4-1.0 s with its combat movement off, then the chase runs it in.
    Its next swing waits for its feet. Estimate: 2-8% fewer swings, so the damage table holds.
  - Not: casting, winding up, guard / counter guard, staggered, stunned, winded, rooted, a boss in a string, a heavy blow due
    within 1.5 s; no step back within 0.9 s of the hero's last swing; no more than half of the attackers at once; not casters,
    archers (ZeldaCasterSpacing), raid or world bosses, battlegrounds, in water, a hero mounted. Bosses only sidestep. A heavy
    blow waits until the feet stand (ZeldaStepping).
  - The way it is sent: MotionMaster::MoveFootwork = a spline facing the hero with the unused flag 0x800 (SetFootwork).
    Benilla: MonsterMoveFacing::Footwork -> net/motion/footwork.rs turns the body like a strafing player's (legs along the
    way, chest and head on the hero via BodyTwist; a body without those bones leans 34 degrees), or walks backwards; the
    driver takes its direction bits. The original client would only show it walking.
  - Every move is a "Zelda footwork:" line in Server.log (Zelda.LogEnemyHits). Zelda.EnemyFootwork 0 turns it off.
  - Later, once the amount feels right: beasts (circle, then lunge), big ones (slow steps), groups (others circle).
  - mangosd 52c72f7d (mangosd.before-footwork.exe f394e943), benilla 47be1e1b (benilla.before-footwork.exe 1907f7f7).

## 2026-12-26 (17:56) - TEST enemies for the damage and the movement - commit 73487a64, INSTALLED (untested)
  - User: "make me enemies spawns so i can test the damage and the movement". REMOVE after it (Chat.h, Chat.cpp,
    ZeldaCommands.cpp: everything marked TEST).
  - .ztest normal (Defias Thug 38), group (3 of them), elite (634), boss (VanCleef 639), caster (1726), archer (4281), off; an
    optional level (".ztest elite 30"), else the hero's. 3-5x health, the ordinary rules for all else (no forced disarm, no
    quick heavies). Each of their hits is told in the chat with its share of the hero's health.
  - Fixed: an enemy's off hand hit for a quarter instead of half (Creature::ZeldaPlainDamage left out the off hand's own 0.5).
  - mangosd a5c61638 (mangosd.before-testspawns.exe 52c72f7d).

## 2026-12-26 (18:10) - the damage and movement test read (no install)
  - Galahad is level 58 now: 3,221 health (a typical 58 has about 4,020: his set has little stamina), 4,025 armor (typical
    about 4,000), two weapons, no shield. So every hit is about a quarter over the table, as the plan means it to be.
  - On the table: swings normal 4.6%, elite 6.7%, VanCleef 7% / off hand 3.5%; heavy blow elite 41%, VanCleef 55%; quick hits
    13.8%; shadow ball 41.6%; Fireball 12.4% (his fire resistance took a quarter off).
  - Taken in all: 6 thugs at once 5%/s, elite 3%/s, VanCleef 5-6%/s. He died once (VanCleef, 36 s in) and outlived 400% in
    78 s the second time: his own healing is strong.
  - Movement: 42 moves, 38 sidesteps, 4 steps back (he hardly stops swinging); one each 6-11 s, VanCleef 10-18 s.
  - Wrong: an archer's Shoot landed at two swings (13-16%). Fixed in the patch, NOT installed: a ranged shot is a swing and
    a half at most (about 10% for him).

## 2026-12-26 (19:00) - beasts, big ones and groups move - commit 73fd67cf, INSTALLED (untested)
  - User: "the movements are fine, you can continue implementing it with the other enemies models".
  - ZeldaEnemyFootwork by body (ZeldaFeetOf: creature type + CreatureModelData id lists s_bigModels / s_beastModels /
    s_stillModels, read off the models with solo-wow/tools/creature_feet.py): on two feet (humanoids, undead, demons, small
    elementals and machines) as before; beasts 60% circle out 1.5-2.5 yd at 4.2 yd/s, wait 0.15-0.35 s and lunge in at 13 yd/s
    with a bite, else a sidestep; big ones (ogres, golems, giants, rock elementals, ents, dragonkin, kodos) 1.2-2.5 yd at
    1.8 yd/s, half again as seldom, 25% back.
  - Stepping away also right after the hero's finishing blow (0.25 s), and one that wants to waits up to 2.5 s for it.
  - Taking turns (ZeldaRing, Zelda.EnemiesTakeTurns): against 3+ melee enemies two attack (three of 6+, bosses count), the
    others keep 6 yd off (more for long arms) and circle; turns of 4.5 s and up; the hero's target always fights; one with no
    room (4 fails) fights for 8 s; not in raids. A waiting one has its combat movement off (put back in ZeldaRingLeave).
  - Benilla: from 3.9 yd/s the body goes along the way (a circling beast, only its neck on him); a path that follows footwork
    straightens the body over 0.3 s instead of leaving the chest twisted; bodies without WalkBackwards (13) back off on
    their walk reversed (creature_anim/zelda_backstep.rs; events.rs reads the keys backwards).
  - In too: an archer's shot at most a swing and a half.
  - TEST enemies added: .ztest beast (tiger 682), pack (5 wolves 69), bear, spider, ogre, golem, elemental, undead; group is
    now 4. They attack at once.
  - mangosd b084a570 (mangosd.before-beasts.exe a5c61638), benilla 591099ce (benilla.before-beasts.exe 47be1e1b).

## 2026-12-26 (19:35) - no backing off for golems, elementals, undead; the sword's reach - commit 9cb519b0, INSTALLED (untested)
  - User: "golem, elemental, undead when moving back looks so off so remove it for those. also what is the hix box for my
    attacks seems like it got increased i can hi from far away".
  - Backing off only for bodies with a WalkBackwards clip (s_backwardModels, from creature_feet.py) and never undead
    (ZeldaBacksOff). The others only sidestep (ogres, giants, kobolds, gnolls, murlocs, most demons too); when they wait
    their turn they turn round and walk out. The reversed walk is out of Benilla: solo-wow/tools/removed/zelda_backstep.rs.
  - A circling beast never plays the walk backwards; its body goes along the way.
  - The reach was not increased by the new steps: it was wrong from the first day. IsWithinDistInMap adds both combat reaches
    and the code added the enemy's once more. InReach() now: slash, Flurry Rush, Shield Slam and spin. Between centres, a man
    (reach 1.5): one-hander and two weapons 7.25 -> 5.75 yd, two-hander 8.0 -> 6.5, spin 8.25 -> 6.75. The numbers in
    StatsFor (2.75 / 3.5 / 2.25) are as they were ("reach leave as it is"). In the test 180 of 1,196 hits landed on enemies
    waiting 6 yd off.
  - Still counted twice, left alone: the plunge, the dash's and the counter guard's search range.
  - Those who wait keep 7 yd off or more (both reaches + 4.2), out of the longest sword.
  - Test read: thugs 4.8%, wolves 4.8%, ogre 4.5%, Shoot 10.4% (was 13-16%).
  - mangosd 6dab3afe (mangosd.before-reach.exe b084a570), benilla f88bcd13 (benilla.before-reach.exe 591099ce).

## 2026-12-26 (20:15) - reach, movement of all kinds: approved (no install)
  - User: "i tested it looks fine". Enemy damage by level and enemy movement are done.
  - Read off the log: 'comes in' and 'keeps off' in the same second for one enemy when the hero's target or place changes.
    Fixed in the patch, NOT installed (goes with the next server build): one that comes in stays 3 s at least.
  - Next server build also: remove the TEST enemies (.ztest), once the user agrees. Next on the list: auction house and
    professions revamps.

## 2026-12-26 (20:45) - auction house revamp: concept sent, NOTHING BUILT
  - User (auction house BEFORE professions): sell all items except uncommon ones and ones that can be crafted; price x10;
    consumables, quest and crafting items: 1 pack of 20 each, no duplicates, sold out until 24 in-game hours pass; BoE gear:
    one of each, never back once bought (per character); redesign the window, drop unneeded categories, SHOW IT FIRST.
  - Concept: solo-wow/tools/auction_render/ (icons.py reads the PC's MPQs, icons never committed; render_auction.py). Tabs Gear /
    Goods / Sell; no bids, no time left, no rarity menu.
  - Counts (local DB, removed items out, usable by a warrior, not crafted): BoE gear 285 blue + 42 purple = 327; materials and
    quest items 394 (+75 that vendors always sell); 45 green materials (gold, truesilver, gems, essences) fall under "no uncommon".
  - Prices in the concept = today's AH price (BuyPrice x1 white, x4 blue, x8 purple, ahbot.conf) x10. Shards and dusts have no
    price in the DB and need one by hand.
  - Open questions to the user: pack = 20 pieces?; green materials?; things vendors always sell?; Sell tab?

## 2026-12-26 (21:05) - auction house shop INSTALLED (server and addon; not tested in play yet)
  - User: design approved ("looks good i like it"), "remove the selling and continue". No Sell tab: vendors buy everything
    (Zelda.SellPriceRate 5, so a vendor pays 5x the item's sell price; my table in chat had left that out).
  - Stock: solo-wow/content/build_auction.py -> zelda-sql/033_auction_house.sql, table zelda_auction_item: 896 things, 327 gear
    (blue and purple BoE, no crafted ones) and 569 goods. Pack = 20 pieces; what does not stack, one. Green gear out, green
    materials in. Out: what a recipe makes (so also leather, bars, most essences), what vendors always sell, chests, keys, event cards.
  - Server (ZeldaCommands.cpp "auction house"): .zauction list|look|buy, hidden ZAUCTION: lines. Zelda.AuctionPriceRate (10) times
    the old price; Zelda.AuctionShop (1). Goods back 24 in-game hours (Zelda.DayLengthMinutes) after the purchase; gear never, per hero.
    Character table zelda_auction_bought, cleared for a new character. The auction bot lists and buys nothing now; what it had listed
    runs out, and a hero's own open auctions come back by mail when they end.
  - Window: ZeldaHUD/auction.lua replaces Blizzard_AuctionUI (AuctionFrame_LoadUI/_Show/_Hide). Gear asks for a second click.
  - Tested without the game: solo-wow/tools/auction_render/ (addon_shot.rs runs the addon on benilla-ui, shot_window.py draws it, steps.txt).
  - Installed: mangosd.exe 739c013d (before-auction 6dab3afe), 033_auction_house.sql 379a26d9 (new), ZeldaHUD/auction.lua cd52c928 (new),
    ZeldaHUD.toc abcce3d5 (.before-auction 18d6111b). benilla.exe unchanged (f88bcd13). Also in this server: enemies that come in stay 3 s.
  - TEST enemies (.ztest) are still in; the user has not answered whether to remove them.

## 2026-12-26 (22:15) - auction house tested in play; window fix INSTALLED (addon only)
  - User: "i bought two items one sword and other crafting item. also i notice there is not Teebu's Blazing Longsword".
    Server.log: 896 things loaded, no errors. One login only, so "gear stays gone after logging in again" is still to be seen.
  - Teebu's is in the stock (level 60, 3,480g); "Only what I can use" hid it from the level 58 hero (also Blade of Hanna, Cloak
    of Flames, Lady Maye's Pendant, The Eye of Shadow). Now the foot says how many need a higher level, and a search finds
    everything, the level in red.
  - Installed: ZeldaHUD/auction.lua 382be60a (auction.lua.before-level cd52c928).
  - Open: leather and the essences a recipe also makes (add them?); remove the TEST enemies?

## 2026-12-26 (22:45) - auction house: leather and all essences; test enemies removed: INSTALLED
  - User: "1. add them in the action house 2. remove them".
  - build_auction.py ALSO: what a recipe can make but skinning, enemies and disenchanting give: Light, Medium, Heavy, Thick and
    Rugged Leather; the five greater enchanting essences; Essence of Air, Earth, Fire, Water, Undeath, Living Essence; Elemental
    Fire (its three siblings were in). 913 things now (327 gear, 586 goods). Bars, bolts, potions and other crafted goods stay out.
  - The .ztest enemies are out of the server; record solo-wow/tools/removed/ztest_enemies_movement.txt. The "Zelda hit:" and
    "Zelda footwork:" log lines stay (Zelda.LogEnemyHits), for the raid bosses' spells later.
  - Installed: mangosd.exe 2a0d3a2b (mangosd.before-leather.exe 739c013d), 033_auction_house.sql ebbca046
    (server\033_auction_house.sql.before-leather 379a26d9).
  - Next: the professions revamp. Still to see in play: bought gear stays gone after logging in again.

## 2026-12-26 (23:10) - disenchanting fixed, 5 skill points: INSTALLED. Professions revamp: concept sent, NOT BUILT
  - Bug (user: a disenchanted item "doesn't go away"): when the last thing is taken Loot::SendItem closes the window from the server
    and benilla answers with no CMSG_LOOT_RELEASE, so Loot::Release, which destroys the item, never ran. HandleAutostoreLootItemOpcode
    now calls it for item loot (disenchanting, clams, boxes).
  - Skill gain 10 -> 5: SkillGain.Crafting, SkillGain.Gathering, Zelda.FishingSkillGain in mangosd.conf (and the code default, and the workflow).
  - Installed: mangosd.exe d42b571f (mangosd.before-disenchant.exe 2a0d3a2b), mangosd.conf 21aa6421 (.before-skill5 f6f72544).
  - Professions, the user's rules: professions leave the spellbook; crafting only at a profession trainer (outside only mining, herbs,
    fishing); own window with categories, sections by character level and skill, what can be made and learned; the dungeon goblin
    (Beedle 190650) trains every profession, with his own window (professions + his shop); no exclusive specialties (sword/axe/
    hammer/armor smith, gnome/goblin). "Better idea" (22:56): recipes STILL DROP (this replaces "beat the dungeon"); the trainer has a
    section of every missing recipe that can be found; any recipe can be learned at any profession skill. (22:59) gathering stays
    bound to the profession skill (CanOpenLock already does that: nothing to change).
  - Pictures: solo-wow/tools/profession_render/render_professions.py -> professions_trainer_concept.png, professions_goblin_concept.png.
    recipe_sources.py, recipe_finds.py: 833 recipes make something still in the game; 199 only drop from enemies, 141 of them under 2% a kill
    at best (74 under 0.5%); about 60 have no source at all.
  - Asked: does making still need the skill?; a dungeon's boss drops a missing recipe; disenchanting anywhere or at trainers only.

## 2026-12-26 (23:25) - no locked boxes, skeleton keys or rogue chests: INSTALLED (data only). Recipe drop rates decided, NOT BUILT
  - User: "remove the key chest items since we are not using a rogue to open those and remove all the chest that also need a key".
    build_no_locks.py -> zelda-sql/097_no_locks.sql (357fdb0c, new): 19 kinds of locked box and the 4 skeleton keys out of every loot
    table, vendor and trainer; 257 chests with a lockpicking lock out of the world (footlockers, strongboxes, 5 rogue-quest
    chests). Record with every spawn: tools/removed/locked_chests.sql. Doors, cages and altars with a key found on the spot stay.
  - Recipe drops, the user's rates: common 100%, rare 50%, extra rare 25%, super rare 10%; a learned recipe never drops again.
    Read as the recipe item's colour: white 100, green 50, blue 25, purple 10 (droppable now: 13, 161, 27, 6).
  - Problem found (recipe_carriers.py): 2,833 enemies share the recipes, 14 kinds each in the middle, 54 at most. At these rates a
    first kill gives about 7 recipes, the worst 26. Proposed: each recipe gets one home (a boss, rare or named enemy); asked.

## 2026-12-27 (00:05) - Professions stage 1: INSTALLED, not played yet (the window was tested off the game, the server side only compiled)
  - User's rules (2026-12-26 23:28): crafting, learning, disenchanting only with a trainer; the trainer makes the item with his own
    tools; every profession at once; making takes the skill (what takes more is not in Make, the foot says how many), learning does not;
    first time 10 points, then 5; one home per recipe, bosses first, same level range, with a map button; 100/50/25/10% by the recipe's
    colour, never again once learned or carried; the same window for every vendor (stage 3).
  - content/build_professions.py -> zelda-sql/096_professions.sql (c2d5a212, new): table zelda_recipe, 826 recipes (21 from the start,
    335 trainer, 265 enemy, 162 vendor, 40 quest, 3 chest); takes the shared drops out of the loot tables and the skill off the recipes.
  - Server: src/game/Chat/ZeldaProfessions.cpp (".zprof", hidden "ZPROF:" lines, described at its top), hooks in SendTrainerList,
    HandleCastSpellOpcode (no crafting elsewhere), LootMgr (the drops), ZeldaPlayerUpdate. Character table zelda_recipe_made. Conf
    Zelda.Professions (code default 1).
  - ZeldaHUD: widgets.lua (05effd58, the shared look, out of auction.lua), professions.lua (b1ce4cc2), auction.lua b659fed4, .toc
    fd5ddbd1. A Lua function may use 60 outside names at most: the window's parts sit in the table ui.
  - patch-Z (6b68632d) by tools/professions_client.py: 44 profession spells and Disenchant marked "do not display" (out of the
    spellbook), Tailoring -> Outfitting (SkillLine 197, ItemSubClass 9/1 and 9/2).
  - Map button: the pin is the spot in the zone; for a dungeon or raid its entrance (the client has no maps of the insides).
  - Test off the game: tools/auction_render/shot_window.py ... <steps> professions, with steps_professions/enchanting/making.txt.
  - mangosd.exe 93f1b943. Backups: *.before-professions (mangosd.before-professions.exe d42b571f, patch-Z 448a37c5, auction.lua 382be60a,
    ZeldaHUD.toc abcce3d5). To undo: put those back, delete 096_professions.sql; the shared drops come back only with a fresh world
    database.
  - Next: stage 2 dungeons (goblin's camp at the entrance only, bonfire, anvil, forge, his window with every profession and his shop, no
    repair; keys that drop inside for rogue doors, cages, altars; show a picture first), stage 3 every vendor's window.

## 2026-12-27 (00:45) - Stage 1 tested by the user: "i tested it looks perfect". Stage 2 (dungeons): planned, NOT BUILT
  - tools/plan_goblin_camps.py <mmaps folder> <AreaTrigger.dbc> <socket> <db> [pictures] -> content/goblin_camps.json: a camp (forge 306, anvil 273,
    bonfire 200, crate 275, barrel 288, the goblin) for all 33 entrances on the server's own floor data (mmtile, 64-bit references): by a wall, the
    way past stays open, out of the enemies' sight, on the near side of the way out. Checked on maps of every entrance.
  - Pictures shown: tools/camp_render/render.py (the Deadmines' cave and the game's own models, colours by hand; copy scene.py and
    render.py to /tmp/camp, wmoread/m2x/m2anim from content/valemont to /tmp/wmo), professions_goblin_concept.png without "Repair all".
  - Keys, as they are now: already drop inside: Workshop Key (Electrocutioner), Executioner's Key, Prison Cell Key (Gerstahn), Dark
    Keeper Key (Doomgrip), Relic Coffer Key (guards 8.5%), Shadowforge Torch, Viewing Room Key (Rattlegore), Key to the City (Barthilas),
    postbox keys (couriers). No source inside: Shadowforge Key 11000 (quest only), Grim Guzzler Key 11602 (none), The Scarlet Key 7146
    in Stratholme (only the monastery's), Mallet of Zul'Farrak 9240 (outside). Proposed homes: Fineous Darkvire, Plugger Spazzring, Timmy
    the Cruel, Hydromancer Velratha; Key to the City also on the living side (Hearthsinger Forresten).

## 2026-12-27 (01:10) - Stages 2 and 3: INSTALLED, not played yet (windows tested off the game, SQL on the local database, server only compiled)
  - User: "the camps is fine also the bosses for the keys". The 50% for Relic Coffer Keys was asked with it and not objected to.
  - Goblin: build_vendors.py -> 004_vendors.sql (6d23ca54): 33 Beedles, one at each beginning (goblin_camps.json), none in the middle, no
    repair flag; camps = gameobjects 191530-191534 (guids 9104001+, type 5, only to look at).
  - His window: shop.lua, sections + professions with the skill; a click sends ".zprof open <skill>", "< His shop" in professions.lua
    sends ".zprof shop" (the server sends the vendor list again). Skills start when a profession is first opened.
  - Every vendor: ZeldaHUD/shop.lua (54de952a) draws the stock shop. MerchantFrame stays open 2000 off the screen (out of UIPanelWindows),
    so right-click selling, buying back, stock and repair are the game's own. Server ZeldaShop.cpp (called in SendListInventory) sends
    hidden "ZSHOP:" lines: sections, levels, qualities; ".zshop look <entry>" the panel. Conf Zelda.ShopWindow (code default 1; it only stops
    those lines). Repair button for vendors that mend.
  - Keys: build_dungeon_keys.py -> 034_dungeon_keys.sql (5b367c2a): Shadowforge Key = Fineous Darkvire, Grim Guzzler Key = Plugger
    Spazzring, The Scarlet Key = Timmy the Cruel, Key to the City = Hearthsinger Forresten (and Barthilas), Mallet of Zul'Farrak = Hydromancer
    Velratha, all 100%; Relic Coffer Key 50%. Dark Iron Legacy no longer gives the Shadowforge Key (a second one would block the reward).
  - mangosd.exe c00fbaa0, professions.lua 1c45a13f, ZeldaHUD.toc 15d8e64b. Backups *.before-shops (mangosd.before-shops.exe 93f1b943, server\
    004_vendors.sql.before-shops da780977, professions.lua b1ce4cc2, ZeldaHUD.toc fd5ddbd1).
  - Known: Stratholme's back way in starts at a locked gate; its key is on the living side (Forresten) or behind it (Barthilas).

## 2026-12-27 (01:45) - Darkmoon cards: the user's big idea, PROTOTYPE ONLY, nothing built or installed
  - User: Professor Paleo (14847, who sells and takes the decks) gets a window: every card to collect, the cards held for the hero (not in
    the bags), the trinkets; cards out of the auction house and off the enemies; a card mini game that uses the cards, only at the
    Faire; a win gives the pack of 8 of that deck; more decks "like wild deck and undead deck".
  - Now in the game: 32 cards (19227-19236, 19258-19284), all 32 in zelda_auction_item, dropped by mobs and references; decks 19228,
    19257, 19267, 19277 -> quests 7907, 7928, 7929, 7927 -> trinkets 19288 Blue Dragon, 19287 Heroism, 19289 Maelstrom, 19290 Twisting Nether.
  - Prototype: solo-wow/tools/moon_duel (engine.js the rules, page.html, build.py -> index.html, balance.js, page_test.py). Moon Duel: 8 cards
    each, moons of 1 to 8 points, secret choice, higher card wins, a tie adds the moon to the next. Powers per deck. Balance with equal
    players: every deck with a power wins 48-56%, the practice deck 33%.
  - Suggested, not decided: Dragons and Demons decks, the 4 new trinkets and their effects, Blue Dragon changed to magic refill, cards stay
    after the trinket, 5 prize tickets for a deck already won, who holds which deck, 1-8 keys choose a card.
  - Saved list "To test" is at the top of the checklist. Next on the list after this: item buttons on keys 3 and 4.

## 2026-12-27 (02:40) - Darkmoon cards, the user's rules, second prototype. PROTOTYPE ONLY, nothing built or installed
  - User's rules: no trinkets; winning a duel gives no deck; two rewards, one epic for the championship (at the Faire), one for owning every card.
    Common cards drop from enemies (10% each); uncommon are sold by vendors, once each; rare lie in Darkmoon chests hidden very well in
    the world and in dungeons; epic are won from strong card players in the world who use epic decks; the 8 legendary heroes come at the
    end of 8 long quest chains that tell their stories, with a fight against the hero. Paleo's list gives hints, never the place.
    More rarity = more power; kinds are weak against others (Warlords to Portals); decks can be mixed, one legendary at most.
    Art: guild tabard symbols for the kinds, spell icons for the cards, or the target pictures of NPCs and enemies (02:02).
  - Prototype: tools/moon_duel (engine.js, cards.js with names, icons, powers and sample hints, page.html, card_sheet.py). 72 cards: Beasts, Wild (common),
    Warlords, Elementals (uncommon), Portals, Undead (rare), Dragons, Demons (epic), Heroes (legendary). A deck = 8 cards, one of each number.
    +2 against the weaker kind, a ring of eight. Balance (equal players, mixed decks): uncommon beats common 74%, rare beats uncommon 59%, epic beats
    rare 54%, epic beats common 95%; a rare deck beats the champion's 69% (Undead beat Dragons).
  - Facts: 443 spell and ability icons in interface.MPQ. The tabard symbols are in texture.MPQ (665 MB, too big to stage; the client can show
    them). Target pictures: benilla's portrait booth has PortraitStandIn(display id), so a face without a unit is possible with client work.
  - Suggested, not decided: the 8 heroes (Durotan, Grom, Orgrim, Uther, Mograine, Lothar, Illidan, Medivh) and their powers, practice cards for missing
    numbers, a clearer hint for prize tickets, build order.
  - darkmoon_cards_concept.png holds the game's icons: only in the outputs, never in the repo.

## 2026-12-27 (02:45) - Darkmoon rewards decided, mount concepts. PICTURES ONLY, nothing built or installed
  - Decided by the user: the 8 heroes (Durotan, Grom, Orgrim, Uther, Alexandros Mograine, Lothar, Illidan, Medivh). A Darkmoon TRINKET for owning ALL 72 cards;
    a Darkmoon MOUNT for winning the championship.
  - Trinket ("I like the card idea"): it draws a random card, the kind decides. Suggested: Beasts wolf form 18%, Wild heal over 10 s 18%, Warlords damage 14%,
    Elementals random spells 14%, Portals small, faster, harder to hit 10%, Undead a helper 10%, Dragons big, health and damage 6%, Demons one big
    hit 6%, Heroes one of the 8 heroes helps 4%. About 15 s, 2 min cooldown, always helpful, never the same card twice in a row, key 3 or 4.
  - Mount, NOT CHOSEN YET: tools/mount_render/render_mounts.py makes both pictures. A = carousel horse: the armoured warhorse (WarHorse.mdx, model 1191) with
    the ZeldaScarletWarHorse texture recoloured (purple and plum stripes, white coat, violet tail) plus a new pole, moon and ribbons. B = the AQ beetle.
  - Facts: the rideable beetle is Creature\RidingSilithid\RidingSilithid.mdx (model 2220, RidingSilithidTankSkinArmored<Colour> + an eye glow). Neither its model nor
    its skins are in any archive we can stage, so they should be in patch.MPQ (1.9 GB, over the 400 MB limit; not checked). Picture B
    uses the plain SilithidTank body with flat colours, not the armoured mount.
  - darkmoon_mounts_concept.png uses the game's texture: only in the outputs, never in the repo.

## 2026-12-27 (02:55) - Championship mount: the user's own idea, a Darkmoon dreadsteed. PICTURE ONLY, nothing built or installed
  - User (02:42): "I was thinking like the warlock epic mount with the darmoon colors also the steps trails ?" This replaces the carousel horse and the beetle.
  - Picture: tools/mount_render/render_dreadsteed.py <run|stand> -> darkmoon_dreadsteed_concept.png (outputs only). Near-black violet horse, purple and plum
    striped blanket with gold trim, gold hooves, spikes and horns, a glowing moon on the brow and on each shoulder, violet and gold fire on
    mane, tail and hooves, and glowing crescent hoofprints that fade gold -> pink -> violet. WAITING FOR HIS OK on the look.
  - Facts: the dreadsteed is Creature\Nightmare\Gorgon101 (model 1951, skin HorseSkinEvilRed), not in any archive we have (probably patch.MPQ, not checked). The
    felsteed Nightmare.m2 (model 215) is in model.MPQ: 948 triangles, 8 flame emitters (four hooves, two eyes, two at the nose), walk, run and jump. The
    picture is drawn on the felsteed; its armour is new, so a build would add the armour to Nightmare.m2 with a new texture.
  - Trail: benilla already draws hoofprints (benilla-app/src/footprints.rs: ink per model from CreatureModelData.FootprintTextureID, 6 s, a mount
    prints its own), but only on snow and sand and unlit. It needs: a moon texture, all ground for this mount, glow and the colour fade.

## 2026-12-27 (03:10) - Darkmoon dreadsteed: LOOK APPROVED ("It's so beautiful you did a wonderful job"). NOT BUILT, nothing installed
  - The approved look is darkmoon_dreadsteed_concept.png (render_dreadsteed.py run, stand). Second picture, with Galahad riding: darkmoon_dreadsteed_galahad.png
    (render_dreadsteed.py ride, sit). Both in the outputs only.
  - The rider: HumanMaleHero.m2 from patch-Z in clip 91 (Mount) at 0.90, on the felsteed's attachment 0 (bone 29): the seat fits. His face, hair and cape textures
    are his own, the steel armour is painted for the picture.
  - Seen in the picture: the mane's fire covers his hands. Suggested, not decided: end the mane's fire a little before the saddle.
  - The cape hangs through the horse in the plain clip; the picture lays it over the horse by hand. Check it in the game.

## 2026-12-27 (12:50) - Moon Battle, a new card game prototype. A PAGE ONLY, nothing built or installed
  - User (12:29): in Moon Duel "the rarity of the deck doesn't do a impact"; "the more rare the card is the more powerful it is". Four ideas were offered (creature battle,
    three roads, moon hands, take the board). His mix (12:37): creature battle stats + take the board + a moon number 1-8, only cards of that number
    or lower can be played. (12:38): "But still add the deck type weaknesses".
  - Page: https://claude.ai/artifact/CwZCfxdpGwjuizuqfPHhKc (slug 60b28897-2f3f-48cb-9d17-f05e8d701a77, version 1798400615-eb5c, private). Source tools/moon_battle:
    engine.js (rules, player), page.html, build.py (takes the cards from ../moon_duel/cards.js), balance.js, page_test.py. Moon Duel's page stays.
  - Rules: 8 cards, one of each number; the moons 1 to 8 rise once each in a random order; both place one card a moon, the starter alternates. A new creature hits every
    enemy beside it, those still standing hit back; at 0 life it changes sides with half its life. No card fits: rest, heal 2. Most creatures wins, then most life.
  - The number is WHEN, the rarity is HOW STRONG (x1, 1.3, 1.6, 2, 2.9; practice 0.8). Weakness: double damage, same ring as Moon Duel.
  - Powers: Beasts hit harder, Wild heals neighbours 2, Warlords +1 hit per friend beside, Elementals no hit back, Portals 2 moons early, Undead gets up once, Dragons
    all 8 squares, Demons hit twice, Heroes any moon and all 8 squares (one shared power for now; each his own later).
  - Measured (careless players, 400 games): one rarity up wins 81-94%, two up about 100%, against its weakness a deck one rarity better wins only 41-57%. Board 4x4 is
    fair for who starts; 3x3 gives the starter 75%. A player rests under once a game.
  - Next: he plays it and says if it is fun. Then the build order as before.

## 2026-12-27 (14:45) - MOON BATTLE IS THE CARD GAME (decided). Window concept made. Nothing built or installed
  - User (14:29) after playing: "i played and i understood it very quickly. its perfect". The rules in tools/moon_battle/engine.js are the ones to build; keep them.
  - Concept: tools/moon_battle/window_concept.py <interface.MPQ> <out.png> -> darkmoon_windows_concept.png (outputs only, it holds the game's icons): the professor's window (tabs
    Collection, My deck, Play; kinds on the left, 8 cards, hint on the right) and the game table, both in the style of the profession windows. The small kind symbol on
    each card is needed to see the weaknesses. WAITING FOR HIS OK.
  - (CORRECTED the same day: the note here that the Faire is rarely open was wrong.) The Faire already keeps the in-game week: ZeldaFaireEventState (ZeldaCommands.cpp),
    Monday to Wednesday building 1, Thursday and Friday building 2, Saturday and Sunday open, always in Elwynn, never in Mulgore. The dates in game_event are not used.
  - The eight players have a spawn at both Faires: Sayge 14822, Silas Darkmoon 14823, Burth 14827, Yebb Neblegear 14829, Kerri Hicks 14832, Rinling 14841, Thaddeus Paleo 14847, Flik 14860.

## 2026-12-27 (15:20) - DARKMOON CARDS, STEP 1 BUILT: the professor, the collection, the deck, Moon Battle and the common cards. INSTALL: see the next entry
  - User (14:39): the Faire is open every in-game weekend; the championship only at the Faire; the professor always at the same spot, walking about the building site
    during the week; card players out in the world to find, beat and win cards from. (His plan went straight on, so the windows of the concept were taken as approved.)
  - Server: src/game/Chat/ZeldaCards.cpp (in the patch): Paleo (14847) opens the window instead of gossip and takes old Darkmoon cards from the bags into the collection
    (Beasts, Warlords, Elementals and Portals map one to one); "Let's play Moon Battle." in the gossip of Flik (foe 1), Kerri Hicks (2), Rinling (3); ZeldaCardDrop on a kill
    (conf Zelda.CardChance 10, Zelda.Cards 1). Character tables zelda_card, zelda_card_deck, zelda_card_win, made at start. ".zcard test" lends every card until ".zcard test off" or
    the server stops (nothing of it is kept).
  - Addon ZeldaHUD: carddata.lua (written by content/build_cards.py), cardgame.lua (the rules, the same numbers as engine.js, checked), cards.lua (windows), media/card_*.tga (own drawings).
    The game is played in the addon; the server only counts wins. A practice game with the professor any day (foe 9).
  - World: 095_darkmoon_cards.sql: zelda_card_drop (379 enemies, 16 common cards), the 32 old cards and 4 decks out of the auction house and every drop, trinket quests 7907, 7927, 7928, 7929 gone
    from the professor, his weekday walk (creature 9104101, event -4; the weekend one is 144016, event 4).
  - Tests off-game: tools/auction_render/shot_window.py ... steps_cards.txt cards (the tool now draws alpha and our own tga).
  - Still to build: uncommon cards at vendors, hidden chests (rare), card masters out in the world (epic), the championship and its mount, the hero chains, the trinket.

## 2026-12-27 (15:10) - DARKMOON CARDS, STEP 1 INSTALLED (server and game closed; checked by reading the files back). NOT YET PLAYED BY THE USER
  - mangosd.exe 7a351a46 (backup mangosd.before-cards.exe c00fbaa0); zelda-sql\095_darkmoon_cards.sql 8f15f620 (new); ZeldaHUD: carddata.lua 4347b926, cardgame.lua 92eb6d56, cards.lua
    3626d421, ZeldaHUD.toc fccd2ce7 (backup .before-cards 15d8e64b), media\card_*.tga (14 new). Client, patch-Z and mangosd.conf not changed.
  - This start is also the first one with profession stages 2 and 3 (installed 01:10): their test list is still open.
  - Not tried in the running server: the professor's walk (points measured from the building events, height 59.0), the weekday/weekend swap, the drops.

## 2026-12-27 (16:05) - Darkmoon cards, two fixes after his first test. INSTALLED (server and game closed, files read back)
  - User (15:43): no victory sound for taking a card, only for winning the game; ".zcard test" did nothing. He did not say anything about the rest of step 1.
  - Sound: igQuestListComplete is the same file as QUESTCOMPLETED (iQuestComplete.wav); taking a card is PutDownWoodLarge now.
  - Test: the command answered only in hidden lines and left the deck as it was, so nothing was to be seen (the likely reason; his Server.log had no error). Now it says so on the screen, lends a strong
    deck (87878978) and there is a button in My deck, "Test: borrow every card" / "Give the cards back". New hidden line ZCARD:T:<1 or 0>.
  - mangosd.exe ec3e0ddd (backup mangosd.before-borrow.exe 7a351a46), ZeldaHUD\cards.lua e996c912 (backup cards.lua.before-borrow 3626d421).
  - His Server.log of 15:31: 379 enemies carry a card, the auction house sells 881 things (32 old cards fewer), no error about the cards.
  - Asked, not answered yet: 16 card players in the world, one for each Dragon and Demon card, or fewer with more cards each.

## 2026-12-27 (16:15) - Darkmoon cards: tested by the user, "looks good". One word changed
  - User (16:09): no third person on the tabs: "Shop", not "His shop". STANDING for tabs and buttons in the addon windows: plain words, no his/her.
  - ZeldaHUD\cards.lua 1e3dde04 (backup cards.lua.before-shoptab e996c912); only the addon, no server build needed. The release zip has it from the next build on.

## 2026-12-27 (16:35) - Darkmoon cards step 2, PLAN AND PICTURE ONLY. Nothing built or installed
  - User (16:14): yes to 16 card players in the world, "but the players make them with a table and two chairs across and the player is seated on one side".
  - content/card_players.json: the 16 (card, name, looks, zone, spot, a point nearby, the professor's hint). WAITING FOR HIS OK. The points are only the middle of the creatures or things the
    place is about (from the world database); Shatter Scar Vale's is a guess. The exact spots must be planned on the walkable floor (tools/plan_goblin_camps.py shows how; the world's mmap tiles must be staged first).
  - Picture: tools/card_table_render/render_table.py -> darkmoon_card_player_table.png (outputs only). Game's own pieces: InnTableTiny (display 581) at 0.84, GeneralMedChair01 (91) at 0.86 1.17 yd from the middle,
    raised 0.10, Candle01 (100) at 0.5, a Darkmoon banner (6091). The player in clip 103 = stand state 5 (sit on a medium chair), 0.16 yd behind the chair's point. The other chair stays free; a chair
    gameobject (type 7) lets the hero sit: to try in benilla.
  - Rules agreed: a card on the first win only, afterwards for fun; the higher the number, the better the player; lose and try again at once; the professor hints, never the exact place.
  - With it: the uncommon cards at vendors, once each.

## 2026-12-27 (16:55) - Darkmoon cards step 2: 16 card players and 16 vendor cards. INSTALLED (server and game closed, files read back)
  - User (16:14, 16:20): players at a table with two chairs, the player seated on one side; "also remove all enemies that are too close so i don't get attacked while playing cards".
  - Players: content/card_players.json (who, zone, point, hint, deck, how far he thinks, looks), content/card_tables.json (the planned spot of each table and the enemies to take out).
    tools/plan_card_tables.py <mmaps> <vmaps> <FactionTemplate.dbc> <socket> <db> [picture] plans them: level walkable floor, no water, no trees or small things in the way, no hostile enemy within 36 yards (wandering and
    patrols counted), never a named or rare enemy taken out nor the last few of a kind. tools/vmap_things.py lists what stands near a point (it showed that the Dalaran dome reaches 170 yards, so Crale sits outside it).
    Plan it on a database WITHOUT 036 applied (put the record back first), or the enemies already out are missed.
  - content/build_card_players.py <socket> <db> writes zelda-sql/036_card_players.sql, addon cardplayers.lua, and the record tools/removed/card_table_enemies.sql.
    21 enemies out: Red Whelp 1, Scorched Guardian 2, Cobalt Wyrmkin 2, Firegut Brute 1, Drywallow Daggermaw 2, Skeletal Warder 2, Skeletal Raider 1, Plague Spreader 2, Lesser Infernal 1, Mage Hunter 1, Elder Gray Bear 1,
    Manahound 1, Felguard Elite 1, Searing Infernal 2, Felguard 1. To bring them back: run the record and take the two DELETE lines out of 036.
  - Pieces: creatures 190711-190726 (190700 + foe; foes 11-18 dragons 1-8, 19-26 demons 1-8), stand state 5, guids 9105001+; gameobjects 191540 table (581, 0.84), 191541 chair (91, size 1, type 7: can be sat on),
    191542 candle, 191543 banner (6091, 0.5), 191544 a map as the board (222, 0.72), guids 9105001+. Chairs have full size and stand on the floor: that is what the game's own sitting is made for (render checked).
  - Server: ZeldaCards.cpp reads world table zelda_card_player (entry, foe, card). Talking to a player opens the game at once. Any win while the card is missing gives it; with borrowed test cards no card is given.
  - Vendors: content/card_shops.json; items 191600 + card number (191617-191632), 1 to 20 gold. Buying puts the card in the collection (Player::BuyItemFromVendor), nothing reaches the bags; an owned card is not listed.
  - Professor's window: hints for all four kinds; Play page counts the players beaten; on the table "If you win" names the card.
  - Balance (tools/moon_battle/players.lua, a fair bot): a pure uncommon deck wins 61% against number 1, 27-32% against number 3, 5-15% against number 5; a pure epic deck wins 40-52% against number 8.
  - mangosd.exe 85e52deb (backup mangosd.before-step2cards.exe ec3e0ddd); zelda-sql\036_card_players.sql b2274fd3 (new); ZeldaHUD\cards.lua 3acbf82c, carddata.lua 446bd998, ZeldaHUD.toc 6900a90d (backups .before-step2cards),
    cardplayers.lua ec4b7bbf (new).
  - NOT SEEN IN THE GAME YET: the seated pose of gnomes and dwarves, sitting on the free chair, the banner's size, the tables on uneven ground, the vendor's list after buying.

## 2026-12-29 (14:20) - Card players not on their chairs: FIXED AND INSTALLED (server closed, only one SQL file)
  - User (14:06, 14:14, with a picture of Nib): "love all the sounds"; "the players npcs are not seated on the chair". Galahad sits well on the free chair.
  - Cause: Nib WAS in the sitting pose, 0.6 yards below his chair. The path files (data/mmaps) the tables were planned on are up to 0.66 yards too high; the client sets people on the real floor, furniture stays where
    it is put. All 16 tables were too high (0.02 to 0.66).
  - tools/true_floor.py: the real floor's height from the terrain (data/maps) and the collision models (data/vmaps). Checked: Acolyte Porena 53.55 = 53.55, Nib's floor 53.55 (was planned 54.15).
    RULE: whatever is planned on the path files gets its height from true_floor.py. Run it after plan_card_tables.py (it rewrites content/card_tables.json; 'planned' keeps the old height).
  - Gnomes and the orc sit 0.1 further back on the chair. The banner has its own height.
  - zelda-sql\036_card_players.sql 71426d73 (backup server\036_card_players.sql.before-floor b2274fd3). mangosd.exe 85e52deb unchanged.

## 2026-12-29 (14:45) - Darkmoon cards step 3, PLAN AND PICTURE ONLY. Nothing built or installed
  - User (14:20): "perfect what is next?"; (14:24) happy with the chest plan, "continue both sets", and the legendary cards in end-game dungeons instead of long quest chains ("a chain quest can be long, what do you think?").
  - Chest plan APPROVED: 16 chests, one card each, opened once; Portals 1-8 out in the world, Undead 1-8 in dungeons off the normal path; low numbers easier; the professor hints, never the exact place; no map marks;
    a soft chime and a small purple glow when very close. Do NOT tell the user the places.
  - Chest look: tools/chest_render/render_chest.py (the game's TreasureChest01 shape and opening, purple and gold, moon on the lid). WAITING FOR HIS OK.
  - Legendary, suggested to him: after a dungeon's last boss the hero's spirit appears, a fight with him, the first win gives the card. Lothar Lower Blackrock Spire, Orgrim Upper Blackrock Spire, Uther Stratholme (Scarlet side),
    Mograine Stratholme (undead side), Medivh Scholomance, Illidan Dire Maul West, Grom Dire Maul East, Durotan Dire Maul North. WAITING FOR HIS OK.

## 2026-12-29 (15:08) - Darkmoon cards step 3: 16 hidden chests. INSTALLED (server and game closed, files read back)
  - User (14:36): the chest look and the places of the 8 heroes APPROVED (see the list above); "save the chest model since we might use it for something else like boss keys or items when defeating the middle boss
    like in Zelda". Saved in Claude outputs\models\darkmoon_chest (FBX, OBJ, m2, blp, png). Made by content/build_darkmoon_chest.py <out folder> [look]; LOOKS holds the colours, so a boss-key chest is one new look.
  - SECRET FROM THE USER: the 16 places. They are in content/card_chest_places.json (plan: content/card_chests.json). Never write them in a reply or in the checklist.
  - tools/plan_card_chests.py <mmaps> <vmaps> <socket> <db> [picture] plans them; tools/chest_views.py <server data> <out.png> draws each place cut from above and from the side; heights from tools/true_floor.py.
  - content/build_card_chests.py writes zelda-sql/037_card_chests.sql and holds the hints (content/build_cards.py reads them); "build_card_chests.py dbc <in> <out>" adds display 7902 (the chest) to GameObjectDisplayInfo.dbc.
    The same file must be in patch-V.MPQ (client) and server\data\dbc (server). Gameobjects 191633-191648 (191600 + card number, type 10, size 0.8), glow 191649 (display 363, 0.6), guids 9106001+.
  - Server (ZeldaCards.cpp): within 13 yards of a chest whose card is missing: the bell (sound 6555) once and a purple glow, for this player only; away past 24 yards it stops. Using the chest (hook in SpellHandler.cpp
    before obj->Use) opens the lid, 0.9 s later the card. A chest whose card is owned stays open. No map marks.
  - mangosd.exe 9560921d (backup mangosd.before-chests.exe 85e52deb); zelda-sql\037_card_chests.sql a6664205 (new); server\data\dbc\GameObjectDisplayInfo.dbc d7c9f585 (backup server\GameObjectDisplayInfo.dbc.before-chests);
    patch-V.MPQ 0830066a (backup .before-chests 2d56bb82; 67 files unchanged plus the chest's 2, only the display list changed); ZeldaHUD\cards.lua 78f5d1e8, carddata.lua 8e378c3c (backups .before-chests).
  - Checked: the client's own model reader opens the chest and its lid movement; the hints fit in the window. NOT SEEN IN THE GAME YET: the chest itself, the bell, the glow, the opening, the card.
  - The PC's C: drive is short of space (the Linux shell on the PC cannot start); installs go by file copy.
  - NEXT: championship at the Faire with the dreadsteed mount, then the 8 hero fights, then the trinket.

## 2026-12-31 (21:00) - Clean-up program for old files. ON THE PC, the user runs it himself
  - User (20:37): "delete the files that we don't need in the game". The Linux shell on the PC cannot start (disk too full), so nothing could be deleted from here.
  - tools/cleanup/CLEAN-OLD-FILES.bat -> E:\wow\New folder\CLEAN-OLD-FILES.bat. Counts first, deletes only after he types YES, asks separately for SoloCraft.rar (5.3 GB, the first download). About 15 GB.
    Deletes: old benilla.before-*, mangosd.before-*.exe, patch-Z/V/N backups, _download\srv* servers, ZeldaWoW.zip*, ZeldaWoW\_update, empty bot_test_results logs, and UPDATE.bat / INSTALL-HEAVY-BLOWS.bat (they would copy an
    October or December server over the new one).
    Keeps the newest: benilla before-reach, before-beasts; mangosd before-chests, before-step2cards, before-borrow; patch-Z before-professions, before-curve; patch-V before-chests, before-bridge; patch-N before-browtwirl.
    New backups with other names would be deleted by a later run: change the keep lists in :all first.
  - tools/cleanup/test_cleanup.py: passed on a real Windows machine (a throw-away branch and workflow on GitHub); run it again after any change.
  - Seen in his log of 2026-12-31 20:10: the 16 hidden chests are loaded, no database errors from them. zelda-sql\100_scarlet_tabard.sql (2026-12-30) is NOT from here; leave it.

## 2026-12-31 (21:13) - Hidden chests: glow and places FIXED AND INSTALLED (one SQL file). Card that flies up: PICTURE ONLY, waiting for his OK
  - User (20:55): hears the bell, sees no purple glow; "cant see the card animation when opening the chest". Asked: the lid swings, the card window and sound come. He wants the card to fly up out of the chest as well.
    Blink and Grave Hand are in his collection (read from his database files).
  - Glow: AuraPurpleShort at 0.6 was smaller than the chest (0.5 yd wide, 0.9 tall), so it was inside it. Now display 4471 (AuraPurple) at 1.1: 1 yd round the chest, 3.4 tall.
  - Places: plan_card_chests.py counted its own chests in the database as obstacles, so the last run before the install moved 6 of them (Thunder Bluff, Twisting Nether, Ghoul, Banshee, Abomination, Black Plague) to spots
    nobody had looked at. Put back to the checked ones; the planner now leaves 191601-191672 out; all 16 are 'fixed' in card_chests.json. Checked again with chest_views.py.
  - zelda-sql\037_card_chests.sql fc3f88c6 (backup server\037_card_chests.sql.before-glow a6664205).
  - Card: content/build_card_faces.py <out> [card numbers] draws the 72 cards and the back as the window shows them; tools/chest_render/render_card_rise.py draws the concept. After his OK: one small model per card that rises,
    turns and stands above the chest, then the card window.

## 2026-12-31 (21:43) - The card flies up out of a hidden chest. INSTALLED (server and game closed, files read back)
  - User (21:19): "its fine like that" to the picture. The lid swings, after 0.35 s the card comes up turning with sparkles, stands over the chest with its face to the hero, the card window comes at 2.7 s, the card shrinks away at 5.2 s.
    Window and sound as before. The card is saved the moment the chest is used.
  - content/build_card_faces.py <faces> then content/build_card_models.py <faces> <out> [kinds]: one model per card written from nothing (format 256, 1.0 yd high, 26 sparkles on their own bones, one sequence of 5.6 s played once),
    plus DarkmoonCardBack.blp. Made for portals, undead and heroes (33-48, 65-72); other kinds: give their numbers and add them to CARDS in build_card_chests.py. Check with tools/chest_render/render_card_model.py (it showed a
    mirrored card the first time).
  - Displays 7910 + card number (7943-7958, 7975-7982) in GameObjectDisplayInfo.dbc, in patch-V.MPQ and server\data\dbc. Gameobject 191650 (type 5) takes the look of its card. CardFlies() in ZeldaCards.cpp can be used for the heroes.
  - A glow left behind when the hero goes away by a teleport now goes by itself after 5 minutes.
  - mangosd.exe 96878f9e (backup mangosd.before-cardfly.exe 9560921d); zelda-sql\037_card_chests.sql 103d04ad (backup server\...before-cardfly fc3f88c6); GameObjectDisplayInfo.dbc ad6b6769 (backup d7c9f585);
    patch-V.MPQ de9154b7, 118 files (backup .before-cardfly 0830066a).
  - CLEAN-OLD-FILES.bat keeps the .before-cardfly backups too.
  - NOT SEEN IN THE GAME YET: the card in the air, the new glow.

## 2026-12-31 (22:05) - Blink taken out of Galahad's collection, so he can test the mage tower chest again. INSTALLED (server closed)
  - User (22:04): "remove it in my collection so i can collect again". zelda-sql\038_card_again.sql (only on his PC; copy in tools/removed/card_again_blink.sql), applied once at the next start.
  - At the next install: take that file away, so that it can never run a second time.

## 2026-12-31 (22:14) - Hidden chests, new glow and flying card: TESTED BY THE USER, "its perfect" (22:13)
  - His log of 22:07: 037 and 038 applied with 0 failed, 16 chests hidden, no errors. Card step 3 is done.
  - zelda-sql\038_card_again.sql on his PC now holds nothing but "DO 0" (never a SELECT in these files: its unread answer would block the next command) (it cannot be deleted from here), so Blink cannot be taken out twice.
  - NEXT: the championship; the plan was told to him and waits for his OK (three games in a row at the Faire on a Saturday or Sunday, the last one against Silas Darkmoon, prize the approved dreadsteed).

## 2026-12-31 (22:23) - Championship: 8 players. PLAN ONLY, nothing built
  - User (22:19): "8 in total each one of them will be hard but it gets harder everyone each of the players will have one legendary card". One hero card each: Flik Durotan, Kerri Hicks Grom, Burth Orgrim, Selina Dourman Uther,
    Rinling Mograine, Sayge Lothar, Chronos Illidan, Silas Darkmoon Medivh. All stand at the Faire already.
  - Decks and heads: solo-wow/tools/moon_battle/champions.lua, which also measures how often a fair player wins with each kind of deck.
  - Asked him what happens after a lost game.

## 2026-12-31 (22:38) - Darkmoon dreadsteed: MODEL BUILT, picture shown, waiting for his OK. NOT INSTALLED
  - Championship decided: the 8 players and their hero cards are "perfect"; a lost game means "start again from player 1" (his choice, the hardest one); the horse first, then the games.
    Measured with a fair player: with epic cards and a hero all 8 in a row is about 1 in 10 tries, with epic cards alone about 1 in 100. Told him; if it is too hard, let him keep the players he beat.
  - content/build_dreadsteed.py <out>: the felsteed Nightmare.m2 with its bones and movements; body split in sixteen with the armour pushed out (paint code taken from tools/mount_render/render_dreadsteed.py), own skin 1024, horns,
    spikes, three moons, mane and tail as sheets with a flowing picture (texture animation) and 25 emitters. Names: Creature\DarkmoonSteed\DarkmoonSteed*.
  - The moon hoofprints need NO client change: four burst emitters (flags 0x8000 one burst per gate, 0x1000 flat on the ground) on the still bone 2, opened by a gate at each hoof's step in the walk and the run.
  - tools/mount_render/render_steed_model.py <out> <run|stand> <png> [samples] [scale] [light|dark] [low] reads it all back from the file; "low" = his effects setting (spellEffectLevel 0, a third of the particles).
  - Still to do for it: display and model rows, the mount item and spell, the sounds, the saddle check with Galahad in the game.

## 2026-12-31 (22:54) - Darkmoon dreadsteed IN THE GAME FOR A TEST (server and game closed, files read back)
  - User (22:50): "let me test it so give it on my bag and after the test just remove it".
  - Spell 40076 (build_mastery.py STEED_SPELL, 200%, visual 656, icon 1715), ridden creature 190730, reins 191700, display 17570, model row 2410. "build_dreadsteed.py files <CreatureModelData.dbc> <CreatureDisplayInfo.dbc> <out>"
    writes both tables and zelda-sql/094_darkmoon_steed.sql (named 09* so that it runs again when 025 or 006 changed). Its spur and call sounds are the felsteed's.
  - mangosd.conf Zelda.Gifts got "Galahad:191700:test1": the reins come into his bag at the next login, once.
    AFTER THE TEST: add "Zelda.TakeBack = \"Galahad:9372 Galahad:191700\"" (the code's own default is Galahad:9372, keep it) and take the gift out of Zelda.Gifts. TakeBack works once per item; the championship gives the real one later.
  - patch-Z.MPQ 3f8f4813, 315 files (backup .before-steed 6b68632d); 006_mastery.sql 896c6f3a (f751df21); 094_darkmoon_steed.sql 6287ccac (new); server dbc CreatureDisplayInfo c827d09b (aa6786a6), CreatureModelData 1e4b6f9f
    (86efa8ee); mangosd.conf 9fc3eaea (21aa6421). Backups of the server's files: AzerothSolo\server\*.before-steed. mangosd.exe and benilla.exe unchanged.
  - Checked with the game's own readers: the emitters, and that the hoofprints' gate opens only in the walk and the run. NOT SEEN IN THE GAME YET: the seat, the cape over the horse, the fire's size, the prints on slopes
    (they lie flat and turn with the horse, by the engine's rule).

## 2027-01-01 (20:41) - Darkmoon dreadsteed: his test, three fixes BUILT, picture shown, waiting for his OK. NOT INSTALLED
  - User (20:33): "the fire coming out of the eyes are moving backwards when moving forward and moving backwards. the tail looks very off make it like the moon tale shape also the fire on the back of the horse neck is
    overtaking my charator view". Seat, hoofprints, spur: nothing said against them.
  - Eyes: flags 0x4011 moved the licks twice (with the model AND by the follow share); now 0x11. Never put 0x4000 together with 0x10.
  - Tail: a solid crescent moon (own texture DarkmoonSteedTail.blp, fourth part of the model), upper end in the croup, all on the tail root's weights so it keeps its shape, short flames on the outer edge.
  - Mane: sheets half as high, four small emitters instead of five tall ones. Flame sheets: v kept inside .035-.985, or the picture wraps and draws a thin line at the tips.
  - render_steed_model.py: new views "behind" (the player's camera, with Galahad) and "sit".
  - To install after his OK: patch-Z with the new DarkmoonSteed.m2/.blp files only. The reins stay in his bag for the second test.

## 2027-01-01 (21:42) - Dreadsteed with the moon tail INSTALLED for his second test (user: "install"; server and game closed, files read back)
  - Only patch-Z.MPQ changed: 696f3053, 316 files (backup .before-moontail 3f8f4813): new DarkmoonSteed.m2, new DarkmoonSteedTail.blp. The reins stay in his bag.
  - AFTER THE TEST: take the reins back as written in the entry of 2026-12-31 (Zelda.TakeBack and Zelda.Gifts in mangosd.conf), then build the 8 championship games.

## 2027-01-01 (22:54) - Dreadsteed FINISHED: "everything is perfect just remove the glow on the tail and that will be it" (22:43). INSTALLED (closed, files read back)
  - The soft glow emitter on the tail is gone (24 emitters). patch-Z.MPQ 87d032af, 316 files, only DarkmoonSteed.m2 changed (backup .before-noglow 696f3053).
  - Reins: mangosd.conf 5cdef9c7 (backup .before-takeback 9fc3eaea): the test gift is out of Zelda.Gifts, Zelda.TakeBack = "Galahad:9372 Galahad:191700" takes them at his next login, once.
    The championship must give item 191700 itself (StoreNewItem), not through Zelda.Gifts; TakeBack will not take it a second time.
  - NEXT: the 8 championship games (players and decks in tools/moon_battle/champions.lua, a lost game starts again from player 1, prize 191700).

## 2027-01-01 (23:35) - Moon Battle CHAMPIONSHIP INSTALLED (server and game closed, files read back)
  - User (23:30), after the picture of the page: "add it to the test list, what is next?".
  - Server: ZeldaCards.cpp. New table zelda_card_champion (classiccharacters: place, lost_day, lost_to, times, horse). Foes 31-38. Hidden line H, commands ".zcard champ" (enter) and ".zcard party" (fireworks; also gives
    the horse when it waits). To enter: a win against foes 1, 2 and 3, the Faire open, no lost game on this in-game day, 1 gold (20 once the horse is won). A lost game: place 0, lost_day. An even game is played again.
  - The prize: horse 2 = won and waiting, 1 = given. Closing the winner's page starts the fireworks; Silas (14823) runs to the hero and gives item 191700 after 8 seconds (bags full: mail). If that never happened, the professor
    starts it at the next talk. Fireworks are the "Firework, Show" objects with custom animation 0 (sound 8569); crowd 8571 and 8572. NOT SEEN IN THE GAME YET: the fireworks, Silas running, the crowd.
  - Borrowed cards: a trial (state.trial), free, any day, nothing kept, no horse.
  - Addon: cards.lua has the Championship page, cardchampions.lua is new (players, decks, words; tools/moon_battle/champions.lua reads it). Closed in the middle: the game waits (kept) until the client is restarted.
    media/card_steed.tga (tools/mount_render/prize_picture.py) is on the PC only, it is in .gitignore.
  - Selina's deck changed to 66796768 / careless 0.9: she was easier than Burth. tools/moon_battle/test_championship.lua plays whole championships through the real window code.
  - mangosd.exe 168586d3 (backup mangosd.before-champion.exe 96878f9e); cards.lua 334570d8, cardchampions.lua 3d2f0854, ZeldaHUD.toc 3417f23a, card_steed.tga 6d50486e (old ones in Claude outputs\backups\ZeldaHUD-before-champion).
  - NEXT: the 8 hero fights in the end-game dungeons (places approved), then the trinket for all 72 cards.

## 2027-01-01 (23:55) - The 8 heroes as GHOSTS: picture shown, waiting for his OK. NOTHING BUILT OR INSTALLED
  - User (23:35): "continue but make them into ghost". tools/ghost_render/render_ghost.py (one cut-out each) and ghost_sheet.py (the sheet, sent as hero_ghosts.png, never in the repo).
  - Plain game bodies with ordinary game armour and weapons (names in the W table), see-through pale blue, own light on the weapon and the eyes, mist at the feet. Nobody's own look is copied. Armour pictures are missing here
    (texture.MPQ is too big to fetch), so bodies look smooth and the boots look like feet; the game has the real ones.
  - Moves for each were proposed in the same message; the first two to build: Grom and Uther.

## 2027-01-02 (00:20) - HERO GHOSTS: Grom and Uther INSTALLED for his test (server and game closed, files read back). NOT SEEN IN THE GAME YET
  - User (23:49), after the picture and the moves: "looks good continue".
  - Server: AI/ScriptDevAI/scripts/world/zelda_ghosts.cpp (who, words, moves, the ring, when they rise). The last boss dead (spawn 11492 Alzzin on 429, 10812 Dathrohan on 329; his respawn time counts, so also after coming
    back), the hero within 70 yd and out of combat, 5 s later the ghost rises on the boss's spot. Gossip starts the fight (faction 35 -> 14). He never dies: at 1 health he bows, the card flies (ZeldaCardFromGhost), he fades;
    that copy of the dungeon is done. Lost: he goes home and waits. Zelda.HeroGhosts 0 turns it off.
  - Entries 191010 + hero number (1 Durotan, 2 Grom, 3 Orgrim, 4 Uther, 5 Mograine, 6 Lothar, 7 Illidan, 8 Medivh); cards 64 + number; ring 191020; ThreatOf makes 191011-191018 bosses everywhere, so strings, heavy blow and
    winded come by themselves. ZeldaBossHold keeps strings and footwork off during his own moves; ZeldaBossFree says when one may start; ZeldaGhostHit is a told blow for a part of the heavy blow.
  - A ring = an invisible creature casting the stomp 40059, which Benilla draws already (radius: its combat reach + 6). No client change.
  - Spells 40077-40082, SpellVisuals 7908-7911, SpellVisualKits 5401 (one whirl turn, pushed every 0.25 s: Benilla's aura state kits never pose a body) and 5402 (the ghost look, 65% solid).
  - WATCH OUT: CreatureDisplayInfoExtra.dbc and SpellVisualKit.dbc in dbc.MPQ are OLD. The real ones are in patch.MPQ; the server's data/dbc has them. patch-Z now carries both, whole. rebuild_spells_local.py takes the
    server's SpellVisualKit.dbc as its third argument when patch-Z has none.
  - Looks 17573 / 17575 (Extra 12032 / 12034), build_ghosts.py. Axe item 191018. Professor's hints for the heroes in build_cards.py and carddata.lua.
  - TEST, take out after it: ".zghost grom|uther|off" (Chat.h, Chat.cpp, zelda_ghosts.cpp HandleZeldaGhostCommand, m_test).
  - mangosd.exe b7cad64d, patch-Z.MPQ 90323b99 (318 files), 006 6f4c8c11, 039 3270479e (new), CreatureDisplayInfo.dbc 7d256083, CreatureDisplayInfoExtra.dbc 93e4f020 (server too), carddata.lua b80151f9. Backups *.before-ghosts
    (the server's tables and 006 in AzerothSolo\server\, carddata.lua in Claude outputs\backups\ZeldaHUD-before-ghosts).
  - NEXT after his test: the other six (Lothar, Orgrim, Mograine, Medivh, Illidan, Durotan; moves in the message of 2027-01-01 23:55), then the trinket.

## 2027-01-02 (01:07) - Hero ghosts: bow and leap FIXED AND INSTALLED (server and game closed, files read back). Waiting for his second test
  - User (00:34): "looks nice". (00:38): "i beat both but none of them bow to me also [Grom] did not jump but he did whirl".
  - Bow, two causes: (1) ZeldaStaggerHit makes a blow bigger AFTER the AI's DamageTaken, so a staggered ghost really died (no bow, and in the real dungeon no card). Now SetDeathPrevention: the core itself stops at 1 health,
    and UpdateAI sees it. Do the same for every enemy that must not die. (2) Benilla leaves SMSG_EMOTE out while a unit is engaged, so poses go as SpellVisualKits: 5403 bow, 5404 battle roar.
  - Leap: from melee range he only hopped on the spot, and Benilla pitches a body along a flying path. Now he springs back up to 12 yd (needs 6), roars, the ring comes, and he lands on it in 0.8 s, 5 yd high.
    Client: Flying + the footwork bit 0x800 + facing a target = MonsterMoveFacing::Leap: upright, eyes on the hero, jump clip (monster_move.rs, spline.rs `leap`, select.rs unify).
  - Server.log tells it now: "Zelda ghosts:" leaps, no room, the prayer broken or not, beaten by. (Server.log is new at every server start, so read it before the next one.)
  - mangosd.exe 02d785ba, benilla.exe 8ef325b5 (both backups .before-heroleap: b7cad64d, f88bcd13), patch-Z.MPQ 1e469460 (backup .before-leap 90323b99). .before-leap.exe files are older ones of the jump attack.
  - Uther's numbers from his first test: swings 12% at 4,025 armor, 7% at 6,449 with a shield; heavy blow 58% / 46%; taken 5.7% a second, then 2.9%. Left as they are.
