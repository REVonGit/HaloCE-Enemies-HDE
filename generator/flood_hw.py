"""Halo Wars' Flood forms, for the Flood pack (the user's "get the bomber, and thrasher"): the Bomber form
(the floating sac that drops infection forms; here the Pain Elemental's stand-in, and what an infected Engineer
becomes) and the Thrasher form (the game's files call it the "rhinodillo": the charging brute). Read from Halo Wars:
Definitive Edition's own files with locust_hw.py's reader (that file's head tells the formats and the axes).

Unlike the Locust and the Scarab, whose pieces each ride one bone, these are skinned bodies: a vertex carries up to
four bones and their weights (the UGX pack order's 'S'), and the IQM takes them as they are.

Source ("Raw Assets/Halo Wars Flood/<unit>"; `python3 generator/flood_hw.py --extract "<...>/HaloWarsDE"` copies the
files there out of the game's scenarioshared.era). Written: packs/HaloCE_Flood/models/hce/<Name>/<Name>.iqm and
skins/<skin>.png, and install() puts the lumps in the Flood pack (MODELDEF, GLDEFS, the include of the hand-written
class file hce_flood_hw.zsc, editor numbers, bestiary lines), each only where it is missing.

After them, seven from the Leader Overhaul Mod (v1.7.1; the mod team's own models and animations): the Abomination, the
Spawner, Infestor and Seeder forms and the pure Tank, Stalker and Ranged forms. Their files are the mod's
ModData/art/flood/<infantry|air>/<unit> folders, copied by hand into "Raw Assets/Halo Wars Flood/<Name>". The mod's
exporters differ from the game's: lib/hw_ugx.py tells their bone names, and the scales and mirrorings of their skeletons
are told above pose_aff() below. Their vertices carry no blend weights worth the name (each rides its first bone).

A clip that walks (the game's carries the body's 'Bip01' forward) is put on the spot, the AI moving the body; the
ground a stride covers is printed, for the class's speed."""
import os, sys, shutil
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'lib')]
import hw_ugx, hw_uax
import locust_hw as L
from scarab_hw import skeleton
from iqm import write_iqm
RAW = os.path.join(HERE, '..', 'Raw Assets', 'Halo Wars Flood')
PACK = os.path.join(HERE, '..', 'packs', 'HaloCE_Flood')
FPS = 30
# name: the game's folder, its model, its colour map, map units to a Halo Wars unit, the height (Halo Wars units) of
# the model that stands at the actor's feet, and its clips (name, the game's animation, looping)
UNITS = {
    'FloodBomber': dict(dir='art\\flood\\air\\bomber_01\\', model='bomber_01', skin='bomber_df', scale=8.0, floor=-2.6,
                        clips=[('idle', 'idle_01', True), ('idle2', 'idle_02', True), ('bomb', 'bombattack_01', False)]),      # (it bursts: no death clip)
    'FloodThrasher': dict(dir='art\\flood\\vehicle\\rhinodillo_01\\', model='rhinodillo_01', skin='ramadillo_01_df', scale=6.5, floor=0.0,
                          clips=[('idle', 'idle_01', True), ('roar', 'roar_01', False), ('walk', 'walk_01', True), ('run', 'run_01', True),
                                 ('melee1', 'meleeattack_01', False), ('melee2', 'meleeattack_02', False), ('bash', 'bashattack_01', False),
                                 ('death', 'death_01', False)]),
    # the Leader Overhaul Mod's Flood (its own models and animations, read from the mod's ModData\\art\\flood): 'tall' is
    # the standing height in map units in place of a scale, and the floor is found from the standing pose
    'FloodAbomination': dict(mod='infantry\\abomination_01', model='abomination_01', skin='abomination_01_df', tall=150,
                             clips=[('idle', 'idle_01', True), ('walk', 'walk_01', True), ('melee1', 'attack_01', False), ('melee2', 'attack_02', False),
                                    ('slam', 'slam_attack_01', False), ('spit', 'air_attack_01', False), ('death', 'death_01', False)]),
    'FloodSpawner': dict(mod='infantry\\spawnerform_01', model='spawnerform_01', skin='spawner_df', tall=96,
                         clips=[('idle', 'idle_01', True), ('walk', 'walk_01', True), ('melee1', 'attack_01', False), ('spawn', 'attack_spawn_01', False),
                                ('death', 'death_01', False)]),
    'FloodInfestor': dict(mod='infantry\\infestorform_01', model='infestorform_01', skin='vehinfector_df', tall=36, keep=True,
                          clips=[('idle', 'idle_01', True), ('walk', 'walk_01', True), ('run', 'run_01', True), ('melee1', 'attack_01', False),
                                 ('melee2', 'attack_02', False), ('death', 'death_01', False)]),
    'FloodSeeder': dict(mod='air\\seederform_01', model='seederform_01', skin='airboneinfector_df', tall=64, scale=10.0, floor=-2.4,      # (it lies along its way: by its length, hung mid-box)
                        clips=[('idle', 'idle_01', True), ('move', 'idle_02', True), ('fire', 'attack_01', False)]),               # (it bursts: no death clip)
    'FloodTank': dict(mod='infantry\\tankform_01', model='tankform_01', skin='tankform_01_df', tall=80,
                      clips=[('idle', 'idle_01', True), ('walk', 'walk_01', True), ('run', 'jog_01', True), ('melee1', 'attack_01', False),
                             ('melee2', 'attack_02', False), ('melee3', 'attack_03', False), ('death', 'death_01', False)]),
    'FloodStalker': dict(mod='infantry\\stalkerform_01', model='stalkerform_01', skin='stalkerform_01_df', tall=46,
                         clips=[('idle', 'idle_01', True), ('walk', 'walk_01', True), ('run', 'jog_01', True), ('melee1', 'meleeattack_01', False),
                                ('melee2', 'meleeattack_02', False), ('lunge', 'lunge_01', False), ('death', 'death_01', False)]),
    'FloodRanged': dict(mod='infantry\\rangedform_01', model='rangedform_01', skin='rangedform_01_df', tall=68,
                        clips=[('idle', 'idle_01', True), ('walk', 'walk_01', True), ('fire', 'attack_01', False),
                               ('death', 'death_01', False)]),
}


