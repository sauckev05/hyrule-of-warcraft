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
| texfix.py | Texture-only fixes on a built patch-N.MPQ: eye rim, gap filling, clean mip levels, overlay normals (skips Blush and Glow pages, and any page its pieces barely cover) |
| fix_brows.py | `fix_brows.py in.m2 out.m2`: keeps the eyebrows on the face in every animation (refits their keys to the skin) |
| fix_twirl.py | `fix_twirl.py in.m2 out.m2 [aid=113]`: holds both arms in their hands-together pose through the twirl's spin |
| blpmip.py | Decodes one mip level of each BLP, to preview how she looks at a distance |

## Rebuilt toolchain: edit a built model in Blender (Neli, and Vanessa on Neli's skeleton)
| Script | What it does |
| --- | --- |
| m2io.py | Reads and writes Neli-style v256 M2 files completely (bones, keys, batches, colours, transparency, attachments, camera). `python3 m2io.py X.m2` checks a byte-exact round trip |
| blender_import.py | M2 -> .blend: armature 'Rig' (bones b000..., rest at the pivots, no rotation, so pose keys are the file's keys), one skinned mesh per batch, one Action per sequence, the rest in the text block 'm2_extra' |
| blender_export.py | .blend -> M2: bones, every Action with m2_aid, every mesh with m2_batch (four strongest vertex groups per vertex) |

Checked on all four looks (2026-12-09): M2 -> Blender -> M2 gives the same model (bones, every key, weights, UVs,
batches; normals within 0.006, Blender's own precision), and Blender's pose equals the game's skinning exactly.

### Making Vanessa from Neli
1. `python3 blender_import.py NeliDay.m2 vanessa.blend <folder with Neli's .blp>`
2. In vanessa.blend: give her own meshes (triangles; vertex groups named b### for the bones; a 'UVMap'; copy the
   m2_batch / m2_mesh / m2_unit properties from the Neli batch each replaces), rename the textures in 'm2_extra'
   (Creature\\Vanessa\\...), and keep or edit any Action (pose bones are keyed directly).
3. `python3 blender_export.py vanessa.blend Vanessa.m2`, BLP pages with texfix.py's blp_dxt (box mips, gaps filled).
4. Pack and register like content/build_neli.py does for Neli (its own patch MPQ + CreatureModelData/DisplayInfo rows).

## Early versions (for reference only)
`early/` holds the first versions of neli_rig.py, neli_anim.py and clips.py.

## Lost on 2026-12-09 (cloud workspace reset)
The rest of the art workspace was not backed up and is gone: the current neli_anim.py and clips.py, plush_play.py,
twirl_sleep.py, the render_<look>.py scene scripts, face_tex.py, eyes_move.py, eyelid.py, hair scripts, lantern.py,
choker.py, belt.py, the kid body/head sources and the baked pages (export/<look>/*.png, pieces.npz). Until they are
rebuilt, Neli can only be changed through texfix.py-style edits of the built files.
