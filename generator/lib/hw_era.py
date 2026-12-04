#!/usr/bin/env python3
"""Halo Wars: Definitive Edition .era archives: decrypt (the game's TEA variant and key, after KornnerStudios'
KSoft.Phoenix: Security/Cryptography/PhxTEA.cs, Resource/ERA), list, extract.
usage: era.py FILE.era list | era.py FILE.era extract OUTDIR [substring ...]"""
import sys, os, struct, zlib, numpy as np
K = [0xBC3EB6B4D0471DDB, 0x8299E6431912BE73, 0x4601515D43D26DF5]
IV = 0x15EF0AF334248FE2; NIV = (-IV) & (2**64-1); DELTA = 0x9E3779B9
U = np.uint64; M32 = U(0xFFFFFFFF)
def dec16(v, k0, k1):
    lv0 = v >> U(32); lv1 = v & M32
    s = (DELTA << 4) & 0xFFFFFFFF
    k0 = U(k0); k1 = U(k1)
    for _ in range(16):
        S = U(s)
        lv0 = lv0 - (((lv1 & M32) >> U(5)) ^ S) - (lv1 ^ k1) - (((lv1 & M32) << U(4)) & M32) - (k1 >> U(32))
        lv1 = lv1 - (((lv0 & M32) >> U(5)) ^ S) - (lv0 ^ k0) - (((lv0 & M32) << U(4)) & M32) - (k0 >> U(32))
        s = (s - DELTA) & 0xFFFFFFFF
    return (lv0 << U(32)) | (lv1 & M32)
def mod(q, m):
    lo = q & M32
    q = ((lo << U(17)) & M32) ^ q; lo = q & M32
    q = (lo >> U(13)) ^ q; lo = q & M32
    q = ((lo << U(5)) & M32) ^ q
    return q, (q & M32) + U(m)
def decrypt(data):
    n = len(data) // 64
    b = np.frombuffer(data[:n*64], dtype='>u8').astype(U).reshape(n, 8)
    B = [b[:, i] for i in range(8)]
    with np.errstate(over='ignore'):
        t1, t2, t3, t4 = [dec16(B[i], K[0], K[1]) for i in range(4)]
        t5 = dec16(B[6] ^ B[7], K[1], K[2]); t6 = dec16(B[4] ^ B[5] ^ B[7], K[1], K[2])
        t7 = dec16(B[4] ^ B[6], K[1], K[2]); t8 = dec16(B[7] ^ B[5], K[1], K[2])
        a = t4 ^ B[7]; c = t3 + (B[5] ^ B[4]); d = t1 - (B[6] ^ B[7]); e = t2 ^ B[6] ^ B[5]
        t9 = dec16(a, K[1], K[0]); t10 = dec16(d ^ e, K[1], K[0]); t11 = dec16(e ^ c, K[1], K[0]); t12 = dec16(a ^ c, K[1], K[0])
        it = (np.arange(n, dtype=np.uint64) + U((IV >> 10) & 0xFFFFFFFF)) & M32
        it[it == 0] = 1
        q = it; qs = []
        for i in range(8):
            q, v = mod(q, IV if i % 2 == 0 else NIV); qs.append(v)
        out = np.stack([qs[0] ^ t9, qs[1] ^ t10, qs[2] ^ t11, qs[3] ^ t12, qs[4] ^ t5 ^ a, qs[5] ^ (c + t6), qs[6] ^ t7 ^ e, qs[7] ^ (t8 - d)], axis=1)
    return out.astype('>u8').tobytes() + data[n*64:]
class Era:
    def __init__(self, path):
        raw = open(path, 'rb').read()
        if struct.unpack('>I', raw[:4])[0] != 0xDABA7737: raw = decrypt(raw)
        assert struct.unpack('>I', raw[:4])[0] == 0xDABA7737, 'not an ERA'
        self.raw = raw
        hs, ad, total, cnt, fl, ident, extra = struct.unpack('>IIIhHIH', raw[4:26])
        self.files = []; p = hs
        for i in range(cnt):
            eid, off, size, adler, flags, align, rf = struct.unpack('>QIIIBBH', raw[p:p+24])
            ft, usize = struct.unpack('>QI', raw[p+24:p+36])
            noff = int.from_bytes(raw[p+52:p+55], 'big')
            self.files.append(dict(off=off, size=size, usize=usize, flags=flags, rf=rf, noff=noff, name=None)); p += 0x38
        names = self.data(self.files[0])
        for f in self.files[1:]:
            e = names.index(b'\0', f['noff']); f['name'] = names[f['noff']:e].decode('latin1')
    def data(self, f):
        d = self.raw[f['off']:f['off']+f['size']]
        if (f['flags'] & 7) == 0 and not (f['rf'] & 4): return d
        if d[:4] == b'\xcc\x34\xee\xad':
            csize = int.from_bytes(d[20:28], 'big'); body = d[36:]
            if d[8] == 0 and csize and len(body) >= csize: return zlib.decompress(body[:csize], -15)
            out = b''; p = 0                    # (buffered: u16 size, u16 ~size chunks)
            while True:
                n = int.from_bytes(body[p:p+2], 'big'); p += 4
                if not n: break
                out += body[p:p+n]; p += n
            return zlib.decompress(out, -15)
        for w in (15, -15):
            try: return zlib.decompress(d, w)
            except zlib.error: pass
        raise ValueError('cannot inflate ' + str(f['name']))
if __name__ == '__main__':
    e = Era(sys.argv[1])
    if sys.argv[2] == 'list':
        for f in e.files[1:]: print(f['usize'], f['name'])
    else:
        out = sys.argv[3]; subs = [s.lower() for s in sys.argv[4:]]
        for f in e.files[1:]:
            if subs and not any(s in f['name'].lower() for s in subs): continue
            p = os.path.join(out, f['name'].replace('\\', '/')); os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p, 'wb').write(e.data(f))
