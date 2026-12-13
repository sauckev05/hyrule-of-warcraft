//! Zelda of Warcraft: Z-targeting, as in Ocarina of Time. While the lock is on, the hero turns to
//! face the selected unit and the camera swings in behind him, a little above, to frame it; A and D
//! strafe instead of turning ([`super::input::move_axes`] reads [`Player::zelda_locked`]), so
//! walking sideways circles the target. The lock is driven by the `ZeldaLock(mode)` script global,
//! which the ZeldaControls addon binds (Shift tap, right-click), and lets go when the target dies,
//! is gone, is deselected, runs past [`LOCK_RANGE`] or stays out of sight for [`SIGHT_GRACE`]; when the
//! locked enemy dies in a fight, the lock moves to the nearest enemy still attacking the hero.
//!
//! Every change of the lock fires `ZELDA_LOCK` (1 on, 0 off) to the addon, which draws the black
//! bars and asks the server for the marker over the enemy; the right mouse button fires
//! `ZELDA_RIGHT_BUTTON` ("up", or on the press "enemy", "world" or "friend", from
//! [`crate::target`]'s press pick) so the addon can hold the lock ([`ZeldaLockNotices`]).

use bevy::prelude::*;

use benilla_ui::script::{ScriptValue, UiScript};

use super::camera::FlyCam;
use super::follow::{bearing_to, steer, wrap_pi};
use super::state::Player;
use crate::net::ObjectStore;

/// Past this many yards the lock lets go, like Ocarina's lock breaking when the enemy runs off.
const LOCK_RANGE: f32 = 30.0;
/// How long the enemy may stay behind a wall before the lock lets go, seconds.
const SIGHT_GRACE: f32 = 2.5;
/// The sight lines run between the two at these heights above the feet (knee, chest, head): the enemy
/// is in sight when any one of them is clear, so a bump in the ground or a fence between them does not
/// break the lock (the server's own line of sight, which the bow and the boomerang use, is laxer still).
const SIGHT_HEIGHTS: [f32; 3] = [0.9, 1.5, 2.3];
/// A hit this close to either end is the doodad one of them stands in or against (a tree, a gravestone,
/// a crate), not something between them.
const SIGHT_END_SLACK: f32 = 1.0;
/// How fast the hero turns onto the target, radians per second (much faster than a keyboard turn).
const FACE_RATE: f32 = 4.0 * std::f32::consts::PI;
/// How quickly the camera settles behind the hero, as a fraction of the gap closed per second.
const CAMERA_CATCH_UP: f32 = 8.0;
/// Ocarina's Z-target view looks down on the two a little (negative pitch looks down).
const LOCK_PITCH: f32 = -0.28;
/// How much of the target's height above or below the hero the camera tilts with.
const LOCK_PITCH_FOLLOW: f32 = 0.5;

/// The Z-targeting state; [`ZeldaLock::request`] queues a change from the script.
#[derive(Resource, Default)]
pub(crate) struct ZeldaLock {
    on: bool,
    pending: Option<i32>,
    /// Seconds the target has been out of sight in a row.
    unseen: f32,
}

impl ZeldaLock {
    /// `0` off, `1` on, anything else toggles.
    pub(crate) fn request(&mut self, mode: i32) {
        self.pending = Some(mode);
    }
}

/// What the addon hears about: lock changes and the right mouse button, fired as events by
/// [`fire_notices`].
#[derive(Resource, Default)]
pub(crate) struct ZeldaLockNotices {
    /// The lock's state as the addon last heard it.
    told: bool,
    lock_changes: Vec<bool>,
    right_buttons: Vec<&'static str>,
}

impl ZeldaLockNotices {
    /// The right mouse button: pressed over an enemy (`"enemy"`), the ground (`"world"`) or a
    /// friend (`"friend"`), or let go (`"up"`).
    pub(crate) fn right_button(&mut self, what: &'static str) {
        self.right_buttons.push(what);
    }
}

pub(super) fn plugin(app: &mut App) {
    app.init_resource::<ZeldaLock>()
        .init_resource::<ZeldaLockNotices>()
        .add_systems(
            Update,
            steer_zelda_lock
                .in_set(benilla_world::schedule::WorldStage::Input)
                .before(super::control)
                .in_set(crate::char_select::InWorldGated),
        )
        .add_systems(Update, fire_notices.in_set(crate::ui_script::UiFeed));
}

