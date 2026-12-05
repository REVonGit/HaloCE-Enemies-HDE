"""Halo Wars' Scarab, for the Covenant pack (the user's "lets do the scarab", as the Spider Mastermind's stand-in): the
great walker of Halo Wars: Definitive Edition, read from the game's own files the way locust_hw.py reads the Locust
(its reader and its skin-making are used here; that file's head tells the formats and the axes).

Source ("Raw Assets/Halo Wars Scarab"; `python3 generator/scarab_hw.py --extract "<...>/HaloWarsDE"` copies the files
there out of the game's scenarioshared.era):
    scarab_damaged_01.ugx   the body (273 rigid pieces on 22 bones; the game's 'scarab_01.vis' names it as the model)
    scarab_head_01.ugx      the head with the main beam's muzzle (bone_launchpoint01), on the body's 'Bone Head'
    scarab_rearturret.ugx   the turret's base on the body's back ('Bone Turret_Base')
    plasmagun_01.ugx        the turret's gun ('Bone Turret', its muzzle bone_launchpoint02)
    idle_02 / walk_04 / death_01 .uax       its animations
    scarab_01_df / scarab_01_xf .ddx        its colour map and the mask of its frame
    supplydepot_02_df.ddx                   the flat blue of its glowing parts
    <event>_<n>.wem, .ogg   its sounds, out of the game's Sounds.pck by the events its files name (Wwise Vorbis; the
                            .ogg beside each is hcs64's ww2ogg's decode): play_scarab_footstep_up (a leg lifting, 5),
                            ani_scarab_footstep (a foot coming down, 7), play_ani_scarab_struggle_02 (its death, 2),
                            play_death_large_lowpass (2), play_cov_ghost_plasma_cannon (the turret),
                            play_cov_scarab_beam (the main beam, 2)
Written (packs/HaloCE_Covenant/models/hce/Scarab, and install() puts its lumps in the pack as locust_hw's does):
    Scarab.iqm              surfaces: 0 hull, 1 legs, 2 head, 3 turret, 4 glow. The four models share their bones by
                            name. Clips at 30 a second: idle, walk (on the spot: the game moves its root 25.4 units
                            a stride, here the AI moves the body; WALK_FRAMES frames, the stride printed), death
    skins/scarab.png        plates in Covenant purple with the Elites' shine, frame gunmetal; skins/scarab_glow.png
One Halo Wars unit is SCALE map units across: about 190 across its feet and 120 high, for a Spider Mastermind's room."""
import os, sys, shutil
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'lib')]
import hw_ugx, hw_uax
import locust_hw as L
from iqm import write_iqm
RAW = os.path.join(HERE, '..', 'Raw Assets', 'Halo Wars Scarab')
PACK = os.path.join(HERE, '..', 'packs', 'HaloCE_Covenant')
OUT = os.path.join(PACK, 'models', 'hce', 'Scarab')
SCALE = 6.0
FPS = 30
WALK_FRAMES = 40                # the two-second stride in a second and a third: 3.3 map units a tic
D = 'art\\covenant\\vehicle\\scarab_01\\'
FILES = [D + f for f in ('scarab_damaged_01.ugx', 'scarab_head_01.ugx', 'scarab_rearturret.ugx', 'plasmagun_01.ugx', 'idle_02.uax',
                         'walk_04.uax', 'death_01.uax', 'scarab_01_df.ddx', 'scarab_01_xf.ddx')] + [r'art\covenant\building\supplydepot_01\supplydepot_02_df.ddx']
