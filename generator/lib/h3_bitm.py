"""Halo 3 (the Master Chief Collection) bitmaps out of a .map and the shared .map its pages lie in: found by inspection
of 040_voi.map, as h3_map.py's layout was. A bitmap tag's images each have a resource in the 'zone' tag (the entry
whose parent is the bitmap, in the images' order); the resource's segment in the 'play' tag names a primary and a
secondary page and where in each its data starts; a page is raw deflate in its own cache file (the map itself, or one
of the 'play' tag's external caches: shared.map is the third), from that file's resource base (its header's 0x4d0)."""
import os, struct, zlib
import numpy as np
from h3_map import Map
class Parts:
    """a file given whole or as its split parts (<path>.001, .002 ...), read by offset"""
    def __init__(s, path):
        import glob
        s.files = [path] if os.path.exists(path) else sorted(glob.glob(path + '.[0-9][0-9][0-9]'))
        assert s.files, path
        s.sizes = [os.path.getsize(f) for f in s.files]
    def read(s, off, n):
        out = b''
        for f, sz in zip(s.files, s.sizes):
            if off < sz and n > 0:
                with open(f, 'rb') as h: h.seek(off); d = h.read(min(n, sz - off))
                out += d; n -= len(d); off = 0
            else: off -= sz
            if n <= 0: break
        return out
