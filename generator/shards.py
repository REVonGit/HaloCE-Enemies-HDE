"""Pieces of a body's own hull for its death (the user's "Why is the debris for things exploding literally just
miniature versions of the thing that just exploded?"): a machine blowing apart (HCE_MachineBurst: the Sentinels, the
Locust, the Gorgon, the Scarab) or a body with no death of its own shattering (HCE_ShatterBody: the Geist, the Flood's
big forms) threw its whole model, small. This cuts each such model's hull (its first surface's material, the one its skin is put
on) into SHARDS pieces where it lies in its bind pose (triangles grouped by where they are, k-means), each piece
centred on itself and written as <model>_shard<n>.iqm beside the model, one surface, so the body's own MODELDEF and
skin draw it. Run: python3 generator/shards.py (every HCE_ModelPath/HCE_ModelFile pair in the packs' ZScript)."""
import os, re, sys, glob
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'lib'))
from iqm import read_iqm, write_iqm
SHARDS = 8

def pieces(c, k, rng):
    """k groups of the points c (n,3), by k-means from spread-out seeds"""
    seeds = [c[rng.integers(len(c))]]
    for _ in range(1, k):
        d = np.min([((c - s) ** 2).sum(1) for s in seeds], axis=0); seeds.append(c[d.argmax()])
    m = np.array(seeds)
    for _ in range(20):
        lab = ((c[:, None, :] - m[None]) ** 2).sum(2).argmin(1)
        m = np.array([c[lab == i].mean(0) if (lab == i).any() else m[i] for i in range(k)])
    return lab

def shard(path):
    joints, meshes, anims = read_iqm(path)
    # (its hull: every mesh in its first surface's material, the Locust's and the Scarab's split among several)
    same = [m for m in meshes if m['material'] == meshes[0]['material']]; hull = meshes[0]
    tris, pos, nrm, uv, v0 = [], [], [], [], 0
    for m in same:
        tris.append(m['tris'] + v0); pos.append(m['pos']); nrm.append(m['nrm']); uv.append(m['uv']); v0 += len(m['pos'])
    tris = np.concatenate(tris); pos = np.concatenate(pos); nrm = np.concatenate(nrm); uv = np.concatenate(uv)
    lab = pieces(pos[tris].mean(1), SHARDS, np.random.default_rng(1))
    stem = path[:-4]; made = 0
    for i in range(SHARDS):
        t = tris[lab == i]
        if len(t) < 4: continue
        used, inv = np.unique(t, return_inverse=True); p = pos[used]
        p = p - (p.min(0) + p.max(0)) / 2
        n = len(used)
        m = dict(name='shard', material=hull['material'], pos=p, nrm=nrm[used], uv=uv[used],
                 bidx=np.zeros((n, 4), np.uint8), bw=np.tile(np.array([255, 0, 0, 0], np.uint8), (n, 1)), tris=inv.reshape(-1, 3))
        made += 1
        write_iqm('%s_shard%d.iqm' % (stem, made), [('root', -1, (0, 0, 0), (0, 0, 0, 1), (1, 1, 1))], [m], [])
    return made

def main():
    pairs = set()
    for z in glob.glob(os.path.join(ROOT, 'packs', '*', 'ZScript', '**', '*.zsc'), recursive=True):
        s = open(z, encoding='latin1').read(); pack = z.split(os.sep + 'ZScript' + os.sep)[0]
        for cls in re.split(r'\nclass ', s):
            mp = re.search(r'HCE_ModelPath\(\) \{ return "([^"]+)"', cls); mf = re.search(r"HCE_ModelFile\(\) \{ return '([^']+)'", cls)
            if mp and mf: pairs.add(os.path.join(pack, mp.group(1), mf.group(1)))
    for p in sorted(pairs):
        if os.path.exists(p): print(os.path.relpath(p, ROOT), shard(p))
if __name__ == '__main__': main()
