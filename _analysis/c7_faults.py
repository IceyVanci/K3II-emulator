# -*- coding: utf-8 -*-
"""C-7：关掉「按需补零页」，让第二核第一次碰到未建模地址时就停下来。
   这样就能得到一张「C-Core 需要、但我们没有」的硬件清单。
"""
import sys, os, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_MEM_UNMAPPED, UcError
from unicorn.arm_const import UC_ARM_REG_PC, UC_ARM_REG_SP, UC_ARM_REG_LR
from k3ii.engine.cpu import Cpu
from k3ii.engine.secondcore import SecondCore

IMG = os.path.join(here, "p0_image.bin")
data = open(IMG, "rb").read()
WIN = (0xC0000000, 0xC0010000); DRAM = (0x40000000, 0x40C00000)
cpu = Cpu(data, mode="strict", with_devices=True); cpu.timer_enable = True
cpu._stop_reason = ""; cpu.run(entry=0x02000200, max_ins=1_000_000)
core = SecondCore(cpu); core.reset()
core.uc.mem_write(WIN[0], bytes(cpu.mu.mem_read(WIN[0], WIN[1]-WIN[0])))
core.uc.mem_write(DRAM[0], bytes(cpu.mu.mem_read(DRAM[0], DRAM[1]-DRAM[0])))
core._guard_limit = -1          # 关掉「按需补零页」：未建模访问立刻暴露
faults = []
def on_unmapped(u, access, address, size, value, user):
    faults.append((address, u.reg_read(UC_ARM_REG_PC), u.reg_read(UC_ARM_REG_SP),
                   u.reg_read(UC_ARM_REG_LR), access))
    return False
core.uc.hook_add(UC_HOOK_MEM_UNMAPPED, on_unmapped)

reason = "count"; err = None
for step in range(1, 1200):
    try:
        r = core.run(max_ins=2000, timeout_s=8.0)
    except UcError as e:
        err = str(e); reason = "uc-error"; break
    if r["reason"] != "count":
        reason = r["reason"]; break
print("停了：reason=%s err=%s  约 %d 条" % (reason, err, step*2000))
print("PC=0x%08X SVC=%s skips=%d" % (core.pc, dict(core.svc), core.skips))
print()
print("== 第一张「C-Core 需要、我们没建模」的清单（未映射访问）==")
for address, pc, sp, lr, access in faults[:40]:
    kind = {16: "取指", 17: "读", 18: "写"}.get(access, str(access))
    print("   地址 0x%08X %s  pc=0x%08X sp=0x%08X lr=0x%08X" % (address, kind, pc, sp, lr))
if not faults: print("   （没有未映射访问）")
