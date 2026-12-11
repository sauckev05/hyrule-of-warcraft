Previews for manor_extras.py (storage room, lamps, roadside trees, removed trees):
  python3 dd_cache.py <manor dir> dd.json        # doodads near the manor and road -> meshes (flat colours by texture name)
  DD=dd.json EXTRA=dd_hook.py python3 rv_x.py <manor dir> <prefix> st_out,st_door,st_in_w,st_in_e,drive,road,road2,trees_rm
  python3 plan_map.py                            # top-down map: lamps, trees, removed trees, grass-free cells
Paths inside are the /tmp/v2 working layout used by manor_v2.py.