MODELS = [('scarab_damaged_01', None), ('scarab_head_01', 'head'), ('scarab_rearturret', 'turret'), ('plasmagun_01', 'turret')]
CLIPS = [('idle', 'idle_02', True), ('walk', 'walk_04', True), ('death', 'death_01', False)]
RANKS = [('scarab', (138, 58, 200), (0, 1), 1.75)]
# the game's event, the files it has, the pack's name for the set (sounds/hce_scarab/<name>_<n>.ogg, HCE/Scarab/<Name>)
SOUNDS = [('play_ani_scarab_struggle_02', 2, 'Struggle'), ('play_cov_ghost_plasma_cannon', 1, 'Turret')]
# Halo 3's own Scarab sounds (the user's "get the scarab effects"): out of Halo 3's (MCC) fmod bank halo3/fmod/pc/sfx.fsb,
# whose samples carry their names (FSB5 Vorbis, rebuilt as Ogg by HearthSim's python-fsb5), in "Raw Assets/Halo 3
# Scarab" as <sample>.ogg. The pack's set, and Halo 3's samples for it (sounds/hce_scarab/h3_<set>_<n>.ogg).
H3_RAW = os.path.join(HERE, '..', 'Raw Assets', 'Halo 3 Scarab')
def _n(base, k): return [base + str(i) for i in range(1, k + 1)]
H3_SOUNDS = [('Charge', ['scarab_charge_h3']), ('FireIn', ['scarab_fire_in']), ('FireLoop', ['scarab_fire_loop']), ('FireOut', ['scarab_fire_out']),
             ('Impact', _n('scarab_beam_impacts', 4)), ('Flak', _n('scarab_main_turret', 3)), ('Step', _n('scarab_step', 7)),
             ('Servo', _n('scarab_walk_move', 7)), ('Roar', _n('scarab_roar', 3)), ('DeathRoar', ['scarab_death_roar']),
             ('Destroyed', ['scarab_destroyed_mono']), ('Break', _n('scarab_mech_large', 3)), ('Engine', ['scarab_engine_loop4'])]


def extract(game):
    import hw_era
    era = hw_era.Era(os.path.join(game, 'scenarioshared.era')); os.makedirs(RAW, exist_ok=True)
    want = {f.lower(): f for f in FILES}
    for f in era.files[1:]:
        if f['name'].lower() in want:
            open(os.path.join(RAW, f['name'].split('\\')[-1]), 'wb').write(era.data(f)); want.pop(f['name'].lower())
    assert not want, 'not in the archive: %s' % list(want.values())


def skeleton(models):
    """the models' bones as one list of (name, parent, bind rotation, bind position), a bone two models both have
    (by name) once; and each model's map from its bone index to the list's"""
    bones = []; index = {}; maps = []
    for u in models:
        m = {}
        for i, b in enumerate(u['bones']):
            if b['name'] not in index:
                w = np.linalg.inv(b['mat'])
                index[b['name']] = len(bones); bones.append((b['name'], m[b['parent']] if b['parent'] >= 0 else -1, w[:3, :3].T.copy(), w[3, :3].copy()))
            m[i] = index[b['name']]
        maps.append(m)
    return bones, maps


