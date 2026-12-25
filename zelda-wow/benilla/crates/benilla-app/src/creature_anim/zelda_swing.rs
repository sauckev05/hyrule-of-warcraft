//! Zelda of Warcraft: the sword combo's three swings, as Link strikes. The ZeldaControls addon
//! calls `ZeldaSwingAnim(step, seconds)` as it sends a slash; the hero then plays exactly that
//! swing, at the rate that ends it in `seconds` (the server locks the sword for the same time and
//! sends its hits with `HITINFO_NOACTION`, so its own random swing does not cut the combo):
//!
//! 1. the right slash: the swing clip's variation whose sword hand crosses right to left;
//! 2. the left slash: the variation crossing left to right;
//! 3. the special strike, Heroic Strike's Special1H (Special2H with a two-hander);
//! 4. Berserker Stance's charged attack: the two-hander's leaping Special2H, whatever is held;
//! 5. the dodge roll and 6. the backflip, on a model that has their clips (player::zelda_roll);
//! 7. the double jump's front flip; 8. the rider's fist on the mount as key 5 spurs it;
//! 9. the plunge, a sword swing in the air: the hero dives sword first and slams the ground;
//! 11. Berserker Stance's charged attack, Earthbreaker: the Kneel Smash ([`KNEEL_SMASH_CLIP`]);
//! 12. the guard key with a two-hander, Guard Crush: a braced lunge ([`GUARD_CRUSH_CLIP`]);
//! 13. the guard key with one-handers, Dash Step: the hero's dodge ([`DASH_STEP`]).
//!
//! Walking backwards (facing the enemy), steps 1 and 2 are stabs instead ([`backpedal_stab`]).
//!
//! Which variation crosses which way differs by model, so [`VARIATIONS`] names them per race and
//! gender, measured from the 1.12 character models (the right hand's sideways travel over the
//! 300 ms around each clip's `$CAH` impact key).

use bevy::prelude::*;

/// The swings the addon asked for since the driver last ran, `(step, seconds)`; the last wins.
/// The second field is the guard key: the shield raised, or the weapon held up to parry. The third
/// is whether the hero is in the air (player::zelda_roll keeps it), where a sword swing becomes the
/// plunge (step 9); the fourth, a plunge asked for that the mover has not yet dropped the hero into;
/// the fifth, how the plunge dresses the hero ([`ZeldaPlungeLook`]).
#[derive(Resource, Default)]
pub(crate) struct ZeldaSwingRequests(
    pub(crate) Vec<(u8, f32)>,
    pub(crate) ZeldaGuard,
    pub(crate) bool,
    pub(crate) bool,
    pub(crate) ZeldaPlungeLook,
);

/// Zelda of Warcraft: the plunge's look, kept by player::zelda_roll. While the hero dives, the cape
/// flaps as in a run (the Run clip on the cape's own bones, over the held crouch); from the leap
/// until the strike into the ground has played, a shield rides on the back and the sword stays in
/// hand.
#[derive(Default, Clone, Copy, Debug)]
pub(crate) struct ZeldaPlungeLook {
    pub(crate) diving: bool,
    /// Elapsed seconds the shield stays on the back until (0: not).
    pub(crate) shield_until: f32,
}

/// Marks the hero whose shield is on the back for the plunge: equipment resolves the offhand shield
/// as sheathed, the mainhand as drawn.
#[derive(Component)]
pub(crate) struct ZeldaShieldOnBack;

/// The cape's run flapping over the dive outweighs the crouch's own cape keys about this much.
const CAPE_FLAP_WEIGHT: f32 = 20.0;

