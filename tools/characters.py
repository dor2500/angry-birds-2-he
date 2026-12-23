"""characters.py : puts the cartoon characters (art/*.png) in place of the pigs.

The game's pigs are skinned meshes: flat pieces, each moved by one bone. We keep the skeleton,
the animations and the physics, and give the mesh new pieces cut from our own sheet.
The minion prefab is shared by all sizes, so it is cloned once for the small and once for the large pig.
"""
import copy, os, struct, sys
import numpy as np
from PIL import Image, ImageChops, ImageEnhance
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import art

PLAIN = 4170                       # the game's own "plain texture" shader (the pigs' shader only mixes three colours)
MINION, KING, MOUST, CHEF = 2624, 2623, 2625, 2621
BY_NUMBER = {'0000': 'smirk', '0004': 'angry', '0007': 'small_oh', '0010': 'scared', '0011': 'sad', '0017': 'small_oh', '0026': 'shout',
             '0036': 'grin', '0038': 'wide', '0048': 'angry', '0051': 'oh', '0053': 'smile', '0058': 'smile', '0060': 'smile', '0064': 'laugh',
             '0099': 'laugh', '0108': 'scared', '0118': 'wide', '0127': 'scared', '0135': 'lip', '0144': 'laugh'}
BY_NUMBER2 = {'0001': 'smirk', '0002': 'smile', '0003': 'grin', '0004': 'laugh', '0005': 'small_oh', '0006': 'smirk', '0007': 'oh',
              '0008': 'wide', '0009': 'sad', '0010': 'angry', '0011': 'scared', '0012': 'shout'}
EYES4 = {'Blink1': 'eye_1', 'Blink2': 'eye_2', 'Blink3': 'eye_3', 'Closed': 'eye_closed', 'Open': 'eye_open'}
EYES3 = {'Blink1': 'eye_2', 'Blink2': 'eye_3', 'Open': 'eye_open'}
EYES2 = {'Blink1': 'eye_3', 'Open': 'eye_open'}
# mesh -> (a renderer that uses it, scale from head space, centre x, layer depths head/eye/pupil/over/brow/mouth/nose, tables)
RIGS = {
    MINION: (272130, .00372, 0, (0, .67, .71, .73, .75, .79, .96), BY_NUMBER, EYES4),
    KING: (272146, .0089, 0, (-.7, .72, .75, .76, .77, 1.73, 1.8), BY_NUMBER, EYES3),
    MOUST: (272132, .0057, .02, (0, .8, .86, .87, .9, 1.2, 1.3), BY_NUMBER2, EYES2),
    CHEF: (272144, .0053, 0, (0, .8, .86, .87, .9, 1.0, 1.02), BY_NUMBER2, EYES2),
}
# 2D pictures: texture id -> (character, mouth, eyes, extra picture on top)
FLAT = {
    1477: ('bengvir', 'small_oh', 'open'), 1156: ('lapid', 'scared', 'open'), 1611: ('gantz', 'sad', 'open'), 1971: ('bibi', 'smirk', '1'),
    2467: ('bibi', 'scared', 'open'), 1817: ('bibi', 'smirk', '1', 'crown'), 1165: ('bibi', 'grin', 'open', 'crown'), 1415: ('bibi', 'grin', 'open', 'crown'),
    2255: ('bibi', 'sad', '3', 'crown'), 1296: ('bibi', 'smirk', '1', 'square'), 2074: ('bibi', 'laugh', 'open', 'hat'),
    2531: ('bengvir', 'laugh', 'open'), 2134: ('lapid', 'small_oh', 'open'), 1377: ('gantz', 'scared', 'open'), 1361: ('bengvir', 'shout', 'open'),
    2180: ('lapid', 'oh', 'open'), 1371: ('gantz', 'sad', 'open'), 1545: ('bengvir', 'sad', 'open'), 1138: ('lapid', 'scared', '2'),
    1918: ('gantz', 'shout', '1'), 2503: ('bengvir', 'shout', 'open'), 1962: ('lapid', 'small_oh', 'open'), 1513: ('gantz', 'scared', 'open'),
    1325: ('lapid', 'shout', 'open'), 2479: ('gantz', 'sad', '3'), 1920: ('bengvir', 'smirk', 'open'), 864: ('lapid', 'smile', 'open'),
    1911: ('bengvir', 'sad', '3'), 1449: ('bengvir', 'scared', '1'), 1458: ('bengvir', 'smirk', '3'), 1877: ('bengvir', 'sad', 'open'),
    1267: ('gantz', 'smirk', 'open', 'helmet'), 1816: ('lapid', 'angry', '1', 'helmet'), 1263: ('liberman', 'angry', '2', 'helmet'), 1359: ('liberman', 'angry', '2', 'helmet'),
    2190: ('bengvir', 'shout', 'open'),
}


