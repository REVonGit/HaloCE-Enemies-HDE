"""Marine arsenal: HaloDoom Evolved's human weapons as Halo models (the user's picks), as weapon pkls in Halo weapon
space (+x forward, +z up, origin on the grip), for the Marines' weapon overlays.

    python3 marine_arsenal.py            # -> out/weapons/<id>/<id>.pkl + textures

Sources: Halo CE (out/weapons from extract_weapons.py), Halo 2 (01b_spacestation / 08a_deltacliffs), the Digsite
prototypes (github.com/digsite/h1, JMS + TIFF) and MCC Workshop campaigns ('pc': a weapon tag in a PC/MCC cache file; the
double barrel is SOI's 8-gauge shotgun from SOI's Singleplayer Adventure V3, HCE_SOI_C20). The Bulldog is HaloDoom Evolved's own model (Bulldog_HDE.blend: Halo
Infinite's) reinterpreted as a Halo CE gun by bulldog_ce.py, the grenade launcher HDE's own (GL_HDE.blend1) by gl_ce.py,
the Hydra HDE's own (Hydra_HDE.blend) by hydra_ce.py, the Commando Shigure's DMR-style model
(Raw Assets/dmr_commando.zip) by commando_dmr.py, and the DMR a re-model of the E3 2000 assault rifle on the MA5B's
texture (Raw Assets/halo-pre-xbox-assault-rifle-re-model.zip) by dmr_e3_remodel.py.

    python3 marine_arsenal.py [name ...]   # build the weapon pkls (ARSENAL; names limit it)
    python3 marine_arsenal.py overlays     # then: the per-Marine (and per-Brute) overlay IQMs, out/models/<Char>/
                                           # <Char>_w_<name>.iqm, recorded in the character's json under 'arsenal'

The pkl layout is extract_weapons.py's: dict(id, tag, meshes=[dict(material, pos, nrm, uv, tris)]), positions in
Halo units. build_pack.MARINE_ARSENAL names these weapons by their ARSENAL key and sets their combat numbers."""
import os, sys, pickle, json
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'lib')); sys.path.insert(0, HERE)
from jms import JMS

from hce_paths import OUT, DIGSITE
DIG = DIGSITE + '/data/digsite'
H2_01B = os.environ.get('HCE_H2_MAP', '01b_spacestation.map')       # MCC halo2\\h2_maps_win64_dx11
H2_01B_CACHE = os.environ.get('HCE_H2_CACHE') or None
H2_08A = os.environ.get('HCE_H2_MAP08', '08a_deltacliffs.map')
H2_08A_CACHE = os.environ.get('HCE_H2_CACHE08') or None
# MCC Workshop campaign maps (PC cache files, PCMap): SOI's Singleplayer Adventure V3 (Steam Workshop 2906165512)
PC_MAPS = {'soi': os.environ.get('HCE_SOI_C20', 'soi_c20.map')}

SH = 'weapons/_shared/'
# HDE weapon -> source. ce: an extract_weapons.py id; dig: (JMS, texture); h2: (map, tag)
# Other kinds: pc (a PC_MAPS key, weapon tag), hde_ce (a module whose build() writes the pkl), ce_bulldog / ce_gl /
# sticky (fixed modules), supplied (a module whose build() writes the pkl from a model handed over as a raw asset). To add a gun: a row here, a FIX entry if it needs turning or centring, and a row in
# build_pack.MARINE_ARSENAL (its stance, ranges and the HDE pickup it drops); then rebuild with 'overlays'.
ARSENAL = {
    'magnum':           ('ce', 'pistol'),
    'ma5b':             ('ce', 'assault_rifle'),
    'pump_shotgun':     ('ce', 'shotgun'),
    'sniper':           ('ce', 'sniper_rifle'),
    'flamethrower':     ('ce', 'flamethrower'),
    'battle_rifle':     ('h2', ('01b', r'objects\weapons\rifle\battle_rifle\battle_rifle')),
    'smg':              ('h2', ('01b', r'objects\weapons\rifle\smg\smg')),
    'gpmg':             ('h2', ('01b', r'objects\weapons\fixed\h_turret_mp\weapon\weapon')),   # the gun off its tripod
    'rocket_launcher':  ('h2', ('08a', r'objects\weapons\support_high\rocket_launcher\rocket_launcher')),
    'double_barrel':    ('pc', ('soi', r'soi\weapons\shotgun\shotgun')),    # SOI's 8-gauge shotgun (SOI's Singleplayer Adventure)
    'commando':         ('supplied', 'commando_dmr'),   # Shigure's DMR-style Commando (commando_dmr.py)
    'dmr':              ('supplied', 'dmr_e3_remodel'),   # the E3 2000 rifle re-made, on the MA5B's texture (dmr_e3_remodel.py)
    'ma37':             ('shigure_ma37', None),   # Shigure's MA37 (Raw Assets/ma37.zip, ma37_shigure.py)
    'sidekick':         ('dig', ('weapons/pistol/00_mac/models/h_pistol.JMS', SH + '00_mac/bitmaps/h small arms ARGL HG')),
    'bulldog':          ('ce_bulldog', None),     # HDE's own Bulldog, reinterpreted as a Halo CE gun (bulldog_ce.py)
    'grenade_launcher': ('supplied', 'gl_supplied'),   # the grenade launcher model handed over as a raw asset (gl_supplied.py; gl_ce.py was HDE's own)
    'stanchion':        ('dig', ('weapons/sniper_rifle/99_mac/models/base superhigh.JMS', SH + '99_mac/bitmaps/h small arms SR SG')),
    'hydra':            ('hde_ce', 'hydra_ce'),      # HDE's own Hydra, reinterpreted as a Halo CE gun
    'sticky_detonator': ('sticky', None),        # the Sidekick in green with HDE's sticky bomb in its muzzle (sticky_ce.py)
}

