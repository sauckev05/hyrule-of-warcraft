# Stage 1 of the game export: give every game piece of Neli a UV layout and bake its look (face paint, hair strands,
# trims, eyes, flush) into real textures. LOOK=day|court|sneak|night. Writes export/<look>/<page>.png and export/<look>/pieces.blend
import os, sys, math
exec(open('/home/claude/neli/neli_anim.py').read())
import bmesh, numpy as np
LOOKN = os.environ.get('LOOK', 'day'); OUT = '/home/claude/neli/export/' + LOOKN; os.makedirs(OUT, exist_ok=True)
RES = int(os.environ.get('BAKERES', '1024'))
# rest pose (identity bones), eyes open
G0 = [Matrix() for _ in range(NB)]; PROPS.update(coins=1.0, candy=1.0, blush=1.0, undershade=True); apply_pose(G0, 0.0, 0.0)
for o in bpy.data.objects:                                      # the separate pieces keep their rest placement
    pass
FACE_M = {3, 17}; HAIR_M = {4}                                  # skin and ears (slot 17 is the ear, or an unused lid slot)
if LOOKN == 'night': FACE_M = {3, NS['EAR_I']}                  # the night look's slot 17 is the coat: it bakes on the dress page, two-sided
def split_n(keep, name):
    o = OB.copy(); o.data = OB.data.copy(); o.name = name; bpy.context.collection.objects.link(o)
    bm = bmesh.new(); bm.from_mesh(o.data)
    src = bm.verts.layers.int.new('src')
    for v in bm.verts: v[src] = v.index
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index not in keep], context='FACES')
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bm.to_mesh(o.data); bm.free(); o.data.update(); return o
ALLM = {p.material_index for p in ME.polygons}
_ob = lambda names: [bpy.data.objects[n] for n in names if n in bpy.data.objects]
pieces = {'face': [split_n(FACE_M, 'g_face')] + _ob(['brow_l', 'brow_r', 'eye_rim', 'lids', 'lid_half', 'lid_low']) + [o for o in bpy.data.objects if o.name.startswith('irises') and o.type == 'MESH'],
          'hair': [split_n(HAIR_M, 'g_hair')],
          'dress': [split_n(ALLM - FACE_M - HAIR_M, 'g_dress')],
          'fx': _ob(['blush', 'undershade', 'coins', 'candy'])}
scn = bpy.context.scene; scn.render.engine = 'CYCLES'; scn.cycles.samples = 16; scn.cycles.device = 'CPU'
def deselect():
    for o in bpy.context.view_layer.objects: o.select_set(False)
for page, objs in pieces.items():
    for o in objs:                                              # pieces placed by matrix (eyes, lids, brows) are baked where they sit at rest
        o.hide_render = False
        if 'bake' not in o.data.uv_layers: o.data.uv_layers.new(name='bake')
        o.data.uv_layers.active = o.data.uv_layers['bake']
    deselect()
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.004, scale_to_bounds=False)
    bpy.ops.uv.pack_islands(margin=0.003, rotate=True)
    bpy.ops.object.mode_set(mode='OBJECT')
    for o in objs:                                              # materials still read their own UVs ('UVMap') for their textures
        o.data.uv_layers['bake'].active = True
        for uv in o.data.uv_layers:
            if uv.name != 'bake': uv.active_render = True
    img = bpy.data.images.new('bake_' + page, RES, RES, alpha=True); img.filepath_raw = OUT + '/' + page + '.png'; img.file_format = 'PNG'
    for o in objs:
        for m in o.data.materials:
            nt = m.node_tree; old = [n for n in nt.nodes if n.name == 'bake_target']
            for n in old: nt.nodes.remove(n)
            t = nt.nodes.new('ShaderNodeTexImage'); t.name = 'bake_target'; t.image = img
            uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'bake'; nt.links.new(uvn.outputs[0], t.inputs[0])
            nt.nodes.active = t
    deselect()
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    scn.render.bake.use_selected_to_active = False; scn.render.bake.margin = 6; scn.render.bake.target = 'IMAGE_TEXTURES'
    bpy.ops.object.bake(type='DIFFUSE', pass_filter={'COLOR'}, use_clear=True)
    col = np.array(img.pixels[:]).reshape(-1, 4).copy()
    # alpha: the irises, brows and flush are see-through at their edges
    alpha = np.ones(len(col))
    if page in ('face', 'fx'):
        saved = {}
        for o in objs:
            for m in o.data.materials:
                if m.name in saved: continue                    # a material shared by two pieces (left and right brow) is set up once
                nt = m.node_tree; out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL' and n.is_active_output)
                srcl = out.inputs['Surface'].links[0].from_socket; s = srcl.node; a_sock = None; a_val = 1.0
                if s.type == 'BSDF_PRINCIPLED':
                    if s.inputs['Alpha'].links: a_sock = s.inputs['Alpha'].links[0].from_socket
                    else: a_val = s.inputs['Alpha'].default_value
                elif s.type == 'MIX_SHADER' and s.inputs[1].links and s.inputs[1].links[0].from_node.type == 'BSDF_TRANSPARENT':
                    if s.inputs[0].links: a_sock = s.inputs[0].links[0].from_socket
                    else: a_val = s.inputs[0].default_value
                em = nt.nodes.new('ShaderNodeEmission'); em.name = 'bake_alpha'
                if a_sock is not None: nt.links.new(a_sock, em.inputs['Color'])
                else: em.inputs['Color'].default_value = (a_val, a_val, a_val, 1)
                saved[m.name] = (out, srcl); nt.links.new(em.outputs[0], out.inputs['Surface'])
        bpy.ops.object.bake(type='EMIT', use_clear=True)
        alpha = np.array(img.pixels[:]).reshape(-1, 4)[:, 0].copy()
        for o in objs:
            for m in o.data.materials:
                if m.name in saved:
                    out, srcl = saved[m.name]; m.node_tree.links.new(srcl, out.inputs['Surface'])
    col[:, 3] = np.clip(alpha, 0, 1)
    img.pixels[:] = col.ravel(); img.save()
    print('BAKED', page, [o.name for o in objs])
bpy.ops.wm.save_as_mainfile(filepath=OUT + '/pieces.blend')
print('DONE')
