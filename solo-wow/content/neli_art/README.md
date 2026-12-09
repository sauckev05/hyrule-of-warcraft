# Neli art scripts (backup)

Every script used to make or fix Neli's game files is kept here, and a zip of this folder is copied to the PC
(`E:\wow\New folder\Claude outputs\scripts\neli_scripts_backup.zip`) whenever one changes.

## Kept (current versions)
| Script | What it does |
| --- | --- |
| build_m2.py | Stage 2: writes Neli<Look>.m2 and its BLP pages from the rig (needs the full art workspace) |
| bake.py | Stage 1: UV layout and texture bake per look (needs the full art workspace) |
| neli_rig.py | Builds her rig and skin weights in Blender (needs the full art workspace) |
| neli_skin.py | Her mother's skin tone, 3D grain, gap filling |
| coat.py | The night coat geometry |
| bed_climb.py | The climb-into-bed clip |
| mouth_closed.py | Repaints her lips closed on the face paint |
| game_preview.py | Renders a model dump the way the game draws it (Blender `bpy`) |
| m2tool.py | Reads a built Neli M2 and dumps it for game_preview.py (no Rust needed) |
| texfix.py | Texture-only fixes on a built patch-N.MPQ: eye rim, gap filling, clean mip levels, overlay normals |
| blpmip.py | Decodes one mip level of each BLP, to preview how she looks at a distance |

## Early versions (for reference only)
`early/` holds the first versions of neli_rig.py, neli_anim.py and clips.py.

## Lost on 2026-12-09 (cloud workspace reset)
The rest of the art workspace was not backed up and is gone: the current neli_anim.py and clips.py, plush_play.py,
twirl_sleep.py, the render_<look>.py scene scripts, face_tex.py, eyes_move.py, eyelid.py, hair scripts, lantern.py,
choker.py, belt.py, the kid body/head sources and the baked pages (export/<look>/*.png, pieces.npz). Until they are
rebuilt, Neli can only be changed through texfix.py-style edits of the built files.