/// Apply [`ZeldaPlungeLook`] to the hero's body: the cape-masked Run node plays while diving (and while
/// the Spin Attack charges, [`SPIN_CHARGE_KIND`]), and
/// the shield marker comes and goes. After the driver, so its own plays are in; before the entity
/// visuals, so equipment resolves the shield the same frame.
pub(super) fn zelda_plunge_look(
    mut commands: Commands,
    time: Res<Time>,
    swings: Option<Res<ZeldaSwingRequests>>,
    mut body: Query<
        (
            Entity,
            &benilla_assets::ModelAnimations,
            &mut AnimationPlayer,
            Has<ZeldaShieldOnBack>,
        ),
        With<crate::net::SelfPlayer>,
    >,
) {
    let look = swings.as_deref().map(|s| s.4).unwrap_or_default();
    // the Spin Attack's charge pose (guard kind 8) flaps the cape the same way, as Link's does while he charges
    let charging = swings
        .as_deref()
        .is_some_and(|s| s.1.held && s.1.kind == SPIN_CHARGE_KIND && s.1.id != 0);
    let now = time.elapsed_secs();
    for (entity, anims, mut player, on_back) in &mut body {
        if let Some(node) = anims.pose.cape_run {
            if look.diving || charging {
                if player.animation(node).is_none() {
                    player.play(node).repeat();
                }
                if let Some(a) = player.animation_mut(node) {
                    a.set_weight(CAPE_FLAP_WEIGHT);
                }
            } else if player.animation(node).is_some() {
                player.stop(node);
            }
        }
        let want = now < look.shield_until;
        if want && !on_back {
            commands.entity(entity).insert(ZeldaShieldOnBack);
        } else if !want && on_back {
            commands.entity(entity).remove::<ZeldaShieldOnBack>();
        }
    }
}

/// Zelda of Warcraft: the guard key, from `ZeldaGuardAnim(kind, held)`. Pressing it plays the
/// guard clip once - ShieldBlock (24) with a shield (`kind` 1), the wielded weapon's parry (20-23)
/// without one (`kind` 2). While the key stays held the clip stops at its guard pose
/// ([`GUARD_POSE`] of the way through) and holds it; letting go plays the rest. A quick click
/// therefore plays the whole clip, as before.
#[derive(Default, Clone, Copy, Debug)]
pub(crate) struct ZeldaGuard {
    pub(crate) kind: u8,
    pub(crate) held: bool,
    /// A press not yet played.
    pub(crate) start: bool,
    /// The clip id playing for the guard, 0 when none.
    pub(crate) id: u16,
    /// Re-armed while held after something else took the body (the server's root on a raised
    /// guard re-picks the stance): the clip goes straight to its guard pose.
    pub(crate) resume: bool,
    /// Kind 3, the bow drawn while a Charged Shot charges: the seconds the draw takes to reach
    /// full draw, so the slowed Load clip keeps time with the charge bar (0: its own rate).
    pub(crate) draw_secs: f32,
    /// Let go without the blow (Earthbreaker's charge released before the bar filled): the clip skips
    /// to its end, the ready stance, instead of playing the rest.
    pub(crate) cancel: bool,
    /// The shield raised while moving (kind 1, the hero walking, running or strafing as the key goes
    /// down): the block plays through once and the guard is done - no held pose, however long the key
    /// stays down; the server blocks for the clip's length and the hero keeps moving (user, 2026-12-20).
    pub(crate) flick: bool,
}

