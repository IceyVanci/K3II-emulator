# -*- coding: utf-8 -*-
"""T-1：TCB+0x40（派发对象）与 +0x70（派发函数）是谁填的？槽 16/82 为什么没有？"""
import sys, os, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC
from k3ii.engine.cpu import Cpu
img = os.path.join(here, "p0_image.bin")
cpu = Cpu(open(img, "rb").read(), mode="strict", with_devices=True)
cpu.timer_enable = True
TB, ST, N = 0x409F8008, 0xF0, 96
rec = collections.defaultdict(list)   # slot -> [(off, ins, pc, value)]
def on_w(u, access, address, size, value, user):
    if not (TB <= address < TB + N*ST): return
    off = address - TB
    slot, rem = divmod(off, ST)
    if rem in (0x40, 0x70):
        rec[slot].append((rem, cpu.ins, u.reg_read(UC_ARM_REG_PC), value & 0xFFFFFFFF))
cpu.mu.hook_add(UC_HOOK_MEM_WRITE, on_w, begin=TB, end=TB + N*ST)
cpu._stop_reason = ""
cpu.run(entry=0x02000200, max_ins=1_150_000_000)
print("跑到 ins=%d ticks=%d" % (cpu.ins, cpu.timer_ticks))
print()
print("槽位 | 写过 +0x40 吗 | 写过 +0x70 吗 | 首个 PC")
for s in sorted(rec):
    r40 = [x for x in rec[s] if x[0] == 0x40]
    r70 = [x for x in rec[s] if x[0] == 0x70]
    pc = (r40 or r70)[0][2]
    print("  %2d  | %s | %s | 0x%08X  (次数 %d/%d)" % (
        s, "是" if r40 else "**否**", "是" if r70 else "**否**", pc, len(r40), len(r70)))
print()
missing = [s for s in range(2, 89) if s not in rec]
print("槽 2..88 里完全没有 +0x40/+0x70 写的：%s" % missing)
print()
print("== 槽 16 与 82 的完整记录 ==")
for s in (16, 82):
    print("  槽%d: %s" % (s, [(hex(o), i, hex(p), hex(v)) for o, i, p, v in rec.get(s, [])]))
