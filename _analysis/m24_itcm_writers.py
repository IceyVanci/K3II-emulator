# -*- coding: utf-8 -*-
"""P0 续：A9 侧有没有"把代码装进第二核 ITCM（0x00100000 段）"的代码？

做法：扫全镜像的 ldr rX,[pc,#imm]，取出的字面量落在 0x00100000-0x00200000 的，
再看紧随 8 条里有没有用 rX 的 store（写者候选），并把所属函数附近的反汇编摘出来。
"""
import os, struct, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
IMG = open(os.path.join(HERE, "p0_image.bin"), "rb").read()
BASE = 0x02000000
LO, HI = 0x00100000, 0x00200000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)

def lit_of(addr, op):
    s = op.replace(" ", "")
    if "[pc," not in s:
        return None
    try:
        imm = s.split("[pc,")[1].rstrip("]")
        if not imm.startswith("#"):
            return None
        return addr + 8 + int(imm[1:], 0)
    except Exception:
        return None

found = []
for off in range(0, len(IMG) - 3, 4):
    w = struct.unpack_from("<I", IMG, off)[0]
    if (w >> 28) == 0xF or (w & 0x0F7F0000) != 0x051F0000:
        continue
    addr = BASE + off
    ins = next(md.disasm(IMG[off:off + 4], addr), None)
    if ins is None:
        continue
    la = lit_of(addr, ins.op_str)
    if la is None or not (BASE <= la < BASE + len(IMG)):
        continue
    val = struct.unpack_from("<I", IMG, la - BASE)[0]
    if not (LO <= val < HI):
        continue
    reg = ins.op_str.split(",")[0].strip()
    nxt = list(md.disasm(IMG[off + 4: off + 36], addr + 4))[:8]
    stores = ["0x%08X %s %s" % (i.address, i.mnemonic, i.op_str)
              for i in nxt if i.mnemonic.startswith("str") and reg in i.op_str]
    found.append({"pc": addr, "reg": reg, "val": val, "stores": stores})

print("字面量落在 0x00100000-0x001FFFFF 的 ldr 站点：%d" % len(found))
w = [f for f in found if f["stores"]]
print("其中紧跟 store（写者候选）：%d" % len(w))
for f in w[:12]:
    print("   pc=0x%08X %s <- 0x%08X" % (f["pc"], f["reg"], f["val"]))
    for s in f["stores"][:2]:
        print("        %s" % s)
print("只读站点（前 8）：")
for f in [x for x in found if not x["stores"]][:8]:
    print("   pc=0x%08X %s <- 0x%08X" % (f["pc"], f["reg"], f["val"]))
