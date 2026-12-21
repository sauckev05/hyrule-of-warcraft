//! Zelda of Warcraft: an enemy's heavy blow told on the enemy itself (step 4 of the combat build
//! order, "fair fights"). The server's 40057 Heavy Blow is a 1.6 s cast whose precast kit holds
//! Heroic Strike's swing (Special1H, 57) as the cast's [`CastHold`]. Here:
//!
//! - the body's wind-up clip ([`windup_body`]: a character model's Heroic Strike, a bear rearing up,
//!   a wolf crouching, a giant's fist drawn back, a dragon's head reared back, a scorpion's stinger
//!   raised; any other body its attack) moves toward its wind-up pose in slow motion for the whole cast;
//! - a little before the cast ends it plays on into the blow, so the blow peaks as it lands - the
//!   biggest bosses' stomp (40059) lets go of a roar into Onyxia's stomp;
//! - the cast's GO keeps the hold alive as a [`ZeldaLunge`] (spell_visual's Go edge) until the
//!   blow has played, then the enemy returns to its ready stance;
//! - the enemy turns red over the first [`FULL_RED_AT`] of the cast and stays full red until the blow
//!   ([`ZeldaWindupTint`], read by [`crate::aura_visual::apply_aura_tint`]); the red fades out after
//!   ([`FADE_SECS`]). The server's wind-up aura (40058) adds red glowing hands on bodies that have
//!   hands; the stomp also draws a red ring on the ground (`target::stomp_ring`).

use std::collections::HashMap;
use std::time::Instant;

use bevy::ecs::entity::EntityHashMap;
use bevy::prelude::*;

use super::{CastHold, Casting};

/// The biggest bosses' area slam (the server's FAIR_STOMP).
pub(crate) const FAIR_STOMP: u32 = 40059;

/// A boss string's quick hit (step 7, the server's QUICK_HIT): the heavy blow's look on a 0.5 s wind-up.
pub(crate) const QUICK_HIT: u32 = 40072;

/// The heavy blows told this way.
pub(crate) const WINDUP_SPELLS: [u32; 3] = [40057, FAIR_STOMP, QUICK_HIT];

/// Whether `spell_id` is one of [`WINDUP_SPELLS`].
pub(crate) fn is_windup(spell_id: u32) -> bool {
    WINDUP_SPELLS.contains(&spell_id)
}

/// Where in Special1H the sword is drawn back, as a fraction of the clip.
const WINDUP_POSE: f32 = 0.30;
/// With no cast end known, the swing reaches the pose this soon (otherwise it takes the whole cast, slowly).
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

const ATTACK_UNARMED: u16 = 16;
const SPELL_CAST_DIRECTED: u16 = 53;
const SPECIAL_1H: u16 = 57;
const EMOTE_ROAR: u16 = 74;
const SPECIAL_UNARMED: u16 = 118;
const DRAGON_STOMP: u16 = 181;

/// One body's wind-up: the clip held and where (fractions of the clip), the clip the blow plays and
/// where it starts, and where in it the blow strikes (`None`: let go [`RELEASE_EARLY`] before the end).
#[derive(Clone, Copy, Debug, PartialEq)]
pub(crate) struct WindupBody {
    pub(crate) hold: u16,
    pub(crate) pose: f32,
    pub(crate) blow: u16,
    pub(crate) blow_from: f32,
    pub(crate) strike: Option<f32>,
}

impl WindupBody {
    const fn same(anim: u16, pose: f32, strike: f32) -> Self {
        Self {
            hold: anim,
            pose,
            blow: anim,
            blow_from: pose,
            strike: Some(strike),
        }
    }
}

/// The bodies with a better wind-up than their attack frozen at the pull-back, matched on the model's
/// path (lower case): the clip, its wind-up pose and its strike, picked from the models' own clips
/// (solo-wow/tools/heavy_blow_bodies, approved render heavy_blow_bodies.png). The first whose clip the
/// model has wins.
const BODIES: &[(&[&str], u16, f32, f32)] = &[
    (
        &["\\bear\\", "druidbear", "bearcub"],
        SPECIAL_UNARMED,
        0.36,
        0.62,
    ), // rears up, slams down
    (&["wolf"], SPECIAL_UNARMED, 0.13, 0.30), // crouches, pounces
    (&["raptor"], ATTACK_UNARMED, 0.25, 0.58),
    (&["giant"], ATTACK_UNARMED, 0.30, 0.60), // fist drawn back
    (&["golem"], ATTACK_UNARMED, 0.22, 0.45), // both arms raised
    (
        &["creature\\dragon\\", "onyxia", "nefarian"],
        ATTACK_UNARMED,
        0.38,
        0.58,
    ), // head reared back
    (&["scorpion", "scorpid"], SPECIAL_UNARMED, 0.56, 0.74), // stinger high
    (&["tarantula", "spider"], SPELL_CAST_DIRECTED, 0.70, 0.875), // front legs reared up
];

