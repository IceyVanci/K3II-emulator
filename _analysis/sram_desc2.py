# -*- coding: utf-8 -*-
"""sram_desc2.py - 严格条件重扫: 只查数据段/只认外设与 RAM 指针; 顺带 dump 高频函数。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
IMG="_analysis/p0_image.bin"; BASE=0x02000000
data=open(IMG,"rb").read()
def u32(a):
    o=a-BASE
    return int.from_bytes(data[o:o+4],"little") if 0<=o<len(data)-3 else None
def is_dev(v):
    return (0x30000000<=v<=0x301FFFFF) or (0x40000000<=v<=0x401FFFFF) or \
           (0xD0000000<=v<=0xD01FFFFF) or (0xF0000000<=v<=0xFFFFFFFF) or \
           (0xC0000000<=v<=0xCFFFFFFF)
def is_ram_ptr(v):
    return (0x00100000<=v<=0x00110000) or (0x01000000<=v<=0x01010000)
def is_mask(v):
    return v is not None and 0<v<=0xFFFFFFFF and bin(v).count("1")<=8

REGIONS=[("S1",0x020D91DC,0x020D9A70),("S2",0x020D9A70,0x020D9B64),("S3",0x020D9B64,0x020DA4DC)]
print("=== 严格扫描: 数据段内寻找 {dev/ram 地址, 掩码} 结构 ===")
for nm,s,e in REGIONS:
    print(" -- %s 0x%08X..0x%08X (%d B)" % (nm,s,e,e-s))
    for a in range(s,e-8,4):
        v0=u32(a); v1=u32(a+4)
        if is_dev(v0) and is_mask(v1):
            print("    8B? @0x%08X: addr=0x%08X mask=0x%08X" % (a,v0,v1))
    for stride in (0x24,0x1C,0x14):
        for a in range(s,e-stride*3,4):
            ok=True
            for k in range(3):
                v0=u32(a+k*stride); v1=u32(a+k*stride+0x14)
                if not is_dev(v0) or not is_mask(v1): ok=False; break
            if ok:
                print("    0x%X-stride @0x%08X: 3 项均为 {addr@0, mask@0x14}" % (stride,a))
print("\n=== blob 内 指令立即数 型外设地址 (mov 型) ===")
md=Cs(CS_ARCH_ARM, CS_MODE_ARM); md.detail=True
BLOB=0x020DAC60; BEND=BLOB+0xD898
for a in range(BLOB,BEND,4):
    g=list(md.disasm(data[a-BASE:a-BASE+4], a, count=1))
    if not g: continue
    ins=g[0]
    for op in ins.operands:
        v=None
        if op.type==2:  # ARM_OP_IMM
            v=op.imm & 0xFFFFFFFF
        if v and (is_dev(v) or is_ram_ptr(v)):
            print("  0x%08X %-8s %-32s imm=0x%08X" % (a,ins.mnemonic,ins.op_str,v))

print("\n=== 0x020DB078 (in-blob 58 callers, ext 12) ===")
def dis(s,n):
    print("  --- 0x%08X (sram 0x%08X)" % (s, 0x01002400+s-0x020DAC60))
    for k in range(n):
        x=s+k*4
        g=list(md.disasm(data[x-BASE:x-BASE+4], x, count=1))
        print("  0x%08X  %-8s %s" % (x,g[0].mnemonic,g[0].op_str) if g else "  0x%08X ????"%x)
dis(0x020DB078, 22)
print("\n=== 0x020DACC0 / 0x020DAD7C ===")
dis(0x020DACC0, 6)
dis(0x020DAD7C, 24)
print("\n=== 0x020DACD8 尾部 (flush) ===")
dis(0x020DAD28, 8)
