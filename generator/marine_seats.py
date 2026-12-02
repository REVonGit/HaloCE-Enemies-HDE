"""The Spartan's vehicle seat animations put on the pack's Marines (the user's "just give them a retargeted version of
the spartan animations so they're compatible with all vehicles"): HDE-Maps' Spartan (its tools/cespartan/CESpartan.iqm,
Halo CE's Spartan) has an animation for every seat of every one of its vehicles, under the names the vehicles ask for
(Halo 2's, brought over by its tools/h2retarget.py: warthog_p:rifle:idle, ghost_d:enter, mongoose_p:ce:exit,
scorpion_b_d_l:unarmed:board:var0 ..., and Halo CE's own: scorpionLF rifle idle, W-driver enter ...): sitting,
climbing in and out, being thrown out, boarding. All of them come over, by their names, for HDE-Maps to ask the ride
service for (HCE_RideService "anim").

The two are Halo CE's same biped ('bip01 <bone>', the Marine's ponytail aside), built in their own poses and
proportions, so a pose is carried over bone by bone in the model's space: each Marine bone turned from its bind pose
by what the Spartan's has turned from its own, after the turn that lays the Marine bone's bind direction (toward its
child) on the Spartan's; a bone with no child keeps its bind set against its parent, and the ponytail follows the head.
The pelvis moves as the Spartan's does.
Source: HDE-Maps' tools/cespartan/CESpartan.iqm (HDE_MAPS: that repository, by default beside this one).
Written: the three Marine bodies' IQMs (packs/HaloCE_Marines/models/hce/Marine, MarineArmored, MarineODST).
    python3 generator/marine_seats.py"""
import json, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, 'lib')]
from iqm import read_iqm, write_iqm
SRC = os.path.join(os.environ.get('HDE_MAPS', os.path.join(HERE, '..', '..', 'hde-maps')), 'tools', 'cespartan', 'CESpartan')
BODIES = [os.path.join(HERE, '..', 'packs', 'HaloCE_Marines', 'models', 'hce', b, b + '.iqm') for b in ('Marine', 'MarineArmored', 'MarineODST')]
# The pack's own Elites too (the user's "You're putting a halo 2 elite in place of a CE when ever the elite gets in the
# vehicle. Did I tell you to do that?"): HDE-Maps sat Halo 2's Elite in a Covenant vehicle's seat in the pack's Elite's
# place, because only that one had the seats' animations. Halo CE's Elite is the same biped with a third leg bone (its
# 'horselink', which keeps its bind against the calf), so the Spartan's seats come over to it as to the Marine, by the
# same names, and the Elite who climbs in is the one who sits there. Its pelvis is put where the Spartan's is, not
# moved as the Spartan's moves from its own bind: the Elite stands taller, and so carried sat that much over its seat.
ELITES = [os.path.join(HERE, '..', 'packs', 'HaloCE_Covenant', 'models', 'hce', b, b + '.iqm') for b in ('Elite', 'EliteSpecial')]
# the Spartan's own on foot (its walking, standing, crouching, kills and pings): everything else is a seat's
FOOT = ('stand', 'crouch', 'zstand', 'zcrouch', 'alert', 'h-kill', 's-kill', 's-ping')
def seat(n): return n.split(':')[0].split(' ')[0] not in FOOT
# (a first earlier run's names, Halo 2's Marine's: written over, or taken out)
OLD = ('warthog_d', 'warthog_g', 'warthog_p', 'ghost_d', 'scorpion_d', 'wraith_d', 'banshee_d')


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


def retarget(CJ, seated=False):
    HJ, _, HA = read_iqm(SRC + '.iqm')
    hn = [j[0] for j in HJ]
    hmap = [hn.index(j[0]) if j[0] in hn else -1 for j in CJ]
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
        if not seat(name): continue
        fr = []
        for f in frames:
            W = world(HJ, f); R = []; loc = []
            for i, (n, p, t, q, s) in enumerate(CJ):
                h = hmap[i]
                if h < 0: r = qmul(R[p], qmul(qconj(CW[p][1]), CW[i][1]))      # (the ponytail: with its parent)
                else: r = qmul(qmul(qmul(W[h][1], qconj(HW[h][1])), C[i]), CW[i][1])
                R.append(r)
                lq = r if p < 0 else qmul(qconj(R[p]), r); lq = lq / np.linalg.norm(lq)
                lt = np.array(t, float) if p >= 0 else (W[h][0] if seated else W[h][0] - HW[h][0] + CW[i][0])
                loc.append((tuple(lt), tuple(lq), (1, 1, 1)))
            fr.append(loc)
        out[name] = fr
    return out


def main():
    new = None; was = None
    for p in BODIES + ELITES:
        J, M, A = read_iqm(p)
        elite = p in ELITES
        if new is None or elite != was: new = retarget(J, elite); was = elite; print('retargeted', len(new), 'animations:', ', '.join(sorted(new)))
        A = {n: fr for n, fr in A.items() if n.split(':')[0] not in OLD and n not in new}      # (written again each run)
        own = {n.lower() for n in A}
        A.update({n: fr for n, fr in new.items() if n.lower() not in own})      # (the Marine's own kept: its Pelican benches' p-rider*)
        write_iqm(p, J, M, [dict(name=n, fps=30.0, loop=True,
                                 frames=[[(tuple(t), tuple(q), tuple(s)) for (t, q, s) in f] for f in (fr if len(fr) > 1 else fr * 2)]) for n, fr in A.items()])
        print('  ', os.path.relpath(p, os.path.join(HERE, '..')), len(A), 'animations')


if __name__ == '__main__': main()