def extract(game):
    import hw_era
    era = hw_era.Era(os.path.join(game, 'scenarioshared.era'))
    for name, u in UNITS.items():
        if 'mod' in u: continue                                        # (the mod's: copied by hand from its ModData folder)
        want = {(u['dir'] + f).lower() for f in [u['model'] + '.ugx', u['skin'] + '.ddx'] + [c[1] + '.uax' for c in u['clips']]}
        os.makedirs(os.path.join(RAW, name), exist_ok=True)
        for f in era.files[1:]:
            if f['name'].lower() in want:
                open(os.path.join(RAW, name, f['name'].split('\\')[-1]), 'wb').write(era.data(f)); want.discard(f['name'].lower())
        assert not want, 'not in the archive: %s' % sorted(want)


# The mod's skeletons carry a scale (a root 2.25 times over, say), which locust_hw.py's pose() does not: these two do
# the same work with whole matrices, and strip() then takes the scale off each bone's axes (its place keeps it), which
# skins the same as long as a bone's scale holds still through its clips. Some are mirrored, which no rotation is: a
# bone's axes are then mirrored back, in its bind and its poses alike (the Abomination's exporter's: bind and root track
# both mirrored), and where the bind is mirrored and the poses are not (the Infestor's: the game draws its model
# mirrored) the model is mirrored once itself (points, normals, bind), which comes to the same picture.
def strip(r):
    a, _, b = np.linalg.svd(r); q = a @ b
    if np.linalg.det(q) < 0: a[:, -1] *= -1; q = a @ b
    return q
def locals_aff(bones):
    out = []
    for name, par, r, t in bones:
        if par < 0: out.append((r, t)); continue
        pi = np.linalg.inv(bones[par][2]); out.append((pi @ r, pi @ (t - bones[par][3])))
    return out