/// The dodge roll's and the backflip's own clips, where a model has them (the human male, from
/// patch-Z); a model without them tumbles by turning its whole body instead (player::zelda_roll).
pub(crate) const ROLL_CLIP: u16 = 153;
pub(crate) const BACKFLIP_CLIP: u16 = 154;
/// The double jump's front flip (Custom2, the night elf male's flipping JumpStart that patch-Z ports
/// onto the human male: solo-wow/tools/port_flip.py).
pub(crate) const FLIP_CLIP: u16 = 155;
/// Earthbreaker's Kneel Smash (sequence 156, which patch-Z adds to the hero: solo-wow/tools/port_kneel.py):
/// the weapon raised, down on one knee and smashed into the ground, held, then up.
pub(crate) const KNEEL_SMASH_CLIP: u16 = 156;
/// Guard Crush (sequence 157, which patch-Z adds to the hero: solo-wow/tools/port_crush.py): the two-hander
/// braced crosswise over Shield Bash's lunging legs, held through the ram, then back to the ready stance.
pub(crate) const GUARD_CRUSH_CLIP: u16 = 157;
/// The Cross Cut (sequence 158, which patch-Z adds to the hero: solo-wow/tools/port_cross.py): both
/// weapons at once, an X before him - the dual-wield combo's finishing blow (user, 2026-12-25).
pub(crate) const CROSS_CUT_CLIP: u16 = 158;
/// Dash Step: the stock Dodge (30), the quick sidestep, sped up to the dash's hop.
pub(crate) const DASH_STEP: (u16, usize) = (30, 0);
/// Earthbreaker's charge (guard kind 6): the Kneel Smash held at its raised frame (200 of its 1500 ms,
/// the two-hander up before him) while the sword key is held; letting go plays the rest, the smash.
pub(crate) const EARTHBREAKER_CHARGE_POSE: f32 = 0.2 / 1.5;
/// The dodge roll's clip is one whole turn of the tumble (333 ms); it plays this many times over
/// the roll, each one complete, sped up to fit (two in the forward roll's 0.65 s: about its own pace).
pub(crate) const ROLL_SPINS: u32 = 2;
/// The rider's blow on the mount as key 5 spurs it (step 8, player::zelda_roll): the clip and its
/// variation, played on the upper body over the riding pose (a mounted rider's CLASS_A clips are
/// masked above the spine). Attack1H's downward swing with an empty fist: a hammer-fist.
pub(crate) const MOUNT_PUNCH: (u16, usize) = (17, 0);
/// The plunge: Special2H, both arms up, then down, sword first. It plays as the guard key's clips do
/// (kind 4): on to [`PLUNGE_POSE`] - crouched over the sword pointing down - in [`PLUNGE_DRAW_SECS`],
/// and holds there all the way down; landing lets the rest play, the strike into the ground and back
/// up. ([`PLUNGE_LANDING`], step 10, is the KneelEnd landing tried instead.)
pub(crate) const PLUNGE_CLIP: (u16, usize) = (58, 0);
pub(crate) const PLUNGE_POSE: f32 = 0.7;
pub(crate) const PLUNGE_DRAW_SECS: f32 = 0.25;
/// The jump attack (kind 5, player::zelda_roll): the same Special2H, held where the hero is up in
/// the air with the sword raised overhead, then let go into the downward slash as he lands.
pub(crate) const JUMP_ATTACK_POSE: f32 = 0.42;
/// A landing clip of its own (step 10), unused while the strike's rest is the landing.
pub(crate) const PLUNGE_LANDING: (u16, usize) = (116, 0); // KneelEnd: down on one knee, then up

/// Where in the ranged Load clip the full draw holds (kind 3): near its end, short of the frame
/// that would finish the one-shot.
pub(super) const DRAW_POSE: f32 = 0.95;

/// The pose fraction the held key stops at, by kind.
pub(super) fn hold_pose(kind: u8) -> f32 {
    match kind {
        3 => DRAW_POSE,
        4 => PLUNGE_POSE,
        5 => JUMP_ATTACK_POSE,
        6 => EARTHBREAKER_CHARGE_POSE,
        SPIN_CHARGE_KIND => SPIN_CHARGE_POSE,
        _ => GUARD_POSE,
    }
}

/// Where in the guard clip the pose holds while the key is down, as a fraction of its length: the
/// shield or blade is at its highest a little before the middle of the block and parry clips.
pub(super) const GUARD_POSE: f32 = 0.4;

