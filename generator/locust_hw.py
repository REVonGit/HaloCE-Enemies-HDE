"""Halo Wars' Locust, for the Covenant pack (the user's "port the locust into the covenant enemy pack as a replacement
for the arachnotron"): the walker of Halo Wars: Definitive Edition, its model, its animations and its skin, read from
the game's own files and written as the pack's HCE_Locust body.

Source ("Raw Assets/Halo Wars Locust", the game's files as they come out of its scenarioshared.era:
    python3 generator/locust_hw.py --extract "<...>/steamapps/common/HaloWarsDE"
 copies them there; lib/hw_era.py reads the archive):
    locust_damaged_01.ugx   the body (the game's 'locust_01.vis' names it as the model, 156 rigid pieces on 21 bones)
    locust_head_01.ugx      the head, which the game hangs on the body's bone_head_attach as its turret
    idle_01 / walk_01 / beamattack_01 / death_01 .uax     its animations (Granny curves)
    locus01_df / locus01_xf .ddx     its colour map, and the mask of its frame (the armour plates are the rest)
    supplydepot_02_df .ddx           the flat blue of its glowing parts (the body's and the head's second material)
    play_chimera_walk / play_metal_med .wem, .ogg    its walking loop (the event its walk animation plays) and the
                                     clank the game adds per foot on metal, out of the game's Sounds.pck (Wwise Vorbis;
                                     the .ogg beside each is hcs64's ww2ogg's decode, re-encoded): install() copies them
                                     to sounds/hce_locust and writes sndinfo.locust
Written (packs/HaloCE_Covenant/models/hce/Locust; and install() puts the Locust's lumps in the pack where a fresh
build_pack.py run left them out: MODELDEF, GLDEFS, its class file's include, its editor number, its bestiary lines):
    Locust.iqm              surfaces: 0 hull, 1 legs, 2 head, 3 glow; joints: the body's 21, then the head's 5 under
                            bone_head_attach (the head's own root is that bone); clips at 30 a second: idle, walk
                            (the game's second-long stride in WALK_FRAMES frames, and on the spot: the game's carries
                            the body forward, here the AI moves it; the ground a stride covers is printed, for the
                            class's walking speed), fire (the beam attack's braced stance), death
    skins/locust.png        the colour map, its plates in Covenant purple, its frame gunmetal, the plates with the
                            Elites' cube-map shine baked in (assets/elite_cubes); locust_major.png (red),
                            locust_ultra.png (white); skins/locust_glow.png
The body's third material (the broken faces inside its pieces, shown in the game as they are shot off) is left out.

Halo Wars' axes are x right... of a left-handed set (y up, z forward, its left legs at -x); the IQM's are x forward,
y left, z up: a mirror, so the triangles are wound the other way. One Halo Wars unit is SCALE map units across (the
MODELDEF's Scale 1 1 1.2 gives the height its 1.2), which stands the Locust about 92 high: smaller than the game's
(it stands in for Doom's Arachnotron, in the rooms built for one)."""
import os, sys, shutil
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'lib')]
import hw_ugx, hw_uax
from iqm import write_iqm
RAW = os.path.join(HERE, '..', 'Raw Assets', 'Halo Wars Locust')
OUT = os.path.join(HERE, '..', 'packs', 'HaloCE_Covenant', 'models', 'hce', 'Locust')
SCALE = 6.8
FPS = 30
FILES = [r'art\covenant\vehicle\locust_01\locust_damaged_01.ugx', r'art\covenant\vehicle\locust_01\locust_head_01.ugx',
         r'art\covenant\vehicle\locust_01\idle_01.uax', r'art\covenant\vehicle\locust_01\walk_01.uax',
         r'art\covenant\vehicle\locust_01\beamattack_01.uax',
         r'art\covenant\vehicle\locust_01\death_01.uax', r'art\covenant\vehicle\locust_01\locus01_df.ddx',
         r'art\covenant\vehicle\locust_01\locus01_xf.ddx', r'art\covenant\building\supplydepot_01\supplydepot_02_df.ddx']
