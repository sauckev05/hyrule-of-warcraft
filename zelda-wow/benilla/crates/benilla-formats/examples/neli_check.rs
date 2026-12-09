//! Read a loose M2 file the way the client does and dump what it sees: submeshes (mesh, skin, texture,
//! blend), skeleton, sequences with their bone keys, and each batch's alpha at sampled times.
//! `cargo run -p benilla-formats --example neli_check -- <file.m2> <out.txt> [blp...]`

use std::fmt::Write as _;

fn main() -> anyhow::Result<()> {
    let args: Vec<String> = std::env::args().collect();
    let bytes = std::fs::read(&args[1])?;
    let mut o = String::new();
    let subs = benilla_formats::parse_m2_render_submeshes(&bytes, "Creature\\Neli", &[])?;
    let skel = benilla_formats::parse_m2_skeleton(&bytes)?;
    let anims = benilla_formats::parse_m2_animations(&bytes);
    let lookup = benilla_formats::parse_m2_animation_lookup(&bytes)?;
    let atts = benilla_formats::parse_m2_attachments(&bytes)?;
    eprintln!("submeshes {} bones {} sequences {} lookup {} attachments {}", subs.len(), skel.bones.len(), anims.len(), lookup.len(), atts.len());
    for (i, b) in skel.bones.iter().enumerate() {
        writeln!(o, "B {i} {} {} {} {} {}", b.parent, b.pivot[0], b.pivot[1], b.pivot[2], b.key_bone)?;
    }
    for (si, s) in subs.iter().enumerate() {
        writeln!(o, "S {si} {:?} {:?} {} {} {} {} additive={} billboard={} welded={}", s.texture, s.blend, s.two_sided, s.positions.len(), s.indices.len(), s.alpha_anim.is_some(), s.additive, s.billboard.is_some(), s.welded_billboard)?;
        for k in 0..s.positions.len() {
            let p = s.positions[k]; let uv = s.uvs[k]; let j = s.joints[k]; let w = s.weights[k];
            let n = s.normals.get(k).copied().unwrap_or([0.0, 0.0, 1.0]);
            writeln!(o, "V {} {} {} {} {} {} {} {} {} {} {} {} {} {} {} {}", p[0], p[1], p[2], uv[0], uv[1], j[0], j[1], j[2], j[3], w[0], w[1], w[2], w[3], n[0], n[1], n[2])?;
        }
        let ix: Vec<String> = s.indices.iter().map(|x| x.to_string()).collect();
        writeln!(o, "I {}", ix.join(" "))?;
        if let Some(a) = &s.alpha_anim {
            for (q, an) in anims.iter().enumerate() {
                let vals: Vec<String> = (0..=20).map(|k| format!("{:.3}", a.sample(Some(an.seq_index), an.duration * k as f32 / 20.0, 0.0))).collect();
                writeln!(o, "A {si} {q} {}", vals.join(" "))?;
            }
        }
    }
    for (q, a) in anims.iter().enumerate() {
        writeln!(o, "Q {q} {} {} {} {} {}", a.anim_id, a.seq_index, a.duration, a.looping, a.move_speed)?;
        for bk in &a.bones {
            let f = |v: &[(f32, [f32; 3])]| v.iter().map(|(t, x)| format!("{t}:{},{},{}", x[0], x[1], x[2])).collect::<Vec<_>>().join(" ");
            let r = bk.rotation.iter().map(|(t, x)| format!("{t}:{},{},{},{}", x[0], x[1], x[2], x[3])).collect::<Vec<_>>().join(" ");
            writeln!(o, "T {} {}", bk.bone, f(&bk.translation))?;
            writeln!(o, "R {} {}", bk.bone, r)?;
            writeln!(o, "C {} {}", bk.bone, f(&bk.scale))?;
        }
    }
    std::fs::write(&args[2], o)?;
    for p in &args[3..] {
        let d = benilla_blp::decode(&std::fs::read(p)?).map_err(|e| anyhow::anyhow!("{p}: {e}"))?;
        eprintln!("blp {p}: {}x{} mips {}", d.width, d.height, d.mips.len());
        let m = &d.mips[0];
        let img = image::RgbaImage::from_raw(m.width, m.height, m.rgba.clone()).ok_or_else(|| anyhow::anyhow!("mip0"))?;
        img.save(format!("{p}.png"))?;
    }
    Ok(())
}
