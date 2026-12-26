//! Zelda of Warcraft: the weapon a raid boss knocked out of the hero's hands (the server's gameobject
//! [`THROWN_BLADE`], ZeldaRaidDisarmUpdate), made easy to find (user, 2026-12-25: it blended with the
//! ground; option C of solo-wow/tools/disarm_render/render_blade_mark.py). It wears a golden glow, a ring on
//! the ground and a tall pillar of light, and a golden arrow on the ground before the hero points to it,
//! wherever the camera looks. Only while the weapon can be taken - the boss staggered - which the server
//! tells by the object's level (1 lit, 0 dark; user, the same day: lit from the start it was too easy).

use bevy::asset::RenderAssetUsages;
use bevy::image::{ImageAddressMode, ImageFilterMode, ImageSampler, ImageSamplerDescriptor};
use bevy::prelude::*;
use bevy::render::render_resource::{Extent3d, TextureDimension, TextureFormat};

use crate::net::{Guid, ObjectStore, SelfPlayer};
use benilla_world::decal::{DecalFrame, WorldDecal};
use benilla_world::particles::buffer::{EffectVertex, WorldEffectDraw};
use benilla_world::sky_order::Rung;
use benilla_world::view::WorldCamera;

/// The blade's gameobject (zelda-sql/032_daggers.sql).
const THROWN_BLADE: u32 = 191_520;
const GOLD: [f32; 3] = [1.0, 0.80, 0.30];
const LIGHT: [f32; 3] = [1.0, 0.88, 0.50];
/// The ring's radius, the pillar's half width and height, the glow's half size (yards).
const RING_RADIUS: f32 = 2.5;
const PILLAR: Vec2 = Vec2::new(1.15, 13.0);
const GLOW: Vec2 = Vec2::new(2.2, 2.6);
/// The arrow: its middle this far before the hero, half its width and length, gone this near the blade.
const ARROW_AT: f32 = 3.4;
const ARROW_HALF: Vec2 = Vec2::new(0.75, 1.2);
const ARROW_HIDE: f32 = 6.0;
const TEXELS: u32 = 128;

#[derive(Resource)]
pub(super) struct ThrownBladeAssets {
    glow: Handle<Image>,
    ring: Handle<Image>,
    pillar: Handle<Image>,
    arrow: Handle<Image>,
}

/// What lies on the ground this frame, per blade: its feet and the ring; and the hero's arrow.
#[derive(Resource, Default)]
pub(super) struct ThrownBlades {
    blades: Vec<(Vec3, Vec<EffectVertex>)>,
    arrow: Vec<EffectVertex>,
    arrow_at: Vec3,
    level: f32,
}

/// A soft round glow at `(u, v)`, each -1..=1.
fn glow_alpha(u: f32, v: f32) -> f32 {
    (1.0 - u.hypot(v)).clamp(0.0, 1.0).powf(1.6)
}

/// Two circles, the outer the stronger, over a faint fill.
fn ring_alpha(u: f32, v: f32) -> f32 {
    let r = u.hypot(v);
    let band = |at: f32, half: f32| (1.0 - (r - at).abs() / half).clamp(0.0, 1.0);
    let fill = if r < 0.9 { 0.22 } else { 0.0 };
    (band(0.90, 0.07) * 1.5).min(1.0).max(band(0.64, 0.05) * 0.6).max(fill)
}

/// The pillar: brightest along its middle, fading upward (`v` = 0 at the foot, 1 at the top).
fn pillar_alpha(u: f32, v: f32) -> f32 {
    (1.0 - u.abs()).clamp(0.0, 1.0).powf(1.1) * (1.0 - v).clamp(0.0, 1.0).powf(0.8)
}

/// The arrow (`v` = 1 its tip): how far inside its outline a point lies, below 0 outside.
fn arrow_inside(u: f32, v: f32) -> f32 {
    // the head's sides run from the tip to the back corners; a notch is cut out of the back
    let side = (0.96 - v) / 1.92 * 0.96 - u.abs();
    let notch = v + 0.96 - (0.96 - u.abs()).max(0.0) * 0.55;
    side.min(notch)
}

fn paint(images: &mut Assets<Image>, texel: impl Fn(f32, f32) -> (f32, f32)) -> Handle<Image> {
    let mut data = Vec::with_capacity((TEXELS * TEXELS * 4) as usize);
    for y in 0..TEXELS {
        for x in 0..TEXELS {
            let at = |i: u32| (i as f32 + 0.5) / TEXELS as f32 * 2.0 - 1.0;
            let (shade, alpha) = texel(at(x), at(y));
            let s = (shade.clamp(0.0, 1.0) * 255.0) as u8;
            // the border stays clear: nothing smears past the quad's edge
            let edge = x == 0 || y == 0 || x == TEXELS - 1 || y == TEXELS - 1;
            let a = if edge { 0 } else { (alpha.clamp(0.0, 1.0) * 255.0) as u8 };
            data.extend([s, s, s, a]);
        }
    }
    let mut image = Image::new(
        Extent3d {
            width: TEXELS,
            height: TEXELS,
            depth_or_array_layers: 1,
        },
        TextureDimension::D2,
        data,
        TextureFormat::Rgba8Unorm,
        RenderAssetUsages::RENDER_WORLD,
    );
    image.sampler = ImageSampler::Descriptor(ImageSamplerDescriptor {
        address_mode_u: ImageAddressMode::ClampToEdge,
        address_mode_v: ImageAddressMode::ClampToEdge,
        mag_filter: ImageFilterMode::Linear,
        min_filter: ImageFilterMode::Linear,
        ..default()
    });
    images.add(image)
}