def load_tex(base):
    """a Digsite texture by its path under DIG without extension (tif, tiff, TIF or png, whichever exists)"""
    for ext in ('.tif', '.tiff', '.TIF', '.png'):
        if os.path.exists(f'{DIG}/{base}{ext}'): return Image.open(f'{DIG}/{base}{ext}')
    raise FileNotFoundError(base)

def dig_meshes(jms):
    """a Digsite JMS model and its UVs flipped to image space (v down), as the pkls keep them"""
    w = JMS(f'{DIG}/{jms}')
    uv = w.uv.copy(); uv[:, 1] = 1.0 - uv[:, 1]
    return w, uv

def save_pkl(wid, meshes, tag):
    """write out/weapons/<wid>/<wid>.pkl (id, tag: where it came from, meshes)"""
    d = f'{OUT}/weapons/{wid}'
    pickle.dump(dict(id=wid, tag=tag, meshes=meshes), open(f'{d}/{wid}.pkl', 'wb'))

def build_dig(wid, jms, tex):
    """a Digsite prototype gun: one mesh, one material (w_<wid>_0.png from the TIFF) -> its pkl"""
    d = f'{OUT}/weapons/{wid}'; os.makedirs(d, exist_ok=True)
    w, uv = dig_meshes(jms)
    mat = f'w_{wid}_0.png'
    load_tex(tex).convert('RGB').save(f'{d}/{mat}')
    save_pkl(wid, [dict(material=mat, pos=w.pos.astype(float), nrm=w.nrm.astype(float), uv=uv, tris=w.tris)], 'digsite:' + jms)

_maps = {}
def h2map(key):
    """the Halo 2 map '01b' or '08a' (H2_01B / H2_08A and their caches), opened once"""
    from h2map import H2Map
    if key not in _maps:
        _maps[key] = H2Map(*{'01b': (H2_01B, H2_01B_CACHE), '08a': (H2_08A, H2_08A_CACHE)}[key])
    return _maps[key]

def build_h2(wid, key, tagname):
    """a Halo 2 weapon's render model -> its pkl: one mesh per model part, its material the shader's base bitmap
    (the first bitmap that isn't a bump, detail, cube or other helper map; a flat grey when none), triangles
    rewound to the packs' order; keeps the part's region / permutation / shader names for the fix-ups"""
    from h2map import render_model
    import extract_h2_brute as hb
    m = h2map(key)
    d = f'{OUT}/weapons/{wid}'; os.makedirs(d, exist_ok=True)
    M = render_model(m, tagname)
    meshes = []
    for k, mm in enumerate(hb.model_meshes(m, M)):
        shs = [s for s in M['shaders'] if s and s.endswith('\\' + mm['shader'])]
        bms = []
        if shs:
            sh = m.tag('shad', shs[0])['addr']
            for pp in m.block(sh + 0x20, 0x7C)[:1]:
                for b in m.block(pp + 4, 0xC):
                    t = m.u('I', b)[0]
                    if t in m.byid: bms.append(m.byid[t]['name'])
        cands = [n for n in bms if not any(x in n for x in ('bump', 'default_', 'linear_corner', 'detail', 'cube_map', 'noise',
                                                              'clouds', 'gunmetal', 'metal_dirty', 'dark_gray', '_illum', 'reticle'))]
        mat = f'w_{wid}_{k}.png'
        im = hb.bitmap(m, cands[0]) if cands else Image.new('RGBA', (8, 8), (90, 90, 90, 255))
        im.convert('RGB').save(f'{d}/{mat}')
        meshes.append(dict(material=mat, pos=mm['pos'], nrm=mm['nrm'], uv=mm['uv'], tris=mm['tris'][:, [0, 2, 1]],
                           region=mm['region'], perm=mm['perm'], shader=mm['shader'], bitmaps=bms))
    save_pkl(wid, meshes, 'h2:' + tagname)