/// Fire the queued `ZELDA_RIGHT_BUTTON` and `ZELDA_LOCK` events to the addons.
fn fire_notices(script: Option<NonSendMut<UiScript>>, mut notices: ResMut<ZeldaLockNotices>) {
    let Some(mut script) = script else {
        return;
    };
    for what in std::mem::take(&mut notices.right_buttons) {
        script.fire_event(
            "ZELDA_RIGHT_BUTTON",
            vec![ScriptValue::Str(what.to_string())],
        );
    }
    for on in std::mem::take(&mut notices.lock_changes) {
        script.fire_event(
            "ZELDA_LOCK",
            vec![ScriptValue::Number(if on { 1.0 } else { 0.0 })],
        );
    }
}

fn steer_zelda_lock(
    time: Res<Time>,
    mut lock: ResMut<ZeldaLock>,
    mut notices: ResMut<ZeldaLockNotices>,
    mut player: ResMut<Player>,
    mut commit: crate::target::SelectCommit,
    transforms: Query<&Transform, Without<FlyCam>>,
    stores: Query<&ObjectStore>,
    units: Query<(Entity, &crate::net::Guid), Without<crate::net::SelfPlayer>>,
    me: Query<&crate::net::Guid, With<crate::net::SelfPlayer>>,
    world: benilla_world::collision::WorldCollision,
    mut cams: Query<&mut FlyCam>,
) {
    let mut selected = commit.selected();
    let dead = |e: Option<Entity>| {
        e.and_then(|e| stores.get(e).ok()).and_then(|s| s.0.unit_health()) == Some(0)
    };
    // The locked enemy fell (or vanished) in a fight: the lock moves on to the nearest enemy still
    // attacking the hero, as Ocarina's Z jumps to the next foe, instead of letting go.
    let gone = selected.and_then(|e| transforms.get(e).ok()).is_none();
    if lock.on && lock.pending.is_none() && (gone || dead(selected)) {
        let my_guid = me.single().ok().map(|g| g.0);
        if let Some((next, guid)) = my_guid.and_then(|my_guid| {
            next_attacker(my_guid, selected, &player, &units, &stores, &transforms, &commit)
        }) {
            info!("zelda: Z-target moves to the next attacker, guid {guid:#x}");
            commit.zelda_select(next, guid);
            selected = Some(next);
            lock.unseen = 0.0;
            // the addon re-marks the new enemy (`.zlock 1`): the arrow follows the lock
            notices.lock_changes.push(true);
        }
    }
    let target_pos = selected
        .and_then(|e| transforms.get(e).ok())
        .map(|t| t.translation);
    let target_dead = dead(selected);

    if let Some(mode) = lock.pending.take() {
        let want = match mode {
            0 => false,
            1 => true,
            _ => !lock.on,
        };
        if want && target_pos.is_none() {
            info!("zelda: Z-target — nothing selected to lock onto");
        } else if want != lock.on {
            info!("zelda: Z-target {}", if want { "on" } else { "off" });
        }
        lock.on = want && target_pos.is_some() && !target_dead;
        lock.unseen = 0.0;
    }

    let usable = player.active && !player.detached && !player.control_lost && !player.server_riding;
    track_target(
        &time,
        &mut lock,
        &mut player,
        target_pos,
        target_dead,
        usable,
        &world,
        &mut cams,
    );

    if notices.told != lock.on {
        notices.told = lock.on;
        notices.lock_changes.push(lock.on);
    }
}

/// `UNIT_FLAG_IN_COMBAT`.
const IN_COMBAT: u32 = 0x0008_0000;

/// The nearest living unit, within [`LOCK_RANGE`], in combat with the hero's guid as its target and
/// attackable by him: an enemy still attacking him.
#[allow(clippy::too_many_arguments)]
fn next_attacker(
    my_guid: u64,
    skip: Option<Entity>,
    player: &Player,
    units: &Query<(Entity, &crate::net::Guid), Without<crate::net::SelfPlayer>>,
    stores: &Query<&ObjectStore>,
    transforms: &Query<&Transform, Without<FlyCam>>,
    commit: &crate::target::SelectCommit,
) -> Option<(Entity, u64)> {
    let mut best: Option<(f32, Entity, u64)> = None;
    for (entity, guid) in units.iter() {
        if Some(entity) == skip {
            continue;
        }
        let Ok(store) = stores.get(entity) else {
            continue;
        };
        let attacking = store.0.unit_target() == Some(my_guid)
            && store.0.unit_health().is_some_and(|h| h > 0)
            && store.0.unit_flags() & IN_COMBAT != 0;
        if !attacking || !commit.zelda_attackable(entity) {
            continue;
        }
        let Ok(t) = transforms.get(entity) else {
            continue;
        };
        let d = (t.translation - player.pos).length();
        if d <= LOCK_RANGE && best.is_none_or(|(bd, ..)| d < bd) {
            best = Some((d, entity, guid.0));
        }
    }
    best.map(|(_, e, g)| (e, g))
}