# clip name, source, looping
CLIPS = [('idle', 'idle_01', True), ('walk', 'walk_01', True), ('fire', 'beamattack_01', True), ('death', 'death_01', False)]
WALK_FRAMES = 20                                         # the stride in two thirds of a second: 2.8 map units a tic
CB = np.array([[0.0, 0, 1], [-1, 0, 0], [0, 1, 0]])      # Halo Wars (x, y, z) -> IQM (z, -x, y)
# the ranks: skin, the plates' colour, the Elites' cube maps it reflects (0 blue, 1 magenta, 3 silver; purple the two
# between), brightness
RANKS = [('locust', (138, 58, 200), (0, 1), 1.75), ('locust_major', (196, 30, 36), (1,), 1.75), ('locust_ultra', (226, 228, 240), (3,), 1.45)]
SHINE = 0.9                                              # the reflection's strength (an Elite's is 1.0)


def extract(game):
    """the Locust's files out of the game's scenarioshared.era into RAW"""
    import hw_era
    era = hw_era.Era(os.path.join(game, 'scenarioshared.era')); os.makedirs(RAW, exist_ok=True)
    want = {f.lower(): f for f in FILES}
    for f in era.files[1:]:
        if f['name'].lower() in want:
            open(os.path.join(RAW, f['name'].split('\\')[-1]), 'wb').write(era.data(f)); want.pop(f['name'].lower())
    assert not want, 'not in the archive: %s' % list(want.values())