def build_pc(wid, key, tagname):
    """a weapon from an MCC / PC cache file (PC_MAPS) through extract_weapons.extract_weapon, as Halo CE's own are"""
    import halomodel as hm
    import extract_spv3                       # (installs the PC maps' bitmap reader: pixels kept in bitmaps.map)
    from pcmap import PCMap, gbx_geometry
    import extract_weapons as ew
    m = PCMap(PC_MAPS[key])
    _geo = hm.Model.geometry
    hm.Model.geometry = lambda s_, gi: gbx_geometry(s_.m, s_.geoms[gi].addr) if isinstance(s_.m, PCMap) else _geo(s_, gi)
    try:
        t = next(t for t in m.find('weap') if t['name'] == tagname)
        ew.extract_weapon(m, t, wid, f'{OUT}/weapons/{wid}')
    finally:
        hm.Model.geometry = _geo
    d = pickle.load(open(f'{OUT}/weapons/{wid}/{wid}.pkl', 'rb'))
    save_pkl(wid, d['meshes'], f'{key}:' + tagname)

def _rot(meshes, R, shift=(0, 0, 0)):
    """transform every mesh in place: positions by R then + shift, normals by R; a mirroring R flips the winding"""
    R = np.asarray(R, float)
    for m in meshes:
        m['pos'] = m['pos'] @ R.T + np.asarray(shift, float); m['nrm'] = m['nrm'] @ R.T
        if np.linalg.det(R) < 0: m['tris'] = m['tris'][:, [0, 2, 1]]
    return meshes

def fix_sidekick(meshes):
    """the Macworld 2000 pistol sits off to one side of its origin: centre it and put the origin mid-grip like Halo CE's
    pistol (it is a whole pistol, only thin: no mirroring)"""
    P = np.concatenate([m['pos'] for m in meshes])
    grip = P[P[:, 2] < 0.02]
    shift = -np.array([grip[:, 0].mean(), (P[:, 1].min() + P[:, 1].max()) / 2, 0.02])
    for m in meshes: m['pos'] = m['pos'] + shift
    return meshes

def fix_gpmg(meshes):
    """Halo 2's machine-gun turret gun without its tripod, turned to point forward (+x) and levelled; the origin stays
    on the spade grips (its right_hand marker)"""
    meshes = [m for m in meshes if 'tripod' not in m.get('shader', '')]
    P = np.concatenate([m['pos'] for m in meshes])
    c = P.mean(0); u, s, vt = np.linalg.svd(P - c); ax = vt[0] * np.sign(-vt[0][0])      # barrel axis, pointing to -x (forward)
    pitch = np.arctan2(ax[2], -ax[0])
    Rz = np.array([[-1, 0, 0], [0, -1, 0], [0, 0, 1]])                                   # turn around
    cp, sp = np.cos(pitch), np.sin(pitch)
    Ry = np.array([[cp, 0, sp], [0, 1, 0], [-sp, 0, cp]])                                 # level the barrel
    meshes = _rot(meshes, Ry @ Rz)
    # the turret gun sits upside down (its pistol grip and trigger guard over the receiver, the ammo box standing
    # up): roll it over, and put the hand on that pistol grip, not the butt -- the origin near the grip's top, as
    # Halo CE's assault rifle has it
    meshes = _rot(meshes, [[1, 0, 0], [0, -1, 0], [0, 0, -1]])
    P = np.concatenate([m['pos'] for m in meshes])
    g = P[(P[:, 0] > 0.035) & (P[:, 0] < 0.11) & (P[:, 2] < -0.035)]
    return _rot(meshes, np.eye(3), (-g[:, 0].mean(), 0, -(g[:, 2].min() + 0.025)))

def fix_support(meshes):
    """Halo CE's flamethrower as Halo has it: its model stands on end, the way the cyborg's 'support' stance holds it at
    the hip (the Marine's flamethrower stance is that one: cyborg_flame_anims.py), so it keeps its own orientation"""
    return meshes