pub(super) fn setup_thrown_blade(mut commands: Commands, mut images: ResMut<Assets<Image>>) {
    let assets = ThrownBladeAssets {
        glow: paint(&mut images, |u, v| (1.0, glow_alpha(u, v))),
        ring: paint(&mut images, |u, v| (1.0, ring_alpha(u, v))),
        pillar: paint(&mut images, |u, v| (1.0, pillar_alpha(u, (v + 1.0) * 0.5))),
        // a dark outline, so it shows on bright ground too
        arrow: paint(&mut images, |u, v| {
            let inside = arrow_inside(u, v);
            (if inside > 0.07 { 1.0 } else { 0.42 }, inside * 24.0)
        }),
    };
    commands.insert_resource(assets);
    commands.init_resource::<ThrownBlades>();
}

fn is_thrown_blade(guid: u64) -> bool {
    (guid >> 48) as u16 == benilla_protocol::guid::HIGH_GAMEOBJECT
        && benilla_protocol::guid::entry(guid) == Some(THROWN_BLADE)
}

/// The arrow's frame on the ground before `hero`, its length along the way to `blade`; `None` near it.
fn arrow_frame(hero: Vec3, blade: Vec3) -> Option<DecalFrame> {
    let to = Vec2::new(blade.x - hero.x, blade.z - hero.z);
    if to.length() < ARROW_HIDE {
        return None;
    }
    let dir = to.normalize();
    Some(DecalFrame {
        center: hero + Vec3::new(dir.x, 0.0, dir.y) * ARROW_AT,
        // the frame's z runs along `dir` (DecalFrame::in_frame)
        sin: dir.x,
        cos: dir.y,
        min_x: -ARROW_HALF.x,
        max_x: ARROW_HALF.x,
        min_z: -ARROW_HALF.y,
        max_z: ARROW_HALF.y,
        min_y: -3.0,
        max_y: 3.0,
    })
}

pub(super) fn update_thrown_blades(
    state: Option<ResMut<ThrownBlades>>,
    objects: Query<(&Guid, &Transform, &ObjectStore)>,
    hero: Query<&Transform, With<SelfPlayer>>,
    decals: WorldDecal,
    time: Res<Time>,
) {
    let Some(mut state) = state else { return };
    let state = &mut *state;
    state.arrow.clear();
    state.level = 0.85 + 0.15 * (time.elapsed_secs() * 3.0).sin();
    let mut old = std::mem::take(&mut state.blades);
    for (guid, transform, store) in &objects {
        if !is_thrown_blade(guid.0) || store.0.gameobject_level() == 0 {
            continue;
        }
        let feet = transform.translation;
        // the ring is projected once; again while the ground under it is still streaming in
        let ring = match old.iter().position(|(at, v)| at.distance_squared(feet) < 0.01 && !v.is_empty()) {
            Some(i) => old.swap_remove(i).1,
            None => {
                let mut ring = Vec::new();
                let frame = DecalFrame {
                    center: feet,
                    sin: 0.0,
                    cos: 1.0,
                    min_x: -RING_RADIUS,
                    max_x: RING_RADIUS,
                    min_z: -RING_RADIUS,
                    max_z: RING_RADIUS,
                    min_y: -3.0,
                    max_y: 3.0,
                };
                decals.project(&mut ring, &frame, |_| 1.0, |x, z| frame.rect_uv(x, z));
                ring
            }
        };
        state.blades.push((feet, ring));
    }
    let Ok(hero) = hero.single() else { return };
    let at = hero.translation;
    let nearest = state
        .blades
        .iter()
        .map(|(feet, _)| *feet)
        .min_by(|a, b| a.distance_squared(at).total_cmp(&b.distance_squared(at)));
    if let Some(frame) = nearest.and_then(|blade| arrow_frame(at, blade)) {
        state.arrow_at = frame.center;
        decals.project(&mut state.arrow, &frame, |_| 1.0, |x, z| frame.rect_uv(x, z));
    }
}

