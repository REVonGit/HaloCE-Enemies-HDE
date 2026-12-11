"""The Plasma Caster: the user's own model (Raw Assets/plasma_caster.zip: plasma_caster.blend and its PBR textures), in
place of plasma_caster_ce.py's reinterpretation of HDE's (Halo Infinite's) one, on every body that holds one.

The .blend is a Halo weapon already, as the supplied Bulldog and grenade launcher are: Halo's weapon space (the muzzle
along +x, up +z, the origin on the grip) at the JMS scale (100 to a Halo world unit), one half of the gun with a mirror
modifier. Its objects: 'base', the gun; 'wing', its two wings folded along the housing (the gun as it is carried);
'wings', the same spread open (as it fires: not used, the bodies' overlays have one pose); 'wing.003', a spare off to
the side. Two materials, 'caster' and 'caster_shell', each with its own 1024 texture set: both are baked as the other
supplied guns' are (commando_dmr.texture: Halo CE-style shading from the normal, metallic and roughness maps, the
emission's lights on top), brought up to the brightness the .blend's own lights give them (EXPOSURE), and put side by side in one picture, 1024 x 512, 'caster' on the left, so the gun stays one
mesh with one texture, w_plasma_caster_0.png, as every body's script asks for it.

Where it sits in a hand. Every body's Plasma Caster overlay (<Char>_w_plasma_caster.iqm) holds the same old mesh on
its own hand, vertex for vertex. The old gun was another shape, so the new one is not fitted onto it: the Marine's hand
frame (weapon space to his bind pose) is recovered from his grenade launcher overlay, whose mesh is the supplied
grenade launcher's (Raw Assets/grenade_launcher.zip) put on that frame, and the new gun is put on the same frame, its
grip where every Halo weapon's is. It is then taken onto each other body by the transform that takes the Marine's old
Plasma Caster onto theirs. (So it is run on the old overlays: git checkout them first to run it again.)

    <python with bpy, Blender 5> plasma_caster_supplied.py export <x.blend> <out.npz> [object ...]
    python3 plasma_caster_supplied.py apply <caster.npz> <caster textures dir> <grenade_launcher.npz>
"""
import os, sys, glob
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PACKS = os.path.join(HERE, '..', 'packs')
MARINE = os.path.join(PACKS, 'HaloCE_Marines', 'models', 'hce', 'Marine')
REF = os.path.join(MARINE, 'Marine_w_plasma_caster.iqm')
REF_GL = os.path.join(MARINE, 'Marine_w_grenade_launcher.iqm')
TEXDIRS = [os.path.join(PACKS, 'HaloCE_Marines', 'models', 'hce', 'weapons'),
           os.path.join(PACKS, 'HaloCE_Covenant', 'models', 'hce', 'weapons'),
           os.path.join(PACKS, 'HaloCE_Covenant', 'models', 'hce_dig', 'weapons')]
MAT = 'w_plasma_caster_0.png'
MATS = ('caster', 'caster_shell')        # left and right halves of the picture
JMS = 0.01                               # JMS units -> Halo world units
RES = 512                                # each material's square in the picture
# The textures are painted dark for the .blend's own two strong suns (the 'caster' base colour averages 15 of 255): under
# the engine's light, which never brightens a texture, the receiver came out black. Each material is brought up by
# about what those suns do to it in the .blend's own render (the receiver a mid gunmetal, the shell a bright yellow)
EXPOSURE = {'caster': 3.0, 'caster_shell': 2.0}
# the shell's colours (the user's "a color scheme similar to the original halo 5 but more bright and saturated"): the
# supplied shell is gold; its brightness is kept and its colour replaced along this ramp, Halo 5's Plasma Caster's
# indigo shell going to crimson where it is shaded, brighter and fuller than Halo 5's. (brightness, colour)
SHELL_RAMP = [(0.0, (16, 8, 30)), (0.28, (196, 44, 128)), (0.5, (120, 44, 168)), (0.78, (72, 60, 196)), (1.0, (96, 92, 224))]
BODY_LIGHT = (70, 205, 235)      # (the body's yellow light: Halo 5's cyan)
SHINE = 0.8                      # the shell shines as an Elite's armour does (the user's "give it a rendering style similar to
SHINE_CUBES = (0, 1)             # the elite's armor"): Halo's rank cube maps reflected off it, baked in, as locust_hw.py does


