# -*- coding: utf-8 -*-
"""E46b：0x0100F7F4 / F7F8 / F7FC 这三个"异常处理子程序"在 ROM 里长什么样。"""
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
img = open("_analysis/p0_image.bin", "rb").read()
BASE = 0x02000000
SRC_ROM, SRC_LEN = 0x020DAC60, 0xD898      # init#05: ROM -> 0x01002400
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)

def rom_of(va):
    "运行地址 -> ROM 源地址（只在 init#05 覆盖的 0x01002400..0x0100FC98 内有效）"
    return SRC_ROM + (va - 0x01002400)

for va, label in ((0x0100F7E0, "0x0100F7E0 起（含 F7F4/F7F8/F7FC 三个入口）"),):
    rom = rom_of(va)
    print("=== %s：运行 0x%08X = ROM 0x%08X ===" % (label, va, rom))
    code = img[rom - BASE: rom - BASE + 0x90]
    for i in md.disasm(code, va):
        print("   0x%08X  %-8s %s" % (i.address, i.mnemonic, i.op_str))

print("\n=== 三个入口各自的前 12 条 ===")
for va in (0x0100F7F4, 0x0100F7F8, 0x0100F7FC):
    rom = rom_of(va)
    print("\n-- 0x%08X (ROM 0x%08X) --" % (va, rom))
    for i in md.disasm(img[rom - BASE: rom - BASE + 0x30], va):
        print("   0x%08X  %-8s %s" % (i.address, i.mnemonic, i.op_str))