/// The guard clip for `kind` with `main` (`(class, subclass)` of the armed main hand) in hand;
/// kind 3 is the ranged weapon's Load (LoadBow, LoadRifle, LoadThrown) for `ranged`.
/// Zelda of Warcraft: the Spin Attack's charge (guard kind 8, `ZeldaGuardAnim(8, held, secs)`): as Link
/// holds his sword back while it charges, the hero holds Attack2H's second variation (the sword drawn back
/// low, knees bent) at [`SPIN_CHARGE_POSE`] of its length - 0.73 of the human male's 1.33 s - reached over
/// `secs`; walking, the upper body holds it. Let go with a cancel: straight to the clip's end, the spin as
/// before (approved render solo-wow/tools/spin_charge_render, option A).
pub(crate) const SPIN_CHARGE_KIND: u8 = 8;
pub(super) const SPIN_CHARGE_CLIP: (u16, usize) = (18, 1);
pub(super) const SPIN_CHARGE_POSE: f32 = 0.73 / 1.333;

/// The guard clip's variation: Spin Attack's charge holds Attack2H's second; the rest play their first.
pub(super) fn guard_variation(kind: u8) -> usize {
    if kind == SPIN_CHARGE_KIND {
        SPIN_CHARGE_CLIP.1
    } else {
        0
    }
}

pub(super) fn guard_clip(kind: u8, main: Option<(u8, u8)>, ranged: Option<(u8, u8)>) -> u16 {
    if kind == SPIN_CHARGE_KIND {
        return SPIN_CHARGE_CLIP.0;
    }
    if kind == 1 {
        return 24; // ShieldBlock
    }
    if kind == 3 {
        return super::select::ranged_load_anim(ranged);
    }
    if kind == 4 || kind == 5 {
        return PLUNGE_CLIP.0;
    }
    if kind == 6 {
        return KNEEL_SMASH_CLIP;
    }
    super::select::defense_anim(3, main).unwrap_or(21)
}

/// Per `(race, gender)`: the `(right, left)` variation index, in file order, of AttackUnarmed
/// (16), Attack1H (17), Attack2H (18) and Attack2HL (19).
const VARIATIONS: [(u8, u8, [(u8, u8); 4]); 16] = [
    (1, 0, [(0, 1), (0, 1), (0, 1), (0, 2)]), // HumanMale
    (1, 1, [(0, 1), (1, 0), (1, 0), (0, 2)]), // HumanFemale
    (2, 0, [(0, 1), (1, 0), (1, 0), (1, 0)]), // OrcMale
    (2, 1, [(0, 1), (1, 0), (1, 0), (0, 2)]), // OrcFemale
    (3, 0, [(0, 1), (0, 1), (0, 1), (1, 2)]), // DwarfMale
    (3, 1, [(0, 1), (0, 1), (1, 0), (0, 2)]), // DwarfFemale
    (4, 0, [(1, 0), (1, 0), (0, 1), (0, 1)]), // NightElfMale
    (4, 1, [(1, 0), (1, 0), (0, 1), (1, 2)]), // NightElfFemale
    (5, 0, [(0, 1), (2, 1), (2, 0), (2, 3)]), // ScourgeMale
    (5, 1, [(1, 0), (0, 1), (1, 0), (1, 0)]), // ScourgeFemale
    (6, 0, [(0, 1), (0, 1), (0, 1), (1, 0)]), // TaurenMale
    (6, 1, [(0, 1), (0, 1), (1, 0), (0, 1)]), // TaurenFemale
    (7, 0, [(0, 1), (0, 1), (0, 1), (0, 1)]), // GnomeMale
    (7, 1, [(0, 1), (1, 2), (0, 1), (0, 1)]), // GnomeFemale
    (8, 0, [(0, 1), (0, 1), (1, 0), (0, 1)]), // TrollMale
    (8, 1, [(1, 0), (1, 0), (1, 0), (1, 2)]), // TrollFemale
];

