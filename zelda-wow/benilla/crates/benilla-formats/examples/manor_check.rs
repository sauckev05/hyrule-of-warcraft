//! Load the Valemont Manor WMO through Benilla's own loaders: render submeshes, collision, water, textures.
use benilla_formats::*;
use std::path::Path;
fn main() -> anyhow::Result<()> {
    let args: Vec<String> = std::env::args().collect();
    let mut chain = Chain::open(Path::new(&args[1]))?;
    let root = &args[2];
    let subs = load_wmo(&mut chain, root)?;
    let tris: usize = subs.iter().map(|s| s.indices.len() / 3).sum();
    println!("render submeshes {} triangles {}", subs.len(), tris);
    let mut tex = std::collections::BTreeSet::new();
    for s in &subs { tex.insert(format!("{:?}", s.texture)); }
    println!("textures {}", tex.len());
    for t in tex.iter().take(5) { println!("  {t}"); }
    let col = load_wmo_collision_tris(&mut chain, root)?;
    println!("collision triangles {}", col.triangle_count());
    let rb = chain.read_file(root)?;
    let r = parse_wmo_root(&rb)?;
    println!("root parsed: groups {}", r.group_count());
    let stem = root.trim_end_matches(".wmo");
    for gi in 0..r.group_count() {
        let gb = chain.read_file(&format!("{stem}_{gi:03}.wmo"))?;
        let h = wmo_group_header(&gb).expect("header");
        let lq = wmo_group_liquid_mesh(&gb);
        println!("group {gi}: flags {:#x} liquid {:#x} water {}", h.flags, h.group_liquid, lq.map(|m| format!("{:?} {} tris", m.kind, m.indices.len()/3)).unwrap_or("-".into()));
    }
    Ok(())
}