#[allow(clippy::too_many_arguments)]
fn track_target(
    time: &Time,
    lock: &mut ZeldaLock,
    player: &mut Player,
    target_pos: Option<Vec3>,
    target_dead: bool,
    usable: bool,
    world: &benilla_world::collision::WorldCollision,
    cams: &mut Query<&mut FlyCam>,
) {
    let Some(target) = target_pos.filter(|_| lock.on && !target_dead) else {
        if lock.on && target_pos.is_none() {
            info!("zelda: Z-target released — the target is gone");
        } else if lock.on && target_dead {
            info!("zelda: Z-target released — the target died");
        }
        lock.on = lock.on && target_pos.is_some() && !target_dead;
        player.zelda_locked = false;
        return;
    };
    // A moment the server drives the body (a facing turn, a charge, a knockback's control edge) only
    // pauses the steering: the lock holds through it, and the camera picks the target up again after.
    if !usable {
        player.zelda_locked = false;
        return;
    }

    let delta = target - player.pos;
    let flat = Vec3::new(delta.x, 0.0, delta.z);
    let distance = flat.length();
    if distance > LOCK_RANGE {
        info!("zelda: Z-target released — out of range ({distance:.0} yd)");
        lock.on = false;
        player.zelda_locked = false;
        return;
    }

    let dt = time.delta_secs();
    if in_sight(world, player.pos, target) {
        lock.unseen = 0.0;
    } else {
        lock.unseen += dt;
        if lock.unseen > SIGHT_GRACE {
            info!("zelda: Z-target released — out of sight");
            lock.on = false;
            lock.unseen = 0.0;
            player.zelda_locked = false;
            return;
        }
    }

    player.zelda_locked = true;
    if distance < 0.3 {
        return; // standing on top of it: no meaningful bearing
    }

    let bearing = bearing_to(flat);
    player.face_yaw = wrap_pi(steer_yaw(player.face_yaw, bearing, dt));

    // Swing the camera in behind the hero, framing the target past his shoulder, a little above
    // the two of them and tilting with the target's height (a boss on a ledge, a dragon in the air).
    let catch_up = (CAMERA_CATCH_UP * dt).min(1.0);
    let rise = (delta.y).atan2(distance.max(1.0));
    let want_pitch = (LOCK_PITCH + LOCK_PITCH_FOLLOW * rise).clamp(-0.9, 0.6);
    for mut cam in cams.iter_mut() {
        let gap = wrap_pi(player.face_yaw - cam.yaw);
        cam.yaw = wrap_pi(cam.yaw + gap * catch_up);
        cam.pitch += (want_pitch - cam.pitch) * catch_up;
    }
}

fn steer_yaw(face: f32, bearing: f32, dt: f32) -> f32 {
    steer(face, bearing, FACE_RATE, dt)
}

/// A clear sight line between the two at any of [`SIGHT_HEIGHTS`], both ways round (the world's rays
/// are one-sided, so a wall seen from its back still blocks), not counting what lies within
/// [`SIGHT_END_SLACK`] of either of them.
fn in_sight(world: &benilla_world::collision::WorldCollision, from: Vec3, to: Vec3) -> bool {
    SIGHT_HEIGHTS.iter().any(|&h| {
        let a = from + Vec3::Y * h;
        let b = to + Vec3::Y * h;
        let line = b - a;
        let length = line.length();
        if length <= 2.0 * SIGHT_END_SLACK {
            return true;
        }
        let Ok(dir) = Dir3::new(line) else {
            return true;
        };
        let span = length - 2.0 * SIGHT_END_SLACK;
        let start = a + dir * SIGHT_END_SLACK;
        let end = b - dir * SIGHT_END_SLACK;
        world.ray_body(start, dir, span).is_none() && world.ray_body(end, -dir, span).is_none()
    })
}
