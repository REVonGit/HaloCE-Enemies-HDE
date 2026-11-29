"""The user's own Halo CE-styled Hydra and Pulse Carbine (Raw Assets/hydra.zip, pulse_carbine.zip: a .blend each with its
PBR textures), in place of the guns the packs' overlays carried before (HDE's own Hydra reinterpreted, hydra_ce.py; the
Covenant carbine in the Digsite add-on's blue, marine_arsenal.build_cov_extras).

    python3 rev_guns.py [hydra|pulse_carbine ...]      # writes the weapon pkls and refits every pack overlay of them

Each blend is a Halo weapon already (Halo's weapon space: the muzzle along +x, up +z, the origin on the pistol grip, at
the JMS scale, 100 to a world unit), its model the objects its view layer shows (the collections not excluded):
  Hydra           'second try': body.001, barrel.002, magazine.002, scope; one material, hydra
  Pulse Carbine   'parts' and its 'together' (the top and wings closed): body, battery, prongs, pr bits, top, wings;
                  shell (the casing, in shell_BaseColor_purple: the Covenant's purple), dull (the frame), amber (the
                  prongs' bits: no texture, a flat colour)
Each textured material's colour map gets Halo CE-style shading baked in from its normal, metallic and roughness maps
(commando_dmr.texture's light), and its emission map laid over it, lit.

The packs keep their overlays' surfaces and their skins' file names (the modeldefs and the scripts' A_ChangeModel name
them by surface): the Hydra's four (surface 0 the whole gun on w_m_hydra_0.png, 1 to 3 left empty); the Pulse
Carbine's five (0 'gray' the frame, 1 'blue_lights' the prongs' bits, 4 'blue_purple' the casing; 2 and 3 empty).
Every overlay of the gun in the packs (the Marines', the Flood forms', the Brute's) is refitted where the gun it held
was: its hand frame found from its DMR overlay (dmr_e3_remodel.py's mesh, the same vertices in the same order), or for
a body with none (the Brute), from the old gun laid back into weapon space through the Marine's."""
import os, sys, glob, zipfile, tempfile
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'lib')); sys.path.insert(0, HERE)
import brute_kit
from ma37_shigure import bake_normals
import commando_dmr as cd

RAW = os.path.join(HERE, '..', 'Raw Assets')
PACKS = os.path.join(HERE, '..', 'packs')
TEX = 512
GUNS = {
    'hydra': dict(src='hydra.zip', collections=('second try',),
                  surfaces=[('w_m_hydra_0.png', 'hydra'), ('w_m_hydra_1.png', None), ('w_m_hydra_2.png', None), ('w_m_hydra_3.png', None)],
                  maps={'hydra': 'hydra'}),
    'pulse_carbine': dict(src='pulse_carbine.zip', collections=('parts', 'together'),
                          surfaces=[('w_m_pulse_carbine_gray.png', 'dull'), ('w_m_pulse_carbine_blue_lights.png', 'amber'),
                                    ('w_m_pulse_carbine_blue_icon.png', None), ('w_m_pulse_carbine_blue_meter.png', None),
                                    ('w_m_pulse_carbine_blue_purple.png', 'shell')],
                          maps={'dull': 'dull', 'shell': 'shell'}, base={'shell': 'shell_BaseColor_purple'},
                          flat={'amber': (230, 150, 40)}),
}
CREDIT = 'the user'


def unpack(src):
    root = tempfile.mkdtemp(prefix='revgun_'); zipfile.ZipFile(src).extractall(root)
    blend = glob.glob(os.path.join(root, '**', '*.blend'), recursive=True)[0]
    return blend, os.path.join(os.path.dirname(blend), 'textures')


def shown(K, wanted):
    """the objects of the named collections (the ones the view layer shows)"""
    B = K.B; out = []
    for c in B.of_type('Collection'):
        if B.id_name(c) not in wanted: continue
        B.ctx = c
        out += [B.id_name(B.block(B.get('CollectionObject', co.off, 'ob'))) for co in B.listbase(B.get('Collection', c.off, 'gobject'), 'CollectionObject')]
    return out


def texture(texdir, stem, base_name, pos, nrm, uv, tris):
    """a material's colour map, shaded as commando_dmr.texture shades the Commando's, its emission laid over it"""
    def load(n, mode='RGB'):
        return np.asarray(Image.open(f'{texdir}/{n}.png').convert(mode), np.float32) / 255
    base, nmap = load(base_name or f'{stem}_BaseColor'), load(f'{stem}_Normal')
    metal, rough = load(f'{stem}_Metallic', 'L'), load(f'{stem}_Roughness', 'L')
    S = base.shape[0]
    N, covered = bake_normals(pos, nrm, uv, tris, nmap, S)
    key = np.array(cd.KEY, np.float32); key /= np.linalg.norm(key)
    light = cd.AMBIENT + cd.DIFFUSE * np.clip(N @ key, 0, 1) + cd.SKY * (N[..., 2] * 0.5 + 0.5)
    light = np.where(covered, light, cd.AMBIENT + cd.DIFFUSE * 0.6 + cd.SKY * 0.5)
    refl = cd.REFLECT * metal * np.clip(N[..., 2] * 0.5 + 0.5, 0, 1) ** 3 * np.clip((0.8 - rough) / 0.6, 0, 1) * covered
    nx, ny = nmap[..., 0] * 2 - 1, nmap[..., 1] * 2 - 1
    tilt = np.clip((np.sqrt(nx * nx + ny * ny) - 0.12) / 0.35, 0, 1)
    polish = metal * np.clip((0.55 - rough) / 0.35, 0, 1)
    edge = np.clip(tilt * 0.8 + polish * 0.35, 0, 1) * np.clip(light / (cd.AMBIENT + cd.DIFFUSE + cd.SKY), 0.3, 1)
    img = np.clip(base * light[..., None] + (cd.EDGE * edge + refl)[..., None] * np.clip(base * 0.6 + 0.25, 0, 1), 0, 1)
    if os.path.exists(f'{texdir}/{stem}_Emission.png'):
        em = load(f'{stem}_Emission'); img = np.maximum(img, np.clip(em * 1.15, 0, 1))      # (its lights, lit)
    return img


