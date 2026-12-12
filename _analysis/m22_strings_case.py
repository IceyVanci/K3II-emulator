# -*- coding: utf-8 -*-
"""R01 探针 2：字库大小写字形是否不同（静态查表，不跑机器）+ 跑起来后再渲染验证。"""
import os, struct, sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, ROOT)

IMG = open(os.path.join(HERE, "p0_image.bin"), "rb").read()
BASE = 0x02000000
OFFTAB = 0x029E1170
GLYPH = 0x029E1314


def u32(addr):
    return struct.unpack_from("<I", IMG, addr - BASE)[0]


print("== 静态：字库偏移表 ==")
for name, ch in (("A", 0x41), ("a", 0x61), ("S", 0x53), ("s", 0x73), ("0", 0x30), (" ", 0x20)):
    e = u32(OFFTAB + (ch - 0x20) * 4)
    print("   %r (0x%02X) -> 表项 0x%08X  相对字形区偏移 0x%X" %
          (chr(ch), ch, e, (e - GLYPH) if e >= GLYPH else -1))
print("   表前 8 项：%s" % ", ".join("0x%X" % u32(OFFTAB + i * 4) for i in range(8)))

print("\n== 动态：先把 P-cold 跑到位再画 ==")
import profiles
cpu, prof = profiles.build("P-cold")
from unicorn.arm_const import UC_ARM_REG_PC
target = cpu.ins + int(prof["ins"]); entry = profiles.RESET_ENTRY; guard = 0
while cpu.ins < target:
    guard += 1
    if guard > 64:
        break
    cpu._stop_reason = ""
    cpu.run(entry=entry, max_ins=target)
    entry = cpu.mu.reg_read(UC_ARM_REG_PC)
    if cpu._stop_reason in ("uc-error", "strict-unknown-access", "strict-noexec",
                            "max-instructions", "guard", "idle-wfi"):
        break
print("   跑到位：%d 条 / %s" % (cpu.ins, cpu._stop_reason))
from k3ii.host.fwtext import FirmwareText, WHITE, BLACK
ft = FirmwareText(cpu)
for text in ("Sharpness", "SHARPNESS", "Save Settings", "SAVE SETTINGS", "aeiou", "AEIOU"):
    buf = ft.draw(text, col=0, line=0, lines=1, color=WHITE, bg=BLACK)
    st = ft.stats(buf)
    info = getattr(ft, "last_info", None)
    print("   %-16r 非零 %5d  颜色 %2d  调用 %s" %
          (text, st["nonzero"], len(st["colors"]), info))
