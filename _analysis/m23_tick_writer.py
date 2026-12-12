# -*- coding: utf-8 -*-
"""R03（续）：候选 tick 字段的写者是谁、递增节奏对不对。"""
import os, struct, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE); sys.path.insert(0, ROOT)
import profiles
from unicorn import UC_HOOK_MEM_WRITE
from unicorn.arm_const import UC_ARM_REG_PC

TARGETS = [0x40484000, 0x40A01C18, 0x40A01C38, 0x403081E0]

def u32(cpu, addr):
    return struct.unpack("<I", bytes(cpu.mu.mem_read(addr, 4)))[0]

def main():
    cpu, prof = profiles.build("P-cold")
    cpu.timer_enable = True
    cpu.timer_irq = 29
    hits = []
    def on_write(uc, access, address, size, value, user):
        if address in TARGETS:
            hits.append((cpu.ins, address, size, value, uc.reg_read(UC_ARM_REG_PC)))
    for t in TARGETS:
        cpu.mu.hook_add(UC_HOOK_MEM_WRITE, on_write, begin=t, end=t + 3)
    cpu.run(entry=profiles.RESET_ENTRY, max_ins=1_600_000)
    t0 = cpu.timer_ticks
    print("启动段结束：ins=%d ticks=%d" % (cpu.ins, t0))
    for t in TARGETS:
        print("   0x%08X = %d" % (t, u32(cpu, t)))
    hits.clear()
    cpu.run(entry=cpu.mu.reg_read(UC_ARM_REG_PC), max_ins=cpu.ins + 500_000)
    print("再跑 500,000 条：ins=%d ticks=%d（新增 %d）" % (cpu.ins, cpu.timer_ticks, cpu.timer_ticks - t0))
    for t in TARGETS:
        print("   0x%08X = %d" % (t, u32(cpu, t)))
    print("\n写事件 %d 次：" % len(hits))
    for ins, addr, size, value, pc in hits[:30]:
        print("   ins=%-9d 0x%08X <- %-6d size=%d pc=0x%08X" % (ins, addr, value, size, pc))

main()
