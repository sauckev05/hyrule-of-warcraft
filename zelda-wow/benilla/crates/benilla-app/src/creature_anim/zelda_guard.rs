//! Zelda of Warcraft: an enemy held still by one of the server's stun auras shows a pose of its own,
//! held as a [`CastHold`] while the aura is on the unit:
//! - guarding - a normal enemy's [`ENEMY_GUARD`] (4 s, Shield Wall's look) or an elite's or boss's
//!   [`COUNTER_GUARD`] (2 s, Recklessness' glow): a character body's one-handed parry at its peak,
//!   any other body its flinch (CombatWound) at the brace (approved render
//!   `solo-wow/tools/key2_render/render_enemy_guard.py`);
//! - staggered - [`STAGGER_DOWN`], the stagger broken (step 5): a character body down on one knee
//!   (SpellKneelLoop), any other body its death fall held part-way;
//! - a short stagger - [`HEAVY_STAGGER`] (guard broken, shield block, Flurry hold): its big flinch
//!   (CombatCritical) held as a reel (approved render `solo-wow/tools/stagger_render/render_stagger.py`);
//! - winded - [`BOSS_WINDED`], a boss after its attack string (step 7): a character body bent over, panting
//!   (EmoteBow held halfway), any other body its flinch held a little past the brace (render
//!   `solo-wow/tools/step7_render/render_step7.py`).
//!
//! The order when several are on: staggered, guarding, the short stagger. Also here, [`reeling`]: a
//! dungeon boss past half its stagger meter ([`STAGGER_REELING`]) flinches with CombatCritical at every
//! hit. The yellow circling stars over a staggered enemy are `quest_markers`' stagger mark.

use std::collections::HashMap;

use bevy::prelude::*;

use super::CastHold;
use crate::net::ObjectStore;

/// The server's normal-enemy guard (ZeldaCommands.cpp ENEMY_GUARD).
pub(crate) const ENEMY_GUARD: u32 = 40066;
/// The server's elite and boss counter guard (ZeldaCommands.cpp COUNTER_GUARD).
pub(crate) const COUNTER_GUARD: u32 = 40067;
/// The stagger broken: down for a few seconds (ZeldaCommands.cpp STAGGER_DOWN).
pub(crate) const STAGGER_DOWN: u32 = 40069;
/// A dungeon boss past half its stagger meter (ZeldaCommands.cpp STAGGER_REELING, a dummy aura).
pub(crate) const STAGGER_REELING: u32 = 40070;
/// The short stagger, Charge Stun (ZeldaCommands.cpp HEAVY_STAGGER).
pub(crate) const HEAVY_STAGGER: u32 = 7922;
/// A boss winded after its attack string (ZeldaCommands.cpp BOSS_WINDED, step 7).
pub(crate) const BOSS_WINDED: u32 = 40073;

const DEATH: u16 = 1;
const COMBAT_CRITICAL: u16 = 10;
const SPELL_KNEEL_LOOP: u16 = 141;
/// A character body's kneel, a little way into the loop (0.2 s of 1.63).
const KNEEL_POSE: f32 = 0.12;
/// The death fall held part-way; the golem's own further, where it hunches.
const DOWN_POSE: f32 = 0.3;
const GOLEM_DOWN_POSE: f32 = 0.45;
/// The reel: the big flinch at its furthest back.
const REEL_POSE: f32 = 0.3;
const EMOTE_BOW: u16 = 66;
/// Bent over, hands toward the knees: EmoteBow a little past halfway.
const WINDED_POSE: f32 = 0.55;
/// Any other body winded: its flinch a little past the brace.
const WINDED_FLINCH_POSE: f32 = 0.4;

/// The poses a unit can be held in, in the order they win.
#[derive(Clone, Copy, PartialEq, Eq, Hash, Debug)]
pub(super) enum Hold {
    Down,
    Guard,
    Reel,
    Winded,
}

