"""Halo Wars' two big Flood forms, for the Flood pack (the user's "get the bomber, and thrasher"): the Bomber form
(the floating sac that drops infection forms; here the Pain Elemental's stand-in, and what an infected Engineer
becomes) and the Thrasher form (the game's files call it the "rhinodillo": the charging brute). Read from Halo Wars:
Definitive Edition's own files with locust_hw.py's reader (that file's head tells the formats and the axes).

Unlike the Locust and the Scarab, whose pieces each ride one bone, these are skinned bodies: a vertex carries up to
four bones and their weights (the UGX pack order's 'S'), and the IQM takes them as they are.

Source ("Raw Assets/Halo Wars Flood/<unit>"; `python3 generator/flood_hw.py --extract "<...>/HaloWarsDE"` copies the
files there out of the game's scenarioshared.era). Written: packs/HaloCE_Flood/models/hce/<Name>/<Name>.iqm and
skins/<skin>.png, and install() puts the lumps in the Flood pack (MODELDEF, GLDEFS, the include of the hand-written
class file hce_flood_hw.zsc, editor numbers, bestiary lines), each only where it is missing.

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
}


def extract(game):
    import hw_era
    era = hw_era.Era(os.path.join(game, 'scenarioshared.era'))
    for name, u in UNITS.items():
        want = {(u['dir'] + f).lower() for f in [u['model'] + '.ugx', u['skin'] + '.ddx'] + [c[1] + '.uax' for c in u['clips']]}
        os.makedirs(os.path.join(RAW, name), exist_ok=True)
        for f in era.files[1:]:
            if f['name'].lower() in want:
                open(os.path.join(RAW, name, f['name'].split('\\')[-1]), 'wb').write(era.data(f)); want.discard(f['name'].lower())
        assert not want, 'not in the archive: %s' % sorted(want)


def build(name):
    u = UNITS[name]; raw = os.path.join(RAW, name); out = os.path.join(PACK, 'models', 'hce', name); S = u['scale']
    model = hw_ugx.load(os.path.join(raw, u['model'] + '.ugx'))
    bones, maps = skeleton([model]); bind = L.locals_of(bones)
    lift = np.array([0.0, -u['floor'], 0.0])                           # (Halo Wars' y is up)
    pos, nrm, uv, bi, bw, tris = [], [], [], [], [], []; n = 0
    for s in model['secs']:
        f = hw_ugx.fields(s); k = len(f['P'])
        pos.append(S * ((f['P'][:, :3].astype(float) + lift) @ L.CB.T)); nrm.append(f['N'].astype(float) @ L.CB.T); uv.append(f['T0'].astype(float))
        if 'I' in f:
            w = f['W'].astype(float); w /= np.maximum(w.sum(1, keepdims=True), 1e-6)
            wb = np.round(w * 255).astype(int); wb[:, 0] += 255 - wb.sum(1)                # (they add up to 255)
            bi.append(np.where(wb > 0, f['I'] - 1, 0).astype(np.uint8)); bw.append(wb.astype(np.uint8))      # (a skinned vertex's bones count from 1)
        else:
            i = np.zeros((k, 4), np.uint8); i[:, 0] = s['rigid']; w = np.zeros((k, 4), np.uint8); w[:, 0] = 255; bi.append(i); bw.append(w)
        tris.append(s['tris'][:, ::-1] + n); n += k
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
        w0, w1 = L.pose(bones, bind, tracks, a['g'], 0.0), L.pose(bones, bind, tracks, a['g'], last)
        drift = (w1[1][1] - w0[1][1]) * np.array([1.0, 0, 1])              # the body's ground covered, start to end
        walks = loop and np.linalg.norm(drift) > 0.5
        for i in range(k if loop else k + 1):
            t = min(a['duration'] * i / k, last); w = L.pose(bones, bind, tracks, a['g'], t)
            if walks: w = [(r, p - drift * (t / a['duration']) * (j > 0)) for j, (r, p) in enumerate(w)]
            frames.append(iqm(w))
        anims.append(dict(name=clip, fps=FPS, loop=loop, frames=frames)); info[clip] = len(frames)
        if walks: info[clip + ' stride'] = round(float(np.linalg.norm(drift)) * S, 1)
    os.makedirs(os.path.join(out, 'skins'), exist_ok=True)
    size = write_iqm(os.path.join(out, name + '.iqm'), joints, meshes, anims)
    from PIL import Image
    Image.open(os.path.join(raw, u['skin'] + '.ddx')).convert('RGB').resize((512, 512), Image.LANCZOS).save(os.path.join(out, 'skins', skin + '.png'))
    P = meshes[0]['pos']
    print('%s.iqm: %d bytes, %d joints, %d tris, bounds %s %s, clips %s' % (name, size, len(joints), len(meshes[0]['tris']), P.min(0).round(0), P.max(0).round(0), info))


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
CLASSES = [('HCE_FloodBomber', 'FloodBomber'), ('HCE_FloodThrasher', 'FloodThrasher'), ('HCE_BossBaronFloodThrasher', 'FloodThrasher')]
MODELDEF = "// Halo Wars' Bomber and Thrasher forms (generator/flood_hw.py)\n" + '\n'.join(model(c, n) for c, n in CLASSES) + '''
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
GLDEFS = "// Halo Wars' Bomber and Thrasher forms: the pack's dissolve shader\n" + ''.join(
    'material texture "models/hce/%s/skins/%s.png"\n{\n\tshader "shaders/hce_derez.fp"\n\tbrightmap "models/hce/brightmap_none.png"\n}\n' % (n, n.lower()) for n in UNITS)
BESTIARY = ["E\tHCE_FloodBomber\tFlood\tBomber Form\tBomber Form\tHU8Q\tFloodBomber\t30581\t-",
            "E\tHCE_FloodThrasher\tFlood\tThrasher Form\tThrasher Form\tHU8R\tFloodThrasher\t30582\t-",
            "L\tFloodBomber\tBomber form. A drifting sac of Flood biomass that carries infection forms over ground the Flood cannot "
            "cross on foot, and lets them fall on whoever is below. It has no other weapon and needs none: left alone it keeps "
            "dropping them. Shoot it down early and from a distance, for it bursts as a carrier does and what it was holding comes "
            "out. An Engineer the Flood has taken becomes one.",
            "L\tFloodThrasher\tThrasher form. A heavy Flood pure form built to break lines: it roars, runs its enemy down on all "
            "fours and lays about with both arms, and a charge that connects throws its victim back. It takes a great deal of "
            "killing. Do not let it close; keep to ground it has to go round, and put everything into it while it comes."]
def install():
    open(os.path.join(PACK, 'modeldef.hce_flood_hw'), 'w').write(MODELDEF); open(os.path.join(PACK, 'gldefs.hce_flood_hw'), 'w').write(GLDEFS)
    shutil.copy(os.path.join(HERE, 'pack', 'ZScript', 'HaloCE', 'hce_flood_hw.zsc'), os.path.join(PACK, 'ZScript', 'HaloCE', 'hce_flood_hw.zsc'))
    def patch(fn, has, fix):
        p = os.path.join(PACK, fn); s = open(p).read()
        if has not in s: open(p, 'w').write(fix(s))
    inc = '#include "ZScript/HaloCE/hce_flood_burst.zsc"\n'
    patch('zscript.txt', 'hce_flood_hw.zsc', lambda s: s.replace(inc, inc + '#include "ZScript/HaloCE/hce_flood_hw.zsc"\n'))
    def nums(s):
        i = s.rindex('}'); return s[:i] + '\t30581 = HCE_FloodBomber\n\t30582 = HCE_FloodThrasher\n' + s[i:]
    patch('mapinfo.txt', 'HCE_FloodBomber', nums)
    def best(s):
        l = s.split('\n'); i = next(k for k, x in enumerate(l) if x.startswith('E\t')); l[i:i] = BESTIARY[:2]
        j = next(k for k, x in enumerate(l) if x.startswith('L\t')); l[j:j] = BESTIARY[2:]; return '\n'.join(l)
    patch('hcebest.flood', 'HCE_FloodBomber', best)


if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[1] == '--extract': extract(sys.argv[2])
    for n in UNITS: build(n)
    if '--no-install' not in sys.argv: install()
