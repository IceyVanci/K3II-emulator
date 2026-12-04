# -*- coding: utf-8 -*-
"""R-8：第二核第一次跳进 DRAM(0x40000000+)的那一步是哪儿来的？"""
import sys, os, collections
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here); sys.path.insert(0, root)
from unicorn import UC_HOOK_CODE
from unicorn.arm_const import UC_ARM_REG_LR, UC_ARM_REG_SP, UC_ARM_REG_CPSR
from k3ii.engine.cpu import Cpu
from k3ii.engine.secondcore import SecondCore
from capstone import Cs, CS_ARCH_ARM, CS_MODE_ARM
md = Cs(CS_ARCH_ARM, CS_MODE_ARM)
IMG = os.path.join(here, "p0_image.bin")
data = open(IMG, "rb").read()
WIN = (0xC0000000, 0xC0010000); DRAM = (0x40000000, 0x40C00000)
cpu = Cpu(data, mode="strict", with_devices=True); cpu.timer_enable = True
cpu._stop_reason = ""; cpu.run(entry=0x02000200, max_ins=1_000_000)
core = SecondCore(cpu); core.reset()
core.uc.mem_write(WIN[0], bytes(cpu.mu.mem_read(WIN[0], WIN[1]-WIN[0])))
core.uc.mem_write(DRAM[0], bytes(cpu.mu.mem_read(DRAM[0], DRAM[1]-DRAM[0])))
prev = [None]
trans = []
def on_c(u, address, size, user):
    p = prev[0]
    if p is not None and (p < 0x40000000) and (0x40000000 <= address < 0x40C00000):
        trans.append((p, address, u.reg_read(UC_ARM_REG_LR), u.reg_read(UC_ARM_REG_SP)))
    prev[0] = address
core.uc.hook_add(UC_HOOK_CODE, on_c, begin=0, end=0xFFFFFFFF)
stop = None
for step in range(1, 300):
    r = core.run(max_ins=20_000, timeout_s=10.0)
    if r["reason"] != "count": stop = (step, r["pc"], r["reason"], dict(core.svc)); break
    if trans: break
print("停止: %s" % (stop,))
print("进入 DRAM 的转移 %d 次（前 6）:" % len(trans))
for p, a, lr, sp in trans[:6]:
    print("   0x%08X -> 0x%08X  lr=0x%08X sp=0x%08X" % (p, a, lr, sp))
if trans:
    p, a, lr, sp = trans[0]
    print()
    print("源指令附近（镜像 0x%08X）:" % (p - 0x20))
    lo = p - 0x20
    off = lo - 0x02000000
    if 0 <= off < len(data) - 0x60:
        for ins in md.disasm(data[off:off+0x60], lo):
            mark = "  <<< 源" if ins.address == p else ""
            print("   0x%08X  %-8s %s%s" % (ins.address, ins.mnemonic, ins.op_str, mark))
    # 目标处内容
    print()
    print("目标 0x%08X 处 32 字节: %s" % (a, bytes(core.uc.mem_read(a & ~3, 32)).hex()))
