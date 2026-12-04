
import sys
sys.path.insert(0, ".")
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
N = len(img)
W = {}
for o in range(0, N - 4, 4):
    W[BASE + o] = int.from_bytes(img[o:o+4], "little")

def is_func_end(w):
    # push {...lr} = 0xE92D4xxx (bit14 set: lr in list)
    if (w & 0xFFFF4000) == 0xE92D4000:
        return True
    # stmdb sp!,{...,lr}
    if (w & 0xFF000000) == 0xE9000000 and ((w >> 16) & 0xF) == 0xD:
        return True
    return False

def func_start(site, back=0x600):
    a = site & ~3
    for k in range(4, back, 4):
        cand = a - k
        if cand < BASE: break
        w = W.get(cand)
        if w is not None and is_func_end(w):
            return cand
    return None

def bl_sites(target):
    out = []
    for off in range(0, N - 4, 4):
        w = int.from_bytes(img[off:off+4], "little")
        if (w & 0xFF000000) != 0xEB000000: continue
        d = w & 0xFFFFFF
        if d & 0x800000: d -= 0x1000000
        if ((BASE + off + 8) + d*4) & 0xFFFFFFFF == target:
            out.append(BASE + off)
    return out

for site in (0x0266A53C, 0x026C2C8C):
    st = func_start(site)
    print("site 0x%08X -> candidate function start %s" % (site, hex(st) if st else None))
    if st:
        callers = bl_sites(st)
        print("     bl callers of start:", [hex(c) for c in callers][:10])
        # 是不是某个表的成员
        import struct
        tb = struct.pack("<I", st)
        i = img.find(tb)
        print("     literal pointer refs:", hex(BASE + i) if i >= 0 else None)
