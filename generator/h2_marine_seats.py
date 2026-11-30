"""Halo 2's Marine's vehicle seat animations put on the pack's Marines, Halo CE's (the user's "get the seat animations
from halo 2"): sitting, climbing in and out, being thrown out, the gunner's and the passenger's shots, for the seats
of HDE-Maps' vehicles, which are Halo 2's and whose seat markers Halo 2's animations are made for: the Warthog's
driver, gunner and passenger, and the Ghost's, Scorpion's, Wraith's and Banshee's drivers. Under Halo 2's names
(warthog_d:unarmed:idle, warthog_p:enter, ghost_d:exit ...), by which HDE-Maps asks for them through the ride
service (HCE_RideService "anim").

The two skeletons are the same biped (Halo CE's 'bip01 <bone>' is Halo 2's '<bone>'; Halo 2's toes, fingers and face
bones aside) built in different poses with different bone axes, so a pose is carried over bone by bone in the model's
space, as HDE-Maps' tools/h2retarget.py does for its Spartan: each CE bone turned from its bind pose by what Halo 2's
bone has turned from its own, after the turn that lays the CE bone's bind direction (toward its child) on Halo 2's;
a bone with no child keeps its bind set against its parent, and the ponytail (Halo 2 has none) follows the head.
The pelvis moves as Halo 2's does. Only Halo 2's base animations: its overlays (the aim and lean screens) are added
to another pose in Halo.
Source: h2_marine/marine.iqm and .json (HDE-Maps' tools/h2vehicle_extract.py model() of the MCC's
single_player_shared.map's objects\\characters\\marine\\marine, its seat animations).
Written: the three Marine bodies' IQMs (packs/HaloCE_Marines/models/hce/Marine, MarineArmored, MarineODST).
    python3 generator/h2_marine_seats.py"""
import json, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'lib')]
from iqm import read_iqm, write_iqm
SRC = os.path.join(HERE, 'h2_marine', 'marine')
BODIES = [os.path.join(HERE, '..', 'packs', 'HaloCE_Marines', 'models', 'hce', b, b + '.iqm') for b in ('Marine', 'MarineArmored', 'MarineODST')]
SEATS = ('warthog_d', 'warthog_g', 'warthog_p', 'ghost_d', 'scorpion_d', 'wraith_d', 'banshee_d')


def qmul(a, b):
    ax, ay, az, aw = a; bx, by, bz, bw = b
    return np.array([aw * bx + ax * bw + ay * bz - az * by, aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw, aw * bw - ax * bx - ay * by - az * bz])
def qrot(q, v):
    u = np.asarray(q[:3]); v = np.asarray(v, float); return v + 2 * np.cross(u, np.cross(u, v) + q[3] * v)
def qconj(q): return np.array([-q[0], -q[1], -q[2], q[3]])
def between(a, b):
    a = a / np.linalg.norm(a); b = b / np.linalg.norm(b); c = np.cross(a, b); d = float(np.dot(a, b))
    if d < -0.99999: ax = np.cross(a, [1, 0, 0]); ax = ax if np.linalg.norm(ax) > 1e-6 else np.cross(a, [0, 1, 0]); ax /= np.linalg.norm(ax); return np.array([ax[0], ax[1], ax[2], 0.0])
    q = np.array([c[0], c[1], c[2], 1 + d]); return q / np.linalg.norm(q)
def world(joints, frame=None):
    W = []
    for j, (n, p, t, q, s) in enumerate(joints):
        if frame is not None: t, q = frame[j][0], frame[j][1]
        t, q = np.array(t, float), np.array(q, float)
        if p >= 0: pt, pq = W[p]; t = pt + qrot(pq, t); q = qmul(pq, q)
        W.append((t, q))
    return W


def retarget(CJ):
    HJ, _, HA = read_iqm(SRC + '.iqm'); info = {a['name']: a for a in json.load(open(SRC + '.json'))['animations']}
    hn = [j[0] for j in HJ]
    hmap = [hn.index(j[0].replace('bip01 ', '').replace(' ', '_')) if j[0].replace('bip01 ', '').replace(' ', '_') in hn else -1 for j in CJ]
    CW = world(CJ); HW = world(HJ)
    kids = {}
    for i, j in enumerate(CJ): kids.setdefault(j[1], []).append(i)
    C = [None] * len(CJ)
    for i in range(len(CJ)):
        k = [x for x in kids.get(i, []) if hmap[x] >= 0]
        if not k or hmap[i] < 0: continue
        c = next((x for x in k if CJ[x][0].endswith(('spine', 'spine1', 'neck', 'head'))), k[0])
        C[i] = between(CW[c][0] - CW[i][0], HW[hmap[c]][0] - HW[hmap[i]][0])
    for i in range(len(CJ)):
        if C[i] is None and CJ[i][1] >= 0: C[i] = C[CJ[i][1]]
    out = {}
    for name, frames in HA.items():
        a = info.get(name)
        if not a or a.get('type') != 'base' or name.split(':')[0] not in SEATS: continue
        fr = []
        for f in frames:
            W = world(HJ, f); R = []; loc = []
            for i, (n, p, t, q, s) in enumerate(CJ):
                h = hmap[i]
                if h < 0: r = qmul(R[p], qmul(qconj(CW[p][1]), CW[i][1]))      # (the ponytail: with its parent)
                else: r = qmul(qmul(qmul(W[h][1], qconj(HW[h][1])), C[i]), CW[i][1])
                R.append(r)
                lq = r if p < 0 else qmul(qconj(R[p]), r); lq = lq / np.linalg.norm(lq)
                lt = np.array(t, float) if p >= 0 else W[h][0] - HW[h][0] + CW[i][0]
                loc.append((tuple(lt), tuple(lq), (1, 1, 1)))
            fr.append(loc)
        out[name] = fr
    return out


def main():
    new = None
    for p in BODIES:
        J, M, A = read_iqm(p)
        if new is None: new = retarget(J); print('retargeted', len(new), 'animations:', ', '.join(sorted(new)))
        A = {n: fr for n, fr in A.items() if n.split(':')[0] not in SEATS}      # (written again from Halo 2's each run)
        A.update(new)
        loops = lambda n: n.endswith('idle')
        write_iqm(p, J, M, [dict(name=n, fps=30.0, loop=loops(n) if n.split(':')[0] in SEATS else True,
                                 frames=[[(tuple(t), tuple(q), tuple(s)) for (t, q, s) in f] for f in (fr if len(fr) > 1 else fr * 2)]) for n, fr in A.items()])
        print('  ', os.path.relpath(p, os.path.join(HERE, '..')), len(A), 'animations')


if __name__ == '__main__': main()
