"""devtools/locust_view.py OUT.png: the Locust as generator/locust_hw.py builds it, in frames of each of its clips."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '..', 'generator'), os.path.join(HERE, '..', 'generator', 'lib')]
from PIL import Image
import preview
from iqm import read_iqm
D = os.path.join(HERE, '..', 'packs', 'HaloCE_Covenant', 'models', 'hce', 'Locust')
J, M, A = read_iqm(os.path.join(D, 'Locust.iqm'))
tex = {'locust': Image.open(os.path.join(D, 'skins', 'locust.png')), 'locust_glow': Image.open(os.path.join(D, 'skins', 'locust_glow.png'))}
shots = [(None, 0, 200), (None, 0, 90), ('idle', 0, 200), ('idle', 30, 20), ('walk', 0, 200), ('walk', 8, 200), ('walk', 15, 270), ('fire', 0, 200),
         ('overburn', 30, 200), ('death', 20, 200), ('death', 45, 200), ('death', 75, 200)]
S = 320; out = Image.new('RGB', (S * 4, S * 3), (40, 40, 48))
for i, (clip, f, yaw) in enumerate(shots):
    pose = None if clip is None else [(t, q) for t, q, s in A[clip][f]]
    im = preview.render(J, M, pose, tex, size=S, yaw=yaw, pitch=12)
    out.paste(im, (S * (i % 4), S * (i // 4)))
out.save(sys.argv[1])
