# -*- coding: utf-8 -*-
"""s2_lit.py v2 —— 修正版：
 - 只按 4 字节对齐扫描（镜像基址 0x02000000 对齐）
 - 线性反汇编用 skipdata 跳过数据，不再中途停止
"""
import sys, json, struct
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
from capstone.arm import ARM_OP_IMM, ARM_OP_MEM, ARM_REG_PC

IMG = open("_analysis/p0_image.bin","rb").read()
BASE = 0x02000000
N = len(IMG)//4
print("image %d bytes  VA 0x%08X..0x%08X" % (len(IMG), BASE, BASE+len(IMG)))

words = struct.unpack("<%dI" % N, IMG[:N*4])

def in_zone(v, lo, hi): return lo <= v < hi

# ---- 1. 对齐扫描 ----
def alscan(lo, hi):
    out=[]
    for i,w in enumerate(words):
        if lo <= w < hi: out.append((w, i*4, i*4+BASE))
    return out

h1 = alscan(0x40A02B28, 0x40A02B29)
print("\n[1] 【对齐】字面量 0x40A02B28 命中 %d 处" % len(h1))
for w,off,va in h1: print("    VA=0x%08X (file+0x%X)" % (va, off))

z = alscan(0x40A02B00, 0x40A02C00)
print("\n[2] 【对齐】0x40A02B00..0x40A02BFF 命中 %d 处" % len(z))
for w,off,va in z: print("    0x%08X  VA=0x%08X" % (w, va))

w2 = alscan(0x40A02000, 0x40A04000)
print("\n[3] 【对齐】0x40A02000..0x40A03FFF 命中 %d 处（前 60）" % len(w2))
for w,off,va in w2[:60]: print("    0x%08X  VA=0x%08X" % (w, va))
json.dump([[w,va] for w,off,va in w2], open("_analysis/s2_zone.json","w"))

# ---- 4. 字面量池索引 ----
print("\n[4] ARM 线性扫描（skipdata）建 pc 相对引用索引 …")
md = Cs(CS_ARCH_ARM, CS_MODE_ARM); md.detail = True; md.skipdata = True
idx = {}
n = 0
for ins in md.disasm(IMG, BASE):
    n += 1
    if ins.id == 0: continue
    mn = ins.mnemonic
    if mn.startswith("ldr") is False and mn != "adr": continue
    for op in ins.operands:
        tgt=None
        if op.type == ARM_OP_MEM and op.mem.base == ARM_REG_PC:
            tgt = (ins.address + 8 + op.mem.disp) & 0xFFFFFFFF
        elif op.type == ARM_OP_IMM and mn == "adr":
            tgt = op.imm & 0xFFFFFFFF
        if tgt is not None:
            idx.setdefault(tgt, []).append((ins.address, mn+" "+ins.op_str))
    if n % 2000000 == 0: print("   ... %d 条" % n, flush=True)
print("   共 %d 条指令，%d 个不同字面量目标" % (n, len(idx)))
json.dump({("%08X"%k):v for k,v in idx.items()}, open("_analysis/s2_ldr_index.json","w"))
print("   已写 _analysis/s2_ldr_index.json")

for label, lo, hi in [("0x40A02B28", 0x40A02B28, 0x40A02B29),
                      ("0x40A02B00..0x40A02BFF", 0x40A02B00, 0x40A02C00),
                      ("0x40A02000..0x40A03FFF", 0x40A02000, 0x40A04000),
                      ("0x409F8000..0x409FBFFF", 0x409F8000, 0x409FC000)]:
    hits_k = [k for k in idx if lo <= k < hi]
    print("\n[5] 被 ldr/adr 引用的 %s: %d 个地址" % (label, len(hits_k)))
    for k in sorted(hits_k):
        print("    0x%08X  x%d  %s" % (k, len(idx[k]), idx[k][:6]))