def pose_aff(bones, bind, tracks, g, t, keep=False):
    """(keep: the bones past the root's keep the model's own places against their parents, taking the clips' turns only:
    the Infestor's clips were made on a skeleton set out otherwise than its model's)"""
    out = []
    for i, (name, par, _, _) in enumerate(bones):
        r, p = bind[i]; p0 = p
        tr = tracks.get(name)
        if tr:
            o = hw_uax.curve(g, *tr['curves'][0], 4); c = hw_uax.curve(g, *tr['curves'][1], 3)
            q = L.qmat(hw_uax.sample(o, t, True)) if o else np.eye(3)
            try:
                k = hw_uax.curve(g, *tr['curves'][2], 9); sc = np.asarray(hw_uax.sample(k, t), float).reshape(3, 3) if k else np.eye(3)
            except NotImplementedError: sc = strip(r).T @ r                  # (a packing not read: the bind's)
            r = q @ sc; p = np.asarray(hw_uax.sample(c, t), float) if c else np.zeros(3)
            if keep and i > 1: p = p0
        if par < 0: out.append((r, p))
        else: pr, pp = out[par]; out.append((pr @ r, pp + pr @ p))
    return out
MIR = np.diag([1.0, 1.0, -1.0])
def fin(world):
    """a pose's matrices as rotations (a mirrored bone's, see build(), turned back the right way round)"""
    return [(strip(r @ MIR if np.linalg.det(r) < 0 else r), p) for r, p in world]


def build(name, u=None, raw=None, pack=None, paint=None):
    """(the last four: another converter's unit, its files, its pack and its own way with the colour map: gorgon_hw.py)"""
    u = u or UNITS[name]; raw = raw or os.path.join(RAW, name); out = os.path.join(pack or PACK, 'models', 'hce', name)
    model = hw_ugx.load(os.path.join(raw, u['model'] + '.ugx'))
    bones, maps = skeleton([model]); bind = L.locals_of(bones); pose = L.pose
    mir = False; G = np.eye(3)
    if 'mod' in u:
        bind = locals_aff(bones); a = hw_uax.load(os.path.join(raw, u['clips'][0][1] + '.uax')); tracks = {}
        for t in a['tracks']: tracks.setdefault(t['name'], t)
        keep = u.get('keep', False); w = pose_aff(bones, bind, tracks, a['g'], 0.0, keep)
        mir = np.mean([(np.linalg.det(b[2]) < 0) != (np.linalg.det(x[0]) < 0) for b, x in zip(bones, w)]) > 0.5; G = np.diag([-1.0, 1.0, 1.0]) if mir else G        # (left for right: it faces as it did)
        if mir: print('    (%s: mirrored)' % name)
        pose = lambda *x: fin(pose_aff(*x, keep))
        bones = [(n, par, r, G @ t) for (n, par, _, t), (r, _) in zip(bones, fin([(G @ b[2], b[3]) for b in bones]))]
    if 'tall' in u: u = dict(stand(u, raw, model, bones, bind, pose, G), **u)        # (a scale of its own stands)
    S = u['scale']; lift = np.array([0.0, -u['floor'], 0.0])           # (Halo Wars' y is up)
    pos, nrm, uv, bi, bw, tris = [], [], [], [], [], []; n = 0
    for s in model['secs']:
        f = hw_ugx.fields(s); k = len(f['P'])
        pos.append(S * ((f['P'][:, :3].astype(float) @ G + lift) @ L.CB.T)); nrm.append(f['N'].astype(float) @ G @ L.CB.T); uv.append(f['T0'].astype(float))
        if 'I' in f:
            w = f['W'].astype(float); w /= np.maximum(w.sum(1, keepdims=True), 1e-6)
            wb = np.round(w * 255).astype(int); wb[:, 0] += 255 - wb.sum(1)                # (they add up to 255)
            bi.append(np.where(wb > 0, f['I'] - 1, 0).astype(np.uint8)); bw.append(wb.astype(np.uint8))      # (a skinned vertex's bones count from 1)
        else:
            i = np.zeros((k, 4), np.uint8); i[:, 0] = s['rigid']; w = np.zeros((k, 4), np.uint8); w[:, 0] = 255; bi.append(i); bw.append(w)
        tris.append((s['tris'] if mir else s['tris'][:, ::-1]) + n); n += k
    skin = name.lower()
    meshes = [dict(name='body', material=skin, pos=np.concatenate(pos), nrm=np.concatenate(nrm), uv=np.concatenate(uv),
                   bidx=np.concatenate(bi), bw=np.concatenate(bw), tris=np.concatenate(tris))]
    def iqm(world): return L.to_iqm([(r, p + lift) for r, p in world], bones, S)
    joints = [(b[0], b[1]) + j for b, j in zip(bones, iqm([(b[2], b[3]) for b in bones]))]
    anims = []; info = {}
    for clip, src, loop in u['clips']:
        a = hw_uax.load(os.path.join(raw, src + '.uax')); tracks = {}
        for t in a['tracks']: tracks.setdefault(t['name'], t)
        k = int(round(a['duration'] * FPS)); last = a['duration'] - 1e-4; frames = []
        w0, w1 = pose(bones, bind, tracks, a['g'], 0.0), pose(bones, bind, tracks, a['g'], last)
        drift = (w1[1][1] - w0[1][1]) * np.array([1.0, 0, 1])              # the body's ground covered, start to end
        walks = loop and np.linalg.norm(drift) > 0.5
        root = np.linalg.norm((w1[0][1] - w0[0][1]) * np.array([1.0, 0, 1])) > 0.5         # (the mod's carry the root itself)
        for i in range(k if loop else k + 1):
            t = min(a['duration'] * i / k, last); w = pose(bones, bind, tracks, a['g'], t)
            if walks: w = [(r, p - drift * (t / a['duration']) * (j > 0 or root)) for j, (r, p) in enumerate(w)]
            frames.append(iqm(w))
        anims.append(dict(name=clip, fps=FPS, loop=loop, frames=frames)); info[clip] = len(frames)
        if walks: info[clip + ' stride'] = round(float(np.linalg.norm(drift)) * S, 1)
    os.makedirs(os.path.join(out, 'skins'), exist_ok=True)
    size = write_iqm(os.path.join(out, name + '.iqm'), joints, meshes, anims)
    from PIL import Image
    if paint: paint(raw, os.path.join(out, 'skins'), meshes)
    else: unify(Image.open(os.path.join(raw, u['skin'] + '.ddx')).convert('RGB').resize((512, 512), Image.LANCZOS), u.get('keep_hue', 0.25)).save(os.path.join(out, 'skins', skin + '.png'))
    P = meshes[0]['pos']
    print('    ' + ' '.join("case '%s': return %d;" % (c, round(k * 35 / FPS)) for c, k in info.items() if ' ' not in c))
    print('%s.iqm: %d bytes, %d joints, %d tris, bounds %s %s, clips %s' % (name, size, len(joints), len(meshes[0]['tris']), P.min(0).round(0), P.max(0).round(0), info))