def fix_upright(meshes):
    """Halo CE's flamethrower model stands on end: lay it nozzle-forward (for a rifle stance: the Brutes')"""
    meshes = _rot(meshes, [[0, 0, 1], [0, 1, 0], [-1, 0, 0]])
    P = np.concatenate([m['pos'] for m in meshes])
    tip = P[P[:, 0] > P[:, 0].max() - 0.03].mean(0)          # nozzle end: level it with the grip
    a = np.arctan2(tip[2], tip[0])
    return _rot(meshes, [[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])

# ---------------------------------------------------------------- repaints and the grenade-launcher kitbash
# name -> the ramps repaint() maps a texture onto: metal (dark, light) for grey texels, paint (dark, light) for
# coloured ones, wear for the sharpest highlights. Add a palette to paint a gun another way ('reach' painted the
# Digsite rifle as the MA37 until Shigure's model replaced it: fix_ma37, kept for a gun that wants those colours).
PALETTES = {
    # Halo: Reach's MA37: near-black gunmetal receiver, dark grey furniture, worn steel edges
    'reach': dict(metal=((0.045, 0.048, 0.052), (0.36, 0.37, 0.39)), paint=((0.07, 0.072, 0.07), (0.40, 0.40, 0.37)), wear=(0.62, 0.62, 0.63)),
    # Halo 3's UNSC olive drab over gunmetal
    'unsc': dict(metal=((0.05, 0.053, 0.056), (0.38, 0.39, 0.41)), paint=((0.11, 0.12, 0.075), (0.47, 0.49, 0.34)), wear=(0.60, 0.60, 0.58)),
}

def repaint(img, pal, seed=0):
    """gradient-map a texture into a palette, keeping its detail: coloured (camo, khaki, wood) texels become the paint,
    grey ones the metal; sharp highlights become worn steel"""
    from PIL import ImageFilter
    P = PALETTES[pal]
    a = np.asarray(img.convert('RGB')).astype(np.float32) / 255
    L = a @ np.array([0.3, 0.59, 0.11], np.float32)
    mx, mn = a.max(2), a.min(2)
    sat = (mx - mn) / np.maximum(mx, 1e-3)
    lo, hi = np.percentile(L, 2), np.percentile(L, 98)
    t = np.clip((L - lo) / max(hi - lo, 1e-3), 0, 1)[..., None] ** 1.1
    def ramp(r): return np.array(r[0], np.float32) * (1 - t) + np.array(r[1], np.float32) * t
    paint = np.clip((sat - 0.10) / 0.12, 0, 1)[..., None]
    out = ramp(P['metal']) * (1 - paint) + ramp(P['paint']) * paint
    blur = np.asarray(Image.fromarray((L * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3))).astype(np.float32) / 255
    edge = np.clip((L - blur - 0.06) / 0.10, 0, 1)[..., None] * 0.55
    out = out * (1 - edge) + np.array(P['wear'], np.float32) * edge
    return Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8))

def fix_ma37(meshes):
    """the E3 2000 assault rifle's textures repainted in Reach's MA37 palette (in place, under out/weapons/m_ma37)"""
    for m in meshes:
        f = f'{OUT}/weapons/m_ma37/{m["material"]}'
        repaint(Image.open(f), 'reach').save(f)
    return meshes

def _islands(pos, tris):
    """per triangle, the connected piece of the mesh it belongs to (vertices welded by position), as a label array"""
    key = np.round(pos / 1e-4).astype(np.int64)
    _, weld = np.unique(key, axis=0, return_inverse=True); weld = weld.ravel()
    par = np.arange(weld.max() + 1)
    def f(a):
        """union-find root of welded vertex a, with path halving"""
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    for t in tris:
        a = f(weld[t[0]])
        for v in t[1:]: par[f(weld[v])] = a
    return np.array([f(weld[t[0]]) for t in tris])

def _part(m, sel_tris):
    """a copy of mesh m holding only the selected triangles (vertices compacted)"""
    used = np.unique(m['tris'][sel_tris]); remap = -np.ones(len(m['pos']), int); remap[used] = np.arange(len(used))
    return dict(material=m['material'], pos=m['pos'][used].copy(), nrm=m['nrm'][used].copy(), uv=m['uv'][used].copy(), tris=remap[m['tris'][sel_tris]])

def fix_rocket_launcher(meshes):
    """Halo 2 draws the SPNKr's lettering (SPNKr, M41 SSR MAV/AW, the "hold like this" plate) as a decal sheet floating
    just over the tubes, white paint through the decal bitmap's alpha. build_h2 saved it without alpha (a blank
    sheet): give it back its alpha (UZDoom alpha-tests model skins, as the Brutes' hair does), lift it a hair off the
    tubes so it never z-fights them, and let it be seen from both sides"""
    import extract_h2_brute as hb
    wid = 'm_rocket_launcher'; d = f'{OUT}/weapons/{wid}'
    for m in meshes:
        if 'decal' not in m.get('shader', ''): continue
        bm = [b for b in m.get('bitmaps', []) if b.endswith('_decal')]
        im = np.asarray(hb.bitmap(h2map('08a'), bm[0]).convert('RGBA')).copy()
        im[..., :3] = (np.array([0.88, 0.88, 0.85]) * 255).astype(np.uint8)
        im[..., 3] = np.where(im[..., 3] > 110, 255, 0)          # crisp letters under the alpha test
        Image.fromarray(im, 'RGBA').save(f'{d}/{m["material"]}')
        m['pos'] = m['pos'] + m['nrm'] * 0.0008
        m['tris'] = np.concatenate([m['tris'], m['tris'][:, [0, 2, 1]]])
    return meshes

