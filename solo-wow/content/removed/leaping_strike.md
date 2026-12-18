# Removed: Leaping Strike (Berserker Stance's charged attack) - 2026-12-17

Replaced by Earthbreaker at the user's request (Kneel Smash + Ouro mound, Berserk Fury crit damage buff).
Kept here so it can come back.

- Spell 40008 'Leaping Strike' (build_mastery.py, clone of 2816): "Leaps forward, striking every enemy in front of
  you for your attack power." The id now carries Earthbreaker's damage.
- Server (ZeldaCommands.cpp, ZeldaLeapingStrike, before commit of 2026-12-17): every enemy within the two-hander's
  slash range + combat reach and inside its slash arc took attack power x1 (CastCustomSpell 40008, triggered,
  ignore costs); 50 rage; shared charged-attack cooldown. If any hit landed: Berserker's Fury 40026 (+5% attack
  power and spell power a stack, up to 10, 20 s; each critical strike heals 1% max health a stack, ZeldaCritHeal).
- Client: ZeldaSwingAnim(4, LEAP_SECONDS) played Special2H (58) itself (zelda_swing.rs, step >= 4 -> anim 58);
  the addon sent ".zspin 1".
- Berserker's Fury 40026 is still defined in 006_mastery.sql and its hooks (ZeldaBerserkerFuryPercent,
  ZeldaCritHeal) still read it; nothing gives it now.