/// Whether a unit wears [`STAGGER_REELING`]: its wound flinch is CombatCritical.
pub(crate) fn reeling(store: &ObjectStore) -> bool {
    store.0.unit_auras().any(|a| a.spell_id == STAGGER_REELING)
}

/// A character model: it swings Heroic Strike and parries.
fn character(has: &impl Fn(u16) -> bool) -> bool {
    has(SPECIAL_1H) && has(PARRY_1H)
}

/// The staggered pose of a body: (clip, where in it).
fn down_body(path: &str, has: impl Fn(u16) -> bool) -> (u16, f32) {
    if character(&has) && has(SPELL_KNEEL_LOOP) {
        return (SPELL_KNEEL_LOOP, KNEEL_POSE);
    }
    let golem = path.to_ascii_lowercase().contains("golem");
    (DEATH, if golem { GOLEM_DOWN_POSE } else { DOWN_POSE })
}

const COMBAT_WOUND: u16 = 9;
const PARRY_1H: u16 = 21;
const SPECIAL_1H: u16 = 57;
/// A character body's parry, where the blade is up across the body.
const PARRY_POSE: f32 = 0.35;
/// The flinch's brace per body (model path keys, lower case); any other body [`BRACE_POSE`].
const BRACES: &[(&[&str], f32)] = &[
    (&["\\bear\\", "druidbear", "bearcub"], 0.25),
    (&["wolf"], 0.25),
    (&["raptor"], 0.20),
    (&["giant", "golem"], 0.30),
    (&["creature\\dragon\\", "onyxia", "nefarian"], 0.30),
    (&["scorpion", "scorpid", "tarantula", "spider"], 0.35),
];
const BRACE_POSE: f32 = 0.25;
/// The pose is reached this quickly when the guard goes up.
const RAISE_SECS: f32 = 0.2;

/// The winded pose of a body: (clip, where in it).
fn winded_body(has: impl Fn(u16) -> bool) -> (u16, f32) {
    if character(&has) && has(EMOTE_BOW) {
        return (EMOTE_BOW, WINDED_POSE);
    }
    (COMBAT_WOUND, WINDED_FLINCH_POSE)
}

/// The guard pose of a body: (clip, where in it).
pub(crate) fn guard_body(path: &str, has: impl Fn(u16) -> bool) -> (u16, f32) {
    // a character model: the parry
    if character(&has) {
        return (PARRY_1H, PARRY_POSE);
    }
    let p = path.to_ascii_lowercase();
    let brace = BRACES
        .iter()
        .find(|(keys, _)| keys.iter().any(|k| p.contains(k)))
        .map_or(BRACE_POSE, |(_, f)| *f);
    (COMBAT_WOUND, brace)
}

/// The hold a unit's auras ask for, and the aura that asks.
fn hold_aura(store: &ObjectStore) -> Option<(Hold, u32)> {
    let mut best: Option<(Hold, u32)> = None;
    for id in store.0.unit_auras().map(|a| a.spell_id) {
        let hold = match id {
            STAGGER_DOWN => Hold::Down,
            ENEMY_GUARD | COUNTER_GUARD => Hold::Guard,
            HEAVY_STAGGER => Hold::Reel,
            BOSS_WINDED => Hold::Winded,
            _ => continue,
        };
        if best.is_none_or(|(b, _)| (hold as u8) < (b as u8)) {
            best = Some((hold, id));
        }
    }
    best
}

fn is_hold_spell(id: u32) -> bool {
    matches!(id, STAGGER_DOWN | ENEMY_GUARD | COUNTER_GUARD | HEAVY_STAGGER | BOSS_WINDED)
}