# ARSENAL key -> a function run on its meshes after the pkl is first built (turning, centring, repainting); a Halo CE
# gun listed here is copied to its own m_<name> pkl first, so Halo CE's original stays as the Covenant carry it
FIX = {'rocket_launcher': fix_rocket_launcher, 'sidekick': fix_sidekick, 'gpmg': fix_gpmg, 'flamethrower': fix_support}

def summary(wid):
    """(min corner, max corner, triangle count) of a built pkl, for the build's printout"""
    d = pickle.load(open(f'{OUT}/weapons/{wid}/{wid}.pkl', 'rb'))
    P = np.concatenate([m['pos'] for m in d['meshes']])
    return P.min(0).round(3), P.max(0).round(3), sum(len(m['tris']) for m in d['meshes'])

def wid_of(name):
    """the pkl id (out/weapons/<wid>) an ARSENAL name is built under"""
    kind, src = ARSENAL[name]
    return src if kind == 'ce' and name not in FIX else 'm_' + name      # Halo CE's own ids stay; the rest get m_ (no clash with CE's)

MARINES = ['Marine', 'MarineArmored']       # the bodies overlays() builds a full set of weapon overlays for
SHARES_OVERLAYS = {'MarineODST': 'Marine'}   # bodies that wear another's overlays (the same skeleton and hand)

def hand_frame(char, ref='assault_rifle'):
    """(R, t, joint) taking Halo weapon space to the character's bind pose at its gun hand, recovered exactly from the
    Halo CE assault rifle extract_chars.py baked onto it (so every weapon sits where Halo puts a held weapon)"""
    from iqm import read_iqm
    joints, meshes, _ = read_iqm(f'{OUT}/models/{char}/{char}.iqm')
    meta = json.load(open(f'{OUT}/models/{char}/{char}.json'))
    if meta.get('hand_frame'):                  # extract_chars.py OVERLAY_GUNS: no baked gun, the frame itself
        hf = meta['hand_frame']
        return np.array(hf['R']), np.array(hf['t']), hf['node'], joints
    ar = pickle.load(open(f'{OUT}/weapons/{ref}/{ref}.pkl', 'rb'))
    groups = {}
    for m in ar['meshes']: groups.setdefault(m['material'], []).append(m['pos'])
    A, B, jn = [], [], None
    for si, w in enumerate(meta['mesh_weapon']):
        if w != ref: continue
        src = np.concatenate(groups[meshes[si]['material']]); dst = meshes[si]['pos']
        if len(src) == len(dst): A.append(src); B.append(dst); jn = int(meshes[si]['bidx'][0, 0])
    A = np.concatenate(A); B = np.concatenate(B)
    ca, cb = A.mean(0), B.mean(0)
    U, _, Vt = np.linalg.svd((A - ca).T @ (B - cb))
    D = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))]); R = Vt.T @ D @ U.T
    t = cb - R @ ca
    assert np.abs(A @ R.T + t - B).max() < 1e-4
    return R, t, jn, joints

# Halo CE's own Marine guns not in the arsenal table: overlays too (the bodies carry no baked guns)
# overlay name -> an existing pkl id under out/weapons (built by extract_weapons.py, the extractors or
# build_cov_extras); the overlay IQM is <Char>_w_<name>.iqm like the arsenal's
BASE_OVERLAYS = {'needler': 'needler', 'plasma_rifle': 'plasma_rifle',
                 'sticky_detonator_fired': 'm_sticky_detonator_fired',     # the sticky detonator with its charge gone
                 # the Covenant guns, so a Marine can carry any of them (picked up, traded): the models the Covenant
                 # bodies already carry, plus the two below
                 'plasma_pistol': 'plasma_pistol', 'fuel_rod': 'm_fuel_rod', 'beam_rifle': 'h2_beam_rifle',
                 'plasma_caster': 'plasma_caster', 'carbine': 'cmt_carbine', 'spiker': 'spiker',
                 'pulse_carbine': 'm_pulse_carbine', 'needle_ballista': 'm_needle_ballista'}

# human guns the Brutes would take (Halo's Brutes are the one Covenant race that uses human guns): overlay models on
# the Brute's skeleton at its gun hand (where it holds its baked plasma rifle), in its overlay slot (build_digsite.CASTER_IDX)
BRUTE_GUNS = ['bulldog', 'double_barrel', 'gpmg', 'rocket_launcher', 'grenade_launcher', 'hydra', 'flamethrower', 'ma37', 'smg']
BRUTE_SUPPORT = ('gpmg', 'flamethrower')      # the auto-cannon and the flamethrower: the Brute Shot stance
# (build_digsite.BRUTE_HUMAN_GUNS / BRUTE_SUPPORT list the same guns: keep the two files in step)

