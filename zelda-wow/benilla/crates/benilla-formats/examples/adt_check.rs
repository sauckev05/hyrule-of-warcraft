//! Parse edited ADTs with Benilla's own terrain loader; dump the manor's placements and the island's heights.
use benilla_formats::*;
fn main() -> anyhow::Result<()> {
    for path in std::env::args().skip(1) {
        let bytes = std::fs::read(&path)?;
        let t = adt_to_tile_mesh(&bytes)?;
        eprintln!("{path}: chunks {} doodads {} wmos {}", t.chunks.len(), t.doodads.len(), t.wmos.len());
        for w in &t.wmos {
            if w.unique_id >= 0x56A1_0000 { println!("W {} {} {} {} {} {} {} {}", w.unique_id, w.position[0], w.position[1], w.position[2], w.rotation[0], w.rotation[1], w.rotation[2], w.model); }
        }
        for d in &t.doodads {
            if d.unique_id >= 0x56A1_0000 { println!("D {} {} {} {} {} {} {} {}", d.unique_id, d.position[0], d.position[1], d.position[2], d.rotation[1], d.scale, d.model, 0); }
        }
        for c in &t.chunks {
            for p in &c.positions { println!("H {} {} {}", p[0], p[1], p[2]); }
        }
    }
    Ok(())
}
