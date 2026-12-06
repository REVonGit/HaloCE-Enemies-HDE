"""The Scarab's effects, from Halo 3's own particle textures (Bungie): the lightning, ring, plasma, sparks, glow, flash
and smoke its head cannon and its death are drawn with in 040_voi.map, read out of the game's shared.map by
lib/h3_bitm.py (python3 generator/scarab_fx.py <040_voi.map> <shared.map> re-reads them) and kept as they came, grey,
in Raw Assets/Halo 3 Scarab/fx. This cuts the sheets into frames and colours them for the pack's graphics: the cannon's
in its green, the wreck's smoke left grey. (The beam's own strip, fx\\contrails\\_bitmaps\\scarab_beam, lies in
campaign.map and is not here; the beam stays the pack's own.)"""
import os, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
RAW = os.path.join(ROOT, 'Raw Assets', 'Halo 3 Scarab', 'fx')
OUT = os.path.join(ROOT, 'packs', 'HaloCE_Covenant', 'graphics')
TAGS = {'electric_arcs': r'fx\particles\energy\_bitmaps\electric_arcs', 'electric_bolts': r'fx\particles\energy\_bitmaps\electric_bolts',
        'plasma_ring': r'fx\particles\energy\_bitmaps\plasma_ring', 'plasma_noise_long': r'fx\particles\energy\_bitmaps\plasma_noise_long',
        'plasma_burst': r'fx\particles\energy\_bitmaps\plasma_burst', 'spark_burst_large': r'fx\particles\sparks\_bitmaps\spark_burst_large',
        'glow_soft': r'fx\particles\flare\_bitmaps\glow_soft', 'flash_large': r'fx\particles\flare\_bitmaps\flash_large',
        'smoke_fiery_large': r'fx\particles\smoke\_bitmaps\smoke_fiery_large', 'light_spike': r'fx\particles\flare\_bitmaps\light_spike'}
#      sheet                 across, down, name (the frame's number follows it when there is more than one), size, colour
SHEETS = [('electric_arcs', 2, 2, 'HCESCA', 128, 'green'), ('electric_bolts', 4, 1, 'HCESCB', 0, 'green'),
          ('plasma_ring', 1, 1, 'HCESCRNG', 128, 'green'), ('plasma_noise_long', 1, 1, 'HCESCNOI', 256, 'green'),
          ('plasma_burst', 1, 1, 'HCESCBST', 256, 'green'), ('spark_burst_large', 2, 2, 'HCESCS', 128, 'green'),
          ('glow_soft', 1, 1, 'HCESCGLO', 128, 'green'), ('flash_large', 1, 1, 'HCESCFLA', 128, 'white'),
          ('smoke_fiery_large', 1, 1, 'HCESCSMK', 256, 'smoke'), ('light_spike', 1, 1, 'HCESCSPK', 0, 'green')]
def colour(a, how):
    """a grey frame (its light times its alpha is how much of it there is) to RGBA"""
    v = a[..., :3].astype(float).max(-1) / 255 * (a[..., 3] / 255.0)
    out = np.zeros(a.shape[:2] + (4,))
    if how == 'smoke':                    # dark smoke with its fire still in it
        out[..., 0] = 40 + 215 * v ** 2; out[..., 1] = 38 + 150 * v ** 2.5; out[..., 2] = 36 + 60 * v ** 3
        out[..., 3] = 255 * np.clip(a[..., 3] / 255.0, 0, 1)
    else:
        lo, hi = ((40, 215, 70), (235, 255, 235)) if how == 'green' else ((200, 235, 255), (255, 255, 255))
        k = v[..., None] ** 1.6
        out[..., :3] = np.array(lo) * (1 - k) + np.array(hi) * k
        out[..., 3] = 255 * np.clip(v * 1.15, 0, 1)
    return out.round().astype(np.uint8)
def extract(voi, shared):
    sys.path.insert(0, os.path.join(HERE, 'lib'))
    from h3_bitm import Bitmaps
    B = Bitmaps(voi, shared); os.makedirs(RAW, exist_ok=True)
    for name, tag in TAGS.items():
        im = B.image(tag, 0)
        if im is not None: Image.fromarray(im).save(os.path.join(RAW, name + '.png'))
def main():
    if len(sys.argv) == 3: extract(sys.argv[1], sys.argv[2])
    for sheet, nx, ny, name, size, how in SHEETS:
        a = np.array(Image.open(os.path.join(RAW, sheet + '.png')).convert('RGBA'))
        h, w = a.shape[0] // ny, a.shape[1] // nx
        for j in range(ny):
            for i in range(nx):
                im = Image.fromarray(colour(a[j * h:(j + 1) * h, i * w:(i + 1) * w], how))
                if size and max(im.size) > size: im = im.resize((size * im.width // max(im.size), size * im.height // max(im.size)), Image.LANCZOS)
                im.save(os.path.join(OUT, name + (str(j * nx + i + 1) if nx * ny > 1 else '') + '.png'), optimize=True)
if __name__ == '__main__': main()
