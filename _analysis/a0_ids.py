
import sys, os, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
BASE = 0x02000000
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, "p0_image.bin"), "rb").read()
def rd32(a):
    o = a - BASE
    return struct.unpack_from("<I", data, o)[0] if 0 <= o <= len(data)-4 else None

SITES = [0x02027984,0x0202851C,0x02028BF4,0x0202A84C,0x0202AB58,0x0202C7CC,0x0202CF38,
         0x02030E4C,0x02031C64,0x020328FC,0x02032E64,0x02033C88,0x020347D8,0x02034BDC,0x020351F0]
print("=== 15 个「登记资源」调用点：往回找 id 字面量（ldr rX,[pc,#imm]） ===")
res = []
for s in SITES:
    ids = []
    for back in range(4, 0x100, 4):
        a = s - back
        w = rd32(a) or 0
        if (w & 0xFFFF0000) == 0xE59F0000:
            d = w & 0xFFF
            lit = rd32(a + 8 + d)
            reg = (w >> 12) & 0xF
            if lit is not None and lit < 0x13D:
                ids.append((back, reg, lit))
    fs = None
    for back in range(0, 0x300, 4):
        w = rd32(s - back) or 0
        if (w & 0xFFFF4000) == 0xE92D4000:
            fs = s - back; break
    print("  调用点 %08X  函数起点≈%08X  id: %s" % (s, fs or 0,
          " ".join("[-%02X r%d=%03X]" % (b, r, v) for b, r, v in ids)))
    res.append((fs, ids))
