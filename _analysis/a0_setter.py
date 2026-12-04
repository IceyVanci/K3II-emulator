
import sys, os, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
BASE = 0x02000000
here = os.path.dirname(os.path.abspath(__file__))
data = open(os.path.join(here, "p0_image.bin"), "rb").read()
def rd32(a):
    o = a - BASE
    return struct.unpack_from("<I", data, o)[0] if 0 <= o <= len(data)-4 else None
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
def bl_to(t):
    out = []
    for off in range(0, len(data)-4, 4):
        w = struct.unpack_from("<I", data, off)[0]
        if (w & 0xFF000000) == 0xEB000000:
            imm = w & 0x00FFFFFF
            if imm & 0x00800000: imm -= 0x01000000
            if (off + BASE) + 8 + imm*4 == t: out.append(off + BASE)
    return out
def lit_of_store(a, back_max=0x40):
    """在 a 之前 back_max 内找 ldr rX,[pc,#imm] → (偏移, 值)"""
    for back in range(4, back_max, 4):
        w = rd32(a-back) or 0
        if (w & 0xFFFF0000) == 0xE59F0000:
            d = w & 0xFFF
            v = rd32(a-back+8+d)
            return back, v
    return None, None

print("=== 描述符构建器 0x020B8920-0x020B8990 ===")
p = 0x020B8920
while p < 0x020B8990:
    got = False
    for i in md.disasm(data[p-BASE:p-BASE+4], p):
        print("%08X  %-8s %s" % (i.address, i.mnemonic, i.op_str)); got = True
    if not got: print("%08X  .word   0x%08X" % (p, rd32(p) or 0))
    p += 4
print()

SETTERS = {0x020B8930:"?", 0x020B8938:"?", 0x020B8948:"?", 0x020B8950:"?", 0x020B8968:"?", 0x020B8970:"?"}
SITES = {}
for s in SETTERS:
    SITES[s] = bl_to(s)
for s, name in SETTERS.items():
    print("setter %08X 调用点 %d 个" % (s, len(SITES[s])))

print()
print("=== 以 0x020B8930（疑似设 id）为准，逐站点抽取 id 与地址 ===")
rows = []
for call_a in SITES[0x020B8930]:
    back, idv = lit_of_store(call_a, 0x60)
    if idv is None or idv >= 0x140:
        continue
    addr = None
    for probe in range(call_a - 0x30, call_a + 0x10, 4):
        if probe < 0: continue
        w = rd32(probe) or 0
        if (w & 0xFF000000) == 0xEB000000:
            imm = w & 0x00FFFFFF
            if imm & 0x00800000: imm -= 0x01000000
            if probe + 8 + imm*4 == 0x020B8970:
                _, v = lit_of_store(probe, 0x20)
                addr = v
    rows.append((idv, call_a, addr))
rows.sort()
for idv, call_a, addr in rows:
    print("  id 0x%03X  站点 %08X  地址字面量 %s" % (idv, call_a, ("0x%08X" % addr) if addr else "?"))
print("  共 %d 项" % len(rows))
