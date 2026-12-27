//! Zelda of Warcraft: combat footwork. Between its swings an enemy sidesteps round the hero or backs away
//! from him (the server's `MotionMaster::MoveFootwork`), its eyes on him all the way: the path is an
//! ordinary [`Spline`], and this turns the body as a strafing player's is - the legs along the way, the
//! chest and head back on the enemy ([`BodyTwist`]) - or, going back, faces him and walks backwards.

use benilla_assets::coords::bevy_to_wow;
use bevy::prelude::*;

use super::super::GuidIndex;
use super::{yaw_of, Spline};
use crate::creature_anim::{ease_strafe_yaw, move_flags, wrap_pi, BodyTwist};

/// Farther off the enemy than this and the unit walks backwards (100°: a circle's tangent, near 90°,
/// never flickers between the two).
const BACK_ANGLE: f32 = 1.92;
/// A body with no spine or head to turn back only leans this far into the step.
const STIFF_TURN: f32 = 0.6;
/// From this speed (yd/s) it is a beast circling (the server's BEAST_CIRCLE_SPEED, 4.2): its body goes along
/// the way whatever it can turn back, and only a neck looks at the hero.
const PROWL_SPEED: f32 = 3.9;
/// How long a body turning from a sidestep into its next run takes to straighten.
const STRAIGHTEN_SECS: f32 = 0.3;
/// How long the chest still unwinds once the feet stand.
const UNWIND_SECS: f32 = 0.5;

/// A unit on a footwork path, and for a moment after it.
#[derive(Component)]
pub(crate) struct Footwork {
    /// Whom it keeps its eyes on.
    target: u64,
    /// The direction bits its walk plays from ([`move_flags`]).
    pub(crate) flags: u32,
    /// The yaw its body is drawn at, eased; `None` before its first frame.
    yaw: Option<f32>,
    /// Seconds since it stood, or since it runs on.
    stood: f32,
    /// Another path took over (the chase, a lunge): the body straightens into it.
    over: bool,
}

impl Footwork {
    pub(crate) fn new(target: u64) -> Self {
        Self {
            target,
            flags: move_flags::FORWARD,
            yaw: None,
            stood: 0.0,
            over: false,
        }
    }

    /// Its next path is no footwork: straighten the body, then go.
    pub(crate) fn finish(&mut self) {
        self.over = true;
        self.flags = move_flags::FORWARD;
        self.stood = 0.0;
    }
}

/// The walk's direction bits and the body's turn off the aim, for a path going `along` while the eyes are
/// on `aim` (yaws, left positive); `stiff`: a body that cannot twist.
fn stance(along: f32, aim: f32, stiff: bool, prowls: bool) -> (u32, f32) {
    use std::f32::consts::{FRAC_PI_2, PI};
    let off = wrap_pi(along - aim);
    if prowls {
        // a beast goes where its nose points, out as well as round
        return (move_flags::FORWARD, off);
    }
    let (flags, turn) = if off.abs() > BACK_ANGLE {
        // backwards: the body's back leads
        (move_flags::BACKWARD, wrap_pi(off - PI))
    } else {
        let side = if off > 0.35 {
            move_flags::STRAFE_LEFT
        } else if off < -0.35 {
            move_flags::STRAFE_RIGHT
        } else {
            move_flags::FORWARD
        };
        (side, off.clamp(-FRAC_PI_2, FRAC_PI_2))
    };
    let most = if stiff { STIFF_TURN } else { FRAC_PI_2 };
    (flags, turn.clamp(-most, most))
}

