Weapon concept renders (shape only; item textures live in texture.MPQ, not staged).
1. python3 -c "import m2x; m2x.extract(m2x.find('Glave_1H_DualBlade_D_01'),'/tmp/glaive/Glave_1H_DualBlade_D_01.npz')" (run from valemont/, same for D_01Left, A_01, B_01, C_01)
2. python3 glaive_render.py  -> /tmp/glaive/g1_pair.png, g2_3q.png, g3_cross.png, g4_lineup.png
Demon hunter glaives = ItemDisplayInfo 22672 / 22695 (Glave_1H_DualBlade_D_01 + Left, skin Glave_1H_DualBlade_D_01Black).
Andonisus (35152) and Atiesh's second blade (35151) share Sword_1H_Stratholme_D_02 / 1Hswd_02.
