
import sys, struct
sys.path.insert(0, ".")
img = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
N = len(img)

def bl_targets(target):
    out = []
    for off in range(0, N - 4, 4):
        w = int.from_bytes(img[off:off+4], "little")
        if (w & 0xFF000000) != 0xEB000000:
            continue
        d = w & 0xFFFFFF
        if d & 0x800000:
            d -= 0x1000000
        pc = BASE + off + 8
        if (pc + d*4) & 0xFFFFFFFF == target:
            out.append(BASE + off)
    return out

def ptr_refs(target):
    out = []
    tb = struct.pack("<I", target)
    idx = 0
    while True:
        i = img.find(tb, idx)
        if i < 0:
            break
        out.append(BASE + i)
        idx = i + 1
    return out

for t in (0x02308238, 0x02308264, 0x02308218, 0x02308284):
    print("thunk 0x%08X:" % t)
    print("   bl sites :", [hex(x) for x in bl_targets(t)][:12])
    print("   ptr refs :", [hex(x) for x in ptr_refs(t)][:12])
