"""The Digsite add-on's two Elite bodies (EliteRifle, EliteZealot) seated in a Spirit's bay (the user's list: "Elites
with carbines, and Zealots, ride in a Spirit's bay standing in their idle pose"): their models are Halo CE's Elite
skeleton, joint for joint, but carry none of its 'cd-passenger' clips (the bay's seat and its two ways out). This
copies those three clips from the pack's own Elite (models/hce/Elite/Elite.iqm) into each of their models and their
blood stages' (EliteRifle.iqm, EliteRifle_blood1..3.iqm, the same for EliteZealot), keeping every clip they had with
its rate and loop flag. Run: python3 generator/dig_elite_seats.py (a model that has them already is left)."""
import os, sys, glob, struct
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, 'lib'))
from iqm import read_iqm, write_iqm
PACK = os.path.join(ROOT, 'packs', 'HaloCE_Covenant')
CLIPS = ['cd-passenger idle', 'cd-passenger exit%0', 'cd-passenger exit%1']

def heads(path):
    """each clip's (fps, loop), as the file has them (read_iqm drops them)"""
    d = open(path, 'rb').read(); h = struct.unpack_from('<25I', d, 24)
    otext, nanim, oanim = h[2], h[15], h[16]
    out = {}
    for i in range(nanim):
        n, first, num, fps, fl = struct.unpack_from('<IIIfI', d, oanim + i * 20)
        out[d[otext + n:d.index(b'\0', otext + n)].decode('latin1')] = (fps, bool(fl & 1))
    return out

def main():
    src = os.path.join(PACK, 'models/hce/Elite/Elite.iqm')
    sj, _, sa = read_iqm(src); sh = heads(src)
    for body in ('EliteRifle', 'EliteZealot'):
        for p in sorted(glob.glob(os.path.join(PACK, 'models/hce_dig', body, body + '*.iqm'))):
            if '_gib_' in p: continue
            j, m, a = read_iqm(p)
            if [x[0] for x in j] != [x[0] for x in sj]: print('not the Elite skeleton:', p); continue
            if CLIPS[0] in a: continue
            h = heads(p)
            anims = [dict(name=n, fps=h[n][0], loop=h[n][1], frames=f) for n, f in a.items()]
            anims += [dict(name=n, fps=sh[n][0], loop=sh[n][1], frames=sa[n]) for n in CLIPS]
            write_iqm(p, j, m, anims)
            print(os.path.relpath(p, ROOT), len(a), '->', len(anims), 'clips')
if __name__ == '__main__': main()