/// The hands whose weapon trails the combo's `step`, playing clip `id`: bit 0 the main hand, bit 1 the
/// off hand (its own slash or stab alone; the finishing strike and the leaps, both). `None`: no blow (rolls,
/// the rider's fist, Dash Step).
pub(super) fn trail_hands(step: u8, id: u16) -> Option<u8> {
    match step {
        _ if matches!(id, 87 | STAB_OFF | 117) => Some(0b10),
        1 | 2 => Some(0b01),
        3 | 4 | 9 | 11 | 12 => Some(0b11),
        _ => None,
    }
}

/// The combo's own clips ([`combo_clip`], [`backpedal_stab`]).
pub(super) fn is_combo_clip(id: u16) -> bool {
    matches!(id, 16..=19 | 57 | 58 | 85 | 87 | 88 | 117 | CROSS_CUT_CLIP)
}

/// What the server may ask of the hero that must not touch a combo swing under way: a flinch, a swing, a
/// parry or a block, a dodge, a proc's special strike.
pub(super) fn yields_to_combo(id: u16) -> bool {
    matches!(id, 10 | 16..=24 | 30 | 57 | 85..=88 | 117)
}

/// How long a held blow (the plunge, the jump attack, Earthbreaker) trails once it is let go.
pub(super) const RELEASE_TRAIL_SECS: f32 = 0.5;

/// Zelda of Warcraft: walking backwards while facing the enemy (the locked target included), the combo's
/// two slashes become stabs - the hero's own Attack1HPierce (85), whatever the weapon, and with two
/// one-handers the second slash the off hand's AttackOffPierce (88). The third strike stays the special
/// strike ([`combo_clip`]).
pub(crate) const STAB_MAIN: u16 = 85;
pub(crate) const STAB_OFF: u16 = 88;
pub(super) fn backpedal_stab(step: u8, off: Option<(u8, u8)>) -> Option<(u16, usize)> {
    match step {
        1 => Some((STAB_MAIN, 0)),
        2 if off.is_some_and(|(class, _)| class == 2) => Some((STAB_OFF, 0)),
        2 => Some((STAB_MAIN, 0)),
        _ => None,
    }
}