def brute_overlays(char='Brute'):
    """one overlay IQM per BRUTE_GUNS weapon on the Brute's skeleton (<Char>_w_<name>.iqm, its textures copied
    beside it), recorded under 'arsenal' in the Brute's json; nothing when the Brute isn't extracted"""
    from iqm import write_iqm
    import shutil
    if not os.path.exists(f'{OUT}/models/{char}/{char}.json'): return
    R, t, jn, joints = hand_frame(char, 'plasma_rifle')
    bind = [[(j[2], j[3], (1.0, 1.0, 1.0)) for j in joints]]
    od = f'{OUT}/models/{char}'
    meta = json.load(open(f'{od}/{char}.json'))
    # the heavy ones (BRUTE_SUPPORT) the Brutes hold in Halo 2's Brute Shot stance ('stand support', brute_stance.py),
    # its gun hand turned the Brute Shot's way: turn each in the hand so that, in that stance's idle, it points where
    # it would in the rifle stance's (the hand's world rotation there times the inverse of the support idle's). The
    # rest go in the one-handed rifle stance as they are
    from iqm import read_iqm
    import preview as pv
    _, _, an = read_iqm(f'{od}/{char}.iqm')
    par = [j[1] for j in joints]
    def hand_rot(anim):
        """the gun hand's (jn) world rotation matrix in the first frame of the named animation"""
        W = pv.world(par, [(x[0], x[1]) for x in an[anim][0]])
        return pv.qmat(W[jn][1])
    Wb = pv.world(par, [(j[2], j[3]) for j in joints])
    Rb, tb = pv.qmat(Wb[jn][1]), np.asarray(Wb[jn][0], float)
    Rs, Rr = hand_rot('stand support idle'), hand_rot('stand rifle idle')
    C = Rs.T @ Rr                                    # in the hand's own frame
    for name in BRUTE_GUNS:
        wid = wid_of(name)
        d = pickle.load(open(f'{OUT}/weapons/{wid}/{wid}.pkl', 'rb'))
        if name == 'flamethrower': d['meshes'] = fix_upright(d['meshes'])     # held like the others
        ms = []
        for k, m in enumerate(d['meshes']):
            n = len(m['pos'])
            bidx = np.zeros((n, 4), np.uint8); bw = np.zeros((n, 4), np.uint8); bidx[:, 0] = jn; bw[:, 0] = 255
            p = m['pos'] @ R.T + t; nr = m['nrm'] @ R.T
            if name in BRUTE_SUPPORT:
                p = ((p - tb) @ Rb) @ C.T @ Rb.T + tb      # into the hand's frame, turned, back
                nr = (nr @ Rb) @ C.T @ Rb.T
            ms.append(dict(name=f'{wid}_{k}', material=m['material'], pos=p, nrm=nr,
                           uv=m['uv'], bidx=bidx, bw=bw, tris=m['tris']))
            shutil.copy(f'{OUT}/weapons/{wid}/{m["material"]}', f'{od}/{m["material"]}')
        fn = f'{char}_w_{name}.iqm'
        write_iqm(f'{od}/{fn}', joints, ms, [dict(name='bind', fps=30.0, loop=True, frames=bind)])
        meta.setdefault('arsenal', {})[name] = dict(model=fn, wid=wid, materials=[m['material'] for m in d['meshes']])
    json.dump(meta, open(f'{od}/{char}.json', 'w'), indent=1)
    print(char, 'human gun overlays', len(BRUTE_GUNS))

