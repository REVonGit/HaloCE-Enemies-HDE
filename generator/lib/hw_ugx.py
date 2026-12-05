"""Halo Wars: Definitive Edition models. An .ugx (and an .uax, an .xmb ...) is an ECF container (big-endian header and
chunk table); the UGX's chunks: 0x700 cached data (64-bit little-endian: sections, bones), 0x701 indices, 0x702
vertices, 0x703 its granny_file_info, 0x704 materials (a binary data tree). Layouts after KornnerStudios'
HaloWarsDocs (010Editor/UGX.bt, ECF.bt, BinaryDataTree.bt), read off the game's own files."""
import struct, zlib
def chunks(d):
    assert d[:4] == b'\xda\xba\x77\x37'
    hs, ad, total, cnt, fl, ident, extra = struct.unpack('>IIIhHIH', d[4:26])
    out = []; p = hs
    for i in range(cnt):
        eid, off, size, adler, flags, align, rf = struct.unpack('>QIIIBBH', d[p:p+24]); p += 24 + extra
        b = d[off:off+size]
        if b[:4] == b'\xcc\x34\xee\xad':
            csize = int.from_bytes(b[20:28], 'big'); b = zlib.decompress(b[36:36+csize], -15)
        out.append((eid, b))
    return ident, out
import re, numpy as np
def load(path):
    ident, ch = chunks(open(path, 'rb').read()); ch = dict(ch)
    cd = ch[0x700]; assert cd[:4] == b'\xc2\x34\x00\x04'[::-1] or cd[:4] == bytes.fromhex('040034c2')
    def cs(o): return cd[o:cd.index(b'\0', o)].decode('latin1')
    def arr(o): n, _, off = struct.unpack('<IIQ', cd[o:o+16]); return n, off
    ns, so = arr(0x40); nb, bo = arr(0x50)
    bones = []
    rel = bo if nb and struct.unpack('<Q', cd[bo:bo+8])[0] < bo + nb * 80 else 0     # (a modders' exporter's file: its names are counted from the bones' start)
    for b in range(nb):
        o = bo + b * 80
        np_ = struct.unpack('<Q', cd[o:o+8])[0] + rel
        bones.append(dict(name=cs(np_), mat=np.array(struct.unpack('<16f', cd[o+8:o+72])).reshape(4, 4),
                          parent=struct.unpack('<i', cd[o+72:o+76])[0]))
    if rel and nb > 2 and not bones[2]['name']:             # (and one whose first name overran its 32 bytes, pushing the rest along)
        p0 = struct.unpack('<Q', cd[bo:bo+8])[0] + rel; k = 0
        while cd[p0 + 64 + k] == 0: k += 1
        bones[0]['name'] = cd[p0:p0+32+k].decode('latin1')
        for b in range(1, nb): bones[b]['name'] = cs(p0 + 32 * b + k)
    vb = ch[0x702]; ib = np.frombuffer(ch[0x701], dtype='<u2')
    secs = []
    for s in range(ns):
        o = so + s * 152
        mat, acc, maxb, rigid, ibo, ntri, vbo, vbs, vsz, nv = struct.unpack('<10i', cd[o:o+40])
        rn, ro = arr(o + 40); order = cs(struct.unpack('<Q', cd[o+56:o+64])[0])
        types = struct.unpack('<17i', cd[o+72:o+140])
        remap = list(struct.unpack('<%di' % rn, cd[ro:ro+4*rn])) if rn else []
        raw = np.frombuffer(vb[vbo:vbo+vbs], dtype=np.uint8).reshape(nv, vsz)
        secs.append(dict(mat=mat, acc=acc, rigid=rigid, maxb=maxb, order=order, types=types, remap=remap, raw=raw, vsz=vsz,
                         tris=ib[ibo:ibo+ntri*3].reshape(ntri, 3).astype(int)))
    mats = [m.decode('latin1') for m in re.findall(rb'[\x20-\x7e]{3,}', ch.get(0x704, b''))]
    return dict(bones=bones, secs=secs, mats=mats, matraw=ch.get(0x704, b''), grx=ch.get(0x703))
