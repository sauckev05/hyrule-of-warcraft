//! Runs one addon file on the client's own interface engine with no game: copy to benilla-ui/examples/ and
//! `cargo run -p benilla-ui --example addon_shot -- <ui dir> <advances.tsv> <items.tsv> <addon.lua> <steps> <out prefix>`.
//! steps, one per line: `lua <chunk>`, `say <system message>`, `tick <seconds>`, `click <x> <y>`, `shot <name>`.
use benilla_ui::script::{ItemTemplateView, MerchantItem, MerchantState, MeasureRequest, QuadContent, ScriptValue, TexCoords, TextMeasure, UiScript, UnitState};
use std::{collections::HashMap, fmt::Write as _, fs};

struct Friz(HashMap<char, f32>);
impl Friz {
    fn width(&self, t: &str, size: f32) -> f32 {
        t.chars().map(|c| (self.0.get(&c).copied().unwrap_or(0.5) * size).round()).sum()
    }
}
impl TextMeasure for Friz {
    fn measure(&mut self, r: &MeasureRequest) -> (f32, f32, f32) {
        let size = r.height.unwrap_or(12.0);
        let natural = self.width(&r.text, size);
        let (mut rows, mut widest) = (1, natural);
        if let Some(max) = r.wrap_width.filter(|m| *m > 0.0 && natural > *m) {
            let mut line = String::new();
            widest = max;
            for w in r.text.split(' ') {
                let next = if line.is_empty() { w.to_string() } else { format!("{line} {w}") };
                if self.width(&next, size) > max && !line.is_empty() {
                    rows += 1;
                    line = w.to_string();
                } else {
                    line = next;
                }
            }
        }
        (widest, rows as f32 * size * 1.1, natural)
    }
}