def qmat(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
def mquat(m):
    t = np.trace(m)
    if t > 0:
        s = np.sqrt(t + 1.0) * 2; q = [(m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s, 0.25 * s]
    elif m[0, 0] > m[1, 1] and m[0, 0] > m[2, 2]:
        s = np.sqrt(1.0 + m[0, 0] - m[1, 1] - m[2, 2]) * 2; q = [0.25 * s, (m[0, 1] + m[1, 0]) / s, (m[0, 2] + m[2, 0]) / s, (m[2, 1] - m[1, 2]) / s]
    elif m[1, 1] > m[2, 2]:
        s = np.sqrt(1.0 + m[1, 1] - m[0, 0] - m[2, 2]) * 2; q = [(m[0, 1] + m[1, 0]) / s, 0.25 * s, (m[1, 2] + m[2, 1]) / s, (m[0, 2] - m[2, 0]) / s]
    else:
        s = np.sqrt(1.0 + m[2, 2] - m[0, 0] - m[1, 1]) * 2; q = [(m[0, 2] + m[2, 0]) / s, (m[1, 2] + m[2, 1]) / s, 0.25 * s, (m[1, 0] - m[0, 1]) / s]
    q = np.array(q); return q / np.linalg.norm(q)


def skeleton(body, head):
    """the two models' bones as one list of (name, parent, bind rotation 3x3, bind position), in Halo Wars' space,
    the rotation as it turns a column vector; and the maps from each model's bone index to the list's"""
    def binds(u): return [np.linalg.inv(b['mat']) for b in u['bones']]         # (a row vector's bone -> model)
    bones = []; bmap = {}; hmap = {}
    for i, (b, w) in enumerate(zip(body['bones'], binds(body))):
        bmap[i] = len(bones); bones.append((b['name'], b['parent'], w[:3, :3].T.copy(), w[3, :3].copy()))
    attach = [b[0] for b in bones].index('bone_head_attach')
    for i, (b, w) in enumerate(zip(head['bones'], binds(head))):
        if b['parent'] < 0: hmap[i] = attach; continue                         # (the head's root is the body's bone)
        hmap[i] = len(bones); bones.append((b['name'], hmap[b['parent']], w[:3, :3].T.copy(), w[3, :3].copy()))
    return bones, bmap, hmap


def locals_of(bones):
    """each bone's bind against its parent: (rotation, position)"""
    out = []
    for name, par, r, t in bones:
        if par < 0: out.append((r, t)); continue
        pr, pt = bones[par][2], bones[par][3]
        out.append((pr.T @ r, pr.T @ (t - pt)))
    return out


def pose(bones, bind, tracks, g, t):
    """the model-space (rotation, position) of every bone at time t of an animation: a bone's track gives its
    rotation and position against its parent, each where it has a curve, else its bind's (scales are not carried: the
    game's only one is a foot's export artefact)"""
    out = []
    for i, (name, par, _, _) in enumerate(bones):
        r, p = bind[i]
        tr = tracks.get(name)
        if tr:
            o = hw_uax.curve(g, *tr['curves'][0], 4); c = hw_uax.curve(g, *tr['curves'][1], 3)
            r = qmat(hw_uax.sample(o, t, True)) if o else np.eye(3)
            p = np.asarray(hw_uax.sample(c, t), float) if c else np.zeros(3)
        if par < 0: out.append((r, p))
        else: pr, pp = out[par]; out.append((pr @ r, pp + pr @ p))
    return out


def to_iqm(world, bones, scale=None):
    """model-space (rotation, position) per bone, Halo Wars' -> the IQM's parent-relative (t, q, s) per joint"""
    scale = scale or SCALE
    conv = [(CB @ r @ CB.T, scale * (CB @ p)) for r, p in world]
    out = []
    for i, (name, par, _, _) in enumerate(bones):
        r, p = conv[i]
        if par >= 0: pr, pp = conv[par]; r, p = pr.T @ r, pr.T @ (p - pp)
        out.append((tuple(p), tuple(mquat(r)), (1.0, 1.0, 1.0)))
    return out


def meshes_of(u, bmap, group, scale=None):
    """a model's sections as IQM meshes by group(material index, bone name) -> surface name (None: left out)"""
    out = {}
    for s in u['secs']:
        g = group(s['mat'], u['bones'][s['rigid']]['name'])
        if g is None: continue
        f = hw_ugx.fields(s); n = len(f['P'])
        m = out.setdefault(g, dict(pos=[], nrm=[], uv=[], bidx=[], tris=[], n=0))
        m['pos'].append((scale or SCALE) * (f['P'][:, :3].astype(float) @ CB.T)); m['nrm'].append(f['N'].astype(float) @ CB.T)
        m['uv'].append(f['T0'].astype(float))
        m['bidx'].append(np.full(n, bmap[s['rigid']])); m['tris'].append(s['tris'][:, ::-1] + m['n']); m['n'] += n
    return out


def plate_skins(df, xf, meshes, material, ranks):
    """a Halo Wars colour map (df, 0..255 floats) and its frame mask (xf, 0..1, the map's size) -> one skin (0..1
    floats) per (name, plates' colour, cube maps, brightness) of ranks, in a dict by name"""
    from PIL import Image
    from texmath import raster_normals, bake_reflection
    # as the game shows a Covenant Locust (the user's picture of one, "this is how [it] should be colored"): its armour
    # plates, the map's light grey, in the rank's colour, shaded by the map; the frame under them (the mask's
    # white, the map's dark blue) in dark gunmetal
    lum = df.mean(axis=2, keepdims=True) / 255.0
    frame = np.array([92.0, 96, 108]) * np.clip(0.25 + 2.4 * lum, 0, 1.4)
    # the plates shine as the Elites' armour does (the user's "give the purple parts the same shiny rendering as the
    # elites"): Halo's rank cube map reflected off each texel's own normal, baked in (texmath.bake_reflection, what
    # build_pack.add_shine does for an Elite), under a mask of the plates less their dark panel lines
    n = raster_normals(meshes, material, df.shape[1::-1])
    spec = ((1 - xf) * np.clip(lum * 1.9 - 0.25, 0, 1))[..., 0].astype(np.float32)
    def cube(i): return [np.asarray(Image.open(os.path.join(HERE, 'assets', 'elite_cubes', '%d_%d.png' % (i, f))).resize((256, 256), Image.BICUBIC), np.float32) / 255 for f in range(6)]
    out = {}
    for name, colour, ci, gain in ranks:
        plates = np.array(colour, float) * np.clip(lum * gain, 0, 1.6)
        rgb = np.clip(plates * (1 - xf) + frame * xf, 0, 255).astype(np.float32) / 255.0
        faces = [sum(f) / len(ci) for f in zip(*[cube(i) for i in ci])]
        out[name] = bake_reflection(rgb, n, spec, faces, SHINE)
    return out


def skins(meshes):
    """the three skins (locust.png purple, locust_major.png red, locust_ultra.png white) and the glow's"""
    from PIL import Image
    os.makedirs(os.path.join(OUT, 'skins'), exist_ok=True)
    df = np.asarray(Image.open(os.path.join(RAW, 'locus01_df.ddx')).convert('RGB'), float)
    xf = np.asarray(Image.open(os.path.join(RAW, 'locus01_xf.ddx')).convert('L').resize(df.shape[1::-1], Image.LANCZOS), float)[..., None] / 255.0
    for name, rgb in plate_skins(df, xf, meshes, 'locust', RANKS).items():
        Image.fromarray((rgb * 255).astype(np.uint8)).save(os.path.join(OUT, 'skins', name + '.png'))
    Image.open(os.path.join(RAW, 'supplydepot_02_df.ddx')).convert('RGB').save(os.path.join(OUT, 'skins', 'locust_glow.png'))


def build():
    body = hw_ugx.load(os.path.join(RAW, 'locust_damaged_01.ugx')); head = hw_ugx.load(os.path.join(RAW, 'locust_head_01.ugx'))
    bones, bmap, hmap = skeleton(body, head); bind = locals_of(bones)
    def tex(u): return [m.get('diffuse', '').split('\\')[-1] for m in hw_ugx.materials(u)]
    bt, ht = tex(body), tex(head)
    def bgroup(mat, bone):
        if bt[mat] == 'locus01_df': return 'legs' if '_leg_' in bone else 'hull'
        return 'glow' if bt[mat].startswith('supplydepot') else None
    def hgroup(mat, bone): return 'head' if ht[mat] == 'locus01_df' else 'glow' if ht[mat].startswith('supplydepot') else None
    parts = meshes_of(body, bmap, bgroup)
    for k, m in meshes_of(head, hmap, hgroup).items():
        if k in parts:
            d = parts[k]
            for f in ('pos', 'nrm', 'uv', 'bidx'): d[f] += m[f]
            d['tris'] += [t + d['n'] for t in m['tris']]; d['n'] += m['n']
        else: parts[k] = m
    meshes = []
    for name in ('hull', 'legs', 'head', 'glow'):
        m = parts[name]; n = m['n']
        bi = np.zeros((n, 4), np.uint8); bi[:, 0] = np.concatenate(m['bidx']); bw = np.zeros((n, 4), np.uint8); bw[:, 0] = 255
        meshes.append(dict(name=name, material='locust_glow' if name == 'glow' else 'locust', pos=np.concatenate(m['pos']),
                           nrm=np.concatenate(m['nrm']), uv=np.concatenate(m['uv']), bidx=bi, bw=bw, tris=np.concatenate(m['tris'])))
    joints = [(b[0], b[1]) + j for b, j in zip(bones, to_iqm([(b[2], b[3]) for b in bones], bones))]
    anims = []; info = {}
    for name, src, loop in CLIPS:
        a = hw_uax.load(os.path.join(RAW, src + '.uax')); tracks = {}
        for t in a['tracks']: tracks.setdefault(t['name'], t)          # (the first GrannyRootBone is the body's)
        n = WALK_FRAMES if name == 'walk' else int(round(a['duration'] * FPS)); frames = []; last = a['duration'] - 1e-4
        body = [b[0] for b in bones].index('bone_body')
        stride = pose(bones, bind, tracks, a['g'], last)[body][1] - pose(bones, bind, tracks, a['g'], 0.0)[body][1]
        for i in range(n if loop else n + 1):
            t = min(a['duration'] * i / n, last); w = pose(bones, bind, tracks, a['g'], t)
            if name == 'walk':                                          # on the spot: the stride's ground taken back out
                w = [(r, p - stride * (t / a['duration']) * (bones[k][1] >= 0)) for k, (r, p) in enumerate(w)]
            frames.append(to_iqm(w, bones))
        if name == 'walk': info['stride'] = round(float(np.linalg.norm(stride)) * SCALE, 1)
        anims.append(dict(name=name, fps=FPS, loop=loop, frames=frames)); info[name] = len(frames)
    os.makedirs(OUT, exist_ok=True)
    size = write_iqm(os.path.join(OUT, 'Locust.iqm'), joints, meshes, anims)
    skins(meshes)
    print('Locust.iqm: %d bytes, %d joints, %s, clips %s' % (size, len(joints), ', '.join('%s %d tris' % (m['name'], len(m['tris'])) for m in meshes), info))
    return joints, meshes, anims


PACK = os.path.join(HERE, '..', 'packs', 'HaloCE_Covenant')
MODELDEF = '// the Locust (generator/locust_hw.py): surfaces 0 hull, 1 legs, 2 head, 3 its glowing parts; a skin per rank\nModel HCE_Locust\n{\n\tPath "models/hce/Locust"\n\tModel 0 "Locust.iqm"\n\tSurfaceSkin 0 0 "skins/locust.png"\n\tSurfaceSkin 0 1 "skins/locust.png"\n\tSurfaceSkin 0 2 "skins/locust.png"\n\tSurfaceSkin 0 3 "skins/locust_glow.png"\n\tScale 1.0 1.0 1.2\n\tUseActorPitch\n\tUseActorRoll\n\tBaseFrame\n\tFrameIndex HCEM A 0 0\n}\n\nModel HCE_BossArachnotronLocust\n{\n\tPath "models/hce/Locust"\n\tModel 0 "Locust.iqm"\n\tSurfaceSkin 0 0 "skins/locust.png"\n\tSurfaceSkin 0 1 "skins/locust.png"\n\tSurfaceSkin 0 2 "skins/locust.png"\n\tSurfaceSkin 0 3 "skins/locust_glow.png"\n\tScale 1.0 1.0 1.2\n\tUseActorPitch\n\tUseActorRoll\n\tBaseFrame\n\tFrameIndex HCEM A 0 0\n}\n\nModel HCE_LocustMajor\n{\n\tPath "models/hce/Locust"\n\tModel 0 "Locust.iqm"\n\tSurfaceSkin 0 0 "skins/locust_major.png"\n\tSurfaceSkin 0 1 "skins/locust_major.png"\n\tSurfaceSkin 0 2 "skins/locust_major.png"\n\tSurfaceSkin 0 3 "skins/locust_glow.png"\n\tScale 1.0 1.0 1.2\n\tUseActorPitch\n\tUseActorRoll\n\tBaseFrame\n\tFrameIndex HCEM A 0 0\n}\n\nModel HCE_BossArachnotronLocustMajor\n{\n\tPath "models/hce/Locust"\n\tModel 0 "Locust.iqm"\n\tSurfaceSkin 0 0 "skins/locust_major.png"\n\tSurfaceSkin 0 1 "skins/locust_major.png"\n\tSurfaceSkin 0 2 "skins/locust_major.png"\n\tSurfaceSkin 0 3 "skins/locust_glow.png"\n\tScale 1.0 1.0 1.2\n\tUseActorPitch\n\tUseActorRoll\n\tBaseFrame\n\tFrameIndex HCEM A 0 0\n}\n\nModel HCE_LocustUltra\n{\n\tPath "models/hce/Locust"\n\tModel 0 "Locust.iqm"\n\tSurfaceSkin 0 0 "skins/locust_ultra.png"\n\tSurfaceSkin 0 1 "skins/locust_ultra.png"\n\tSurfaceSkin 0 2 "skins/locust_ultra.png"\n\tSurfaceSkin 0 3 "skins/locust_glow.png"\n\tScale 1.0 1.0 1.2\n\tUseActorPitch\n\tUseActorRoll\n\tBaseFrame\n\tFrameIndex HCEM A 0 0\n}\n\nModel HCE_BossArachnotronLocustUltra\n{\n\tPath "models/hce/Locust"\n\tModel 0 "Locust.iqm"\n\tSurfaceSkin 0 0 "skins/locust_ultra.png"\n\tSurfaceSkin 0 1 "skins/locust_ultra.png"\n\tSurfaceSkin 0 2 "skins/locust_ultra.png"\n\tSurfaceSkin 0 3 "skins/locust_glow.png"\n\tScale 1.0 1.0 1.2\n\tUseActorPitch\n\tUseActorRoll\n\tBaseFrame\n\tFrameIndex HCEM A 0 0\n}\n'
GLDEFS = '// the Locust\'s skins: the pack\'s dissolve shader (a hardlight kill), its glowing parts drawn bright\nmaterial texture "models/hce/Locust/skins/locust.png"\n{\n\tshader "shaders/hce_derez.fp"\n\tbrightmap "models/hce/brightmap_none.png"\n}\nmaterial texture "models/hce/Locust/skins/locust_major.png"\n{\n\tshader "shaders/hce_derez.fp"\n\tbrightmap "models/hce/brightmap_none.png"\n}\nmaterial texture "models/hce/Locust/skins/locust_ultra.png"\n{\n\tshader "shaders/hce_derez.fp"\n\tbrightmap "models/hce/brightmap_none.png"\n}\nmaterial texture "models/hce/Locust/skins/locust_glow.png"\n{\n\tshader "shaders/hce_derez.fp"\n\tbrightmap "models/hce/brightmap_full.png"\n}\n'
BESTIARY = ['E\tHCE_Locust\tCovenant\tLocust\tLocust\tHU00\tLocust\t30509\tFocus Beam', 'E\tHCE_LocustMajor\tCovenant\tLocust\tLocust Major\tHU8N\tLocust\t30578\tFocus Beam', 'E\tHCE_LocustUltra\tCovenant\tLocust\tLocust Ultra\tHU8O\tLocust\t30579\tFocus Beam', "L\tLocust\tShua'ee-pattern Locust. A Covenant walker built for mining and turned on fortifications: four legs, a small hull, and a long head that throws a focused plasma beam. It is slow and keeps its distance. The beam takes a moment to find you and burns hotter the longer it holds, so keep moving or put a wall in its way; the walker itself takes a great deal of fire before it buckles and blows apart. Its ranks are worn on its plates, as the Elites wear theirs: purple, the Major's red, the Ultra's white, each tougher than the last and with a hotter, longer beam."]
SNDINFO = '// the Locust (Halo Wars): its walking loop, and its feet on metal\nHCE/Locust/Walk "sounds/hce_locust/walk.ogg"\nHCE/Locust/Metal "sounds/hce_locust/metal.ogg"\n$limit HCE/Locust/Metal 4\n'
def install():
    """the Locust's lumps in the Covenant pack, for a pack build_pack.py has just written afresh (it knows nothing
    of the Locust): its MODELDEF and GLDEFS, its class file (generator/pack's copy) and the include for it, its
    editor number and its bestiary lines. Each only where it is missing."""
    open(os.path.join(PACK, 'modeldef.hce_locust'), 'w').write(MODELDEF); open(os.path.join(PACK, 'gldefs.hce_locust'), 'w').write(GLDEFS)
    shutil.copy(os.path.join(HERE, 'pack', 'ZScript', 'HaloCE', 'hce_locust.zsc'), os.path.join(PACK, 'ZScript', 'HaloCE', 'hce_locust.zsc'))
    os.makedirs(os.path.join(PACK, 'sounds', 'hce_locust'), exist_ok=True)
    for src, dst in (('play_chimera_walk', 'walk'), ('play_metal_med', 'metal')):
        shutil.copy(os.path.join(RAW, src + '.ogg'), os.path.join(PACK, 'sounds', 'hce_locust', dst + '.ogg'))
    open(os.path.join(PACK, 'sndinfo.locust'), 'w').write(SNDINFO)
    def patch(name, has, fn):
        p = os.path.join(PACK, name); s = open(p).read()
        if has not in s: open(p, 'w').write(fn(s))
    inc = '#include "ZScript/HaloCE/hce_covenant.zsc"\n'
    patch('zscript.txt', 'hce_locust.zsc', lambda s: s.replace(inc, inc + '#include "ZScript/HaloCE/hce_locust.zsc"\n'))
    patch('mapinfo.txt', 'HCE_Locust\n', lambda s: s.replace('\t30510 = HCE_Geist', '\t30509 = HCE_Locust\n\t30510 = HCE_Geist'))
    patch('mapinfo.txt', 'HCE_LocustMajor', lambda s: s.replace('\t30510 = HCE_Geist', '\t30510 = HCE_Geist\n\t30578 = HCE_LocustMajor\n\t30579 = HCE_LocustUltra'))
    def best(s):
        l = [x for x in s.split('\n') if not x.startswith('E\tHCE_Locust') and not x.startswith('L\tLocust\t')]
        i = next(k for k, x in enumerate(l) if x.startswith('E\t')); l[i:i] = BESTIARY[:-1]
        j = next(k for k, x in enumerate(l) if x.startswith('L\t')); l.insert(j, BESTIARY[-1]); return '\n'.join(l)
    patch('hcebest.covenant', 'HCE_LocustUltra', best)


if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[1] == '--extract': extract(sys.argv[2])
    build(); install()
