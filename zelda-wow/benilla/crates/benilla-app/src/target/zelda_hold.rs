//! Zelda of Warcraft: hold the right mouse button to keep the Z-target lock, as Ocarina's Z. The
//! press reads what it was over ([`super::PressPick`]): an enemy is selected at once and locked,
//! empty ground locks the nearest enemy in front, and a friendly unit or an object locks nothing,
//! so a click still talks to it. The release lets go. The addon decides on `ZELDA_RIGHT_BUTTON`
//! ([`crate::player::ZeldaLockNotices`]).

use bevy::prelude::*;

use super::by_name::SelectCommit;
use super::cursor_mode::CursorKind;
use super::PressPick;

pub(super) fn zelda_right_press(
    buttons: Res<ButtonInput<MouseButton>>,
    press: Res<PressPick>,
    pointer_over_ui: Res<crate::ui_script::PointerOverUi>,
    mut commit: SelectCommit,
    zelda: Option<ResMut<crate::player::ZeldaLockNotices>>,
) {
    let Some(mut zelda) = zelda else {
        return;
    };
    if buttons.just_released(MouseButton::Right) {
        zelda.right_button("up");
    }
    if !buttons.just_pressed(MouseButton::Right)
        || buttons.pressed(MouseButton::Left)
        || pointer_over_ui.0
    {
        return;
    }
    let what = match (press.hovered.target, press.hovered.guid, press.cursor.kind) {
        (Some(entity), Some(guid), CursorKind::Attack) => {
            commit.commit(entity, guid);
            "enemy"
        }
        (Some(_), ..) => "friend",
        _ if press.hovered.corpse.is_some() || press.object.target.is_some() => "friend",
        _ => "world",
    };
    zelda.right_button(what);
}