def recolour(pic):
    """the baked picture ('caster' on the left, the gold 'caster_shell' on the right) in the colours above, the shell
    with the Elites' shine: the pink where it is shaded, the cube map's reflection over the plates"""
    from PIL import Image
    sys.path.insert(0, os.path.join(HERE, 'lib'))
    import texmath
    from iqm import read_iqm
    a = np.asarray(pic.convert('RGB'), np.float32) / 255; h = a.shape[1] // 2
    sh = a[:, h:]; lum = sh @ np.array([0.30, 0.59, 0.11], np.float32)
    lum = np.clip(lum / 0.80, 0, 1)                      # (the gold's brightest to the top of the ramp)
    xs = [x for x, _ in SHELL_RAMP]
    rgb = np.stack([np.interp(lum, xs, [c[i] / 255 for _, c in SHELL_RAMP]) for i in range(3)], -1).astype(np.float32)
    # each texel's normal, off a body's overlay (the gun as it ships), in the gun's own frame: the cube map seen
    # from its side (x: across it, toward whoever looks at either side; y: along it; z: up)
    _, RM, _ = read_iqm(REF); m = RM[0]
    P = np.asarray(m['pos'], np.float64); Vt = np.linalg.svd(P - P.mean(0), full_matrices=False)[2]
    n = np.asarray(m['nrm'], np.float64) @ Vt.T; n = np.stack([np.abs(n[:, 2]), n[:, 0], n[:, 1]], 1).astype(np.float32)
    uv = np.asarray(m['uv'], np.float64); tr = np.asarray(m['tris']).reshape(-1, 3); tr = tr[(uv[tr][..., 0] >= 0.5).all(1)]
    uv2 = np.stack([np.clip(uv[:, 0] * 2 - 1, 0, 0.9999), np.clip(uv[:, 1], 0, 0.9999)], 1)
    N = texmath.raster_normals([dict(material='s', uv=uv2, nrm=n, tris=tr)], 's', (h, a.shape[0]))
    faces = [sum(f) / len(SHINE_CUBES) for f in zip(*[[np.asarray(Image.open(os.path.join(HERE, 'assets', 'elite_cubes', '%d_%d.png' % (i, f))).resize((256, 256), Image.BICUBIC), np.float32) / 255 for f in range(6)] for i in SHINE_CUBES])]
    spec = np.clip(lum * 1.9 - 0.25, 0, 1).astype(np.float32)
    a[:, h:] = texmath.bake_reflection(rgb, N, spec, faces, SHINE)
    bd = a[:, :h]; yel = np.clip((np.minimum(bd[..., 0], bd[..., 1]) - bd[..., 2]) * 3, 0, 1)[..., None]      # (how yellow)
    a[:, :h] = bd * (1 - yel) + bd.max(-1, keepdims=True) * np.array(BODY_LIGHT, np.float32) / 255 * yel
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))


def export(blend, out, names):
    """(with bpy) the named objects' meshes (all the visible ones if none are named), modifiers applied: positions,
    normals, UVs per corner, and each triangle's material"""
    import bpy
    bpy.ops.wm.open_mainfile(filepath=blend)
    dg = bpy.context.evaluated_depsgraph_get()
    P, N, U, T, M = [], [], [], [], []
    for o in bpy.data.objects:
        if o.type != 'MESH' or (names and o.name not in names) or (not names and not o.visible_get()): continue
        ev = o.evaluated_get(dg); me = ev.to_mesh(); me.calc_loop_triangles()
        W = o.matrix_world; R3 = W.to_3x3().inverted().transposed(); uvl = me.uv_layers.active
        for lt in me.loop_triangles:
            T.append([len(P) + k for k in range(3)])
            M.append(me.materials[lt.material_index].name if me.materials else '')
            for li in lt.loops:
                P.append(tuple(W @ me.vertices[me.loops[li].vertex_index].co))
                N.append(tuple((R3 @ me.loops[li].normal).normalized()))
                U.append(tuple(uvl.data[li].uv))
        ev.to_mesh_clear()
    np.savez(out, pos=np.array(P), nrm=np.array(N), uv=np.array(U), tris=np.array(T), mat=np.array(M))
    print('exported', len(T), 'triangles:', {m: M.count(m) for m in sorted(set(M))})


