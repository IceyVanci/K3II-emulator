# -*- coding: utf-8 -*-
"""第二核那 16 KiB 拷贝的**源**是什么？（0x020CC000，16 KiB → 0x40000000）"""
import struct, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
img = open("_analysis/p0_image.bin", "rb").read(); BASE = 0x02000000
SRC = 0x020CC000
data = img[SRC - BASE: SRC - BASE + 0x4000]
print("源 0x%08X 长 %d 字节；前 64 字节：%s" % (SRC, len(data), " ".join("%02X" % b for b in data[:64])))
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM); md.skipdata = True
ins = list(md.disasm(data[:0x80], SRC))
print("按 ARM 反汇编前 32 条（能解出来就说明像代码）：")
for i in ins[:20]:
    print("   0x%08X  %-7s %s" % (i.address, i.mnemonic, i.op_str))
# 非零比例与 4 字节对齐的"像指针"比例
words = struct.unpack("<%dI" % (len(data)//4), data)
nz = sum(1 for w in words if w)
ptr = sum(1 for w in words if 0x02000000 <= w < 0x0300F000 or 0x40000000 <= w < 0x40C00000)
print("非零字 %d/%d；像指向 ROM/DRAM 的字 %d" % (nz, len(words), ptr))
print("该源地址在镜像里作为字面量出现的次数：%d" % sum(1 for off in range(0, len(img)-3, 4)
      if struct.unpack_from("<I", img, off)[0] == SRC))
