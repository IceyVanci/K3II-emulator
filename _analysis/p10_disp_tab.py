
import sys, struct
sys.path.insert(0, ".")
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000

def ptr_refs(v):
    tb = struct.pack("<I", v)
    out, i = [], 0
    while True:
        i = img.find(tb, i)
        if i < 0: return out
        out.append(BASE + i)
        i += 1

for t in (0x0266A53C, 0x026C2550):
    refs = ptr_refs(t)
    print("pointer refs to 0x%08X: %s" % (t, [hex(x) for x in refs]))
    for r in refs[:6]:
        lo = r - 0x20
        off = lo - BASE
        words = [int.from_bytes(img[off+4*k:off+4*k+4], "little") for k in range(0x40//4)]
        near = [w for w in words if BASE <= w < BASE + len(img)]
        print("   table around 0x%08X: %d in-image pointers, sample %s" % (
            lo, len(near), [hex(w) for w in near[:8]]))
