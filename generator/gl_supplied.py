"""The Marines' grenade launcher: the grenade launcher model handed over as a raw asset (Raw Assets/grenade_launcher.zip:
grenade_launcher.blend + PBR textures) -> out/weapons/m_grenade_launcher, in place of HDE's own grenade launcher
reinterpreted as a Halo CE gun (gl_ce.py) it was before.

    HCE_GL_SRC=/path/to/grenade_launcher.zip python3 gl_supplied.py      # or the unzipped folder; marine_arsenal.py runs it

Like the DMR Commando (commando_dmr.py) the blend is a Halo weapon already: Halo's weapon space (muzzle along +x, up +z,
origin on the pistol grip) at the JMS scale, with Halo's markers. Its four meshes share one material, grenade_launcher,
whose colour map gets Halo CE-style shading baked in from its normal, metallic and roughness maps (commando_dmr.texture),
and its emission map (the sight's glow) added on top: one mesh, one texture, w_m_grenade_launcher_0.png.
"""
import os, sys, pickle
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, 'lib')); sys.path.insert(0, HERE)
from hce_paths import OUT
import brute_kit
from commando_dmr import unpack, texture

SRC = os.environ.get('HCE_GL_SRC', os.path.join(HERE, '..', 'Raw Assets', 'grenade_launcher.zip'))
WID = 'm_grenade_launcher'
PARTS = ('barrel', 'body', 'body.002', 'body.003')
TEX = 512
CREDIT = 'grenade launcher (Raw Assets/grenade_launcher.zip)'


def build(src=SRC):
    """out/weapons/m_grenade_launcher/{m_grenade_launcher.pkl, w_m_grenade_launcher_0.png}"""
    blend, texdir = unpack(src)
    K = brute_kit.Kit(blend)
    pos, nrm, uv, tris = [], [], [], []
    for nm in PARTS:
        p = K.piece(nm, [])
        b = len(pos)
        pos.extend(p['pos']); nrm.extend(p['nrm'])
        uv.extend(np.column_stack([p['uv'][:, 0], 1.0 - p['uv'][:, 1]]))
        tris.extend(p['tris'] + b)
    pos, nrm, uv, tris = np.array(pos, float), np.array(nrm, float), np.array(uv, float), np.array(tris, int)
    img = texture(texdir, pos, nrm, uv, tris, prefix='grenade_launcher')
    em = np.asarray(Image.open(f'{texdir}/grenade_launcher_Emission.png').convert('RGB').resize(img.shape[1::-1]), np.float32) / 255
    img = np.clip(img + em, 0, 1)
    im = Image.fromarray((img * 255).astype(np.uint8)).resize((TEX, TEX), Image.LANCZOS)
    d = f'{OUT}/weapons/{WID}'; os.makedirs(d, exist_ok=True)
    for f in os.listdir(d): os.remove(os.path.join(d, f))
    m0 = f'w_{WID}_0.png'
    im.save(f'{d}/{m0}')
    pickle.dump(dict(id=WID, tag=CREDIT, meshes=[dict(material=m0, pos=pos, nrm=nrm, uv=uv, tris=tris)]), open(f'{d}/{WID}.pkl', 'wb'))
    print(WID, 'tris', len(tris), 'bounds', pos.min(0).round(3), pos.max(0).round(3), '->', d)


if __name__ == '__main__':
    build(sys.argv[1] if len(sys.argv) > 1 else SRC)