def stand(u, raw, model, bones, bind, pose, G):
    """the scale and the floor of a body told by its standing height: its first idle frame, skinned"""
    import preview
    a = hw_uax.load(os.path.join(raw, u['clips'][0][1] + '.uax')); tracks = {}
    for t in a['tracks']: tracks.setdefault(t['name'], t)
    def iqm(world): return L.to_iqm(world, bones, 1.0)
    joints = [(b[0], b[1]) + j for b, j in zip(bones, iqm([(b[2], b[3]) for b in bones]))]
    P = []
    for s in model['secs']:
        f = hw_ugx.fields(s); w = f['W'].astype(float); w /= np.maximum(w.sum(1, keepdims=True), 1e-6)
        P.append(dict(pos=f['P'][:, :3].astype(float) @ G @ L.CB.T, bidx=np.where(w > 0, f['I'] - 1, 0), bw=np.round(w * 255)))
    at = [(t, q) for t, q, s in iqm(pose(bones, bind, tracks, a['g'], 0.0))]
    Q = np.concatenate(preview.skin(joints, P, at)); z = Q[:, 2]
    print('    (%s stands %s to %s)' % (u['model'], Q.min(0).round(1), Q.max(0).round(1)))
    return dict(scale=u['tall'] / float(z.max() - z.min()), floor=float(z.min()))


