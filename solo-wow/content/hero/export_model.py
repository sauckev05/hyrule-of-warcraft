# Export the hero's in-game look (HumanMaleHero.m2 from the installed patch-Z) as an OBJ with its textures: the
# geosets a naked Galahad with a cloak shows (body, hair style 6, bare face, hands, feet, ears, legs, the full
# cloak 1502), in the bind pose, and the body texture composed the way the 1.12 client does (skin, face, scalp,
# facial hair, underwear, each in its 256x256 region). Game files are read from a folder, never committed.
#   python3 export_model.py <HumanMaleHero.m2> <textures dir> <out dir> [cape texture] [underwear texture]
#   python3 export_model.py <HumanMaleHero.m2> --mesh-only <out dir>     (the mesh alone, no textures or materials)
# <textures dir> holds the Character\... paths as folders (Character/Human/...). No underwear texture: a plain
# stand-in is painted (the game's HumanMaleNakedPelvisSkin00_00.blp lives in texture.MPQ).
import os, struct, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SKIN, FACE, HAIR_STYLE, HAIR_COLOR = 0, 0, 6, 6
HAIR_GEOSET = 7                                   # CharHairGeosets: human male style 6
SHOWN = {0, HAIR_GEOSET, 101, 201, 301, 401, 501, 701, 1301, 1502}
# 1.12 character texture regions (x, y, w, h) on the 256x256 body texture
REGIONS = dict(arm_upper=(0, 0, 128, 64), arm_lower=(0, 64, 128, 64), hand=(0, 128, 128, 32),
               face_upper=(0, 160, 128, 32), face_lower=(0, 192, 128, 64), torso_upper=(128, 0, 128, 64),
               torso_lower=(128, 64, 128, 32), leg_upper=(128, 96, 128, 64), leg_lower=(128, 160, 128, 64),
               foot=(128, 224, 128, 32))


def load_m2(path):
    b = open(path, 'rb').read()
    assert b[:4] == b'MD20'
    u = lambda o: struct.unpack_from('<I', b, o)[0]
    nv, ov = u(0x44), u(0x48)
    V = np.frombuffer(b, dtype=np.dtype([('p', '<3f4'), ('w', 'u1', 4), ('j', 'u1', 4), ('n', '<3f4'),
                                         ('uv', '<2f4'), ('uv2', '<2f4')]), count=nv, offset=ov)
    ow = u(0x50)
    nI, oI, nT, oT, nP, oP, nS, oS, nU, oU, lod = struct.unpack_from('<11I', b, ow)
    look = np.frombuffer(b, '<u2', nI, oI).astype(int)
    tris = np.frombuffer(b, '<u2', nT, oT).astype(int)
    subs, cum = [], 0
    for k in range(nS):
        sid, lvl, sv, nvs, st, nt = struct.unpack_from('<6H', b, oS + 32 * k)
        start = st + 65536 * round((cum - st) / 65536)      # the 16-bit start wraps on big models
        subs.append(dict(id=sid, st=start, nt=nt))
        cum = start + nt
    ntex, otex = u(0x5C), u(0x60)
    ttype = [struct.unpack_from('<I', b, otex + 16 * i)[0] for i in range(ntex)]
    ntl, otl = u(0x94), u(0x98)
    tlook = struct.unpack_from('<%dH' % ntl, b, otl)
    tex_of = {}
    for k in range(nU):
        f = struct.unpack_from('<HHHHhHHHHHHH', b, oU + 24 * k)
        tex_of.setdefault(f[2], ttype[tlook[f[8]]])
    for k, s in enumerate(subs):
        s['ttype'] = tex_of.get(k, 1)
        s['tris'] = look[tris[s['st']:s['st'] + s['nt']]].reshape(-1, 3)
    return V, subs


def blp(texdir, rel):
    return Image.open(os.path.join(texdir, *rel.split('\\'))).convert('RGBA')


def paste(base, img, region):
    x, y, w, h = REGIONS[region]
    base.alpha_composite(img.resize((w, h), Image.LANCZOS), (x, y))


