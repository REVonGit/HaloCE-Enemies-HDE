"""The Gorgon, for the Covenant pack: Halo Wars' cut Covenant walker (two legs under a long shell set with heavy
needles), as the Leader Overhaul Mod v1.7.1 for Halo Wars: Definitive Edition has it: the game itself ships only its
leftover visual definition; the model and its animations are the mod team's own. Here it is one of the Revenants'
stand-ins (homing needles for homing rockets).

Source: "Raw Assets/Halo Wars Gorgon (Leader Overhaul Mod)" (the mod's ModData/art/covenant/vehicle/gorgon_01, copied by
hand). It is a skinned body from the mod's exporter, so flood_hw.py's build() converts it (that file tells the mod's
skeletons' scales and mirrorings); what is the Gorgon's own is here: its colours, its lumps and its class file's
place. Written: packs/HaloCE_Covenant/models/hce/Gorgon/Gorgon.iqm and skins/gorgon.png.

Its colour map comes grey with a team-colour mask, as the Locust's does, and is coloured as the Locust is
(locust_hw.py plate_skins: the plates in the Covenant's purple with the Elites' shine, the frame gunmetal); its shell,
which the mask leaves out, is given the purple too, a shade deeper, and its needles keep the map's own pink."""
import os, sys, shutil
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'lib')]
import locust_hw as L, flood_hw as F
RAW = os.path.join(HERE, '..', 'Raw Assets', 'Halo Wars Gorgon (Leader Overhaul Mod)')
PACK = os.path.join(HERE, '..', 'packs', 'HaloCE_Covenant')
UNIT = dict(mod='covenant/vehicle/gorgon_01', model='gorgon_01', skin='gorgon_01_df', tall=84,
            clips=[('idle', 'idle_01', True), ('walk', 'walk_01', True), ('run', 'jog_01', True), ('fire', 'attack_01', False),
                   ('death', 'death_02', False), ('death2', 'death_01', False)])
SIZE = (1088, 512)                                  # (the mod's map is 2176 x 1024)
def raster(meshes, vals, size):
    """(H, W, k) of a per-vertex value (N, k) over the skin (as texmath.raster_normals lays normals; gaps from the
    nearest covered texel)"""
    from scipy import ndimage
    W_, H_ = size; m = meshes[0]
    out = np.zeros((H_, W_, vals.shape[1]), np.float32); hit = np.zeros((H_, W_), bool)
    uv = m['uv'] % 1.0 * np.array([W_ - 1, H_ - 1])
    for t in m['tris']:
        p = uv[t]; v = vals[t]
        x0, y0 = np.floor(p.min(0)).astype(int); x1, y1 = np.ceil(p.max(0)).astype(int)
        if x1 - x0 > W_ * 0.6 or y1 - y0 > H_ * 0.6: continue
        xs, ys = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
        v0, v1 = p[1] - p[0], p[2] - p[0]; den = v0[0] * v1[1] - v1[0] * v0[1]
        if abs(den) < 1e-9: continue
        dx, dy = xs - p[0][0], ys - p[0][1]
        b1 = (dx * v1[1] - v1[0] * dy) / den; b2 = (v0[0] * dy - dx * v0[1]) / den; b0 = 1 - b1 - b2
        ins = (b0 >= -0.02) & (b1 >= -0.02) & (b2 >= -0.02); xi, yi = xs[ins] % W_, ys[ins] % H_
        out[yi, xi] = b0[ins, None] * v[0] + b1[ins, None] * v[1] + b2[ins, None] * v[2]; hit[yi, xi] = True
    _, (iy, ix) = ndimage.distance_transform_edt(~hit, return_indices=True)
    return out[iy, ix]


