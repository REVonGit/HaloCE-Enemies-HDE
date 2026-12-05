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
    python3 generator/marine_seats.py [--elites]      (--elites: the Elites only)"""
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
# (and the Digsite add-on's two Elite bodies, the carbine Elites' and the Zealot's: the same skeleton. Without the seats
# one of them at a Ghost's controls stood in it: the user's "This elite is standing in the ghost")
ELITES += [os.path.join(HERE, '..', 'packs', 'HaloCE_Covenant', 'models', 'hce_dig', b, b + '.iqm') for b in ('EliteRifle', 'EliteZealot')]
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


SIT_BACK = 15.0


def two_bone(root, target, a, b, pole):
    """the middle joint of a two-bone chain (lengths a, b) from root to target, bent toward pole; and the target as reached"""
    d = target - root; L = np.linalg.norm(d)
    lo, hi = abs(a - b) + 1e-4, (a + b) * 0.999
    if L < 1e-6: d = np.array([0, 0, -1.0]); L = 1e-6
    u = d / L; L = min(max(L, lo), hi)
    x = (a * a - b * b + L * L) / (2 * L); y = np.sqrt(max(a * a - x * x, 0.0))
    pp = pole - u * np.dot(pole, u); n = np.linalg.norm(pp)
    if n < 1e-6: pp = np.cross(u, [0, 1, 0]); n = np.linalg.norm(pp)
    return root + u * x + pp / n * y, root + u * L


def elite_limbs(CJ, CW, loc, R, W, HW, hn):
    """The Elite sat as the Spartan sits, on his own legs and arms (the user's "Elites have digitigrade legs, so you
    should be able to bend them to seat them properly"): turned bone by bone as the Spartan's, his longer legs (a
    thigh, a calf and the 'horselink' below it, a hand longer in all than the Spartan's two) hung straight under
    the seat, and his longer arms went past the controls. Here each foot is put where the Spartan's is (lifted by
    how much higher the Elite's ankle stands off the ground than the Spartan's, along the foot's own up), the thigh
    kept along the Spartan's and the calf and horselink folded back between knee and ankle, hock to the rear, as
    such legs fold; and each hand where the Spartan's is, elbow out the way his is. Where the thigh so laid leaves
    the ankle out of the lower leg's reach, it is turned toward the foot till it reaches."""
    cn = [j[0] for j in CJ]
    R = list(R)
    # (his back straightened by SIT_BACK degrees from the spine up: his own stance is a forward hunch, and on top of
    # a seat's lean it had his head down over the controls, looking at them)
    sp = cn.index('bip01 spine'); hp = hn.index('bip01 pelvis')
    side = qrot(qmul(W[hp][1], qconj(HW[hp][1])), [0, 1.0, 0])
    h = np.radians(-SIT_BACK) / 2; lean = np.array([side[0] * np.sin(h), side[1] * np.sin(h), side[2] * np.sin(h), np.cos(h)])
    under = [False] * len(CJ)
    for i, j in enumerate(CJ):
        under[i] = i == sp or (j[1] >= 0 and under[j[1]])
        if under[i]: R[i] = qmul(lean, R[i])
    def locals_():
        o = []
        for i, (n, p, t, q, s) in enumerate(CJ):
            lq = R[i] if p < 0 else qmul(qconj(R[p]), R[i]); o.append((loc[i][0], tuple(lq / np.linalg.norm(lq)), (1, 1, 1)))
        return o
    loc = locals_()
    EW = world(CJ, loc)
    def setdir(i, old, new): R[i] = qmul(between(old, new), R[i])
    for sd in ('l', 'r'):
        th, ca, ho, fo = (cn.index('bip01 %s %s' % (sd, b)) for b in ('thigh', 'calf', 'horselink', 'foot'))
        hf = hn.index('bip01 %s foot' % sd)
        L1 = np.linalg.norm(CJ[ca][2]); a = np.linalg.norm(CJ[ho][2]); b = np.linalg.norm(CJ[fo][2])
        hip = EW[th][0]
        up = qrot(qmul(W[hf][1], qconj(HW[hf][1])), [0, 0, 1.0])
        tgt = W[hf][0] + up * (CW[fo][0][2] - HW[hf][0][2])
        v = tgt - hip; D = np.linalg.norm(v)
        if D > (L1 + a + b) * 0.995: v = v / D * (L1 + a + b) * 0.995; tgt = hip + v; D = np.linalg.norm(v)
        d0 = EW[ca][0] - hip; d0 /= np.linalg.norm(d0)
        d1 = v / max(D, 1e-6); kd = d0
        for k in range(21):      # (the thigh as it lies, else turned toward the foot by twentieths till the lower leg reaches)
            kd = d0 * (1 - k / 20) + d1 * (k / 20); kd /= np.linalg.norm(kd)
            r = np.linalg.norm(tgt - (hip + kd * L1))
            if abs(a - b) * 1.05 <= r <= (a + b) * 0.98: break
        knee = hip + kd * L1
        hock, ankle = two_bone(knee, tgt, a, b, -kd)
        setdir(th, EW[ca][0] - EW[th][0], knee - hip)
        setdir(ca, EW[ho][0] - EW[ca][0], hock - knee)
        setdir(ho, EW[fo][0] - EW[ho][0], ankle - hock)
        ua, fa, ha = (cn.index('bip01 %s %s' % (sd, b)) for b in ('upperarm', 'forearm', 'hand'))
        hu, hfa, hh = (hn.index('bip01 %s %s' % (sd, b)) for b in ('upperarm', 'forearm', 'hand'))
        sh = EW[ua][0]
        elbow, wrist = two_bone(sh, W[hh][0], np.linalg.norm(CJ[fa][2]), np.linalg.norm(CJ[ha][2]), W[hfa][0] - W[hu][0])
        setdir(ua, EW[fa][0] - EW[ua][0], elbow - sh)
        setdir(fa, EW[ha][0] - EW[fa][0], wrist - elbow)
    return locals_()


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
    # (the Elite's trunk as he holds it himself, turned from his own stance by what the Spartan's is from his: laid on
    # the Spartan's, bone on bone, his short spine bones' own directions, which run forward along his hunch where the
    # Spartan's run up, pitched him flat on his face over the controls)
    if seated:
        for i, j in enumerate(CJ):
            if j[0].split(' ')[-1] in ('pelvis', 'spine', 'spine1', 'neck', 'neck1', 'head'): C[i] = np.array([0, 0, 0, 1.0])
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
            if seated: loc = elite_limbs(CJ, CW, loc, R, W, HW, hn)
            fr.append(loc)
        out[name] = fr
    return out


# the passenger seats' idles a Marine is given with his gun in his hands (HDE-Maps' vehicles' SeatAnim for a rider with
# no weapon of a player's: the Warthog's, the troop Warthog's benches', the Scorpion's sides').
# HaloDoom_EnemyBase.HCE_RideAnim has the same list
# (not the Mongoose's: its passenger holds on with one hand and fires with the other, the user's "the one handed firing
# stance was fine for the mongoose")
HELD = ['warthog_p:rifle:idle', 'pelican_p_l05:rifle:idle', 'scorpionLF rifle idle']
ARMS = ['bip01 %s %s' % (sd, b) for sd in 'lr' for b in ('clavicle', 'upperarm', 'forearm', 'hand')]


def held(J, A):
    """A passenger's idles with the Marine's gun held on aim, as he holds it to fire on foot (the user's "fix the npc
    weapon holding stances for passenger seats", and of the first go, which took each stance's idle, "why do they
    look like they're in the low ready stance?": "Aiming hold all the time"). The Spartan's seat clip has the
    Spartan's arms, for the Spartan's gun in the Spartan's grip, and on a Marine, whose gun sits in his right hand
    his own way, it pointed at the sky or across his neighbour with his left hand in the air. For each stance the
    body has ('stand <stance> idle': rifle, pistol, h2br, h2smg, h2missile ...) a clip 'ride <stance> <seat clip>':
    the seat's clip with both arms, from the collar bones out, as the first frame of that stance's firing clip
    ('stand <stance> [gun] fire-1 baked') has them: gun up and on aim. Off the chest as they are there, but turned
    about the chest's side-to-side line till the gun is as level as he holds it standing: a seat leans him back,
    and the gun went up with his chest. (About that line only: it runs through both shoulders, so the hands stay
    as far apart as the gun has them.) The clip's second word being the stance, the left hand's reach to each
    gun's fore-end (HCE_GripTick) goes on working in the seat."""
    names = [j[0] for j in J]; arms = [names.index(b) for b in ARMS]
    clav = [names.index('bip01 %s clavicle' % sd) for sd in 'lr']; chest = J[clav[0]][1]
    out = {}
    for n in list(A):
        w = n.split(' ')
        if len(w) != 3 or w[0] != 'stand' or w[2] != 'idle': continue
        fire = sorted((k for k in A if k.startswith('stand %s ' % w[1]) and k.endswith('fire-1 baked')), key=lambda k: (len(k.split(' ')), 0 if ' ar ' in k else 1, k))
        src = A[fire[0]][0] if fire else A[n][0]
        sc = world(J, src)[chest][1]
        side = qrot(qconj(sc), [0, 1.0, 0]); fwd = qrot(qconj(sc), [1.0, 0, 0])      # (in the chest's own frame)
        for clip in HELD:
            if clip not in A: continue
            fr = []
            for f in A[clip]:
                f = list(f)
                rc = world(J, f)[chest][1]
                ax = qrot(rc, side); g = qrot(rc, fwd)
                best = None
                for deg in np.arange(-80, 80.5, 0.5):      # (the turn about that line that brings his standing forward level again)
                    h = np.radians(deg) / 2; q = np.array([ax[0] * np.sin(h), ax[1] * np.sin(h), ax[2] * np.sin(h), np.cos(h)])
                    v = qrot(q, g)
                    if v[0] > 0 and (best is None or abs(v[2]) < best[0]): best = (abs(v[2]), q)
                turn = qmul(qconj(rc), qmul(best[1], rc)) if best else np.array([0, 0, 0, 1.0])      # (as the chest's own)
                for i in arms:
                    lq = qmul(turn, np.array(src[i][1])) if i in clav else np.array(src[i][1])
                    f[i] = (f[i][0], tuple(lq / np.linalg.norm(lq)), f[i][2])
                fr.append(f)
            out['ride %s %s' % (w[1], clip)] = fr
    return out


def main():
    new = None; was = None
    for p in (ELITES if '--elites' in sys.argv else BODIES + ELITES):
        J, M, A = read_iqm(p)
        elite = p in ELITES
        if new is None or elite != was or (elite and '/hce_dig/' in p.replace(os.sep, '/')): new = retarget(J, elite); was = elite; print('retargeted', len(new), 'animations:', ', '.join(sorted(new)))
        A = {n: fr for n, fr in A.items() if n.split(':')[0] not in OLD and n not in new and not n.startswith('ride ')}      # (written again each run)
        own = {n.lower() for n in A}
        A.update({n: fr for n, fr in new.items() if n.lower() not in own})      # (the Marine's own kept: its Pelican benches' p-rider*)
        if not elite: A.update(held(J, A))
        write_iqm(p, J, M, [dict(name=n, fps=30.0, loop=True,
                                 frames=[[(tuple(t), tuple(q), tuple(s)) for (t, q, s) in f] for f in (fr if len(fr) > 1 else fr * 2)]) for n, fr in A.items()])
        print('  ', os.path.relpath(p, os.path.join(HERE, '..')), len(A), 'animations')


if __name__ == '__main__': main()