def build(name):
    """the gun in weapon space: [(skin file, mesh dict or None)] by the overlays' surfaces, and the skins' images"""
    g = GUNS[name]
    blend, texdir = unpack(os.path.join(RAW, g['src']))
    K = brute_kit.Kit(blend)
    pos, nrm, uv, tris, mat = [], [], [], [], []
    for nm in shown(K, g['collections']):
        try: p = K.piece(nm, [])
        except Exception: continue                                     # (no mesh: an armature, an empty)
        b = len(pos)
        pos.extend(p['pos']); nrm.extend(p['nrm'])
        uv.extend(np.column_stack([p['uv'][:, 0], 1.0 - p['uv'][:, 1]]))
        tris.extend(p['tris'] + b); mat.extend(p['mats'][m] for m in p['tmat'])
    pos, nrm, uv, tris, mat = np.array(pos, float), np.array(nrm, float), np.array(uv, float), np.array(tris, int), np.array(mat)
    out, images = [], {}
    for skin, m in g['surfaces']:
        if m is None:
            out.append((skin, None)); continue
        sel = tris[mat == m]; used = np.unique(sel); remap = np.full(len(pos), -1); remap[used] = np.arange(len(used))
        mesh = dict(pos=pos[used], nrm=nrm[used], uv=uv[used], tris=remap[sel])
        if m in g.get('flat', {}):
            images[skin] = Image.new('RGB', (8, 8), g['flat'][m]); mesh['uv'] = np.full((len(used), 2), 0.5)
        else:
            img = texture(texdir, g['maps'][m], g.get('base', {}).get(m), mesh['pos'], mesh['nrm'], mesh['uv'], mesh['tris'])
            images[skin] = Image.fromarray((img * 255).astype(np.uint8)).resize((TEX, TEX), Image.LANCZOS)
        out.append((skin, mesh))
    print(name, 'tris', len(tris), 'bounds', pos.min(0).round(3), pos.max(0).round(3), 'surfaces', [(s, 0 if m is None else len(m['tris'])) for s, m in out])
    return out, images


def kabsch(A, Bp):
    ca, cb = A.mean(0), Bp.mean(0)
    U, _, Vt = np.linalg.svd((A - ca).T @ (Bp - cb))
    D = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))]); R = Vt.T @ D @ U.T
    return R, cb - R @ ca


def refit(name, surfaces, images):
    """every pack overlay of the gun (<Char>_w_<name>.iqm) remade with the new gun under its own hand frame; its skins
    written beside the old ones (every weapons folder that has them)"""
    from iqm import read_iqm, write_iqm
    import dmr_e3_remodel
    dmr = dmr_e3_remodel.mesh(dmr_e3_remodel.read_obj(dmr_e3_remodel.SRC))['pos']
    files = sorted(glob.glob(os.path.join(PACKS, '**', f'*_w_{name}.iqm'), recursive=True))
    allpos = lambda f: np.concatenate([m['pos'] for m in read_iqm(f)[1]])
    frames = {}
    for f in files:
        ch = os.path.basename(f)[:-len(f'_w_{name}.iqm')]
        d = os.path.join(os.path.dirname(f), f'{ch}_w_dmr.iqm')
        if os.path.exists(d): frames[f] = kabsch(dmr, allpos(d))
    ref = next(f for f in files if os.path.basename(f) == f'Marine_w_{name}.iqm')
    R0, t0 = frames[ref]; old = (allpos(ref) - t0) @ R0                  # (the gun the overlays hold now, in weapon space)
    for f in files:
        if f not in frames:
            Bp = allpos(f); frames[f] = kabsch(old, Bp)
            assert np.abs(old @ frames[f][0].T + frames[f][1] - Bp).max() < 1e-3, f
    for f in files:
        J, ms, _ = read_iqm(f); R, t = frames[f]
        jn = int(ms[0]['bidx'][0, 0])
        new = []
        for k, (skin, m) in enumerate(surfaces):
            if m is None:            # (an empty surface kept for its skin: one triangle with no area)
                m = dict(pos=np.zeros((3, 3)), nrm=np.tile([0, 0, 1.0], (3, 1)), uv=np.full((3, 2), 0.5), tris=np.array([[0, 1, 2]]))
            n = len(m['pos']); bidx = np.zeros((n, 4), np.uint8); bw = np.zeros((n, 4), np.uint8); bidx[:, 0] = jn; bw[:, 0] = 255
            new.append(dict(name=ms[k]['name'] if k < len(ms) else f'{name}_{k}', material=skin, pos=m['pos'] @ R.T + t,
                            nrm=m['nrm'] @ R.T, uv=m['uv'], bidx=bidx, bw=bw, tris=m['tris']))
        bind = [dict(name='bind', fps=30.0, loop=True, frames=[[(j[2], j[3], (1.0, 1.0, 1.0)) for j in J]])]
        write_iqm(f, J, new, bind)
    for skin, im in images.items():
        for p in glob.glob(os.path.join(PACKS, '**', 'weapons', skin), recursive=True): im.save(p, optimize=True)
    print(name, len(files), 'overlays refitted')


if __name__ == '__main__':
    for name in sys.argv[1:] or list(GUNS):
        s, im = build(name); refit(name, s, im)
