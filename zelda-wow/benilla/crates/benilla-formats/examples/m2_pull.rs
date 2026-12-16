//! List chain files matching substrings, or pull files out to a folder (local tool, Blizzard data stays out of git).
//! `m2_pull <Data-dir> list <substr>...` | `m2_pull <Data-dir> get <outdir> <virt>...`
fn main() -> anyhow::Result<()> {
    let a: Vec<String> = std::env::args().collect();
    if a[1] == "atts" {
        for f in &a[2..] {
            let b = std::fs::read(f)?;
            for t in benilla_formats::parse_m2_attachments(&b)? {
                println!(
                    "{f} A {} {} {} {} {}",
                    t.id, t.bone, t.position[0], t.position[1], t.position[2]
                );
            }
        }
        return Ok(());
    }
    let mut chain = benilla_formats::Chain::open(std::path::Path::new(&a[1]))?;
    if a[2] == "list" {
        for e in chain.list()? {
            let n = format!("{} {}", e.name, e.size);
            let l = n.to_lowercase();
            if a[3..].iter().all(|s| l.contains(&s.to_lowercase())) {
                println!("{n}");
            }
        }
    } else {
        for v in &a[4..] {
            let b = chain.read_file(v)?;
            let f = v.rsplit('\\').next().unwrap();
            std::fs::write(format!("{}/{}", a[3], f), b)?;
        }
    }
    Ok(())
}
