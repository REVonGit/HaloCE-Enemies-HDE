"""devtools/scarab_view.py OUT.png: the Scarab as generator/scarab_hw.py builds it, in frames of each of its clips."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '..', 'generator'), os.path.join(HERE, '..', 'generator', 'lib')]
from PIL import Image
import preview
from iqm import read_iqm
D = os.path.join(HERE, '..', 'packs', 'HaloCE_Covenant', 'models', 'hce', 'Scarab')
J, M, A = read_iqm(os.path.join(D, 'Scarab.iqm'))
tex = {'scarab': Image.open(os.path.join(D, 'skins', 'scarab.png')), 'scarab_glow': Image.open(os.path.join(D, 'skins', 'scarab_glow.png'))}
shots = [(None, 0, 200), (None, 0, 90), ('idle', 0, 200), ('idle', 30, 20), ('walk', 0, 200), ('walk', 10, 200), ('walk', 20, 270), ('walk', 30, 200), ('death', 30, 200), ('death', 60, 200), ('death', 90, 200), ('death', 120, 200)]
S = 320; out = Image.new('RGB', (S * 4, S * 3), (40, 40, 48))
for i, (clip, f, yaw) in enumerate(shots):
    pose = None if clip is None else [(t, q) for t, q, s in A[clip][f]]
    im = preview.render(J, M, pose, tex, size=S, yaw=yaw, pitch=12)
    out.paste(im, (S * (i % 4), S * (i // 4)))
out.save(sys.argv[1])