def build_cov_extras():
    """HDE's Pulse Carbine: the Covenant carbine in the Digsite add-on's blue (its Slug Men's pulse carbine);
    HDE's Needle Ballista (a 2D weapon in HDE, no model): Halo CE's needler drawn out half as long again, a long gun"""
    import shutil
    src = pickle.load(open(f'{OUT}/weapons/cmt_carbine/cmt_carbine.pkl', 'rb'))
    d = f'{OUT}/weapons/m_pulse_carbine'; os.makedirs(d, exist_ok=True)
    for mm in src['meshes']:
        blue = mm['material'].replace('w_cmt_carbine_', 'w_cmt_carbine_blue_')
        pick = blue if os.path.exists(f'{OUT}/weapons/cmt_carbine/{blue}') else mm['material']
        new = pick.replace('w_cmt_carbine_', 'w_m_pulse_carbine_')
        shutil.copy(f'{OUT}/weapons/cmt_carbine/{pick}', f'{d}/{new}'); mm['material'] = new
    save_pkl('m_pulse_carbine', src['meshes'], 'cmt_carbine (blue)')
    src = pickle.load(open(f'{OUT}/weapons/needler/needler.pkl', 'rb'))
    d = f'{OUT}/weapons/m_needle_ballista'; os.makedirs(d, exist_ok=True)
    for mm in src['meshes']:
        new = mm['material'].replace('w_needler_', 'w_m_needle_ballista_')
        shutil.copy(f'{OUT}/weapons/needler/{mm["material"]}', f'{d}/{new}'); mm['material'] = new
        mm['pos'] = mm['pos'] * np.array([1.6, 1.15, 1.15])
    save_pkl('m_needle_ballista', src['meshes'], 'needler (drawn out)')
    # the fuel rod gun on the shoulder: Halo CE's model sits nose-up in a Marine's launcher grip; level its length
    src = pickle.load(open(f'{OUT}/weapons/fuel_rod/fuel_rod.pkl', 'rb'))
    d = f'{OUT}/weapons/m_fuel_rod'; os.makedirs(d, exist_ok=True)
    for mm in src['meshes']:
        new = mm['material'].replace('w_fuel_rod_', 'w_m_fuel_rod_')
        shutil.copy(f'{OUT}/weapons/fuel_rod/{mm["material"]}', f'{d}/{new}'); mm['material'] = new
    P = np.concatenate([m['pos'] for m in src['meshes']])
    c = P.mean(0); ax = np.linalg.svd(P - c)[2][0]
    if ax[0] < 0: ax = -ax                                              # forward (+x)
    a = np.arctan2(ax[2], ax[0])
    ms = _rot(src['meshes'], [[np.cos(a), 0, np.sin(a)], [0, 1, 0], [-np.sin(a), 0, np.cos(a)]])
    P = np.concatenate([m['pos'] for m in ms])                      # a touch smaller, centred on the grip like the rocket launcher
    ms = _rot(ms, np.eye(3) * 0.85, (0, -P[:, 1].mean() * 0.85, 0.052 - P[:, 2].mean() * 0.85))
    save_pkl('m_fuel_rod', ms, 'fuel_rod (levelled)')

# a gun whose model origin isn't its grip, moved onto it for the Marines' hands (weapon space): the Spiker's origin
# is its knuckle guard at the rear, so the Marine held the guard and the gun trailed behind his hand; the Covenant's
# bakes (the Brute, the Jackal, the Drone: their own hand markers) hold it as it is
OVERLAY_OFFSET = {'spiker': (-0.045, 0.0, 0.01)}

def overlays():
    """one overlay model per Marine body per weapon: the weapon on the gun hand's bone, on the body's own skeleton
    (build_pack.py attaches it as model 6, where it moves with the body like the blood overlays)"""
    from iqm import write_iqm
    import shutil
    build_cov_extras()
    made = {}
    for char in MARINES:
        R, t, jn, joints = hand_frame(char)
        bind = [[(j[2], j[3], (1.0, 1.0, 1.0)) for j in joints]]
        od = f'{OUT}/models/{char}'
        for name in list(ARSENAL) + list(BASE_OVERLAYS):
            wid = wid_of(name) if name in ARSENAL else BASE_OVERLAYS[name]
            d = pickle.load(open(f'{OUT}/weapons/{wid}/{wid}.pkl', 'rb'))
            ms = []
            for k, m in enumerate(d['meshes']):
                n = len(m['pos'])
                bidx = np.zeros((n, 4), np.uint8); bw = np.zeros((n, 4), np.uint8); bidx[:, 0] = jn; bw[:, 0] = 255
                ms.append(dict(name=f'{wid}_{k}', material=m['material'], pos=(m['pos'] + np.array(OVERLAY_OFFSET.get(name, (0, 0, 0)))) @ R.T + t, nrm=m['nrm'] @ R.T,
                               uv=m['uv'], bidx=bidx, bw=bw, tris=m['tris']))
                shutil.copy(f'{OUT}/weapons/{wid}/{m["material"]}', f'{od}/{m["material"]}')
            fn = f'{char}_w_{name}.iqm'
            write_iqm(f'{od}/{fn}', joints, ms, [dict(name='bind', fps=30.0, loop=True, frames=bind)])
            made.setdefault(char, {})[name] = dict(model=fn, wid=wid, materials=[m['material'] for m in d['meshes']])
        meta = json.load(open(f'{od}/{char}.json'))
        meta['arsenal'] = made[char]
        json.dump(meta, open(f'{od}/{char}.json', 'w'), indent=1)
        print(char, 'weapon overlays', len(made[char]))
    # bodies on the Marine's skeleton that carry the Marine's own overlays (extract_odst.py copied them when it ran):
    # given the fresh set, so a rebuilt gun reaches them too
    for char, src in SHARES_OVERLAYS.items():
        od, sd = f'{OUT}/models/{char}', f'{OUT}/models/{src}'
        if not os.path.exists(f'{od}/{char}.json') or src not in made: continue
        meta = json.load(open(f'{od}/{char}.json'))
        meta['arsenal'] = made[src]
        for a in made[src].values():
            for fn in [a['model']] + a['materials']: shutil.copy(f'{sd}/{fn}', f'{od}/{fn}')
        json.dump(meta, open(f'{od}/{char}.json', 'w'), indent=1)
        print(char, 'weapon overlays', len(made[src]), '(the', src + "'s)")