# its colours: the original Gorgon's (the user's picture of Ensemble's model: "make the color scheme similar to the OG
# gorgon"): weathered lavender armour, cobalt blue on its thighs and in a stripe down the top of its shell, a near
# black frame, warm lights, and needles of pale ice
LAVENDER = (182, 132, 214)
COBALT = (44, 78, 226)
WARM = (255, 222, 150)
ICE = ((120, 200, 255), (244, 252, 255))
def paint(raw, out, meshes):
    """skins/gorgon.png and its bright map, gorgon_bright.png: the mod's grey colour map painted in the original
    Gorgon's colours, at the Locust's depth of shade and with the Elites' shine on its armour (the mod's map is twice
    as light on its plates as the Locust's and half as light on its shell). The blue goes where the model says: the
    plates carried by its two upper leg bones, and the shell's top within a few units of its middle line."""
    from PIL import Image, ImageFilter
    df = np.asarray(Image.open(os.path.join(raw, 'gorgon_01_df.png')).convert('RGB').resize(SIZE, Image.LANCZOS), float)
    xf = np.asarray(Image.open(os.path.join(raw, 'gorgon_01_xf.png')).convert('L').resize(SIZE, Image.LANCZOS), float)[..., None] / 255.0
    lum = df.mean(2, keepdims=True) / 255.0
    sat = np.clip((df.max(2, keepdims=True) - df.min(2, keepdims=True) - 40) / 40.0, 0, 1)        # the needles: the map's only colour
    shell = np.zeros(df.shape[:2] + (1,)); shell[:, SIZE[0] * 47 // 100:] = 1                     # the map's right half: the shell's pieces
    sat *= shell; shell *= 1 - sat
    PLATE = 0.44 / 0.84
    lit = np.where(shell > 0.5, lum ** 0.62, lum * (PLATE * (1 - xf) + xf))
    grey = np.repeat(lit, 3, axis=2) * 255.0
    xs = xf * (1 - shell)                                                                         # (the shell is plate too)
    cubes, gain = L.RANKS[0][2], L.RANKS[0][3]
    sk = L.plate_skins(grey, xs, meshes, 'gorgon', [('lav', LAVENDER, cubes, gain), ('blue', COBALT, cubes, gain * 1.15)])
    # where the blue goes (the model's own axes: x down, y across)
    from iqm import read_iqm
    m = meshes[0]; names = [j[0] for j in read_iqm(os.path.join(out, '..', 'Gorgon.iqm'))[0]]
    thigh = np.isin(m['bidx'][:, 0], [i for i, n in enumerate(names) if 'upperleg' in n]).astype(np.float32)[:, None]
    v = raster(meshes, np.concatenate([thigh, np.abs(m['pos'][:, 1:2]), m['nrm'][:, 0:1]], axis=1).astype(np.float32), SIZE)
    blue = np.clip(v[..., 0:1] * 2 - 0.5, 0, 1) * (1 - shell) + shell * (v[..., 1:2] < 4.5) * (v[..., 2:3] < -0.55)
    blue = np.asarray(Image.fromarray((np.clip(blue[..., 0], 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2)), float)[..., None] / 255.0
    rgb = (sk['lav'] * (1 - blue) + sk['blue'] * blue) * 255.0
    rgb = rgb * (1 - 0.45 * xs)                                                                   # (its frame near black)
    # its lights: the thin bright lines inlaid in the shell and the grille at its nose (what stands out of its own
    # blurred self), warm
    soft = np.asarray(Image.fromarray((lum[..., 0] * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(5)), float)[..., None] / 255.0
    line = np.clip((lum - soft - 0.15) / 0.10, 0, 1) * shell * np.clip((lum - 0.58) / 0.14, 0, 1)
    line = np.asarray(Image.fromarray((line[..., 0] * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7)), float)[..., None] / 255.0
    line = np.clip(line * 1.6, 0, 1)
    rgb = rgb * (1 - line) + np.array(WARM, float) * line
    # the needles: ice, blue at the root to white at the light
    nl = np.clip(lum * 1.15, 0, 1) ** 1.6
    crystal = np.array(ICE[0], float) * (1 - nl) + np.array(ICE[1], float) * nl
    rgb = rgb * (1 - sat) + crystal * sat
    Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).save(os.path.join(out, 'gorgon.png'))
    bright = np.clip(np.maximum(line, sat), 0, 1)
    Image.fromarray((np.repeat(bright, 3, axis=2) * 255).astype(np.uint8)).save(os.path.join(out, 'gorgon_bright.png'))


def build(): F.build('Gorgon', UNIT, RAW, PACK, paint)


MODELDEF = '''// the Gorgon (generator/gorgon_hw.py)
Model HCE_Gorgon
{
	Path "models/hce/Gorgon"
	Model 0 "Gorgon.iqm"
	SurfaceSkin 0 0 "skins/gorgon.png"
	Scale 1.0 1.0 1.2
	UseActorPitch
	UseActorRoll
	BaseFrame
	FrameIndex HCEM A 0 0
}
'''
GLDEFS = '''// the Gorgon's skin: the pack's dissolve shader (a hardlight kill), its needles and its shell's lights drawn bright
material texture "models/hce/Gorgon/skins/gorgon.png"
{
	shader "shaders/hce_derez.fp"
	brightmap "models/hce/Gorgon/skins/gorgon_bright.png"
}
// its needles' glow on what is round it
pointlight HCE_GorgonGlow
{
	color 0.55 0.8 1.0
	size 56
	offset 0 78 0
}
object HCE_Gorgon
{
	frame HCEM { light HCE_GorgonGlow }
}
'''
# its sounds are Halo Wars' own (the events the mod's .vis names; decoded as the Scarab's were): its heavy needler and its death
SNDINFO = '// the Gorgon (Halo Wars): its heavy needler, its death\nHCE/Gorgon/Needler "sounds/hce_gorgon/needler.ogg"\nHCE/Gorgon/Death "sounds/hce_gorgon/death.ogg"\n$limit HCE/Gorgon/Needler 6\n$rolloff HCE/Gorgon/Needler 300 2400\n$rolloff HCE/Gorgon/Death 300 2400\n'
# Its voice: REV's lines for it ("Raw Assets/Gorgon": Alert, Barrage, Death, Pain, Targeting, numbered .wav), as the
# Artybug's are for the Locust: the folder's kind -> the AI's voice line (HCE/Gorgon/<line>, sounds/hce_voice/gorgon)
VOICE_RAW = os.path.join(HERE, '..', 'Raw Assets', 'Gorgon')
VOICE = [('Alert', 'Alert'), ('Targeting', 'FoundFoe'), ('Barrage', 'GrenadeThrow'), ('Pain', 'Pain'), ('Death', 'Death')]
def voice():
    import glob, re, subprocess
    out = os.path.join(PACK, 'sounds', 'hce_voice', 'gorgon'); shutil.rmtree(out, ignore_errors=True); os.makedirs(out)
    s = "// the Gorgon's voice (REV's lines)\n"
    for kind, line in VOICE:
        files = sorted(glob.glob(os.path.join(VOICE_RAW, kind + ' *.wav')), key=lambda f: int(re.findall(r'(\d+)\.wav$', f)[0]))
        ids = []
        for i, f in enumerate(files):
            name = '%s_%02d.ogg' % (line.lower(), i)
            subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', f, '-c:a', 'libvorbis', '-q:a', '5', os.path.join(out, name)], check=True)
            ids.append('HCE/Gorgon/%s/%d' % (line, i)); s += '%s "sounds/hce_voice/gorgon/%s"\n' % (ids[-1], name)
        s += '$random HCE/Gorgon/%s { %s }\n' % (line, ' '.join(ids))
    return s
BESTIARY = ["E\tHCE_Gorgon\tCovenant\tGorgon\tGorgon\tHU8Z\tGorgon\t30590\tHeavy Needler",
            "L\tGorgon\tGorgon. A two-legged Covenant walker built to bring down aircraft: a long armoured shell on bird's legs, "
            "its back set with heavy needles that it looses in volleys and that turn after whatever they were fired at. It is "
            "lightly armoured for a walker and has nothing for a fight at arm's length. Break its line of sight and the needles "
            "lose you; close with it between volleys."]
def install():
    """the Gorgon's lumps in the Covenant pack, each only where it is missing (as locust_hw.py's install())"""
    open(os.path.join(PACK, 'modeldef.hce_gorgon'), 'w').write(MODELDEF); open(os.path.join(PACK, 'gldefs.hce_gorgon'), 'w').write(GLDEFS)
    shutil.copy(os.path.join(HERE, 'pack', 'ZScript', 'HaloCE', 'hce_gorgon.zsc'), os.path.join(PACK, 'ZScript', 'HaloCE', 'hce_gorgon.zsc'))
    os.makedirs(os.path.join(PACK, 'sounds', 'hce_gorgon'), exist_ok=True)
    for src, dst in (('play_cov_spectre_heavy_needler_0', 'needler'), ('play_death_med_lowpass_0', 'death')):
        shutil.copy(os.path.join(RAW, src + '.ogg'), os.path.join(PACK, 'sounds', 'hce_gorgon', dst + '.ogg'))
    open(os.path.join(PACK, 'sndinfo.gorgon'), 'w').write(SNDINFO + voice())
    def patch(name, has, fn):
        p = os.path.join(PACK, name); s = open(p).read()
        if has not in s: open(p, 'w').write(fn(s))
    inc = '#include "ZScript/HaloCE/hce_locust.zsc"\n'
    patch('zscript.txt', 'hce_gorgon.zsc', lambda s: s.replace(inc, inc + '#include "ZScript/HaloCE/hce_gorgon.zsc"\n'))
    patch('mapinfo.txt', 'HCE_Gorgon\n', lambda s: s.replace('\t30578 = HCE_LocustMajor', '\t30578 = HCE_LocustMajor\n\t30590 = HCE_Gorgon'))
    def best(s):
        l = s.split('\n'); i = next(k for k, x in enumerate(l) if x.startswith('E\t')); l.insert(i, BESTIARY[0])
        j = next(k for k, x in enumerate(l) if x.startswith('L\t')); l.insert(j, BESTIARY[1]); return '\n'.join(l)
    patch('hcebest.covenant', 'E\tHCE_Gorgon\t', best)


if __name__ == '__main__':
    build(); install()