/// The wind-up for a body whose model is at `path` (empty when unknown) and authors the clips `has`
/// says, for the blow `spell_id`.
pub(crate) fn windup_body(path: &str, spell_id: u32, has: impl Fn(u16) -> bool) -> WindupBody {
    // a character model (or anything else that swings Heroic Strike): the approved Van Cleef wind-up
    if has(SPECIAL_1H) {
        return WindupBody {
            hold: SPECIAL_1H,
            pose: WINDUP_POSE,
            blow: SPECIAL_1H,
            blow_from: WINDUP_POSE,
            strike: None,
        };
    }
    let p = path.to_ascii_lowercase();
    let dragon = ["creature\\dragon\\", "onyxia", "nefarian"]
        .iter()
        .any(|k| p.contains(k));
    // the stomp: a dragon rears up roaring, wings spread, then stomps
    if spell_id == FAIR_STOMP && dragon && has(EMOTE_ROAR) && has(DRAGON_STOMP) {
        return WindupBody {
            hold: EMOTE_ROAR,
            pose: 0.60,
            blow: DRAGON_STOMP,
            blow_from: 0.50,
            strike: Some(0.62),
        };
    }
    for (keys, anim, pose, strike) in BODIES {
        if keys.iter().any(|k| p.contains(k)) && has(*anim) {
            return WindupBody::same(*anim, *pose, *strike);
        }
    }
    // the basic version: the attack frozen at its pull-back
    WindupBody::same(ATTACK_UNARMED, 0.30, 0.55)
}

/// After the heavy blow's GO: the cast's hold stays on the unit until the slash has played.
#[derive(Component, Clone, Copy, Default)]
pub(crate) struct ZeldaLunge {
    /// When the pose system first saw it (elapsed secs).
    since: Option<f32>,
}

/// The wind-up's body colour, which outranks an aura's tint while it lives.
#[derive(Component, Clone, Copy, Debug)]
pub(crate) struct ZeldaWindupTint(pub(crate) [u8; 3]);

