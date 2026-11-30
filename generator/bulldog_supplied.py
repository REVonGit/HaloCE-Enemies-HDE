"""The Bulldog: the user's own Halo CE-styled model (Raw Assets/bulldog.zip: bulldog.blend and its textures), in place of
bulldog_ce.py's reinterpretation of HDE's (Halo Infinite's) model, on every body that holds one.

The .blend is a Halo CE weapon in JMS units (100 to a Halo world unit; +x forward, +z up, origin on the grip). Its
collection 'second try' is the gun; 'first try', left out of the view layer, an earlier one. The base colour (with the
emission's lit sights in it) is the gun's one texture at Halo CE's 512x512; the bolt plate's own picture (shotgun
bolt.tif) is painted into a bare corner of it, so the gun stays one surface.

Every body's Bulldog overlay (<Char>_w_bulldog.iqm, the Marines', the Brute's and the Flood's) holds the same old mesh
on its own hand, vertex for vertex: the new gun is fitted onto the Marine's once (its shape on the old one's, rigidly),
and taken onto each of the others by the transform that takes the Marine's old mesh onto theirs. (So it is run on the
old overlays: git checkout them first to run it again.)

    <Blender 5 python, with bpy> bulldog_supplied.py export <bulldog.blend> <bulldog.npz>
    python3 bulldog_supplied.py apply <bulldog.npz> <textures dir>
"""
import os, sys, glob, pickle
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PACKS = os.path.join(HERE, '..', 'packs')
REF = os.path.join(PACKS, 'HaloCE_Marines', 'models', 'hce', 'Marine', 'Marine_w_bulldog.iqm')
TEXDIRS = [os.path.join(PACKS, 'HaloCE_Marines', 'models', 'hce', 'weapons'),
           os.path.join(PACKS, 'HaloCE_Flood', 'models', 'hce', 'weapons'),
           os.path.join(PACKS, 'HaloCE_Covenant', 'models', 'hce_dig', 'weapons')]
MAT = 'w_m_bulldog_0.png'
JMS = 0.01          # JMS units -> Halo world units
RES = 512


def export(blend, out):
    """(with bpy) the gun's meshes as the view layer has them, modifiers applied: positions, normals, UVs per corner"""
    import bpy
    bpy.ops.wm.open_mainfile(filepath=blend)
    dg = bpy.context.evaluated_depsgraph_get()
    P, N, U, T, B = [], [], [], [], []
    for o in bpy.data.objects:
        if o.type != 'MESH' or not o.visible_get(): continue
        ev = o.evaluated_get(dg); me = ev.to_mesh(); me.calc_loop_triangles()
        M = o.matrix_world; R3 = M.to_3x3().inverted().transposed(); uvl = me.uv_layers.active
        for lt in me.loop_triangles:
            mat = me.materials[lt.material_index].name if me.materials else ''
            T.append([len(P) + k for k in range(3)]); B.append(mat == 'shotgun primary')
            for li in lt.loops:
                P.append(tuple(M @ me.vertices[me.loops[li].vertex_index].co))
                N.append(tuple((R3 @ me.loops[li].normal).normalized()))
                U.append(tuple(uvl.data[li].uv))
        ev.to_mesh_clear()
    np.savez(out, pos=np.array(P), nrm=np.array(N), uv=np.array(U), tris=np.array(T), bolt=np.array(B))
    print('exported', len(T), 'triangles,', int(np.sum(B)), 'on the bolt')


def texture(texdir):
    """the base colour with the emission's lit parts over it and the bolt's picture in a bare corner, at 512: the
    picture, and where the bolt went (u0, v0, u1, v1, top-down)"""
    from PIL import Image
    base = np.asarray(Image.open(os.path.join(texdir, 'bulldog_BaseColor.png')).convert('RGB')).astype(np.float32)
    emis = np.asarray(Image.open(os.path.join(texdir, 'bulldog_Emission.png')).convert('RGB')).astype(np.float32)
    img = np.maximum(base, np.clip(emis * 1.6, 0, 255))
    h, w = img.shape[:2]
    # the bare background: a box of it, at the bolt picture's shape (4:1), looked for down from the top left
    bg = base[2, 2]; bare = np.all(np.abs(base - bg) < 6, axis=2)
    bw, bh = w // 8, w // 32
    ii = np.cumsum(np.cumsum(~bare, 0), 1).astype(np.int64); ii = np.pad(ii, ((1, 0), (1, 0)))
    pad = 6; spot = None
    for y in range(pad, h - bh - pad, 4):
        for x in range(pad, w - bw - pad, 4):
            y0, x0, y1, x1 = y - pad, x - pad, y + bh + pad, x + bw + pad
            if ii[y1, x1] - ii[y0, x1] - ii[y1, x0] + ii[y0, x0] == 0: spot = (x, y); break
        if spot: break
    assert spot, 'no bare corner for the bolt'
    bolt = Image.open(os.path.join(texdir, 'shotgun bolt.tif')).convert('RGB').resize((bw, bh), Image.LANCZOS)
    x, y = spot; img[y:y + bh, x:x + bw] = np.asarray(bolt)
    pic = Image.fromarray(img.astype(np.uint8)).resize((RES, RES), Image.LANCZOS)
    return pic, (x / w, y / h, (x + bw) / w, (y + bh) / h)


