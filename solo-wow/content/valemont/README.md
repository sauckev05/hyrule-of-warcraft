# Valemont Manor (Stone Cairn Lake island, Elwynn)

The manor as built for the game: one WMO (`World\wmo\Azeroth\Buildings\Valemont\ValemontManor.wmo`, 9 groups:
the entrance hall and passages, the main house (Guild House B), Neli's wing (Guild House A), Lady Valemont's tower room,
stable, greenhouse, family crypt, the shore wall, the garden pond as MLIQ water), its gothic-purple textures, and the four
Elwynn tiles (Azeroth_33_48, 34_48, 33_49, 34_49) with the island flattened, its old doodads cleared, the manor placed
and 586 doodads (trees, flowers, fountains, furniture, chandeliers). Client: `Data\patch-V.MPQ`.

Server side: `maps\0004833/34.map`, `0004933/34.map` reshaped the same way (floors of the hall and ground floors on top);
the four `mmaps\*.mmtile` of the island are stubs (no navmesh there, so scripted moves go straight at the scripted
heights); originals kept beside them as `*.before-manor`. `zelda-sql/028_valemont_manor.sql`: Neli in her bedroom.

Pipeline (run in this order; working files in /tmp/wmo, game data staged from the PC):
1. `textures.py` – recolours + the hall's own textures (BLP2) and map.json
2. `manor_wmo.py` – runs `build_manor.py` (the approved concept scene, `concept7.py`, with real UVs, doodads, `rooms.py`
   furnishing from `interiors.py`) and writes the WMO root, groups and manor.json
3. `adt_edit.py` – the four ADTs and the server height tiles (run, then `manor_wmo.py`, then again: the second pass adds
   the paving where the ground is opened over the cellar stairs)
4. `coords.py` → coords.json; `build_valemont_sql.py` → 028 SQL; `pack_final.py` → patch-V.MPQ + server files
5. `preview_manor.py` renders the written files; Benilla's own loaders check them
   (`cargo +stable run --example manor_check|adt_check` in zelda-wow/benilla).