/// Turns every unit in its footwork, after the path has placed it and the facing pump has run.
#[allow(clippy::type_complexity)] // one Bevy system's full input set
pub(in crate::net) fn pose_footwork(
    mut commands: Commands,
    time: Res<Time>,
    index: Res<GuidIndex>,
    mut units: Query<(
        Entity,
        &mut Footwork,
        Option<&Spline>,
        Option<&mut BodyTwist>,
    )>,
    mut transforms: Query<&mut Transform>,
) {
    let dt = time.delta_secs();
    let now = std::time::Instant::now();
    for (entity, mut steps, spline, twist) in &mut units {
        let target = index
            .0
            .get(&steps.target)
            .and_then(|&t| transforms.get(t).ok())
            .map(|t| bevy_to_wow(t.translation));
        let Ok(mut t) = transforms.get_mut(entity) else {
            continue;
        };
        let at = bevy_to_wow(t.translation);
        let aim = target.and_then(|to| {
            let (dx, dy) = (to[0] - at[0], to[1] - at[1]);
            (dx * dx + dy * dy > 1.0e-3).then(|| dy.atan2(dx))
        });
        let along = spline.and_then(|s| s.sample(now).1);
        let mut done = false;
        let gap = match (aim, along) {
            // it runs on: legs and chest swing round into the way
            (_, Some(along)) if steps.over => {
                steps.stood += dt;
                let from = steps.yaw.unwrap_or(along);
                let yaw = ease_strafe_yaw(from, along, 0.0, dt);
                steps.yaw = Some(yaw);
                let gap = wrap_pi(along - yaw);
                done = gap.abs() < 0.03 || steps.stood > STRAIGHTEN_SECS;
                if done {
                    0.0
                } else {
                    t.rotation = Quat::from_rotation_y(yaw);
                    gap
                }
            }
            (Some(aim), Some(along)) => {
                let prowls = spline.is_some_and(|s| s.speed() > PROWL_SPEED);
                let (flags, turn) = stance(along, aim, twist.is_none(), prowls);
                steps.flags = flags;
                let from = steps.yaw.unwrap_or(aim);
                let yaw = ease_strafe_yaw(from, aim, turn, dt);
                steps.yaw = Some(yaw);
                t.rotation = Quat::from_rotation_y(yaw);
                wrap_pi(aim - yaw)
            }
            // it stands: the facing pump turns the feet, and the chest follows them home
            (Some(aim), None) if spline.is_none() => {
                steps.stood += dt;
                let yaw = yaw_of(t.rotation);
                steps.yaw = Some(yaw);
                let gap = wrap_pi(aim - yaw);
                done = gap.abs() < 0.03 || steps.stood > UNWIND_SECS;
                if done {
                    0.0
                } else {
                    gap
                }
            }
            _ => {
                done = spline.is_none();
                0.0
            }
        };
        if let Some(mut twist) = twist {
            if twist.yaw_gap != gap {
                twist.yaw_gap = gap;
            }
        }
        if done {
            commands.entity(entity).remove::<Footwork>();
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::f32::consts::{FRAC_PI_2, PI};

    #[test]
    fn a_circle_is_a_sidestep_and_a_retreat_a_walk_backwards() {
        // the enemy to the north (0), stepping west (left)
        let (flags, turn) = stance(FRAC_PI_2, 0.0, false, false);
        assert_eq!(flags, move_flags::STRAFE_LEFT);
        assert!((turn - FRAC_PI_2).abs() < 1e-5);
        // a little past the tangent it is still a sidestep
        assert_eq!(stance(-1.7, 0.0, false, false).0, move_flags::STRAFE_RIGHT);
        // straight away: backwards, the body square to him
        let (flags, turn) = stance(PI, 0.0, false, false);
        assert_eq!(flags, move_flags::BACKWARD);
        assert!(turn.abs() < 1e-4);
    }

    #[test]
    fn a_beast_circling_out_never_walks_backwards() {
        let (flags, turn) = stance(2.4, 0.0, true, true);
        assert_eq!(flags, move_flags::FORWARD);
        assert!((turn - 2.4).abs() < 1e-5);
    }

    #[test]
    fn a_stiff_body_only_leans() {
        assert!((stance(FRAC_PI_2, 0.0, true, false).1 - STIFF_TURN).abs() < 1e-5);
    }
}