# One Flood: Halo Wars' and the mod's colour maps come grey, orange, pink or near black beside the pack's Flood (Halo
# CE's olive-tan flesh), so each is brought to the pack's own colours: its lightness and its two colour axes (CIE Lab)
# are moved and spread to match those of the pack's Flood flesh maps (FLESH, read as they stand in the pack), a share
# of its own colour differences kept ('keep_hue') so that sacs, mouths and bone still read apart. All are 512 square,
# as the pack's are. (The unused, black parts of a map are left out of the measure and left alone.)
FLESH = ['FloodCarrier/skins/floodcarrier_floodcarrier_0.png', 'FloodHuman/skins/floodhuman_floodhuman_0.png',
         'FloodElite/skins/floodcombatelitestealthunarmed_floodelite_0.png', 'FloodMarine/skins/floodmarine_floodmarine_0.png',
         'FloodInfection/skins/floodinfection_floodinfection_1.png', 'FloodJuggernaut/skins/floodjuggernaut_floodjuggernaut_0.png']
_flesh = []
def flesh():
    from PIL import Image
    from skimage.color import rgb2lab
    if not _flesh:
        px = []
        for f in FLESH:
            a = np.asarray(Image.open(os.path.join(PACK, 'models', 'hce', f)).convert('RGB').resize((128, 128), Image.LANCZOS)).reshape(-1, 3)
            px.append(rgb2lab(a[a.max(1) > 16][None] / 255.0)[0])
        px = np.concatenate(px); _flesh.extend([px.mean(0), px.std(0)])
    return _flesh
def unify(im, keep=0.25):
    from PIL import Image
    from skimage.color import rgb2lab, lab2rgb
    a = np.asarray(im).astype(float) / 255.0; lab = rgb2lab(a); on = np.asarray(im).max(2) > 16
    m, sd = lab[on].mean(0), lab[on].std(0); fm, fs = flesh()
    gain = np.array([fs[0] / max(sd[0], 1e-3), (1 - keep) * fs[1] / max(sd[1], 1e-3) + keep, (1 - keep) * fs[2] / max(sd[2], 1e-3) + keep])
    gain = np.clip(gain, 0.5, 2.0)                                 # (a flat map is not blown up into noise)
    out = (lab - m) * gain + fm
    rgb = np.clip(lab2rgb(out), 0, 1); rgb[~on] = a[~on]
    return Image.fromarray((rgb * 255 + 0.5).astype(np.uint8))


def model(cls, name): return '''Model %s
{
	Path "models/hce/%s"
	Model 0 "%s.iqm"
	SurfaceSkin 0 0 "skins/%s.png"
	Scale 1.0 1.0 1.2
	UseActorPitch
	UseActorRoll
	BaseFrame
	FrameIndex HCEM A 0 0
}
''' % (cls, name, name, name.lower())
CLASSES = [('HCE_FloodBomber', 'FloodBomber'), ('HCE_FloodThrasher', 'FloodThrasher'), ('HCE_BossBaronFloodThrasher', 'FloodThrasher'),
           ('HCE_FloodTank', 'FloodTank'), ('HCE_FloodStalker', 'FloodStalker'), ('HCE_FloodRanged', 'FloodRanged'), ('HCE_FloodInfestor', 'FloodInfestor'),
           ('HCE_FloodSpawner', 'FloodSpawner'), ('HCE_FloodSeeder', 'FloodSeeder'), ('HCE_FloodAbomination', 'FloodAbomination'),
           ('HCE_BossCyberdemonFloodAbomination', 'FloodAbomination')]
MODELDEF = "// Halo Wars' Flood forms, the game's and the Leader Overhaul Mod's (generator/flood_hw.py)\n" + '\n'.join(model(c, n) for c, n in CLASSES) + '''
// the Bomber's pod: an infection form, as it stands, falling
Model HCE_FloodBomberPod
{
	Path "models/hce/FloodInfection"
	Model 0 "FloodInfection.iqm"
	SurfaceSkin 0 0 "skins/floodinfection_floodinfection_0.png"
	SurfaceSkin 0 1 "skins/floodinfection_floodinfection_1.png"
	Scale 80 80 96
	BaseFrame
	FrameIndex HCEM A 0 0
}
'''
GLDEFS = "// Halo Wars' Flood forms: the pack's dissolve shader\n" + ''.join(
    'material texture "models/hce/%s/skins/%s.png"\n{\n\tshader "shaders/hce_derez.fp"\n\tbrightmap "models/hce/brightmap_none.png"\n}\n' % (n, n.lower()) for n in UNITS)