SIZE = {1: 4, 2: 8, 3: 12, 4: 16, 5: 4, 6: 4, 7: 4, 8: 8, 9: 4, 10: 4, 11: 8, 12: 4, 13: 8, 14: 4, 15: 4, 16: 4, 17: 8, 18: 2}
def fields(sec):
    """split a section's vertices by its pack order: {'P': (n,4), 'N': ..., 'T0': ..., 'I': bone indices, 'W': weights}
    (a rigid section, all on its one bone, has no I and W)"""
    t = sec['types']; T = dict(P=t[0], B=t[1], S=t[2], A=t[3], N=t[4], I=t[13], W=t[14], D=t[15], X=t[16])
    out = {}; p = 0; raw = sec['raw']
    for m in re.finditer(r'([A-Z])(\d?)', sec['order']):
        k, i = m.group(1), m.group(2)
        if k == 'S':                               # a skinned vertex: four bone indices, then their four weights
            out['I'] = raw[:, p:p+4].astype(int); out['W'] = raw[:, p+4:p+8].astype(np.float32) / 255.0; p += 8; continue
        ty = t[5 + int(i)] if k == 'T' else T.get(k, 3)
        if k == 'A' and i != '': ty = t[1]         # (basis vectors)
        n = SIZE[ty]; b = np.ascontiguousarray(raw[:, p:p+n]); p += n
        if ty in (1, 2, 3, 4): v = b.view('<f4')
        elif ty in (16, 17, 18): v = b.view('<f2').astype(np.float32)
        elif ty in (5, 9): v = b.astype(np.float32) / 255.0
        elif ty == 6: v = b.astype(int)
        elif ty in (7, 8): v = b.view('<i2').astype(np.float32)
        elif ty in (10, 11): v = b.view('<i2').astype(np.float32) / 32767.0
        else: v = b
        out[k + i] = v
    assert p == sec['vsz'], (p, sec['vsz'], sec['order'])
    return out

def tree(b):
    """a BBinaryDataTree -> nested (name, value, attrs{name: value}, children)"""
    assert b[0] == 0x3E
    nus = b[3]; sizes = struct.unpack_from('<4I', b, 12); p = 28 + 12 * nus
    no = p; nvo = no + sizes[0]; ndo = nvo + sizes[1]; vdo = (ndo + sizes[2] + 15) & ~15
    def name(o): return b[ndo+o:b.index(b'\0', ndo+o)].decode('latin1')
    def nv(i):
        val, noff, fl = struct.unpack_from('<IHH', b, nvo + 8 * i)
        cls = (fl >> 2) & 7; direct = fl & 2; szl = (fl >> 5) & 7; tot = (fl >> 9) & 127
        if cls == 0: v = None
        elif cls == 4: v = b[vdo+val:b.index(b'\0', vdo+val)].decode('latin1') if not direct else ''
        elif cls == 3: v = struct.unpack('<f', struct.pack('<I', val))[0] if direct else struct.unpack_from('<%df' % max(1, tot // 4), b, vdo + val)
        else: v = val if direct else struct.unpack_from('<I', b, vdo + val)[0]
        return name(noff), v
    def node(i):
        par, child, nvoff, nnv, nch = struct.unpack_from('<HHHBB', b, no + 8 * i)
        vals = [nv(nvoff + k) for k in range(nnv)]
        return (vals[0][0], vals[0][1], dict(vals[1:]), [node(child + k) for k in range(nch)])
    return node(0)
def materials(u):
    """per material: {map kind: texture path}"""
    out = []
    for m in tree(u['matraw'])[3]:
        d = {}
        for c in m[3]:
            if c[0] == 'Maps':
                for k in c[3]:
                    for mp in k[3]:
                        if mp[2].get('Name'): d[k[0]] = mp[2]['Name']
        out.append(d)
    return out
