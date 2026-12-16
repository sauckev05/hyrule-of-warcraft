//! Zelda of Warcraft: the biggest bosses' stomp (40059, the server's FAIR_STOMP) told on the ground. While a
//! boss winds it up, a red ring lies on the ground around it at the stomp's reach - its combat reach plus
//! [`STOMP_REACH`], the radius the server's ZeldaStompLands hits inside - brightening as the stomp nears, so
//! the hero sees where to roll or jump clear. The selection ring's texture and decal projector
//! (`ring.rs`), drawn twice half a turn apart for a whole ring, and twice more a little inside for a
//! thicker band.

use std::time::Instant;

use bevy::ecs::entity::EntityHashMap;
use bevy::prelude::*;

use crate::creature_anim::Casting;
use crate::net::{Guid, ObjectStore};
use benilla_world::decal::{DecalFrame, WorldDecal};
use benilla_world::particles::buffer::EffectVertex;
use benilla_world::view::WorldCamera;

/// The stomp (build_mastery.py FAIR_STOMP).
const FAIR_STOMP: u32 = crate::creature_anim::FAIR_STOMP;
/// How far past the boss's combat reach the stomp reaches (ZeldaCommands.cpp STOMP_REACH).
pub(crate) const STOMP_REACH: f32 = 6.0;
/// The selection ring's texture: a white ring, bright toward one side.
const RING_TEXTURE: &str = "mpq://textures/unitselecttexture.blp";
/// The ring's red (additive), and how bright it starts and ends the wind-up.
const RING_RED: [f32; 3] = [1.0, 0.12, 0.06];
const START_LEVEL: f32 = 0.45;
/// A slow pulse on top, quickening as the stomp nears.
const PULSE: f32 = 0.25;

#[derive(Resource)]
pub(super) struct StompRingAssets {
    texture: Handle<Image>,
}

/// One boss's ring this frame.
struct StompRing {
    feet: Vec3,
    radius: f32,
    level: f32,
    verts: Vec<EffectVertex>,
}

#[derive(Resource, Default)]
pub(super) struct StompRings {
    rings: EntityHashMap<StompRing>,
}

pub(super) fn setup_stomp_ring(mut commands: Commands, asset_server: Res<AssetServer>) {
    commands.insert_resource(StompRingAssets {
        texture: asset_server.load(RING_TEXTURE),
    });
    commands.init_resource::<StompRings>();
}

/// The level (0..=1) of a ring `elapsed` seconds into a wind-up of `total` seconds.
fn ring_level(elapsed: f32, total: f32) -> f32 {
    let t = (elapsed / total.max(0.1)).clamp(0.0, 1.0);
    let base = START_LEVEL + (1.0 - START_LEVEL) * t;
    let pulse = (elapsed * (4.0 + 8.0 * t)).sin() * 0.5 + 0.5;
    (base * (1.0 - PULSE) + base * PULSE * pulse).clamp(0.0, 1.0)
}

pub(super) fn update_stomp_rings(
    rings: Option<ResMut<StompRings>>,
    casters: Query<(Entity, &Transform, &Casting, Option<&ObjectStore>), With<Guid>>,
    decals: WorldDecal,
    camera: Query<&GlobalTransform, With<WorldCamera>>,
    // per boss: when its wind-up started
    mut started: Local<EntityHashMap<Instant>>,
) {
    let Some(mut rings) = rings else { return };
    let wall = Instant::now();
    let fade = camera
        .single()
        .ok()
        .map(|c| {
            let f = c.forward();
            -std::f32::consts::FRAC_PI_2 - f.z.atan2(f.x)
        })
        .unwrap_or(0.0);
    let mut live = EntityHashMap::default();
    for (entity, transform, cast, store) in &casters {
        if cast.spell_id != FAIR_STOMP {
            continue;
        }
        let since = *started.entry(entity).or_insert(wall);
        let total = cast.until.map_or(1.6, |until| {
            until.saturating_duration_since(since).as_secs_f32()
        });
        let reach = store.map_or(1.5, |s| s.0.unit_combat_reach());
        // the server's GetCombatReach() is this field, already scaled
        let radius = reach + STOMP_REACH;
        let feet = transform.translation;
        let level = ring_level(wall.saturating_duration_since(since).as_secs_f32(), total);
        let mut ring = rings.rings.remove(&entity).unwrap_or(StompRing {
            feet: Vec3::NAN,
            radius: 0.0,
            level,
            verts: Vec::new(),
        });
        ring.level = level;
        if ring.feet.distance_squared(feet) > 0.01
            || (ring.radius - radius).abs() > 0.01
            || ring.verts.is_empty()
        {
            ring.feet = feet;
            ring.radius = radius;
            ring.verts.clear();
            for (r, turn) in [
                (radius, 0.0),
                (radius, std::f32::consts::PI),
                (radius * 0.96, 0.0),
                (radius * 0.96, std::f32::consts::PI),
            ] {
                project(&mut ring.verts, &decals, feet, r, fade + turn);
            }
        }
        live.insert(entity, ring);
    }
    started.retain(|e, _| live.contains_key(e));
    rings.rings = live;
}

/// The selection ring's projection (`ring::project_ring`) at `radius` around `feet`.
fn project(
    out: &mut Vec<EffectVertex>,
    decals: &WorldDecal<'_, '_>,
    feet: Vec3,
    radius: f32,
    angle: f32,
) {
    let (sin, cos) = angle.sin_cos();
    let vert = 2.0 * radius.min(6.0);
    let frame = DecalFrame {
        center: feet,
        sin,
        cos,
        min_x: -radius,
        max_x: radius,
        min_z: -radius,
        max_z: radius,
        min_y: -vert,
        max_y: vert,
    };
    decals.project(
        out,
        &frame,
        |p| ((vert - p.y.abs()) / (0.75 * vert)).clamp(0.0, 1.0),
        |x, z| frame.rect_uv(x, z),
    );
}

/// Draw each ring red, additive, on the selection ring's rung.
pub(super) fn push_stomp_rings(
    assets: Option<Res<StompRingAssets>>,
    rings: Option<Res<StompRings>>,
    cam: Query<Entity, With<WorldCamera>>,
    mut draw: benilla_world::particles::buffer::WorldEffectDraw,
) {
    let (Some(assets), Some(rings)) = (assets, rings) else {
        return;
    };
    let Ok(cam) = cam.single() else { return };
    for ring in rings.rings.values() {
        if ring.verts.is_empty() {
            continue;
        }
        let mut batch = draw
            .batch(cam, assets.texture.id())
            .additive()
            .anchored(ring.feet)
            .rung(
                benilla_world::sky_order::Rung::RING,
                benilla_world::sky_order::Rung::DECAL_RASTER,
            );
        batch.extend(ring.verts.iter().map(|v| EffectVertex {
            pos: v.pos,
            uv: v.uv,
            color: [
                RING_RED[0],
                RING_RED[1],
                RING_RED[2],
                v.color[3] * ring.level,
            ],
        }));
        batch.tris();
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn the_ring_brightens_as_the_stomp_nears() {
        let early = ring_level(0.0, 1.6);
        let late = (0..20)
            .map(|i| ring_level(1.5 + i as f32 * 0.005, 1.6))
            .fold(0.0, f32::max);
        assert!(early < late);
        assert!(early >= START_LEVEL * (1.0 - PULSE) - 1e-4);
        assert!(late <= 1.0);
    }
}