fn main() {
    let a: Vec<String> = std::env::args().collect();
    let ui = |n: &str| fs::read(format!("{}/{n}", a[1])).ok();
    let mut s = UiScript::new().unwrap();
    s.set_screen_size(1365.0, 768.0);
    let adv = fs::read_to_string(&a[2]).unwrap().lines().filter_map(|l| {
        let (c, w) = l.split_once('\t')?;
        Some((char::from_u32(c.parse().ok()?)?, w.parse().ok()?))
    }).collect();
    s.set_text_measurer(Box::new(Friz(adv)));
    s.run_chunk_named(&ui("GlobalStrings.lua").unwrap(), "@GlobalStrings.lua").unwrap();
    s.run("UIParent = CreateFrame('Frame','UIParent') UIParent:SetAllPoints() UISpecialFrames = {} \
           function HideUIPanel(f) f:Hide() end function ChatFrame_OnEvent() end function GameTooltip_OnHide() end \
           WorldMapFrame = CreateFrame('Frame','WorldMapFrame',UIParent) WorldMapFrame:SetAllPoints() WorldMapFrame:SetFrameStrata('FULLSCREEN') WorldMapFrame:Hide() \
           local t = WorldMapFrame:CreateTexture(nil,'BACKGROUND') t:SetTexture(0.55,0.47,0.33) t:SetAllPoints() \
           WorldMapButton = CreateFrame('Button','WorldMapButton',WorldMapFrame) WorldMapButton:SetAllPoints() \
           WorldMapDetailFrame = CreateFrame('Frame','WorldMapDetailFrame',WorldMapFrame) WorldMapDetailFrame:SetWidth(1002) WorldMapDetailFrame:SetHeight(668) WorldMapDetailFrame:SetPoint('CENTER',0,0) \
           local mc, mz = 0, 0 function GetMapZones(c) return 'Badlands', 'Burning Steppes', 'Eastern Plaguelands' end function SetMapZoom(c, z) mc, mz = c, z end \
           function GetCurrentMapContinent() return mc end function GetCurrentMapZone() return mz end function ShowUIPanel(f) f:Show() end tinsert = table.insert \
           UIPanelWindows = {} MerchantFrame = CreateFrame('Frame','MerchantFrame',UIParent) MerchantFrame:SetWidth(10) MerchantFrame:SetHeight(10) \
           MerchantFrame:Hide() MerchantFrame:SetScript('OnHide', function() CloseMerchant() end)").unwrap();
    for f in ["Fonts.xml", "UIPanelTemplates.lua", "UIPanelTemplates.xml", "MoneyFrame.xml", "GameTooltip.xml"] {
        let bytes = ui(f).unwrap();
        if f.ends_with(".lua") {
            s.run_chunk_named(&bytes, f).unwrap();
            continue;
        }
        let doc = benilla_ui::framexml::parse(&benilla_ui::source::decode(&bytes)).unwrap();
        let rep = benilla_ui::loader::load_in(&s, &doc, f, &|n: &str| ui(n.rsplit(['\\', '/']).next().unwrap()));
        if !rep.errors.is_empty() { println!("{f}: {:?}", rep.errors.iter().take(3).collect::<Vec<_>>()); }
    }
    println!("before the addon: {:?}", s.take_errors().len());
    s.set_unit("player", Some(UnitState { exists: true, name: Some("Galahad".into()), level: 58, ..UnitState::default() }));
    s.set_money(12_483_560);
    let mut items = HashMap::new();
    for l in fs::read_to_string(&a[3]).unwrap().lines() {
        let f: Vec<&str> = l.split('\t').collect();
        items.insert(f[0].parse::<u32>().unwrap(), ItemTemplateView {
            name: f[1].into(), quality: f[2].parse().unwrap(), stackable: 1, allowable_class: -1, allowable_race: -1,
            icon: Some(format!("Interface\\Icons\\{}", f[3])),
            spell_triggers: if f.len() > 4 && !f[4].is_empty() { vec![(1, 1, f[4].into())] } else { vec![] },
            ..Default::default() });
    }
    // several addon files, separated by commas
    for f in a[4].split(',') {
        s.run_chunk_named(&fs::read(f).unwrap(), &format!("@{}", f.rsplit('/').next().unwrap())).unwrap();
    }
    for step in fs::read_to_string(&a[5]).unwrap().lines() {
        let (what, rest) = step.split_once(' ').unwrap_or((step, ""));
        match what {
            "lua" => match s.eval::<Option<String>>(rest) { Ok(Some(v)) => println!("  = {v}"), Ok(None) => (), Err(e) => println!("LUA {e}") },
            "say" => s.fire_event("CHAT_MSG_SYSTEM", vec![ScriptValue::Str(rest.into())]),
            "tick" => { s.tick(rest.parse().unwrap()); }
            "items" => for id in s.take_item_stat_asks() { if let Some(v) = items.get(&id) { s.set_item_template(id, v.clone()); } },
            // a vendor: lines of entry, name, icon, price, pack, left, stack; `repair` mends; an entry 0 is something sold to him
            "merchant" => {
                let mut m = MerchantState { can_repair: rest.ends_with(" repair"), ..Default::default() };
                for l in fs::read_to_string(rest.trim_end_matches(" repair")).unwrap().lines() {
                    let f: Vec<&str> = l.split('\t').collect();
                    let item = MerchantItem {
                        name: Some(f[1].into()), texture: Some(format!("Interface\\Icons\\{}", f[2])), price: f[3].parse().unwrap(),
                        quantity: f[4].parse().unwrap(), num_available: f[5].parse().unwrap(), item_id: f[0].parse().unwrap(),
                        link: Some(format!("|cffffffff|Hitem:{}:0:0:0|h[{}]|h|r", f[0], f[1])), max_stack: f[6].parse().ok(), ..Default::default() };
                    if f[0] == "0" { m.buyback.push(item) } else { m.items.push(item) }
                }
                if m.can_repair { s.set_repair_all_cost(12_345) }
                s.set_merchant(Some(m));
                s.run("MerchantFrame:Show()").unwrap();
                s.fire_event("MERCHANT_SHOW", vec![]);
            }
            "npc" => s.set_unit("npc", Some(UnitState { exists: true, name: Some(rest.into()), ..UnitState::default() })),
            "money" => { s.set_money(rest.parse().unwrap()); s.fire_event("PLAYER_MONEY", vec![]); }
            "click" => {
                let (x, y) = rest.split_once(' ').unwrap();
                let (x, y) = (x.parse().unwrap(), 768.0 - y.parse::<f32>().unwrap());
                s.resolve(); s.mouse_move(x, y); s.mouse_button(x, y, "LeftButton", true); s.mouse_button(x, y, "LeftButton", false);
            }
            "shot" => {
                s.resolve();
                let mut out = String::new();
                for q in s.extract() {
                    let Some(r) = q.rect else { continue };
                    let c = q.clip.map(|c| format!("{},{},{},{}", c.left, c.top, c.right, c.bottom)).unwrap_or_default();
                    let _ = write!(out, "{}\t{}\t{}\t{}\t{}\t{c}\t", r.left, r.top, r.right, r.bottom, q.alpha);
                    match q.content {
                        QuadContent::Texture { path, color, tex_coords, .. } => {
                            let uv = tex_coords.map(|t: TexCoords| format!("{:?}", t.edges())).unwrap_or_default();
                            let _ = writeln!(out, "tex\t{}\t{:?}\t{uv}", path.unwrap_or_default(), color.unwrap_or([1.0; 4]));
                        }
                        QuadContent::Text { text, color, justify_h, font_height, .. } => {
                            let _ = writeln!(out, "text\t{}\t{:?}\t{justify_h:?}\t{}", text.unwrap_or_default(), color.unwrap_or([1.0; 4]), font_height.unwrap_or(12.0));
                        }
                        _ => { let _ = writeln!(out, "other"); }
                    }
                }
                fs::write(format!("{}{rest}.tsv", a[6]), out).unwrap();
            }
            _ => {}
        }
        for (row, n) in s.take_merchant_buys() { println!("BUYS row {row} x{n}"); }
        for row in s.take_merchant_buybacks() { println!("BUYS BACK {row}"); }
        if s.take_merchant_close() { println!("CLOSES the shop"); }
        for c in s.take_chat_sends() { println!("SAYS {}", c.text); }
        for e in s.take_errors() { println!("ERROR after `{}`: {e}", &step[..step.len().min(60)]); }
    }
}