def build():
    models = [hw_ugx.load(os.path.join(RAW, f + '.ugx')) for f, _ in MODELS]
    bones, maps = skeleton(models); bind = L.locals_of(bones)
    parts = {}
    for u, m, (_, part) in zip(models, maps, MODELS):
        tex = [x.get('diffuse', '').split('\\')[-1] for x in hw_ugx.materials(u)]
        def group(mat, bone):
            if tex[mat].startswith('supplydepot'): return 'glow'
            if tex[mat] != 'scarab_01_df': return None                     # (the broken faces inside its pieces)
            return part or ('legs' if 'Leg' in bone or 'Tip' in bone else 'hull')
        for k, x in L.meshes_of(u, m, group, SCALE).items():
            if k in parts:
                d = parts[k]
                for f in ('pos', 'nrm', 'uv', 'bidx'): d[f] += x[f]
                d['tris'] += [t + d['n'] for t in x['tris']]; d['n'] += x['n']
            else: parts[k] = x
    meshes = []
    for name in ('hull', 'legs', 'head', 'turret', 'glow'):
        m = parts[name]; n = m['n']
        bi = np.zeros((n, 4), np.uint8); bi[:, 0] = np.concatenate(m['bidx']); bw = np.zeros((n, 4), np.uint8); bw[:, 0] = 255
        meshes.append(dict(name=name, material='scarab_glow' if name == 'glow' else 'scarab', pos=np.concatenate(m['pos']),
                           nrm=np.concatenate(m['nrm']), uv=np.concatenate(m['uv']), bidx=bi, bw=bw, tris=np.concatenate(m['tris'])))
    joints = [(b[0], b[1]) + j for b, j in zip(bones, L.to_iqm([(b[2], b[3]) for b in bones], bones, SCALE))]
    anims = []; info = {}
    for name, src, loop in CLIPS:
        a = hw_uax.load(os.path.join(RAW, src + '.uax')); tracks = {}
        for t in a['tracks']: tracks.setdefault(t['name'], t)
        n = WALK_FRAMES if name == 'walk' else int(round(a['duration'] * FPS)); frames = []; last = a['duration'] - 1e-4
        stride = L.pose(bones, bind, tracks, a['g'], last)[0][1] - L.pose(bones, bind, tracks, a['g'], 0.0)[0][1]
        for i in range(n if loop else n + 1):
            t = min(a['duration'] * i / n, last); w = L.pose(bones, bind, tracks, a['g'], t)
            if name == 'walk': w = [(r, p - stride * (t / a['duration'])) for r, p in w]      # on the spot
            frames.append(L.to_iqm(w, bones, SCALE))
        if name == 'walk': info['stride'] = round(float(np.linalg.norm(stride)) * SCALE, 1)
        anims.append(dict(name=name, fps=FPS, loop=loop, frames=frames)); info[name] = len(frames)
    os.makedirs(os.path.join(OUT, 'skins'), exist_ok=True)
    size = write_iqm(os.path.join(OUT, 'Scarab.iqm'), joints, meshes, anims)
    from PIL import Image
    df = np.asarray(Image.open(os.path.join(RAW, 'scarab_01_df.ddx')).convert('RGB').resize((1024, 1024), Image.LANCZOS), float)
    xf = np.asarray(Image.open(os.path.join(RAW, 'scarab_01_xf.ddx')).convert('L').resize((1024, 1024), Image.LANCZOS), float)[..., None] / 255.0
    for nm, rgb in L.plate_skins(df, xf, meshes, 'scarab', RANKS).items():
        Image.fromarray((rgb * 255).astype(np.uint8)).save(os.path.join(OUT, 'skins', nm + '.png'))
    Image.open(os.path.join(RAW, 'supplydepot_02_df.ddx')).convert('RGB').save(os.path.join(OUT, 'skins', 'scarab_glow.png'))
    print('Scarab.iqm: %d bytes, %d joints, %s, clips %s' % (size, len(joints), ', '.join('%s %d tris' % (m['name'], len(m['tris'])) for m in meshes), info))


def model(cls): return '''Model %s
{
	Path "models/hce/Scarab"
	Model 0 "Scarab.iqm"
	SurfaceSkin 0 0 "skins/scarab.png"
	SurfaceSkin 0 1 "skins/scarab.png"
	SurfaceSkin 0 2 "skins/scarab.png"
	SurfaceSkin 0 3 "skins/scarab.png"
	SurfaceSkin 0 4 "skins/scarab_glow.png"
	Scale 1.0 1.0 1.2
	UseActorPitch
	UseActorRoll
	BaseFrame
	FrameIndex HCEM A 0 0
}
''' % cls
MODELDEF = "// the Scarab (generator/scarab_hw.py): surfaces 0 hull, 1 legs, 2 head, 3 turret, 4 its glowing parts\n" + '\n'.join(model(c) for c in ('HCE_Scarab', 'HCE_BossSpiderScarab'))
GLDEFS = "// the Scarab's skins: the pack's dissolve shader, its glowing parts drawn bright\n" + ''.join(
    'material texture "models/hce/Scarab/skins/%s.png"\n{\n\tshader "shaders/hce_derez.fp"\n\tbrightmap "models/hce/brightmap_%s.png"\n}\n' % x for x in (('scarab', 'none'), ('scarab_glow', 'full')))