BESTIARY = ["E\tHCE_FloodBomber\tFlood\tBomber Form\tBomber Form\tHU8Q\tFloodBomber\t30581\t-",
            "E\tHCE_FloodThrasher\tFlood\tThrasher Form\tThrasher Form\tHU8R\tFloodThrasher\t30582\t-",
            "E\tHCE_FloodTank\tFlood\tTank Form\tTank Form\tHU8S\tFloodTank\t30583\t-",
            "E\tHCE_FloodStalker\tFlood\tStalker Form\tStalker Form\tHU8T\tFloodStalker\t30584\t-",
            "E\tHCE_FloodRanged\tFlood\tRanged Form\tRanged Form\tHU8U\tFloodRanged\t30585\t-",
            "E\tHCE_FloodInfestor\tFlood\tInfestor Form\tInfestor Form\tHU8V\tFloodInfestor\t30586\t-",
            "E\tHCE_FloodSpawner\tFlood\tSpawner Form\tSpawner Form\tHU8W\tFloodSpawner\t30587\t-",
            "E\tHCE_FloodSeeder\tFlood\tSeeder Form\tSeeder Form\tHU8X\tFloodSeeder\t30588\t-",
            "E\tHCE_FloodAbomination\tFlood\tAbomination\tAbomination\tHU8Y\tFloodAbomination\t30589\t-",
            "L\tFloodBomber\tBomber form. A drifting sac of Flood biomass that carries infection forms over ground the Flood cannot "
            "cross on foot, and lets them fall on whoever is below. It has no other weapon and needs none: left alone it keeps "
            "dropping them. Shoot it down early and from a distance, for it bursts as a carrier does and what it was holding comes "
            "out. An Engineer the Flood has taken becomes one.",
            "L\tFloodThrasher\tThrasher form. A heavy Flood pure form built to break lines: it roars, runs its enemy down on all "
            "fours and lays about with both arms, and a charge that connects throws its victim back. It takes a great deal of "
            "killing. Do not let it close; keep to ground it has to go round, and put everything into it while it comes.",
            "L\tFloodTank\tTank form. The heaviest of the Flood's pure forms, grown from the biomass of many hosts: armour and arm "
            "and little else. It has no ranged attack; it walks its enemy down and beats them flat. Keep your distance and keep "
            "firing; it does not tire and it does not stop.",
            "L\tFloodStalker\tStalker form. The quick pure form: light, low and fast across any ground. It runs its prey down, "
            "lunges from well outside arm's reach and claws. It dies easily when it can be hit; the trouble is hitting it.",
            "L\tFloodRanged\tRanged form. A pure form that has made itself into a gun. It roots where it has a line and looses "
            "volleys of bone spikes; it is slow on its feet and weak once reached. Close with it, or break its line of sight.",
            "L\tFloodInfestor\tInfestor form. A low, four-legged runner with a sack of infection forms slung beneath it. It runs "
            "its enemy down and bites; killed, the sack splits and what it carried comes out. Burn it, or be ready for them.",
            "L\tFloodSpawner\tSpawner form. A walking hive. It is slow and no fighter, but while it can see an enemy it heaves "
            "and lets out infection forms, again and again, and more come out of the body when it falls. Kill it first.",
            "L\tFloodSeeder\tSeeder form. A drifting stalk of Flood biomass that spits bile from above. It is frail and bursts "
            "when shot down, letting out an infection form or two.",
            "L\tFloodAbomination\tAbomination. The Flood's giant: the biomass of a battlefield walking as one body. It swings "
            "with arms like trees, rears and slams the ground to throw back everything near it, and from a distance heaves pods "
            "of infection forms at its enemy. It takes a great deal of killing. Stay out of the slam, stay moving, and do not "
            "let the forms it throws pile up behind you."]
