"""HaloDoom Evolved's Needle Ballista (a 2D gun in HDE, no model of its own) drawn as the pack's needle rifle (the pack
author's model, needle_rifle_ce.py: the Elites' and Jackals' Needle Javelin) in place of Halo CE's needler drawn out
half as long again (marine_arsenal.build_cov_extras) it was before: the user's call.

    python3 needle_ballista_rifle.py          (from generator/; reads and writes ../packs)

The needle rifle's own weapon-space model isn't kept, so it is taken back out of the special Elite's overlay
(EliteSpecial_w_needle_rifle.iqm) through that Elite's hand frame, found from its Plasma Caster overlay against the
Marine's (the same gun, the same vertices; the Marine's frame from its DMR, shigure_guns.py). Every Needle Ballista
overlay (the Marines', the Flood forms') is then refitted with it under its own hand frame (shigure_guns.refit),
keeping its three surfaces and their skins' names: 0 the glow (w_m_needle_ballista_glow.png, the needle rifle's,
drawn fullbright), 1 the body (w_m_needle_ballista_1.png, the needle rifle's), 2 left empty."""
import os, sys, glob
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'lib')); sys.path.insert(0, HERE)
import shigure_guns as sg
from iqm import read_iqm
import dmr_e3_remodel

P = sg.PACKS


def main():
    pos = lambda f: np.concatenate([m['pos'] for m in read_iqm(f)[1]])
    mar = os.path.join(P, 'HaloCE_Marines', 'models', 'hce', 'Marine')
    els = os.path.join(P, 'HaloCE_Covenant', 'models', 'hce', 'EliteSpecial')
    dmr = dmr_e3_remodel.mesh(dmr_e3_remodel.read_obj(dmr_e3_remodel.SRC))['pos']
    Rm, tm = sg.kabsch(dmr, pos(f'{mar}/Marine_w_dmr.iqm'))
    caster = (pos(f'{mar}/Marine_w_plasma_caster.iqm') - tm) @ Rm          # (the Plasma Caster in weapon space)
    B = pos(f'{els}/EliteSpecial_w_plasma_caster.iqm'); Re, te = sg.kabsch(caster, B)
    assert np.abs(caster @ Re.T + te - B).max() < 1e-3
    _, ms, _ = read_iqm(f'{els}/EliteSpecial_w_needle_rifle.iqm')
    by = {m['material']: dict(pos=(m['pos'] - te) @ Re, nrm=m['nrm'] @ Re, uv=m['uv'], tris=m['tris']) for m in ms}
    surfaces = [('w_m_needle_ballista_glow.png', by['w_needle_rifle_glow.png']), ('w_m_needle_ballista_1.png', by['w_needle_rifle_body.png']),
                ('w_m_needle_ballista_1.png', None)]
    wp = os.path.join(P, 'HaloCE_Covenant', 'models', 'hce', 'weapons')
    images = {'w_m_needle_ballista_glow.png': Image.open(f'{wp}/w_needle_rifle_glow.png'), 'w_m_needle_ballista_1.png': Image.open(f'{wp}/w_needle_rifle_body.png')}
    allp = np.concatenate([s[1]['pos'] for s in surfaces if s[1] is not None])
    print('needle rifle in weapon space', allp.min(0).round(3), allp.max(0).round(3))
    sg.refit('needle_ballista', surfaces, images)


if __name__ == '__main__':
    main()
