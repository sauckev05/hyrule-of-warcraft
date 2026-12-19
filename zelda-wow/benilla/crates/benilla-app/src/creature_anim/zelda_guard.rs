//! Zelda of Warcraft: an enemy on guard. The server's guards are stun auras - a normal enemy's
//! [`ENEMY_GUARD`] (4 s, Power Word: Shield's bubble) and an elite's or boss's [`COUNTER_GUARD`]
//! (2 s, Recklessness' glow) - during which the enemy holds still. Here the stun's sway gives way to a
//! guard pose, held as a [`CastHold`] while the aura is on the unit: a character body's one-handed
//! parry at its peak, any other body its flinch (CombatWound) at the brace (approved render
//! `solo-wow/tools/key2_render/render_enemy_guard.py`).

use std::collections::HashMap;

use bevy::prelude::*;

use super::CastHold;
use crate::net::ObjectStore;

/// The server's normal-enemy guard (ZeldaCommands.cpp ENEMY_GUARD).
pub(crate) const ENEMY_GUARD: u32 = 40066;
/// The server's elite and boss counter guard (ZeldaCommands.cpp COUNTER_GUARD).
pub(crate) const COUNTER_GUARD: u32 = 40067;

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

/// The guard pose of a body: (clip, where in it).
pub(crate) fn guard_body(path: &str, has: impl Fn(u16) -> bool) -> (u16, f32) {
    // a character model (it swings Heroic Strike): the parry
    if has(SPECIAL_1H) && has(PARRY_1H) {
        return (PARRY_1H, PARRY_POSE);
    }
    let p = path.to_ascii_lowercase();
    let brace = BRACES
        .iter()
        .find(|(keys, _)| keys.iter().any(|k| p.contains(k)))
        .map_or(BRACE_POSE, |(_, f)| *f);
    (COMBAT_WOUND, brace)
}

/// The guard aura a unit wears, if any.
fn guard_aura(store: &ObjectStore) -> Option<u32> {
    store
        .0
        .unit_auras()
        .map(|a| a.spell_id)
        .find(|id| *id == ENEMY_GUARD || *id == COUNTER_GUARD)
}

/// Hold each guarding enemy in its guard pose, and let it go when the guard ends. After the driver,
/// whose per-frame rate write this overrides.
#[allow(clippy::type_complexity)]
pub(super) fn zelda_guard_pose(
    mut commands: Commands,
    creatures: Option<Res<crate::entities::Creatures>>,
    mut units: Query<(
        Entity,
        &ObjectStore,
        &benilla_assets::ModelAnimations,
        &mut AnimationPlayer,
        Option<&CastHold>,
        Option<&crate::net::NetEntity>,
    )>,
    // per display: the body's guard pose
    mut bodies: Local<HashMap<u32, (u16, f32)>>,
) {
    for (entity, store, anims, mut player, hold, net) in &mut units {
        let guarding = guard_aura(store);
        let held = hold.filter(|h| h.spell_id == ENEMY_GUARD || h.spell_id == COUNTER_GUARD);
        let Some(spell_id) = guarding else {
            if held.is_some() {
                commands.entity(entity).try_remove::<CastHold>();
            }
            continue;
        };
        if hold.is_some() && held.is_none() {
            continue; // a cast of its own holds the body
        }
        let display_id = net.and_then(|n| n.display_id).unwrap_or(0);
        let (clip_id, pose) = *bodies.entry(display_id).or_insert_with(|| {
            let path = creatures
                .as_deref()
                .filter(|_| display_id != 0)
                .and_then(|c| c.model_path(display_id))
                .unwrap_or_default();
            let body = guard_body(&path, |id| anims.find(id).is_some());
            info!("zelda guard: display {display_id} path {path:?} -> {body:?}");
            body
        });
        if held.is_none_or(|h| h.anim_id != clip_id) {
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
}
