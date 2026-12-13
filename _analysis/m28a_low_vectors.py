# -*- coding: utf-8 -*-
"""E46：低端 ITCM 里的异常向量处理器（0x3754/0x3758/0x3764/0x3770/0x377C）到底做什么。
   —— 回答"真机语义下固件 abort 处理器为什么不恢复"。"""
import struct, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin", "rb").read()
BASE = 0x02000000
LOW_SRC, LOW_LEN = 0x020D541C, 0x3DC0      # init#00: ROM -> 0x0
low = img[LOW_SRC - BASE: LOW_SRC - BASE + LOW_LEN]
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)

def dis(va, n=40, label=""):
    print("\n=== %s  0x%04X ===" % (label, va))
    off = va
    if off >= len(low):
        print("   （超出 0x%X 字节）" % len(low)); return
    code = low[off: off + 4 * n]
    for i in md.disasm(code, off):
        print("   0x%04X  %-8s %s" % (i.address, i.mnemonic, i.op_str))

# 向量表（实测 init#00 内容）：0x00 reset->0x3758, 0x04 undef->0x377C, 0x08 svc->0x3764,
# 0x0C pabt->0x3770, 0x10 dabt->0x3640, 0x18 irq->0x3754
for va, label in ((0x3754, "IRQ 目标"), (0x3758, "Reset 目标"), (0x3764, "SVC 目标"),
                  (0x3770, "PrefetchAbort 目标"), (0x377C, "Undef 目标"), (0x3640, "DataAbort 目标")):
    dis(va, 14, label)

print("\n=== 0x36F0..0x3790 原始字节（对照跳转表/常量）===")
for va in range(0x36F0, 0x3790, 16):
    chunk = low[va: va + 16]
    print("   0x%04X  %s" % (va, chunk.hex()))
