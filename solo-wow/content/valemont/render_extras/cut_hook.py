import bmesh
for _o in list(bpy.data.objects):
    if _o.type == 'MESH' and _o.name.startswith('manor'):
        _bm = bmesh.new(); _bm.from_mesh(_o.data)
        bmesh.ops.bisect_plane(_bm, geom=_bm.verts[:] + _bm.edges[:] + _bm.faces[:], plane_co=(0, 0, float(os.environ['CUT'])), plane_no=(0, 0, 1), clear_outer=True)
        _bm.to_mesh(_o.data); _bm.free()
if os.environ.get('DD'): exec(open('/tmp/v2/dd_hook.py').read())