def apply(npz, texdir, gl_npz):
    sys.path[:0] = [HERE, os.path.join(HERE, 'lib')]
    from PIL import Image
    from iqm import read_iqm, write_iqm
    from bulldog_supplied import similarity, surface, fit
    from commando_dmr import texture
    rng = np.random.default_rng(1)

    # the Marine's hand frame, from the grenade launcher he holds
    g = np.load(gl_npz); _, GM, _ = read_iqm(REF_GL); gl = GM[0]
    rms, R, t = fit(surface(g['pos'] * JMS, g['tris'], 4000, rng), surface(gl['pos'], gl['tris'], 4000, rng), rng)
    print(f'the Marine\'s hand frame, from his grenade launcher: rms {rms:.4f} world units')
    assert rms < 0.004, 'the grenade launcher did not fit its overlay'

    d = np.load(npz)
    P = d['pos'] * JMS; N = d['nrm']; UV = d['uv'].copy(); T = d['tris']; mat = d['mat']
    assert set(mat) <= set(MATS), set(mat)
    assert UV.min() > -1e-3 and UV.max() < 1 + 1e-3, 'the UVs leave the picture'
    UV[:, 1] = 1 - UV[:, 1]                       # Blender's v up -> v down, like Halo / IQM

    # the picture: each material baked at its own size, then side by side
    pic = Image.new('RGB', (RES * len(MATS), RES))
    right = np.zeros(len(P), bool)
    for k, m in enumerate(MATS):
        tm = T[mat == m]
        img = np.clip(texture(texdir, P, N, UV, tm, prefix=m) * EXPOSURE[m], 0, 1)
        emis = np.asarray(Image.open(f'{texdir}/{m}_Emission.png').convert('RGB'), np.float32) / 255
        img = np.clip(np.maximum(img, np.clip(emis * 1.6, 0, 1)), 0, 1)
        pic.paste(Image.fromarray((img * 255).astype(np.uint8)).resize((RES, RES), Image.LANCZOS), (RES * k, 0))
        if k: right[np.unique(tm)] = True
    UV[:, 0] = (np.clip(UV[:, 0], 0, 1) + right) / len(MATS)

    # shared corners welded (the exporter writes three per triangle)
    key = np.round(np.concatenate([P, N, UV], 1), 5); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    P, N, UV, T = P[first], N[first], UV[first], inv.reshape(-1)[T]

    _, RM, _ = read_iqm(REF); old = RM[0]
    for f in sorted(glob.glob(os.path.join(PACKS, '*', 'models', '*', '*', '*_w_plasma_caster.iqm'))):
        J, M, A = read_iqm(f); m = M[0]
        s, Rf, tf = similarity(old['pos'], m['pos'])          # the Marine's old Plasma Caster -> this body's
        p = s * (P @ R.T + t) @ Rf.T + tf; n = (N @ R.T) @ Rf.T
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        bidx = np.zeros((len(p), 4), np.uint8); bw = np.zeros((len(p), 4), np.uint8); bidx[:, 0] = m['bidx'][0, 0]; bw[:, 0] = 255
        write_iqm(f, J, [dict(name=m['name'], material=MAT, pos=p, nrm=n, uv=UV, bidx=bidx, bw=bw, tris=T)],
                  [dict(name='bind', fps=30.0, loop=True, frames=A['bind'])])
        print(os.path.basename(f), 'scale', round(s, 3), len(T), 'triangles')
    pic = recolour(pic)                      # (after the overlays: it reads the gun's normals off the Marine's)
    for td in TEXDIRS: pic.save(os.path.join(td, MAT), optimize=True)


if __name__ == '__main__':
    if sys.argv[1] == 'export': export(sys.argv[2], sys.argv[3], sys.argv[4:])
    elif sys.argv[1] == 'recolour':          # recolour <the gold bake's picture>: only the textures, in the colours above
        from PIL import Image
        pic = recolour(Image.open(sys.argv[2]))
        for td in TEXDIRS: pic.save(os.path.join(td, MAT), optimize=True)
    else: apply(sys.argv[2], sys.argv[3], sys.argv[4])
