# -*- coding: utf-8 -*-
"""sram_pinvtab.py - 解 0x00103068 表(镜像 0x020D9A44) 的 vtable 内容并反汇编其成员。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
IMG="_analysis/p0_image.bin"; BASE=0x02000000
BLOB=0x020DAC60; BLEN=0xD898; SRAM=0x01002400
data=open(IMG,"rb").read()
def u32(a):
    o=a-BASE
    return int.from_bytes(data[o:o+4],"little") if 0<=o<len(data)-3 else None

print("=== 0x020D9A44 (ram 0x00103068) 起 0x80 字节 ===")
for i in range(32):
    a=0x020D9A44+i*4; v=u32(a)
    tag=""
    if 0x01000000<=v<0x01100000:
        off=v-SRAM; tag="SRAM+0x%X -> blob 0x%08X (in blob=%s)"%(off, off+BLOB if 0<=off<BLEN else 0, 0<=off<BLEN)
    elif 0x02000000<=v<0x0300F000: tag="IMAGE"
    elif 0x00100000<=v<0x00110000: tag="RAM"
    print("  [%2d] @0x%08X (ram 0x%08X) = 0x%08X  %s"%(i,a,0x00102800+(a-0x020D91DC),v or 0,tag))

# 反汇编 blob 内目标
md=Cs(CS_ARCH_ARM, CS_MODE_ARM); md.detail=True
def dis(start, n, label):
    print("\n--- %s 0x%08X (sram 0x%08X) ---" % (label, start, start-BLOB+SRAM))
    a=start
    for k in range(n):
        o=a-BASE
        g=list(md.disasm(data[o:o+4], a, count=1))
        if not g: print("  0x%08X ????"%a); a+=4; continue
        print("  0x%08X  %-8s %s"%(a,g[0].mnemonic,g[0].op_str)); a+=4

targets=set()
for i in range(24):
    v=u32(0x020D9A44+i*4)
    if v and 0x01000000<=v<0x01100000:
        off=v-SRAM
        if 0<=off<BLEN: targets.add(off+BLOB)
print("\n=== vtable 里落在 blob 内的函数: %s" % ["0x%08X"%t for t in sorted(targets)])
for t in sorted(targets):
    dis(t, 24, "vtbl-entry")
