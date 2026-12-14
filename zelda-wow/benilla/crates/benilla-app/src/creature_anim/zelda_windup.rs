//! Zelda of Warcraft: an enemy's heavy blow told on the enemy itself (step 4 of the combat build
//! order, "fair fights"). The server's 40057 Heavy Blow is a 1.6 s cast whose precast kit holds
//! Heroic Strike's swing (Special1H, 57) as the cast's [`CastHold`]. Here:
//!
//! - the swing runs up to its sword-drawn-back pose ([`WINDUP_POSE`]) and freezes there;
//! - a little before the cast ends ([`RELEASE_EARLY`]) it plays on into the slash, so the slash
//!   peaks as the blow lands;
//! - the cast's GO keeps the hold alive as a [`ZeldaLunge`] (spell_visual's Go edge) until the
//!   slash has played, then the enemy returns to its ready stance;
//! - the enemy turns red over the first [`FULL_RED_AT`] of the cast and stays full red until the blow
//!   ([`ZeldaWindupTint`], read by [`crate::aura_visual::apply_aura_tint`]); the red fades out after
//!   ([`FADE_SECS`]). The server's wind-up aura (40058) adds red glowing hands.

use std::time::Instant;

use bevy::ecs::entity::EntityHashMap;
use bevy::prelude::*;

use super::{CastHold, Casting};

/// The heavy blows told this way.
pub(crate) const WINDUP_SPELLS: [u32; 1] = [40057];

/// Whether `spell_id` is one of [`WINDUP_SPELLS`].
pub(crate) fn is_windup(spell_id: u32) -> bool {
    WINDUP_SPELLS.contains(&spell_id)
}

/// Where in Special1H the sword is drawn back, as a fraction of the clip.
const WINDUP_POSE: f32 = 0.30;
/// The swing reaches the pose this soon after the cast starts.
const DRAW_SECS: f32 = 0.35;
/// The held pose lets go this long before the cast ends, so the slash meets the blow.
const RELEASE_EARLY: f32 = 0.2;
/// The slash ends (the hold lets go) at this fraction of the clip, short of its loop.
const LUNGE_END: f32 = 0.92;
/// A lunge never outlives this many seconds.
const LUNGE_MAX_SECS: f32 = 1.5;
/// The red fades out over this long after the blow.
const FADE_SECS: f32 = 0.4;
/// The body's colour at full red, a multiply on its own: red kept, green and blue pulled almost out (the
/// server's wind-up aura adds red glowing hands on top, which show on any outfit).
const FULL_RED: [f32; 3] = [255.0, 22.0, 16.0];
/// The red is full this far into the cast, and stays full until the blow, so there is time to react.
const FULL_RED_AT: f32 = 0.45;

/// After the heavy blow's GO: the cast's hold stays on the unit until the slash has played.
#[derive(Component, Clone, Copy, Default)]
pub(crate) struct ZeldaLunge {
    /// When the pose system first saw it (elapsed secs).
    since: Option<f32>,
}

/// The wind-up's body colour, which outranks an aura's tint while it lives.
#[derive(Component, Clone, Copy, Debug)]
pub(crate) struct ZeldaWindupTint(pub(crate) [u8; 3]);

/// Hold the swing drawn back through the cast, release it into the slash, and let the lunge's hold go
/// once the slash has played. After the driver, whose per-frame rate write this overrides.
pub(super) fn zelda_windup_pose(
    mut commands: Commands,
    time: Res<Time>,
    mut units: Query<(
        Entity,
        &benilla_assets::ModelAnimations,
        &mut AnimationPlayer,
        Option<&CastHold>,
        Option<&Casting>,
        Option<&mut ZeldaLunge>,
    )>,
) {
    let now = time.elapsed_secs();
    let wall = Instant::now();
    for (entity, anims, mut player, hold, casting, mut lunge) in &mut units {
        let Some(hold) = hold.filter(|h| is_windup(h.spell_id)) else {
            if lunge.is_some() {
                commands.entity(entity).try_remove::<ZeldaLunge>();
            }
            continue;
        };
        let clip = anims.find(hold.anim_id);
        if let Some(lunge) = lunge.as_deref_mut() {
            // the slash plays at its own pace; once it is through - or something else took the body,
            // or the model has no such clip - the enemy stands ready again
            let since = *lunge.since.get_or_insert(now);
            let active = clip.and_then(|c| player.animation_mut(c.node).map(|a| (a, c.duration)));
            let done = match active {
                Some((active, duration)) => {
                    if active.speed() == 0.0 {
                        active.set_speed(1.0);
                    }
                    active.seek_time() >= duration.max(0.01) * LUNGE_END
                }
                None => true,
            };
            if done || now - since > LUNGE_MAX_SECS {
                commands
                    .entity(entity)
                    .try_remove::<CastHold>()
                    .try_remove::<ZeldaLunge>();
            }
            continue;
        }
        let Some(clip) = clip else {
            continue;
        };
        let (node, duration) = (clip.node, clip.duration.max(0.01));
        let Some(active) = player.animation_mut(node) else {
            continue;
        };
        let pose = duration * WINDUP_POSE;
        let left = casting
            .filter(|c| c.spell_id == hold.spell_id)
            .and_then(|c| c.until)
            .map(|until| until.saturating_duration_since(wall).as_secs_f32());
        if left.is_some_and(|l| l <= RELEASE_EARLY) {
            // into the slash
            if active.speed() == 0.0 {
                active.set_speed(1.0);
            }
            continue;
        }
        if active.seek_time() < pose {
            active.set_speed((pose / DRAW_SECS).max(0.05));
        } else {
            if active.seek_time() - pose > 0.02 {
                active.seek_to(pose);
            }
            active.set_speed(0.0);
        }
    }
}