/// The combo swing `step` for a hero of `race`/`gender` holding `main` and `off` (`(class, subclass)` of the
/// armed hands): the animation id and the variation index among that id's clips. With a weapon in each
/// hand step 2 is the left hand's own slash (or stab) and step 3 the [`CROSS_CUT_CLIP`]; the addon strings
/// them right, left, right, left, Cross Cut, and Flurry Rush right, left until it ends (user, 2026-12-25).
pub(super) fn combo_clip(
    step: u8,
    main: Option<(u8, u8)>,
    off: Option<(u8, u8)>,
    race: u8,
    gender: u8,
) -> (u16, usize) {
    let swing = super::select::swing_anim_main(main);
    let dual = main.is_some_and(|(class, _)| class == 2)
        && off.is_some_and(|(class, _)| class == 2)
        && !matches!(swing, 18 | 19);
    match step {
        // the dodge roll and the backflip (player::zelda_roll): Custom0/Custom1, which patch-Z
        // adds to the human male (solo-wow/tools/port_roll.py)
        5 => return (ROLL_CLIP, 0),
        6 => return (BACKFLIP_CLIP, 0),
        7 => return (FLIP_CLIP, 0),
        8 => return MOUNT_PUNCH,
        9 => return PLUNGE_CLIP,
        10 => return PLUNGE_LANDING,
        11 => return (KNEEL_SMASH_CLIP, 0),
        12 => return (GUARD_CRUSH_CLIP, 0),
        13 => return DASH_STEP,
        s if s >= 4 => return (58, 0), // the leaping two-handed strike, even with a one-hander
        _ => {}
    }
    // dagger mode plays step 1 alone (the addon), so a weapon still in the left hand never shows there
    if dual && step == 2 {
        return (super::select::swing_anim_off(off), 0);
    }
    // only the hero's own model, the human male's, has the clip
    if dual && step == 3 && (race, gender) == (1, 0) {
        return (CROSS_CUT_CLIP, 0);
    }
    // a dagger only stabs, the third swing too (dagger mode, user 2026-12-22)
    if main == Some((2, 15)) {
        return (STAB_MAIN, 0);
    }
    if step == 3 {
        // Heroic Strike's special strike; the play seam turns it unarmed with empty hands
        let special = if matches!(swing, 18 | 19) { 58 } else { 57 };
        return (special, 0);
    }
    let column = match swing {
        16 => Some(0),
        17 => Some(1),
        18 => Some(2),
        19 => Some(3),
        _ => None, // a dagger's stab has one variation
    };
    let (right, left) = column
        .and_then(|c| {
            VARIATIONS
                .iter()
                .find(|(r, g, _)| *r == race && *g == gender)
                .map(|(_, _, v)| v[c])
        })
        .unwrap_or((0, 1));
    (swing, usize::from(if step == 1 { right } else { left }))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn blows_trail_and_dodges_do_not() {
        assert_eq!(trail_hands(1, 17), Some(1));
        assert_eq!(trail_hands(2, STAB_OFF), Some(2));
        assert_eq!(trail_hands(3, 57), Some(3));
        for dodge in [5, 6, 7, 8, 10, 13] {
            assert_eq!(trail_hands(dodge, 0), None);
        }
    }

    #[test]
    fn the_combo_is_right_left_then_special() {
        let sword = Some((2, 7));
        assert_eq!(combo_clip(1, sword, None, 1, 0), (17, 0));
        assert_eq!(combo_clip(2, sword, None, 1, 0), (17, 1));
        assert_eq!(combo_clip(3, sword, None, 1, 0), (57, 0));
        assert_eq!(combo_clip(3, Some((2, 8)), None, 1, 0), (58, 0)); // two-handed sword
        for step in 1..=3 {
            assert_eq!(combo_clip(step, Some((2, 15)), None, 1, 0), (STAB_MAIN, 0)); // a dagger
        }
        assert_eq!(combo_clip(1, sword, None, 2, 0), (17, 1)); // an orc's arcs are the other way round
        assert_eq!(combo_clip(4, sword, None, 1, 0), (58, 0)); // the leap, one-hander or not
        assert_eq!(combo_clip(11, sword, None, 1, 0), (KNEEL_SMASH_CLIP, 0)); // Earthbreaker's Kneel Smash
        assert_eq!(combo_clip(12, sword, None, 1, 0), (GUARD_CRUSH_CLIP, 0)); // Guard Crush
        assert_eq!(combo_clip(13, sword, None, 1, 0), DASH_STEP); // Dash Step
        assert_eq!(combo_clip(8, sword, None, 1, 0), MOUNT_PUNCH); // the rider's fist on the mount
    }

    #[test]
    fn two_weapons_take_turns_then_cross() {
        let sword = Some((2, 7));
        let axe = Some((2, 0));
        assert_eq!(combo_clip(1, sword, axe, 1, 0), (17, 0));
        assert_eq!(combo_clip(2, sword, axe, 1, 0), (87, 0)); // the left hand
        assert_eq!(combo_clip(2, sword, Some((2, 15)), 1, 0), (STAB_OFF, 0)); // a dagger in it
        assert_eq!(combo_clip(3, sword, axe, 1, 0), (CROSS_CUT_CLIP, 0));
        assert_eq!(trail_hands(2, 87), Some(2));
        assert_eq!(trail_hands(3, CROSS_CUT_CLIP), Some(3));
        let shield = Some((4, 6));
        assert_eq!(combo_clip(2, sword, shield, 1, 0), (17, 1)); // as before
        assert_eq!(combo_clip(3, sword, shield, 1, 0), (57, 0));
        // dagger mode, the sword hand's twin still held: step 1 alone, the stab
        assert_eq!(combo_clip(1, Some((2, 15)), axe, 1, 0), (STAB_MAIN, 0));
    }
}