def similarity(A, B):
    """s, R, t with B = s R A + t (least squares; A and B the same points)"""
    ca, cb = A.mean(0), B.mean(0); a, b = A - ca, B - cb
    U, S, Vt = np.linalg.svd(a.T @ b)
    D = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))]); R = Vt.T @ D @ U.T
    s = (S * np.diag(D)).sum() / (a ** 2).sum()
    return s, R, cb - s * R @ ca


def surface(P, T, n, rng):
    """n points spread over the triangles by area"""
    a, b, c = P[T[:, 0]], P[T[:, 1]], P[T[:, 2]]
    ar = np.linalg.norm(np.cross(b - a, c - a), axis=1); ti = rng.choice(len(T), n, p=ar / ar.sum())
    r1 = np.sqrt(rng.random(n)); r2 = rng.random(n)
    return a[ti] * (1 - r1)[:, None] + b[ti] * (r1 * (1 - r2))[:, None] + c[ti] * (r1 * r2)[:, None]


def nearest(X, Y):
    """for each X, its nearest Y (index, distance)"""
    idx = np.empty(len(X), int); dist = np.empty(len(X))
    for i in range(0, len(X), 512):
        d = ((X[i:i + 512, None, :] - Y[None]) ** 2).sum(2); k = d.argmin(1)
        idx[i:i + 512] = k; dist[i:i + 512] = np.sqrt(d[np.arange(len(k)), k])
    return idx, dist


def fit(new, old, rng):
    """R, t taking the new gun (weapon space) onto the old one on the Marine's hand: both guns hold the same frame
    (+x forward, +z up, the grip at the origin) up to how the old was put on the hand, so the old one's principal axes
    give the start (each of the four ways round), then nearest points (each way) close it"""
    X = new; Y = old
    cx, cy = X.mean(0), Y.mean(0)
    _, _, Vx = np.linalg.svd(X - cx, full_matrices=False); _, _, Vy = np.linalg.svd(Y - cy, full_matrices=False)
    best = None
    for sx, sy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        A = Vx.copy(); A[0] *= sx; A[1] *= sy; A[2] = np.cross(A[0], A[1])
        Bm = Vy.copy(); Bm[2] = np.cross(Bm[0], Bm[1])
        R = Bm.T @ A; t = cy - R @ cx
        for _ in range(60):
            Z = X @ R.T + t
            i1, d1 = nearest(Z, Y); i2, d2 = nearest(Y, Z)
            src = np.concatenate([X, X[i2]]); dst = np.concatenate([Y[i1], Y])
            keep = np.concatenate([d1, d2]); keep = keep <= np.percentile(keep, 90)
            _, R, _ = similarity(src[keep], dst[keep])           # (rigid: the rotation alone, the new gun at its own size)
            t = dst[keep].mean(0) - R @ src[keep].mean(0)
        _, d = nearest(X @ R.T + t, Y); rms = np.sqrt((d ** 2).mean())
        if best is None or rms < best[0]: best = (rms, R, t)
    return best


def apply(npz, texdir):
    sys.path[:0] = [HERE, os.path.join(HERE, 'lib')]
    from iqm import read_iqm, write_iqm
    d = np.load(npz)
    P = d['pos'] * JMS; N = d['nrm']; UV = d['uv'].copy(); T = d['tris']; bolt = d['bolt']
    UV[:, 1] = 1 - UV[:, 1]                       # Blender's v up -> v down, like Halo / IQM
    pic, box = texture(texdir)
    # the bolt plate's corners (its own picture, 0..1) into its box in the gun's texture
    bv = np.unique(T[bolt]); u0, v0, u1, v1 = box
    UV[bv, 0] = u0 + np.clip(UV[bv, 0], 0, 1) * (u1 - u0); UV[bv, 1] = v0 + np.clip(UV[bv, 1], 0, 1) * (v1 - v0)
    # shared corners welded (the exporter writes three per triangle)
    key = np.round(np.concatenate([P, N, UV], 1), 5); _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    P, N, UV, T = P[first], N[first], UV[first], inv.reshape(-1)[T]
    rng = np.random.default_rng(1)
    _, RM, _ = read_iqm(REF); old = RM[0]
    rms, R, t = fit(surface(P, T, 4000, rng), surface(old['pos'], old['tris'], 4000, rng), rng)
    print(f'fitted onto the Marine\'s old Bulldog: rms {rms:.4f} world units')
    for td in TEXDIRS: pic.save(os.path.join(td, MAT), optimize=True)
    for f in sorted(glob.glob(os.path.join(PACKS, '*', 'models', '*', '*', '*_w_bulldog.iqm'))):
        J, M, A = read_iqm(f); m = M[0]
        s, Rf, tf = similarity(old['pos'], m['pos'])          # the Marine's old Bulldog -> this body's
        p = s * (P @ R.T + t) @ Rf.T + tf; n = (N @ R.T) @ Rf.T
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        bidx = np.zeros((len(p), 4), np.uint8); bw = np.zeros((len(p), 4), np.uint8); bidx[:, 0] = m['bidx'][0, 0]; bw[:, 0] = 255
        frames = A['bind']
        write_iqm(f, J, [dict(name=m['name'], material=MAT, pos=p, nrm=n, uv=UV, bidx=bidx, bw=bw, tris=T)],
                  [dict(name='bind', fps=30.0, loop=True, frames=frames)])
        print(os.path.basename(f), 'scale', round(s, 3), len(T), 'triangles')


if __name__ == '__main__':
    if sys.argv[1] == 'export': export(sys.argv[2], sys.argv[3])
    else: apply(sys.argv[2], sys.argv[3])
