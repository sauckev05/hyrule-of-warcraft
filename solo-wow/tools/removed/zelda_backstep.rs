// Removed 2026-12-26 (user: golem, elemental, undead look off when moving back): the walk played in reverse for a body without WalkBackwards. It ran after drive_animations; events.rs scanned (cur, prev] for a clip at a negative speed (commit 73fd67cf).
//! Zelda of Warcraft: an enemy backing away from the hero ([`crate::net::Footwork`]) walks backwards. The
//! character bodies, bears and wolves have a clip for it (WalkBackwards, 13); the others - ogres, golems,
//! kobolds, skeletons, elementals - would fall back to their walk and glide back while stepping forward, so
//! their walk runs in reverse.

use bevy::prelude::*;

use super::move_flags;

const WALK: u16 = 4;
const WALK_BACKWARDS: u16 = 13;

/// Reverse the walk of every unit stepping back without a clip of its own. After the driver, which writes the
/// walk's forward rate each frame.
pub(super) fn zelda_backstep(
    mut units: Query<
        (
            &crate::net::Footwork,
            &benilla_assets::ModelAnimations,
            &mut AnimationPlayer,
        ),
        With<crate::net::Spline>,
    >,
) {
    for (steps, anims, mut player) in &mut units {
        if steps.flags & move_flags::BACKWARD == 0 || anims.find(WALK_BACKWARDS).is_some() {
            continue;
        }
        for clip in anims.clips.iter().filter(|c| c.anim_id == WALK) {
            if let Some(active) = player.animation_mut(clip.node) {
                let speed = active.speed();
                if speed > 0.0 {
                    active.set_speed(-speed);
                }
            }
        }
    }
}
