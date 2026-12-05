"""Halo 3 (the Master Chief Collection) .map: its tags by name, and where each one's data lies in the file (the header and
index layout found by inspection of 040_voi.map). Used to read the Scarab's damage tags (hce_scarab.zsc tells the figures)."""
import mmap, struct
class Map:
    def __init__(s, path):
        s.f = open(path, 'rb'); s.m = m = mmap.mmap(s.f.fileno(), 0, access=mmap.ACCESS_READ)
        dbg = struct.unpack('<I', m[0x3c:0x40])[0] - 0x4000                     # the debug section's address mask (string index sits at 0x4000)
        s.nd, s.ni = [struct.unpack('<I', m[o:o+4])[0] - dbg for o in (0x24, 0x2c)]
        s.base, hdr = struct.unpack('<QQ', m[0x2e0:0x2f0])
        i = m.find(b'sgat'); o = i - 0x44
        while struct.unpack('<Q', m[o+8:o+16])[0] >> 32 != s.base >> 32: o += 4
        s.D = hdr - o
        gc, ga, tc, ta = struct.unpack('<4Q', m[o:o+32]); g = ga - s.D; t = ta - s.D
        s.groups = [m[g+16*i:g+16*i+4][::-1].decode('latin1') for i in range(gc)]
        s.tags = {}
        for i in range(tc):
            gi, salt, addr = struct.unpack('<HHI', m[t+8*i:t+8*i+8])
            if gi == 0xffff: continue
            no = struct.unpack('<I', m[s.ni+4*i:s.ni+4*i+4])[0]
            name = m[s.nd+no:s.nd+no+300].split(b'\0')[0].decode('latin1')
            s.tags[(s.groups[gi], name)] = (i, addr * 4 - s.D)
    def off(s, group, name): return s.tags[(group, name)][1]