# Their sounds: Halo Wars' own Flood events (its Sounds.pck, by the names the units' .vis files and the game's sound table
# give; Wwise Vorbis decoded with hcs64's ww2ogg, as the Scarab's were), in "Raw Assets/Halo Wars Flood/Sounds" as
# <event>_<n>.wem and .ogg. The game's event, the files it has, the pack's name for the set (HCE/FloodHW/<Name>,
# sounds/hce_flood_hw/<name>_<n>.ogg). The mod's units have no sounds of their own: their .vis files name these.
SOUNDS = [('play_flood_impact', 3, 'Impact'), ('play_tentacle_attack', 3, 'Tentacle'), ('play_flood_artillery_attack', 2, 'Artillery'),
          ('ani_flyflood_attack_spit', 1, 'Spit'), ('play_death_infected_marine', 5, 'Death'), ('play_death_infected_carrier', 3, 'DeathBig'),
          ('play_death_egg_stalk_egg', 2, 'Burst'), ('play_death_flood_swarm', 4, 'Swarm'), ('play_infected_marine_birth', 7, 'Birth'),
          ('play_flood_pod_open', 7, 'PodOpen')]
def sndinfo():
    out = "// Halo Wars' Flood sounds (generator/flood_hw.py)\n"
    for ev, n, name in SOUNDS:
        ids = ['HCE/FloodHW/%s/%d' % (name, i) for i in range(n)]
        out += ''.join('%s "sounds/hce_flood_hw/%s_%d.ogg"\n' % (x, name.lower(), i) for i, x in enumerate(ids))
        out += ('$random HCE/FloodHW/%s { %s }\n' % (name, ' '.join(ids)) if n > 1 else '$alias HCE/FloodHW/%s %s\n' % (name, ids[0]))
        out += '$rolloff HCE/FloodHW/%s 200 1600\n' % name
    return out + '$limit HCE/FloodHW/Impact 4\n$limit HCE/FloodHW/PodOpen 4\n$limit HCE/FloodHW/Spit 4\n'
def install():
    os.makedirs(os.path.join(PACK, 'sounds', 'hce_flood_hw'), exist_ok=True)
    for ev, n, name in SOUNDS:
        for i in range(n): shutil.copy(os.path.join(RAW, 'Sounds', '%s_%d.ogg' % (ev, i)), os.path.join(PACK, 'sounds', 'hce_flood_hw', '%s_%d.ogg' % (name.lower(), i)))
    open(os.path.join(PACK, 'sndinfo.flood_hw'), 'w').write(sndinfo())
    open(os.path.join(PACK, 'modeldef.hce_flood_hw'), 'w').write(MODELDEF); open(os.path.join(PACK, 'gldefs.hce_flood_hw'), 'w').write(GLDEFS)
    shutil.copy(os.path.join(HERE, 'pack', 'ZScript', 'HaloCE', 'hce_flood_hw.zsc'), os.path.join(PACK, 'ZScript', 'HaloCE', 'hce_flood_hw.zsc'))
    def patch(fn, has, fix):
        p = os.path.join(PACK, fn); s = open(p).read()
        if has not in s: open(p, 'w').write(fix(s))
    inc = '#include "ZScript/HaloCE/hce_flood_burst.zsc"\n'
    patch('zscript.txt', 'hce_flood_hw.zsc', lambda s: s.replace(inc, inc + '#include "ZScript/HaloCE/hce_flood_hw.zsc"\n'))
    for b in [x.split('\t') for x in BESTIARY]:                           # (each line where it is missing)
        if b[0] == 'E':
            patch('mapinfo.txt', '= %s\n' % b[1], lambda s: s[:s.rindex('}')] + '\t%s = %s\n' % (b[7], b[1]) + s[s.rindex('}'):])
            def best(s):
                l = s.split('\n'); i = next(k for k, x in enumerate(l) if x.startswith('L\t')); l[i:i] = ['\t'.join(b)]; return '\n'.join(l)
            patch('hcebest.flood', 'E\t%s\t' % b[1], best)
        else: patch('hcebest.flood', 'L\t%s\t' % b[1], lambda s: s.rstrip('\n') + '\n' + '\t'.join(b) + '\n')


if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[1] == '--extract': extract(sys.argv[2])
    for n in UNITS: build(n)
    if '--no-install' not in sys.argv: install()
