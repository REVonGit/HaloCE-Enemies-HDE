"""Halo Wars DE .uax reader: a granny_file_info (64-bit, little-endian, pointers as offsets) with one animation.
Curve decoding after Norbyte's lslib (LSLib/Granny/Model/CurveData)."""
import struct, numpy as np
from hw_ugx import chunks
class G:
    def __init__(self, d): self.d = d
    def u32(self, o): return struct.unpack_from('<I', self.d, o)[0]
    def i32(self, o): return struct.unpack_from('<i', self.d, o)[0]
    def u64(self, o): return struct.unpack_from('<Q', self.d, o)[0]
    def f(self, o, n=1): return struct.unpack_from('<%df' % n, self.d, o)
    def s(self, o):
        p = self.u64(o)
        return self.d[p:self.d.index(b'\0', p)].decode('latin1') if p else ''
    def arr(self, o): return self.u32(o), self.u64(o + 4)
    def typedef(self, o):
        out = []
        while o and self.u32(o):
            out.append(dict(type=self.u32(o), name=self.s(o + 4), ref=self.u64(o + 12), width=self.i32(o + 20))); o += 44
        return out
def load(path):
    ident, ch = chunks(open(path, 'rb').read()); g = G(dict(ch)[0x700])
    n, o = g.arr(24 + 12 * 7); assert n >= 1
    tg = g.u64(o)
    an, ao = g.arr(24 + 12 * 8); a = g.u64(ao)
    anim = dict(name=g.s(a), duration=g.f(a + 8)[0], step=g.f(a + 12)[0], tracks=[])
    nt, to = g.arr(tg + 20)
    for i in range(nt):
        t = to + i * 60
        anim['tracks'].append(dict(name=g.s(t), flags=g.u32(t + 8), curves=[(g.u64(t + 12 + 16 * k), g.u64(t + 20 + 16 * k)) for k in range(3)]))
    anim['g'] = g
    return anim
# ---- curves ----
SCALE = [1.4142135, 0.70710677, 0.35355338, 0.35355338, 0.35355338, 0.17677669, 0.17677669, 0.17677669,
         -1.4142135, -0.70710677, -0.35355338, -0.35355338, -0.35355338, -0.17677669, -0.17677669, -0.17677669]
OFFS = [-0.70710677, -0.35355338, -0.53033006, -0.17677669, 0.17677669, -0.17677669, -0.088388346, 0.0,
        0.70710677, 0.35355338, 0.53033006, 0.17677669, -0.17677669, 0.17677669, 0.088388346, -0.0]
def curve(g, ty, ob, dim):
    """-> (degree, knots[n], controls[n, dim]); a constant has one control and no knots; identity -> None"""
    name = g.typedef(ty)[0]['name'][16:]; fmt, deg = g.d[ob], g.d[ob + 1]
    def arr(o, dt):
        n, p = g.arr(o); return np.frombuffer(g.d, dtype=dt, count=n, offset=p).astype(np.float64) if n else np.zeros(0)
    if name == 'DaIdentity': return None
    if name in ('D3Constant32f', 'D4Constant32f'): return 0, np.zeros(0), np.array(g.f(ob + 4, dim))[None]
    if name == 'DaConstant32f': return 0, np.zeros(0), arr(ob + 4, '<f4')[None]
    if name == 'DaK32fC32f':
        k = arr(ob + 4, '<f4'); c = arr(ob + 16, '<f4'); return deg, k, c.reshape(len(k), -1)
    if name in ('D4nK16uC15u', 'D4nK8uC7u'):
        wide = name == 'D4nK16uC15u'; sel = struct.unpack_from('<H', g.d, ob + 2)[0]; oks = g.f(ob + 4)[0]
        kc = arr(ob + 8, '<u2' if wide else 'u1').astype(int); n = len(kc) // 4
        mul = 0.000030518509 if wide else 0.0078740157; hi = 0x8000 if wide else 0x80; lo = hi - 1
        sc = [SCALE[(sel >> (4 * i)) & 15] * mul for i in range(4)]; of = [OFFS[(sel >> (4 * i)) & 15] for i in range(4)]
        q = np.zeros((n, 4))
        for i in range(n):
            a, b, c = kc[n + i * 3: n + i * 3 + 3]
            s1 = (2 if b & hi else 0) | (1 if c & hi else 0); s2 = (s1 + 1) & 3; s3 = (s2 + 1) & 3; s4 = (s3 + 1) & 3
            A = (a & lo) * sc[s2] + of[s2]; B = (b & lo) * sc[s3] + of[s3]; C = (c & lo) * sc[s4] + of[s4]
            D = max(0.0, 1 - (A * A + B * B + C * C)) ** 0.5
            if a & hi: D = -D
            q[i, s2] = A; q[i, s3] = B; q[i, s4] = C; q[i, s1] = D
        return deg, kc[:n] / oks, q
    if name in ('D3K16uC16u', 'D3K8uC8u', 'D3I1K16uC16u', 'D3I1K8uC8u'):
        tr = struct.unpack_from('<H', g.d, ob + 2)[0]; oks = struct.unpack('<f', struct.pack('<I', tr << 16))[0]
        sc = np.array(g.f(ob + 4, 3)); of = np.array(g.f(ob + 16, 3))
        kc = arr(ob + 28, '<u2' if '16u' in name else 'u1')
        if 'I1' in name:
            n = len(kc) // 2; c = kc[n:, None] * sc + of
        else:
            n = len(kc) // 4; c = kc[n:].reshape(n, 3) * sc + of
        return deg, kc[:n] / oks, c
    raise NotImplementedError(name)
def sample(cv, t, quat=False):
    """Granny's B-spline: knot i is the time of control i; the span holding t uses controls k-deg..k"""
    deg, K, C = cv
    n = len(K)
    if n == 0 or len(C) == 1: return C[0]
    k = int(np.searchsorted(K, t, side='right'))
    def T(i): return K[min(max(i, 0), n - 1)]
    def P(i): return C[min(max(i, 0), n - 1)]
    if deg == 0: return P(k - 1) if k > 0 else P(0)
    d = [np.array(P(k - deg + j), dtype=float) for j in range(deg + 1)]
    if quat:
        for j in range(1, deg + 1):
            if np.dot(d[j], d[j - 1]) < 0: d[j] = -d[j]
    for r in range(1, deg + 1):
        for j in range(deg, r - 1, -1):
            a0 = T(k + j - deg - 1); a1 = T(k + j - r)
            al = (t - a0) / (a1 - a0) if a1 > a0 else 0.0
            d[j] = (1 - al) * d[j - 1] + al * d[j]
    v = d[deg]
    return v / np.linalg.norm(v) if quat else v