def main(only=None):
    """build every ARSENAL weapon's pkl (only: just these names) by its source kind, run its FIX, print its bounds"""
    for name, (kind, src) in ARSENAL.items():
        wid = wid_of(name)
        if only and name not in only: continue
        if kind == 'dig': build_dig(wid, *src)
        elif kind == 'h2': build_h2(wid, *src)
        elif kind == 'pc': build_pc(wid, *src)
        elif kind == 'ce_bulldog':
            import bulldog_ce; bulldog_ce.build()
        elif kind == 'ce_gl':
            import gl_ce; gl_ce.build()
        elif kind == 'sticky':                  # after the Sidekick (it is built from it)
            import sticky_ce; sticky_ce.build()
        elif kind == 'shigure_ma37':            # Shigure's MA37 (ma37_shigure.py)
            import ma37_shigure; ma37_shigure.build()
        elif kind == 'hde_ce':                  # hde_ce.py: hydra_ce
            __import__(src).build()
        elif kind == 'supplied':                # commando_dmr, dmr_e3_remodel
            __import__(src).build()
        elif name in FIX:                       # a CE weapon needing a fix-up gets its own copy
            import shutil
            wid = 'm_' + name; d = f'{OUT}/weapons/{wid}'; os.makedirs(d, exist_ok=True)
            sd = pickle.load(open(f'{OUT}/weapons/{src}/{src}.pkl', 'rb'))
            for mm in sd['meshes']:
                new = mm['material'].replace(f'w_{src}_', f'w_{wid}_'); shutil.copy(f'{OUT}/weapons/{src}/{mm["material"]}', f'{d}/{new}'); mm['material'] = new
            save_pkl(wid, sd['meshes'], sd.get('tag', src))
        if name in FIX:
            d = pickle.load(open(f'{OUT}/weapons/{wid}/{wid}.pkl', 'rb'))
            save_pkl(wid, FIX[name](d['meshes']), d.get('tag'))
        print(f'{wid:20s}', *summary(wid))

# the Covenant's two-handed guns the Brutes carry as classes of their own (build_digsite.BRUTE_RANKS), held in the
# Halo 3-style two-handed carbine stance (be_anims.py): overlay name -> the weapon's pkl (out/weapons/<id>)
BRUTE_COV_GUNS = {'plasma_carbine': 'cmt_carbine', 'beam_rifle': 'h2_beam_rifle', 'fuel_rod': 'fuel_rod'}

def brute_cov_overlays(char='Brute'):
    """one overlay IQM per BRUTE_COV_GUNS gun on the Brute's skeleton, placed in the gun hand as Halo places a held
    weapon (the hand frame of the plasma rifle baked on it), recorded under 'arsenal' in the Brute's json"""
    from iqm import write_iqm
    import shutil
    if not os.path.exists(f'{OUT}/models/{char}/{char}.json'): return
    R, t, jn, joints = hand_frame(char, 'plasma_rifle')
    bind = [[(j[2], j[3], (1.0, 1.0, 1.0)) for j in joints]]
    od = f'{OUT}/models/{char}'
    meta = json.load(open(f'{od}/{char}.json'))
    for name, wid in BRUTE_COV_GUNS.items():
        d = pickle.load(open(f'{OUT}/weapons/{wid}/{wid}.pkl', 'rb'))
        ms = []
        for k, m in enumerate(d['meshes']):
            n = len(m['pos'])
            bidx = np.zeros((n, 4), np.uint8); bw = np.zeros((n, 4), np.uint8); bidx[:, 0] = jn; bw[:, 0] = 255
            ms.append(dict(name=f'{wid}_{k}', material=m['material'], pos=m['pos'] @ R.T + t, nrm=m['nrm'] @ R.T,
                           uv=m['uv'], bidx=bidx, bw=bw, tris=m['tris']))
            shutil.copy(f'{OUT}/weapons/{wid}/{m["material"]}', f'{od}/{m["material"]}')
        fn = f'{char}_w_{name}.iqm'
        write_iqm(f'{od}/{fn}', joints, ms, [dict(name='bind', fps=30.0, loop=True, frames=bind)])
        meta.setdefault('arsenal', {})[name] = dict(model=fn, wid=wid, materials=[m['material'] for m in d['meshes']])
    json.dump(meta, open(f'{od}/{char}.json', 'w'), indent=1)
    print(char, 'Covenant two-handed gun overlays', len(BRUTE_COV_GUNS))

if __name__ == '__main__':
    if sys.argv[1:2] == ['brute_cov']: brute_cov_overlays()
    elif sys.argv[1:2] == ['overlays']: overlays(); brute_overlays(); brute_cov_overlays()
    else: main(sys.argv[1:])
