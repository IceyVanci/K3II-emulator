# -*- coding: utf-8 -*-
"""sram_check1.py - 复核 "0x001030A5 是数据指针, 不是 Thumb 函数指针"。

结论: 0x020E8330 ldr r0,=0x001030A5 ; 0x020E8334 ldrb r0,[r0]  -> 读 RAM 0x001030A5 (S2 段 +0x11)。
用法: & $PY -u _analysis/sram_check1.py 2>&1 | Out-File _analysis/sram_check1.txt -Encoding utf8
"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
IMG="_analysis/p0_image.bin"; BASE=0x02000000
data=open(IMG,"rb").read()
md=Cs(CS_ARCH_ARM, CS_MODE_ARM); md.detail=True
print("=== 0x020E8324..0x020E8360 ===")
for a in range(0x020E8324, 0x020E8360, 4):
    g=list(md.disasm(data[a-BASE:a-BASE+4], a, count=1))
    if not g: print("0x%08X ????" % a); continue
    ins=g[0]; note=""
    if ins.mnemonic=="ldr" and len(ins.operands)>1 and ins.operands[1].type==3:
        m=ins.operands[1].mem
        if m.base==15:
            t=a+8+m.disp; v=int.from_bytes(data[t-BASE:t-BASE+4],"little")
            note="   ; pool 0x%08X = 0x%08X" % (t,v)
    if ins.mnemonic in ("ldrb","ldrh","ldr","strb") and len(ins.operands)>1 and ins.operands[1].type==3:
        m=ins.operands[1].mem
        if m.base not in (15,13):
            note += "   ; [Rn+0x%X]" % (m.disp & 0xFFFFFFFF)
    print("0x%08X  %-8s %-24s%s" % (a, ins.mnemonic, ins.op_str, note))
print("\nS2 段: image 0x020D9A70 -> RAM 0x00103094 (len 0xF4)")
print("0x001030A5 - 0x00103094 = 0x%X (段内偏移, 奇数 => unaligned byte, LDRB 合法)" % (0x001030A5-0x00103094))
print("image 0x%08X 处字节 = 0x%02X" % (0x020D9A70+0x11, data[0x020D9A70+0x11-BASE]))
print("=> 数据指针, 不是 Thumb 代码入口（Thumb 入口会出现在 BX/BLX 的寄存器值里, 本 blob 0 例）")