class Bitmaps:
    def __init__(s, mapfile, shared):
        s.m = m = Map(mapfile); s.M = M = m.m; s.shared = Parts(shared)
        s.bases = {-1: struct.unpack('<I', M[0x4d0:0x4d4])[0], 2: struct.unpack('<I', s.shared.read(0x4d0, 4))[0]}
        play = m.off('play', ''); zone = [o for (g, n), (i, o) in m.tags.items() if g == 'zone'][0]
        s.pages = s.blk(play + 24); s.segs = s.blk(play + 60); s.res = s.blk(zone + 0x64)
        fs, fa = struct.unpack('<I', M[zone + 0x148:zone + 0x14c])[0], struct.unpack('<I', M[zone + 0x154:zone + 0x158])[0]
        s.fix = fa * 4 - m.D
        s.of = {}
        c, a = s.res
        for i in range(c):
            e = M[a + i * 64:a + i * 64 + 64]
            if e[:4] == b'mtib': s.of.setdefault(struct.unpack('<H', e[12:14])[0], []).append(i)
        s.cache = {}
    def blk(s, o):
        c, a, _ = struct.unpack('<III', s.M[o:o + 12]); return c, (a * 4 - s.m.D if a else 0)
    def page(s, pg):
        if pg in s.cache: return s.cache[pg]
        e = s.M[s.pages[1] + pg * 88:s.pages[1] + pg * 88 + 88]
        salt, flags, codec, ci, unk, off, cs, us = struct.unpack('<HBBhHIII', e[:20])
        if ci not in s.bases: return None                      # (a cache not to hand: campaign.map)
        d = s.M[s.bases[-1] + off:s.bases[-1] + off + cs] if ci == -1 else s.shared.read(s.bases[2] + off, cs)
        d = d if cs == us else zlib.decompressobj(-15).decompress(d)
        if len(s.cache) > 6: s.cache.clear()
        s.cache[pg] = d; return d
    def info(s, name, i=0):
        o = s.m.off('bitm', name); c, a = s.blk(o + 0x60)
        e = s.M[a + i * 0x30:a + i * 0x30 + 0x30]
        w, h = struct.unpack('<HH', e[4:8]); fmt = struct.unpack('<H', e[12:14])[0]
        return w, h, fmt, c
    def image(s, name, i=0):
        """image i of a bitmap as (H, W, 4) RGBA bytes: its top level (the secondary page's, or the primary's where it has none). None: its page is in a cache not to hand, or its format is not one read here"""
        w, h, fmt, c = s.info(name, i)
        ri = s.of.get(s.m.tags[('bitm', name)][0], [])
        if i >= len(ri): return None
        e = s.M[s.res[1] + ri[i] * 64:s.res[1] + ri[i] * 64 + 64]
        seg = struct.unpack('<H', e[0x22:0x24])[0]
        pp, sp, po, so, _, _ = struct.unpack('<hhiihh', s.M[s.segs[1] + seg * 16:s.segs[1] + seg * 16 + 16])
        d = s.page(sp) if sp >= 0 else s.page(pp); off = so if sp >= 0 else po
        if d is None: return None
        bw, bh = max(1, (w + 3) // 4), max(1, (h + 3) // 4)
        if fmt == 0x0b or fmt == 0x0a:
            a = np.frombuffer(d[off:off + w * h * 4], np.uint8).reshape(h, w, 4)[..., [2, 1, 0, 3]].copy()
            if fmt == 0x0a: a[..., 3] = 255
            return a
        if fmt in (0, 1, 2):                                   # A8, Y8, AY8
            g = np.frombuffer(d[off:off + w * h], np.uint8).reshape(h, w)
            a = np.zeros((h, w, 4), np.uint8); a[..., :3] = 255 if fmt == 0 else g[..., None]; a[..., 3] = 255 if fmt == 1 else g
            return a
        if fmt == 3:                                           # A8Y8
            g = np.frombuffer(d[off:off + w * h * 2], np.uint8).reshape(h, w, 2)
            a = np.zeros((h, w, 4), np.uint8); a[..., :3] = g[..., 0:1]; a[..., 3] = g[..., 1]; return a
        if fmt in (0x0e, 0x0f, 0x10):
            return dxt(d[off:off + bw * bh * (8 if fmt == 0x0e else 16)], w, h, fmt - 0x0d)
        return None


def dxt(data, w, h, kind):
    """DXT1 (kind 1), DXT3 (2), DXT5 (3) -> (H, W, 4) RGBA"""
    bw, bh = max(1, (w + 3) // 4), max(1, (h + 3) // 4); n = bw * bh
    b = np.frombuffer(data, np.uint8).reshape(n, 8 if kind == 1 else 16)
    col = b[:, -8:]
    c0 = col[:, 0].astype(np.uint32) | col[:, 1].astype(np.uint32) << 8; c1 = col[:, 2].astype(np.uint32) | col[:, 3].astype(np.uint32) << 8
    def rgb(c): return np.stack([(c >> 11 & 31) * 255 // 31, (c >> 5 & 63) * 255 // 63, (c & 31) * 255 // 31], 1).astype(np.float32)
    p0, p1 = rgb(c0), rgb(c1)
    four = (c0 > c1)[:, None] | (kind != 1)
    pal = np.stack([p0, p1, np.where(four, (2 * p0 + p1) / 3, (p0 + p1) / 2), np.where(four, (p0 + 2 * p1) / 3, 0)], 1)      # (n, 4, 3)
    bits = col[:, 4].astype(np.uint32) | col[:, 5].astype(np.uint32) << 8 | col[:, 6].astype(np.uint32) << 16 | col[:, 7].astype(np.uint32) << 24
    idx = (bits[:, None] >> (2 * np.arange(16))) & 3                                                       # (n, 16)
    px = pal[np.arange(n)[:, None], idx]                                                                    # (n, 16, 3)
    al = np.full((n, 16), 255, np.float32)
    if kind == 1: al[(idx == 3) & ~four] = 0
    elif kind == 2:
        ab = b[:, :8].astype(np.uint64); v = sum(ab[:, k] << np.uint64(8 * k) for k in range(8))
        al = ((v[:, None] >> (np.uint64(4) * np.arange(16, dtype=np.uint64))) & np.uint64(15)).astype(np.float32) * 17
    else:
        a0, a1 = b[:, 0].astype(np.float32), b[:, 1].astype(np.float32)
        ab = b[:, 2:8].astype(np.uint64); v = sum(ab[:, k] << np.uint64(8 * k) for k in range(6))
        ai = ((v[:, None] >> (np.uint64(3) * np.arange(16, dtype=np.uint64))) & np.uint64(7)).astype(np.int64)
        big = (a0 > a1)[:, None]
        t8 = np.stack([a0, a1] + [((8 - k) * a0 + (k - 1) * a1) / 7 for k in range(2, 8)], 1)
        t6 = np.stack([a0, a1] + [((6 - k) * a0 + (k - 1) * a1) / 5 for k in range(2, 6)] + [np.zeros_like(a0), np.full_like(a0, 255)], 1)
        al = np.where(big, t8[np.arange(n)[:, None], ai], t6[np.arange(n)[:, None], ai])
    out = np.concatenate([px, al[..., None]], 2).reshape(bh, bw, 4, 4, 4).transpose(0, 2, 1, 3, 4).reshape(bh * 4, bw * 4, 4)
    return np.clip(out[:h, :w], 0, 255).astype(np.uint8)