def sndinfo():
    out = "// the Scarab: Halo Wars' leg strain and turret bolt\n"
    for ev, n, name in SOUNDS:
        ids = ['HCE/Scarab/%s/%d' % (name, i) for i in range(n)]
        out += ''.join('%s "sounds/hce_scarab/%s_%d.ogg"\n' % (x, name.lower(), i) for i, x in enumerate(ids))
        out += '$random HCE/Scarab/%s { %s }\n' % (name, ' '.join(ids))
    out += "// Halo 3's own: its cannon (charge, fire in / loop / out, the beam's strike), its flak battery, its feet and legs, its roars, its death\n"
    for name, files in H3_SOUNDS:
        ids = ['HCE/Scarab/%s/%d' % (name, i) for i in range(len(files))]
        out += ''.join('%s "sounds/hce_scarab/h3_%s_%d.ogg"\n' % (x, name.lower(), i) for i, x in enumerate(ids))
        out += '$random HCE/Scarab/%s { %s }\n' % (name, ' '.join(ids))
    return out + '$limit HCE/Scarab/Step 4\n$limit HCE/Scarab/Servo 3\n$limit HCE/Scarab/Turret 6\n$limit HCE/Scarab/Impact 4\n$limit HCE/Scarab/Break 3\n'
BESTIARY = ["E\tHCE_Scarab\tCovenant\tScarab\tScarab\tHU8P\tScarab\t30580\tFocus Cannon, Plasma Turret",
            "L\tScarab\tProtos-pattern Scarab. The Covenant's great walker: four legs under an armoured hull, a head that throws a "
            "heavy focus beam, and a plasma turret on its back that fires on its own while the head recovers. It is slow and it does "
            "not need to be anything else. The beam takes a moment to find you and burns hotter the longer it holds: keep moving, "
            "break its line with cover, and use the turret's pauses. It takes a very great deal of fire before it comes down, "
            "and it does not come down quietly."]
def install():
    """the Scarab's lumps in the Covenant pack (see locust_hw.install): each only where it is missing"""
    open(os.path.join(PACK, 'modeldef.hce_scarab'), 'w').write(MODELDEF); open(os.path.join(PACK, 'gldefs.hce_scarab'), 'w').write(GLDEFS)
    shutil.copy(os.path.join(HERE, 'pack', 'ZScript', 'HaloCE', 'hce_scarab.zsc'), os.path.join(PACK, 'ZScript', 'HaloCE', 'hce_scarab.zsc'))
    shutil.rmtree(os.path.join(PACK, 'sounds', 'hce_scarab'), ignore_errors=True); os.makedirs(os.path.join(PACK, 'sounds', 'hce_scarab'))
    for name, files in H3_SOUNDS:
        for i, f in enumerate(files): shutil.copy(os.path.join(H3_RAW, f + '.ogg'), os.path.join(PACK, 'sounds', 'hce_scarab', 'h3_%s_%d.ogg' % (name.lower(), i)))
    for ev, n, name in SOUNDS:
        for i in range(n): shutil.copy(os.path.join(RAW, '%s_%d.ogg' % (ev, i)), os.path.join(PACK, 'sounds', 'hce_scarab', '%s_%d.ogg' % (name.lower(), i)))
    open(os.path.join(PACK, 'sndinfo.scarab'), 'w').write(sndinfo())
    def patch(name, has, fn):
        p = os.path.join(PACK, name); s = open(p).read()
        if has not in s: open(p, 'w').write(fn(s))
    inc = '#include "ZScript/HaloCE/hce_covenant.zsc"\n'
    patch('zscript.txt', 'hce_scarab.zsc', lambda s: s.replace(inc, inc + '#include "ZScript/HaloCE/hce_scarab.zsc"\n'))
    patch('mapinfo.txt', 'HCE_Scarab', lambda s: s.replace('\t30510 = HCE_Geist', '\t30510 = HCE_Geist\n\t30580 = HCE_Scarab'))
    def best(s):
        l = s.split('\n'); i = next(k for k, x in enumerate(l) if x.startswith('E\t')); l.insert(i, BESTIARY[0])
        j = next(k for k, x in enumerate(l) if x.startswith('L\t')); l.insert(j, BESTIARY[1]); return '\n'.join(l)
    patch('hcebest.covenant', 'HCE_Scarab', best)


if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[1] == '--extract': extract(sys.argv[2])
    build()
    if '--no-install' not in sys.argv: install()