/// Two triangles standing at `center`, `right` and `up` half its size; `v` 0 at the foot.
fn standing(center: Vec3, right: Vec3, up: Vec3, color: [f32; 4]) -> [EffectVertex; 6] {
    let at = |u: f32, v: f32| EffectVertex {
        pos: (center + right * (u * 2.0 - 1.0) + up * (v * 2.0 - 1.0)).to_array(),
        uv: [u, v],
        color,
    };
    [
        at(0.0, 0.0),
        at(1.0, 0.0),
        at(1.0, 1.0),
        at(0.0, 0.0),
        at(1.0, 1.0),
        at(0.0, 1.0),
    ]
}

fn tinted(c: [f32; 3], alpha: f32) -> [f32; 4] {
    [c[0], c[1], c[2], alpha]
}

pub(super) fn push_thrown_blades(
    assets: Option<Res<ThrownBladeAssets>>,
    state: Option<Res<ThrownBlades>>,
    cam: Query<(Entity, &GlobalTransform), With<WorldCamera>>,
    mut draw: WorldEffectDraw,
) {
    let (Some(assets), Some(state)) = (assets, state) else {
        return;
    };
    if state.blades.is_empty() {
        return;
    }
    let Ok((cam, view)) = cam.single() else { return };
    let decal = |v: &EffectVertex, alpha: f32| EffectVertex {
        pos: v.pos,
        uv: v.uv,
        color: tinted(GOLD, v.color[3] * alpha),
    };
    for (feet, ring) in &state.blades {
        if !ring.is_empty() {
            let mut batch = draw
                .batch(cam, assets.ring.id())
                .alpha()
                .anchored(*feet)
                .rung(Rung::RING, Rung::DECAL_RASTER);
            batch.extend(ring.iter().map(|v| decal(v, state.level)));
            batch.tris();
        }
        // the pillar turns about its own height to face the camera; the glow faces it outright
        let to_cam = view.translation() - *feet;
        let flat = Vec3::new(to_cam.x, 0.0, to_cam.z).normalize_or(Vec3::Z);
        let across = Vec3::Y.cross(flat) * PILLAR.x;
        let half = Vec3::Y * (PILLAR.y * 0.5);
        let mut batch = draw
            .batch(cam, assets.pillar.id())
            .alpha()
            .anchored(*feet);
        batch.vertices(&standing(*feet + half, across, half, tinted(LIGHT, 0.75 * state.level)));
        batch.tris();
        let mut batch = draw
            .batch(cam, assets.glow.id())
            .additive()
            .anchored(*feet + flat);
        batch.vertices(&standing(
            *feet + Vec3::Y * 1.2,
            *view.right() * GLOW.x,
            *view.up() * GLOW.y,
            tinted(GOLD, 0.6 * state.level),
        ));
        batch.tris();
    }
    if !state.arrow.is_empty() {
        let mut batch = draw
            .batch(cam, assets.arrow.id())
            .alpha()
            .anchored(state.arrow_at)
            .rung(Rung::RETICLE, Rung::DECAL_RASTER);
        batch.extend(state.arrow.iter().map(|v| decal(v, 0.95)));
        batch.tris();
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn only_the_thrown_blade_is_marked() {
        let guid = |entry: u64| (0xF110u64 << 48) | (entry << 24) | 7;
        assert!(is_thrown_blade(guid(191_520)));
        assert!(!is_thrown_blade(guid(179_562)));
        assert!(!is_thrown_blade((0xF130u64 << 48) | (191_520 << 24) | 7));
    }

    #[test]
    fn the_arrow_points_at_the_blade() {
        let hero = Vec3::new(10.0, 2.0, -4.0);
        for blade in [Vec3::new(35.0, 2.0, -4.0), Vec3::new(10.0, 0.0, -29.0), Vec3::new(-8.0, 5.0, 14.0)] {
            let f = arrow_frame(hero, blade).unwrap();
            // a point nearer the blade lies nearer the texture's tip, v = 1
            let dir = (blade - hero).with_y(0.0).normalize();
            let v = |p: Vec3| {
                let (dx, dz) = (p.x - f.center.x, p.z - f.center.z);
                f.rect_uv(dx * f.cos - dz * f.sin, dz * f.cos + dx * f.sin)[1]
            };
            assert!((v(f.center + dir * ARROW_HALF.y) - 1.0).abs() < 1e-3);
            assert!(v(f.center - dir * ARROW_HALF.y).abs() < 1e-3);
        }
        assert!(arrow_frame(hero, hero + Vec3::X * 3.0).is_none());
    }

    #[test]
    fn the_shapes_are_clear_at_their_edges() {
        assert!(arrow_inside(0.0, 0.8) > 0.0 && arrow_inside(0.0, -0.95) < 0.0);
        assert!(arrow_inside(0.8, 0.5) < 0.0 && arrow_inside(0.8, -0.85) > 0.0);
        assert_eq!(glow_alpha(1.0, 0.0), 0.0);
        assert_eq!(ring_alpha(1.0, 0.0), 0.0);
        assert_eq!(pillar_alpha(0.0, 1.0), 0.0);
    }
}