/// Hold the body's wind-up through the cast, release it into the blow, and let the lunge's hold go
/// once the blow has played. After the driver, whose per-frame rate write this overrides.
#[allow(clippy::type_complexity)]
pub(super) fn zelda_windup_pose(
    mut commands: Commands,
    time: Res<Time>,
    creatures: Option<Res<crate::entities::Creatures>>,
    mut units: Query<(
        Entity,
        &benilla_assets::ModelAnimations,
        &mut AnimationPlayer,
        Option<&CastHold>,
        Option<&Casting>,
        Option<&mut ZeldaLunge>,
        Option<&crate::net::NetEntity>,
    )>,
    // per (display, spell): the body's wind-up
    mut bodies: Local<HashMap<(u32, u32), WindupBody>>,
    // per unit: the blow clip still to be moved to its start (a fraction), once it plays
    mut seek: Local<EntityHashMap<f32>>,
) {
    let now = time.elapsed_secs();
    let wall = Instant::now();
    for (entity, anims, mut player, hold, casting, mut lunge, net) in &mut units {
        let Some(hold) = hold.filter(|h| is_windup(h.spell_id)) else {
            if lunge.is_some() {
                commands.entity(entity).try_remove::<ZeldaLunge>();
            }
            seek.remove(&entity);
            continue;
        };
        let display_id = net.and_then(|n| n.display_id).unwrap_or(0);
        let body = *bodies
            .entry((display_id, hold.spell_id))
            .or_insert_with(|| {
                let path = creatures
                    .as_deref()
                    .filter(|_| display_id != 0)
                    .and_then(|c| c.model_path(display_id))
                    .unwrap_or_default();
                let body = windup_body(&path, hold.spell_id, |id| anims.find(id).is_some());
                info!(
                    "zelda windup: display {display_id} spell {} path {path:?} -> {body:?}",
                    hold.spell_id
                );
                body
            });
        let left = casting
            .filter(|c| c.spell_id == hold.spell_id)
            .and_then(|c| c.until)
            .map(|until| until.saturating_duration_since(wall).as_secs_f32());
        let lead = match body.strike {
            Some(strike) => anims.find(body.blow).map_or(RELEASE_EARLY, |c| {
                ((strike - body.blow_from) * c.duration).clamp(0.15, 0.6)
            }),
            None => RELEASE_EARLY,
        };
        let released = lunge.is_some() || left.is_some_and(|l| l <= lead);
        let wanted = if released { body.blow } else { body.hold };
        if hold.anim_id != wanted {
            // the body's own clip in place of the kit's (or the blow's in place of the wind-up's)
            commands.entity(entity).try_insert(CastHold {
                anim_id: wanted,
                ..*hold
            });
            if released && body.blow != body.hold {
                seek.insert(entity, body.blow_from);
            }
            continue;
        }
        let clip = anims.find(wanted);
        if let Some(lunge) = lunge.as_deref_mut() {
            // the blow plays at its own pace; once it is through - or something else took the body,
            // or the model has no such clip - the enemy stands ready again
            let since = *lunge.since.get_or_insert(now);
            let active = clip.and_then(|c| player.animation_mut(c.node).map(|a| (a, c.duration)));
            let done = match active {
                Some((active, duration)) => {
                    if let Some(from) = seek.remove(&entity) {
                        active.seek_to(duration * from);
                    }
                    if active.speed() == 0.0 {
                        active.set_speed(1.0);
                    }
                    active.seek_time() >= duration.max(0.01) * LUNGE_END
                }
                // a swapped-in blow clip may take a frame or two to start
                None => clip.is_none() || now - since > 0.3,
            };
            if done || now - since > LUNGE_MAX_SECS {
                commands
                    .entity(entity)
                    .try_remove::<CastHold>()
                    .try_remove::<ZeldaLunge>();
                seek.remove(&entity);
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
        if released {
            // into the blow
            if let Some(from) = seek.remove(&entity) {
                active.seek_to(duration * from);
            }
            if active.speed() == 0.0 {
                active.set_speed(1.0);
            }
            continue;
        }
        let pose = duration * body.pose;
        let seek = active.seek_time();
        if seek < pose {
            // slow motion: the wind-up creeps toward its pose for the whole cast and reaches it as the blow
            // lets go, never a freeze (without a cast end, a quick draw to the pose)
            let speed = match left {
                Some(left) => (pose - seek) / (left - lead).max(0.05),
                None => pose / DRAW_SECS,
            };
            active.set_speed(speed.clamp(0.02, 4.0));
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
                .map_or(1.3, |until| {
                    until.saturating_duration_since(run.0).as_secs_f32()
                })
                .max(0.1);
            (wall.saturating_duration_since(run.0).as_secs_f32() / (total * FULL_RED_AT))
                .clamp(0.0, 1.0)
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

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn only_the_fair_heavy_blow_winds_up() {
        assert!(is_windup(40057));
        assert!(is_windup(QUICK_HIT));
        assert!(is_windup(FAIR_STOMP));
        assert!(!is_windup(40011));
    }

    #[test]
    fn each_body_winds_up_its_own_way() {
        let all = |_| true;
        let only = |ids: &'static [u16]| move |id| ids.contains(&id);
        // a character model keeps Heroic Strike's drawn-back sword
        let human = windup_body("Character\\Human\\Male\\HumanMale.m2", 40057, all);
        assert_eq!((human.hold, human.blow, human.strike), (57, 57, None));
        // a bear rears up (SpecialUnarmed); without that clip it falls back to its attack
        let bear = windup_body("Creature\\bear\\Bear.m2", 40057, only(&[16, 55, 118]));
        assert_eq!((bear.hold, bear.pose), (118, 0.36));
        let cub = windup_body("Creature\\BearCub\\BearCub.m2", 40057, only(&[16]));
        assert_eq!(cub.hold, 16);
        // a dragon's stomp lets go of the roar into the stomp; its heavy blow is the bite
        let ony = windup_body(
            "Creature\\Dragon\\DragonOnyxia.m2",
            FAIR_STOMP,
            only(&[16, 74, 181]),
        );
        assert_eq!((ony.hold, ony.blow), (74, 181));
        let bite = windup_body(
            "Creature\\Dragon\\DragonOnyxia.m2",
            40057,
            only(&[16, 74, 181]),
        );
        assert_eq!((bite.hold, bite.blow), (16, 16));
        // anything else: its attack frozen at the pull-back
        let other = windup_body("Creature\\Murloc\\Murloc.m2", 40057, only(&[16]));
        assert_eq!((other.hold, other.pose), (16, 0.30));
        assert_eq!(windup_body("", 40057, only(&[16])).hold, 16);
    }
}
