"""The Locust's and the Gorgon's side guns as models (the user's list: "Locust and Gorgon side guns fire from points on
the hull with no gun models"): each gun cut out of a model the pack already carries it in (Draeth's needler and Plasma
Caster, the Brute's Spiker and carbine), turned into its hand's frame (barrel along +x, up +z: the hand bone's own
axes in its bind pose) and written as models/hce/SideGuns/<gun>.iqm with a MODELDEF (modeldef.sideguns) whose
a model block per gun (HCE_SideGunNeedler, ...Caster, ...Spiker, ...Carbine), each surface skinned with the gun's own textures. Run: python3 generator/sideguns.py"""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'lib'))
from iqm import read_iqm, write_iqm
PACK = os.path.join(ROOT, 'packs', 'HaloCE_Covenant')
#        name        frame  model it is in                                 its meshes   their textures' folder
GUNS = [('needler', 'A', 'models/hce/Draeth/Draeth.iqm', 'weapon_needler', 'models/hce/weapons'),
        ('caster', 'B', 'models/hce/Draeth/Draeth.iqm', 'weapon_plasma_caster', 'models/hce/weapons'),
        ('spiker', 'C', 'models/hce_dig/Brute/Brute.iqm', 'weapon_spiker', 'models/hce_dig/weapons'),
        ('carbine', 'D', 'models/hce_dig/Brute/Brute_w_plasma_carbine.iqm', 'cmt_carbine', 'models/hce_dig/weapons')]
GLOW = ('glow', 'lights', 'heat', 'meter', 'icon')      # (its lit parts: drawn bright)

def qm(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
def world(joints, i):
    n, par, t, q, s = joints[i]
    M = np.eye(4); M[:3, :3] = qm(q) * np.array(s); M[:3, 3] = t
    return M if par < 0 else world(joints, par) @ M

def main():
    os.makedirs(os.path.join(PACK, 'models/hce/SideGuns'), exist_ok=True)
    md = ['// generator/sideguns.py: the Locust\'s and the Gorgon\'s side guns (HCE_SideGun<Gun>), cut from the pack\'s own models', '']
    for k, (name, fr, src, pre, tex) in enumerate(GUNS):
        joints, meshes, anims = read_iqm(os.path.join(PACK, src))
        ms = [m for m in meshes if m['name'].startswith(pre)]
        W = np.linalg.inv(world(joints, int(ms[0]['bidx'][0, 0])))
        out = []
        for m in ms:
            p = (W[:3, :3] @ m['pos'].T).T + W[:3, 3]
            n = (W[:3, :3] @ m['nrm'].T).T; n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-6)
            out.append(dict(m, pos=p, nrm=n))
        P = np.concatenate([m['pos'] for m in out]); c = (P.min(0) + P.max(0)) / 2
        for m in out:
            m['pos'] = m['pos'] - c
            m['bidx'] = np.zeros_like(m['bidx']); m['bw'] = np.tile(np.array([255, 0, 0, 0], np.uint8), (len(m['pos']), 1))
        write_iqm(os.path.join(PACK, 'models/hce/SideGuns', name + '.iqm'), [('root', -1, (0, 0, 0), (0, 0, 0, 1), (1, 1, 1))], out, [])
        md += ['Model HCE_SideGun%s' % name.capitalize(), '{', '\tPath "models/hce/SideGuns"', '\tModel 0 "%s.iqm"' % name, '\tPath "%s"' % tex]
        for i, m in enumerate(out): md.append('\tSurfaceSkin 0 %d "%s"' % (i, m['material']))
        md += ['\tScale 80 80 80', '\tUseActorPitch', '\tBaseFrame', '\tFrameIndex HCEG A 0 0', '}', '']
        print(name, len(out), 'surfaces', (P.max(0) - P.min(0)).round(3))
    open(os.path.join(PACK, 'modeldef.sideguns'), 'w').write('\n'.join(md))
if __name__ == '__main__': main()