def sheet(name):
    a = np.array(Image.open(os.path.join(art.ART, name + '.png')).convert('RGBA'))
    a[a[..., 3] == 0, :3] = (0x2e, 0x1a, 0x14)         # outline colour under the clear pixels, so smaller mipmaps get no halo
    return Image.fromarray(a)


def tint(im, rgb, k=.45):
    flat = Image.merge('RGBA', [Image.new('L', im.size, v) for v in rgb] + [im.getchannel('A')])
    grey = ImageEnhance.Color(im).enhance(.6); mul = ImageChops.multiply(grey, flat); mul.putalpha(im.getchannel('A'))
    return Image.blend(im, mul, k + .25)


def build_mesh(O, mesh, cfg):
    smr, S, cx, (zh, ze, zp, zo, zb, zm, zn), mouths, eyes = cfg
    names = []
    for b in O[smr].read_typetree()['m_Bones']:
        t = O[b['m_PathID']].read_typetree(); names.append(O[t['m_GameObject']['m_PathID']].read_typetree()['m_Name'])
    t = O[mesh].read_typetree()
    bind = [np.array([[b[f'e{r}{c}'] for c in range(4)] for r in range(4)]) for b in t['m_BindPose']]
    q = []
    def add(part, bone, z, flip=False, half=0, turn=0):
        if bone not in names: raise KeyError(f'{bone} not in the skeleton of mesh {mesh}')
        x, y, w, h, px, py = art.PARTS[part]
        u0, u1 = (x + .5) / 1024, (x + w - .5) / 1024; v0, v1 = 1 - (y + h - .5) / 1024, 1 - (y + .5) / 1024
        if flip: px = 560 - px; u0, u1 = u1, u0
        if half: x += w // 2 * (half - 1); w //= 2; px += w // 2 * (2 * half - 3); u0, u1 = x / 1024, (x + w) / 1024
        X = cx + (px - 280) * S; Y = (540 - py) * S; a, b = w * S / 2, h * S / 2
        c = [(X - a, Y - b), (X + a, Y - b), (X + a, Y + b), (X - a, Y + b)]
        if turn:                                     # around the bone, to meet the middle of its swing
            i = np.linalg.inv(bind[names.index(bone)])[:2, 3]; k, l = np.cos(np.radians(turn)), np.sin(np.radians(turn))
            c = [(i[0] + (x - i[0]) * k - (y - i[1]) * l, i[1] + (x - i[0]) * l + (y - i[1]) * k) for x, y in c]
        q.append((names.index(bone), z, c, (u0, v0, u1, v1)))
    add('head', 'bodyJoint', zh)
    for side, f in (('Left', False), ('Right', True)):
        for n, p in eyes.items():
            if f'eye{side}{n}Joint' in names: add(p, f'eye{side}{n}Joint', ze, f)
        add('pupil', f'pupil{side}Joint', zp, f)
    if 'eyeLeftShadowJoint' in names:                 # glasses: one half follows each eye
        add('over', 'eyeLeftShadowJoint', zo, half=1); add('over', 'eyeRightShadowJoint', zo, half=2)
    for side, f in (('Left', False), ('Right', True)): add('brow', f'eyeBrow{side}Joint', zb, f, turn=(-21 if f else 21) if mesh == KING else 0)
    for n in names:
        if n.startswith('RIG_') and n[-9:-5] in mouths: 
            add('m_' + mouths[n[-9:-5]], n, zm)
            if 'noseJoint' not in names: add('nose', n, zn)      # the nose moves with the mouth
    if 'noseJoint' in names: add('nose', 'noseJoint', zn)
    s0, s1, s2, idx = b'', b'', b'', []
    for i, (bone, z, c, (u0, v0, u1, v1)) in enumerate(q):
        for (x, y), u, v in zip(c, (u0, u1, u1, u0), (v0, v0, v1, v1)):
            s0 += struct.pack('<10f', x, y, z, 0, 0, 1, 1, 0, 0, 1); s1 += struct.pack('<4B2f', 255, 255, 255, 255, u, v)
            s2 += struct.pack('<4f4I', 1, 0, 0, 0, bone, 0, 0, 0)
        idx += [i * 4, i * 4 + 1, i * 4 + 2, i * 4, i * 4 + 2, i * 4 + 3]
    pad = lambda b: b + b'\0' * (-len(b) % 16)
    vd = t['m_VertexData']
    assert [(c['stream'], c['offset'], c['format'], c['dimension'] & 15) for c in vd['m_Channels'] if c['dimension']] == \
        [(0, 0, 0, 3), (0, 12, 0, 3), (0, 24, 0, 4), (1, 0, 2, 4), (1, 4, 0, 2), (2, 0, 0, 4), (2, 16, 10, 4)]
    vd['m_VertexCount'] = len(q) * 4; vd['m_DataSize'] = pad(s0) + pad(s1) + s2
    t['m_IndexBuffer'] = list(struct.pack(f'<{len(idx)}H', *idx)) if isinstance(t['m_IndexBuffer'], list) else struct.pack(f'<{len(idx)}H', *idx)
    sm = t['m_SubMeshes'][0]; sm['indexCount'] = len(idx); sm['vertexCount'] = len(q) * 4
    B = np.array([p for r in q for p in r[2]]); lo = [*B.min(0), zh]; hi = [*B.max(0), zn]
    box = {'m_Center': dict(zip('xyz', [float(a + b) / 2 for a, b in zip(lo, hi)])), 'm_Extent': dict(zip('xyz', [float(b - a) / 2 for a, b in zip(lo, hi)]))}
    sm['localAABB'] = box; t['m_LocalAABB'] = copy.deepcopy(box)
    # per-bone boxes are used for culling: large enough for every piece
    used = {}
    for bone, z, c, _ in q:
        used.setdefault(bone, []).extend((bind[bone] @ np.array([x, y, z, 1]))[:3] for x, y in c)
    for bone, pts in used.items():
        a = np.array(pts); t['m_BonesAABB'][bone] = {'m_Min': dict(zip('xyz', a.min(0).tolist())), 'm_Max': dict(zip('xyz', a.max(0).tolist()))}
    O[mesh].save_typetree(t)
    return len(q)