/// The wind-up's red: it builds over the cast and fades after, on every unit casting a heavy blow.
pub(super) fn zelda_windup_tint(
    mut commands: Commands,
    casting: Query<(Entity, &Casting)>,
    tinted: Query<Entity, With<ZeldaWindupTint>>,
    // per unit: (cast started, cast ends, fade started)
    mut runs: Local<EntityHashMap<(Instant, Option<Instant>, Option<Instant>)>>,
) {
    let wall = Instant::now();
    for (entity, cast) in &casting {
        if !is_windup(cast.spell_id) {
            continue;
        }
        let run = runs.entry(entity).or_insert((wall, cast.until, None));
        // a fresh cast after a fading one starts over
        if run.2.is_some() {
            *run = (wall, cast.until, None);
        }
        run.1 = cast.until;
    }
    runs.retain(|entity, run| {
        let still = casting
            .get(*entity)
            .is_ok_and(|(_, c)| is_windup(c.spell_id));
        let level = if still {
            let total = run
                .1
                .map_or(1.3, |until| until.saturating_duration_since(run.0).as_secs_f32())
                .max(0.1);
            (wall.saturating_duration_since(run.0).as_secs_f32() / (total * FULL_RED_AT)).clamp(0.0, 1.0)
        } else {
            let since = *run.2.get_or_insert(wall);
            1.0 - (wall.saturating_duration_since(since).as_secs_f32() / FADE_SECS)
        };
        if level <= 0.0 && !still {
            if tinted.contains(*entity) {
                commands.entity(*entity).try_remove::<ZeldaWindupTint>();
            }
            return false;
        }
        let level = level.clamp(0.0, 1.0);
        let rgb = FULL_RED.map(|c| (255.0 + (c - 255.0) * level).round().clamp(0.0, 255.0) as u8);
        commands.entity(*entity).try_insert(ZeldaWindupTint(rgb));
        true
    });
}

/// `WOW_MOVE_TRACE_TAGS=zwind`: every quarter second of a heavy blow's cast and lunge, what the unit
/// holds - the cast's hold clip, whether the model has it, whether it plays, where and how fast, and
/// the red - so a wind-up that does not show can be told apart from one that does not arrive.
pub(super) fn zelda_windup_trace(
    time: Res<Time>,
    units: Query<(
        Entity,
        Option<&Casting>,
        Option<&CastHold>,
        Option<&ZeldaLunge>,
        Option<&benilla_assets::ModelAnimations>,
        Option<&AnimationPlayer>,
        Option<&ZeldaWindupTint>,
    )>,
    mut last: Local<f32>,
) {
    if !benilla_assets::trace::enabled_for("zwind") {
        return;
    }
    let now = time.elapsed_secs();
    if now - *last < 0.25 {
        return;
    }
    let mut any = false;
    for (entity, casting, hold, lunge, anims, player, tint) in &units {
        let cast = casting.map(|c| c.spell_id);
        let held = hold.map(|h| (h.spell_id, h.anim_id));
        if !cast.is_some_and(is_windup) && !held.is_some_and(|(s, _)| is_windup(s)) && lunge.is_none() {
            continue;
        }
        any = true;
        let clip = held.and_then(|(_, a)| anims.and_then(|m| m.find(a)));
        let playing = clip.and_then(|c| player.and_then(|p| p.animation(c.node)));
        benilla_assets::trace::line(
            "zwind",
            &format!(
                "unit={entity} cast={cast:?} hold={held:?} lunge={} clip={} playing={} t={:.2}/{:.2} speed={:.2} \
                 tint={:?}",
                lunge.is_some(),
                clip.is_some(),
                playing.is_some(),
                playing.map_or(0.0, |a| a.seek_time()),
                clip.map_or(0.0, |c| c.duration),
                playing.map_or(0.0, |a| a.speed()),
                tint.map(|t| t.0),
            ),
        );
    }
    if any {
        *last = now;
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn only_the_fair_heavy_blow_winds_up() {
        assert!(is_windup(40057));
        assert!(!is_windup(40011));
    }
}
