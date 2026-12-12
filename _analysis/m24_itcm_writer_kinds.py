# -*- coding: utf-8 -*-
"""把 388 个"写 0x0010xxxx"的站点按 store 类型分类：strb（标志）还是 str/stm（可能装载）。"""
import os, struct, sys
from collections import Counter
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
img = open("_analysis/p0_image.bin", "rb").read(); BASE = 0x02000000
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
LO, HI = 0x00100000, 0x00200000

def lit_of(addr, op):
    s = op.replace(" ", "")
    if "[pc," not in s: return None
    try:
        imm = s.split("[pc,")[1].rstrip("]")
        return addr + 8 + int(imm[1:], 0) if imm.startswith("#") else None
    except Exception:
        return None

kinds = Counter()
examples = {}
for off in range(0, len(img) - 3, 4):
    w = struct.unpack_from("<I", img, off)[0]
    if (w >> 28) == 0xF or (w & 0x0F7F0000) != 0x051F0000: continue
    addr = BASE + off
    ins = next(md.disasm(img[off:off+4], addr), None)
    if ins is None: continue
    la = lit_of(addr, ins.op_str)
    if la is None or not (BASE <= la < BASE + len(img)): continue
    val = struct.unpack_from("<I", img, la - BASE)[0]
    if not (LO <= val < HI): continue
    reg = ins.op_str.split(",")[0].strip()
    for i in list(md.disasm(img[off+4:off+40], addr+4))[:9]:
        if i.mnemonic.startswith("str") and reg in i.op_str:
            kinds[i.mnemonic] += 1
            examples.setdefault(i.mnemonic, []).append((addr, "0x%08X %s %s" % (i.address, i.mnemonic, i.op_str)))
            break
print("写者按 store 类型：", dict(kinds))
for k, v in examples.items():
    print("\n%s 例（最多 6）：" % k)
    for pc, s in v[:6]:
        print("   ldr@0x%08X ->  %s" % (pc, s))
