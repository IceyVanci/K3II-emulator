# -*- coding: utf-8 -*-
"""R07 定案：折叠后的 13 字节其实是被 memcpy 到全局 0x40080020。
问：谁读它？（静态字面量 + 动态读钩子）

修正：2026-12-09 记录的「折叠后向资源 0x13A 发送 13 字节」是误读。
实测 0x0209CC60 -> 0x02035250 = memcpy(dest=0x40080020, src=status, n=13)。
"""
import os, struct, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, ROOT)

IMG = open(os.path.join(HERE, "p0_image.bin"), "rb").read()
BASE = 0x02000000
G = 0x40080020
GLEN = 13

print("== 1) 静态：镜像里 0x%08X 作为字面量出现几次 ==" % G)
hits = [BASE + off for off in range(0, len(IMG) - 3, 4)
        if struct.unpack_from("<I", IMG, off)[0] == G]
print("   %d 次：%s" % (len(hits), ", ".join("0x%08X" % h for h in hits[:20]) or "（无）"))

print("\n== 2) 动态：恢复检查点后跑 5,000,000 条，钩 0x%08X..+%d 的**读** ==" % (G, GLEN))
from k3ii.engine import snapshot as S
from unicorn import UC_HOOK_MEM_READ, UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC

cpu, _ = S.restore(IMG, S.read(os.path.join(ROOT, "_checkpoints", "boot.k3s")),
                   mode="strict", with_devices=True)
reads, writes = [], []
def on_read(uc, access, address, size, value, user):
    try:
        pc = uc.reg_read(UC_ARM_REG_PC)
    except Exception:
        pc = 0
    reads.append((cpu.ins, address, size, pc))
def on_write(uc, access, address, size, value, user):
    try:
        pc = uc.reg_read(UC_ARM_REG_PC)
    except Exception:
        pc = 0
    writes.append((cpu.ins, address, size, value, pc))
cpu.mu.hook_add(UC_HOOK_MEM_READ, on_read, begin=G, end=G + GLEN - 1)
cpu.mu.hook_add(UC_HOOK_MEM_WRITE, on_write, begin=G, end=G + GLEN - 1)
start = cpu.ins
cpu.run(entry=cpu.mu.reg_read(UC_ARM_REG_PC), max_ins=start + 5_000_000)
print("   跑完：ins=%d（+%d）" % (cpu.ins, cpu.ins - start))
print("   读事件 %d 次；写事件 %d 次" % (len(reads), len(writes)))
for ins, addr, size, pc in reads[:15]:
    print("     R ins=%-11d 0x%08X size=%d pc=0x%08X" % (ins, addr, size, pc))
for ins, addr, size, val, pc in writes[:10]:
    print("     W ins=%-11d 0x%08X size=%d val=0x%X pc=0x%08X" % (ins, addr, size, val, pc))