/// Hold each guarding or staggered enemy in its pose, and let it go when the aura ends. After the
/// driver, whose per-frame rate write this overrides. Never our own body (the counter's stun).
#[allow(clippy::type_complexity)]
pub(super) fn zelda_guard_pose(
    mut commands: Commands,
    creatures: Option<Res<crate::entities::Creatures>>,
    mut units: Query<
        (
            Entity,
            &ObjectStore,
            &benilla_assets::ModelAnimations,
            &mut AnimationPlayer,
            Option<&CastHold>,
            Option<&crate::net::NetEntity>,
        ),
        Without<crate::net::SelfPlayer>,
    >,
    // per display and hold: the body's pose
    mut bodies: Local<HashMap<(u32, Hold), (u16, f32)>>,
) {
    for (entity, store, anims, mut player, hold, net) in &mut units {
        let wanted = hold_aura(store);
        let held = hold.filter(|h| is_hold_spell(h.spell_id));
        let Some((kind, spell_id)) = wanted else {
            if held.is_some() {
                commands.entity(entity).try_remove::<CastHold>();
            }
            continue;
        };
        if hold.is_some() && held.is_none() {
            continue; // a cast of its own holds the body
        }
        let display_id = net.and_then(|n| n.display_id).unwrap_or(0);
        let (clip_id, pose) = *bodies.entry((display_id, kind)).or_insert_with(|| {
            let path = creatures
                .as_deref()
                .filter(|_| display_id != 0)
                .and_then(|c| c.model_path(display_id))
                .unwrap_or_default();
            let has = |id| anims.find(id).is_some();
            let body = match kind {
                Hold::Down => down_body(&path, has),
                Hold::Guard => guard_body(&path, has),
                Hold::Reel => (COMBAT_CRITICAL, REEL_POSE),
                Hold::Winded => winded_body(has),
            };
            info!("zelda hold: display {display_id} path {path:?} {kind:?} -> {body:?}");
            body
        });
        if held.is_none_or(|h| h.anim_id != clip_id || h.spell_id != spell_id) {
            commands.entity(entity).try_insert(CastHold {
                anim_id: clip_id,
                spell_id,
                ranged: false,
            });
            continue;
        }
        let Some(clip) = anims.find(clip_id) else {
            continue;
        };
        let duration = clip.duration.max(0.01);
        let Some(active) = player.animation_mut(clip.node) else {
            continue;
        };
        let pose = duration * pose;
        if active.seek_time() < pose - 0.01 {
            active.set_speed((pose / RAISE_SECS).clamp(0.05, 4.0));
        } else {
            if active.seek_time() - pose > 0.02 {
                active.seek_to(pose);
            }
            active.set_speed(0.0);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn a_character_body_parries_and_a_beast_braces() {
        assert_eq!(guard_body("", |id| id == SPECIAL_1H || id == PARRY_1H), (PARRY_1H, PARRY_POSE));
        assert_eq!(
            guard_body("Creature\\Bear\\Bear.mdx", |id| id == COMBAT_WOUND),
            (COMBAT_WOUND, 0.25)
        );
        assert_eq!(guard_body("Creature\\Murloc\\Murloc.mdx", |_| true).0, PARRY_1H);
        assert_eq!(guard_body("Creature\\Kobold\\Kobold.mdx", |id| id == COMBAT_WOUND), (COMBAT_WOUND, BRACE_POSE));
    }

    #[test]
    fn a_winded_character_bends_over_and_a_beast_flinches() {
        assert_eq!(winded_body(|_| true), (EMOTE_BOW, WINDED_POSE));
        assert_eq!(winded_body(|id| id == COMBAT_WOUND), (COMBAT_WOUND, WINDED_FLINCH_POSE));
    }

    #[test]
    fn a_character_kneels_and_a_golem_hunches_further() {
        let all = |_| true;
        assert_eq!(down_body("", all), (SPELL_KNEEL_LOOP, KNEEL_POSE));
        assert_eq!(down_body("Creature\\GolemStone\\GolemStone.mdx", |id| id == DEATH), (DEATH, GOLEM_DOWN_POSE));
        assert_eq!(down_body("Creature\\Wolf\\Wolf.mdx", |id| id == DEATH), (DEATH, DOWN_POSE));
    }
}