class Adder:
    def __init__(self, sf): self.sf = sf; self.n = max(sf.objects) + 1000
    def clone(self, o, raw=None):
        r = copy.copy(o); r.path_id = self.n; self.n += 1; r.set_raw_data(bytes(raw if raw is not None else o.get_raw_data())); self.sf.objects[r.path_id] = r
        return r


def swap_ids(raw, ids):
    """replace local references (file 0 + 64-bit id, 4-byte aligned)"""
    raw = bytearray(raw); a = np.frombuffer(bytes(raw[:len(raw) // 4 * 4]), '<u4'); n = 0
    for i in np.nonzero(a[:-2] == 0)[0]:
        v = int(a[i + 1]) | int(a[i + 2]) << 32
        if v in ids: struct.pack_into('<q', raw, int(i) * 4 + 4, ids[v]); n += 1
    return bytes(raw), n


def set_texture(o, im):
    t = o.read(); mips = 11 if im.width == im.height == 1024 else 1
    t.set_image(im, target_format=48, mipmap_count=mips)
    if mips > 1: t.m_TextureSettings.m_MipBias = -.8
    t.save()


def clone_material(add, O, mat, name, tex):
    t = O[mat].read_typetree(); m = add.clone(O[mat]); t['m_Name'] = name; plain(t, tex); m.save_typetree(t); return m.path_id


def plain(t, tex=None):
    t['m_Shader'] = {'m_FileID': 0, 'm_PathID': PLAIN}
    if tex:
        for k, v in t['m_SavedProperties']['m_TexEnvs']:
            if k == '_MainTex': v['m_Texture'] = {'m_FileID': 0, 'm_PathID': tex}


def clone_prefab(add, O, root, mat):
    """copy a prefab with all its children; returns old id -> new id"""
    ids, todo = [], [root]
    while todo:
        g = todo.pop(); ids.append(g)
        for c in O[g].read_typetree()['m_Component']:
            c = c['component']['m_PathID']; ids.append(c)
            if O[c].type.name == 'Transform': todo += [O[x['m_PathID']].read_typetree()['m_GameObject']['m_PathID'] for x in O[c].read_typetree()['m_Children']]
    new = {i: add.clone(O[i]).path_id for i in ids}
    for a, b in new.items():
        o = add.sf.objects[b]; o.set_raw_data(swap_ids(O[a].get_raw_data(), {**new, 322: mat})[0])
    return new


def flat(im, spec, size, crown, helmet, hat, box):
    c = art.compose(im[spec[0]], spec[1], spec[2]); k = spec[3] if len(spec) > 3 else None
    if k == 'square':
        b = Image.new('RGBA', (560, 560), (126, 196, 232, 255)); b.alpha_composite(c, (0, 20)); return b.resize(size, Image.LANCZOS)
    full = Image.new('RGBA', (560, 900)); full.alpha_composite(c, (0, 330))
    if k:
        p = {'crown': crown, 'helmet': helmet, 'hat': hat}[k]; w, y = {'crown': (170, 400), 'helmet': (520, 590), 'hat': (420, 470)}[k]
        p = p.crop(p.getbbox()); p = p.resize((w, p.height * w // p.width), Image.LANCZOS); full.alpha_composite(p, (280 - w // 2, max(0, y - p.height)))
    full = full.crop(full.getbbox()); x0, y0, x1, y1 = box
    f = min((x1 - x0) / full.width, (y1 - y0) / full.height); full = full.resize((max(1, round(full.width * f)), max(1, round(full.height * f))), Image.LANCZOS)
    o = Image.new('RGBA', size); o.alpha_composite(full, ((x0 + x1 - full.width) // 2, y1 - full.height)); return o


def apply(env):
    sf = next(o.assets_file for o in env.objects if o.assets_file.name == 'resources.assets'); O = sf.objects
    im = {n: sheet(n) for n in ('bibi', 'lapid', 'bengvir', 'gantz', 'liberman', 'smotrich')}
    pic = {i: O[i].read().image.convert('RGBA') for i in list(FLAT) + [2106, 1083, 1024]}
    for mesh, cfg in RIGS.items(): build_mesh(O, mesh, cfg)
    add = Adder(sf)
    for tex, n in ((2476, 'bibi'), (1984, 'liberman'), (2156, 'smotrich')): set_texture(O[tex], im[n])
    extra = {}
    for key, img in (('lapid', im['lapid']), ('gantz', im['gantz']), ('red', tint(im['bengvir'], (255, 90, 70))), ('green', tint(im['bengvir'], (150, 210, 120))), ('ice', tint(im['bengvir'], (120, 215, 255)))):
        r = add.clone(O[1352]); t = r.read(); t.m_Name = 'Character_' + key; t.save(); set_texture(r, img); extra[key] = r.path_id
    set_texture(O[1352], im['bengvir'])
    small = clone_material(add, O, 322, 'Character_lapid', extra['lapid']); large = clone_material(add, O, 322, 'Character_gantz', extra['gantz'])
    for m, tex in ((322, None), (321, None), (50, None), (317, None), (326, None), (323, extra['red']), (324, extra['red']), (325, extra['green']), (337, extra['ice'])):
        t = O[m].read_typetree(); plain(t, tex); O[m].save_typetree(t)
    root = O[272130].read_typetree()['m_GameObject']['m_PathID']
    maps = {'Small': clone_prefab(add, O, root, small), 'Large': clone_prefab(add, O, root, large)}
    count = {'Small': 0, 'Large': 0}
    for i, o in list(O.items()):                      # point the small / large pigs at their own prefab
        if o.type.name != 'MonoBehaviour' or i >= min(maps['Small'].values()) or o.byte_size > 5000: continue
        raw = o.get_raw_data()
        if struct.pack('<iq', 0, root) not in raw: continue
        name = O[struct.unpack_from('<q', raw, 4)[0]].read_typetree()['m_Name']
        for k in maps:
            if f'_{k}' in name: o.set_raw_data(swap_ids(raw, {root: maps[k][root]})[0]); count[k] += 1
    for i, spec in FLAT.items():
        p = pic[i]; set_texture(O[i], flat(im, spec, p.size, pic[2106], pic[1083], pic[1024], p.getbbox() or (0, 0, *p.size)))
    print('characters: meshes', len(RIGS), 'pictures', len(FLAT), 'references', count)
