"""Swap the grenade launcher in the packs' finished overlay IQMs (<Char>_w_grenade_launcher.iqm) for the one
gl_supplied.py writes, without the full marine_arsenal.py overlays run (which needs every character's extracted body):
each overlay's hand frame (R, t) is recovered from the old launcher it carries, itself recovered once in Halo weapon
space from Marine_w_grenade_launcher.iqm and the Marine's DMR overlay (dmr_e3_remodel.py's pkl, fitted exactly).

    python3 gl_supplied.py; python3 dmr_e3_remodel.py; python3 gl_overlays.py
"""
import os, sys, glob, pickle, shutil
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'lib')); sys.path.insert(0, HERE)
from hce_paths import OUT
from iqm import read_iqm, write_iqm
PACKS = os.path.join(HERE, '..', 'packs')
WID = 'm_grenade_launcher'

def fit(A, B):
    ca, cb = A.mean(0), B.mean(0)
    U, _, Vt = np.linalg.svd((A - ca).T @ (B - cb))
    D = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))]); R = Vt.T @ D @ U.T
    return R, cb - R @ ca

def gun(path):
    j, ms, an = read_iqm(path)
    return j, ms, an, np.concatenate([m['pos'] for m in ms])

def main():
    new = pickle.load(open(f'{OUT}/weapons/{WID}/{WID}.pkl', 'rb'))
    dmr = pickle.load(open(f'{OUT}/weapons/m_dmr/m_dmr.pkl', 'rb'))
    mdir = f'{PACKS}/HaloCE_Marines/models/hce/Marine'
    _, _, _, dp = gun(f'{mdir}/Marine_w_dmr.iqm')
    R, t = fit(np.concatenate([m['pos'] for m in dmr['meshes']]), dp)
    _, _, _, gp = gun(f'{mdir}/Marine_w_grenade_launcher.iqm')
    old = (gp - t) @ R                       # the old launcher in Halo weapon space
    for path in sorted(glob.glob(f'{PACKS}/*/models/**/*_w_grenade_launcher.iqm', recursive=True)):
        joints, ms, anims, p = gun(path)
        if len(p) != len(old): print('skip (not the old launcher)', path); continue
        R, t = fit(old, p)
        err = np.abs(old @ R.T + t - p).max()
        assert err < 1e-3, (path, err)
        jn = int(ms[0]['bidx'][0, 0])
        out = []
        for k, m in enumerate(new['meshes']):
            n = len(m['pos'])
            bidx = np.zeros((n, 4), np.uint8); bw = np.zeros((n, 4), np.uint8); bidx[:, 0] = jn; bw[:, 0] = 255
            out.append(dict(name=f'{WID}_{k}', material=m['material'], pos=m['pos'] @ R.T + t, nrm=m['nrm'] @ R.T,
                            uv=m['uv'], bidx=bidx, bw=bw, tris=m['tris']))
        frames = anims.get('bind') or next(iter(anims.values()))
        write_iqm(path, joints, out, [dict(name='bind', fps=30.0, loop=True, frames=frames)])
        print('swapped', os.path.relpath(path, PACKS), f'(fit {err:.1e})')
    for tex in glob.glob(f'{PACKS}/*/models/**/w_{WID}_0.png', recursive=True):
        shutil.copy(f'{OUT}/weapons/{WID}/w_{WID}_0.png', tex); print('texture', os.path.relpath(tex, PACKS))

if __name__ == '__main__':
    main()
