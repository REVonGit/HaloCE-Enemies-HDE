"""devtools/flood_hw_view.py NAME OUT.png: a flood_hw.py body (FloodBomber, FloodThrasher, FloodTank, ...) in frames of each clip."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '..', 'generator'), os.path.join(HERE, '..', 'generator', 'lib')]
from PIL import Image
import preview
from iqm import read_iqm
N = sys.argv[1]; D = os.path.join(HERE, '..', 'packs', 'HaloCE_Flood', 'models', 'hce', N)
J, M, A = read_iqm(os.path.join(D, N + '.iqm'))
tex = {N.lower(): Image.open(os.path.join(D, 'skins', N.lower() + '.png'))}
shots = [(None, 0, 200), (None, 0, 90)] + [(c, f, 200) for c in A for f in (len(A[c]) // 3, 2 * len(A[c]) // 3)]
S = 300; cols = 6; out = Image.new('RGB', (S * cols, S * ((len(shots) + cols - 1) // cols)), (40, 40, 48))
for i, (clip, f, yaw) in enumerate(shots):
    pose = None if clip is None else [(t, q) for t, q, s in A[clip][f]]
    out.paste(preview.render(J, M, pose, tex, size=S, yaw=yaw, pitch=12), (S * (i % cols), S * (i // cols)))
out.save(sys.argv[2])