def standin_underwear():
    """a plain tan loincloth over the hips (a stand-in for the game's pelvis texture)"""
    im = Image.new('RGBA', (128, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    rng = np.random.default_rng(5)
    bottom = [(x, 26 + int(4 * np.sin(x / 7.0) + rng.integers(0, 3))) for x in range(0, 129, 4)]
    d.polygon([(0, 0), (128, 0)] + bottom[::-1], fill=(186, 140, 72, 255))
    for x, y in bottom:
        d.ellipse((x - 3, y - 3, x + 3, y + 1), fill=(150, 108, 52, 255))
    a = np.array(im).astype(float)
    a[..., :3] *= rng.uniform(0.9, 1.08, a.shape[:2])[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).filter(ImageFilter.SMOOTH)


def body_texture(texdir, underwear=None):
    base = blp(texdir, 'Character\\Human\\Male\\HumanMaleSkin00_%02d.blp' % SKIN)
    paste(base, blp(texdir, 'Character\\Human\\Male\\HumanMaleFaceLowerHero%02d_%02d.blp' % (FACE, SKIN)), 'face_lower')
    paste(base, blp(texdir, 'Character\\Human\\Male\\HumanMaleFaceUpperHero%02d_%02d.blp' % (FACE, SKIN)), 'face_upper')
    paste(base, blp(texdir, 'Character\\Human\\FacialLowerHairHeroNone.blp'), 'face_lower')
    paste(base, blp(texdir, 'Character\\Human\\FacialUpperHairHeroNone.blp'), 'face_upper')
    paste(base, blp(texdir, 'Character\\Human\\ScalpLowerHair02_%02d.blp' % HAIR_COLOR), 'face_lower')
    paste(base, blp(texdir, 'Character\\Human\\ScalpUpperHair02_%02d.blp' % HAIR_COLOR), 'face_upper')
    under = Image.open(underwear).convert('RGBA') if underwear else standin_underwear()
    paste(base, under, 'leg_upper')
    return base


def main(m2, texdir, out, cape=None, underwear=None):
    os.makedirs(out, exist_ok=True)
    V, subs = load_m2(m2)
    if texdir == '--mesh-only':
        return write_obj(os.path.join(out, 'galahad.obj'), V, subs, None)
    body_texture(texdir, underwear).convert('RGB').save(os.path.join(out, 'galahad_body.png'))
    blp(texdir, 'Character\\Human\\Hair02_%02d.blp' % HAIR_COLOR).save(os.path.join(out, 'galahad_hair.png'))
    if cape:
        Image.open(cape).convert('RGBA').save(os.path.join(out, 'galahad_cape.png'))
    else:
        Image.new('RGBA', (64, 64), (70, 70, 74, 255)).save(os.path.join(out, 'galahad_cape.png'))
    with open(os.path.join(out, 'galahad.mtl'), 'w') as f:
        for name in ('body', 'hair', 'cape'):
            f.write('newmtl %s\nKd 1 1 1\nKa 0 0 0\nKs 0 0 0\nd 1\nillum 1\nmap_Kd galahad_%s.png\n' % (name, name))
            if name != 'body':
                f.write('map_d galahad_%s.png\n' % name)
            f.write('\n')
    write_obj(os.path.join(out, 'galahad.obj'), V, subs, 'galahad.mtl')


MATS = {1: 'body', 6: 'hair', 2: 'cape'}


def write_obj(path, V, subs, mtl):
    mats = MATS
    used = [s for s in subs if s['id'] in SHOWN]
    keep = sorted({int(i) for s in used for i in s['tris'].ravel()})
    remap = {v: k + 1 for k, v in enumerate(keep)}
    P, N, UV = V['p'][keep], V['n'][keep], V['uv'][keep]
    with open(path, 'w') as f:
        f.write('# Galahad, the in-game hero model (HumanMaleHero.m2), bind pose. Y up, facing +Z, 1 unit = 1 yard.\n')
        if mtl:
            f.write('mtllib %s\n' % mtl)
        for p in P:                                   # model (x fwd, y left, z up) -> OBJ (y left->x, z up->y, x fwd->z)
            f.write('v %.5f %.5f %.5f\n' % (p[1], p[2], p[0]))
        for uv in UV:
            f.write('vt %.5f %.5f\n' % (uv[0], 1.0 - uv[1]))
        for n in N:
            f.write('vn %.5f %.5f %.5f\n' % (n[1], n[2], n[0]))
        for s in used:
            f.write('g %s\n' % ('cape' if s['id'] == 1502 else 'hair' if s['id'] == HAIR_GEOSET else 'body_%d' % s['id']))
            if mtl:
                f.write('usemtl %s\n' % mats.get(s['ttype'], 'body'))
            for t in s['tris']:
                a, b_, c = (remap[int(i)] for i in t)
                f.write('f %d/%d/%d %d/%d/%d %d/%d/%d\n' % (a, a, a, b_, b_, b_, c, c, c))
    print('geosets', sorted({s['id'] for s in used}), 'vertices', len(keep),
          'triangles', sum(len(s['tris']) for s in used),
          'materials', sorted({(s['id'], mats.get(s['ttype'], 'body')) for s in used}))


if __name__ == '__main__':
    main(*sys.argv[1:])
